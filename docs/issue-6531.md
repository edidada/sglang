# Issue #6531 阅读笔记：[Feature] Support `abort_request` in the router

- Issue 链接：https://github.com/sgl-project/sglang/issues/6531
- 状态：**OPEN**；归档分类：**已有 PR（待评审/待合并）**
- 报告人：`yangky11`；创建日期：2025-05-22；标签：good first issue
- 关联 PR：#35782（open）、#61500（open）

## 1. 问题是什么

一句话概括：[Feature] Support `abort_request` in the router

Issue 原文摘要（节选）：

> ### Motivation
>
> Hi,
>
> I'd like to use the new `abort_request` API: https://github.com/sgl-project/sglang/blob/58f10679e1850fdc86046057c23bac5193156de9/python/sglang/srt/entrypoints/http_server.py#L549
>
> However, I'm using multiple SGLang servers behind a router, and currently the router doesn't seem to support `abort_request`: https://github.com/sgl-project/sglang/blob/main/sgl-router/src/server.rs
>
> I'm wondering if it makes sense to also support `abort_request` in the router. Thanks!
>
> ### Related resources
>
> _No response_

新手定位：从关联 PR 的改动文件看，相关代码主要在 `sgl-router`。读源码时可以先打开这些文件，再对照下面的 diff 片段。

## 2. 关联 PR 与解决 commit

