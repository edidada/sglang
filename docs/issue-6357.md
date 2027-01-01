# Issue #6357 阅读笔记：[Bug] The Prometheus metric `avg_request_queue_latency` is not being collected

- Issue 链接：https://github.com/sgl-project/sglang/issues/6357
- 状态：**OPEN**；归档分类：**已有 PR（待评审/待合并）**
- 报告人：`jorgeantonio21`；创建日期：2025-05-16；标签：good first issue
- 关联 PR：#38228（open）

## 1. 问题是什么

一句话概括：[Bug] The Prometheus metric `avg_request_queue_latency` is not being collected

Issue 原文摘要（节选）：

> ### Describe the bug
>
> I have integrate Sglang metrics with Grafana dashboards, and the metric `avg_request_queue_latency` is not currently available, while all the other metrics are being collected. 
>
> The `avg_request_queue_latency` is of importance for understanding the behavior of the system in high load situations.
>
> ### Reproduction
>
> You can query Prometheus metrics at http://localhost:3000/metrics
>
> ### Environment
>
> I have deployed using docker compose:
>
> '''yaml
> sglang:
>     container_name: sglang
>     profiles: [chat_completions_sglang]
>     image: lmsysorg/sglang:latest
>     volumes:
>       - ${HOME}/.cache/huggingface:/root/.cache/huggingface
>     restart: always
>     network_mode: host # required by RDMA
>     privileged: true # required by RDMA
>     environment:
>       HF_TOKEN: ${HF_TOKEN}
>     entrypoint: python3 -m sglang.launch_server
>     command:
>       --model-path ${SGLANG_MODEL_PATH} --tp 8 --enable-dp-attention --dp 8 --trust-remote-code --max-running-requests 128 --enable-metrics
>       --host 0.0.0.0
>       --port 3000
>     ulimits:
>       memlock: -1
>       stack: 67108864
>     ipc:
> …（原文更长，见 Issue 链接）

新手定位：从关联 PR 的改动文件看，相关代码主要在 `python/sglang/srt/managers`、`python/sglang/srt/observability`、`test`。读源码时可以先打开这些文件，再对照下面的 diff 片段。

## 2. 关联 PR 与解决 commit

| PR | 标题 | 状态 | 作者 | 代码改动 |
|---|---|---|---|---|
| [#38228](https://github.com/sgl-project/sglang/pull/38228) | [Fix] observability: Collect avg_request_queue_latency Prometheus metric | OPEN | `Guts1005` | +185 / -0，4 个文件 |

### PR #38228 的 commit

- `30028f8c6712b626a9e36cc8d8947e52be827525` [observability] Collect avg_request_queue_latency Prometheus metric（2026-11-25T22:47:09Z）
- `f08c4ffc7d70e801bbdc51ab7cc7e2795557888c` style(observability): format metrics reporter and tests with isort and ruff（2026-11-25T22:47:39Z）

## 3. 解决的代码是哪些

### PR #38228

| 文件 | 状态 | + | - |
|---|---|---|---|
| `python/sglang/srt/managers/scheduler_components/metrics_reporter.py` | modified | +21 | -0 |
| `python/sglang/srt/observability/metrics_collector.py` | modified | +8 | -0 |
| `test/registered/observability/test_metrics.py` | modified | +1 | -0 |
| `test/registered/unit/observability/test_avg_request_queue_latency.py` | added | +155 | -0 |

改动涉及的函数/类（从 patch 提取）：

- 函数 `_calc_avg_request_queue_latency`（`python/sglang/srt/managers/scheduler_components/metrics_reporter.py`）
- 类 `_RecordingMetric`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 函数 `__init__`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 函数 `labels`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 函数 `set`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 类 `_RecordingSchedulerMetricsCollector`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 类 `TestSchedulerStatsAvgQueueLatency`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 函数 `test_default_value`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 函数 `test_custom_assignment`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 类 `TestMetricsCollectorAvgQueueLatency`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 函数 `test_gauge_registered_and_logged`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 类 `TestCalcAvgRequestQueueLatency`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 函数 `_create_reporter`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 函数 `test_empty_waiting_queue`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 函数 `test_none_waiting_queue`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 函数 `test_requests_with_zero_or_uninitialized_entry_time`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 函数 `test_requests_with_valid_latencies`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 函数 `test_clock_jitter_future_entry_time_clamped`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）
- 函数 `test_mixed_valid_and_invalid_requests`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）

关键 diff 片段（`test/registered/unit/observability/test_avg_request_queue_latency.py`，节选）：

```diff
@@ -0,0 +1,155 @@
+"""Pure-CPU unit tests for sglang:avg_request_queue_latency Prometheus metric.
+
+Verifies:
+1. SchedulerStats defines avg_request_queue_latency defaulting to 0.0.
+2. SchedulerMetricsCollector registers and logs sglang:avg_request_queue_latency.
+3. SchedulerMetricsReporter._calc_avg_request_queue_latency computes the mean
+   waiting queue latency without allocating intermediate lists (O(1) memory).
+4. Edge cases: empty queue, zero entry_times, clock jitter/future timestamps,
+   and mixed valid/invalid requests.
+"""
+
+import time
+import unittest
+from types import SimpleNamespace
+
+from sglang.test.ci.ci_register import register_cpu_ci
+
+register_cpu_ci(est_time=2, suite="base-a-test-cpu")
+
+from sglang.srt.managers.scheduler_components.metrics_reporter import (
+    SchedulerMetricsReporter,
+)
+from sglang.srt.observability.metrics_collector import (
+    SchedulerMetricsCollector,
+    SchedulerStats,
+)
+from sglang.srt.runtime_context import get_context
+
+
+class _RecordingMetric:
+    """Mock metric to capture label calls and gauge sets."""
```

## 4. 核心修复思路

PR #38228（当前为 OPEN，尚未合并）：

PR 作者说明（节选）：

> Closes #6357
>
> ### Motivation
> The Prometheus gauge `sglang:avg_request_queue_latency` was previously defined in earlier iterations but was omitted when scheduler metrics were refactored into `SchedulerMetricsReporter`. As a result, operators monitoring queue delays could not observe average waiting queue latency.
>
> ### Changes
> 1. **Collector Registration (`python/sglang/srt/observability/metrics_collector.py`)**:
>    - Added `avg_request_queue_latency: float = 0.0` to `SchedulerStats`.
>    - Registered `sglang:avg_request_queue_latency` Gauge with `multiprocess_mode="mostrecent"`.
>    - Logged the gauge value inside `SchedulerMetricsCollector.log_stats`.
>
> 2. **Scheduler Reporter (`python/sglang/s
> …（原文更长，见 Issue 链接）

阅读提示：改动集中在 函数 `_calc_avg_request_queue_latency`（`python/sglang/srt/managers/scheduler_components/metrics_reporter.py`）、类 `_RecordingMetric`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）、函数 `__init__`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）、函数 `labels`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）、函数 `set`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）、类 `_RecordingSchedulerMetricsCollector`（`test/registered/unit/observability/test_avg_request_queue_latency.py`）；并配套修改/新增测试 `test/registered/observability/test_metrics.py`、`test/registered/unit/observability/test_avg_request_queue_latency.py`；结合 PR 描述的复现路径与修复点，可以按“触发条件 → 状态/参数修正 → 回归测试”的顺序理解。
该 PR 仍处于待评审/待合并状态，修复思路与是否最终被采纳以 PR 讨论和最终合并结果为准。

## 5. 测试方式与结果

PR #38228 改动的测试文件：

- `test/registered/observability/test_metrics.py`
- `test/registered/unit/observability/test_avg_request_queue_latency.py`

PR #38228 描述里提到的测试命令/入口（原文节选）：

- `- Registered `"sglang:avg_request_queue_latency"` in `test/registered/observability/test_metrics.py`.`
- `- Ran pure-CPU unit tests: `python3 test/registered/unit/observability/test_avg_request_queue_latency.py` (9/9 tests pass).`
- `- Ran regression suite: `python3 test/registered/unit/observability/test_stat_loggers_di.py` (14/14 tests pass).`

结果：PR 当前 **OPEN**，尚无合并结论；测试是否通过以 PR 页面 Checks 为准，本文不把“已有 PR”等同于“已验证解决”。

## 6. 面向 SGLang 新手的 Python 特性

### 类型注解（type hints）（本次出现在 `python/sglang/srt/managers/scheduler_components/metrics_reporter.py`）

类型注解不会改变运行时行为，但能让 IDE、mypy 和读者快速确认参数与返回值形状；SGLang 的核心路径大量依赖注解说明张量、配置和可选参数。

```python
def normalize(xs: list[int], scale: float = 1.0) -> list[float]:
    return [x * scale for x in xs]
```

### 类、继承与 super()（本次出现在 `test/registered/unit/observability/test_avg_request_queue_latency.py`）

SGLang 用类组织后端、模型和调度器；子类通过继承复用接口，用 `super().__init__()` 调用父类初始化。读代码时先找基类，再看子类覆盖了哪些方法。

```python
class Base:
    def run(self):
        return "base"

class Child(Base):
    def run(self):
        return super().run() + "+child"
```

### 特殊方法与属性（dunder / @property）（本次出现在 `test/registered/unit/observability/test_avg_request_queue_latency.py`）

以双下划线包围的“魔术方法”会接入 Python 协议（构造、长度、迭代、字符串表示等）；`@property` 可把方法伪装成属性做只读访问或延迟计算。

```python
class Box:
    def __init__(self, items):
        self._items = items

    @property
    def size(self) -> int:
        return len(self._items)
```

### 函数参数解包（*args / **kwargs）（本次出现在 `test/registered/unit/observability/test_avg_request_queue_latency.py`）

`*args` 收集位置参数为元组，`**kwargs` 收集关键字参数为字典，调用时又可以用 `*` / `**` 解包展开，是适配层转发参数的常用写法。

```python
def wrap(fn, *args, **kwargs):
    return fn(*args, **kwargs)
```
