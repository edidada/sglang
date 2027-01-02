# Issue #54272 设计：可配置的 Gumbel 水印上下文预算

- Issue：<https://github.com/sgl-project/sglang/issues/54272>
- 标题：`[Feature] Gumbel watermarking stops after 4096 distinct contexts`
- 复核状态：OPEN，无 assignee，无活跃关联 PR（历史 PR #54372 已关闭且未合并）

## 1. 问题复现与现状

Aaronson-Gumbel 水印要求每个请求记录已经强制水印过的**不同上下文哈希**，用于避免同一上下文被反复强制同一 token。当前实现把这个数量硬编码为 `MAX_WATERMARKED_CONTEXTS_PER_REQUEST = 4096`：

- `python/sglang/srt/sampling/watermarking/config.py` 只允许 `--watermark-config` 中出现既有字段，没有配置上下文预算的入口。
- `gumbel/state.py::WatermarkState.__init__` 把每请求历史表宽度固定为 `min(max_contexts_per_req, 4096)`；`_new_context_mask` / `_record_contexts` 在达到该宽度后静默停止水印。
- `gumbel/adapter.py::_committed_context_hashes` 重建被 retract/PD decode 请求的历史时同样硬编码最多 4096 条。
- `gumbel/detector.py::WatermarkDetector` 的 `max_contexts` 默认 4096，但校验上限也是 4096；一调用快捷函数 `detect()` 还不能传入该参数。
- 参考检测服务 `examples/watermark/detection_server.py` 只能通过命令行 `--max-contexts` 覆盖，不会读取同一个 `--watermark-config`。

复现方式（CPU，可直接检查状态张量宽度）：

```python
from sglang.srt.arg_groups.fields.exec_ import ExecFeatures
from sglang.srt.sampling.watermarking.gumbel import adapter

features = ExecFeatures()  # 没有 watermark_max_contexts 字段
state = adapter.make_engine(
    features,
    max_num_reqs=1,
    max_contexts_per_req=8192,
    vocab_size=16,
    device="cpu",
).state
assert state.watermarked_context_hashes.shape == (1, 4096)  # 无法超过 4096
```

长 agentic 请求生成远超 4096 个不同上下文时，4096 之后的所有位置都会悄悄退回普通采样，尾部不再携带水印信号。与此同时，`WatermarkDetector` 也会拒绝大于 4096 的 `max_contexts`，生成端和检测端无法同步提高预算。

## 2. 根因

1. **预算不是配置项**：`WatermarkServerConfig`、`ExecFeatures` 均没有 `max_contexts` 字段，`--watermark-config` 会以“unknown fields”拒绝它。
2. **状态表宽度被常量截断**：`WatermarkState` 只接收 token-pool 行宽 `max_contexts_per_req`，再固定与 4096 取最小值，调用方无法提高该上限。
3. **重建与握手也使用常量**：`_committed_context_hashes` 的重建上限、`handoff_settings` 的 PD 一致性比较都没有把可配置的有效预算纳入。
4. **检测端校验写死上限**：`WatermarkDetector` 使用 `_validate_int_range(..., 4096)`，且 `detect()` 没有 `max_contexts` 参数，检测端无法匹配更大的生成预算。

## 3. 修复方案

保持默认预算 4096 不变，增加显式的正整数配置 `max_contexts`，并让生成、重建、PD 握手与检测共享同一个有效预算概念：

### 3.1 配置与参数解析

- `config.py`：
  - 引入 `DEFAULT_MAX_CONTEXTS = 4096`，保留 `MAX_WATERMARKED_CONTEXTS_PER_REQUEST = DEFAULT_MAX_CONTEXTS` 作为兼容别名。
  - 新增 `validate_max_contexts(value)`：只接受非 bool 的正整数，否则抛 `WatermarkConfigError`（`ValueError` 子类）。
  - `WatermarkServerConfig` 增加 `max_contexts: int | None = None`，加入 `_GUMBEL_CONFIG_FIELDS` 与 `__repr__`，在 `load_watermark_config()` 中校验该字段；其他算法传入该字段会被现有算法字段白名单拒绝。
- `arg_groups/fields/exec_.py` + `field_order.py`：
  - `ExecFeatures` 增加内部可解析字段 `watermark_max_contexts`，默认 `DEFAULT_MAX_CONTEXTS`，由 `handle_watermark_config()` 自动从 `config.max_contexts` 映射（无需新增 CLI 参数）。
  - 更新 `watermark_config` 字段帮助文本以列出 `max_contexts`。

### 3.2 运行时状态与重建

