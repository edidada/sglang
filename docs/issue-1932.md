# Issue #1932 阅读笔记：[Feature] Save cache from requests and load

- Issue 链接：https://github.com/sgl-project/sglang/issues/1932
- 状态：**OPEN**；归档分类：**已有 PR（待评审/待合并）**
- 报告人：`SinanAkkoyun`；创建日期：2024-11-06；标签：good first issue
- 关联 PR：#42679（open）

## 1. 问题是什么

一句话概括：[Feature] Save cache from requests and load

Issue 原文摘要（节选）：

> ### Motivation
>
> This might be difficult to implement, but I am facing the following issue:
> When running Qwen2-VL on bigger images, the preprocessor takes a long time to convert the images to tokens.
>
> It would be awesome if we could have a way (OpenAI API with extra parameters) to tell the backend to store the cache of a request and load it by ID for another request, which would make it possible to not reprocess every image (and prompt in general) on each call.
>
> If my problem could be solved in an easier way I would be thankful for any input :)
>
> ### Related resources
>
> _No response_

新手定位：从关联 PR 的改动文件看，相关代码主要在 `docs`、`python/sglang/srt/entrypoints`、`python/sglang/srt/managers`、`test`。读源码时可以先打开这些文件，再对照下面的 diff 片段。

## 2. 关联 PR 与解决 commit

