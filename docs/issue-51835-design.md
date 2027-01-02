# Issue #51835 设计：为 `max_new_tokens` 与 `n` 增加服务端默认上限

- Issue：<https://github.com/sgl-project/sglang/issues/51835>
- 标题：`SGLang: max_new_tokens and n have no server-side upper bounds, so one request can monopolize the scheduler`
- 复核状态：OPEN，无 assignee，无活跃关联 PR（评论中 PR #52454 已关闭且未合并）
- 关联安全公告：GHSA-74p5-rgj8-w57v

## 1. 问题复现与现状

原生 `/generate` 请求会在服务端展开为 `n` 个 scheduler 子请求，并携带每个子请求的 `max_new_tokens` 生成预算。当前默认值存在两个缺口：

1. `python/sglang/srt/environ.py` 中 `SGLANG_MAX_NEW_TOKENS_LIMIT = EnvInt(None)`，未配置时服务端不设默认上限；`SamplingParams.verify()` 只检查 `max_new_tokens >= 0` 与 `min_new_tokens <= max_new_tokens`，因此单个请求可以申请接近整个上下文窗口的生成预算，直到被 scheduler 的上下文长度截断。
2. `SGLANG_MAX_BATCH_REQS_PER_HTTP_REQ = EnvInt(4096)`，`n` 默认最多可展开为 4096 个子请求；虽然 `validate_n()` 会拒绝非整数/越界值，但默认允许的展开规模仍然过大。

纯 CPU 复现（不需要模型权重或 GPU）：

```python
from sglang.srt.environ import envs
from sglang.srt.sampling.sampling_params import SamplingParams

# 当前默认没有上限：100000 也能通过 verify()
assert envs.SGLANG_MAX_NEW_TOKENS_LIMIT.get() is None
SamplingParams(max_new_tokens=100000).verify(vocab_size=32000)

# 当前默认 n 可放大到 4096
assert envs.SGLANG_MAX_BATCH_REQS_PER_HTTP_REQ.get() == 4096
SamplingParams(n=4096).verify(vocab_size=32000)
```

攻击者只需发送一个无需认证的请求，就能同时扩大 scheduler 的等待队列与 decode 预算，使其他用户请求延迟显著上升。

## 2. 根因

1. **缺少默认的生成预算上限**：`SGLANG_MAX_NEW_TOKENS_LIMIT` 默认 `None`，只有显式配置环境变量时 `Scheduler.init_req_max_new_tokens()` 才会裁剪 `max_new_tokens`；请求入口 `SamplingParams.verify()` 不检查该上限。
2. **校验发生在 scheduler 而不是请求边界**：即使 scheduler 后续会裁剪，恶意大值仍会先进入调度队列并参与资源估算；在请求校验阶段直接拒绝可以更早释放资源。
3. **`n` 的默认展开上限过高**：`SGLANG_MAX_BATCH_REQS_PER_HTTP_REQ` 默认 4096，而 OpenAI 兼容端点的 `n` 上限是 128；原生 `/generate` 可以一次膨胀出数千个请求。

## 3. 修复方案

保持现有环境变量语义和 scheduler 裁剪作为兜底，只收紧默认值并在请求校验入口增加拒绝逻辑：

1. `python/sglang/srt/environ.py`
   - 将 `SGLANG_MAX_NEW_TOKENS_LIMIT` 默认值从 `None` 调整为 `4096`；`None`、`0` 或负数仍表示禁用上限（保持原有“非正数禁用”约定）。
   - 将 `SGLANG_MAX_BATCH_REQS_PER_HTTP_REQ` 默认值从 `4096` 调整为 `128`，与 OpenAI 的 `n` 上限对齐；负数仍表示禁用，显式配置仍可放宽。
2. `python/sglang/srt/sampling/sampling_params.py`
   - 在 `SamplingParams.verify()` 的 `max_new_tokens` 校验中读取 `SGLANG_MAX_NEW_TOKENS_LIMIT`；当上限有效（`limit is not None and limit > 0`）且 `max_new_tokens > limit` 时抛出 `ValueError`，错误信息包含上限值和环境变量名，由现有 HTTP 层转换为 400 响应，拒绝发生在请求展开/入队之前。
   - `max_new_tokens is None` 保持允许；`SGLANG_MAX_NEW_TOKENS_LIMIT <= 0` 时保持不限制；scheduler 的裁剪逻辑不变，作为内部调用路径的兜底。
3. `rust/sglang-server/src/message/request.rs`
   - 将 Rust 端 `SGLANG_MAX_BATCH_REQS_PER_HTTP_REQ` 的兜底默认值同步改为 `128`，避免 Python 未注入环境变量时两种服务端默认值不一致；同步调整依赖默认值的 Rust 单测样本规模。
4. 文档
   - 更新 `docs/docs/references/environment_variables.mdx`：说明 `SGLANG_MAX_NEW_TOKENS_LIMIT` 默认 4096、超过时请求在校验阶段被拒绝，非正数禁用。
   - 更新 `docs/docs/basic_usage/sampling_params.mdx`：说明原生 `n` 默认上限为 128，仍可通过 `SGLANG_MAX_BATCH_REQS_PER_HTTP_REQ` 调整或禁用。

## 4. 测试计划

新增纯 CPU 测试 `test/registered/unit/sampling/test_request_resource_bounds.py`，使用 `register_cpu_ci(est_time=3, suite="base-a-test-cpu")` 注册，并保留 `if __name__ == "__main__": unittest.main()`：

1. **默认值**
   - `envs.SGLANG_MAX_NEW_TOKENS_LIMIT.default == 4096`
   - `envs.SGLANG_MAX_BATCH_REQS_PER_HTTP_REQ.default == 128`
2. **`max_new_tokens` 校验**
   - 默认/显式上限 4096 时：`4096` 通过，`4097`、较大值抛出 `ValueError` 且错误信息含 `SGLANG_MAX_NEW_TOKENS_LIMIT` 与上限值；`None` 通过。
   - `override(16)` 时：`16` 通过，`17` 被拒绝。
   - `override(0)` 与 `override(-1)` 时禁用上限：大值通过。
   - 原有负数/`min_new_tokens > max_new_tokens` 校验仍保持生效。
3. **`n` 上限**
   - 默认上限 128 时：`n=1`、`n=128` 通过，`n=129` 被拒绝且错误信息含 `[1, 128]`。
   - `override(4096)` 与 `override(-1)` 保持原有放宽/禁用语义。
4. **CI 验证**
   - 本地 Win11 与 WSL 均不编译、不运行 pytest/benchmark；提交后 push `edidada/ci` 触发 `.github/workflows/edidada-ci.yml` 的 EDIDADA CI，检查 `Compile and install SGLang from source`、`Verify build` 与 `base-a-test-cpu` 全量 CPU 单测（含新增文件日志 `passed: true`）。