- `gumbel/state.py`：
  - `WatermarkState.__init__` 增加 `max_contexts: int = DEFAULT_MAX_CONTEXTS`。
  - 历史容量改为 `min(max_contexts_per_req, validate_max_contexts(max_contexts))`，仍然不会超过 token-pool 行宽，默认 4096 行为完全不变。
  - 后续 `context_history_positions`、mask 与记录逻辑都依赖张量宽度，无需额外分支。
- `gumbel/adapter.py`：
  - `make_engine` 把 `features.watermark_max_contexts` 传给 `WatermarkState`。
  - `_committed_context_hashes` 的截断上限改为 `features.watermark_max_contexts`，并在 `init_from_prompt` 中自动按历史表宽度裁剪。
  - `handoff_settings` 增加实际有效预算 `state.watermarked_context_hashes.shape[1]`，使 PD 两端在裁剪到各自 pool 行宽后比较真正生效的预算。
  - `check_server_args` 调用 `validate_max_contexts(cfg.watermark_max_contexts)`。

### 3.3 检测端与示例

- `gumbel/detector.py`：
  - `WatermarkDetector` 默认使用 `DEFAULT_MAX_CONTEXTS`，`max_contexts` 改用 `validate_max_contexts`，允许正整数并支持 >4096。
  - 顶层 `detect()` 增加 `max_contexts: int = DEFAULT_MAX_CONTEXTS` 并传入检测器。
- `examples/watermark/detection_server.py`：
  - `--max-contexts` 默认改为 `None`：显式传值时作为覆盖，否则读取 `--watermark-config` 的 `max_contexts`，再回退 `DEFAULT_MAX_CONTEXTS`。
- 同步更新 `docs/docs/advanced_features/text_watermarking.mdx`、`docs/docs/advanced_features/server_arguments.mdx`、`python/sglang/srt/sampling/watermarking/README.md` 与示例 README，说明有效预算、4096 默认值、按 pool 行宽裁剪及内存/扫描开销。

## 4. 测试计划

新增纯 CPU 测试 `test/registered/unit/sampling/test_gumbel_context_budget.py`，使用 `register_cpu_ci(est_time=5, suite="base-a-test-cpu")` 注册，并保留 `if __name__ == "__main__": unittest.main()`：

1. **配置解析与参数解析**：
   - `load_watermark_config` 接受正整数 `max_contexts`，拒绝 0、负数、bool、字符串；
   - `handle_watermark_config` 把 JSON 中的 `max_contexts` 解析到 `ServerArgs.watermark_max_contexts` 并覆盖默认值；`synthid` 算法仍拒绝该字段。
2. **状态容量与裁剪**：
   - 默认 `ExecFeatures()` + pool 行宽 8192 → 历史宽度 4096；
   - 配置 `max_contexts=2` + 行宽 32 → 宽度 2；
   - 配置 `max_contexts=8192` + 行宽 16384 → 宽度 8192；
   - 配置 `max_contexts=8192` + 行宽 32 → 仍裁剪到 32。
3. **PD 握手比较有效预算**：
   - `(budget=8192, width=4096)` 与 `(budget=4096, width=8192)` 的 `handoff_settings()` 相同；
   - 有效预算不同（8192/8192 vs 4096/8192，或 2048/4096）时不同。
4. **跨 4096 的重建与强制行为**：
   - 构造 `budget=4100` 的配置，重建一个 4100 条输出的请求历史，验证 `_committed_context_hashes` 返回 `budget - 1`（因首尾重复上下文）；
   - 将历史写入 `WatermarkState`，在 CPU 上调用 `force()` 确认第 4100 个上下文仍被强制水印，append 后再次 `force()` 不再修改 logits，且 `num_watermarked_contexts == budget`。
5. **检测器突破 4096**：
   - `WatermarkDetector("1", context_window=1, max_contexts=4100)` 接受大于 4096 的预算，`detect_tokens` 扫描到 4100 个不同上下文并设置 `prefix_limit_reached=True`；默认检测器仍止于 4096；非法 `max_contexts` 抛 `ValueError`。
6. **兼容既有测试桩**：
   - 更新 `test/registered/kernels/ops/sampling/test_watermark_state.py` 的 `_FEATURES` SimpleNamespace，补充 `watermark_max_contexts=4096`，避免 `build_prefill` / PD seed 测试访问缺失属性。

验证方式：不在本地 Win11/WSL 运行 pytest 或编译；提交后推送 `edidada/ci` 触发 `.github/workflows/edidada-ci.yml`（EDIDADA CI），由 CI 的 compile、build/import 与 `base-a-test-cpu` 全量 CPU 单测验证。
