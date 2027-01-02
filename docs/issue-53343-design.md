# Issue #53343 设计与验证记录

- Issue：<https://github.com/sgl-project/sglang/issues/53343>
- 标题：`[Question] debug_utils/dumper: how to group dumps per step when a draft model has no root forward()`
- 仓库/分支：`edidada/sglang`，`edidada/ci`
- 选择理由：复核时 issue 为 OPEN、无 assignee、无关联 PR（`closedByPullRequestsReferences` 为空）、无评论认领、无既有 `docs/issue-53343.md`；属于纯 Python `debug_utils/dumper` 的 CPU 可验证问题。

## 1. 问题复现与现状

`register_non_intrusive_dumper(model)` 会给 `model.named_modules()` 的每个模块注册前向 hook：

- 根模块（`module_name == ""`）使用 `mode="replace_fn"`，替换 `module.forward`，从而在 sglang 常见的直接调用
  `model.forward(...)` 风格下也能触发根前向 hook。
- 子模块使用普通 `register_forward_pre_hook` / `register_forward_hook`。

对于 `DeepseekV4ForCausalLMDSpark` 这类 draft 模型：

- 模型类本身没有实现 `forward()`；
- `DSparkWorkerV2` 在 worker 里分别驱动 `stages[i]`、`markov_head`、共享 `lm_head` 和 confidence head；
- 其中一些入口还不是 `forward()` 方法，因此根 hook 不会触发。

提问者由此担心 draft 的模块调用会变成“没有 per-step 分组的一串扁平调用”，并询问：

1. 根 hook 是否确实不会触发；
2. 是否应使用 `dumper.step()` 作为一次 draft step 的边界；
3. 若需要显式边界，应该在哪里声明。

## 2. 根因

dumper 的“按 step 分组”并不依赖根模块 hook，而是依赖 `_DumperState.step` 与 `_Dumper.step()`：

- `dumper.step()` 在 dumper 启用时把 `self._state.step` 加 1；
- 每次 `dump` 都把当前 `step` 写入 `meta["step"]` 与输出文件名 `..._step_<n>_...`；
- 根模块的 `replace_fn` 只负责增加根模块 input/output 的采样（以及跳过非根 `ForwardBatch` 转换），不是 step 计数器；
- 因而即使模型没有根 `forward()`、根 hook 从不触发，只要调用方在每个 draft step 结束时调用
  `dumper.step()`，子模块的所有 dump 仍会被归到同一个 step；跨过边界后的 dump 进入下一个 step。

提问者没有在文档中找到这层关系：`step()` 当前只有一句 “This should be called on all ranks at the end of each
iteration.”，`register_non_intrusive_dumper()` 也没有说明没有根 `forward()` 的 worker 驱动模型时如何分组。
用户需要的是明确的用法约定、一个可执行的 CPU 回归测试，以及 `dumper.ctx(...)` 标签的说明。

## 3. 修复方案

不改变 dumper 的默认行为和性能路径（不增加 hook、不增加默认开销），而是补齐文档与可回归验证：

1. 修改 `python/sglang/srt/debug_utils/dumper.py`
   - 扩充 `_Dumper.step()` docstring：明确它是所有调用路径（包括没有根 `forward()`、由 worker 分阶段驱动的 draft 模型）的
     唯一 step 边界；说明启用时递增 `step`、dump 的 `meta["step"]` 与文件名会记录该值，禁用时 no-op。
   - 扩充 `_Dumper.ctx()` docstring：说明它在 worker 驱动的步骤里可用于附加 `phase`/`draft_step` 等上下文标签。
   - 扩充 `_Dumper.register_non_intrusive_dumper()` docstring：说明根模块只负责根 input/output 采样，
     没有根 `forward()` 时子模块 hook 仍会触发，step 分组由 `dumper.step()` 完成。
2. 修改 `docs/docs/developer_guide/benchmark_and_profiling.mdx`
   - 新增 “Debug tensor dumps with `dumper`” 小节，面向使用 `debug_utils/dumper` 的开发者说明：
     - 非侵入式注册与常规 `dumper.dump` 的基本用法；
     - 没有根 `forward()` 的 worker 驱动模型（例如 draft worker）仍按 `dumper.step()` 分组；
     - 用 `dumper.ctx(...)` / `@dumper.ctx(...)` 给同一步的 dump 增加上下文标签；
     - 一个最小伪代码示例：每个 draft step 结束调用 `dumper.step()`。
3. 新增纯 CPU 回归测试 `test/registered/unit/debug_utils/test_dumper_step_grouping.py`
   - 使用 `register_cpu_ci(est_time=2, suite="base-a-test-cpu")`。
   - 使用真实 `torch.nn.Module`（不 mock）构造一个**不实现 `forward()`** 的 draft 根模块，以及其子模块；
   - 通过模块 `__call__` 调用子模块（PyTorch forward hook 的标准触发路径），在同一 step 内调用多次、调用
     `dumper.step()` 后再调用一次；
   - 读取实际落盘的 `.pt` 文件（`torch.load`），断言：
     - 无根 `forward()` 时子模块 dump 仍然产生；
     - `meta["step"]` 在边界前为 0、边界后为 1；
     - `@dumper.ctx(phase="draft")` 附加的上下文进入 dump 的 `meta`；
     - 默认配置（`enable=False`）不会写文件，`step()` 为 no-op。
   - 同时增加一个轻量文档静态断言：`benchmark_and_profiling.mdx` 包含 `dumper.step()`、
     `dumper.ctx` 和“no root `forward()`”的说明，防止文档再次遗漏该约定。

## 4. 测试计划

- 本地 Win11 与 WSL 都不编译、不运行 pytest/benchmark。
- git commit 后 push 到 `origin edidada/ci`，触发 `.github/workflows/edidada-ci.yml`（EDIDADA CI）。
- 用 `gh run list --repo edidada/sglang --branch edidada/ci --limit 3` 与
  `gh run view <run-id> --repo edidada/sglang --log` 检查：
  - `Compile and install SGLang from source` success；
  - `Verify build` success；
  - `Run CPU unit tests (base-a-test-cpu)` success，并确认新测试文件日志为 `"passed": true`。
- 失败时按日志修复并重新提交、push，直到 run 为 success。

## 5. 影响面与风险

- 代码改动仅限 docstring 和开发者文档，不改变 dumper 运行逻辑，因此不影响现有 GPU/precision regression 流程。
- 新增测试只创建小型 `torch.nn.Module` 和临时目录，CPU 可运行、无模型权重、无分布式依赖。
- 不向 `sgl-project/sglang` 上游提 PR，仅更新 `edidada/sglang` 的 `edidada/ci` 分支。
