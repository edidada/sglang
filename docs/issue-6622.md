# Issue #6622 阅读笔记：[Feature] Increase server payload size limit

- Issue 链接：https://github.com/sgl-project/sglang/issues/6622
- 状态：**OPEN**；归档分类：**已有已合并 PR（上游已解决/已合入）**
- 报告人：`Kelatte`；创建日期：2025-05-26；标签：good first issue
- 关联 PR：#2（closed/已合并）、#48195（open）

## 1. 问题是什么

一句话概括：[Feature] Increase server payload size limit

Issue 原文摘要（节选）：

> ### Motivation
>
> # [Feature Request] Increase payload size limit for base64 images
>
> ## Problem
> Sending 10MB JSON with base64-encoded images to SGLang server fails with "payload reached size limit".
>
> '''bash
> curl -X POST http://server:58000/v1/chat/completions -H "Content-Type: application/json" -d @base64.json
> # Error: payload reached size limit
> '''
>
> ## Request
> Add configuration option to increase payload size limit, such as:
> - `--max-payload-size` flag
> - Environment variable support
>
> ## Why needed
> - Avoid setting up NFS/file servers for multi-machine image sharing
> - Enable self-contained requests with multiple images
> - Simplify deployment in distributed environments
>
> ## Current workaround
> Store images in shared folder + use URLs (requires additional infrastructure setup)
>
> ### Related resources
>
> _No response_

新手定位：从关联 PR 的改动文件看，相关代码主要在 `python`、`python/sglang/lang`、`python/sglang/test`、`test`、`docs`。读源码时可以先打开这些文件，再对照下面的 diff 片段。

## 2. 关联 PR 与解决 commit

