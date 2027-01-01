# Issue #5979 阅读笔记：[Feature] Add KV cache usage prometheus metrics

- Issue 链接：https://github.com/sgl-project/sglang/issues/5979
- 状态：**OPEN**；归档分类：**已有 PR（待评审/待合并）**
- 报告人：`jorgeantonio21`；创建日期：2025-05-02；标签：good first issue
- 关联 PR：#34714（open）

## 1. 问题是什么

一句话概括：[Feature] Add KV cache usage prometheus metrics

Issue 原文摘要（节选）：

> ### Motivation
>
> It would be great to track prometheus metrics for KV cache utilization.
>
> ### Related resources
>
> vLLM already offers KV cache utilization prometheus metrics, see [here](https://docs.vllm.ai/en/stable/serving/metrics.html), at `vllm:gpu_cache_usage_perc`.

新手定位：从关联 PR 的改动文件看，相关代码主要在 `docs`、`python/sglang/srt/managers`、`python/sglang/srt/observability`、`test`。读源码时可以先打开这些文件，再对照下面的 diff 片段。

## 2. 关联 PR 与解决 commit

| PR | 标题 | 状态 | 作者 | 代码改动 |
|---|---|---|---|---|
| [#34714](https://github.com/sgl-project/sglang/pull/34714) | [Metrics] Add kv_cache_usage_perc Prometheus gauge (#5979) | OPEN | `chen3082` | +103 / -1，5 个文件 |

### PR #34714 的 commit

- `fb740d418ce8b45a7dea130e26665f4768257aac` [Metrics] Add kv_cache_usage_perc Prometheus gauge (#5979)（2026-08-13T08:02:57Z）
- `e0a7d4971a7cb02d539f53787402c279943e7990` Merge branch 'main' into feat/kv-cache-usage-perc-metric（2026-08-13T08:46:32Z）
- `2af907816a6104147eb6b2b258f0635b17334b8e` Merge branch 'main' into feat/kv-cache-usage-perc-metric（2026-08-17T06:13:19Z）
- `ff2c9db12ac48866e49fd0be273d26b89a646473` Merge branch 'main' into feat/kv-cache-usage-perc-metric（2026-08-18T03:41:38Z）
- `dce3c132c939d39ba29f3f9b10133e2d64516601` Merge branch 'main' into feat/kv-cache-usage-perc-metric（2026-09-12T07:06:55Z）
- `9de756d7b478d1120cbd45d1e24cba42d9c22ea4` [Metrics] Add unit tests for kv_cache_usage_perc pool semantics（2026-09-12T07:26:09Z）
- `3fdbd6f27501bd0e1eb83651a86f99e0e1e2f796` Merge branch 'main' into feat/kv-cache-usage-perc-metric（2026-09-13T16:07:02Z）
- `143f784c5fa84c74abb6e41d069e51e491977baf` Merge branch 'main' into feat/kv-cache-usage-perc-metric（2026-09-13T23:27:47Z）
- 其余 3 个提交见 PR 页面。

## 3. 解决的代码是哪些

### PR #34714

| 文件 | 状态 | + | - |
|---|---|---|---|
| `docs/docs/references/production_metrics.mdx` | modified | +3 | -0 |
| `python/sglang/srt/managers/scheduler_components/pool_stats_observer.py` | modified | +2 | -1 |
| `python/sglang/srt/observability/metrics_collector.py` | modified | +10 | -0 |
| `test/registered/observability/test_metrics.py` | modified | +1 | -0 |
| `test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py` | added | +87 | -0 |

改动涉及的函数/类（从 patch 提取）：

- 函数 `_stats_for`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）
- 函数 `_plain`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）
- 函数 `_hybrid_swa`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）
- 函数 `_with_mamba`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）
- 类 `TestKvCacheUsagePercSemantics`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）
- 函数 `test_plain_equals_full_usage`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）
- 函数 `test_hybrid_swa_full_dominant`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）
- 函数 `test_hybrid_swa_swa_dominant`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）
- 函数 `test_hybrid_ssm_excludes_mamba`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）
- 函数 `test_hybrid_swa_ssm_excludes_mamba`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）
- 函数 `test_unrounded`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）

关键 diff 片段（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`，节选）：

```diff
@@ -0,0 +1,87 @@
+from sglang.test.ci.ci_register import register_cpu_ci
+from sglang.test.test_utils import CustomTestCase, maybe_stub_sgl_kernel
+
+maybe_stub_sgl_kernel()
+
+from sglang.srt.managers.scheduler_components.pool_stats_observer import PoolStats
+from sglang.srt.observability.metrics_collector import SchedulerStats
+
+register_cpu_ci(est_time=5, suite="base-a-test-cpu")
+
+
+def _stats_for(pool_stats: PoolStats) -> SchedulerStats:
+    stats = SchedulerStats()
+    pool_stats.update_scheduler_stats(stats)
+    return stats
+
+
+def _plain(full_usage: float) -> PoolStats:
+    return PoolStats(
+        full_num_used=int(full_usage * 1000),
+        full_token_usage=full_usage,
+        full_available_size=1000 - int(full_usage * 1000),
+        full_evictable_size=0,
+    )
+
+
+def _hybrid_swa(full_usage: float, swa_usage: float) -> PoolStats:
+    return PoolStats(
+        full_num_used=int(full_usage * 1000),
+        full_token_usage=full_usage,
+        full_available_size=1000 - int(full_usage * 1000),
```

## 4. 核心修复思路

PR #34714（当前为 OPEN，尚未合并）：

PR 作者说明（节选）：

> ## Motivation
>
> Fixes #5979 — users migrating from vLLM expect a Prometheus gauge for KV cache utilization (`vllm:gpu_cache_usage_perc`); SGLang currently has no KV-cache-only gauge.
>
> Three earlier attempts (#20158, #22612, #27701) all exposed `stats.token_usage` under a new name and stalled for the same reason:
>
> - `token_usage` is `max(full, swa, mamba)` — the scheduler's *bottleneck* signal. On hybrid SSM models (Qwen3-Next, Kimi Linear) it reports Mamba state-pool pressure as "KV cache usage" (flagged by Codex review on #27701).
> - Aliasing an existing value adds no information — #20158 was closed after review for exactly this.
>
> Design discussed in https://github.com/sgl-project/sglang/issu
> …（原文更长，见 Issue 链接）

阅读提示：改动集中在 函数 `_stats_for`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）、函数 `_plain`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）、函数 `_hybrid_swa`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）、函数 `_with_mamba`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）、类 `TestKvCacheUsagePercSemantics`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）、函数 `test_plain_equals_full_usage`（`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）；并配套修改/新增测试 `test/registered/observability/test_metrics.py`、`test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`；结合 PR 描述的复现路径与修复点，可以按“触发条件 → 状态/参数修正 → 回归测试”的顺序理解。
该 PR 仍处于待评审/待合并状态，修复思路与是否最终被采纳以 PR 讨论和最终合并结果为准。

## 5. 测试方式与结果

PR #34714 改动的测试文件：

- `test/registered/observability/test_metrics.py`
- `test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`

PR #34714 描述里提到的测试命令/入口（原文节选）：

- `- `test/registered/observability/test_metrics.py`: register the metric in `essential_metrics`

结果：PR 当前 **OPEN**，尚无合并结论；测试是否通过以 PR 页面 Checks 为准，本文不把“已有 PR”等同于“已验证解决”。

## 6. 面向 SGLang 新手的 Python 特性

### 类型注解（type hints）（本次出现在 `python/sglang/srt/observability/metrics_collector.py`）

类型注解不会改变运行时行为，但能让 IDE、mypy 和读者快速确认参数与返回值形状；SGLang 的核心路径大量依赖注解说明张量、配置和可选参数。

```python
def normalize(xs: list[int], scale: float = 1.0) -> list[float]:
    return [x * scale for x in xs]
```

### 类、继承与 super()（本次出现在 `test/registered/unit/managers/scheduler_components/test_pool_stats_kv_usage.py`）

SGLang 用类组织后端、模型和调度器；子类通过继承复用接口，用 `super().__init__()` 调用父类初始化。读代码时先找基类，再看子类覆盖了哪些方法。

```python
class Base:
    def run(self):
        return "base"

class Child(Base):
    def run(self):
        return super().run() + "+child"
```

### 异常处理（try / except / raise）（SGLang 通用基础，本次 diff 未直接出现）

Python 用异常表达错误路径；`raise` 抛出异常，`except` 捕获并处理，`finally` 无论是否异常都会执行。排查 SGLang 报错时先看异常类型和 traceback 最后一层。

```python
def parse_port(text: str) -> int:
    try:
        port = int(text)
    except ValueError as exc:
        raise ValueError(f"bad port: {text!r}") from exc
    return port
```
