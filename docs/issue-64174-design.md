# Issue #64174 设计文档：暴露 tokenizer 与 API server dispatch 阶段耗时 Prometheus 指标

## 1. 问题描述

上游 issue：[sgl-project/sglang#64174](https://github.com/sgl-project/sglang/issues/64174)

`APIServerReqTimeStats` 已经记录了请求在 tokenizer manager 中经过的关键时间点：

- `created_time`：请求进入 tokenizer manager；
- `tokenize_finish_time`：tokenizer 处理完成；
- `api_server_dispatch_time`：开始向 scheduler 发送请求；
- `api_server_dispatch_finish_time`：向 scheduler 发送请求完成。

这些时间点目前只用于 tracing span 和少量内部元数据，没有暴露成 Prometheus 指标。对于 80k–100k tokens 的长上下文请求，tokenizer 和 API server dispatch 可能耗时数秒并占据 TTFT 的很大部分，但现有 `sglang:time_to_first_token_seconds` 只给出总等待时间，无法把 tokenizer 耗时、API server dispatch 耗时与 scheduler 排队、模型 prefill/forward 耗时区分开。

## 2. 复现与缺口

在启用 `--enable-metrics` 时，`TokenizerMetricsCollector` 注册了 TTFT、ITL、E2E、TPOT 等指标，但没有以下两个阶段耗时指标：

- `sglang:tokenizer_duration_seconds`：`tokenize_finish_time - created_time`
- `sglang:api_server_dispatch_duration_seconds`：`api_server_dispatch_finish_time - api_server_dispatch_time`

因此 Prometheus 面板上只能看到请求端到端的等待，无法判断长上下文场景的延迟主要发生在 tokenizer、API server 入队/派发，还是 scheduler 内部。

## 3. 根因

1. `APIServerReqTimeStats` 只有时间戳字段和各阶段 trace 方法，没有计算 tokenizer 与 dispatch 阶段耗时的方法。
2. `TokenizerMetricsCollector` 没有注册对应 Histogram family，也没有对应的 observe 方法。
3. `TokenizerManager.collect_metrics` 在请求首次输出时构造请求级 labels（包括 `priority` 和请求 `custom_labels`），但没有把已经可用的阶段时间戳写入指标。
4. 健康检查请求使用 `HEALTH_CHECK_*` rid 且 `log_metrics=False`，新增指标必须复用现有语义跳过这些探针请求。
5. Rust frontend 的 metrics fixture 会枚举 `TokenizerMetricsCollector` 注册的全部 family，新增指标后需要同步 fixture，并在 Rust 侧明确标记暂未记录的 family，避免 parity 测试漂移。

## 4. 修复方案

### 4.1 `APIServerReqTimeStats` 增加只读耗时计算

在 `python/sglang/srt/observability/req_time_stats.py` 中新增：

- `get_tokenizer_duration() -> Optional[float]`：仅当 `created_time > 0` 且 `tokenize_finish_time >= created_time` 时返回差值；
- `get_api_server_dispatch_duration() -> Optional[float]`：仅当 `api_server_dispatch_time > 0` 且 `api_server_dispatch_finish_time >= api_server_dispatch_time` 时返回差值。

缺少任一时间戳或时间顺序异常时返回 `None`，避免把 0 或负数写进 Histogram。

### 4.2 `TokenizerMetricsCollector` 注册两个 Histogram

在 `python/sglang/srt/observability/metrics_collector.py` 的 `TokenizerMetricsCollector.__init__` 中注册：

- `sglang:tokenizer_duration_seconds`
- `sglang:api_server_dispatch_duration_seconds`

两者使用 `labelnames=labels.keys()`（即 `model_name`、`engine_type`，以及启用时的 `priority` 和允许的 custom labels），默认 buckets 复用 TTFT 的时间 buckets，足以覆盖长上下文场景中秒级的 tokenizer/派发耗时。

同时增加 `observe_tokenizer_duration` 与 `observe_api_server_dispatch_duration`，通过 `Histogram.labels(**labels).observe(float(value))` 写入观测值。

### 4.3 在请求首次进入 `collect_metrics` 时记录一次

- 在 `ReqState` 增加 `stage_metrics_observed: bool = False`。
- 在 `TokenizerManager.collect_metrics` 构造完请求级 `labels` 后调用 `_observe_request_stage_metrics`：
  - 若 `stage_metrics_observed` 已为真则直接返回，保证流式请求只在首次输出时记录一次；
  - 若请求 `log_metrics=False` 或 rid 是 health check rid，则跳过；
  - 分别读取 tokenizer 与 dispatch 耗时，仅在返回非 `None` 时写入对应 Histogram。
- 继续沿用现有 `custom_labels` 和 `priority` 的 label 组装逻辑，使新指标与 TTFT/E2E 等指标拥有一致的 label 维度。

### 4.4 同步 Rust metrics parity fixture

- 更新 `rust/sglang-server/testdata/tokenizer_metrics.json`，加入两个新 Histogram family 的名称、文档、labelnames 与默认 buckets。
- 在 `rust/sglang-server/src/api_server/core/metrics.rs` 的 `NOT_RECORDED` 中登记这两个 family，并注明 Rust frontend 当前请求路径尚未传递 tokenizer/dispatch 阶段时间戳；后续若在 Rust 侧采集这些时间戳，再迁移为实际记录。

## 5. 测试计划

新增纯 CPU 回归测试：`test/registered/unit/observability/test_tokenizer_stage_metrics.py`，使用 `register_cpu_ci(est_time=2, suite="base-a-test-cpu")` 注册。

覆盖：

1. `TokenizerMetricsCollector` 注册了两个新 Histogram，能够在包含 `priority` 和 custom labels 的 label 集合上写入观测值，并可通过私有 `CollectorRegistry` 校验 `_count` 与 `_sum`。
2. `APIServerReqTimeStats.get_tokenizer_duration` 与 `get_api_server_dispatch_duration` 在时间戳完整、缺失、逆序时的返回值正确。
3. `TokenizerManager.collect_metrics` 首次调用时写入两个阶段指标，streaming 后续输出不重复计数；请求的 `priority` 与 `custom_labels` 正确进入 label。
4. `log_metrics=False` 或 `HEALTH_CHECK_*` rid 的请求不会写入这两个指标。
5. 现有 `test_rust_metrics_fixtures.py` 与更新后的 `tokenizer_metrics.json` 保持一致。

按仓库约束，本地 Win11/WSL 不编译、不运行 pytest/benchmark，只做 `git diff --check`、`python -m py_compile`、JSON 解析与静态断言检查；实际编译、import 和 CPU 单测全部由 GitHub Actions 的 `EDIDADA CI` 验证。
