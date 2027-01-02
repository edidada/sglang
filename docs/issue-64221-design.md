# Issue #64221 设计：拒绝 `--grammar-backend outlines` 与 speculative decoding 的无效组合

- Issue：https://github.com/sgl-project/sglang/issues/64221
- 标题：`[Bug] Regex is not enforced and the server exits with --grammar-backend outlines and speculative decoding (#24413 is still there on main)`
- 状态：OPEN，无 assignee，无关联 PR，无评论认领
- 复现/代码基线：上游 `main`（本轮分支 `edidada/ci` 已包含扫描时主线代码）

## 1. 问题复现

启动一个同时启用 Outlines 语法后端和 speculative decoding 的 SGLang 服务：

```bash
python -m sglang.launch_server --model-path Qwen/Qwen3.5-0.8B --port 30000 \
  --random-seed 0 --context-length 8192 --disable-radix-cache \
  --mem-fraction-static 0.6 --max-running-requests 32 \
  --speculative-algorithm NEXTN --grammar-backend outlines
```

随后发送带 `regex` 约束的请求（例如 `regex: "[0-9]{3}-[a-z]{2,8}"`）：

1. 前几个请求可能返回不符合 regex 的文本，并且仍是 HTTP 200、`finish_reason: "stop"`；
2. 后续请求触发 speculative tree verify，服务端在 `sglang/srt/sampling/grammar_mask.py` 的
   `_traverse_tree_dfs` 中调用 `grammar.rollback(1)`，抛出
   `NotImplementedError` 并退出。

相同请求在 `xgrammar + NEXTN` 下全部匹配，在 `outlines + 非 speculative` 下也正常。

## 2. 根因

`OutlinesGrammar` 只实现了基础的单 token 推进接口，不具备 speculative tree verify 所需的两个契约：

1. **缺少回滚能力**：`_traverse_tree_dfs` 在试探接受 draft token 后必须调用
   `grammar.rollback(1)` 撤销试探状态；`OutlinesGrammar` 没有覆盖 `rollback`，继承了
   `BaseGrammarObject.rollback` 的 `raise NotImplementedError()`。
2. **mask 语义/布局不兼容**：speculative tree verify 把 `allocate_token_bitmask` 当作
   packed int32 bitmask 读取（`current_token // 32`，置位表示允许）；而 `OutlinesGrammar`
   分配的是 `torch.bool` 的 dense mask，`fill_vocab_mask` 中 `True` 表示禁止 token，
   `apply_vocab_mask` 用 `masked_fill_` 屏蔽它们。
3. **启动阶段没有校验**：CLI 允许同时传入 `--grammar-backend outlines` 与任意
   `--speculative-algorithm`，问题延迟到请求阶段才以错误输出或进程崩溃的形式暴露。
   文档 `docs/docs/advanced_features/structured_outputs.mdx` 也只提示可以加
   `--grammar-backend outlines`，没有说明该组合不受支持。

上游历史 PR #24499 曾尝试在启动阶段拒绝该组合，但因 inactivity 被关闭；当前主线没有
等价校验。完整支持 Outlines + speculative tree verify 需要重写 mask 布局、状态回滚和
verify 协议，超出本次小修复范围，也无法在纯 CPU 单元测试中完整覆盖真实模型推理路径。

## 3. 修复方案

采用最小、可静态验证且与上游历史方向一致的修复：

1. 在 `python/sglang/srt/arg_groups/validation_hook.py` 的 `check_server_args()` 中，
   当解析后的 `cfg.speculative_algorithm is not None` 且
   `cfg.grammar_backend == "outlines"` 时立即抛出 `ValueError`，错误信息说明：
   - Outlines 不支持 speculative decoding（缺少 rollback 且 mask 布局不兼容）；
   - 可改用 `--grammar-backend xgrammar`（或 `llguidance`），或关闭 speculative decoding。
2. 在 `docs/docs/advanced_features/structured_outputs.mdx` 的 Outlines 说明处补充警告：
   `--grammar-backend outlines` 不支持与 speculative decoding 同时使用，启动时会被拒绝。
3. 不改变 `OutlinesGrammar` 的正常非 speculative 路径，不改变 `xgrammar`/`llguidance`
   的行为，也不引入任何 GPU 依赖。

## 4. 测试计划

新增纯 CPU 单元测试 `test/registered/unit/server_args/test_grammar_speculative_args.py`，
使用 `register_cpu_ci(est_time=2, suite="base-a-test-cpu")` 注册，直接调用
`ServerArgs(...).check_server_args()` 验证启动参数校验：

1. `outlines + NEXTN / EAGLE / NGRAM` 均抛出 `ValueError`，错误信息包含
   `--grammar-backend outlines` 和 `speculative decoding` 关键字；
2. `outlines + speculative_algorithm=None` 通过校验（不误伤正常 Outlines 用法）；
3. `xgrammar + NEXTN` 与 `llguidance + NEXTN` 通过校验（保留可用组合）；
4. 通过 `prepare_server_args` 走 CLI 解析路径，确认 `--grammar-backend outlines` +
   `--speculative-algorithm NEXTN` 在 `check_server_args()` 阶段被拒绝。

按要求本地 Win11/WSL 不运行 pytest；提交后 push 到 `edidada/ci`，由 EDIDADA CI
（`.github/workflows/edidada-ci.yml`）完成编译、import 和 `base-a-test-cpu` 验证。