| PR | 标题 | 状态 | 作者 | 代码改动 |
|---|---|---|---|---|
| [#2](https://github.com/sgl-project/sglang/pull/2) | Add SRT json decode example | MERGED | `hnyls2002` | +33 / -2，4 个文件 |
| [#48195](https://github.com/sgl-project/sglang/pull/48195) | [Feat] serving: Add --max-payload-size flag to raise the HTTP request payload limit | OPEN | `saitarrun` | +57 / -4，6 个文件 |

### PR #2 的 commit

- `bea526df2b6313749aaa6b07bd66f0cc3614e529` add srt json example（2024-01-09T08:05:36Z）
- `907a1c455680cbebb7a2565876bf809b9288bf99` add latitude to show float generation（2024-01-09T08:08:53Z）
- `b2ad4354c602e9b560e810f55b9fa6c587fb3bdf` fix（2024-01-09T20:33:48Z）
- `6528a880ce5de21940a0e88085a9034b094e0a1c` update（2024-01-09T20:35:16Z）

### PR #48195 的 commit

- `c1af6a5264b169b8adfd4f60aacf611e9808a749` [Serving] Add --max-payload-size flag to raise the HTTP request payload limit（2026-12-23T17:59:55Z）

## 3. 解决的代码是哪些

### PR #2

| 文件 | 状态 | + | - |
|---|---|---|---|
| `python/pyproject.toml` | modified | +1 | -1 |
| `python/sglang/lang/ir.py` | modified | +5 | -0 |
| `python/sglang/test/test_programs.py` | modified | +23 | -0 |
| `test/lang/test_srt_backend.py` | modified | +4 | -1 |

改动涉及的函数/类（从 patch 提取）：

- 函数 `test_decode_json_regex`（`python/sglang/test/test_programs.py`）
- 函数 `decode_json`（`python/sglang/test/test_programs.py`）
- 函数 `test_decode_json_regex`（`test/lang/test_srt_backend.py`）

关键 diff 片段（`python/sglang/test/test_programs.py`，节选）：

```diff
@@ -102,6 +102,29 @@ def decode_int(s):
     assert int(ret["days"]) == 365, ret.text
+def test_decode_json_regex():
+    @sgl.function
+    def decode_json(s):
+        from sglang.lang.ir import REGEX_FLOAT, REGEX_INT, REGEX_STRING
+
+        s += "Generate a JSON object to describe the basic information of a city.\n"
+
+        with s.var_scope("json_output"):
+            s += "{\n"
+            s += '  "name": ' + sgl.gen(regex=REGEX_STRING + ",") + "\n"
+            s += '  "population": ' + sgl.gen(regex=REGEX_INT + ",") + "\n"
+            s += '  "area": ' + sgl.gen(regex=REGEX_INT + ",") + "\n"
+            s += '  "latitude": ' + sgl.gen(regex=REGEX_FLOAT + ",") + "\n"
+            s += '  "country": ' + sgl.gen(regex=REGEX_STRING + ",") + "\n"
+            s += '  "timezone": ' + sgl.gen(regex=REGEX_STRING) + "\n"
+            s += "}"
+
+    ret = decode_json.run()
+    js_obj = json.loads(ret["json_output"])
+    assert isinstance(js_obj["name"], str)
+    assert isinstance(js_obj["population"], int)
+
+
 def test_decode_json():
     @sgl.function
     def decode_json(s):
```

### PR #48195

| 文件 | 状态 | + | - |
|---|---|---|---|
| `docs/docs/advanced_features/server_arguments.mdx` | modified | +6 | -0 |
| `python/sglang/srt/arg_groups/field_order.py` | modified | +1 | -0 |
| `python/sglang/srt/arg_groups/fields/serving.py` | modified | +8 | -0 |
| `python/sglang/srt/arg_groups/serving_hook.py` | modified | +9 | -0 |
| `python/sglang/srt/entrypoints/http_server.py` | modified | +13 | -4 |
| `test/registered/unit/server_args/test_server_args.py` | modified | +20 | -0 |

改动涉及的函数/类（从 patch 提取）：

- 函数 `_granian_http1_settings`（`python/sglang/srt/entrypoints/http_server.py`）
- 函数 `test_max_payload_size_must_be_positive`（`test/registered/unit/server_args/test_server_args.py`）
- 函数 `test_max_payload_size_below_granian_minimum_with_http2_raises`（`test/registered/unit/server_args/test_server_args.py`）
- 函数 `test_max_payload_size_accepted`（`test/registered/unit/server_args/test_server_args.py`）

关键 diff 片段（`test/registered/unit/server_args/test_server_args.py`，节选）：

```diff
@@ -3384,6 +3384,26 @@ def test_http_worker_reuseport_requires_multiple_uvicorn_workers(self):
             self.assertIn("--enable-http-worker-reuseport", str(context.exception))
         self._validate_ssl(enable_http_worker_reuseport=True, tokenizer_worker_num=2)
+    def test_max_payload_size_must_be_positive(self):
+        for size in (0, -1):
+            with self.subTest(size=size), self.assertRaises(ValueError) as context:
+                self._validate_ssl(max_payload_size=size)
+            self.assertIn("--max-payload-size", str(context.exception))
+
+    def test_max_payload_size_below_granian_minimum_with_http2_raises(self):
+        with self.assertRaises(ValueError) as context:
+            self._validate_ssl(enable_http2=True, max_payload_size=4096)
+        self.assertIn("--max-payload-size", str(context.exception))
+        self.assertIn("8192", str(context.exception))
+
+    def test_max_payload_size_accepted(self):
+        server_args = self._validate_ssl(
+            enable_http2=True, max_payload_size=50 * 1024 * 1024
+        )
+        self.assertEqual(server_args.max_payload_size, 50 * 1024 * 1024)
+        defaults = ServerArgs(model_path="dummy")
+        self.assertEqual(defaults.max_payload_size, 10 * 1024 * 1024)
+
     def test_enable_http2_needs_granian_only_on_the_python_frontend(self):
         # Real models run this validation; the Rust listener serves HTTP/2
         # itself, so only the Python frontend needs Granian. Both frontends
```

## 4. 核心修复思路

PR #2（已合并）：

PR 作者说明（节选）：

> Only suitable for SRT backend, using dtype's regex and a comma.
>
> ---
> ### CI States
>
> Latest PR Test (Base): :x: **Missing `run-ci` label** -- add it to run CI tests.
> Latest PR Test (Extra): :x: **Blocked** -- `run-ci` is required first.

阅读提示：改动集中在 函数 `test_decode_json_regex`（`python/sglang/test/test_programs.py`）、函数 `decode_json`（`python/sglang/test/test_programs.py`）、函数 `test_decode_json_regex`（`test/lang/test_srt_backend.py`）；并配套修改/新增测试 `python/sglang/test/test_programs.py`、`test/lang/test_srt_backend.py`；结合 PR 描述的复现路径与修复点，可以按“触发条件 → 状态/参数修正 → 回归测试”的顺序理解。
该 PR 已被上游合并，说明思路经过维护者评审；合并提交即上方 commit 列表中的提交。

PR #48195（当前为 OPEN，尚未合并）：

PR 作者说明（节选）：

> Fixes #6622
>
> ### Motivation
>
> Sending a ~10 MB JSON body with base64-encoded images to the server fails with "payload reached size limit". With `--enable-http2`, Granian's `HTTP1Settings` defaults `max_buffer_size` to 417792 bytes (~408 KB), so any larger HTTP/1.1 request body is rejected before it reaches the app. There was no way to raise that limit: the only prior attempt (#44161) was closed unmerged when its author's account was blocked for PR flooding, not on the merits of the change, so the issue is still open and unimplemented on current main.
>
> ### Modifications
>
> - Add a `--max-payload-size` server flag (bytes, default 10 MiB) to the `serving` namespace (`python/sglang/srt/arg_groups/f
> …（原文更长，见 Issue 链接）

阅读提示：改动集中在 函数 `_granian_http1_settings`（`python/sglang/srt/entrypoints/http_server.py`）、函数 `test_max_payload_size_must_be_positive`（`test/registered/unit/server_args/test_server_args.py`）、函数 `test_max_payload_size_below_granian_minimum_with_http2_raises`（`test/registered/unit/server_args/test_server_args.py`）、函数 `test_max_payload_size_accepted`（`test/registered/unit/server_args/test_server_args.py`）；并配套修改/新增测试 `test/registered/unit/server_args/test_server_args.py`；结合 PR 描述的复现路径与修复点，可以按“触发条件 → 状态/参数修正 → 回归测试”的顺序理解。
该 PR 仍处于待评审/待合并状态，修复思路与是否最终被采纳以 PR 讨论和最终合并结果为准。

## 5. 测试方式与结果

PR #2 改动的测试文件：

- `python/sglang/test/test_programs.py`
- `test/lang/test_srt_backend.py`

结果：PR **已合并（merged=true，合并日期 2024-01-09）**，上游合并前需通过 CI 与评审，可视为该修复在合并时已通过上游验证；具体检查日志可在 PR 的 Checks 标签查看。

PR #48195 改动的测试文件：

- `test/registered/unit/server_args/test_server_args.py`

PR #48195 描述里提到的测试命令/入口（原文节选）：

- `- Add unit tests in `test/registered/unit/server_args/test_server_args.py` (`TestSSLArgs`): non-positive values rejected, sub-8192 values rejected with `--enable-http2`, custom values and the 10 MiB default accepted.`
- `- `ruff check --select F401,F821,F823,UP037` and `ruff format --check` pass on every touched Python file; `python -m py_compile` passes; `git diff --check` is clean.`

结果：PR 当前 **OPEN**，尚无合并结论；测试是否通过以 PR 页面 Checks 为准，本文不把“已有 PR”等同于“已验证解决”。

## 6. 面向 SGLang 新手的 Python 特性

### 类型注解（type hints）（本次出现在 `docs/docs/advanced_features/server_arguments.mdx`）

类型注解不会改变运行时行为，但能让 IDE、mypy 和读者快速确认参数与返回值形状；SGLang 的核心路径大量依赖注解说明张量、配置和可选参数。

```python
def normalize(xs: list[int], scale: float = 1.0) -> list[float]:
    return [x * scale for x in xs]
```

### 装饰器（decorator）（本次出现在 `python/sglang/test/test_programs.py`）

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

### 上下文管理器（with / context manager）（本次出现在 `test/registered/unit/server_args/test_server_args.py`）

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

### 异常处理（try / except / raise）（本次出现在 `python/sglang/srt/arg_groups/serving_hook.py`）

Python 用异常表达错误路径；`raise` 抛出异常，`except` 捕获并处理，`finally` 无论是否异常都会执行。排查 SGLang 报错时先看异常类型和 traceback 最后一层。

```python
def parse_port(text: str) -> int:
    try:
        port = int(text)
    except ValueError as exc:
        raise ValueError(f"bad port: {text!r}") from exc
    return port
```
