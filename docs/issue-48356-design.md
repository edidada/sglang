# Issue #48356 设计文档：PD decode 重撤回时恢复 EAGLE draft relay 状态

## 1. 问题概述

- Issue：https://github.com/sgl-project/sglang/issues/48356
- 标题：`[Bug] disaggregation: Qwen EAGLE PD decode can produce corrupted output after retraction`
- 状态：OPEN、无 assignee、无关联 PR。历史 PR #48384 因机器人 idle PR 上限已关闭且未合并，当前无活跃实现。

在 Qwen3.8-Flash-Next 一类混合 Mamba/Attention 模型开启 NEXTN/EAGLE 的 PD disaggregation decode 场景中，decode worker 发生 KV memory pressure retraction 后，请求恢复可能输出重复数字片段，而不是请求中的验证码。日志显示同一个请求可能经历多次 retraction，`num_retractions` 可达数十次。

## 2. 复现步骤（来自 issue）

1. 启动 prefill TP2/EP2 与 decode TP2/EP2 的 Qwen3.8-Flash-Next PD worker，开启 NEXTN speculative decoding、overlap scheduling，并使用 NIXL GPU buffers。
2. 在 decode worker 上设置 `SGLANG_TEST_RETRACT=1 SGLANG_TEST_RETRACT_INTERVAL=4` 强制周期性撤回。
3. 并发发送 8 个请求，要求模型重复输出各自的 6 位数字码。
4. 基线在强制 retraction 时每轮约 1/8 请求失败：输出为 `7 3 9 3 9 3 9 ...` 一类重复片段；无强制 retraction 时 8/8 成功。

## 3. 根因

PD decode 收到 prefill 传来的首 token、top-k 概率和 hidden state 后，会在 `build_eagle_disagg_draft_input()` 中构造第一次 EAGLE draft input：

- `req.output_topk_p` / `req.output_topk_index` 保存 prefill 阶段传入的 draft relay；
- 开启 rejection sampling 时，`draft_probs` 由 `pd_first_draft_proposal(topk_index, vocab_size)` 生成；
- 这些状态在 decode 后续步中由 `future_map` relay buffers（overlap）或 `batch.spec_info`（非 overlap）持续更新。

发生 retraction 时，当前代码只备份 KV cache 与 recurrent state，`retract_decode` 释放请求行并调用 `reset_for_retract()`，但没有保存请求最新的 EAGLE draft relay。请求重新进入 prebuilt batch 时，`build_eagle_disagg_draft_input()` 仍读取旧的 `req.output_topk_p/index/hidden_states_tensor`，并由旧 top-k index 重新计算 proposal，导致 draft/verify 使用的分布与当前已生成 token 不一致，从而产生重复片段损坏。

当前主线已经把 overlap decode 的 retraction 前处理统一为 `DecodePressure` + `decode_retraction_strategy` 的 `snapshot` 路径：当策略为 `snapshot` 且存在 in-flight step 时，会在撤回前处理上一个 decode step。这保证了 KV snapshot 的一致性，但仍缺少 per-request EAGLE relay 的快照与恢复。

## 4. 修复方案

采用最小侵入的状态快照方案，只针对受影响的 Qwen EAGLE PD decode 请求：

1. **在 `Req` 上增加一次性快照字段**
   - `Req._init_generation()` 初始化 `retraction_draft_probs = None`；
   - 复用已有的 `output_topk_p`、`output_topk_index`、`hidden_states_tensor` 作为 relay 快照载体。

2. **新增 EAGLE relay 快照函数**
   - 在 `python/sglang/srt/speculative/eagle_disaggregation.py` 新增：
     - `should_snapshot_retracted_eagle_input(batch, disaggregation_mode)`：仅在 `decode` 模式、EAGLE（非 frozen-KV MTP）、架构属于 Qwen3.5 / Qwen3.5-MoE / Qwen4Exp 时返回 True；
     - `snapshot_retracted_eagle_input(req, batch_index, batch, future_map, overlap)`：
       - overlap 路径：按 `req.kv.req_pool_idx` 从 `future_map.topk_p_buf/topk_index_buf/hidden_states_buf/draft_probs_buf` 取当前行；
       - 非 overlap 路径：按 `batch_index` 从 `batch.spec_info.topk_p/topk_index/hidden_states/draft_probs` 取当前行；
       - 使用 `.detach().cpu().clone()` 脱离请求行，避免 row 被复用后数据被覆盖；
       - 当 hidden states / draft_probs 为 None 时保留原有 placeholder / None。

3. **在释放请求行之前触发快照**
   - `retract_decode` 新增可选回调 `before_retract(req, idx)`，在 `retract_victim()` 释放 row 之前调用；
   - `Scheduler._finish_running_batch()` 在满足 `should_snapshot_retracted_eagle_input()` 时传入快照回调，overlap 标志来自 `get_schedule().launches_before_result`。

4. **在恢复构造 draft input 时还原 proposal**
   - `build_eagle_disagg_draft_input()` 计算完 `pd_first_draft_proposal()` 后，若 `req.retraction_draft_probs` 存在，就把它拷贝回该请求的 `draft_probs` 行并清空一次性字段；
   - `topk_p/topk_index/hidden_states` 已通过快照写回 `Req` 原字段，因此重建的 `EagleDraftInput` 自动使用最新 relay。

## 5. 测试计划

新增纯 CPU 单元测试 `test/registered/unit/speculative/test_pd_eagle_retraction_snapshot.py`，使用 `register_cpu_ci(est_time=2, suite="base-a-test-cpu")` 注册，覆盖：

1. overlap 模式从 `future_map` row 快照 `topk_p/topk_index/hidden_states/draft_probs`，row 被复用后仍保留快照；随后 `build_eagle_disagg_draft_input` 恢复 proposal 并清空一次性字段。
2. overlap 模式在 `hidden_states_buf` / `draft_probs_buf` 为 None 时保留原 hidden states placeholder，且不产生 draft_probs 快照。
3. 非 overlap 模式从 `batch.spec_info` 按 `batch_index` 取对应请求行。
4. `retract_decode` 的 `before_retract` 回调严格先于 `request_retirer.retract` 执行，且成功撤回请求。
5. `should_snapshot_retracted_eagle_input` 正确区分模式、EAGLE 算法与 Qwen 架构。

本地不运行 pytest/benchmark；提交后 push 到 `edidada/ci` 触发 EDIDADA CI，检查编译、import 与 `base-a-test-cpu` 结果直至 success。