| PR | 标题 | 状态 | 作者 | 代码改动 |
|---|---|---|---|---|
| [#35782](https://github.com/sgl-project/sglang/pull/35782) | [Feat] sgl-router: Add authenticated abort-request fan-out | OPEN | `33modeling` | +526 / -0，3 个文件 |
| [#61500](https://github.com/sgl-project/sglang/pull/61500) | [Feat] router: Support POST /abort_request | OPEN | `38tter` | +390 / -0，3 个文件 |

### PR #35782 的 commit

- `66830fedb02d981e35f522486354257f742bec88` [Router] Add abort_request fan-out support（2026-08-21T02:30:06Z）
- `73012a718f4efeb07fd219ad2bbc47c2bac9d364` Format abort request route with rustfmt（2026-08-21T11:49:38Z）
- `e0714b059a69e4440a223d740e64b4b08ffbac06` Merge upstream main and adapt abort route to current router APIs（2026-10-06T04:27:14Z）
- `5f8951a70b0c2673a9660603bf66bc8078b04c97` Merge current router layout and forward abort authorization（2026-10-26T01:14:17Z）

### PR #61500 的 commit

- `abf20e5e61fd840e680288a05b39e2ec65873ea3` [router] Support POST /abort_request（2026-12-25T10:21:56Z）
- `ba3565b7feb542727c1786caa51683b90bdff5d8` [router] Bound abort fan-out by an overall deadline（2026-12-26T00:35:50Z）
- `7f4ef998322eb12decf88e8e182cc1fd5b945863` [router] Document engine rid semantics for abort fan-out（2026-12-26T04:04:39Z）

## 3. 解决的代码是哪些

### PR #35782

| 文件 | 状态 | + | - |
|---|---|---|---|
| `sgl-router/src/server/app.rs` | modified | +4 | -0 |
| `sgl-router/src/server/routes/abort.rs` | added | +521 | -0 |
| `sgl-router/src/server/routes/mod.rs` | modified | +1 | -0 |

关键 diff 片段（`sgl-router/src/server/app.rs`，节选）：

```diff
@@ -259,6 +259,10 @@ pub fn build_router(ctx: Arc<AppContext>) -> Router {
             "/flush_cache",
             post(crate::server::routes::cache::flush_cache),
         )
+        .route(
+            "/abort_request",
+            post(crate::server::routes::abort::abort_request),
+        )
         .route(
             crate::state::kv_events::bootstrap::SNAPSHOT_PATH,
             get(crate::server::routes::cache::kv_snapshot),
```

### PR #61500

| 文件 | 状态 | + | - |
|---|---|---|---|
| `sgl-router/src/server/app.rs` | modified | +4 | -0 |
| `sgl-router/src/server/routes/abort.rs` | added | +385 | -0 |
| `sgl-router/src/server/routes/mod.rs` | modified | +1 | -0 |

关键 diff 片段（`sgl-router/src/server/app.rs`，节选）：

```diff
@@ -309,6 +309,10 @@ pub fn build_router_with_body_limit(ctx: Arc<AppContext>, max_body_bytes: usize)
             "/flush_cache",
             post(crate::server::routes::cache::flush_cache),
         )
+        .route(
+            "/abort_request",
+            post(crate::server::routes::abort::abort_request),
+        )
         .route(
             crate::state::kv_events::bootstrap::SNAPSHOT_PATH,
             get(crate::server::routes::cache::kv_snapshot),
```

## 4. 核心修复思路

PR #35782（当前为 OPEN，尚未合并）：

PR 作者说明（节选）：

> ## Summary
>
> Add an `/abort_request` endpoint to the SGLang router.
>
> The router does not currently track which worker owns a particular request ID. To ensure that an abort reaches the correct worker, the endpoint forwards the original request body to every registered worker. Workers that do not own the request can safely treat it as a no-op.
>
> ## Changes
>
> - Add `POST /abort_request` to the router.
> - Forward the original JSON request body to all registered workers.
> - Preserve the `application/json` content type and caller `Authorization` header when forwarding requests; do not copy unrelated caller headers.
> - Limit concurrent worker requests to avoid unbounded fan-out.
> - Handle plain, prefill,
> …（原文更长，见 Issue 链接）

阅读提示：结合 PR 描述的复现路径与修复点，可以按“触发条件 → 状态/参数修正 → 回归测试”的顺序理解。
该 PR 仍处于待评审/待合并状态，修复思路与是否最终被采纳以 PR 讨论和最终合并结果为准。

PR #61500（当前为 OPEN，尚未合并）：

PR 作者说明（节选）：

> ## Summary
>
> Closes #6531.
>
> The router already aborts engine requests internally on client disconnect, but there was no public `POST /abort_request` route. This adds one, following the existing `/flush_cache` pattern:
>
> - Body mirrors the engine's `AbortRequest`: `{rid, abort_all}`; unknown fields are rejected, and a request with neither `rid` nor `abort_all` gets a 400.
> - The abort is fanned out to all registered workers (bounded concurrency), since the router does not track which worker owns a given `rid`. The whole fan-out is bounded by a single `request_timeout` window; workers that have not acknowledged by then are reported as failed.
> - The caller's `Authorization` header is forwarded, an
> …（原文更长，见 Issue 链接）

阅读提示：结合 PR 描述的复现路径与修复点，可以按“触发条件 → 状态/参数修正 → 回归测试”的顺序理解。
该 PR 仍处于待评审/待合并状态，修复思路与是否最终被采纳以 PR 讨论和最终合并结果为准。

## 5. 测试方式与结果

结果：PR 当前 **OPEN**，尚无合并结论；测试是否通过以 PR 页面 Checks 为准，本文不把“已有 PR”等同于“已验证解决”。

结果：PR 当前 **OPEN**，尚无合并结论；测试是否通过以 PR 页面 Checks 为准，本文不把“已有 PR”等同于“已验证解决”。

说明：该 PR 未直接修改测试文件，验证可能依赖上游现有测试、CI 或人工复现，建议打开 PR 页面核对 Checks 与评论。

## 6. 面向 SGLang 新手的 Python 特性

### 类型注解（type hints）（本次出现在 `sgl-router/src/server/routes/abort.rs`）

类型注解不会改变运行时行为，但能让 IDE、mypy 和读者快速确认参数与返回值形状；SGLang 的核心路径大量依赖注解说明张量、配置和可选参数。

```python
def normalize(xs: list[int], scale: float = 1.0) -> list[float]:
    return [x * scale for x in xs]
```

### 协程与异步 IO（async / await）（本次出现在 `sgl-router/src/server/routes/abort.rs`）

`async def` 定义协程函数，`await` 在等待 IO 时让出事件循环，适合高并发网络服务与工具调用；注意协程只有被事件循环调度时才会执行。

```python
import asyncio

async def fetch_one(i: int) -> int:
    await asyncio.sleep(0.1)
    return i

async def main():
    return await asyncio.gather(*(fetch_one(i) for i in range(3)))
```

### 生成器与迭代器（generator / iterator）（本次出现在 `sgl-router/src/server/routes/abort.rs`）

`yield` 让函数按需产出数据，惰性求值可避免一次性构造大列表；`itertools` 提供高效的组合、切片和分组工具。

```python
def chunked(xs, n):
    for i in range(0, len(xs), n):
        yield xs[i:i+n]

list(chunked([1,2,3,4,5], 2))  # [[1,2],[3,4],[5]]
```

### 海象运算符与模式匹配（:= / match-case）（本次出现在 `sgl-router/src/server/routes/abort.rs`）

`:=` 在表达式内部赋值并返回该值；`match/case` 是 Python 3.10+ 的结构化模式匹配，可按类型、序列和解构结果分支。

```python
def check(n):
    if (half := n // 2) > 10:
        return half
    match n:
        case 0:
            return "zero"
        case _:
            return "other"
```
