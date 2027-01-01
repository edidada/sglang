# Issue #2271 阅读笔记：[Kernel] Optimize triton decoding kernels for long context

- Issue 链接：https://github.com/sgl-project/sglang/issues/2271
- 状态：**OPEN**；归档分类：**已有 PR（待评审/待合并）**
- 报告人：`merrymercy`；创建日期：2024-11-30；标签：good first issue, help wanted, high priority
- 关联 PR：#35801（open）

## 1. 问题是什么

一句话概括：[Kernel] Optimize triton decoding kernels for long context

Issue 原文摘要（节选）：

> We noticed the current triton decoding kernel is very slow on long context. This is due to a missing flash decoding like optimization.
>
> ## Reproduce
> We test the decoding speed with a context length of 200 and 2,000.
>
> triton backend: The decoding speed drops from 147.64 token/s to 126.41 token/s
> '''
> $ python3 -m sglang.bench_offline_throughput --model meta-llama/Llama-3.1-8B-Instruct --dataset-name random --num-prompt 1 --random-input 128 --random-output 2048 --random-range 1 --attention-backend triton
>
> [2024-11-30 05:10:04 TP0] Decode batch. #running-req: 1, #token: 234, token usage: 0.00, gen throughput (token/s): 147.64, #queue-req: 0
> ... 
> [2024-11-30 05:10:18 TP0] Decode batch. #running-req: 1, #token: 2154, token usage: 0.00, gen throughput (token/s): 126.41, #queue-req: 0
> '''
>
> flashinfer backend: The decoding speed only drops from 144.17 token/s to 143.35 token/s
> '''
> $ python3 -m sglang.bench_offline_throughput --model meta-llama/Llama-3.1-8B-Instruct --dataset-name random --num-prompt 1 --random-input 128 --random-output 2048 --random-range 1
>
> [2024-11-30 05:11:40 TP0] Decode b
> …（原文更长，见 Issue 链接）

新手定位：从关联 PR 的改动文件看，相关代码主要在 `benchmark`、`python/sglang/kernels/ops`、`test`。读源码时可以先打开这些文件，再对照下面的 diff 片段。

## 2. 关联 PR 与解决 commit

| PR | 标题 | 状态 | 作者 | 代码改动 |
|---|---|---|---|---|
| [#35801](https://github.com/sgl-project/sglang/pull/35801) | [Kernel] Optimize Triton decode attention with hardware-aware dynamic Split-K scaling (#2271) | OPEN | `LastTensor` | +474 / -11，3 个文件 |

### PR #35801 的 commit

- `ffa86ddd7f0bd133cefb3d4f2b79b41b19d1501f` [Kernel] feat: optimize triton decode attention with hardware-aware dynamic Split-K scaling (#2271)（2026-10-12T04:07:26Z）

## 3. 解决的代码是哪些

### PR #35801

| 文件 | 状态 | + | - |
|---|---|---|---|
| `benchmark/kernels/attention/bench_triton_decode_splitk.py` | added | +240 | -0 |
| `python/sglang/kernels/ops/attention/metadata.py` | modified | +22 | -11 |
| `test/registered/attention/test_dynamic_split_triton_decode.py` | added | +212 | -0 |

改动涉及的函数/类（从 patch 提取）：

- 函数 `get_num_kv_splits_triton_legacy`（`benchmark/kernels/attention/bench_triton_decode_splitk.py`）
- 函数 `benchmark_real_triton_decode`（`benchmark/kernels/attention/bench_triton_decode_splitk.py`）
- 函数 `run_full_benchmark`（`benchmark/kernels/attention/bench_triton_decode_splitk.py`）
- 函数 `torch_eager_decode_attention`（`test/registered/attention/test_dynamic_split_triton_decode.py`）
- 函数 `test_dynamic_split_k_decode_accuracy`（`test/registered/attention/test_dynamic_split_triton_decode.py`）
- 函数 `test_dynamic_split_k_progression_and_cap`（`test/registered/attention/test_dynamic_split_triton_decode.py`）

关键 diff 片段（`benchmark/kernels/attention/bench_triton_decode_splitk.py`，节选）：

```diff
@@ -0,0 +1,240 @@
+"""A/B Benchmark: Baseline (Legacy Log2) vs Dynamic Chunk-Driven (Ours).
+
+Calls real SGLang Triton Decode Kernels (_decode_grouped_att_m_fwd +
+_decode_softmax_reducev_fwd) to measure latency across context lengths under
+both production default cap (max_kv_splits=8) and high cap (max_kv_splits=32).
+"""
+
+import math
+
+import torch
+import triton
+import triton.language as tl
+
+from sglang.kernels.ops.attention.decode_attention import decode_attention_fwd_grouped
+from sglang.kernels.ops.attention.metadata import get_num_kv_splits_triton
+
+
+@triton.jit
+def get_num_kv_splits_triton_legacy(
+    num_kv_splits_ptr,
+    seq_lens_ptr,
+    num_seq,
+    num_group,
+    num_head,
+    num_kv_head,
+    max_kv_splits,
+    device_core_count,
+    MAX_NUM_SEQ: tl.constexpr,
+):
+    """Original legacy heuristic log2 split calculation from SGLang main."""
+    offs_seq = tl.arange(0, MAX_NUM_SEQ)
```

## 4. 核心修复思路

PR #35801（当前为 OPEN，尚未合并）：

PR 作者说明（节选）：

> ### Motivation
> Fixes #2271
>
> Previously, `get_num_kv_splits_triton` used a heuristic log2 scaling hack (`# NOTE: this is a hack to let num_kv_split grows up with seqlen gradually`). On short-to-medium sequence lengths (256 ~ 1024 tokens), it excessively over-split the KV cache (e.g., allocating up to 29 splits for 256 tokens on 114 SM GPUs), causing massive Stage-2 Softmax reduction overhead.
>
> This PR introduces a mathematically unified, continuous chunk-driven (256 tokens) and SM-capacity bounded Split-K model that:
> 1. **Eliminates short-context reduction overhead**: Automatically allocates `1 split` for 256 tokens (zero reduction overhead) and scales smoothly (`1 -> 2 -> 4 -> 8`).
> 2. **Boun
> …（原文更长，见 Issue 链接）

阅读提示：改动集中在 函数 `get_num_kv_splits_triton_legacy`（`benchmark/kernels/attention/bench_triton_decode_splitk.py`）、函数 `benchmark_real_triton_decode`（`benchmark/kernels/attention/bench_triton_decode_splitk.py`）、函数 `run_full_benchmark`（`benchmark/kernels/attention/bench_triton_decode_splitk.py`）、函数 `torch_eager_decode_attention`（`test/registered/attention/test_dynamic_split_triton_decode.py`）、函数 `test_dynamic_split_k_decode_accuracy`（`test/registered/attention/test_dynamic_split_triton_decode.py`）、函数 `test_dynamic_split_k_progression_and_cap`（`test/registered/attention/test_dynamic_split_triton_decode.py`）；并配套修改/新增测试 `test/registered/attention/test_dynamic_split_triton_decode.py`；结合 PR 描述的复现路径与修复点，可以按“触发条件 → 状态/参数修正 → 回归测试”的顺序理解。
该 PR 仍处于待评审/待合并状态，修复思路与是否最终被采纳以 PR 讨论和最终合并结果为准。

## 5. 测试方式与结果

PR #35801 改动的测试文件：

- `test/registered/attention/test_dynamic_split_triton_decode.py`

PR #35801 描述里提到的测试命令/入口（原文节选）：

- `- `test/registered/attention/test_dynamic_split_triton_decode.py`: Registered CI CUDA test suite validating FP32 eager parity and progression/cap assertions across `max_kv_splits` in `[8, 32]`.`
- `pytest test/registered/attention/test_dynamic_split_triton_decode.py -v`

结果：PR 当前 **OPEN**，尚无合并结论；测试是否通过以 PR 页面 Checks 为准，本文不把“已有 PR”等同于“已验证解决”。

## 6. 面向 SGLang 新手的 Python 特性

### 类型注解（type hints）（本次出现在 `benchmark/kernels/attention/bench_triton_decode_splitk.py`）

类型注解不会改变运行时行为，但能让 IDE、mypy 和读者快速确认参数与返回值形状；SGLang 的核心路径大量依赖注解说明张量、配置和可选参数。

```python
def normalize(xs: list[int], scale: float = 1.0) -> list[float]:
    return [x * scale for x in xs]
```

### 装饰器（decorator）（本次出现在 `benchmark/kernels/attention/bench_triton_decode_splitk.py`）

装饰器是“接收函数/类并返回新函数/类”的高阶函数，常用于注册算子、缓存、权限校验和日志；看到 `@torch.no_grad()`、`@lru_cache` 时，本质都是在包装原函数。

```python
import functools

def log_call(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        print("call", fn.__name__)
        return fn(*args, **kwargs)
    return wrapper

@log_call
def add(a, b):
    return a + b
```

### 线程与并发原语（本次出现在 `benchmark/kernels/attention/bench_triton_decode_splitk.py`）

`threading.Lock` 保护共享状态，`ThreadPoolExecutor` 管理线程池并发执行任务；注意 Python 的 GIL 不保证复合操作原子性，跨线程共享数据仍需加锁或使用队列。

```python
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor(max_workers=2) as pool:
    results = list(pool.map(lambda x: x * 2, [1, 2, 3]))
```

### f-string 字符串格式化（本次出现在 `benchmark/kernels/attention/bench_triton_decode_splitk.py`）

f-string 在字符串字面量前加 `f`，用 `{表达式}` 插入变量，常用于日志、报错信息和路径拼接。

```python
name, count = "issue", 3
print(f"{name}: {count:02d}")
```
