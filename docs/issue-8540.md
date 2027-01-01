# Issue #8540 阅读笔记：[Feature] Implement Image Number Limitation for Image Processors

- Issue 链接：https://github.com/sgl-project/sglang/issues/8540
- 状态：**OPEN**；归档分类：**已有 PR（待评审/待合并）**
- 报告人：`JustinTong0323`；创建日期：2025-07-29；标签：good first issue, Multi-modal
- 关联 PR：#58533（open）

## 1. 问题是什么

一句话概括：[Feature] Implement Image Number Limitation for Image Processors

Issue 原文摘要（节选）：

> ### Motivation
>
> At present, there is no limitation on the number of images during the processing of mm data. It is necessary to impose such a limitation to prevent potential OOM and other problems.
>
> (When using fast image processor, the GPU memory usage is roughly **1GiB** for each **4K** image)
>
> ### Related resources
>
> Implementation Steps:
> 1. Define a constant, such as `IMAGE_NUM_LIMITATION = 5`, for each processor.
> 2. Modify the `baseprocessor` to utilize this constant for request validation.
> 3. Incorporate a server argument to enable modification of this numerical value.
>
> In case you lack familiarity with the mm data processing pipeline, it is advisable to first refer to [here](https://github.com/zhaochenyang20/Awesome-ML-SYS-Tutorial/blob/main/sglang/code-walk-through/multimodal_request_lifecycle.md)

新手定位：从关联 PR 的改动文件看，相关代码主要在 `python/sglang/srt/multimodal`、`test`。读源码时可以先打开这些文件，再对照下面的 diff 片段。

## 2. 关联 PR 与解决 commit

| PR | 标题 | 状态 | 作者 | 代码改动 |
|---|---|---|---|---|
| [#58533](https://github.com/sgl-project/sglang/pull/58533) | [Feat] multimodal: Add per-processor default image count limit to pre… | OPEN | `Murugayesu` | +138 / -0，4 个文件 |

### PR #58533 的 commit

- `7fbc321f5730c4283c8384de5435dd0e2fd53f8e` [Feat] multimodal: Add per-processor default image count limit to prevent OOM（2026-12-15T19:30:26Z）

## 3. 解决的代码是哪些

### PR #58533

| 文件 | 状态 | + | - |
|---|---|---|---|
| `python/sglang/srt/multimodal/processors/base_processor.py` | modified | +44 | -0 |
| `python/sglang/srt/multimodal/processors/internvl.py` | modified | +3 | -0 |
| `python/sglang/srt/multimodal/processors/llava.py` | modified | +4 | -0 |
| `test/registered/unit/multimodal/test_image_num_limitation.py` | added | +87 | -0 |

改动涉及的函数/类（从 patch 提取）：

- 函数 `_get_image_limit`（`python/sglang/srt/multimodal/processors/base_processor.py`）
- 函数 `validate_image_num_limitation`（`python/sglang/srt/multimodal/processors/base_processor.py`）
- 类 `_StubProcessor`（`test/registered/unit/multimodal/test_image_num_limitation.py`）
- 类 `_StubProcessorTwelve`（`test/registered/unit/multimodal/test_image_num_limitation.py`）
- 函数 `_images`（`test/registered/unit/multimodal/test_image_num_limitation.py`）
- 类 `TestImageNumLimitation`（`test/registered/unit/multimodal/test_image_num_limitation.py`）
- 函数 `_validate`（`test/registered/unit/multimodal/test_image_num_limitation.py`）
- 函数 `test_default_limit_enforced`（`test/registered/unit/multimodal/test_image_num_limitation.py`）
- 函数 `test_within_default_limit_passes`（`test/registered/unit/multimodal/test_image_num_limitation.py`）
- 函数 `test_subclass_override_enforced`（`test/registered/unit/multimodal/test_image_num_limitation.py`）
- 函数 `test_cli_limit_takes_priority`（`test/registered/unit/multimodal/test_image_num_limitation.py`）
- 函数 `test_cli_limit_can_raise_default`（`test/registered/unit/multimodal/test_image_num_limitation.py`）
- 函数 `test_error_message_mentions_cli_flag`（`test/registered/unit/multimodal/test_image_num_limitation.py`）
- 函数 `test_preprocessed_single_item_exempt`（`test/registered/unit/multimodal/test_image_num_limitation.py`）

关键 diff 片段（`test/registered/unit/multimodal/test_image_num_limitation.py`，节选）：

```diff
@@ -0,0 +1,87 @@
+"""Unit tests for the per-processor default image count limit.
+
+``IMAGE_NUM_LIMITATION`` is a safety net against OOM from oversized image
+batches (each 4K image can cost ~1 GiB of GPU memory in the fast image
+processor). An explicit ``--limit-mm-data-per-request`` image entry takes
+priority over the processor default.
+"""
+
+from sglang.test.ci.ci_register import register_cpu_ci
+
+register_cpu_ci(est_time=5, suite="base-a-test-cpu")
+
+import unittest
+from types import SimpleNamespace
+from unittest.mock import patch
+
+from sglang.srt.multimodal.processors import base_processor as base_processor_module
+from sglang.srt.multimodal.processors.base_processor import BaseMultimodalProcessor
+from sglang.test.test_utils import CustomTestCase
+
+
+class _StubProcessor(BaseMultimodalProcessor):
+    """Minimal concrete subclass; the limit policy reads only class state."""
+
+
+class _StubProcessorTwelve(_StubProcessor):
+    IMAGE_NUM_LIMITATION = 12
+
+
+def _images(count):
+    # Opaque non-dict items: the limit check runs before any decoding, so the
```

## 4. 核心修复思路

PR #58533（当前为 OPEN，尚未合并）：

PR 作者说明（节选）：

> Closes #8540
>
> ## Motivation
>
> A single multimodal request can carry an unbounded number of images. In the fast image
> processor, each 4K image can cost roughly 1 GiB of GPU memory, so a request with a large
> image batch can OOM the server before any token is generated. Server-side guards today
> rely solely on `--limit-mm-data-per-request`, which is off by default and must be set
> explicitly by the operator.
>
> We want a safe out-of-the-box default: every image processor should cap the number of
> images per request at a conservative default, while still letting operators raise the
> cap via the existing `--limit-mm-data-per-request` flag. Earlier attempts to address this
> (#8553, #19606, #21838, #38660)
> …（原文更长，见 Issue 链接）

阅读提示：改动集中在 函数 `_get_image_limit`（`python/sglang/srt/multimodal/processors/base_processor.py`）、函数 `validate_image_num_limitation`（`python/sglang/srt/multimodal/processors/base_processor.py`）、类 `_StubProcessor`（`test/registered/unit/multimodal/test_image_num_limitation.py`）、类 `_StubProcessorTwelve`（`test/registered/unit/multimodal/test_image_num_limitation.py`）、函数 `_images`（`test/registered/unit/multimodal/test_image_num_limitation.py`）、类 `TestImageNumLimitation`（`test/registered/unit/multimodal/test_image_num_limitation.py`）；并配套修改/新增测试 `test/registered/unit/multimodal/test_image_num_limitation.py`；结合 PR 描述的复现路径与修复点，可以按“触发条件 → 状态/参数修正 → 回归测试”的顺序理解。
该 PR 仍处于待评审/待合并状态，修复思路与是否最终被采纳以 PR 讨论和最终合并结果为准。

## 5. 测试方式与结果

PR #58533 改动的测试文件：

- `test/registered/unit/multimodal/test_image_num_limitation.py`

PR #58533 描述里提到的测试命令/入口（原文节选）：

- `- `test/registered/unit/multimodal/test_image_num_limitation.py` (new)`
- `1. `test/registered/vlm/test_vision_chunked_prefill.py` â€” sends 6/8/10 video frames as`
- `2. `test_video_images_chat_completion` (shared mixin in `python/sglang/test/vlm_utils.py`,`
- `tests in `test/registered/vlm/test_vision_openai_server_a.py` (InternVL passes: 10 â‰¤ 12).`
- `Covered by `test/registered/unit/multimodal/test_image_num_limitation.py`:`
- `python test/registered/unit/multimodal/test_image_num_limitation.py`

结果：PR 当前 **OPEN**，尚无合并结论；测试是否通过以 PR 页面 Checks 为准，本文不把“已有 PR”等同于“已验证解决”。

## 6. 面向 SGLang 新手的 Python 特性

### 类型注解（type hints）（本次出现在 `python/sglang/srt/multimodal/processors/base_processor.py`）

类型注解不会改变运行时行为，但能让 IDE、mypy 和读者快速确认参数与返回值形状；SGLang 的核心路径大量依赖注解说明张量、配置和可选参数。

```python
def normalize(xs: list[int], scale: float = 1.0) -> list[float]:
    return [x * scale for x in xs]
```

### 装饰器（decorator）（本次出现在 `python/sglang/srt/multimodal/processors/base_processor.py`）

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

### 推导式（comprehension）（本次出现在 `test/registered/unit/multimodal/test_image_num_limitation.py`）

列表/字典/集合推导式把“遍历 + 过滤 + 构造”写成一个表达式，读代码时可先找 `for` 和 `if` 理解数据流。

```python
nums = [1, 2, 3, 4, 5]
squares = [x * x for x in nums if x % 2 == 1]
```

### 异常处理（try / except / raise）（本次出现在 `python/sglang/srt/multimodal/processors/base_processor.py`）

Python 用异常表达错误路径；`raise` 抛出异常，`except` 捕获并处理，`finally` 无论是否异常都会执行。排查 SGLang 报错时先看异常类型和 traceback 最后一层。

```python
def parse_port(text: str) -> int:
    try:
        port = int(text)
    except ValueError as exc:
        raise ValueError(f"bad port: {text!r}") from exc
    return port
```

### 类、继承与 super()（本次出现在 `test/registered/unit/multimodal/test_image_num_limitation.py`）

SGLang 用类组织后端、模型和调度器；子类通过继承复用接口，用 `super().__init__()` 调用父类初始化。读代码时先找基类，再看子类覆盖了哪些方法。

```python
class Base:
    def run(self):
        return "base"

class Child(Base):
    def run(self):
        return super().run() + "+child"
```
