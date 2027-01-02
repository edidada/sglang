# Issue #59934 设计：retract pause 前先结算挂起的 chunked prefill abort

- Issue：<https://github.com/sgl-project/sglang/issues/59934>
- 状态：OPEN，无 assignee，无活跃关联 PR（历史 PR #59935、#60410 均已关闭且未合并）
- 范围：`python/sglang/srt/managers/scheduler.py`
- 测试：`test/registered/unit/managers/test_scheduler_pause_generation.py`（已注册 `base-a-test-cpu`，纯 CPU）

## 1. 问题复现

当同一个 scheduler intake 中先收到 `AbortReq`、随后收到 `PauseGenerationReqInput(mode="retract")` 时：

1. `Scheduler.abort_request()` 发现被 abort 的请求正处于 chunked prefill 中，不能立即拆掉，于是只记录 `_pending_chunked_abort_req = chunked_req`，等下一次安全调度点再处理。
2. 紧接着 `pause_generation(mode="retract")` 调用 `_retract_batches()`。该函数会把 `self.chunked_req` 收集进 `retract_reqs`，但此时它尚未 finished，且仍持有 KV。
3. `retract_all()` 释放 KV 并把该取消请求重新加入等待队列（或挂到 decode 的 re-bootstrap 队列）。
4. 随后 `process_pending_chunked_abort()` 看到 `self.chunked_req is not req`，且 `req.kv.holds_kv` 已为 False，于是直接丢弃挂起 abort 标记，没有发送 abort 输出；被取消的请求留在等待队列里，并且可能以更高优先级挤掉真正存活的等待请求（后者最终收到 503 abort）。

独立 CPU 复现（来自 issue）：等待队列只有 A（priority=1）；B（priority=0）是 parked chunked prefill，持有 `req_pool_idx=0`；对 B 调用 `abort_request()` 后立刻 `pause_generation(mode="retract")`。在基线中等待队列变成 `[B]`，A 被挤出。

## 2. 根因

`_retract_batches()` 在收集待 retraction 请求前，没有先结算已经挂起的 chunked-prefill abort。挂起的 `_pending_chunked_abort_req` 仍指向当前 `self.chunked_req`，但 retraction 逻辑把它当作普通存活 chunked 请求处理，先释放其 KV 并重新入队，导致后续 pending-abort 处理逻辑失去释放/上报机会。

另外，`_pending_chunked_abort_reason` 有类级默认值，但 `_pending_chunked_abort_req` 只有在 `__init__` 里初始化；只继承 `SchedulerDisaggregationPrefillMixin` 的合法测试 stub（如 `test_prefill_result_polling.py` 的 `_Scheduler`）进入 `_retract_batches()` 时没有该字段。

## 3. 修复方案

在 `Scheduler._retract_batches()` 中：

1. 先执行 `decode_offload_manager.drain_before_retraction()`（如果存在），确保可能读取 device KV 的 D2H offload copy 已排空，再 abort/retract 释放 KV。
2. 在收集 `retract_reqs` 之前检查 `_pending_chunked_abort_req`：
   - 仅当 `pending_abort is not None`、`pending_abort is self.chunked_req`，且当前不是 `DisaggregationMode.PREFILL` 时，调用既有 `process_pending_chunked_abort()` 结算该 abort。
   - 复用既有路径：`prepare_abort`、`request_retirer.abort`、`release_prefill_sender`（在需要时）以及 abort output 发送都保持原有行为。
   - disagg PREFILL 保持原有 sender-aware 路径，不在 retract 阶段提前结算。
3. 再按原有逻辑收集并 `retract_all()` 其余请求；已被结算的取消请求已经 finished，不会再进入 `retract_reqs` 或重新入队。
4. 给 `Scheduler` 增加类级默认 `_pending_chunked_abort_req: Optional[Req] = None`，并在 `_retract_batches()` 中使用 `getattr(self, "_pending_chunked_abort_req", None)`，保证只继承 mixin 的测试 stub 也安全。

## 4. 测试计划

在 `test/registered/unit/managers/test_scheduler_pause_generation.py` 新增纯 CPU 回归 `test_retract_does_not_requeue_aborted_chunk`：

- 构造 scheduler，等待队列放一个 live `waiting`（priority=1），`chunked_reqs` 放被取消的 `cancelled`（priority=0，`kv.req_pool_idx=0`）。
- 调用 `scheduler.abort_request(AbortReq(rid=req.rid))`，再调用 `pause_generation(PauseGenerationReqInput(mode="retract"))`，再调用一次 `process_pending_chunked_abort()` 确保 marker 已清理。
- patch `request_retirer.release_kv_cache` 模拟释放 `req_pool_idx`，断言：
  - 等待队列仍只有原 `waiting`，被取消请求没有挤占它；
  - 被取消请求 `owner_list is None`、`finished_reason` 为 `FINISH_ABORT`；
  - `send_abort_output` 恰好调用一次且 rid 等于被取消请求；
  - `release_kv_cache` 恰好调用一次。
- 本地 Win11/WSL 不运行 pytest，交由 GitHub Actions `EDIDADA CI` 的 `base-a-test-cpu` 验证。
