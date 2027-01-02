# Issue #45841 设计：max_new_tokens 是输出上限，不应预留整个上下文窗口

## 问题复现

- Issue: https://github.com/sgl-project/sglang/issues/45841
- 标题: `[Feature] Treat max_tokens as an upper bound when the prompt fits the context`
- 状态复核: OPEN，无 assignee，`closedByPullRequestsReferences` 为空，无 `docs/issue-45841.md`。历史参考 PR #51454 已于 2026-12-23 因批量清理关闭且未合入，当前没有覆盖该 issue 的活跃 open PR。
- 历史跳过记录里 #51454 曾被标为 OPEN；本轮重新复核时确认它已 CLOSED，因此该 issue 重新满足候选条件。

场景：`--context-length 2048`，prompt 已 tokenize 为 1929 tokens，请求带 `max_new_tokens=1000`。prompt 本身完全能放进上下文窗口，但当前 `TokenizerManager._validate_one_request` 检查 `input_token_num + max_new_tokens > max_req_len` 后直接抛出 `ValueError`，HTTP 层返回 400：

```
Requested token count exceeds the model's maximum context length.
This model's maximum context length is 2048 tokens on this server.
You requested a total of 2929 tokens: 1929 tokens from the input messages and
1000 tokens for the completion.
```

这不是调度器的规则。`Scheduler.init_req_max_new_tokens` 已在请求入队时把输出预算 clamp 到剩余窗口（同时受 KV 容量与 `SGLANG_MAX_NEW_TOKENS_LIMIT` 约束）；未显式传 `max_new_tokens` 的请求本来就依赖这个 clamp。问题只在前端：客户端习惯把 `max_tokens` / `max_completion_tokens` 当作“最大可生成 token 数”的上限（OpenAI API 语义），不传或传固定上限都不应该等价于“为输出预留整个窗口”。

## 根因

`python/sglang/srt/managers/tokenizer_manager.py` 的 `_validate_one_request` 把两个本应分开的约束混在一起：

1. **prompt 能否放进窗口**：由 `max_req_input_len` 检查，超长时返回 400（`--allow-auto-truncate` 开启时才截断 prompt）。这条必须保留。
2. **输出预算上限**：`max_new_tokens` 是“最多生成多少”的上限，不是对窗口的预留。现有代码却用 `max_new_tokens > self.max_req_len - input_token_num` 判断，把任何“prompt + 上限”超过窗口的请求都当作非法请求拒绝，导致：
   - prompt 接近窗口时，即使上限完全符合 API 语义也被 400 拒绝；
   - `max_new_tokens` 只在“整个上下文窗口都放不下”（`max_new_tokens > max_req_len`）时才是必然不合理的值；
   - `--allow-auto-truncate` 反而承担了“把 cap 压小”的职责，而没有只负责截断输入/兼容既有行为。

## 修复方案

只调整 Python 前端 `TokenizerManager._validate_one_request` 的长度校验，不改调度器已有的 clamp 逻辑：

1. **保留 prompt 校验**：`get_input_length_error` 行为不变，prompt 本身超出 `max_req_input_len` 仍返回 400；`--allow-auto-truncate` 下仍按原逻辑截断输入。
2. **新增 cap 的整窗校验**：当 `validate_total_tokens` 开启且请求显式给出 `max_new_tokens` 时，只有当 `max_new_tokens > self.max_req_len` 才抛出 `ValueError`，错误文案明确说明 `max_new_tokens is too large: <n>. This model supports at most <max_req_len> completion tokens.`。上限恰好等于整个窗口仍允许（prompt 会进一步限制实际可生成量）。
3. **不再按剩余窗口拒绝 cap**：当 prompt 放得下、但 `max_new_tokens` 超过 `max_req_len - input_token_num` 且不超过 `max_req_len` 时，保持请求里的 `max_new_tokens` 不变并放行，由 `Scheduler.init_req_max_new_tokens` 在入队时 clamp 到剩余窗口；`finish_reason=length` 等截断语义仍由现有调度器负责。
4. **`--allow-auto-truncate` 兼容**：在该模式且 `validate_total_tokens` 开启时，仍可按原逻辑在前端把超过剩余窗口的 `max_new_tokens` clamp 到 `max(0, max_req_len - input_token_num)` 并记录 warning；但 cap 超过整个窗口时同样在 clamp 之前以 `max_new_tokens is too large` 拒绝（与默认模式一致）。
5. **`validate_total_tokens=False` 兼容**：用于避免触碰聊天/评测等已有请求路径的后端开关继续跳过上述 total-token 校验，行为保持不变。

## 测试计划

新增 `test/registered/unit/managers/test_tokenizer_manager_max_new_tokens_budget.py`，使用 `register_cpu_ci(est_time=2, suite="base-a-test-cpu")` 注册，纯 CPU 构造轻量 `TokenizerManager.__new__` 实例（无 GPU、无模型加载、无网络）直接调用 `_validate_one_request`：

1. prompt 接近窗口（例如 `max_req_len=100`、prompt 长度 96、`num_reserved_tokens=0`）且 `max_new_tokens=20`（96+20 > 100，但 20 <= 100）时，默认模式不抛错且 `sampling_params["max_new_tokens"]` 保持 20，交给调度器 clamp；
2. 同上请求在 `allow_auto_truncate=True` 时保持既有行为，前端把 cap clamp 为 `4`；
3. `max_new_tokens == max_req_len` 允许通过且值不变；
4. `max_new_tokens > max_req_len`（如 101）在默认和 `allow_auto_truncate=True` 两种模式下都抛出包含 `max_new_tokens is too large` 与窗口上限的 `ValueError`；
5. prompt 本身超过 `max_req_input_len` 时仍按 prompt 校验抛出 400 语义的 `ValueError`，证明没有放宽输入约束；
6. `max_new_tokens=None` 与 `validate_total_tokens=False` 路径保持放行。

本地不编译、不运行 pytest/benchmark；提交后推送 `edidada/ci` 触发 EDIDADA CI，由 `base-a-test-cpu` 执行验证。
