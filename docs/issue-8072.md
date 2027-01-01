# Issue #8072 阅读笔记：[Feature] Benchmark with audio input

- Issue 链接：https://github.com/sgl-project/sglang/issues/8072
- 状态：**OPEN**；归档分类：**已有 PR（待评审/待合并）**
- 报告人：`JustinTong0323`；创建日期：2025-07-15；标签：good first issue, help wanted, Multi-modal
- 关联 PR：#49045（open）

## 1. 问题是什么

一句话概括：[Feature] Benchmark with audio input

Issue 原文摘要（节选）：

> ### Motivation
>
> We need scripts to bench audio input for supported MLLM like minicpmo and gemma3n.
>
> ### Related resources
>
> https://github.com/vllm-project/vllm/issues/16354

新手定位：从关联 PR 的改动文件看，相关代码主要在 `python/sglang/benchmark/datasets`、`python/sglang/benchmark`、`test`。读源码时可以先打开这些文件，再对照下面的 diff 片段。

## 2. 关联 PR 与解决 commit

| PR | 标题 | 状态 | 作者 | 代码改动 |
|---|---|---|---|---|
| [#49045](https://github.com/sgl-project/sglang/pull/49045) | [Feat] benchmark: add synthetic audio input to serving benchmark | OPEN | `20163070` | +569 / -1，8 个文件 |

### PR #49045 的 commit

- `db51d38dd33e30bdb125f5a61e13ccb2d365bf1d` [Benchmark] Add synthetic audio input to serving benchmark（2026-11-07T07:13:55Z）
- `3c8a88f817f643d9108cea0817f94791c4f8ee23` Merge upstream main into the audio benchmark branch（2026-12-15T04:13:17Z）
- `7062a6b523f08d2eeb68f8b00052b84db14a86f4` Merge main and port audio inputs to the split server traffic modules（2026-12-15T04:18:55Z）

## 3. 解决的代码是哪些

### PR #49045

| 文件 | 状态 | + | - |
|---|---|---|---|
| `python/sglang/benchmark/datasets/__init__.py` | modified | +16 | -0 |
| `python/sglang/benchmark/datasets/audio.py` | added | +296 | -0 |
| `python/sglang/benchmark/datasets/common.py` | modified | +1 | -0 |
| `python/sglang/benchmark/options.py` | modified | +2 | -0 |
| `python/sglang/benchmark/server_traffic.py` | modified | +9 | -1 |
| `python/sglang/benchmark/traffic_args.py` | modified | +38 | -0 |
| `python/sglang/benchmark/traffic_requests.py` | modified | +25 | -0 |
| `test/registered/bench_fn/test_benchmark_datasets_api.py` | modified | +182 | -0 |

改动涉及的函数/类（从 patch 提取）：

- 类 `AudioDataset`（`python/sglang/benchmark/datasets/audio.py`）
- 函数 `from_args`（`python/sglang/benchmark/datasets/audio.py`）
- 函数 `load`（`python/sglang/benchmark/datasets/audio.py`）
- 函数 `gen_audio_data_uri`（`python/sglang/benchmark/datasets/audio.py`）
- 函数 `count_audio_prompt_tokens`（`python/sglang/benchmark/datasets/audio.py`）
- 函数 `create_audio_data_row`（`python/sglang/benchmark/datasets/audio.py`）
- 函数 `sample_audio_requests`（`python/sglang/benchmark/datasets/audio.py`）
- 类 `DummyAudioProcessor`（`test/registered/bench_fn/test_benchmark_datasets_api.py`）
- 函数 `__call__`（`test/registered/bench_fn/test_benchmark_datasets_api.py`）
- 函数 `test_audio_sampler`（`test/registered/bench_fn/test_benchmark_datasets_api.py`）
- 函数 `test_audio_data_uri_content_modes`（`test/registered/bench_fn/test_benchmark_datasets_api.py`）
- 函数 `test_audio_sampler_chat_backend_uses_raw_prompt`（`test/registered/bench_fn/test_benchmark_datasets_api.py`）
- 函数 `test_audio_sampler_rejects_unsupported_backend`（`test/registered/bench_fn/test_benchmark_datasets_api.py`）
- 函数 `test_audio_sampler_random_audio_count`（`test/registered/bench_fn/test_benchmark_datasets_api.py`）
- 函数 `test_audio_sampler_zero_audio_count_degrades_to_text`（`test/registered/bench_fn/test_benchmark_datasets_api.py`）
- 函数 `test_audio_dataset_seed_is_independent_of_processor_initialization`（`test/registered/bench_fn/test_benchmark_datasets_api.py`）
- 函数 `get_processor_with_rng_side_effects`（`test/registered/bench_fn/test_benchmark_datasets_api.py`）

关键 diff 片段（`python/sglang/benchmark/datasets/audio.py`，节选）：

```diff
@@ -0,0 +1,296 @@
+import io
+import random
+import wave
+from argparse import Namespace
+from dataclasses import dataclass
+from typing import List, Tuple
+
+import numpy as np
+import pybase64
+from transformers import AutoProcessor
+
+from sglang.benchmark.datasets.common import (
+    BaseDataset,
+    DatasetRow,
+    compute_random_lens,
+    gen_mm_prompt,
+)
+from sglang.benchmark.utils import get_processor
+
+# Backends that understand synthetic audio payloads:
+# - sglang / sglang-native: /generate accepts a native ``audio_data`` field.
+# - sglang-oai-chat: the OpenAI chat handler accepts inline audio content parts.
+SUPPORTED_AUDIO_BACKENDS = ["sglang", "sglang-native", "sglang-oai-chat"]
+
+
+@dataclass
+class AudioDataset(BaseDataset):
+    num_requests: int
+    audio_count: int
+    input_len: int
+    output_len: int
```

## 4. 核心修复思路

PR #49045（当前为 OPEN，尚未合并）：

PR 作者说明（节选）：

> ## Motivation
>
> Closes #8072. `bench_serving` had no way to benchmark audio MLLMs (e.g. MiniCPM-o, Gemma 3n, Qwen2-Audio): the dataset layer supported text and image only. This adds a synthetic **audio** dataset so users can measure serving throughput/latency for audio-input models without collecting a real audio corpus.
>
> This is a reboot of the direction explored in #27448 and #41403 (both closed by the stale/soft-cap bots before review), retargeted to the current `python/sglang/benchmark/` layout (`serving.py` + `datasets/` package) and with CPU unit tests included.
>
> ## Modifications
>
> - **`benchmark/datasets/audio.py`** (new): `AudioDataset` mirroring `ImageDataset`.
>   - Clips are mono 16-b
> …（原文更长，见 Issue 链接）

阅读提示：改动集中在 类 `AudioDataset`（`python/sglang/benchmark/datasets/audio.py`）、函数 `from_args`（`python/sglang/benchmark/datasets/audio.py`）、函数 `load`（`python/sglang/benchmark/datasets/audio.py`）、函数 `gen_audio_data_uri`（`python/sglang/benchmark/datasets/audio.py`）、函数 `count_audio_prompt_tokens`（`python/sglang/benchmark/datasets/audio.py`）、函数 `create_audio_data_row`（`python/sglang/benchmark/datasets/audio.py`）；并配套修改/新增测试 `test/registered/bench_fn/test_benchmark_datasets_api.py`；结合 PR 描述的复现路径与修复点，可以按“触发条件 → 状态/参数修正 → 回归测试”的顺序理解。
该 PR 仍处于待评审/待合并状态，修复思路与是否最终被采纳以 PR 讨论和最终合并结果为准。

## 5. 测试方式与结果

PR #49045 改动的测试文件：

- `test/registered/bench_fn/test_benchmark_datasets_api.py`

PR #49045 描述里提到的测试命令/入口（原文节选）：

- `python -m sglang.benchmark.serving --backend sglang-oai-chat     --dataset-name audio --num-prompts 100     --audio-count 1 --audio-duration 5 --random-input-len 128 --random-output-len 32`
- `- `sglang/benchmark/utils.py` imports the Unix-only `resource` module at module level, so `python -m sglang.benchmark.serving` currently fails on Windows before argparse. Happy to send a small separate fix if useful.`

结果：PR 当前 **OPEN**，尚无合并结论；测试是否通过以 PR 页面 Checks 为准，本文不把“已有 PR”等同于“已验证解决”。

## 6. 面向 SGLang 新手的 Python 特性

### Python 数据类（dataclass）（本次出现在 `python/sglang/benchmark/datasets/audio.py`）

用 `@dataclass` 自动生成 `__init__`、`__repr__` 等样板代码，适合表达配置、请求参数和轻量数据结构；新手读 SGLang 时会大量遇到这类配置对象。

```python
from dataclasses import dataclass, field

@dataclass
class Config:
    name: str
    retries: int = 3
    tags: list[str] = field(default_factory=list)
```

### 类型注解（type hints）（本次出现在 `python/sglang/benchmark/datasets/audio.py`）

类型注解不会改变运行时行为，但能让 IDE、mypy 和读者快速确认参数与返回值形状；SGLang 的核心路径大量依赖注解说明张量、配置和可选参数。

```python
def normalize(xs: list[int], scale: float = 1.0) -> list[float]:
    return [x * scale for x in xs]
```

### 装饰器（decorator）（本次出现在 `python/sglang/benchmark/datasets/audio.py`）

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

### 上下文管理器（with / context manager）（本次出现在 `python/sglang/benchmark/datasets/audio.py`）

`with` 语句通过 `__enter__` / `__exit__` 保证资源在异常时也能释放，SGLang 中常用于锁、临时目录、设备/流切换和文件句柄管理。

```python
from contextlib import contextmanager

@contextmanager
def locked(lock):
    lock.acquire()
    try:
        yield
    finally:
        lock.release()
```

### 推导式（comprehension）（本次出现在 `python/sglang/benchmark/datasets/audio.py`）

列表/字典/集合推导式把“遍历 + 过滤 + 构造”写成一个表达式，读代码时可先找 `for` 和 `if` 理解数据流。

```python
nums = [1, 2, 3, 4, 5]
squares = [x * x for x in nums if x % 2 == 1]
```
