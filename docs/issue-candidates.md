# SGLang 待解决 issue 候选池（只含 open 且无关联 PR）

- 扫描时间：2027-01-02（GitHub API 实时扫描 `sgl-project/sglang`）
- 扫描结果：上游 open issue **1290** 个；其中已有关联 PR **756** 个（已归档为 `docs/issue-<编号>.md`，见 [`issue-solved-and-pr-index.md`](./issue-solved-and-pr-index.md)）；**真正待解决（open 且无关联 PR）521 个**（扫描时 534 个，已修复归档 #60086、#49230、#56521、#59934、#54272、#58770、#51835、#55882、#47509、#45841、#57711、#50479、#50461），全部列在本文件第 2 节。2027-01-03 再归档 #53343 后待解决候选为 520 个。另：#64174、#64221 为 2027-01-02 扫描后新增的 open issue，原 521 候选表未包含，本轮已在本 fork 修复并归档，未计入上述扫描计数。
- 已解决/已有 PR 的 issue 不再进入定时任务取号池，避免重复解决；定时任务每轮仍需用 `gh issue view` / GraphQL 复核候选是否仍为 open、无 assignee、无新关联 PR。

## 0. 定时任务执行流程（每轮解决一个，参考 #63425）

1. 工作环境：Win11，仓库 `D:\develops\git\github\py\sglang`，分支 `edidada/ci`，`gh` 账号 `edidada`；**本地 Win11 与 WSL 都不编译、不跑 pytest/benchmark**。
2. 从第 1 节优先队列（或第 2 节完整池按编号顺序）取一个 issue；先复核：
   - `gh issue view <编号> --repo sgl-project/sglang --json number,title,state,body,labels,assignees,closedByPullRequestsReferences`
   - 条件：`state == OPEN`、无 assignee、`closedByPullRequestsReferences` 为空、未被本仓库 `docs/issue-<编号>.md` 收录；不满足则跳过，在候选表标注原因并继续取下一个。
   - 优先选择纯 Python / CPU 可单测的 issue（解析器、参数校验、配置、调度器状态机、文档、错误处理等）；GPU/NPU/RDMA/内核/性能类若无法在 CPU 复现则跳过，不要硬做。
3. 先在 `docs/` 新增设计文档 `docs/issue-<编号>-design.md`（问题复现、根因、修复方案、测试计划），`git add` + `git commit -m "docs: add issue #<编号> fix design [skip ci]"`，先落设计再改代码。
4. 修改 `python/sglang/...` 代码；在 `test/registered/unit/...` 新增纯 CPU 回归测试，使用 `register_cpu_ci(est_time=..., suite="base-a-test-cpu")` 注册。
5. `git commit` 后 `git push origin edidada/ci`，触发 `.github/workflows/edidada-ci.yml`（EDIDADA CI）；用 `gh run list --repo edidada/sglang --branch edidada/ci --limit 3`、`gh run view <run-id> --repo edidada/sglang --log` 查看编译、import 与 `base-a-test-cpu` 测试结果；失败则修复后重新 push，直至 success（不要本地编译/测试）。
6. 成功后，把问题、commit、修复文件、核心思路、测试方式与 CI success 结果回写到 `docs/issue-<编号>.md`，将该 issue 从本候选池移到已解决归档，并更新 `docs/issue-solved-and-pr-index.md`；提交 push（docs-only 可 `[skip ci]`）。同时到上游 issue 评论/核对（只读查询为主，除非用户明确要求，不向未授权上游仓库直接提 PR）。
7. 若 issue 已被他人认领、已有 PR、无法复现或涉及平台无法在 CPU 测试，标记为跳过并继续下一个；每轮只解决一个编号。

## 1. 优先取号队列（58 个，按“更可能在 CPU 修复”排序）