| PR | 标题 | 状态 | 作者 | 代码改动 |
|---|---|---|---|---|
| [#42679](https://github.com/sgl-project/sglang/pull/42679) | feat: explicit cache_id / load_cache_id for KV-cache save/load | OPEN | `aryavolkan` | +461 / -35，12 个文件 |

### PR #42679 的 commit

- `649d07f73ecf0044391e170266fe56b861ec8643` feat: explicit cache_id / load_cache_id for KV-cache save/load（2026-10-05T23:24:51Z）
- `940d85040562385b2f6e10bd9cf4fc789c0bd85d` Resolve cache_id/load_cache_id into cache_salt at request normalization（2026-10-06T05:59:54Z）
- `d74f74cdcf802738541681eba37a159a56142a30` Merge branch 'main' into explicit-cache-id（2026-10-07T06:53:53Z）
- `7f9c879e15da54c9003b13fd1082d28be086d124` Merge branch 'main' into explicit-cache-id（2026-10-07T08:36:55Z）

## 3. 解决的代码是哪些

### PR #42679

| 文件 | 状态 | + | - |
|---|---|---|---|
| `docs/docs.json` | modified | +1 | -0 |
| `docs/docs/advanced_features/explicit_cache_id.mdx` | added | +102 | -0 |
| `docs/docs/advanced_features/overview.mdx` | modified | +1 | -0 |
| `python/sglang/srt/entrypoints/openai/protocol.py` | modified | +16 | -0 |
| `python/sglang/srt/entrypoints/openai/serving_chat.py` | modified | +2 | -0 |
| `python/sglang/srt/entrypoints/openai/serving_completions.py` | modified | +2 | -0 |
| `python/sglang/srt/entrypoints/openai/serving_responses.py` | modified | +2 | -0 |
| `python/sglang/srt/managers/io_struct.py` | modified | +91 | -34 |
| `test/manual/openai_server/features/test_cache_id.py` | added | +103 | -0 |
| `test/registered/unit/entrypoints/openai/test_serving_chat.py` | modified | +21 | -0 |
| `test/registered/unit/entrypoints/openai/test_serving_completions.py` | modified | +15 | -0 |
| `test/registered/unit/managers/test_io_struct.py` | modified | +105 | -1 |

改动涉及的函数/类（从 patch 提取）：

- 函数 `_normalize_extra_key`（`python/sglang/srt/managers/io_struct.py`）
- 函数 `_has_session`（`python/sglang/srt/managers/io_struct.py`）
- 函数 `_resolve_cache_salt`（`python/sglang/srt/managers/io_struct.py`）
- 函数 `_normalize_cache_key_field`（`python/sglang/srt/managers/io_struct.py`）
- 函数 `_normalize_cache_salt`（`python/sglang/srt/managers/io_struct.py`）
- 函数 `_resolve_batch_cache_salt`（`python/sglang/srt/managers/io_struct.py`）
- 类 `TestCacheIdReuse`（`test/manual/openai_server/features/test_cache_id.py`）
- 函数 `setUpClass`（`test/manual/openai_server/features/test_cache_id.py`）
- 函数 `tearDownClass`（`test/manual/openai_server/features/test_cache_id.py`）
- 函数 `_chat`（`test/manual/openai_server/features/test_cache_id.py`）
- 函数 `test_cache_id_and_load_cache_id_hit`（`test/manual/openai_server/features/test_cache_id.py`）
- 函数 `test_different_cache_ids_do_not_share`（`test/manual/openai_server/features/test_cache_id.py`）
- 函数 `test_plain_requests_do_not_see_explicit_namespaces`（`test/manual/openai_server/features/test_cache_id.py`）
- 函数 `test_convert_to_internal_request_forwards_cache_ids`（`test/registered/unit/entrypoints/openai/test_serving_chat.py`）
- 函数 `test_cache_id_and_load_cache_id_pass_through`（`test/registered/unit/entrypoints/openai/test_serving_completions.py`）
- 函数 `test_cache_id_load_cache_id_normalization`（`test/registered/unit/managers/test_io_struct.py`）
- 函数 `test_cache_id_resolves_to_cache_salt`（`test/registered/unit/managers/test_io_struct.py`）
- 函数 `test_cache_id_and_load_cache_id_must_match`（`test/registered/unit/managers/test_io_struct.py`）
- 函数 `test_cache_id_incompatible_with_session`（`test/registered/unit/managers/test_io_struct.py`）
- 函数 `test_cache_id_incompatible_with_explicit_cache_salt`（`test/registered/unit/managers/test_io_struct.py`）

关键 diff 片段（`python/sglang/srt/managers/io_struct.py`，节选）：

```diff
@@ -364,6 +364,12 @@ class GenerateReqInput:
     # Cache namespace used to isolate otherwise-identical prefixes.
     cache_salt: Optional[Union[List[str], str]] = None
+    # Explicit KV-cache namespace. `cache_id` goes on the request that makes
+    # its prefix reusable under a caller-chosen id, `load_cache_id` on a later
+    # request that reuses it. Normalization folds both into `cache_salt` (see
+    # `_resolve_cache_salt`), so nothing past the tokenizer manager sees them.
+    cache_id: Optional[Union[List[str], str]] = None
+    load_cache_id: Optional[Union[List[str], str]] = None
     # Versioned KV-hint envelope, set by a trusted orchestrator after worker
     # selection and never by an application client. Passed through untouched to
@@ -562,14 +568,20 @@ def _normalize_single_inputs(self):
             self.token_ids_logprob = None
         if self.return_sampling_mask is None:
             self.return_sampling_mask = False
-        for field_name in ("extra_key", "cache_salt"):
+        for field_name in self._CACHE_KEY_FIELDS:
             value = getattr(self, field_name)
             if value is not None and not isinstance(value, str):
                 raise ValueError(
                     f"{field_name} should be a string for a single request."
                 )
             if value == "":
                 setattr(self, field_name, None)
+        self.cache_salt = self._resolve_cache_salt(
+            self.cache_salt,
+            self.cache_id,
+            self.load_cache_id,
+            has_session=self._has_session(),
+        )
         if isinstance(self.kv_hints, list):
             raise ValueError("kv_hints should be a single envelope for one request.")
```

## 4. 核心修复思路

PR #42679（当前为 OPEN，尚未合并）：

PR 作者说明（节选）：

> ## Motivation
>
> Callers sometimes want to name the KV-cache prefix a request fills and reuse it from later requests by that name, instead of relying on the shared radix tree matching whatever happens to be resident. `cache_id` / `load_cache_id` give the OpenAI-compatible endpoints (and `/generate`) an explicit save/load vocabulary for that, built on the existing `cache_salt` namespacing.
>
> Closes #1932
>
> ## Modifications
>
> - `CompletionRequest`, `ChatCompletionRequest`, `ResponsesRequest` and `GenerateReqInput` accept `cache_id` and `load_cache_id`; the serving layers forward them.
> - `GenerateReqInput` normalization resolves the ids into the request's `cache_salt` (`load_cache_id` or `cache_id`)
> …（原文更长，见 Issue 链接）

阅读提示：改动集中在 函数 `_normalize_extra_key`（`python/sglang/srt/managers/io_struct.py`）、函数 `_has_session`（`python/sglang/srt/managers/io_struct.py`）、函数 `_resolve_cache_salt`（`python/sglang/srt/managers/io_struct.py`）、函数 `_normalize_cache_key_field`（`python/sglang/srt/managers/io_struct.py`）、函数 `_normalize_cache_salt`（`python/sglang/srt/managers/io_struct.py`）、函数 `_resolve_batch_cache_salt`（`python/sglang/srt/managers/io_struct.py`）；并配套修改/新增测试 `test/manual/openai_server/features/test_cache_id.py`、`test/registered/unit/entrypoints/openai/test_serving_chat.py`、`test/registered/unit/entrypoints/openai/test_serving_completions.py`、`test/registered/unit/managers/test_io_struct.py`；结合 PR 描述的复现路径与修复点，可以按“触发条件 → 状态/参数修正 → 回归测试”的顺序理解。
该 PR 仍处于待评审/待合并状态，修复思路与是否最终被采纳以 PR 讨论和最终合并结果为准。

## 5. 测试方式与结果

PR #42679 改动的测试文件：

- `test/manual/openai_server/features/test_cache_id.py`
- `test/registered/unit/entrypoints/openai/test_serving_chat.py`
- `test/registered/unit/entrypoints/openai/test_serving_completions.py`
- `test/registered/unit/managers/test_io_struct.py`

结果：PR 当前 **OPEN**，尚无合并结论；测试是否通过以 PR 页面 Checks 为准，本文不把“已有 PR”等同于“已验证解决”。

## 6. 面向 SGLang 新手的 Python 特性

### 类型注解（type hints）（本次出现在 `python/sglang/srt/entrypoints/openai/protocol.py`）

类型注解不会改变运行时行为，但能让 IDE、mypy 和读者快速确认参数与返回值形状；SGLang 的核心路径大量依赖注解说明张量、配置和可选参数。

```python
def normalize(xs: list[int], scale: float = 1.0) -> list[float]:
    return [x * scale for x in xs]
```

### 装饰器（decorator）（本次出现在 `python/sglang/srt/managers/io_struct.py`）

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

### 推导式（comprehension）（本次出现在 `python/sglang/srt/managers/io_struct.py`）

列表/字典/集合推导式把“遍历 + 过滤 + 构造”写成一个表达式，读代码时可先找 `for` 和 `if` 理解数据流。

```python
nums = [1, 2, 3, 4, 5]
squares = [x * x for x in nums if x % 2 == 1]
```

### 异常处理（try / except / raise）（本次出现在 `python/sglang/srt/managers/io_struct.py`）

Python 用异常表达错误路径；`raise` 抛出异常，`except` 捕获并处理，`finally` 无论是否异常都会执行。排查 SGLang 报错时先看异常类型和 traceback 最后一层。

```python
def parse_port(text: str) -> int:
    try:
        port = int(text)
    except ValueError as exc:
        raise ValueError(f"bad port: {text!r}") from exc
    return port
```

### 类、继承与 super()（本次出现在 `test/manual/openai_server/features/test_cache_id.py`）

SGLang 用类组织后端、模型和调度器；子类通过继承复用接口，用 `super().__init__()` 调用父类初始化。读代码时先找基类，再看子类覆盖了哪些方法。

```python
class Base:
    def run(self):
        return "base"

class Child(Base):
    def run(self):
        return super().run() + "+child"
```