| 序号 | Issue | 标题 | 标签 | 更新时间 |
|---|---|---|---|---|
| 1 | [#63295](https://github.com/sgl-project/sglang/issues/63295) | [Bug] [Apple] Native MLX with LoRA enabled crashes the scheduler on the first base-model request | 无 | 2026-12-30 |
| 2 | [#62282](https://github.com/sgl-project/sglang/issues/62282) | [Feature] scheduler: Reduce Python work at the Rust TreeCore and server boundaries | 无 | 2026-12-31 |
| 3 | [#61878](https://github.com/sgl-project/sglang/issues/61878) | [Feature] Document the numerical range of native BF16 rmsnorm_scale and consider an opt-in scaled path | 无 | 2026-12-26 |
| 4 | [#61424](https://github.com/sgl-project/sglang/issues/61424) | [Feature] Generate a reference table for all Prometheus metrics (184 of 201 are not on the metrics page) | 无 | 2026-12-25 |
| 5 | [#59601](https://github.com/sgl-project/sglang/issues/59601) | [Bug] arm64-cpu: SIGSEGV in init_cpu_threads_env() when numa_node_of_cpu() returns -1 (Docker Desktop / non-NUMA VMs) | 无 | 2026-12-19 |
| 6 | [#59522](https://github.com/sgl-project/sglang/issues/59522) | [Feature] DeepEP v2: should SGLANG_DEEPEP_V2_NUM_MAX_DISPATCH_TOKENS_PER_RANK auto-derive its default instead of a flat 128? | 无 | 2026-12-19 |
| 7 | [#58900](https://github.com/sgl-project/sglang/issues/58900) | [Feature] Upstream native Nemotron-Labs-Sigma inference support | 无 | 2026-12-17 |
| 9 | [#58539](https://github.com/sgl-project/sglang/issues/58539) | [Feature] decisions: Qwen4 opens many answers with a bold marker, so first-token label scoring loses that mass (yes/no, choice); plus measured cold / cache-hit / batched variance | 无 | 2026-12-15 |
| 10 | [#57730](https://github.com/sgl-project/sglang/issues/57730) | [Bug] dsv4_request_window_copy: aliased overlapping copy CTA data race, negative-slot OOB read/write, ignored commit strides, and missing validation | 无 | 2026-12-23 |
| 11 | [#57332](https://github.com/sgl-project/sglang/issues/57332) | [Bug] benchmark: --max-concurrency excludes client queueing from TTFT/E2E/goodput | 无 | 2026-12-12 |
| 12 | [#57153](https://github.com/sgl-project/sglang/issues/57153) | [Feature] sampling: Support Trace Replay for Normal Decoding | 无 | 2026-12-11 |
| 13 | [#56747](https://github.com/sgl-project/sglang/issues/56747) | [Bug] Qwen3.6-35B-A3B, TP4 + `--ep-size 4` + `--enable-torch-compile`: greedy answers turn to garbage after the first token whenever decode runs at batch size 1 | 无 | 2026-12-28 |
| 14 | [#55926](https://github.com/sgl-project/sglang/issues/55926) | [Feature] [RFC] Support `thinking_temperature` for separate thinking and answer sampling | 无 | 2026-12-10 |
| 15 | [#55816](https://github.com/sgl-project/sglang/issues/55816) | [Feature] DeepSeek-V4.1 Prefill VPP: Upstreaming Roadmap | 无 | 2026-12-10 |
| 16 | [#55434](https://github.com/sgl-project/sglang/issues/55434) | [Feature] qwen4 tool-call parser: stream tool-call arguments incrementally | 无 | 2026-12-04 |
| 17 | [#55024](https://github.com/sgl-project/sglang/issues/55024) | [Feature] Complete sgl-router gateway loopback mode over sglang.api.v1 | 无 | 2026-12-23 |
| 18 | [#53934](https://github.com/sgl-project/sglang/issues/53934) | [Bug] --enable-return-routed-experts on ERNIE-4.5-VL: startup crash (config has `moe_k`, not `num_experts_per_tok`) and misplaced rows for mixed text/image batches | 无 | 2026-12-02 |
| 19 | [#53747](https://github.com/sgl-project/sglang/issues/53747) | [Bug] Benchmark client copies the full token ID list for every prefix-only request | 无 | 2026-11-29 |
| 20 | [#53079](https://github.com/sgl-project/sglang/issues/53079) | [Feature] rust/grpc: External DP-rank routing and disaggregation metadata parity on sglang.api.v1 | 无 | 2026-11-25 |
| 21 | [#52995](https://github.com/sgl-project/sglang/issues/52995) | [Bug] Out-of-vocab or negative token ids in custom_logit_processor / token_ids_logprobs crash the engine or silently mis-ban tokens | 无 | 2026-11-28 |
| 22 | [#51677](https://github.com/sgl-project/sglang/issues/51677) | [Feature] Return per-token predictions from /v1/classify | 无 | 2026-11-20 |
| 23 | [#51316](https://github.com/sgl-project/sglang/issues/51316) | [Feature] api.v1: metadata-only media items on a P/D decode request | 无 | 2026-12-02 |
| 24 | [#51223](https://github.com/sgl-project/sglang/issues/51223) | [Bug] /v1/responses subtracts 2 from max_output_tokens and rejects max_output_tokens=1 | 无 | 2026-12-04 |
| 25 | [#50921](https://github.com/sgl-project/sglang/issues/50921) | [Feature] Prune unused final-layer FFN computation for next-token generation | 无 | 2026-11-17 |
| 26 | [#50521](https://github.com/sgl-project/sglang/issues/50521) | [Bug][Humming] FP16 Stream-K GEMM produces NaNs for an exact-zero result | 无 | 2026-11-17 |
| 27 | [#50501](https://github.com/sgl-project/sglang/issues/50501) | [Feature] [Rust server] Encode only what a multi-turn chat prompt appends to an earlier prompt | 无 | 2026-11-14 |
| 28 | [#49494](https://github.com/sgl-project/sglang/issues/49494) | [Bug] scheduler_0 crashes with exit code -3 (SIGQUIT) during normal decode operation — no Python exception logged, likely C++ layer crash | 无 | 2026-11-12 |
| 29 | [#48703](https://github.com/sgl-project/sglang/issues/48703) | [Doc] sglang-diffusion guide subclasses ImageSamplingParams, which does not exist (the base class is SamplingParams) | 无 | 2026-11-10 |
| 30 | [#48502](https://github.com/sgl-project/sglang/issues/48502) | [Bug] DeepSeek-V4.1-Flash: every inference request crashes with IndexError at logits_processor.py:692 on sglang 26396bf566 (empty hidden_states from V4.1 forward) | 无 | 2026-11-10 |
| 31 | [#48465](https://github.com/sgl-project/sglang/issues/48465) | [Feature] Metric for time to first answer token (after reasoning) | 无 | 2026-11-04 |
| 32 | [#48336](https://github.com/sgl-project/sglang/issues/48336) | [Bug] GLM-5.3-Flash + glm47 tool grammar: enable_thinking=false bans </think>, so generation always runs to max_tokens | 无 | 2026-11-04 |
| 33 | [#48080](https://github.com/sgl-project/sglang/issues/48080) | [Feature]  Model registry: eager import of all model modules hides failures (one bad dependency → 0 models registered) and adds ~2 s startup | 无 | 2026-11-06 |
| 34 | [#47409](https://github.com/sgl-project/sglang/issues/47409) | [Bug] Attention-DP ranks are indistinguishable to routers and dashboards: `KvMetrics.data_parallel_rank` is always 0 and Prometheus series omit `dp_rank` | 无 | 2026-11-25 |
| 35 | [#47125](https://github.com/sgl-project/sglang/issues/47125) | [Bug] tokenizer post-load fixes ignore `--revision` (`revision` passed, `tokenizer_revision` read) | 无 | 2026-12-04 |
| 37 | [#45074](https://github.com/sgl-project/sglang/issues/45074) | [Feature] Offline batch runner for OpenAI batch files (follow-up to #7427) | 无 | 2026-11-03 |
| 38 | [#44374](https://github.com/sgl-project/sglang/issues/44374) | [Feature] [RFC] Opt-in `toktier` tokenizer backend: exact incremental and chunk-parallel tokenization on the CPU | 无 | 2026-11-16 |
| 39 | [#44187](https://github.com/sgl-project/sglang/issues/44187) | [Bug] Ordinary API key can trigger remote-instance weight export | 无 | 2026-12-04 |
| 40 | [#44142](https://github.com/sgl-project/sglang/issues/44142) | [Feature] Carry the next-token embedding row in the distributed sampling exchange (no separate embedding collective) | 无 | 2026-12-03 |
| 41 | [#42508](https://github.com/sgl-project/sglang/issues/42508) | [Bug] Scheduler aborts with `double free or corruption` inside the idle-loop invariant check (`session_held_tokens` walk); server hangs permanently afterwards | 无 | 2026-12-14 |
| 42 | [#42110](https://github.com/sgl-project/sglang/issues/42110) | [Bug] [Responses API] Replayed Codex turn is split into three assistant blocks (phase check in _merge_consecutive_assistant_messages), so the model learns to end its turn before the tool call | 无 | 2026-11-15 |
| 43 | [#40903](https://github.com/sgl-project/sglang/issues/40903) | [Bug] DeepSeek chunked-prefix prefill merges base-2 LSE into a natural-log merge_state_v2 (silent accuracy loss on every prefix-cache hit) | 无 | 2026-11-11 |
| 44 | [#38183](https://github.com/sgl-project/sglang/issues/38183) | [Bug] transformers pin (5.12.1) incompatible with main: import sglang fails on both sides of the version line | 无 | 2026-11-10 |
| 45 | [#38075](https://github.com/sgl-project/sglang/issues/38075) | [Feature] Enhancing api.v1 gRPC control plane and operability | 无 | 2026-12-30 |
| 46 | [#36669](https://github.com/sgl-project/sglang/issues/36669) | [Bug] GLM-5.3-Flash thinking output degenerates into repeated '!' under multi-tool agentic prompts | 无 | 2026-11-06 |
| 47 | [#18979](https://github.com/sgl-project/sglang/issues/18979) | [Feature] Profile the update weights from disk API of SGLang Diffusion | good first issue | 2026-11-24 |
| 48 | [#18427](https://github.com/sgl-project/sglang/issues/18427) | [Feature] Carefully remove duplicated cotents in SGLang Docs and SGLang Cooklook | documentation, good first issue | 2026-12-25 |
| 49 | [#3642](https://github.com/sgl-project/sglang/issues/3642) | [Feature] Automatically truncate when the maximum tokens are exceeded instead of throwing an error | good first issue | 2026-03-29 |
| 50 | [#3365](https://github.com/sgl-project/sglang/issues/3365) | [Feature] support `gather` instead of `all_gather` when gathering the logits | good first issue, help wanted | 2026-10-04 |
| 51 | [#3244](https://github.com/sgl-project/sglang/issues/3244) | [Feature] Add examples for running SGLang on Slurm | documentation, good first issue, help wanted | 2026-07-03 |
| 52 | [#3050](https://github.com/sgl-project/sglang/issues/3050) | [Bug] Decode Throughput Inconsistency Between bench_serving and Engine Logs | good first issue, help wanted | 2026-12-07 |
| 53 | [#62350](https://github.com/sgl-project/sglang/issues/62350) | [Proposal] [SAIL/PPU] DeepSeek-V4.1 TP=8 Rank-4 hidden-state amplification & DSPARK TARGET_VERIFY bad tokens (¾ / ½ / ¼) | 无 | 2026-12-28 |
| 54 | [#61317](https://github.com/sgl-project/sglang/issues/61317) | [Report] Qwen3-8B LoRA r16 on B300: on 1 of 12 synthetic adapters, SGLang LoRA logprobs are ~1.25x further from a float64 reference than vLLM | 无 | 2026-12-24 |
| 55 | [#60835](https://github.com/sgl-project/sglang/issues/60835) | [RFC] [Simulator] Preserve native SGLang CLI execution intent for CPU simulation and predictor consumption | 无 | 2026-12-23 |
| 56 | [#60540](https://github.com/sgl-project/sglang/issues/60540) | [RFC] api.v1: Optional runtime ownership fencing for external controllers | 无 | 2026-12-24 |
| 57 | [#59592](https://github.com/sgl-project/sglang/issues/59592) | [RFC] SymmEP: Zero-Dependency Native NVLink P2P/NVLS Symmetric-Memory MoE EP All-to-All | 无 | 2026-12-21 |
| 58 | [#59016](https://github.com/sgl-project/sglang/issues/59016) | [Tracking] Unify chat rendering, tokenization, and reasoning state on sglang-processor | 无 | 2026-12-31 |
| 59 | [#57870](https://github.com/sgl-project/sglang/issues/57870) | [RFC] Use XGrammar to draft tokens for structured outputs (GaaD) | 无 | 2026-12-18 |

## 2. 完整待解决候选池（520 个，open 且无关联 PR）

> 2027-01-02 定时轮复核跳过记录：优先队列中多项因已有活跃 PR 或属硬件/RFC/大功能类而跳过，例如 #55434（PR #55449/#60317）、#53079（#53080）、#51677（#51573 已合并）、#51316（#51560）、#48465（#48466）、#48080（#58761 等）、#40903（#46845）、#62325（#62394）；#63295 Apple MLX 专属，#62282 Rust/性能，#61878 CUDA/Triton 文档，#59601 arm64 C++，#57730 CUDA kernel，#51218 legacy Rust gateway 已移除，#49256 当前主分支已有控制消息异常边界。另 #40835 评论区指出上游有 open PR #42937/#44704，尽管 `closedByPullRequestsReferences` 为空也已判定跳过，并回退本轮误做的尝试。最终从完整候选池选取纯 Python/CPU 可单测的 #49230（仅有一个未合并的 closed draft PR #49231，无活跃 PR/assignee）。

> 2027-01-02 后续定时轮跳过记录：优先/完整池复核 #48336（OPEN PR #48645/#53126）、#45841（评论区指出 OPEN PR #51454）、#47409（comments 指出当前 main 上 `dp_rank` 已非 None，无法复现）、#49366（主线 commit `6328505dba` 已修复）；另 #55994（OPEN PR #59014）、#55739（OPEN PR #55890）、#57059（OPEN PR #61367/#60983）等已有活跃 PR。最终采用 open、无 assignee、无活跃关联 PR 且纯 CPU 可测的 #54272（Gumbel 水印上下文预算可配置；历史 PR #54372 已关闭未合并）。

> 2027-01-02 新一轮定时轮跳过记录：优先队列复核 #48703（评论指出已由 #46050 修复）、#47125（评论指出已由 #50803 修复）、#44187（评论指出已由 #50559 修复）、#42110（评论指出已由 #47096 修复）、#51223（评论指出主线已修复，当前 protocol.py 已无 `max_tokens -= 2`）、#55994/#55739/#57059 等已有活跃 PR；完整池复核 #52995（已有 OPEN PR #53001）、#52031（主线 weight_updater.py 已加入回滚 `model_config.model_path` 修复）、#51834（已修复）、#51832（已有 OPEN PR #64041）、#51837（默认允许本地媒体是现有安全测试明确覆盖的既有语义，改动会破坏大量测试）、#51835 评论中的 PR #52454 已关闭未合并且 issue 无 assignee/无活跃 PR。#33713、#39942 等为复杂调度或多后端范围过大类。最终选取 open、无 assignee、无活跃关联 PR、纯 Python/CPU 可单测的参数边界校验问题 #51835（`max_new_tokens` 与 `n` 服务端默认上限）。

> 2027-01-02 再下一轮定时轮跳过记录：优先队列复核 #57332（OPEN PR #57335）、#61424（OPEN PR #62726）、#53747（OPEN PR #53726）、#55434/#53079/#52995 等已有活跃 PR；完整池复核 #49901/#52664（legacy gateway 已移除）、#48472（OPEN PR #63008）、#48080（OPEN PR #58761/#48140/#58788）、#53510（评论说明已由合并 PR #57508 修复）、#49108（已由合并 PR #46823 修复，loader 已有 timeout）、#38183（环境版本漂移且无代码缺陷，评论建议关闭）、#3050（已有 assignee）、#3642（已由 PR #9391 修复）、#51699（已有 open PR）、#53215（对应文件已不在主线）、#56528（依赖其他未完成 PR）、#59263（OPEN PR #59519）、#55056（已有活跃 PR）、#51430（仅部分修复且剩余加载器事务范围过大）、#39092（评论指出已由 #39840 修复）。最终采用 open、无 assignee、无活跃关联 PR 且纯 Python/CPU 可测的 #55882（Qwen2 检查点缺失张量仍能成功加载；历史 PR #55918/#55919 均已关闭且未合并）。

> 2027-01-02 最新一轮定时轮跳过记录：优先/完整池复核 #59936（rotary_embedding 为 CUDA AOT/JIT host wrapper，无 CPU 复现）、#59463（滑动窗口已有 OPEN PR #62640/#59480）、#56830（在线权重更新失败关闭为跨组件大功能提案）、#61365（已有 OPEN PR #61367）、#62420（多协议视频输入为新功能且作者已有本地实现）、#57902（DSpark 短草稿长度涉及运行时/内核语义且伴随 GPU 贪心一致性未解）、#56396（linker prefetch 驱逐涉及 L3/linker 架构且评论称已有相关 PR）、#63960（Open PR #64004 同时处理该 loader 顺序的相邻问题，注释称主报错已由 #52796 消失，剩余为加载契约设计）、#39942（已有 OPEN PR #48912/#48915 覆盖模型 loader 的 KV scale 映射）、#38846（评论确认主诉求已落地）、#42548（SWA host pool sizing 为复杂缓存容量逻辑且评论称将由作者提 PR）、#51045（dtype 部分已由 #38362 合并，layout 部分已有 OPEN PR #52211）、#50030（`HybridLinearKVPool.register_mapping` 已在当前主线实现，原启动报错不再存在）、#48623（已有 OPEN PR #49974/#48939/#38371）、#48474（part 2 已有 OPEN PR #49359）、#56109（已有 OPEN PR #56127）、#56620（已有 OPEN PR #56625）、#63054（已有 OPEN PR #63055/#63033）、#47509 的关联关闭 PR #47534/#60135 未合并，OPEN PR #47519 只处理 relayed control request 目标 rank 归属、不解决端点地址选择，issue 无 assignee 且 `closedByPullRequestsReferences` 为空。最终采用 open、无 assignee、无活跃关联 PR、纯 Python/CPU 可测的 #47509（多节点 Rust server `gather_server_endpoints` 发布 loopback 或不可路由控制端点且仅 warning）。

> 2027-01-02 新一轮定时轮复核跳过记录：优先队列复核 #42110（评论指出已由 #47096 修复）、#51223（主线已修复）、#52995（已有 OPEN PR #53001）、#55994/#55739/#57059/#57332 等已有活跃 PR；完整池复核 #38846（主诉求已落地）、#39942（已有 OPEN PR #48912/#48915）、#51045（layout 部分已有 OPEN PR #52211）、#51430（分块权重更新仅部分修复且剩余加载器事务范围过大）、#56109（已有 OPEN PR #56127）。特别复查此前记录的 #45841：其评论区曾指向的 OPEN PR #51454 已于 2026-12-23 关闭且未合入，当前无其他活跃 PR、issue 仍 OPEN 且无 assignee、`closedByPullRequestsReferences` 为空；最终采用纯 Python/CPU 可单测的 #45841（max_new_tokens 应按输出上限而非预留整个上下文窗口校验）。

> 2027-01-02 后续定时轮跳过记录：优先/完整池复核 #53747（OPEN PR #53726）、#48080（OPEN PR #58761/#48140/#58788）、#61424（OPEN PR #62726）、#57709（OPEN PR #61946）、#48225（OPEN PR #48445）、#56990（主线 commit 9bfee57ce9 / PR #52719 已修复）、#19087/#18891/#10492/#3725/#11186/#3244 有 assignee 或已有 open PR、#5948 已由默认 chat-template 参数机制与文档 PR 覆盖、#8174 主线已处理、#50457 当前 configurator.py 已显式抛 RuntimeError、#50443 有 OPEN PR #52026、#55926（OPEN PR #55938）、#57153（实现 PR + 跨 Rust/proto 大功能）、#18979（OPEN PR #52691）、#49985（OPEN PR #53239）、#56029（OPEN PR #56032）、#63295（OPEN PR #63302）、#57333（OPEN PR #57336）、#3244（有 assignee 与 OPEN PR #58758/#47384）、#49916/#51630/#48475/#62314/#63611/#47657 等 RFC/大功能或设计待确认。最终采用 open、无 assignee、无活跃关联 PR 且纯配置/静态可测的 #57711（EOL Python/Rust pin 与 yanked Cargo crates）。

> 2027-01-02 新一轮定时轮跳过记录：优先/完整池复核 #53747（OPEN PR #53726）、#48080（OPEN PR #58761/#48140/#58788）、#61424（OPEN PR #62726）、#57709（PR #61946）、#48225（PR #48445）、#60512（Runcrate 文档需维护者确认且无回复）、#48465（OPEN PR #48466）、#59442（相关 PR #59470）、#57059（OPEN PR #61367/#60983）、#54347（OPEN PR #63653/#54374）、#57902（OPEN PR #62252）、#51837（OPEN PR #59332）、#51832（OPEN PR #64041）、#59936（CUDA/C++ host wrapper 无法在 CPU CI 编译验证）、#61269（执行元数据调试 API 属较大功能提案且设计未定）、#60835（模拟器 RFC Part1 已由 PR #60798 合并，Part2 涉及外部 AISimulate SDK 映射且范围较大）、#57486（Mori 安全报告涉及协议认证与无界描述符，认证默认方案较大）、#42508/#33713（原生堆损坏/复杂缓存问题）、#55739/#55994/#55434/#57332/#59263/#57153/#56700 等已有 PR 或硬件/基础设施属性。最终采用 open、无 assignee、无活跃关联 PR 且纯 CPU 静态可测的文档问题 #50479（Qwen3.8-27B 在 Ascend 910B 上的长上下文显存调优指南）。

> 2027-01-02 本轮定时轮跳过记录：优先队列复核 #61878（BF16 rmsnorm_scale 数值范围与 Triton/CUDA scaled path，需 GPU 内核验证，CPU 无法复现）、#58539（/v1/decisions 的 Qwen4 `**` 前缀打分方案属于产品设计选择且依赖维护者意见和 GPU 实测，非纯 CPU 修复）、#50447（评论区已有贡献者认领并由作者确认，虽无 assignee/PR 仍按已认领跳过）；完整池复核 #57676（ggml_dequantize 为 C++/CUDA AOT 内核空函数指针，CPU CI 无法编译验证）、#19612（评论区已有 OPEN PR #44068/#62064 及 #32434 交付说明）、#12562（评论区已有 OPEN PR #44125 并有人领取第二步）、#55394（RDNA iGPU 打包路径依赖未合并的 sgl-kernel PR #49512）、#49901（legacy sgl-model-gateway 已从 main 移除，替换后的 sgl-router 无 MCP 客户端）、#50450（说明已有 OPEN PR #50442）、#50488（要求 NPU profiling 验证 W8A8 decode 路径且范围较大）、#50478（部分结果仍标注 pending）。最终采用 open、无 assignee、无活跃关联 PR、纯文档/CPU 静态可测的 #50461（补充 Qwen3.8-27B 在 Ascend 910B 上的长上下文部署配置、标准化压测协议及 BF16/W8A8 结果对比）。

> 2027-01-03 本轮定时轮跳过记录：优先/完整池复核 #48336（存在 OPEN PR #48645/#53126，虽 `closedByPullRequestsReferences` 为空仍跳过）、#48474（part 1 已由 #49246 修复；part 2 已有 OPEN PR #49359 且当前主线已有 `SamplingParams.stop_token_ids_only` 实现）、#56620（OPEN PR #56625）、#48472（OPEN PR #63008）、#61878（OPEN PR #62921）、#48465（OPEN PR #48466）、#59463（相关 OPEN/Draft PR #47799/#59468/#59480/#62640）、#50447（评论已认领且已有 OPEN PR #54874/#50473）、#59442（评论称由他人合并 #54949 并认领 docs/diagnostics）、#49256（当前主线 `_serve_control_messages` 已捕获 malformed frame，且 `test_disaggregation_wire.py` 已有对应测试）、#40835（评论区已有多个修复 PR）、#51834（已由 #49915 修复）、#44187（已修复）、#3642（已由 #9391 修复）、#38183（混合环境/不可复现）、#5948（已有 `--default-chat-template-kwargs` 覆盖且多人认领）等。最终采用 open、无 assignee、无活跃关联 PR、纯 Python/CPU 可测的 #53343（debug_utils/dumper 无根 `forward()` 的 draft 模型如何按 step 分组）。

> 2027-01-03 下一轮定时轮选号记录：优先队列 #63295（OPEN PR #63302）、#62282（需 GPU/性能复现）、#61424（OPEN PR #62726）、#63727（sgl-router load_based 需要维护者决策且涉及 router + engine 跨语言改动，作者已有待提交改动）、#62988（OPEN PR #62726 相关或性能类）、#60941（Slack 外部 join/权限运营问题，无代码修复点）；同时复核扫描后新增 issue：#64108/#64109/#64110/#64111/#64135/#64198/#64192/#64006/#64050/#64138 等均已有对应 OPEN PR 或 linked PR，跳过。最终采用扫描后新增、复核为 OPEN 且无 assignee、无关联 PR、无评论认领、纯 Python/CPU 参数校验可测的 #64221（`--grammar-backend outlines` 与 speculative decoding 不兼容时启动阶段拒绝）。

| Issue | 标题 | 标签 | 更新时间 |
|---|---|---|---|
| [#63960](https://github.com/sgl-project/sglang/issues/63960) | [Bug] ShardedStateLoader runs process_weights_after_loading before loading saved tensors (NVFP4 MoE sharded_state reload fails on v1.0.1) | 无 | 2027-01-01 |
| [#63903](https://github.com/sgl-project/sglang/issues/63903) | [Bug] Signed int32 index overflow across MoE Triton kernels in ep_moe_kernels.py | 无 | 2027-01-01 |
| [#63823](https://github.com/sgl-project/sglang/issues/63823) | [Bug] DeepSeek-V4.1: a short prompt behind a longer one with the same prefix is answered from late-layer KV that was never written for it | 无 | 2027-01-01 |
| [#63811](https://github.com/sgl-project/sglang/issues/63811) | DSpark at batch 1 on a 70 W T4: alpha 2.17, c 4.44, speedup 0.71x | 无 | 2027-01-01 |
| [#63727](https://github.com/sgl-project/sglang/issues/63727) | [Bug] sgl-router: `load_based` collapses without a shared L3 store, at a load `cache_aware` handles | 无 | 2027-01-01 |
| [#63708](https://github.com/sgl-project/sglang/issues/63708) | [Feature] BF16 GEMM for 2-16 rows on Hopper (small-batch decode) | 无 | 2026-12-31 |
| [#63707](https://github.com/sgl-project/sglang/issues/63707) | [Feature] flash-attn: FA4 SM90 decode auto split is slower than no split at head_dim 512, batch 32 | 无 | 2027-01-01 |
| [#63706](https://github.com/sgl-project/sglang/issues/63706) | [Feature] Choose the decode attention backend by batch size | 无 | 2026-12-31 |
| [#63694](https://github.com/sgl-project/sglang/issues/63694) | [Feature] Support multi-branch NGRAM speculative decoding for Qwen4-35B-A3B | 无 | 2026-12-31 |
| [#63642](https://github.com/sgl-project/sglang/issues/63642) | [RFC] Reduce Pipeline-Parallel Host Synchronization with Framed Binary Metadata, Demand-Driven Receive-Ahead, and Local SHM Transport | 无 | 2026-12-31 |
| [#63611](https://github.com/sgl-project/sglang/issues/63611) | [Feature] Benchmark session-aware radix eviction after prefix rewrites | 无 | 2026-12-31 |
| [#63569](https://github.com/sgl-project/sglang/issues/63569) | [RFC] Coordinated Multi-GPU DP-Attention Prefill and Speculative Decoding for DFLASH | 无 | 2026-12-31 |
| [#63550](https://github.com/sgl-project/sglang/issues/63550) | [NPU] [Roadmap] MiniMax-M3 Support & Optimization on Ascend A5 (arch35) | 无 | 2027-01-01 |
| [#63295](https://github.com/sgl-project/sglang/issues/63295) | [Bug] [Apple] Native MLX with LoRA enabled crashes the scheduler on the first base-model request | 无 | 2026-12-30 |
| [#63213](https://github.com/sgl-project/sglang/issues/63213) | [CI] [NPU] The NPU nightly on main has failed every night since 2026-12-08 (22/22 runs); the GLM-5.3 32P PCP GPQA case is SIGKILLed on the prefill node | 无 | 2026-12-30 |
| [#63178](https://github.com/sgl-project/sglang/issues/63178) | [RFC] [NPU] Support Tencent Hy4.1-flash on Ascend | 无 | 2026-12-30 |
| [#63156](https://github.com/sgl-project/sglang/issues/63156) | [RFC] Unified & Pluggable Multimodal Embedding Cache Offload for Colocated and EPD Deployments | 无 | 2026-12-30 |
| [#63116](https://github.com/sgl-project/sglang/issues/63116) | [Feature] paged-experts: run the disk tier on Arm hosts (GH200 / GB200) | 无 | 2027-01-01 |
| [#63054](https://github.com/sgl-project/sglang/issues/63054) | [Bug] kv-events: sgl-router and sgl-kv-indexer forget a block while the worker still caches a copy | 无 | 2026-12-30 |
| [#62988](https://github.com/sgl-project/sglang/issues/62988) | [Bug] Vision attention backends silently drop window_size and sinks (MiMo-VL small text unreadable on Blackwell) | 无 | 2026-12-31 |
| [#62859](https://github.com/sgl-project/sglang/issues/62859) | [Feature] Request checkpointing and live migration | 无 | 2026-12-29 |
| [#62681](https://github.com/sgl-project/sglang/issues/62681) | [Feature] RFC: Heterogeneous PD Disaggregation with Format-Converting Transfers | 无 | 2026-12-29 |
| [#62646](https://github.com/sgl-project/sglang/issues/62646) | [Bug] speculative: Draft tree branches are extended with another branch's draft KV cache | 无 | 2026-12-29 |
| [#62559](https://github.com/sgl-project/sglang/issues/62559) | [Bug] glm_loop (GLM-5.4 Day-0): scatter/gather index-out-of-bounds crash under concurrent prefills with attention context-parallel | 无 | 2026-12-29 |
| [#62550](https://github.com/sgl-project/sglang/issues/62550) | Work in progress: block-cost calibration and estimation for balanced PP | 无 | 2026-12-30 |
| [#62533](https://github.com/sgl-project/sglang/issues/62533) | [NPU] Reduce host-bound bubble | 无 | 2026-12-29 |
| [#62420](https://github.com/sgl-project/sglang/issues/62420) | [Feature] Unify inline MP4 video input support across Chat Completions, Messages and Responses | 无 | 2026-12-28 |
| [#62398](https://github.com/sgl-project/sglang/issues/62398) | [Feature] [RFC] Multi-Future Drafting (MFD) as a speculative-decoding plugin | 无 | 2026-12-28 |
| [#62350](https://github.com/sgl-project/sglang/issues/62350) | [Proposal] [SAIL/PPU] DeepSeek-V4.1 TP=8 Rank-4 hidden-state amplification & DSPARK TARGET_VERIFY bad tokens (¾ / ½ / ¼) | 无 | 2026-12-28 |
| [#62349](https://github.com/sgl-project/sglang/issues/62349) | [RFC] Converged Model Loading Interface (Raw, Snapshot, VMM, and Live Updates) | RFC | 2026-12-31 |
| [#62325](https://github.com/sgl-project/sglang/issues/62325) | [Bug] DeepSeek-V4/V4.1: response_format grammar enforced inside <think> when SGLANG_DEFAULT_THINKING=1, content is empty | bug | 2026-12-28 |
| [#62314](https://github.com/sgl-project/sglang/issues/62314) | [Feature] Allow more than one long prompt in chunked prefill at a time | 无 | 2026-12-28 |
| [#62282](https://github.com/sgl-project/sglang/issues/62282) | [Feature] scheduler: Reduce Python work at the Rust TreeCore and server boundaries | 无 | 2026-12-31 |
| [#61878](https://github.com/sgl-project/sglang/issues/61878) | [Feature] Document the numerical range of native BF16 rmsnorm_scale and consider an opt-in scaled path | 无 | 2026-12-26 |
| [#61582](https://github.com/sgl-project/sglang/issues/61582) | [RFC] Per-Forward Dynamic Expert Migration for SM90 MegaMoE (DeepGEMM + SGLang) | 无 | 2026-12-25 |
| [#61424](https://github.com/sgl-project/sglang/issues/61424) | [Feature] Generate a reference table for all Prometheus metrics (184 of 201 are not on the metrics page) | 无 | 2026-12-25 |
| [#61394](https://github.com/sgl-project/sglang/issues/61394) | [RFC] PP prefill for looped transformers: unroll the loop and split by the work of each layer | 无 | 2026-12-31 |
| [#61365](https://github.com/sgl-project/sglang/issues/61365) | [Feature] Guard against generating from a partially prefilled prompt | 无 | 2026-12-25 |
| [#61317](https://github.com/sgl-project/sglang/issues/61317) | [Report] Qwen3-8B LoRA r16 on B300: on 1 of 12 synthetic adapters, SGLang LoRA logprobs are ~1.25x further from a float64 reference than vLLM | 无 | 2026-12-24 |
| [#61290](https://github.com/sgl-project/sglang/issues/61290) | [Feat][HiSparse] Periodic KV retrieval reuse (retrieve_stride / StrideKV) | 无 | 2026-12-24 |
| [#61278](https://github.com/sgl-project/sglang/issues/61278) | [Feature] [RFC] [HiCache] Pluggable Auxiliary Memory Tier | 无 | 2026-12-30 |
| [#61269](https://github.com/sgl-project/sglang/issues/61269) | [Feature] Expose model role alongside the active ForwardBatch for debugging | 无 | 2026-12-24 |
| [#61212](https://github.com/sgl-project/sglang/issues/61212) | [Tracking] GLM-5.4 MXFP4-FP8 on 8× H20: validated fixes and launch configuration | 无 | 2026-12-31 |
| [#60941](https://github.com/sgl-project/sglang/issues/60941) | Cannot join SGL slack Channel | 无 | 2026-12-31 |
| [#60934](https://github.com/sgl-project/sglang/issues/60934) | Qwen4 BF16 TP8 + DFlash2 hangs in GDN/FLA extend on Hygon BW (DTK 26.04.1, sglang 0.5.23+hcu.dtk26041) | 无 | 2026-12-23 |
| [#60835](https://github.com/sgl-project/sglang/issues/60835) | [RFC] [Simulator] Preserve native SGLang CLI execution intent for CPU simulation and predictor consumption | 无 | 2026-12-23 |
| [#60673](https://github.com/sgl-project/sglang/issues/60673) | [Feature][RFC] Declare capabilities for all SGLang attention backends and make FA3 hardware-agnostic | 无 | 2026-12-24 |
| [#60660](https://github.com/sgl-project/sglang/issues/60660) | [Tracking] SGLang Performance Optimization on RTX PRO 6000 Blackwell (SM120) | 无 | 2027-01-01 |
| [#60553](https://github.com/sgl-project/sglang/issues/60553) | [Roadmap] KV Transfer Optimization in PD Disaggregation | 无 | 2026-12-29 |
| [#60540](https://github.com/sgl-project/sglang/issues/60540) | [RFC] api.v1: Optional runtime ownership fencing for external controllers | 无 | 2026-12-24 |
| [#60512](https://github.com/sgl-project/sglang/issues/60512) | [Feature] Docs: Cloud GPU deployment guide for Runcrate | 无 | 2026-12-22 |
| [#60325](https://github.com/sgl-project/sglang/issues/60325) | [RFC] HiCacheNixlSegment: Pre-Allocated Segment-Ring Local NVMe Storage Backend for HiCache (NIXL POSIX) | 无 | 2026-12-21 |
| [#60277](https://github.com/sgl-project/sglang/issues/60277) | [Bug] [ROCm] Qwen3.8-Flash-Next-FP8 with HiCache: scheduler aborts on a device-side assert in extend metadata once the KV pool saturates (regression in nightly 20261217) | 无 | 2026-12-22 |
| [#60276](https://github.com/sgl-project/sglang/issues/60276) | [Bug] [ROCm] Qwen3.8-Flash-Next-FP8 with HiCache: scheduler aborts on a device-side assert in extend metadata once the KV pool saturates (regression in nightly 20261217) | 无 | 2026-12-21 |
| [#60239](https://github.com/sgl-project/sglang/issues/60239) | [NVIDIA] Mistral 5 and Mistral Large 4 Perf Tracking (SM90 / SM100) | 无 | 2026-12-29 |
| [#60165](https://github.com/sgl-project/sglang/issues/60165) | [Bug] muse_glimmer 1.5 + DFLASH on TP2 (sm_120): draft-verify CUDA graph capture hangs / server never becomes healthy | 无 | 2026-12-23 |
| [#60115](https://github.com/sgl-project/sglang/issues/60115) | [Feature] [RFC] srt: Cold start in 30–65 s for 284B–2.8T LLMs (DSv4 Flash 137 → 31 s, GLM-5.3 341 → 44 s, DSv4 Pro 415 → 49 s, Kimi K3.1 Pro 2080 → 64 s | 无 | 2026-12-27 |
| [#60109](https://github.com/sgl-project/sglang/issues/60109) | [CI] 5090-sm5 host: nvidia-smi hangs again since 2026-12-21 05:58 UTC, every 1-gpu-5090 job on it times out (recurrence of #58029) | 无 | 2026-12-21 |
| [#60101](https://github.com/sgl-project/sglang/issues/60101) | [NPU] lm_head communication redundancy | 无 | 2026-12-21 |
| [#60062](https://github.com/sgl-project/sglang/issues/60062) | [Feature] Support Prefill-side HiCache L2 for DeepSeek-V4.1 CAKE NVFP4 sparse MLA on SM120 | 无 | 2026-12-21 |
| [#59973](https://github.com/sgl-project/sglang/issues/59973) | [Tracking] Mistral 5 (Flash & Nano) Hopper (SM90) Performance | 无 | 2026-12-24 |
| [#59950](https://github.com/sgl-project/sglang/issues/59950) | [Bug] Qwen3-VL / Qwen3.5 / Qwen3.8 video: long videos still OOM in one ViT forward and whole-video pixel upload; frame groups not enabled for Qwen3.5; double resize at factor 28 | 无 | 2026-12-21 |
| [#59936](https://github.com/sgl-project/sglang/issues/59936) | [Bug] rotary_embedding reads/writes out of bounds when rot_dim > head_size (host wrapper does not validate rot_dim <= head_size) | 无 | 2026-12-20 |
| [#59872](https://github.com/sgl-project/sglang/issues/59872) | [Roadmap] Engine Snapshot and Replay for SGLang | 无 | 2026-12-30 |
| [#59652](https://github.com/sgl-project/sglang/issues/59652) | [Feature] Honor per-request sampling seeds in UNO speculative decoding | 无 | 2026-12-20 |
| [#59631](https://github.com/sgl-project/sglang/issues/59631) | [RFC] Batch-size-adaptive draft_token_num for NgramVerifyInput / CustomSpecAlgo tree workers | 无 | 2026-12-20 |
| [#59629](https://github.com/sgl-project/sglang/issues/59629) | [NPU] [Roadmap] Muse Glimmer 1.5 (30B + DFlash-2) Day-0 Support & Optimization on Ascend 950 (arch35) | 无 | 2026-12-21 |
| [#59601](https://github.com/sgl-project/sglang/issues/59601) | [Bug] arm64-cpu: SIGSEGV in init_cpu_threads_env() when numa_node_of_cpu() returns -1 (Docker Desktop / non-NUMA VMs) | 无 | 2026-12-19 |
| [#59592](https://github.com/sgl-project/sglang/issues/59592) | [RFC] SymmEP: Zero-Dependency Native NVLink P2P/NVLS Symmetric-Memory MoE EP All-to-All | 无 | 2026-12-21 |
| [#59591](https://github.com/sgl-project/sglang/issues/59591) | [RFC] Declarative MoE Execution, Weight-Layout & Capacity Budget Planner | 无 | 2026-12-21 |
| [#59574](https://github.com/sgl-project/sglang/issues/59574) | SM120 sparse GQA prefill test compares bitwise; fails on a real RTX 5060 Ti | 无 | 2026-12-25 |
| [#59522](https://github.com/sgl-project/sglang/issues/59522) | [Feature] DeepEP v2: should SGLANG_DEEPEP_V2_NUM_MAX_DISPATCH_TOKENS_PER_RANK auto-derive its default instead of a flat 128? | 无 | 2026-12-19 |
| [#59503](https://github.com/sgl-project/sglang/issues/59503) | [Feature] TP block replication ("knapsack") for TP over slow inter-node links | 无 | 2026-12-18 |
| [#59494](https://github.com/sgl-project/sglang/issues/59494) | [Feature][kv-control]: Soft eviction_priority (sum aggregation) & Hybrid Full+Mamba Support for OOB Session KV Control (#45189) | 无 | 2026-12-18 |
| [#59463](https://github.com/sgl-project/sglang/issues/59463) | [Bug] Missing sliding-window settings in Phi-3, Mistral and StarCoder2 attention paths, with degraded long-prompt outputs observed on Phi-3 | 无 | 2026-12-20 |
| [#59442](https://github.com/sgl-project/sglang/issues/59442) | [Bug] shortest-prefill-first starves long uncached prompts under sustained load (aging is off by default) | 无 | 2026-12-21 |
| [#59263](https://github.com/sgl-project/sglang/issues/59263) | [Bug] Multi-node DP Attention startup can fail due to unnecessary port availability checks | 无 | 2026-12-19 |
| [#59240](https://github.com/sgl-project/sglang/issues/59240) | [DeepSeek-V4.1] Prefill Indexer score tiles still OOM on long cold prompts; which fix direction is wanted? | 无 | 2026-12-21 |
| [#59235](https://github.com/sgl-project/sglang/issues/59235) | [RFC] Partitioned unified-memory devices: quota detection and weight-aware KV sizing (follow-up to #47655) | 无 | 2027-01-01 |
| [#59016](https://github.com/sgl-project/sglang/issues/59016) | [Tracking] Unify chat rendering, tokenization, and reasoning state on sglang-processor | 无 | 2026-12-31 |
| [#59010](https://github.com/sgl-project/sglang/issues/59010) | [Bug] FA3 changes the last BF16 attention output between q_len 9 and 10 on H100 (head_dim=64) | 无 | 2026-12-29 |
| [#59004](https://github.com/sgl-project/sglang/issues/59004) | [CI] 1-gpu-h100 PR jobs wait about 12 hours: H100 work per PR grew by a third in a week; proposals to cut it | ci | 2026-12-21 |
| [#58999](https://github.com/sgl-project/sglang/issues/58999) | [Feature] Reuse the text prefix across different images on Qwen4-35B-A3B | 无 | 2026-12-18 |
| [#58943](https://github.com/sgl-project/sglang/issues/58943) | [RFC] Bootstrap a weight cache daemon from a weight snapshot | 无 | 2026-12-17 |
| [#58941](https://github.com/sgl-project/sglang/issues/58941) | [CI] Approved fork-PR workflow runs (including required Lint) sometimes stay queued with zero jobs | ci | 2026-12-17 |
| [#58919](https://github.com/sgl-project/sglang/issues/58919) | [Feature] [HiCache] Support buffer_only with DCP for L3 storage | 无 | 2026-12-17 |
| [#58900](https://github.com/sgl-project/sglang/issues/58900) | [Feature] Upstream native Nemotron-Labs-Sigma inference support | 无 | 2026-12-17 |
| [#58699](https://github.com/sgl-project/sglang/issues/58699) | [Roadmap][PD Disaggregation] Deferred Decode KV Allocation & Late Decode DP Placement (prefill_start + Router-Level Handoff) | 无 | 2026-12-31 |
| [#58594](https://github.com/sgl-project/sglang/issues/58594) | [RFC] [NPU] Enable Ascend kernel evaluation with SGLang's RSI forward hot reload plugin | 无 | 2026-12-16 |
| [#58539](https://github.com/sgl-project/sglang/issues/58539) | [Feature] decisions: Qwen4 opens many answers with a bold marker, so first-token label scoring loses that mass (yes/no, choice); plus measured cold / cache-hit / batched variance | 无 | 2026-12-15 |
| [#58440](https://github.com/sgl-project/sglang/issues/58440) | DeepSeek-V4.1-Flash-1214: BOS-sensitive short-context collapse — regression and opt-in mitigation | 无 | 2026-12-23 |
| [#58397](https://github.com/sgl-project/sglang/issues/58397) | [RFC] Extend automatic NUMA binding to additional accelerator backends | 无 | 2026-12-15 |
| [#58235](https://github.com/sgl-project/sglang/issues/58235) | [Feature] Serve Cloudflare/clef-2 (Qwen4-MoE + joint schema head) on /v1/systemone | 无 | 2026-12-15 |
| [#58049](https://github.com/sgl-project/sglang/issues/58049) | [NPU] Follow-up: align FP8 SwiGLU clamp-before-SiLU and move npu_clipped_swiglu into sgl-kernel-npu | 无 | 2026-12-18 |
| [#57998](https://github.com/sgl-project/sglang/issues/57998) | [RFC] EPD: Let Prefill provide the final multimodal prompt layout to Decode | 无 | 2026-12-16 |
| [#57965](https://github.com/sgl-project/sglang/issues/57965) | [Bug] DeepGEMM MoE auto layout makes eager prefill output depend on free GPU memory | 无 | 2026-12-14 |
| [#57902](https://github.com/sgl-project/sglang/issues/57902) | [Feature/Bug] DSpark enforces speculative_num_draft_tokens == gamma + 1, blocking shorter offload-friendly draft lengths (k < 8) | 无 | 2026-12-14 |
| [#57870](https://github.com/sgl-project/sglang/issues/57870) | [RFC] Use XGrammar to draft tokens for structured outputs (GaaD) | 无 | 2026-12-18 |
| [#57738](https://github.com/sgl-project/sglang/issues/57738) | [Bug] (v0.5.17 and earlier): silent multimodal feature corruption via CUDA IPC pool CPU-acknowledge race — independently confirmed by dynamic analysis (fixed on main by #33949) | 无 | 2026-12-13 |
| [#57730](https://github.com/sgl-project/sglang/issues/57730) | [Bug] dsv4_request_window_copy: aliased overlapping copy CTA data race, negative-slot OOB read/write, ignored commit strides, and missing validation | 无 | 2026-12-23 |
| [#57725](https://github.com/sgl-project/sglang/issues/57725) | [Bug] HiCache buffer_only: grid-aligned final GDN/Mamba checkpoint can limit external-storage prefix reuse (32K: 87.5% → 99.8%) | 无 | 2026-12-21 |
| [#57723](https://github.com/sgl-project/sglang/issues/57723) | [Feature] KV-preserving drain: move idle session KV to surviving workers before a worker shuts down | 无 | 2026-12-13 |
| [#57709](https://github.com/sgl-project/sglang/issues/57709) | [diffusion] LTX-2.3 eval requests (rollout=False) fail with 500 at guidance_scale 1.0 | 无 | 2026-12-13 |
| [#57676](https://github.com/sgl-project/sglang/issues/57676) | [Bug] gguf: ggml_dequantize segfaults (null function pointer) for unquantized F32/F16/BF16 and unsupported types | 无 | 2026-12-23 |
| [#57587](https://github.com/sgl-project/sglang/issues/57587) | [RFC] Keeping SGLang's FA4 kernels in sync with upstream FlashAttention | 无 | 2026-12-20 |
| [#57486](https://github.com/sgl-project/sglang/issues/57486) | [Bug] Mori PD transfer backend accepts unauthenticated REGISTER/TRANSFER control messages and unbounded memory-descriptor lists on the prefill rank socket | 无 | 2026-12-12 |
| [#57482](https://github.com/sgl-project/sglang/issues/57482) | [Feature] Hidden states for radix-cache hits (or a per-request cache bypass) with --enable-return-aux-hidden-states | 无 | 2026-12-12 |
| [#57431](https://github.com/sgl-project/sglang/issues/57431) | # [Bug] DeepSeek-V4.1 SWA cache on H200 skips reference FP8 G32 rounding on RoPE channels | 无 | 2026-12-14 |
| [#57333](https://github.com/sgl-project/sglang/issues/57333) | [Perf] cookbook: SM120 MTP recipes omit --linear-attn-verify-backend triton, disabling lossless GDN ring (~12% KV pool) | 无 | 2026-12-15 |
| [#57332](https://github.com/sgl-project/sglang/issues/57332) | [Bug] benchmark: --max-concurrency excludes client queueing from TTFT/E2E/goodput | 无 | 2026-12-12 |
| [#57311](https://github.com/sgl-project/sglang/issues/57311) | [NVIDIA] Qwen4-35B-A3B Blackwell Perf Tracking | 无 | 2027-01-01 |
| [#57277](https://github.com/sgl-project/sglang/issues/57277) | [Bug] OOB memory accesses, ignored inner strides, int32 offset overflows, and no_combine remote-route leakage in ep_moe_kernels.py / deep_gemm.py | 无 | 2026-12-11 |
| [#57153](https://github.com/sgl-project/sglang/issues/57153) | [Feature] sampling: Support Trace Replay for Normal Decoding | 无 | 2026-12-11 |
| [#57123](https://github.com/sgl-project/sglang/issues/57123) | [Bug][SM100] _use_jit_softmax() lacks vocab_size capacity guard — crashes softmax.cuh:321 on B200 with Qwen4 (vocab_size=248320) | 无 | 2026-12-10 |
| [#57059](https://github.com/sgl-project/sglang/issues/57059) | [Bug] Scheduler dies with AssertionError in add_input_logprob_return_values (len(input_token_logprobs_val) != relevant_tokens_len) when an echo+logprobs completion runs in a busy chunked-prefill batch (Qwen3.5-4B) | 无 | 2026-12-25 |
| [#57030](https://github.com/sgl-project/sglang/issues/57030) | [Bug] pd: Mooncake TCP KV transfers fail at page size 1 once the decode server has running requests | 无 | 2026-12-16 |
| [#57022](https://github.com/sgl-project/sglang/issues/57022) | [Bug] Deterministic mode: Qwen4 sparse-attention (QSA) decode on SM120 still depends on batch size (FlashInfer trtllm KV split) | 无 | 2026-12-15 |
| [#56990](https://github.com/sgl-project/sglang/issues/56990) | [Bug] DSpark: a prefill that fits in free request slots can wait for the decode batch to drain | 无 | 2026-12-10 |
| [#56938](https://github.com/sgl-project/sglang/issues/56938) | [Performance] v1.0.0: Humming indexed decode loses 33% throughput per GPU from EP4 to EP8 at fixed local batch on H20 | 无 | 2026-12-10 |
| [#56924](https://github.com/sgl-project/sglang/issues/56924) | dgx spark CI in sglang | 无 | 2026-12-10 |
| [#56891](https://github.com/sgl-project/sglang/issues/56891) | [Bug] Qwen4-35B-A3B EAGLE (NEXTN) verify crashes with "invalid resource handle" on SM89 (L20) | 无 | 2026-12-14 |
| [#56873](https://github.com/sgl-project/sglang/issues/56873) | [Bug] [AMD] v1.0.0 MI300X image: routed-expert swiglu_limit not applied (bundled aiter 581579ab); fixed on main | 无 | 2026-12-10 |
| [#56830](https://github.com/sgl-project/sglang/issues/56830) | [Feature] Fail closed after a partial online weight update and report the update state | 无 | 2026-12-09 |
| [#56747](https://github.com/sgl-project/sglang/issues/56747) | [Bug] Qwen3.6-35B-A3B, TP4 + `--ep-size 4` + `--enable-torch-compile`: greedy answers turn to garbage after the first token whenever decode runs at batch size 1 | 无 | 2026-12-28 |
| [#56708](https://github.com/sgl-project/sglang/issues/56708) | [Feature] Support black-forest-labs/flung-8b (language flow model) | 无 | 2026-12-09 |
| [#56703](https://github.com/sgl-project/sglang/issues/56703) | [Bug][NPU] DSV4 on Ascend A2: deterministic 507018 (0x2a, EL0004) during steady-state decode — config variables ruled out | 无 | 2026-12-09 |
| [#56702](https://github.com/sgl-project/sglang/issues/56702) | [Discussion] marlin (dense GEMM): same unsynchronized stage refill as the MoE kernel | 无 | 2026-12-11 |
| [#56700](https://github.com/sgl-project/sglang/issues/56700) | [Bug] nightly-cu134 does not get published for 6 days, as ARM build job fails | 无 | 2026-12-09 |
| [#56620](https://github.com/sgl-project/sglang/issues/56620) | [Feature] dumper: Record the executed module tree and call stacks alongside tensor dumps | 无 | 2026-12-10 |
| [#56582](https://github.com/sgl-project/sglang/issues/56582) | [Bug] [NPU] Unquantized MoE: FRACTAL_NZ format corruption on in-place weight reload (RL weight updates) | 无 | 2026-12-09 |
| [#56528](https://github.com/sgl-project/sglang/issues/56528) | [Bug] PD accepts a decode with a different --mamba-ssm-dtype of the same width | 无 | 2026-12-09 |
| [#56505](https://github.com/sgl-project/sglang/issues/56505) | [Bug] Deterministic inference: propagate batch-invariant tuning to Humming indexed MoE | 无 | 2026-12-09 |
| [#56470](https://github.com/sgl-project/sglang/issues/56470) | [Bug] softcap.py: grid puts num_tokens on CUDA grid axis Y, crashing with CUDA invalid argument at >= 65536 tokens | 无 | 2026-12-24 |
| [#56469](https://github.com/sgl-project/sglang/issues/56469) | [Bug] mxfp8_swizzled_triton.py: _mx_e8m0_from_amax clamps E8M0 exponent 255 to 247, turning +inf/NaN into finite values | 无 | 2026-12-09 |
| [#56468](https://github.com/sgl-project/sglang/issues/56468) | [Bug] attn_residual.py: _score_kernel writes out of bounds past scores[T, 16] when nvb >= 16 | 无 | 2026-12-09 |
| [#56396](https://github.com/sgl-project/sglang/issues/56396) | [Bug] linker: prefetch mode evicts read-back KV before its request is scheduled | 无 | 2026-12-16 |
| [#56267](https://github.com/sgl-project/sglang/issues/56267) | [RFC] [Ascend] Establish SGLang NPU development skills | 无 | 2026-12-26 |
| [#56209](https://github.com/sgl-project/sglang/issues/56209) | [Cookbook / Benchmark] Qwen4-35B-A3B NVFP4 (Baseline / MTP / DFlash2) on RTX 5090 (SM120): cc=1 benchmarks and recipe feedback | 无 | 2026-12-08 |
| [#56189](https://github.com/sgl-project/sglang/issues/56189) | [Bug] Context Parallel (attn-cp-size=2) + EAGLE on B300 with GLM-5.3 (MLA/DSA): startup assert in dense-fp8 DeepGEMM scale TMA alignment (v0.5.2x) and scheduler→detokenizer deadlock after the first CP batch (v1.0.x) | 无 | 2026-12-14 |
| [#56109](https://github.com/sgl-project/sglang/issues/56109) | [Bug] HiCache storage still reloads stale KV after update_weights_from_disk(flush_cache=True) in v1.0.0 | 无 | 2026-12-08 |
| [#56098](https://github.com/sgl-project/sglang/issues/56098) | [Feature] diffusion: Support ABot-World 0.5 Iris (realtime action-controlled world model) | new-model, diffusion | 2026-12-22 |
| [#56060](https://github.com/sgl-project/sglang/issues/56060) | [Feature] Ergo: support EPLB / non-contiguous expert placement — TP==EP prefill loses 10–25% to per-layer expert imbalance | 无 | 2026-12-07 |
| [#56029](https://github.com/sgl-project/sglang/issues/56029) | [Feature] Include effective calibration and native recurrent-state representation in shared HiCache identities | 无 | 2026-12-08 |
| [#55997](https://github.com/sgl-project/sglang/issues/55997) | [RFC] Expert-Aware Decode Batching for Paged-Experts | 无 | 2026-12-19 |
| [#55996](https://github.com/sgl-project/sglang/issues/55996) | NPU Model Coverage & Automated Validation | npu, diffusion | 2026-12-26 |
| [#55994](https://github.com/sgl-project/sglang/issues/55994) | bench_one_batch --prompt-filename reports throughput and input_len from --input-len, not from the prompts it ran | 无 | 2026-12-07 |
| [#55973](https://github.com/sgl-project/sglang/issues/55973) | [RFC] Zero-patch frontier-model onboarding for out-of-tree platforms | 无 | 2026-12-17 |
| [#55951](https://github.com/sgl-project/sglang/issues/55951) | [RFC] Resident Block-Sparse Split-KV Attention for Hopper dLLM Block Extend | 无 | 2026-12-29 |
| [#55926](https://github.com/sgl-project/sglang/issues/55926) | [Feature] [RFC] Support `thinking_temperature` for separate thinking and answer sampling | 无 | 2026-12-10 |
| [#55925](https://github.com/sgl-project/sglang/issues/55925) | [Feature] Evaluate MFlashKV integration for SSD-backed KV caching | 无 | 2026-12-13 |
| [#55922](https://github.com/sgl-project/sglang/issues/55922) | [Feature] [RFC] Add an optional MFlashKV backend to the SGLang Unified Cache Linker | 无 | 2026-12-08 |
| [#55820](https://github.com/sgl-project/sglang/issues/55820) | [Bug] Deterministic inference: dense AWQ/GPTQ (Marlin) linear layers are batch-variant on SM89, although same-order replays are identical | 无 | 2026-12-06 |
| [#55816](https://github.com/sgl-project/sglang/issues/55816) | [Feature] DeepSeek-V4.1 Prefill VPP: Upstreaming Roadmap | 无 | 2026-12-10 |
| [#55809](https://github.com/sgl-project/sglang/issues/55809) | [Feature] [NPU] MiniMax-H3 acceleration roadmap | 无 | 2026-12-18 |
| [#55744](https://github.com/sgl-project/sglang/issues/55744) | [Playground] Verified cell: rtxpro6000 / 35b-a3b / fp8 / dflash2 / single | 无 | 2026-12-06 |
| [#55739](https://github.com/sgl-project/sglang/issues/55739) | [Bug] Qwen4 (`qwen4` branch): `--kv-cache-dtype nvfp4` crashes at startup with `KeyError: 'float4_e2m1fn_x2'` instead of an argument error | 无 | 2026-12-08 |
| [#55729](https://github.com/sgl-project/sglang/issues/55729) | [RFC] Landing QuACK kernels in SGLang | 无 | 2026-12-13 |
| [#55722](https://github.com/sgl-project/sglang/issues/55722) | [Bug] H20: no BF16 fused-MoE Triton config at E=128,N=768 in triton_3_8_0 (H20 ships FP8 only) | 无 | 2026-12-13 |
| [#55655](https://github.com/sgl-project/sglang/issues/55655) | [Feature] DSpark: record rollout anchor / rejection positions for Rollout Anchor Replay (RAR) draft co-training | 无 | 2026-12-05 |
| [#55639](https://github.com/sgl-project/sglang/issues/55639) | [Bug] HiCache HF3FS and EIC L3: pipeline stages share storage keys and load each other's KV | 无 | 2026-12-05 |
| [#55529](https://github.com/sgl-project/sglang/issues/55529) | [Feature] [RFC] diffusion/minimax-h3: a tile decode schedule hook in the video VAE, so a backend can schedule tiles across temporal windows | 无 | 2026-12-05 |
| [#55495](https://github.com/sgl-project/sglang/issues/55495) | [Feature] [RFC] ZenMargin attention backend: two-limb NVFP4 attention and KV cache on SM120 (prefill + decode) | 无 | 2026-12-05 |
| [#55492](https://github.com/sgl-project/sglang/issues/55492) | [Feature] diffusion: 4-bit (NVFP4) attention computed directly on the causal K/V cache (ZenAttention) | 无 | 2026-12-05 |
| [#55434](https://github.com/sgl-project/sglang/issues/55434) | [Feature] qwen4 tool-call parser: stream tool-call arguments incrementally | 无 | 2026-12-04 |
| [#55419](https://github.com/sgl-project/sglang/issues/55419) | [Tracking] Qwen3.8-Flash-Next (qwen4_exp) performance optimization on Hopper (SM90) | 无 | 2026-12-10 |
| [#55394](https://github.com/sgl-project/sglang/issues/55394) | sglang: no pip path for RDNA iGPU (gfx1151) — torch pin gap + CDNA-only srt_hip extras | 无 | 2026-12-05 |
| [#55390](https://github.com/sgl-project/sglang/issues/55390) | [Perf] hicache: Parallelize uncached FastFile prefix probes | 无 | 2026-12-04 |
| [#55340](https://github.com/sgl-project/sglang/issues/55340) | [Roadmap] Simulation-Accelerated Framework for Closed-Loop Auto-Optimization of LLM Inference | 无 | 2026-12-10 |
| [#55337](https://github.com/sgl-project/sglang/issues/55337) | [Roadmap] Live code update: swap edits into a running engine | 无 | 2026-12-12 |
| [#55312](https://github.com/sgl-project/sglang/issues/55312) | [Roadmap] HiCache: Mooncake placement affinity keeps L3 prefixes readable after losing a segment | roadmap | 2026-12-07 |
| [#55298](https://github.com/sgl-project/sglang/issues/55298) | [NPU] [Roadmap] Qwen4-35B-A3B Day-0 Support & Optimization on Ascend 950 & 910B (arch35 / arch22) | 无 | 2026-12-22 |
| [#55240](https://github.com/sgl-project/sglang/issues/55240) | AMD Qwen4 Day-0 | 无 | 2026-12-18 |
| [#55169](https://github.com/sgl-project/sglang/issues/55169) | [Tracking] Remove sglang-mm: one Rust image library, dynamo-multimodal | 无 | 2026-12-30 |
| [#55167](https://github.com/sgl-project/sglang/issues/55167) | [Tracking] Upstream sglang-miles v1.0.0 to main | 无 | 2026-12-16 |
| [#55108](https://github.com/sgl-project/sglang/issues/55108) | [Feature] Serve Amazon Ergo on Hopper (SM90) via W4AFP8 (INT4 experts + FP8 activations) | 无 | 2026-12-03 |
| [#55056](https://github.com/sgl-project/sglang/issues/55056) | [Bug] Main server process initializes CUDA at import, so idle GPUs stay at boost clocks and CUDA_DISABLE_PERF_BOOST can't be set by a flag | 无 | 2026-12-04 |
| [#55055](https://github.com/sgl-project/sglang/issues/55055) | [RFC] Share the API server and make routing policies optional | 无 | 2026-12-03 |
| [#55024](https://github.com/sgl-project/sglang/issues/55024) | [Feature] Complete sgl-router gateway loopback mode over sglang.api.v1 | 无 | 2026-12-23 |
| [#54960](https://github.com/sgl-project/sglang/issues/54960) | [Feature] Experimental Ascend 310P backend support | 无 | 2026-12-08 |
| [#54910](https://github.com/sgl-project/sglang/issues/54910) | [Bug] Inkling2 on GB10 (sm_121): FA4 extend fails with CUDA_LAUNCH_INVALID_CONFIG after a long cached prefix | 无 | 2026-12-09 |
| [#54798](https://github.com/sgl-project/sglang/issues/54798) | [Feat] rust-server: KV cache events, publishing, and snapshots | 无 | 2026-12-20 |
| [#54780](https://github.com/sgl-project/sglang/issues/54780) | [Feature] FP8 keys with FP4 values as a KV cache recipe | 无 | 2026-12-09 |
| [#54713](https://github.com/sgl-project/sglang/issues/54713) | [Bug] Dense AWQ Marlin GEMM intermittently returns incorrect results on SM86 | 无 | 2026-12-02 |
| [#54705](https://github.com/sgl-project/sglang/issues/54705) | [Feature] KV events: let a subscriber ask the engine for a snapshot of its cache state | 无 | 2026-12-31 |
| [#54630](https://github.com/sgl-project/sglang/issues/54630) | [Bug] v0.5.23: align TVM-FFI stream during FlashInfer autotuning without upgrading FlashInfer | 无 | 2026-12-02 |
| [#54570](https://github.com/sgl-project/sglang/issues/54570) | [Bug] GLM-5.3-Flash-Mix AWQ-Marlin: degenerate output and weight-load failure on main | 无 | 2026-12-02 |
| [#54553](https://github.com/sgl-project/sglang/issues/54553) | [Feature] RFC: Bind pre-published embedding tables in Unified Engram Storage | 无 | 2026-12-02 |
| [#54488](https://github.com/sgl-project/sglang/issues/54488) | [Feature] Consider TileLang as an optional kernel implementation path for Metal | 无 | 2026-12-01 |
| [#54418](https://github.com/sgl-project/sglang/issues/54418) | [RFC] DeepSeek-V4.1 on SM80 (A100/A800) | 无 | 2026-12-05 |
| [#54347](https://github.com/sgl-project/sglang/issues/54347) | [DSV4] DeepSeekV4TokenToKVPool has no move_kv_cache: generic speculative accept-move (model-free NGRAM) dies at first verify | 无 | 2026-12-01 |
| [#54290](https://github.com/sgl-project/sglang/issues/54290) | [Bug] Baichuan2-13B-Base silently drops ALiBi on CUDA under default attention selection | 无 | 2026-12-01 |
| [#54259](https://github.com/sgl-project/sglang/issues/54259) | Nvidia Collaboration Roadmap (2026 Q4 / 2027 Q1) | 无 | 2026-12-17 |
| [#54232](https://github.com/sgl-project/sglang/issues/54232) | [Feature / Regression] sgl-router does not support TLS encrypted communication to sglang AI inference but was supported on sgl-model-gateway | 无 | 2026-12-04 |
| [#54161](https://github.com/sgl-project/sglang/issues/54161) | [Bug] Device memory outside the KV/mamba pool grows monotonically on a hybrid Mamba/GDN embedding server (v0.5.23); only a restart reclaims it | 无 | 2026-12-29 |
| [#54117](https://github.com/sgl-project/sglang/issues/54117) | [HiCache] page_first vs page_first_direct, and a kernel backend for page_first_direct | 无 | 2026-11-30 |
| [#54075](https://github.com/sgl-project/sglang/issues/54075) | [Feature] [RFC] diffusion: IC-LoRA (reference-video conditioning) for LTX-2.x | 无 | 2026-12-04 |
| [#54037](https://github.com/sgl-project/sglang/issues/54037) | [RFC] api.v1: Resume an existing Decode generation after gRPC disconnect | 无 | 2026-12-01 |
| [#54017](https://github.com/sgl-project/sglang/issues/54017) | [Bug] Gemma-3 multimodal silently breaks bidirectional image attention under Triton chunked prefill (and silently drops images without --enable-multimodal) | 无 | 2026-11-30 |
| [#53958](https://github.com/sgl-project/sglang/issues/53958) | [Bug] Cannot buid sglang-kernel for Metal | 无 | 2026-11-30 |
| [#53934](https://github.com/sgl-project/sglang/issues/53934) | [Bug] --enable-return-routed-experts on ERNIE-4.5-VL: startup crash (config has `moe_k`, not `num_experts_per_tok`) and misplaced rows for mixed text/image batches | 无 | 2026-12-02 |
| [#53918](https://github.com/sgl-project/sglang/issues/53918) | [Bug] Native multimodal /generate batch occasionally returns another image’s description under the correct request ID | 无 | 2026-11-29 |
| [#53905](https://github.com/sgl-project/sglang/issues/53905) | [RL] --rl-on-policy-target fsdp downgrades logprobs to BF16 and crashes on TPU | 无 | 2026-11-30 |
| [#53791](https://github.com/sgl-project/sglang/issues/53791) | [Feature][NPU] Support MemFabric-backed Engram host offload on Ascend A3/A5 | 无 | 2026-12-01 |
| [#53747](https://github.com/sgl-project/sglang/issues/53747) | [Bug] Benchmark client copies the full token ID list for every prefix-only request | 无 | 2026-11-29 |
| [#53712](https://github.com/sgl-project/sglang/issues/53712) | [Roadmap] hicache/linker: load-back and backup performance | 无 | 2026-12-27 |
| [#53698](https://github.com/sgl-project/sglang/issues/53698) | [PD][RFC] Versioned wire format for the PD control plane | 无 | 2026-12-16 |
| [#53694](https://github.com/sgl-project/sglang/issues/53694) | [Feature] Evaluate opt-in BF16 GEMV support on L4 for EXAONE batch-1 decode | 无 | 2026-11-28 |
| [#53585](https://github.com/sgl-project/sglang/issues/53585) | [CI] diffusion-4-gpu-b200 fails on main: HF 401 on gated FLUX.2-dev and ideogram-4-fp8 | 无 | 2026-11-27 |
| [#53563](https://github.com/sgl-project/sglang/issues/53563) | [CI] extra-b-test-8-gpu-h200 fails on main: socket.gaierror resolving the runner hostname in MooncakeTestServices | 无 | 2026-11-27 |
| [#53560](https://github.com/sgl-project/sglang/issues/53560) | [RFC] Runtime Scheduling Policy Registration and Hot Switching | 无 | 2026-11-27 |
| [#53552](https://github.com/sgl-project/sglang/issues/53552) | [CI] Shared GITHUB_TOKEN quota (15k/h) runs out daily at ~08:55–09:20 UTC; CI jobs fail with "API rate limit exceeded for installation" | 无 | 2026-11-28 |
| [#53510](https://github.com/sgl-project/sglang/issues/53510) | Cache-aware scheduling builds a temporary radix tree for a fixed-length waiting-queue comparison | 无 | 2026-11-27 |
| [#53431](https://github.com/sgl-project/sglang/issues/53431) | [Bug][Perf] Decode batches above the largest captured CUDA graph run eagerly and the server stays in a slow state | 无 | 2026-12-17 |
| [#53309](https://github.com/sgl-project/sglang/issues/53309) | [Bug] TP startup hangs when same-host Pods share /dev/shm | 无 | 2026-11-26 |
| [#53277](https://github.com/sgl-project/sglang/issues/53277) | [CI] test_inkling2.py fails on main: 4-gpu-gb300 runner g++ rejects -march=armv9-a | 无 | 2026-11-26 |
| [#53240](https://github.com/sgl-project/sglang/issues/53240) | [Feature] Hy4-flash sparse MLA on NVIDIA Ada (SM89 / L40) | 无 | 2026-11-26 |
| [#53215](https://github.com/sgl-project/sglang/issues/53215) | [Bug] sgl-kernel 0.3.21: FA3 import fails with nvidia-cutlass-dsl>=4.8 because the FA4 guard only catches ImportError | 无 | 2026-11-26 |
| [#53203](https://github.com/sgl-project/sglang/issues/53203) | [Roadmap] SGLang Diffusion Physical AI and Robotics Serving, Simulation, and Post-Training | 无 | 2026-12-24 |
| [#53151](https://github.com/sgl-project/sglang/issues/53151) | [Feature] Ahead-of-Time (AOT) Pinned Prefix Caching via KV-Cartridges in RadixAttention | 无 | 2026-12-15 |
| [#53123](https://github.com/sgl-project/sglang/issues/53123) | [DSV4.1][SM90] Prefill indexer per-request torch loop dominates the scheduler thread; SGLANG_OPT_DSV41_SM90_DEEPGEMM_PREFILL=1 gives 50 → 65 QPS on H200 — why is it off by default? | 无 | 2026-11-25 |
| [#53122](https://github.com/sgl-project/sglang/issues/53122) | [Question] Public kernel and benchmark for Strata Figure 5 (H200 GPU-assisted KV I/O) | 无 | 2026-11-25 |
| [#53092](https://github.com/sgl-project/sglang/issues/53092) | [Bug] DeepSeek-V4.1 Flash with DSpark hits a CUDA gather assertion on H100 | 无 | 2026-11-25 |
| [#53079](https://github.com/sgl-project/sglang/issues/53079) | [Feature] rust/grpc: External DP-rank routing and disaggregation metadata parity on sglang.api.v1 | 无 | 2026-11-25 |
| [#53062](https://github.com/sgl-project/sglang/issues/53062) | [Refactor] WIP features in PR50205 | 无 | 2026-11-27 |
| [#53000](https://github.com/sgl-project/sglang/issues/53000) | [Tracking] Remove the DSv4.1 runtime switches from main | 无 | 2026-11-29 |
| [#52995](https://github.com/sgl-project/sglang/issues/52995) | [Bug] Out-of-vocab or negative token ids in custom_logit_processor / token_ids_logprobs crash the engine or silently mis-ban tokens | 无 | 2026-11-28 |
| [#52982](https://github.com/sgl-project/sglang/issues/52982) | [RFC] Upstream reusable SGLang changes from slime's rollout patches | 无 | 2026-12-29 |
| [#52762](https://github.com/sgl-project/sglang/issues/52762) | [Feature] diffusion: Q4 roadmap proposal: fast MiniMax-H3 image ↔ video switching on consumer GPUs | 无 | 2026-11-24 |
| [#52761](https://github.com/sgl-project/sglang/issues/52761) | [Bug] [Diffusion] MiniMax-H3-Image does not start on a 24 GB GPU + 32 GB host (plain command and derived 4090 recipe) | 无 | 2026-11-24 |
| [#52736](https://github.com/sgl-project/sglang/issues/52736) | [Feature] Align deterministic Triton decode and single-chain EAGLE3 verification for reproducible greedy output | 无 | 2026-12-02 |
| [#52732](https://github.com/sgl-project/sglang/issues/52732) | DeepSeek-V4.1 CP8 + Mooncake: eliminate external KV storage amplification with per-pool sharing and SWA replay | 无 | 2026-12-29 |
| [#52694](https://github.com/sgl-project/sglang/issues/52694) | [Feature] HiCache: make L3 an overflow (victim) tier of L2 instead of a mirror | 无 | 2026-11-24 |
| [#52664](https://github.com/sgl-project/sglang/issues/52664) | [Bug] cache_aware prefix tree ignores cache_salt | 无 | 2026-11-23 |
| [#52659](https://github.com/sgl-project/sglang/issues/52659) | [Feature] ModelOpt NVFP4 checkpoints: opt-in load-time block-FP8 for BF16 dense layers | 无 | 2026-11-23 |
| [#52619](https://github.com/sgl-project/sglang/issues/52619) | [Roadmap] Fully asynchronous pipeline-parallel prefill (AsyncPP) | 无 | 2026-12-26 |
| [#52615](https://github.com/sgl-project/sglang/issues/52615) | [Tracking] [AMD] MiMo-V2.6 serving performance on AMD Instinct MI355X (gfx950) | 无 | 2026-12-29 |
| [#52574](https://github.com/sgl-project/sglang/issues/52574) | [NPU] [Roadmap] DeepSeek-V4.1 Ascend Development & Optimization | 无 | 2026-12-28 |
| [#52555](https://github.com/sgl-project/sglang/issues/52555) | [Feature] How to use DeepEP transfer Engram fragments likely DeepInfer? | 无 | 2026-11-23 |
| [#52523](https://github.com/sgl-project/sglang/issues/52523) | [NPU] [Roadmap] Optimization of GLM-5.2 (DSA / sparse-MLA) inference on Ascend NPU | 无 | 2026-12-29 |
| [#52506](https://github.com/sgl-project/sglang/issues/52506) | DSPARK draft MoE crashes on SM120: HybridFp8NvFp4Config unconditionally uses TRT-LLM-gen (sm100-only cubins) for MTP layers | 无 | 2026-11-23 |
| [#52458](https://github.com/sgl-project/sglang/issues/52458) | [Tracking] [XPU] GGUF quantization support on Intel GPU | 无 | 2026-12-30 |
| [#52389](https://github.com/sgl-project/sglang/issues/52389) | [Feature] FP8 prefill attention on SM120 via FlashInfer cute-dsl-prims (2-2.35× vs FA2 with FP8 KV) | 无 | 2026-11-29 |
| [#52215](https://github.com/sgl-project/sglang/issues/52215) | [Bug][CP] DeepSeek-V4.1-Flash pre_from_prev + CP8: vision MoE router input_ids shape mismatch in moe_fused_gate (a2a=none) | 无 | 2026-12-24 |
| [#52031](https://github.com/sgl-project/sglang/issues/52031) | [Bug] update_weights_from_disk: the rollback after a failed load reloads the new checkpoint, not the original | 无 | 2026-11-21 |
| [#51896](https://github.com/sgl-project/sglang/issues/51896) | [Feature] Inkling 2 on SM12x (GB10 / DGX Spark): three SM100/multicast gates keep it off; the GPU has the kernels it would need | 无 | 2026-11-22 |
| [#51853](https://github.com/sgl-project/sglang/issues/51853) | [Perf] DSv4.1 on Hopper: stabilize mixed-prefill TTFT and small-batch decode latency | 无 | 2026-11-21 |
| [#51846](https://github.com/sgl-project/sglang/issues/51846) | [Feature] Rust bench: allow a constant-interval (and tunable-burstiness) arrival process | 无 | 2026-11-20 |
| [#51837](https://github.com/sgl-project/sglang/issues/51837) | SGLang: multimodal requests accept unvalidated local file paths, enabling server-side arbitrary file reads | 无 | 2026-11-20 |
| [#51834](https://github.com/sgl-project/sglang/issues/51834) | SGLang: stop_regex is evaluated on the scheduler thread, so a crafted regex blocks all decoding for minutes | 无 | 2026-12-04 |
| [#51832](https://github.com/sgl-project/sglang/issues/51832) | SGLang: /configure_logging dump folder is not validated, enabling arbitrary-path file writes | 无 | 2026-11-23 |
| [#51740](https://github.com/sgl-project/sglang/issues/51740) | [Benchmark] Qwen3.8-27B-FP8 at 256K on one RTX 4090 48GB: 18-batch code review — SGLang 0.5.23 vs FastLLM 1.9.2 / vLLM 0.34.0 / llama.cpp b12498 | 无 | 2026-11-20 |
| [#51733](https://github.com/sgl-project/sglang/issues/51733) | [RFC] HiCache: Size and stage for unified memory (GB10 / DGX Spark) | 无 | 2026-11-20 |
| [#51726](https://github.com/sgl-project/sglang/issues/51726) | [Feature] diffusion/pi05: real-time chunking (RTC) | 无 | 2026-12-02 |
| [#51699](https://github.com/sgl-project/sglang/issues/51699) | [Bug] Sleep mode does not restore plain tensor attributes: only parameters and buffers survive release/resume | 无 | 2026-11-20 |
| [#51677](https://github.com/sgl-project/sglang/issues/51677) | [Feature] Return per-token predictions from /v1/classify | 无 | 2026-11-20 |
| [#51630](https://github.com/sgl-project/sglang/issues/51630) | [Feature] Support model-specific input and output processing on existing serving routes | 无 | 2026-12-10 |
| [#51608](https://github.com/sgl-project/sglang/issues/51608) | [Bug] HiCache L3 storage prefetch never completes under CP (attn_cp_size=8) with fast_file — storage_hit stays 0 while writes accumulate; requests admitted only after the full retry cap | 无 | 2026-12-04 |
| [#51576](https://github.com/sgl-project/sglang/issues/51576) | [Roadmap] CUDA Graph Persistence with Foundry | 无 | 2026-12-18 |
| [#51550](https://github.com/sgl-project/sglang/issues/51550) | [Tracking] GLM-5.3 (glm_moe_dsa) and GLM-5.3-Flash (glm5_next) performance optimization on SM120 | 无 | 2026-11-21 |
| [#51548](https://github.com/sgl-project/sglang/issues/51548) | [Tracking] Kimi-K3 and Kimi-K3.1 performance optimization on consumer Blackwell (SM120) | 无 | 2026-11-21 |
| [#51531](https://github.com/sgl-project/sglang/issues/51531) | [Bug] `--mamba-ssm-dtype bfloat16` costs ~8 points on long-reasoning MATH-500 with Qwen3.5-9B (float16 does not); GSM8K-style checks miss it | 无 | 2026-11-21 |
| [#51480](https://github.com/sgl-project/sglang/issues/51480) | [Bug] sgl-deep-gemm PyPI wheels are built with CUDA 13.0, which compiles out DeepGEMM's CUDA >= 13.4 paths (in-CTA-norm Mega mHC on Rubin) | 无 | 2026-11-19 |
| [#51430](https://github.com/sgl-project/sglang/issues/51430) | [Bug] Chunked weight updates can lose cross-tensor loader state and commit partial updates | 无 | 2026-11-20 |
| [#51385](https://github.com/sgl-project/sglang/issues/51385) | [Feature] RFC: batched O_DIRECT (io_uring) row reader for the file-backed Qwen4-Exp PLE table | 无 | 2026-12-07 |
| [#51383](https://github.com/sgl-project/sglang/issues/51383) | [Feature] [RFC] diffusion: Cold start in about 20 s for diffusion models (MiniMax-H3 80 → 20 s; same PRs on Wan 2.1 and LTX-2.5) | diffusion, highest-priority | 2026-12-27 |
| [#51359](https://github.com/sgl-project/sglang/issues/51359) | [Feature] [AMD] gfx1151: Run the Quark TokenPLE UINT4 checkpoint (amd/Qwen3.8-Flash-Next-Quark-TokenPLE-AWQ-UINT4) | 无 | 2026-11-18 |
| [#51333](https://github.com/sgl-project/sglang/issues/51333) | [Tracking] Rust API stack #49748: weight-update safety, parity fixes, and shared API design | 无 | 2026-12-15 |
| [#51316](https://github.com/sgl-project/sglang/issues/51316) | [Feature] api.v1: metadata-only media items on a P/D decode request | 无 | 2026-12-02 |
| [#51278](https://github.com/sgl-project/sglang/issues/51278) | [Bug] [AMD] aiter MLA decode: DeepSeek-V2-Lite outputs degrade with fp8 KV cache when SGLANG_AITER_MLA_PERSIST=0 | 无 | 2026-12-28 |
| [#51223](https://github.com/sgl-project/sglang/issues/51223) | [Bug] /v1/responses subtracts 2 from max_output_tokens and rejects max_output_tokens=1 | 无 | 2026-12-04 |
| [#51218](https://github.com/sgl-project/sglang/issues/51218) | [Bug] Legacy HTTP P/D router truncates SSE when a tool argument contains data: [DONE] | 无 | 2026-12-28 |
| [#51208](https://github.com/sgl-project/sglang/issues/51208) | [Perf][NVIDIA] GDN decode on SM120 stays on Triton by default and reaches only ~23% of the bandwidth roofline; flashinfer already ships cc=120 fused decode kernels | 无 | 2026-11-22 |
| [#51188](https://github.com/sgl-project/sglang/issues/51188) | [Bug] [Diffusion] Host pin budget OOM-kills MiniMax-H3 on a 24 GB GPU + 32 GB host; server still reports ready and returns 503 | 无 | 2026-11-23 |
| [#51175](https://github.com/sgl-project/sglang/issues/51175) | Speculative state reservation on hybrid-GDN targets scales with draft length; a block-16 draft does not fit on 72 GB | 无 | 2026-11-21 |
| [#51119](https://github.com/sgl-project/sglang/issues/51119) | [Bug] [AMD] NIXL disaggregation test aborts on MI35x: LLVM option 'spirv-expand-step' registered more than once | amd | 2026-11-18 |
| [#51105](https://github.com/sgl-project/sglang/issues/51105) | [Bug] `FusedPostNormResidualPreNorm.forward_triton` reads the scalar residual alpha as a per-channel vector when `use_stream_gate=False` | 无 | 2026-11-18 |
| [#51102](https://github.com/sgl-project/sglang/issues/51102) | [Bug] `sigmoid_gate_topk_renorm`: routing weights are NaN when all selected sigmoid scores underflow | 无 | 2026-11-18 |
| [#51045](https://github.com/sgl-project/sglang/issues/51045) | [Bug] HiCache file storage reuses KV across --dtype changes (fp16 KV served to bf16) | 无 | 2026-12-02 |
| [#51018](https://github.com/sgl-project/sglang/issues/51018) | [RFC] [NPU] MoE expert offloading through Paged Experts | 无 | 2026-12-17 |
| [#51009](https://github.com/sgl-project/sglang/issues/51009) | [Bug] Qwen3.8-Flash-Next QSA: a verify window crossing a 4-token group overwrites the pending index-key ring (MTP 1-3 affected) | 无 | 2026-11-29 |
| [#51007](https://github.com/sgl-project/sglang/issues/51007) | [CI] NPU base CI was disabled | 无 | 2026-11-17 |
| [#50943](https://github.com/sgl-project/sglang/issues/50943) | [Roadmap] Unified weight snapshot loading: weight cache, R-Fork and stores | 无 | 2026-12-21 |
| [#50921](https://github.com/sgl-project/sglang/issues/50921) | [Feature] Prune unused final-layer FFN computation for next-token generation | 无 | 2026-11-17 |
| [#50887](https://github.com/sgl-project/sglang/issues/50887) | [Bug] All JIT-compiled kernels fail at launch with 'CUDA error: invalid resource handle' on torch 2.14.1+cu130 (works on +cu126) — 0.5.23, sm_89 | 无 | 2026-11-26 |
| [#50837](https://github.com/sgl-project/sglang/issues/50837) | [Feature] Request an AAC-free tml-renderers build from Thinking Machines Lab for Inkling | 无 | 2026-11-16 |
| [#50795](https://github.com/sgl-project/sglang/issues/50795) | [NPU] [Roadmap] Ascend MoE 2026 Roadmap | npu | 2026-12-04 |
| [#50754](https://github.com/sgl-project/sglang/issues/50754) | [NPU] [Roadmap] SGLang Diffusion Integration with MindIE-SD | 无 | 2026-12-23 |
| [#50715](https://github.com/sgl-project/sglang/issues/50715) | [Bug] [NPU] RMSNorm ignores explicit cast_x_before_out_mul=True | 无 | 2026-11-25 |
| [#50700](https://github.com/sgl-project/sglang/issues/50700) | [Roadmap] Hybrid State Cache Management for Agentic Workloads (FlashStates) | 无 | 2026-11-20 |
| [#50672](https://github.com/sgl-project/sglang/issues/50672) | [NPU] GLM-5.2 W4A8 single-node 128K deployment and tuning report | 无 | 2026-11-16 |
| [#50577](https://github.com/sgl-project/sglang/issues/50577) | [Bug] DFlash auxiliary CUDA graphs retain per-batch-size buffers, causing excessive GPU memory growth | 无 | 2026-11-16 |
| [#50566](https://github.com/sgl-project/sglang/issues/50566) | [Bug][Humming backend] Tree K-partial reduction reports divergent barriers under synccheck | 无 | 2026-11-15 |
| [#50553](https://github.com/sgl-project/sglang/issues/50553) | [Bug] HiCache write_back: TP ranks diverge on reclaim victims with MiniMax-M3.1-Flash TP4 on MI355X | 无 | 2026-12-02 |
| [#50547](https://github.com/sgl-project/sglang/issues/50547) | [RFC] pd: Let decode compute the prompt tail and sample the first token, for any model | 无 | 2026-11-16 |
| [#50521](https://github.com/sgl-project/sglang/issues/50521) | [Bug][Humming] FP16 Stream-K GEMM produces NaNs for an exact-zero result | 无 | 2026-11-17 |
| [#50501](https://github.com/sgl-project/sglang/issues/50501) | [Feature] [Rust server] Encode only what a multi-turn chat prompt appends to an earlier prompt | 无 | 2026-11-14 |
| [#50499](https://github.com/sgl-project/sglang/issues/50499) | dspark_accept SoftmaxTemp.execute (flashinfer branch) returns NaN rows on GB10 in 6/17 cold starts — cross-ref flashinfer#9486 | 无 | 2026-12-21 |
| [#50488](https://github.com/sgl-project/sglang/issues/50488) | [NPU][Qwen3.8-27B] Docs: Add A2 (910B3) deployment guidance, 128K prefix-cache best practice, and fix testing instructions | 无 | 2026-11-14 |
| [#50478](https://github.com/sgl-project/sglang/issues/50478) | [MeetUp][Docs][NPU] Qwen3.8-27B BF16 and W8A8 Test Results on Ascend 910B | 无 | 2026-11-14 |
| [#50457](https://github.com/sgl-project/sglang/issues/50457) | [MeetUp][NPU][Qwen3.8-27B] A2 32GB: tutorial config cannot serve 128K; mamba slot rule silently kills the server | 无 | 2026-11-28 |
| [#50450](https://github.com/sgl-project/sglang/issues/50450) | [MeetUp][NPU][Docs] Qwen3.8-27B on Ascend A2: consolidated deployment and evaluation findings | 无 | 2026-11-14 |
| [#50447](https://github.com/sgl-project/sglang/issues/50447) | [Docs] [NPU][MeetUp] Document SGLANG_SCHEDULER_DECREASE_PREFILL_IDLE / SGLANG_PREFILL_DELAYER_MAX_DELAY_PASSES (30% TPOT reduction on 128K prefix-cache workload) | 无 | 2026-11-24 |
| [#50444](https://github.com/sgl-project/sglang/issues/50444) | [Bug] [NPU][MeetUp][Qwen3.8-27B] Server crashes on 128K prefill with --chunked-prefill-size -1 on A2 (32GB); no root cause in log | 无 | 2026-11-19 |
| [#50443](https://github.com/sgl-project/sglang/issues/50443) | [Bug] [NPU][MeetUp][Qwen3.8-27B] Output silently truncated to 1 token when KV pool is smaller than input length (hybrid model, 128K on A2 32GB) | 无 | 2026-11-21 |
| [#50421](https://github.com/sgl-project/sglang/issues/50421) | [Feature]  [MeetUp][NPU] Qwen3.8-27B（virtual machine）Meetup Task | 无 | 2026-11-14 |
| [#50405](https://github.com/sgl-project/sglang/issues/50405) | [Feature] Receive requests during model forward to overlap DFS KV prefetch | 无 | 2026-11-16 |
| [#50395](https://github.com/sgl-project/sglang/issues/50395) | [Bug] NGRAM speculative decoding is not deterministic with --enable-deterministic-inference | 无 | 2027-01-01 |
| [#50336](https://github.com/sgl-project/sglang/issues/50336) | [RFC] Optimizing Large-Scale MoE Inference with Multi-GPU Partial Expert Offload | 无 | 2026-12-14 |
| [#50241](https://github.com/sgl-project/sglang/issues/50241) | [Tracking] Deterministic inference on AMD Instinct MI350X / MI355X (gfx950) | 无 | 2026-12-22 |
| [#50149](https://github.com/sgl-project/sglang/issues/50149) | [Bug] dLLM with CUDA graphs: the first forward after an idle /flush_cache hits an illegal memory access and the server exits | 无 | 2026-11-12 |
| [#50132](https://github.com/sgl-project/sglang/issues/50132) | [Bug] router: non-idempotent POSTs are replayed after connection close even when the worker may have consumed them | 无 | 2026-11-12 |
| [#50103](https://github.com/sgl-project/sglang/issues/50103) | [Bug] Qwen3-VL on Hopper: the default prefill_decode_interval=22 lowers request throughput on long-prompt and text traffic (interval 0 is 9.5–36% faster) | 无 | 2026-11-27 |
| [#50083](https://github.com/sgl-project/sglang/issues/50083) | [Tracking] Deterministic inference for GLM-5.3 on AMD MI350X / MI355X | 无 | 2026-12-22 |
| [#50057](https://github.com/sgl-project/sglang/issues/50057) | tuning_block_wise_kernel.py cannot tune the [32, 32] block recipe (empty search space) and times candidates with the weight resident in L2 | 无 | 2026-11-19 |
| [#50045](https://github.com/sgl-project/sglang/issues/50045) | SGLang 1.0 Release Tracker | roadmap | 2026-12-09 |
| [#50030](https://github.com/sgl-project/sglang/issues/50030) | [Bug] --enable-hisparse fails at start-up for GLM-5.3-Flash: 'HybridLinearKVPool' object has no attribute 'register_mapping' | 无 | 2026-11-12 |
| [#50015](https://github.com/sgl-project/sglang/issues/50015) | [Bug] Multi-GB cudaHostRegister fails intermittently on fragmented hosts: GUP FOLL_LONGTERM order-10 exhaustion (root cause + measurements) | 无 | 2026-11-20 |
| [#50010](https://github.com/sgl-project/sglang/issues/50010) | [Feature] Share CUDA graph eager preparation across capture shapes | 无 | 2026-11-12 |
| [#49985](https://github.com/sgl-project/sglang/issues/49985) | [Feature] Steering vector support: applying activation vectors, not just reading them | 无 | 2026-11-12 |
| [#49968](https://github.com/sgl-project/sglang/issues/49968) | [Roadmap] Q4 2026 MultiHardware Roadmap | 无 | 2026-12-15 |
| [#49953](https://github.com/sgl-project/sglang/issues/49953) | [Feature] Support jina-ocr-v1 with FastMTP speculative decoding | 无 | 2026-11-12 |
| [#49944](https://github.com/sgl-project/sglang/issues/49944) | [Tracking] Unified Memory Roadmap | 无 | 2026-12-31 |
| [#49916](https://github.com/sgl-project/sglang/issues/49916) | [Feature] Extend SGLang Simulator for Dynamo-compatible PD and low-memory hardware simulation | 无 | 2026-11-11 |
| [#49901](https://github.com/sgl-project/sglang/issues/49901) | [Bug] Cross-Tenant MCP Session Reuse via Incomplete Connection Pool Keys | 无 | 2026-12-04 |
| [#49900](https://github.com/sgl-project/sglang/issues/49900) | [Bug][Performance][DeepSeek-V4.1] Decode step with one running request is ~12 ms slower than with two: _w8a8_block_fp8_matmul is ~1.7x slower per call in the bs-1 CUDA graph | 无 | 2026-11-13 |
| [#49799](https://github.com/sgl-project/sglang/issues/49799) | [Feature] [Intel] weight-cache: Support the weight cache daemon on Intel XPU | 无 | 2026-11-11 |
| [#49676](https://github.com/sgl-project/sglang/issues/49676) | [Feature] Share GPU memory between the KV pool and the mamba/linear-attention state pool instead of a static split | 无 | 2026-11-11 |
| [#49569](https://github.com/sgl-project/sglang/issues/49569) | [Feature] Optimize Qwen3-VL reranking with concurrent, exact-label, prefill-only scoring | 无 | 2026-11-15 |
| [#49541](https://github.com/sgl-project/sglang/issues/49541) | [Bug] FA3 SM90 FP8 two-level accumulation rebuild is ~2.6x slower for paged head_dim=256 | 无 | 2026-12-14 |
| [#49536](https://github.com/sgl-project/sglang/issues/49536) | [RFC] Kimi K3 decode: FlashInfer reuse and integration scope | 无 | 2026-11-12 |
| [#49494](https://github.com/sgl-project/sglang/issues/49494) | [Bug] scheduler_0 crashes with exit code -3 (SIGQUIT) during normal decode operation — no Python exception logged, likely C++ layer crash | 无 | 2026-11-12 |
| [#49449](https://github.com/sgl-project/sglang/issues/49449) | [EFA Product Quality Control]: Nightly multi-node E2E functionality, accuracy & performance testing for EFA NIXL and EFA Mooncake Store, EFA DeepEP | 无 | 2026-12-24 |
| [#49441](https://github.com/sgl-project/sglang/issues/49441) | [ROCm Product Quality Control]: Weekly Kimi Vendor Verifier (KVV) accuracy regression testing on AMD | 无 | 2026-11-10 |
| [#49366](https://github.com/sgl-project/sglang/issues/49366) | [Bug] compressed-tensors: block-FP8 checkpoints that list modules as targets fail to load (`weight_block_size` is None) | 无 | 2026-11-09 |
| [#49336](https://github.com/sgl-project/sglang/issues/49336) | [Perf] SM90 decode regression v0.5.22 → v0.5.23: +33~45% per-step at concurrency 12 (8K–64K), and `use_deep_select_decode` costs acceptance on Hopper | 无 | 2026-11-17 |
| [#49327](https://github.com/sgl-project/sglang/issues/49327) | [ROCm][AMD] DeepSeek-V4.1-Flash gfx950 / MI355X Performance Optimization (SGLang) | 无 | 2026-12-29 |
| [#49324](https://github.com/sgl-project/sglang/issues/49324) | [ROCm][AMD] Qwen3.8-27B gfx950 / MI355X Performance Optimization (SGLang) | 无 | 2026-12-29 |
| [#49314](https://github.com/sgl-project/sglang/issues/49314) | [Feature] Support single-worker Replay simulation on Apple Silicon macOS | 无 | 2026-11-09 |
| [#49295](https://github.com/sgl-project/sglang/issues/49295) | [Bug] Breakable prefill CUDA graphs return wrong, non-repeatable prompt logprobs for short prompts on Qwen3.8-2.4T-A95B-NVFP4 (B300) | 无 | 2026-11-09 |
| [#49274](https://github.com/sgl-project/sglang/issues/49274) | Silent deterministic output corruption: first token id 0 ("!") then [PAD] (id 163839) loop, spec accept-length pinned at 1.00, zero errors — Kimi-K3.1-Pro (hybrid mamba + DFlash2 draft) on AMD MI300X/AITER, fp8 KV, v0.5.23.dev20261104 (e67b2062e2) | 无 | 2026-11-19 |
| [#49257](https://github.com/sgl-project/sglang/issues/49257) | [Feature][RFC] STANDALONE PD: homogeneous TP=2 handoff and rank-consistent seed rejection | 无 | 2026-11-09 |
| [#49256](https://github.com/sgl-project/sglang/issues/49256) | [Bug] NIXL decode listener exits on malformed STAGING_REQ | 无 | 2026-11-09 |
| [#49209](https://github.com/sgl-project/sglang/issues/49209) | [Bug] sm_120 (RTX 50-series consumer Blackwell) cannot run any model out-of-the-box with CUDA 13 wheel install | 无 | 2026-12-31 |
| [#49206](https://github.com/sgl-project/sglang/issues/49206) | [Bug] SGLANG_ENABLE_NV_MEGA_RUNTIME_OPTIMIZATION: post-verify CUDA graph capture crashes on first sampled request (torch.compile JIT inside capture via flashinfer top_k) | 无 | 2026-11-08 |
| [#49190](https://github.com/sgl-project/sglang/issues/49190) | [Rust server] Tokenization runs on a single thread by default and becomes the tail-latency bottleneck for long prompts | 无 | 2026-11-08 |
| [#49133](https://github.com/sgl-project/sglang/issues/49133) | [Bug] Breakable prefill CUDA graph: short prefills padded to a capture bucket give different logprobs than eager (Qwen3.8-27B-NVFP4, hybrid GDN, v0.5.23) | 无 | 2026-11-09 |
| [#49123](https://github.com/sgl-project/sglang/issues/49123) | [Feature] moe: FlashInfer cuTile NVFP4 MoE as the default runner on SM12x | 无 | 2026-11-19 |
| [#49108](https://github.com/sgl-project/sglang/issues/49108) | [Bug] Rust extension loader: cargo --version probe can deadlock in launcher spawn context (defensive timeout suggestion) | 无 | 2026-11-23 |
| [#49055](https://github.com/sgl-project/sglang/issues/49055) | [Performance][Non-blocking] Rust server stack #48815 follow-ups | performance | 2026-12-09 |
| [#48964](https://github.com/sgl-project/sglang/issues/48964) | [Bug] GLM-5.3-Flash: engine state corrupted after a 1M-token request on v0.5.23 (MTP accept rate 0.00, all subsequent requests degenerate); v0.5.22 clean | 无 | 2026-11-11 |
| [#48963](https://github.com/sgl-project/sglang/issues/48963) | [Feature] Share a prompt's KV among requests admitted in the same prefill batch | 无 | 2026-12-20 |
| [#48944](https://github.com/sgl-project/sglang/issues/48944) | [CI] cuda: uv pip install -e times out waiting for the shared uv editable-build lock | 无 | 2026-11-28 |
| [#48922](https://github.com/sgl-project/sglang/issues/48922) | [Bug] SM120 DeepSeek-V4.1: low-ratio indexer decode dies with schedule_meta=None (fp8_fp4_paged_mqa_logits arg #6) in dev-dsv41 | 无 | 2026-11-06 |
| [#48822](https://github.com/sgl-project/sglang/issues/48822) | [RFC] Add NPU RLHF Lifecycle Tests | 无 | 2026-12-18 |
| [#48766](https://github.com/sgl-project/sglang/issues/48766) | [RFC] Support SID-based generative retrieval with constrained decoding and optimized beam search | 无 | 2026-12-09 |
| [#48720](https://github.com/sgl-project/sglang/issues/48720) | Kimi-K3.1 Issue Tracker | 无 | 2026-11-05 |
| [#48705](https://github.com/sgl-project/sglang/issues/48705) | [Tracking] Multimodal parity between the Rust and Python frontends | 无 | 2026-11-18 |
| [#48703](https://github.com/sgl-project/sglang/issues/48703) | [Doc] sglang-diffusion guide subclasses ImageSamplingParams, which does not exist (the base class is SamplingParams) | 无 | 2026-11-10 |
| [#48626](https://github.com/sgl-project/sglang/issues/48626) | [Tracking] Predictable long-context agent serving: APIs, cache usage, and resource lifetime | 无 | 2026-11-10 |
| [#48623](https://github.com/sgl-project/sglang/issues/48623) | [Perf] radix cache: each eviction rebuilds a heap over all evictable leaves | 无 | 2026-11-06 |
| [#48618](https://github.com/sgl-project/sglang/issues/48618) | [Bug] | 无 | 2026-11-05 |
| [#48582](https://github.com/sgl-project/sglang/issues/48582) | [RFC] Integrate MindIE-SD as an Acceleration Library for SGLang Diffusion | 无 | 2026-11-19 |
| [#48519](https://github.com/sgl-project/sglang/issues/48519) | [RFC] scheduler: UniBoost, a starvation-bounded schedule policy (#48076-#48079) | 无 | 2026-11-11 |
| [#48502](https://github.com/sgl-project/sglang/issues/48502) | [Bug] DeepSeek-V4.1-Flash: every inference request crashes with IndexError at logits_processor.py:692 on sglang 26396bf566 (empty hidden_states from V4.1 forward) | 无 | 2026-11-10 |
| [#48476](https://github.com/sgl-project/sglang/issues/48476) | Support data-parallel attention/replicas inside one existing torch distributed world (in-process scheduler) | 无 | 2026-11-04 |
| [#48475](https://github.com/sgl-project/sglang/issues/48475) | Feature request: extension points for externally defined models (registration of runtime classes, attention lookup, attention kernels, sampler logprobs) | 无 | 2026-11-09 |
| [#48474](https://github.com/sgl-project/sglang/issues/48474) | Decouple per-request sampling seeds from `enable_deterministic_inference`'s kernel overrides; allow ignoring the generation config's EOS ids | 无 | 2026-11-21 |
| [#48472](https://github.com/sgl-project/sglang/issues/48472) | Feature request: public single-iteration step API for an in-process `Scheduler` | 无 | 2026-12-22 |
| [#48465](https://github.com/sgl-project/sglang/issues/48465) | [Feature] Metric for time to first answer token (after reasoning) | 无 | 2026-11-04 |
| [#48463](https://github.com/sgl-project/sglang/issues/48463) | Feature request: overlap scheduling for externally registered linear-attention models using the mamba radix cache | 无 | 2026-11-13 |
| [#48411](https://github.com/sgl-project/sglang/issues/48411) | [CI] Xeon: SPR socket0 server tests OOM-killed during KV allocation on sglang-spr08/18/19 | 无 | 2026-11-09 |
| [#48356](https://github.com/sgl-project/sglang/issues/48356) | [Bug] disaggregation: Qwen EAGLE PD decode can produce corrupted output after retraction | 无 | 2026-11-04 |
| [#48348](https://github.com/sgl-project/sglang/issues/48348) | [Feature] [NPU] kimi-k3.1: Add model support and route DSA attention path on Ascend | 无 | 2026-11-04 |
| [#48336](https://github.com/sgl-project/sglang/issues/48336) | [Bug] GLM-5.3-Flash + glm47 tool grammar: enable_thinking=false bans </think>, so generation always runs to max_tokens | 无 | 2026-11-04 |
| [#48311](https://github.com/sgl-project/sglang/issues/48311) | [CI] diffusion: perf checks depend on which runner a job lands on, and in-job retries can't fix a slow host | 无 | 2026-11-19 |
| [#48300](https://github.com/sgl-project/sglang/issues/48300) | [Feature][RFC] Preserve measured cache-write usage across PD handoff | 无 | 2026-12-14 |
| [#48225](https://github.com/sgl-project/sglang/issues/48225) | Add pinned model-file checksum verification to SGLang Diffusion loading | 无 | 2026-11-04 |
| [#48215](https://github.com/sgl-project/sglang/issues/48215) | [Feature] diffusion: TP=2 support for GGUF with dynamic LoRA | 无 | 2026-11-03 |
| [#48206](https://github.com/sgl-project/sglang/issues/48206) | [CI] PD: Mooncake 'Memory region not registered by any active device(s)' fails a whole class on the 8-gpu-h20 runners | 无 | 2026-11-05 |
| [#48196](https://github.com/sgl-project/sglang/issues/48196) | [CI] diffusion: Wan VAE decode time spikes on the 1-gpu-5090 sm* runners | 无 | 2026-11-04 |
| [#48145](https://github.com/sgl-project/sglang/issues/48145) | [Bug] Mooncake HiCache backup fails for Qwen3.8-Flash-Next-FP8 | 无 | 2026-12-11 |
| [#48108](https://github.com/sgl-project/sglang/issues/48108) | [Bug] ModelOpt NVFP4 MoE crashes at warmup with AttributeError 'g1_scale_c' under the default --moe-runner-backend auto on Blackwell | 无 | 2026-11-30 |
| [#48080](https://github.com/sgl-project/sglang/issues/48080) | [Feature]  Model registry: eager import of all model modules hides failures (one bad dependency → 0 models registered) and adds ~2 s startup | 无 | 2026-11-06 |
| [#47834](https://github.com/sgl-project/sglang/issues/47834) | [NPU] Investigate fused masked attention for pi0.5 VLA inference | 无 | 2026-12-30 |
| [#47801](https://github.com/sgl-project/sglang/issues/47801) | [Bug] [AMD] diffusion: Qwen-Image 2.1 VAE decode is not deterministic at 1024x1024 on ROCm (math SDPA in the ROCm 7.2.1 PyTorch build, see ROCm/pytorch#3931) | 无 | 2026-11-23 |
| [#47797](https://github.com/sgl-project/sglang/issues/47797) | [RFC] Define per-request speculative decoding opt-out execution semantics | 无 | 2026-11-11 |
| [#47783](https://github.com/sgl-project/sglang/issues/47783) | <!-- ccr-overview-v2 --> | 无 | 2026-11-02 |
| [#47763](https://github.com/sgl-project/sglang/issues/47763) | [RFC] Agent harness x SGLang: compatibility, session-aware KV, and execution efficiency | 无 | 2026-12-27 |
| [#47734](https://github.com/sgl-project/sglang/issues/47734) | [Perf] sglang-kernel FA3 picks MmaPV_is_RS=false for hdim 128 non-causal on H200 (1.5-3% slower than flash-attn's hopper build) | 无 | 2026-11-08 |
| [#47657](https://github.com/sgl-project/sglang/issues/47657) | [Feature] Per-node HTTP frontend for data-parallel groups spanning nodes, addressed by global `X-Data-Parallel-Rank` | 无 | 2026-12-08 |
| [#47562](https://github.com/sgl-project/sglang/issues/47562) | [AITER-Upgrade] PR readiness gfx1250 (MI45x) | 无 | 2026-12-24 |
| [#47481](https://github.com/sgl-project/sglang/issues/47481) | [Performance] Reproducible cache hit-rate dip during L2/L3 capacity pressure with HiCache + Mooncake | 无 | 2026-11-16 |
| [#47409](https://github.com/sgl-project/sglang/issues/47409) | [Bug] Attention-DP ranks are indistinguishable to routers and dashboards: `KvMetrics.data_parallel_rank` is always 0 and Prometheus series omit `dp_rank` | 无 | 2026-11-25 |
| [#47170](https://github.com/sgl-project/sglang/issues/47170) | [RFC] Model Independent Parallelism Layer Boundaries and Weight Loading | 无 | 2026-12-21 |
| [#47125](https://github.com/sgl-project/sglang/issues/47125) | [Bug] tokenizer post-load fixes ignore `--revision` (`revision` passed, `tokenizer_revision` read) | 无 | 2026-12-04 |
| [#47021](https://github.com/sgl-project/sglang/issues/47021) | [RFC]: Quota and global-eviction contract for HiCache L3 when the backend is a shared filesystem | 无 | 2026-12-28 |
| [#46900](https://github.com/sgl-project/sglang/issues/46900) | [Feature] [AMD] RDNA3/RDNA4 (gfx1100/gfx1201) on main: CI and upstreaming plan | 无 | 2026-12-20 |
| [#46678](https://github.com/sgl-project/sglang/issues/46678) | [RFC] Activation monitors in SGLang | 无 | 2026-11-04 |
| [#46579](https://github.com/sgl-project/sglang/issues/46579) | [Roadmap] Humming integration maintenance | 无 | 2026-11-11 |
| [#46520](https://github.com/sgl-project/sglang/issues/46520) | [RFC] [XPU] paged-experts: Intel XPU support with Lookahead Expert Scheduling (LES) and an SSD tier for iGPU, single-GPU MoE offload | 无 | 2026-12-25 |
| [#46487](https://github.com/sgl-project/sglang/issues/46487) | [RoadMap] [NPU] NPU Backend Refactor Roadmap | npu, roadmap | 2026-11-17 |
| [#46462](https://github.com/sgl-project/sglang/issues/46462) | AMD Development Roadmap (2026 Q4) | 无 | 2026-12-19 |
| [#46455](https://github.com/sgl-project/sglang/issues/46455) | [PD][RFC] Transport interface and peer lifecycle | 无 | 2026-12-24 |
| [#46447](https://github.com/sgl-project/sglang/issues/46447) | [Bug] Kimi-K3 AR fusion: prefill rows exceed symmetric-buffer capacity on 2-node NVIDIA GPU (TP8/attn-DP2/DCP4) | 无 | 2026-12-17 |
| [#46259](https://github.com/sgl-project/sglang/issues/46259) | [Bug] FlashInfer prefill is not split-invariant: radix-cache hit or chunked prefill flips greedy output on a Qwen3.5 hybrid GDN model | 无 | 2026-12-20 |
| [#45849](https://github.com/sgl-project/sglang/issues/45849) | [CI] [AMD] disaggregation: test_disaggregation_pp.py fails with Mooncake v0.3.14 (aux data sends over same-node RDMA) | 无 | 2026-11-05 |
| [#45847](https://github.com/sgl-project/sglang/issues/45847) | [Failure Tracker] PR Test (AMD) | ci-failure-tracker | 2027-01-01 |
| [#45781](https://github.com/sgl-project/sglang/issues/45781) | [Bug] GLM-5.3 FP8 inference hangs after sustained workload with KV cache full (TP8, EAGLE, H200) | 无 | 2026-11-07 |
| [#45615](https://github.com/sgl-project/sglang/issues/45615) | [Roadmap][Feature] Cambricon MLU Backend Support | 无 | 2027-01-01 |
| [#45568](https://github.com/sgl-project/sglang/issues/45568) | [RFC] Attention-FFN disaggregation: design and integration plan | 无 | 2026-12-02 |
| [#45373](https://github.com/sgl-project/sglang/issues/45373) | [Tracking] GLM-5.3-Flash performance optimization on Hopper (SM90) | 无 | 2026-12-18 |
| [#45370](https://github.com/sgl-project/sglang/issues/45370) | [Roadmap] Beam Development & Optimization | 无 | 2026-11-25 |
| [#45189](https://github.com/sgl-project/sglang/issues/45189) | [RFC] Session-Aware KV Cache Orchestration for SGLang Router and HiCache | 无 | 2026-12-20 |
| [#45074](https://github.com/sgl-project/sglang/issues/45074) | [Feature] Offline batch runner for OpenAI batch files (follow-up to #7427) | 无 | 2026-11-03 |
| [#44697](https://github.com/sgl-project/sglang/issues/44697) | [RFC] MoE routing simulator for prefill imbalance profiling: balanced reference and GPU-faithful replay | 无 | 2026-11-05 |
| [#44678](https://github.com/sgl-project/sglang/issues/44678) | [Roadmap] Muse Spark Open Development & Optimization | 无 | 2026-11-04 |
| [#44675](https://github.com/sgl-project/sglang/issues/44675) | [Roadmap] Intel CPU (Xeon) Backend Optimization (2026Q4) | intel, cpu, roadmap | 2026-12-01 |
| [#44674](https://github.com/sgl-project/sglang/issues/44674) | [Roadmap] Intel GPU (XPU) Backend Optimization (2026Q4) | intel, xpu, roadmap | 2026-11-27 |
| [#44374](https://github.com/sgl-project/sglang/issues/44374) | [Feature] [RFC] Opt-in `toktier` tokenizer backend: exact incremental and chunk-parallel tokenization on the CPU | 无 | 2026-11-16 |
| [#44304](https://github.com/sgl-project/sglang/issues/44304) | [ROCm][AMD] Qwen3.8-Flash-Next gfx950 / MI355X Performance Optimization | 无 | 2026-11-06 |
| [#44291](https://github.com/sgl-project/sglang/issues/44291) | [Bug] EP2 (tp=2 + ep=2) crashes with illegal memory access on Qwen3.8-Flash-Next-NVFP4 (RTX PRO 6000, sm_120) | 无 | 2026-12-11 |
| [#44206](https://github.com/sgl-project/sglang/issues/44206) | [Tracking][Mori] PRs for Community Review | 无 | 2026-12-04 |
| [#44187](https://github.com/sgl-project/sglang/issues/44187) | [Bug] Ordinary API key can trigger remote-instance weight export | 无 | 2026-12-04 |
| [#44142](https://github.com/sgl-project/sglang/issues/44142) | [Feature] Carry the next-token embedding row in the distributed sampling exchange (no separate embedding collective) | 无 | 2026-12-03 |
| [#43956](https://github.com/sgl-project/sglang/issues/43956) | [Bug] Qwen3.8-27B scores depend on batch shape and can change borderline decisions (FP8 and BF16) | 无 | 2026-11-18 |
| [#43699](https://github.com/sgl-project/sglang/issues/43699) | [Roadmap] Prefill-Decode Disaggregation Roadmap (2026 Q4) | PD Disaggregation | 2026-12-29 |
| [#43519](https://github.com/sgl-project/sglang/issues/43519) | [Roadmap][NPU][Multimodal] Model support and serving features (2026 Q4) | 无 | 2026-12-31 |
| [#43486](https://github.com/sgl-project/sglang/issues/43486) | [Bug]  DSV4.1 Flash + DSPARK: CUDA caching allocator exhausts GPU memory under sustained max-batch decode (OOM crash every 15–25 min), KV pool only 29% used | 无 | 2026-12-04 |
| [#43314](https://github.com/sgl-project/sglang/issues/43314) | MLLM Roadmap (2026 q4) | Multi-modal, vlm, roadmap | 2026-12-04 |
| [#43313](https://github.com/sgl-project/sglang/issues/43313) | SGLang-Diffusion Roadmap (2026 Q4) | diffusion, roadmap | 2026-11-24 |
| [#43098](https://github.com/sgl-project/sglang/issues/43098) | Agentic Cache Scheduling System Roadmap (Q4) | 无 | 2026-12-30 |
| [#42915](https://github.com/sgl-project/sglang/issues/42915) | [RFC] Use reasoning effort as an output-length hint for DP routing and retraction | 无 | 2026-12-14 |
| [#42752](https://github.com/sgl-project/sglang/issues/42752) | [CI] Flaky tests and CI infrastructure failures seen while babysitting PRs | 无 | 2026-12-31 |
| [#42548](https://github.com/sgl-project/sglang/issues/42548) | [Bug] DeepSeek-V4 HiCache: SWA host pool is sized from the small SWA device pool, so idle prefixes miss the host tier long before the KV host pool fills | 无 | 2027-01-01 |
| [#42510](https://github.com/sgl-project/sglang/issues/42510) | [Bug] EAGLE/MTP same-checkpoint draft keeps redundant embed_tokens/lm_head copies resident during KV pool sizing → under-sized pool, startup OOM | 无 | 2026-11-03 |
| [#42508](https://github.com/sgl-project/sglang/issues/42508) | [Bug] Scheduler aborts with `double free or corruption` inside the idle-loop invariant check (`session_held_tokens` walk); server hangs permanently afterwards | 无 | 2026-12-14 |
| [#42473](https://github.com/sgl-project/sglang/issues/42473) | Development Roadmap (2026 Q4) | 无 | 2026-12-21 |
| [#42170](https://github.com/sgl-project/sglang/issues/42170) | [Roadmap] DeepSeek V4.1 Optimization | 无 | 2026-12-14 |
| [#42110](https://github.com/sgl-project/sglang/issues/42110) | [Bug] [Responses API] Replayed Codex turn is split into three assistant blocks (phase check in _merge_consecutive_assistant_messages), so the model learns to end its turn before the tool call | 无 | 2026-11-15 |
| [#42012](https://github.com/sgl-project/sglang/issues/42012) | [Bug] GLM-5.3-Flash on SM120: fa4 attention backend crashes at CUDA-graph capture (hybrid extend reshape) — triton is the only working backend | 无 | 2026-11-17 |
| [#41939](https://github.com/sgl-project/sglang/issues/41939) | [Bug] GLM-5.3-Flash NVFP4 at TP4 loops in reasoning with no final answer on B200/B300 | 无 | 2026-11-22 |
| [#41866](https://github.com/sgl-project/sglang/issues/41866) | [RFC][NPU] INT8 (C8) KV cache for DSA models (GLM-5.2) on Ascend A2/A3 (910B/910C) | 无 | 2026-11-17 |
| [#41449](https://github.com/sgl-project/sglang/issues/41449) | [Bug] DSpark + TP: grammar-constrained request batched with any other request deadlocks all ranks (overlap and non-overlap), GPUs spin in a collective | 无 | 2026-11-07 |
| [#40903](https://github.com/sgl-project/sglang/issues/40903) | [Bug] DeepSeek chunked-prefix prefill merges base-2 LSE into a natural-log merge_state_v2 (silent accuracy loss on every prefix-cache hit) | 无 | 2026-11-11 |
| [#40835](https://github.com/sgl-project/sglang/issues/40835) | [Bug] LoRA adapters with use_rslora=True are served with the wrong scale | 无 | 2026-11-08 |
| [#39991](https://github.com/sgl-project/sglang/issues/39991) | [RFC] Align KV cache events with vLLM's schema so shared consumers have a standard format | 无 | 2026-12-30 |
| [#39942](https://github.com/sgl-project/sglang/issues/39942) | [Bug] FP8 KV cache scales are silently dropped when loading Qwen3-MoE / Qwen2 / Mixtral and every layer falls back to scale 1.0 | 无 | 2026-11-05 |
| [#39740](https://github.com/sgl-project/sglang/issues/39740) | [RFC] Pluggable KV Compression for Disaggregated Serving | 无 | 2026-11-06 |
| [#39700](https://github.com/sgl-project/sglang/issues/39700) | DSV4.1 PD Road Map | 无 | 2026-11-06 |
| [#39634](https://github.com/sgl-project/sglang/issues/39634) | [Tracking] Pipeline parallelism x speculative decoding (EAGLE/MTP): converge prefill gate PRs, make the path model-agnostic, decide decode design | 无 | 2026-12-03 |
| [#39597](https://github.com/sgl-project/sglang/issues/39597) | Greedy decoding is not reproducible across server restarts when FlashInfer autotune is enabled (DFLASH speculative decoding) | 无 | 2026-12-22 |
| [#39499](https://github.com/sgl-project/sglang/issues/39499) | [Roadmap] SGLang dLLM Serving | 无 | 2026-12-31 |
| [#39441](https://github.com/sgl-project/sglang/issues/39441) | [Bug] [ROCm] DeepSeek-V4.1 FP4 indexer still exhausts HBM under long-context AgentX after #37660 | 无 | 2026-11-03 |
| [#39299](https://github.com/sgl-project/sglang/issues/39299) | MoE deferred finalize is unreachable for models that supply their own routing (FLASHINFER_TRTLLM_ROUTED excluded) | 无 | 2026-11-02 |
| [#39092](https://github.com/sgl-project/sglang/issues/39092) | [Bug] SGLANG_GRAPH_BATCH_CAPTURE mislabels capture traces and crashes with IndexError when a bs bucket captures multiple graphs | 无 | 2026-11-03 |
| [#38846](https://github.com/sgl-project/sglang/issues/38846) | [Feature] Expose the effective `max_running_requests` (after the mamba/linear-attention state-cache cap) in `/get_server_info` | 无 | 2026-11-06 |
| [#38709](https://github.com/sgl-project/sglang/issues/38709) | [Bug][ROCm] --dcp-size > 1 crashes every rank on the first forward: forward_absorb_rocm_core unpacks 2 values from a 1-value return | 无 | 2026-11-03 |
| [#38183](https://github.com/sgl-project/sglang/issues/38183) | [Bug] transformers pin (5.12.1) incompatible with main: import sglang fails on both sides of the version line | 无 | 2026-11-10 |
| [#38075](https://github.com/sgl-project/sglang/issues/38075) | [Feature] Enhancing api.v1 gRPC control plane and operability | 无 | 2026-12-30 |
| [#37524](https://github.com/sgl-project/sglang/issues/37524) | GLM-5.3-Flash bug tracking | bug, GLM | 2026-12-07 |
| [#37519](https://github.com/sgl-project/sglang/issues/37519) | [Roadmap][Feature] Support T-Head PPU | highest-priority | 2026-12-26 |
| [#36941](https://github.com/sgl-project/sglang/issues/36941) | [GB10] Long prefill (>40k tokens) exhausts unified memory and silently kills the worker rank — no traceback, no OOM record; cross-stack control passes at 54k | 无 | 2026-11-08 |
| [#36669](https://github.com/sgl-project/sglang/issues/36669) | [Bug] GLM-5.3-Flash thinking output degenerates into repeated '!' under multi-tool agentic prompts | 无 | 2026-11-06 |
| [#36118](https://github.com/sgl-project/sglang/issues/36118) | [Bug] Qwen3.8 DFlash2 TTFT regresses 3.1% from db2eb475 to 95f5ecd3 on RTX PRO 6000 Blackwell | 无 | 2026-11-22 |
| [#35822](https://github.com/sgl-project/sglang/issues/35822) | [Bug] EAGLE speculative decoding (native Qwen3.5/3.8 MTP) hangs in tree_speculative_sampling_target_only on Ampere (2x A2, TP=2, 100% GPU util / low power) | 无 | 2026-12-31 |
| [#35376](https://github.com/sgl-project/sglang/issues/35376) | [RFC] Orchestrator-facing Elastic EP lifecycle contract | 无 | 2026-12-02 |
| [#34510](https://github.com/sgl-project/sglang/issues/34510) | [Tracking] PD disaggregation shared-protocol unification | 无 | 2026-12-30 |
| [#33713](https://github.com/sgl-project/sglang/issues/33713) | unified_cache: MAMBA component nodes are pruned instead of downgraded on device eviction, breaking host-tier loadback | 无 | 2026-12-15 |
| [#33522](https://github.com/sgl-project/sglang/issues/33522) | [Roadmap]Fast Engine Recovery: Weight Cache Daemon | 无 | 2026-12-26 |
| [#33422](https://github.com/sgl-project/sglang/issues/33422) | [Perf] DeepSeek-V4 dsv4 prefill on SM120 (4x RTX PRO 6000, TP=4): ~2-7K tok/s vs ~12.5K reported via vLLM/marlin on identical hardware — expected? tuning guidance? | 无 | 2026-11-13 |
| [#32321](https://github.com/sgl-project/sglang/issues/32321) | [RFC] Apple Silicon serving redesign: Torch-owned SRT path with an exported whole-model MLX region (roadmap) | apple-silicon | 2026-12-30 |
| [#31051](https://github.com/sgl-project/sglang/issues/31051) | Weight Loader v2 — protocol and migration plan (PR1–PR6) | inactive | 2026-12-09 |
| [#30599](https://github.com/sgl-project/sglang/issues/30599) | [Feature][AMD] Officially support consumer Radeon RDNA3/RDNA4 (gfx1100/gfx1201) — tracking + enablement plan | amd | 2026-12-13 |
| [#29736](https://github.com/sgl-project/sglang/issues/29736) | [Roadmap][DCP] Decode Context Parallelism & Helix Parallelism (2026 Q4) | 无 | 2026-12-22 |
| [#29709](https://github.com/sgl-project/sglang/issues/29709) | [RFC]: KV Cache Events for HiCache L3 Storage Backends | RFC | 2026-12-26 |
| [#27214](https://github.com/sgl-project/sglang/issues/27214) | model: support new diffusion models | good first issue, help wanted, Multi-modal, new-model, diffusion | 2026-12-31 |
| [#26340](https://github.com/sgl-project/sglang/issues/26340) | CUDA Coredump Tracker | 无 | 2026-12-27 |
| [#25598](https://github.com/sgl-project/sglang/issues/25598) | NPU Development Roadmap (2026 H2) | npu | 2026-11-17 |
| [#23705](https://github.com/sgl-project/sglang/issues/23705) | [Roadmap] Adaptive Speculative Decoding Roadmap | 无 | 2026-12-26 |
| [#23206](https://github.com/sgl-project/sglang/issues/23206) | [RFC] Sglang non-GPU process rust migration | 无 | 2026-12-23 |
| [#21788](https://github.com/sgl-project/sglang/issues/21788) | [Roadmap] Prefill Context Parallelism  (2026 Q4) | high priority | 2026-12-20 |
| [#21302](https://github.com/sgl-project/sglang/issues/21302) | [AITER-Upgrade] PR readiness | 无 | 2026-12-24 |
| [#21085](https://github.com/sgl-project/sglang/issues/21085) | [Bug] flashinfer gdn kernel not working | good first issue | 2026-10-22 |
| [#19612](https://github.com/sgl-project/sglang/issues/19612) | [Feature] Unified JIT / Precompilation Cache Directory | good first issue | 2026-12-27 |
| [#19087](https://github.com/sgl-project/sglang/issues/19087) | [Feature] Detailed Break down of time spend on Launching SGLang Diffusion | good first issue | 2026-04-17 |
| [#18979](https://github.com/sgl-project/sglang/issues/18979) | [Feature] Profile the update weights from disk API of SGLang Diffusion | good first issue | 2026-11-24 |
| [#18891](https://github.com/sgl-project/sglang/issues/18891) | [Feature] Compare the server-disk checksum in VAE and text encoder for update weights from disk of Diffusion models | good first issue | 2026-03-03 |
| [#18427](https://github.com/sgl-project/sglang/issues/18427) | [Feature] Carefully remove duplicated cotents in SGLang Docs and SGLang Cooklook | documentation, good first issue | 2026-12-25 |
| [#18072](https://github.com/sgl-project/sglang/issues/18072) | [Feature] Adding RISC-V Vector Extension (RVV) Attention Backend for SGLang. | 无 | 2026-11-16 |
| [#17050](https://github.com/sgl-project/sglang/issues/17050) | [Tracking] CI Test Failures and Fixes | 无 | 2027-01-01 |
| [#16565](https://github.com/sgl-project/sglang/issues/16565) | [Roadmap][Feature] Support Moore Threads (MUSA) GPU | mthreads, inactive | 2026-12-28 |
| [#15344](https://github.com/sgl-project/sglang/issues/15344) | [Roadmap] SGLang Prefill-Only 2026 CY26H1 and CY26H2 Design Proposal & Roadmap | wip, feature | 2026-12-26 |
| [#13884](https://github.com/sgl-project/sglang/issues/13884) | SGLang Cookbook Community Contribution Roadmap | good first issue | 2025-12-16 |
| [#13809](https://github.com/sgl-project/sglang/issues/13809) | [Feature] Reduce constrained-decoding overhead in TP | good first issue | 2026-09-11 |
| [#13626](https://github.com/sgl-project/sglang/issues/13626) | [Feature] Mixed ChunkPrefill Optimization Roadmap | enhancement | 2026-12-26 |
| [#13363](https://github.com/sgl-project/sglang/issues/13363) | [Roadmap] sglang auto tuner | good first issue | 2026-10-07 |
| [#12562](https://github.com/sgl-project/sglang/issues/12562) | [Feature] Simplify `tree_speculative_sampling_target_only` | good first issue | 2026-10-23 |
| [#11186](https://github.com/sgl-project/sglang/issues/11186) | [Feature] Support piggyback server load report. | good first issue | 2026-12-01 |
| [#10585](https://github.com/sgl-project/sglang/issues/10585) | [Feature] Integrate KVPress in order to try more KV cache optimization heuristics easily | good first issue | 2026-12-22 |
| [#10492](https://github.com/sgl-project/sglang/issues/10492) | Reducing the time to import sglang | good first issue, high priority | 2026-12-03 |
| [#9889](https://github.com/sgl-project/sglang/issues/9889) | [Performance] Remove instances of `torch.nonzero()` where appropriate | good first issue, performance | 2026-10-10 |
| [#9674](https://github.com/sgl-project/sglang/issues/9674) | [Feature] Create benchmark and dataset usage scripts for embedding models | good first issue, help wanted | 2026-09-23 |
| [#8174](https://github.com/sgl-project/sglang/issues/8174) | [Bug] Mllama ambiguous multi-image behaviour | good first issue, help wanted, Multi-modal | 2026-07-08 |
| [#7893](https://github.com/sgl-project/sglang/issues/7893) | [Feature] Enable EPLB in Draft Models | good first issue | 2026-03-03 |
| [#7892](https://github.com/sgl-project/sglang/issues/7892) | [Feature] Enable Two-Batch Overlap in Draft Models | good first issue | 2026-01-21 |
| [#7433](https://github.com/sgl-project/sglang/issues/7433) | [Bug] Kimi VL GPU memory usage too high | good first issue, Multi-modal | 2026-07-18 |
| [#6483](https://github.com/sgl-project/sglang/issues/6483) | [Feature] Support varied input formats for remaining VLM | good first issue, help wanted | 2026-09-04 |
| [#5964](https://github.com/sgl-project/sglang/issues/5964) | [Feature] Support more multi-modal input for VLM | good first issue, help wanted, feature, Multi-modal | 2026-05-06 |
| [#5948](https://github.com/sgl-project/sglang/issues/5948) | [Feature] Qwen3 Provide Ability to Turn off Thinking on server startup | good first issue | 2026-10-22 |
| [#3725](https://github.com/sgl-project/sglang/issues/3725) | Extensive benchmarking of reasoning models including variance | good first issue | 2025-03-08 |
| [#3642](https://github.com/sgl-project/sglang/issues/3642) | [Feature] Automatically truncate when the maximum tokens are exceeded instead of throwing an error | good first issue | 2026-03-29 |
| [#3365](https://github.com/sgl-project/sglang/issues/3365) | [Feature] support `gather` instead of `all_gather` when gathering the logits | good first issue, help wanted | 2026-10-04 |
| [#3244](https://github.com/sgl-project/sglang/issues/3244) | [Feature] Add examples for running SGLang on Slurm | documentation, good first issue, help wanted | 2026-07-03 |
| [#3050](https://github.com/sgl-project/sglang/issues/3050) | [Bug] Decode Throughput Inconsistency Between bench_serving and Engine Logs | good first issue, help wanted | 2026-12-07 |
| [#2729](https://github.com/sgl-project/sglang/issues/2729) | [Feature] Support bitsandbytes in QWen2 VL | good first issue, help wanted | 2026-11-06 |
| [#2345](https://github.com/sgl-project/sglang/issues/2345) | [Feature] Serving VLM VILA | good first issue, help wanted | 2026-12-15 |
| [#2272](https://github.com/sgl-project/sglang/issues/2272) | [Kernel] cuDNN attention backend | enhancement, good first issue, help wanted, high priority | 2026-11-30 |
| [#1763](https://github.com/sgl-project/sglang/issues/1763) | [Feature] Request to 8-bit Quantization of Attention with SageAttention | good first issue | 2026-10-22 |
| [#1715](https://github.com/sgl-project/sglang/issues/1715) | [Feature] Cascade attention kernels  | good first issue, high priority | 2026-12-06 |
| [#1190](https://github.com/sgl-project/sglang/issues/1190) | [Feature] Jamba 1.5 Support PLS | good first issue, new-model | 2026-03-11 |

## 3. 已解决 / 已有 PR 归档

- 本 fork 已修复并验证：#63425 → [`issue-63425.md`](./issue-63425.md)；#60086 → [`issue-60086.md`](./issue-60086.md)（设计 `b59f8af12b`、修复 `08cdb570d4`、EDIDADA CI run `53187201688` success）；#49230 → [`issue-49230.md`](./issue-49230.md)（设计 `41ef4e3b2d`、修复+测试 `e8a36da375`、EDIDADA CI run `53200568784` success）；#56521 → [`issue-56521.md`](./issue-56521.md)（设计 `b062490142`、修复+测试 `0cf1244464`、测试桩修正 `ecbbf5bc65`、EDIDADA CI run `53212511919` success）；#59934 → [`issue-59934.md`](./issue-59934.md)（设计 `e4f3314e36`、修复+测试 `39af438c34`、测试桩兼容 `2b43174cb7`、EDIDADA CI run `53221076362` success）；#54272 → [`issue-54272.md`](./issue-54272.md)（设计 `ec62482726`、修复+测试 `0d023903b4`、字段顺序兼容 `6efa07d5bc`、测试断言修正 `f2fadefd93`、EDIDADA CI run `53233935982` success）；#58770 → [`issue-58770.md`](./issue-58770.md)（设计 `ce0e58237d`、修复+测试 `7ac88d6811`、EDIDADA CI run `53239291503` success）；#51835 → [`issue-51835.md`](./issue-51835.md)（设计 `d095dc7fbc`、修复+测试 `e84b779b25`、EDIDADA CI run `53246441523` success）；#55882 → [`issue-55882.md`](./issue-55882.md)（设计 `86aa26f80f`、修复+测试 `620d59407a`、生成器闭包修复 `d62ab33eff`、EDIDADA CI run `53256849525` success）；#47509 → [`issue-47509.md`](./issue-47509.md)（设计 `404e495e52`、修复+测试 `87cb251a33`、EDIDADA CI run `53261679777` success）；#45841 → [`issue-45841.md`](./issue-45841.md)（设计 `ba00813dbf`、修复+测试 `ee7964c858`、错误文案兼容 `9cc8d0c98d`、EDIDADA CI run `53271017973` success）；#57711 → [`issue-57711.md`](./issue-57711.md)（设计 `1b5513db85`、修复+测试 `ac2fab6c57`、EDIDADA CI run `53277262629` success）；#50479 → [`issue-50479.md`](./issue-50479.md)（设计 `f619e5c5af`、文档+测试 `9a954b2787`、测试路径修正 `61215b0d04`、EDIDADA CI run `53297158639` success）；#50461 → [`issue-50461.md`](./issue-50461.md)（设计 `3714bd282c`、文档+测试 `c7b43cf304`、EDIDADA CI run `53302212061` success）；#64174 → [`issue-64174.md`](./issue-64174.md)（扫描后新增，未在原 521 候选表；设计 `c0f16ad299`、修复+测试 `99d3f9ec15`、测试桩兼容 `29db29a0fe`、EDIDADA CI run `53322336094` success；issue 有 `/assign` 评论但实际 assignee 为空、无关联 PR）；#53343 → [`issue-53343.md`](./issue-53343.md)（设计 `ef470c80ce`、修复+测试 `c4b3c61a88`、EDIDADA CI run `53332708182` success）；#64221 → [`issue-64221.md`](./issue-64221.md)（扫描后新增，未在原 521 候选表；设计 `de1afed142`、修复+测试 `566c8b71ef`、EDIDADA CI run `53340978896` success）
- 上游已合并 PR 的 issue（10 个）：[#63766](./issue-63766.md)、[#60314](./issue-60314.md)、[#63391](./issue-63391.md)、[#63374](./issue-63374.md)、[#59843](./issue-59843.md)、[#59129](./issue-59129.md)、[#60366](./issue-60366.md)、[#62712](./issue-62712.md)、[#62938](./issue-62938.md)、[#62316](./issue-62316.md)
- 上游 open 且已有 PR 的 issue：756 个（含 #63425，其中 755 个已生成阅读笔记）；全部索引见 [`issue-solved-and-pr-index.md`](./issue-solved-and-pr-index.md)

## 4. 筛选口径

- 只收录上游 `sgl-project/sglang` 仍为 OPEN 的 issue；CLOSED 且已合并不进入待解决池。
- 通过 GitHub GraphQL `closedByPullRequestsReferences` 检查关联 PR；只要存在任何关联 PR（无论 open/closed/merged）就不进入待解决池（已有 PR 的 issue 见阅读笔记，是否真正解决看 PR 是否 merged）。
- 扫描时全量 open issue 1290 个，其中 756 个有关联 PR，534 个无关联 PR，全部 534 个列入第 2 节，未人为截断；2027-01-02 已修复归档 #60086、#49230、#56521、#59934、#54272、#58770、#51835、#55882、#47509、#45841、#57711、#50479、#50461 后当前待解决候选为 520 个（2027-01-03 再归档 #53343 后）。另：#64174、#64221 为扫描后新增的 open 且无关联 PR issue，未在原 534 条快照和 521 候选中，已于本 fork 修复归档（[`issue-64174.md`](./issue-64174.md)、[`issue-64221.md`](./issue-64221.md)）。

