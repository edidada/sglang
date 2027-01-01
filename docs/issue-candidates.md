# SGLang 待解决 Issue 候选列表（供每小时定时任务取号）

- 整理日期：2027-01-02
- 数据来源：`sgl-project/sglang` 当日全部 open issue 快照（共 **1287** 条 issue，已剔除 PR），从中筛出 **403** 条候选，尽量覆盖所有“纯 Python / 文档 / 配置校验 / 可 CPU 单测”的问题
- 目标仓库：`edidada/sglang`，分支 `edidada/ci`
- 参考模板：`docs/issue-63425.md`（已解决 issue #63425 的完整流程：选号 -> docs 先提交设计 -> 改代码 -> GitHub Actions 编译与 CPU 单测 -> 回写结论）
- 约束：本地 Win11 / WSL 均不编译、不跑 pytest/benchmark，只由 `.github/workflows/edidada-ci.yml`（EDIDADA CI）在 GitHub Actions 编译和跑 `base-a-test-cpu`
- 重要：issue 状态每小时都在变，**每次取号前必须 `gh issue view <number> --repo sgl-project/sglang` 复核**：仍 open、无 assignee、无关联 PR、描述中的复现条件与当前分支代码一致

## 0. 使用方式（给每小时定时任务）

1. 先看下面「第 1 节 优先取号队列」，按顺序取第一个仍未解决、且复核通过的 issue 编号；
2. 把选中的编号先告知用户，再在 `docs/issue-<number>.md` 写问题分析/根因/修复思路并 `git commit`（文档提交可用 `[skip ci]`）；
3. 改代码 + 在 `test/registered/unit/...` 新增 `register_cpu_ci(est_time=..., suite="base-a-test-cpu")` 回归测试，push 触发 EDIDADA CI；
4. `gh run view <run-id>` 确认 success 后回写结论到 `docs/issue-<number>.md`，再次 push（`[skip ci]`）；
5. 把该 issue 记入「第 3 节 已解决归档」并从候选池移除/标注已解决；
6. 若复核发现 issue 需要 GPU/RDMA/多机/大模型权重才能验证、或已被他人认领/已有 PR，则跳过并在文档中标注原因，继续取下一个。

## 1. 优先取号队列（按顺序即可，均已在 2027-01-02 初筛）

| 顺序 | Issue | 推荐理由 / 预计改法 | CPU 验证方式 |
|---|---|---|---|
| 1 | #63551 | `--enable-eplb` 未开 EP 时启动报空 `AssertionError`，改为带信息的 `ValueError` 并同步文档 | `ServerArgs` 参数校验单测 |
| 2 | #63815 | `Qwen2ForCausalLM.set_embed_and_head()` 对 tied weight 重复 `del`，参照 llama 修复加 guard | stub 权重对象调用两次不抛异常 |
| 3 | #63096 | 多轮 `server_traffic` 在请求覆盖 `stream=false` 时仍发送 `stream_options` | 构造请求覆盖参数断言 payload |
| 4 | #63106 | InternLM 流式工具解析丢弃未定义 tool 后产生幽灵 `"{}"` tool call | 构造 token 流单测 |
| 5 | #63508 | Mistral compact 流式解析把未知 tool markup 当文本并吞掉后续合法调用 | 构造未知 markup + 合法调用序列单测 |
| 6 | #63627 | minimax-m3 重复 tool 参数导致流式重复 JSON key、非流式折叠成 list | 构造重复 key 参数分片单测 |
| 7 | #63544 | stop string 被模型用更多 token 写出时漏截断 | stub tokenizer 构造多 token 命中 |
| 8 | #61040 | v1.0.1 对 Qwen3.8-Flash-Next 自动选错 reasoning parser | 自动检测/parser 选择单测 |
| 9 | #61007 | 多模态模型纯文本 Responses API 请求重复 BOS token | 构造 tokenizer/请求断言首 token |
| 10 | #62367 | Embeddings Matryoshka 维度校验用了 `hidden_size` 而非实际输出宽度 | embedding 维度校验单测 |
| 11 | #62193 | `--mem-fraction-static` 接受 >1.0，算出负 slack 并放大 KV 预算 | ServerArgs/预算计算单测 |
| 12 | #61585 | 0 token prompt 进入 scheduler 或抛 IndexError，应返回 400 | 请求校验单测 |
| 13 | #61805 | waiting-queue timeout 轮询重复 abort 排队中的 error stub，把错误换成 503 | scheduler 状态机单测 |
| 14 | #61889 | 带 logprobs 请求在 mixed-chunk 下被 retract 时 scheduler AssertionError | scheduler retract 单测 |
| 15 | #61307 | 多模态 image/audio URL loader 无条件 base64 decode，忽略声明编码 | URL 数据 loader 单测 |
| 16 | #61304 | CLIPModel 权重 loader 补丁硬编码 `*.bin`，safetensors-only 加载失败 | loader 文件匹配单测 |
| 17 | #61303 | MiMoProcessor `smart_resize` 在 min(h,w)<factor 时绕过 200:1 比例限制 | 图像尺寸工具函数单测 |
| 18 | #61300 | `Hf3fsUsrBioClient.check` 用 `all()` 应为 `any()`，部分非法批次绕过检查 | 批次校验纯 Python 单测 |
| 19 | #61299 | `ZmqEventPublisher.offset_endpoint_port` 破坏端口 0 且误判含 `inproc` 的 host | 端口/地址解析单测 |
| 20 | #61129 | BERT rerank 与普通 `/encode` 混批时 HTTP 500 | 请求批处理/路由单测 |
| 21 | #60580 | `/v1/responses`、`/v1/messages` 给每个 tool 注入 `"strict": false`，chat/completions 没有 | 请求 schema 转换单测 |
| 22 | #60605 | `/v1/completions` 忽略 `generation_config.json` 默认值（`--sampling-defaults model`） | 采样参数解析单测 |
| 23 | #60542 | `--config` YAML 无法设置 `BooleanOptionalAction` 的 `--flag/--no-flag` | ServerArgs YAML 解析单测 |
| 24 | #60567 | xgrammar 后端静默丢弃多分支 allOf JSON Schema，接受任意 JSON | schema 转换单测 |
| 25 | #60578 | Regex/EBNF 输出把 EOS 字符串当文本匹配导致提前结束 | grammar/停止条件单测 |
| 26 | #63379 | `server_arguments.mdx` 13 行可选值少于 CLI 实际支持，逐项修正文档 | 文档+参数元数据一致性检查 |
| 27 | #63235 | 文档仍教用户传已移除的 `--enable-dp-attention` | 全局检索替换/迁移说明 |
| 28 | #62789 | Ascend 文档还在用已删除的 `offline_throughput` 模块 | 文档修正 |
| 29 | #62757 | GLM-4.6V cookbook 生成不存在的 checkpoint 名 | 文档修正 |
| 30 | #48703 | sglang-diffusion 指南继承不存在的 `ImageSamplingParams` | 文档修正 |

**下一批推荐（继续按编号复核取用）**：
#63759、#63748、#63342、#63465、#63689、#63823、#59911、#59845、#59681、#59309、#59301、#58952、#58951、#58957、#58770、#58768、#58766、#58771、#58769、#58194、#58040、#57979、#57888、#57838、#57699、#57683、#57643、#57615、#57441、#57308、#57286、#57212、#57059、#57015、#56940、#56990、#56820、#56819、#56645、#56575、#56528、#56527、#56363、#55941、#55882、#55739、#55761、#55707、#55493、#55479、#55413、#55360、#55267、#55262、#55113、#54926、#54900、#54778、#54775、#54753、#54740、#54694、#54358、#54114、#52612、#52090、#52041、#52040、#51837、#51836、#51835、#51834、#51833、#51832、#52091、#51223、#51218、#51036、#50879、#50737、#50735、#50644、#50516、#50424、#50377、#50351、#50221、#50206、#50139、#50132、#49550、#49261、#49256、#49250、#49175、#49129、#49108、#48793、#48557、#48561、#48172、#47759、#47420、#47125、#44840、#44501、#44187、#43979、#43888、#43857、#42071、#40835、#39942、#6357

## 2. 完整候选池（403 条，按编号倒序）

说明：以下为全部 open issue 中去除 GPU/Triton/CUDA kernel、ROCm/NPU/AMD/Intel/Apple 硬件、性能基准/RFC/Feature/Roadmap/Tracking/CI、Rust router/gateway、HiCache/Hisparse 等需要专用环境的大模块后保留的候选；执行前仍需按第 0 节复核当前状态与可复现性。

| Issue | 标题 | 创建日期 | 评论数 |
|---|---|---|---|
| [#63927](https://github.com/sgl-project/sglang/issues/63927) | [Bug] `tool_choice: "required"` returns a 500 with `--grammar-backend llguidance` and the qwen tool parser | 2027-01-01 | 0 |
| [#63823](https://github.com/sgl-project/sglang/issues/63823) | [Bug] DeepSeek-V4.1: a short prompt behind a longer one with the same prefix is answered from late-layer KV that was never written for it | 2027-01-01 | 0 |
| [#63815](https://github.com/sgl-project/sglang/issues/63815) | [Bug] `Qwen2ForCausalLM.set_embed_and_head()` double-deletes tied embedding weight and crashes speculative decoding startup with `AttributeError` | 2027-01-01 | 2 |
| [#63794](https://github.com/sgl-project/sglang/issues/63794) | [Bug] PD disaggregation fails on Gemma-4 26B (TP=2 -> TP=4) because SWA head slicing uses full-attention KV head count | 2027-01-01 | 0 |
| [#63759](https://github.com/sgl-project/sglang/issues/63759) | [Bug] One request can kill the server with `--sampling-backend pytorch` when a logit processor bans every token the grammar allows | 2027-01-01 | 0 |
| [#63748](https://github.com/sgl-project/sglang/issues/63748) | [Bug] A single `beam_width` request crashes the scheduler when the server runs with `--enable-lora` | 2027-01-01 | 0 |
| [#63737](https://github.com/sgl-project/sglang/issues/63737) | [Bug] `Qwen2ForCausalLM` crashes at startup with `AssertionError: Incompatible dtypes` under `--rl-on-policy-target fsdp` | 2027-01-01 | 0 |
| [#63728](https://github.com/sgl-project/sglang/issues/63728) | [Bug] `AfmoeForCausalLM` crashes on startup warmup with `NotImplementedError: Cannot copy out of meta tensor` under `--weight-cache-mode daemon` | 2027-01-01 | 1 |
| [#63696](https://github.com/sgl-project/sglang/issues/63696) | [Bug] `--lora-backend torch_native` fails at startup with NEXTN speculative decoding | 2026-12-31 | 0 |
| [#63689](https://github.com/sgl-project/sglang/issues/63689) | [Bug] scheduler: two checks still charge `ignore_eos` requests in full after #56979, so the queue closes while KV memory is free | 2026-12-31 | 2 |
| [#63627](https://github.com/sgl-project/sglang/issues/63627) | [Bug] minimax-m3: repeated tool parameter emits duplicate JSON keys in streaming and folds to a list in one-shot | 2026-12-31 | 0 |
| [#63572](https://github.com/sgl-project/sglang/issues/63572) | [Bug] Adding a video to a chat re-encodes earlier videos covered by the KV prefix | 2026-12-31 | 0 |
| [#63551](https://github.com/sgl-project/sglang/issues/63551) | [Bug] `--enable-eplb` without expert parallelism fails at startup with an empty `AssertionError` | 2026-12-31 | 0 |
| [#63544](https://github.com/sgl-project/sglang/issues/63544) | [Bug] A stop string is missed when the model writes it with more tokens than the tokenizer would | 2026-12-31 | 0 |
| [#63508](https://github.com/sgl-project/sglang/issues/63508) | [Bug] Mistral compact streaming emits unknown tool markup as text and drops the next valid call | 2026-12-31 | 0 |
| [#63465](https://github.com/sgl-project/sglang/issues/63465) | [Bug] Gemma3 loader silently accepts missing weights: completeness check is disabled | 2026-12-31 | 0 |
| [#63379](https://github.com/sgl-project/sglang/issues/63379) | [Doc] server_arguments.mdx: 13 rows list fewer option values than the CLI actually accepts | 2026-12-31 | 1 |
| [#63342](https://github.com/sgl-project/sglang/issues/63342) | [Bug] LPM load reporting ignores 128 freshly matched prefixes when the waiting queue reaches 129 requests | 2026-12-30 | 0 |
| [#63235](https://github.com/sgl-project/sglang/issues/63235) | [Doc] The docs still tell users to pass --enable-dp-attention, which SGLang 1.0 removed | 2026-12-30 | 1 |
| [#63106](https://github.com/sgl-project/sglang/issues/63106) | [Bug] InternLM streaming emits a phantom nameless "{}" tool call after dropping an undefined tool | 2026-12-30 | 1 |
| [#63096](https://github.com/sgl-project/sglang/issues/63096) | [Bug] Multi-turn server_traffic sends stream_options when the request overrides stream to false | 2026-12-30 | 1 |
| [#62915](https://github.com/sgl-project/sglang/issues/62915) | [Bug] `meta_info.weight_versions` attributes one old-weight token to the new version after an in-place pause and weight update with overlap scheduling | 2026-12-29 | 1 |
| [#62895](https://github.com/sgl-project/sglang/issues/62895) | [Bug] sglang-processor: DeepSeek-V4/V4.1 thinking ignores `thinking_mode`, `enable_thinking` and `reasoning_effort: "none"` | 2026-12-29 | 0 |
| [#62893](https://github.com/sgl-project/sglang/issues/62893) | [Bug] [Responses] /v1/responses accepts and echoes truncation but ignores the per-request strategy | 2026-12-29 | 0 |
| [#62789](https://github.com/sgl-project/sglang/issues/62789) | [Bug] Ascend performance guide still uses the removed offline_throughput module | 2026-12-29 | 0 |
| [#62786](https://github.com/sgl-project/sglang/issues/62786) | [Bug] glm47 / glm: identifiers that look like JSON numbers are rewritten for untyped tool parameters (12345678E123 → 1.2345678e+130, 12345678E512 → Infinity) | 2026-12-29 | 4 |
| [#62763](https://github.com/sgl-project/sglang/issues/62763) | [Bug] Nightly precision regression reports a tensor name mismatch when the comparator fails to start | 2026-12-29 | 0 |
| [#62757](https://github.com/sgl-project/sglang/issues/62757) | [Bug] [Docs] GLM-4.6V cookbook generates non-existent zai-org/GLM-4.6V-Flash-FP8 checkpoint for most hardware platforms | 2026-12-29 | 0 |
| [#62646](https://github.com/sgl-project/sglang/issues/62646) | [Bug] speculative: Draft tree branches are extended with another branch's draft KV cache | 2026-12-29 | 2 |
| [#62609](https://github.com/sgl-project/sglang/issues/62609) | [Docs] Clarify beta input in KDA packed decode | 2026-12-28 | 0 |
| [#62594](https://github.com/sgl-project/sglang/issues/62594) | [Bug] `--prefill-attention-backend qsa` on a model without QSA crashes at startup: `'MHATokenToKVPool' object has no attribute 'qsa_compress_ratio'` | 2026-12-28 | 0 |
| [#62559](https://github.com/sgl-project/sglang/issues/62559) | [Bug] glm_loop (GLM-5.4 Day-0): scatter/gather index-out-of-bounds crash under concurrent prefills with attention context-parallel | 2026-12-28 | 2 |
| [#62554](https://github.com/sgl-project/sglang/issues/62554) | [Bug] `--enable-linear-replayssm-spec` without a speculative algorithm crashes at startup on GDN models: `TypeError: unsupported operand type(s) for //: 'NoneType' and 'int'` | 2026-12-28 | 1 |
| [#62367](https://github.com/sgl-project/sglang/issues/62367) | [Bug] [Embeddings] Matryoshka dimensions validation checks model_config.hidden_size instead of actual embedding output width, silently returning fewer dimensions than requested | 2026-12-28 | 0 |
| [#62328](https://github.com/sgl-project/sglang/issues/62328) | [Bug] /v1/messages/count_tokens leaves out image tokens: 19 for a request that uses 786 | 2026-12-28 | 3 |
| [#62325](https://github.com/sgl-project/sglang/issues/62325) | [Bug] DeepSeek-V4/V4.1: response_format grammar enforced inside <think> when SGLANG_DEFAULT_THINKING=1, content is empty | 2026-12-28 | 0 |
| [#62256](https://github.com/sgl-project/sglang/issues/62256) | [Bug] pythonic: a tool call with a line break or an unescaped quote in a string is dropped and the reply is empty | 2026-12-28 | 0 |
| [#62240](https://github.com/sgl-project/sglang/issues/62240) | [Bug] PD decode: a prompt near the KV pool size is never admitted and blocks every request behind it for 5 minutes | 2026-12-27 | 0 |
| [#62209](https://github.com/sgl-project/sglang/issues/62209) | [Bug] SGLANG_RADIX_FORCE_MISS on hybrid (Mamba/GDN) models: a forced miss still copies the matched prefix's recurrent state | 2026-12-27 | 1 |
| [#62208](https://github.com/sgl-project/sglang/issues/62208) | [Bug] Streaming session + SGLANG_RADIX_FORCE_MISS: each continued turn leaks the KV slots of the session's row | 2026-12-27 | 0 |
| [#62193](https://github.com/sgl-project/sglang/issues/62193) | [Bug] [Config] --mem-fraction-static accepts values > 1.0, computing negative slack and inflating the KV cache budget past free GPU memory | 2026-12-27 | 0 |
| [#62169](https://github.com/sgl-project/sglang/issues/62169) | [Bug] deepseek_ocr._REL_POS_CACHE keyed by raw data_ptr() returns stale relative-position tables after tensor reuse or in-place weight updates | 2026-12-27 | 0 |
| [#62168](https://github.com/sgl-project/sglang/issues/62168) | [Bug] Mixed chunked prefill counts decode rows as uncached prefill tokens | 2026-12-27 | 0 |
| [#62166](https://github.com/sgl-project/sglang/issues/62166) | [Bug] Parallel sampling runs a redundant prefill when radix caching is disabled | 2026-12-27 | 0 |
| [#62107](https://github.com/sgl-project/sglang/issues/62107) | [Bug] DeepSeek-V4.1 image grids are ignored when enforcing ViT patch budgets | 2026-12-27 | 0 |
| [#62106](https://github.com/sgl-project/sglang/issues/62106) | [Bug] Non-causal sliding-window attention is ignored in TorchNativeAttnBackend | 2026-12-27 | 0 |
| [#62105](https://github.com/sgl-project/sglang/issues/62105) | [Bug] Streamed /v1/completions can pair one prompt's ID with another prompt's routed experts | 2026-12-27 | 3 |
| [#62044](https://github.com/sgl-project/sglang/issues/62044) | [Bug] Ling-3.3-flash cannot load with --pp-size > 1: Incomplete Ling MLA projections (bailing_moe_v3 load_weights) | 2026-12-27 | 0 |
| [#61898](https://github.com/sgl-project/sglang/issues/61898) | [Bug] parser: InklingDetector.finish drops trailing partial control-token text in streaming | 2026-12-26 | 0 |
| [#61889](https://github.com/sgl-project/sglang/issues/61889) | [Bug] Scheduler dies with AssertionError when a request with logprobs is retracted under --enable-mixed-chunk | 2026-12-26 | 2 |
| [#61866](https://github.com/sgl-project/sglang/issues/61866) | [Bug] BCG leaves the recorder active if the first capture_begin() fails | 2026-12-26 | 1 |
| [#61840](https://github.com/sgl-project/sglang/issues/61840) | [Bug] speculative: STANDALONE with a Qwen3.5 draft loads the draft as an MTP head and crashes at start-up | 2026-12-26 | 1 |
| [#61812](https://github.com/sgl-project/sglang/issues/61812) | [Bug] k2_horizon: without streaming, the tool call is lost when the reply also mentions `<ifm\|tool_calls>` | 2026-12-26 | 0 |
| [#61809](https://github.com/sgl-project/sglang/issues/61809) | [Bug] spec: DSPARK STS data collection ignores compact verify mode (padded rows corrupt the prefix label) | 2026-12-26 | 0 |
| [#61805](https://github.com/sgl-project/sglang/issues/61805) | [Bug] scheduler: waiting-queue timeout poll re-aborts queued error stubs, replacing their error with a 503 | 2026-12-26 | 0 |
| [#61800](https://github.com/sgl-project/sglang/issues/61800) | [Bug] function_call: MinimaxM3Detector streams tool calls for tools absent from the request | 2026-12-26 | 0 |
| [#61794](https://github.com/sgl-project/sglang/issues/61794) | [Bug] iquest_q1: the tool call is lost when a string argument contains `</iquest_tool_call>` | 2026-12-26 | 1 |
| [#61781](https://github.com/sgl-project/sglang/issues/61781) | [Bug] gigachat4 / gigachat35: closing tags inside a string argument drop the argument or the whole tool call | 2026-12-26 | 2 |
| [#61770](https://github.com/sgl-project/sglang/issues/61770) | [Bug] cohere_command4: `<\|END_ACTION\|>` inside a string argument silently cuts the argument | 2026-12-26 | 0 |
| [#61762](https://github.com/sgl-project/sglang/issues/61762) | [Bug] dots: `</invoke>` or `</dots_function_call>` inside a string argument drops the argument or the whole call | 2026-12-26 | 2 |
| [#61743](https://github.com/sgl-project/sglang/issues/61743) | [Bug] hunyuan: `</tool_call>` inside a string argument silently cuts or drops the argument | 2026-12-26 | 0 |
| [#61718](https://github.com/sgl-project/sglang/issues/61718) | [Bug] step3: closing markers inside a string argument drop the argument or the whole tool call | 2026-12-26 | 0 |
| [#61715](https://github.com/sgl-project/sglang/issues/61715) | [Bug] Absorbed-MLA KV-B LoRA intermediates ignore SGLANG_OPT_LORA_OVERLAP_MAIN_ALLOC | 2026-12-26 | 3 |
| [#61705](https://github.com/sgl-project/sglang/issues/61705) | [Bug] minimax-m3: tool-call tags inside a string argument cut or drop the call without streaming, streaming is correct | 2026-12-26 | 0 |
| [#61689](https://github.com/sgl-project/sglang/issues/61689) | [Bug] k2_horizon: tool calls are often lost with `tool_call_format: "json"` | 2026-12-26 | 2 |
| [#61680](https://github.com/sgl-project/sglang/issues/61680) | [Bug] k2_horizon reasoning parser: `content` is empty at low and medium reasoning effort | 2026-12-26 | 1 |
| [#61676](https://github.com/sgl-project/sglang/issues/61676) | [Bug] NGRAM with `--speculative-use-rejection-sampling` passes startup, then the first request with temperature > 0 kills the server | 2026-12-25 | 0 |
| [#61668](https://github.com/sgl-project/sglang/issues/61668) | [Bug] zyphra_xml: the tool call is lost when a string argument contains `</function>` or `</zyphra_tool_call>` | 2026-12-25 | 0 |
| [#61667](https://github.com/sgl-project/sglang/issues/61667) | [Bug] Transformers EmbeddingMixin silently collapses pooling_type="MEAN" to PoolingType.LAST | 2026-12-25 | 0 |
| [#61666](https://github.com/sgl-project/sglang/issues/61666) | [Bug] Granite 3.1 ignores config.logits_scaling under model_impl="transformers", inflating next-token log-probability gaps ~8x | 2026-12-25 | 0 |
| [#61665](https://github.com/sgl-project/sglang/issues/61665) | [Bug] Qwen2-Audio omits attention_mask on audio_tower, corrupting embeddings and predictions for clips under 30 s | 2026-12-25 | 0 |
| [#61657](https://github.com/sgl-project/sglang/issues/61657) | [Bug] k2_horizon: the tool call is lost when an argument contains `</ifm\|tool_call>` | 2026-12-25 | 0 |
| [#61649](https://github.com/sgl-project/sglang/issues/61649) | [Bug] mimo: `</function>` inside a string argument silently drops the argument, and `</tool_call>` loses the whole call | 2026-12-25 | 0 |
| [#61643](https://github.com/sgl-project/sglang/issues/61643) | [Bug] minimax-m2: `</invoke>` or `</minimax:tool_call>` inside a string argument silently cuts or drops the argument | 2026-12-25 | 0 |
| [#61629](https://github.com/sgl-project/sglang/issues/61629) | [Bug] lfm2: the tool call is lost when a string argument contains `<\|tool_call_end\|>` | 2026-12-25 | 1 |
| [#61623](https://github.com/sgl-project/sglang/issues/61623) | [Bug] glm (GLM-4.5/4.6): `</tool_call>` inside a string argument silently drops the argument, and streaming returns invalid JSON | 2026-12-25 | 0 |
| [#61614](https://github.com/sgl-project/sglang/issues/61614) | [Bug] gpt-oss tool parser calls the wrong tool, or none, when a tool name has a dot | 2026-12-25 | 4 |
| [#61585](https://github.com/sgl-project/sglang/issues/61585) | [Bug] Zero-token prompts can reach scheduler or raise IndexError instead of a 400 | 2026-12-25 | 0 |
| [#61567](https://github.com/sgl-project/sglang/issues/61567) | [Bug] poolside_v1: literal </arg_value> or </tool_call> in a string truncates the value | 2026-12-25 | 0 |
| [#61486](https://github.com/sgl-project/sglang/issues/61486) | [Bug] bot-bump-sglang-version.yml runs scripts/release/bump_sglang_version.py deleted in #21231 | 2026-12-25 | 0 |
| [#61474](https://github.com/sgl-project/sglang/issues/61474) | [Bug] n > 1 reports a cold prompt as fully cached in cached_tokens | 2026-12-25 | 1 |
| [#61462](https://github.com/sgl-project/sglang/issues/61462) | [Bug] Streamed chat and completions with n > 1 switch the response id between chunks | 2026-12-25 | 0 |
| [#61448](https://github.com/sgl-project/sglang/issues/61448) | [Bug] [Distributed] WeightUpdater.init_weights_update_group silently overwrites an existing process group handle on duplicate group_name | 2026-12-25 | 0 |
| [#61421](https://github.com/sgl-project/sglang/issues/61421) | [Bug] FlexKV layerwise load can evict the cached prefix it extends | 2026-12-25 | 0 |
| [#61399](https://github.com/sgl-project/sglang/issues/61399) | [Bug] return_hidden_states=True puts a matrix in the per-token list after a request is retracted | 2026-12-25 | 0 |
| [#61307](https://github.com/sgl-project/sglang/issues/61307) | [Bug] [Multimodal] Multimodal image and audio data: URL loaders unconditionally base64-decode payloads regardless of declared encoding | 2026-12-24 | 0 |
| [#61304](https://github.com/sgl-project/sglang/issues/61304) | [Bug] [Weight Loader] CLIPModel weight-loader monkey patch hardcodes *.bin, breaking safetensors-only CLIP checkpoints | 2026-12-24 | 0 |
| [#61303](https://github.com/sgl-project/sglang/issues/61303) | [Bug] [Multimodal] MiMoProcessor.smart_resize bypasses the 200:1 aspect-ratio limit when min(height, width) < factor | 2026-12-24 | 0 |
| [#61300](https://github.com/sgl-project/sglang/issues/61300) | [Bug] [Storage] Hf3fsUsrBioClient.check uses all() instead of any(), allowing partially invalid batches to bypass bounds checks and overflow shared memory | 2026-12-24 | 0 |
| [#61299](https://github.com/sgl-project/sglang/issues/61299) | [Bug] [KV Events] ZmqEventPublisher.offset_endpoint_port corrupts ephemeral port 0 and misclassifies TCP hosts containing "inproc" | 2026-12-24 | 2 |
| [#61243](https://github.com/sgl-project/sglang/issues/61243) | [Bug] gemma4: `<tool_call\|>` inside a string argument cuts the tool call short | 2026-12-24 | 0 |
| [#61235](https://github.com/sgl-project/sglang/issues/61235) | [Bug] qwen3_coder: writing an XML file with `<function>` elements truncates the file, and streaming returns invalid JSON | 2026-12-24 | 1 |
| [#61222](https://github.com/sgl-project/sglang/issues/61222) | [Bug] deepseekv31: `<｜tool▁call▁end｜>` inside a string argument loses the tool call, and streaming repeats the arguments thousands of times | 2026-12-24 | 1 |
| [#61178](https://github.com/sgl-project/sglang/issues/61178) | [Bug] GDN fused decode: AssertionError conv_state_indices.shape == (batch,) on first use (Qwen3.5 hybrid embedding server, v1.0.0) | 2026-12-24 | 3 |
| [#61129](https://github.com/sgl-project/sglang/issues/61129) | [Bug] BERT reranking can fail with HTTP 500 when batched with plain /encode requests | 2026-12-24 | 0 |
| [#61040](https://github.com/sgl-project/sglang/issues/61040) | [Bug]  SGLang v1.0.1 auto-selects incorrect reasoning parser for Qwen3.8-Flash-Next | 2026-12-24 | 0 |
| [#61020](https://github.com/sgl-project/sglang/issues/61020) | [Bug] minimax-m2 and ernie55 tool-call parsers drop leading and trailing newlines from string arguments | 2026-12-24 | 1 |
| [#61007](https://github.com/sgl-project/sglang/issues/61007) | [Bug] Duplicate BOS token on text-only Responses API requests to multimodal models | 2026-12-23 | 2 |
| [#60842](https://github.com/sgl-project/sglang/issues/60842) | [Bug] row_logsumexp and row_logsumexp_topk return inconsistent log_sum for multi-block rows with infinite maxima | 2026-12-23 | 2 |
| [#60840](https://github.com/sgl-project/sglang/issues/60840) | [Bug] HermesDetector batch/stream divergence: unclosed <tool_call> at EOF emits spurious tool call in streaming only | 2026-12-23 | 1 |
| [#60786](https://github.com/sgl-project/sglang/issues/60786) | [Bug] pythonic tool-call parser returns the call as text when the tool name has a hyphen or a dot | 2026-12-23 | 0 |
| [#60783](https://github.com/sgl-project/sglang/issues/60783) | [Bug] llama3 tool-call parser drops part of a streamed JSON answer that has a `"name"` key | 2026-12-23 | 0 |
| [#60760](https://github.com/sgl-project/sglang/issues/60760) | [Security] HF3FS metadata server accepts unauthenticated metadata read/write requests | 2026-12-23 | 0 |
| [#60605](https://github.com/sgl-project/sglang/issues/60605) | [Bug] `/v1/completions` ignores the model's `generation_config.json` defaults (`--sampling-defaults model`) | 2026-12-22 | 0 |
| [#60598](https://github.com/sgl-project/sglang/issues/60598) | [Bug] disaggregation: PD never checks that both sides agree on the DSA index-K preshuffle layout | 2026-12-22 | 0 |
| [#60595](https://github.com/sgl-project/sglang/issues/60595) | [Bug] HermesDetector leaks literal </tool_call> closing tags into delta.content on parallel streaming tool calls | 2026-12-22 | 0 |
| [#60580](https://github.com/sgl-project/sglang/issues/60580) | [Bug] /v1/responses and /v1/messages add `"strict": false` to every tool in the prompt, /v1/chat/completions doesn't | 2026-12-22 | 0 |
| [#60579](https://github.com/sgl-project/sglang/issues/60579) | [Bug] `response_format: structural_tag` silently ignores schema keywords that `json_schema` rejects (uniqueItems, not, contains, …) | 2026-12-22 | 0 |
| [#60578](https://github.com/sgl-project/sglang/issues/60578) | [Bug] Regex and EBNF output can end too early: xgrammar matches the EOS token as the literal text `<\|im_end\|>` | 2026-12-22 | 3 |
| [#60567](https://github.com/sgl-project/sglang/issues/60567) | [Bug] xgrammar backend silently drops multi-branch allOf JSON Schemas, accepting any JSON | 2026-12-22 | 0 |
| [#60542](https://github.com/sgl-project/sglang/issues/60542) | [Bug] `--config` YAML files cannot set `--flag/--no-flag` options (`BooleanOptionalAction`) | 2026-12-22 | 0 |
| [#60482](https://github.com/sgl-project/sglang/issues/60482) | [Bug] Pythonic parser misses the entire tool call list when the first keyword has a space before = | 2026-12-22 | 0 |
| [#60441](https://github.com/sgl-project/sglang/issues/60441) | [Bug] Static worker discovery admits a warming Prefill as Plain | 2026-12-22 | 0 |
| [#60423](https://github.com/sgl-project/sglang/issues/60423) | [Bug] dots and xing4_0 tool-call parsers strip leading indentation and trailing newlines from string arguments | 2026-12-22 | 2 |
| [#60422](https://github.com/sgl-project/sglang/issues/60422) | [Bug] LFM2 tool-call parser returns an empty reply when a tool name has a hyphen | 2026-12-22 | 4 |
| [#60421](https://github.com/sgl-project/sglang/issues/60421) | [Bug] MiMo tool-call parser HTML-unescapes argument values, so `&region=` in a URL becomes `®ion=` | 2026-12-22 | 1 |
| [#60159](https://github.com/sgl-project/sglang/issues/60159) | [Bug] Embeddings are not unit length in bfloat16: the pooler normalizes in the model's dtype | 2026-12-21 | 0 |
| [#60086](https://github.com/sgl-project/sglang/issues/60086) | [Bug] Empty state_wire ([]) stripped to None silently bypasses check_state_wire for Decode-only DRAFT_RING / CORRECTOR_RING | 2026-12-21 | 1 |
| [#59988](https://github.com/sgl-project/sglang/issues/59988) | [Bug] Fixed-pool door clip and decode projection ignore the speculative decode-ahead | 2026-12-21 | 0 |
| [#59936](https://github.com/sgl-project/sglang/issues/59936) | [Bug] rotary_embedding reads/writes out of bounds when rot_dim > head_size (host wrapper does not validate rot_dim <= head_size) | 2026-12-20 | 0 |
| [#59934](https://github.com/sgl-project/sglang/issues/59934) | [Bug] A cancelled chunked prefill can evict a live waiter during a retract pause | 2026-12-20 | 0 |
| [#59911](https://github.com/sgl-project/sglang/issues/59911) | [Bug] Zero-width stop_regex can match inside a hidden special token and delete visible output | 2026-12-20 | 0 |
| [#59908](https://github.com/sgl-project/sglang/issues/59908) | [Bug] RotaryEmbedding crashes with RuntimeError or SIGFPE (0/0 integer division) on idle DP-Attention ranks under DpPaddingMode.SUM_LEN | 2026-12-20 | 0 |
| [#59888](https://github.com/sgl-project/sglang/issues/59888) | [Bug] `--speculative-adaptive` + `--speculative-use-rejection-sampling`: server crashes on the first sampled steps=0 round (`ValueError: Rejection sampling requires a target-vocab draft proposal distribution`) | 2026-12-20 | 0 |
| [#59845](https://github.com/sgl-project/sglang/issues/59845) | [Bug] Non-streaming /v1/messages forwards OpenAI error types (BadRequestError) instead of Anthropic error enum | 2026-12-20 | 0 |
| [#59766](https://github.com/sgl-project/sglang/issues/59766) | [Bug] BaseFormatDetector streaming re-parses the whole buffer per chunk: qwen, llama3, mistral and trinity take ~9 s for a 16 KB tool argument | 2026-12-19 | 0 |
| [#59681](https://github.com/sgl-project/sglang/issues/59681) | [Bug] Chat Completions web search cites the wrong page when a URL contains an apostrophe | 2026-12-19 | 0 |
| [#59668](https://github.com/sgl-project/sglang/issues/59668) | [Bug] server_traffic treats the sglext_ids SSE event name as JSON and fails warmup | 2026-12-19 | 0 |
| [#59511](https://github.com/sgl-project/sglang/issues/59511) | [Bug] Post-capture KV sizing reserves nothing for the sampler (`prewarm_sampling()` returns 0 bytes on main); a PD decode worker runs out of memory in `sampling_from_probs_torch` at 462 to 512 sampled rows | 2026-12-18 | 0 |
| [#59464](https://github.com/sgl-project/sglang/issues/59464) | [Bug] TransformersForSequenceClassification silently drops score/classifier weights and returns L2-normalized embeddings instead of classification logits | 2026-12-18 | 0 |
| [#59442](https://github.com/sgl-project/sglang/issues/59442) | [Bug] shortest-prefill-first starves long uncached prompts under sustained load (aging is off by default) | 2026-12-18 | 2 |
| [#59309](https://github.com/sgl-project/sglang/issues/59309) | [Bug] _patch_text_config does not propagate top-level tie_word_embeddings=False under transformers v5, causing Transformers backend (CausalMixin) to tie lm_head to embed_tokens | 2026-12-18 | 1 |
| [#59301](https://github.com/sgl-project/sglang/issues/59301) | [Bug] check_env omits the NVIDIA driver without CUDA_HOME and can hang or fail on nvidia-smi timeout | 2026-12-18 | 0 |
| [#59300](https://github.com/sgl-project/sglang/issues/59300) | [Bug] PD disaggregation: decode accepts KV from a prefill serving another revision of the same model | 2026-12-18 | 0 |
| [#59224](https://github.com/sgl-project/sglang/issues/59224) | [Bug] LoRA fails on text-only Qwen3.5 checkpoints (Qwen3_5ForCausalLM): get_hidden_dim not implemented for in_proj_qkvz | 2026-12-18 | 0 |
| [#59181](https://github.com/sgl-project/sglang/issues/59181) | [Bug] [Spec] MHA DFlashDraftKVRing is disabled under DP attention (--attn-dp-size > 1) | 2026-12-17 | 0 |
| [#59090](https://github.com/sgl-project/sglang/issues/59090) | [Bug] Qwen3CoderDetector: streaming JSON corruption & structural tag issues on zero-arg / non-strict tools | 2026-12-17 | 0 |
| [#59079](https://github.com/sgl-project/sglang/issues/59079) | [Bug] GigaChat3 tool-call parser drops calls or leaks raw markup into content | 2026-12-17 | 0 |
| [#59006](https://github.com/sgl-project/sglang/issues/59006) | [Bug] mamba selective_state_update raises AttributeError on default out=None and Mamba-2 dt_bias=None | 2026-12-17 | 1 |
| [#58957](https://github.com/sgl-project/sglang/issues/58957) | [Bug] Under `--schedule-policy fcfs` (default), a retracted request is re-queued at the back, behind every request that arrived after it | 2026-12-17 | 1 |
| [#58954](https://github.com/sgl-project/sglang/issues/58954) | [Bug] Decode aborts the older request with HTTP 500 "Out of memory even after retracting all other requests" while a parked chunked prefill holds the KV; default flags | 2026-12-17 | 2 |
| [#58952](https://github.com/sgl-project/sglang/issues/58952) | [Bug] An explicit `max_new_tokens` that fits the KV pool is still lowered by `page_size + 1` without notice (`finish_reason: length`) | 2026-12-17 | 0 |
| [#58951](https://github.com/sgl-project/sglang/issues/58951) | [Bug] An `ignore_eos` request at the largest `max_new_tokens` the server accepts is never scheduled on an idle server, and blocks the queue (regression from #56979) | 2026-12-17 | 1 |
| [#58834](https://github.com/sgl-project/sglang/issues/58834) | [Bug] PD decode reuses less of the KV cache after a window hole | 2026-12-16 | 3 |
| [#58771](https://github.com/sgl-project/sglang/issues/58771) | [Bug] [InferHunt] `PythonicDetector._find_matching_bracket` ignores string literals and escapes, truncating or stalling streaming tool calls with `[` or `]` inside string arguments | 2026-12-16 | 0 |
| [#58770](https://github.com/sgl-project/sglang/issues/58770) | [Bug] [InferHunt] `chat_parsing/response_parser._coerce` silently rounds >2^53 whole-number decimals (e.g. `9007199254740993.0` -> `9007199254740992`) for `integer` schemas | 2026-12-16 | 1 |
| [#58769](https://github.com/sgl-project/sglang/issues/58769) | [Bug] [InferHunt] `BaseFormatDetector.parse_streaming_increment` permanently wedges on zero-argument tool calls omitting `arguments`, dropping subsequent parallel calls | 2026-12-16 | 0 |
| [#58768](https://github.com/sgl-project/sglang/issues/58768) | [Bug] [InferHunt] `tool_server.trim_schema` raises `KeyError('type')` on optional nested Pydantic models (`anyOf` containing `$ref`), crashing MCP server startup | 2026-12-16 | 0 |
| [#58766](https://github.com/sgl-project/sglang/issues/58766) | [Bug] [InferHunt] `Req._check_str_based_finish` picks stop strings by config order rather than earliest position during multi-token speculative decoding steps | 2026-12-16 | 0 |
| [#58765](https://github.com/sgl-project/sglang/issues/58765) | [Bug] [InferHunt] `FanOutCommunicator.queueing_call` lets late replies from a cancelled call complete the next queued control-plane RPC with stale results | 2026-12-16 | 1 |
| [#58762](https://github.com/sgl-project/sglang/issues/58762) | [Bug] disaggregation: MLATokenToKVPoolFP4 registers 2x KV stride, omits kv_scale_buffer, and bypasses reject_untransferred_kv_scales (follow-up to #55381) | 2026-12-16 | 0 |
| [#58599](https://github.com/sgl-project/sglang/issues/58599) | [Bug] Retraction and eviction counters are missing from /metrics until the first event | 2026-12-16 | 3 |
| [#58576](https://github.com/sgl-project/sglang/issues/58576) | [Bug] [Spec] DFLASH --speculative-draft-window-size disables DFlashDraftKVRing and allocates a full target-sized draft KV pool | 2026-12-16 | 0 |
| [#58537](https://github.com/sgl-project/sglang/issues/58537) | [Bug] /v1/decisions and /v1/systemone refuse every Qwen4-35B-A3B request since #55683 | 2026-12-15 | 0 |
| [#58463](https://github.com/sgl-project/sglang/issues/58463) | [Bug] A completed stream can abort the next request that reuses its RID | 2026-12-15 | 0 |
| [#58450](https://github.com/sgl-project/sglang/issues/58450) | [Bug] UnifiedRadixCache.release_host_resources() destroys host pools without waiting for _fenced_write_acks | 2026-12-15 | 1 |
| [#58335](https://github.com/sgl-project/sglang/issues/58335) | [Bug] PP: scheduler watchdog kills the server when a later stage waits on upstream past the timeout | 2026-12-15 | 1 |
| [#58293](https://github.com/sgl-project/sglang/issues/58293) | [Bug] ShardedStateLoader silently half-loads tensors smaller than the target parameter (wrong TP layout / truncated shard) | 2026-12-15 | 0 |
| [#58255](https://github.com/sgl-project/sglang/issues/58255) | [Bug] Rust processor loses integer precision in tool JSON schemas before tool call parsing | 2026-12-15 | 0 |
| [#58229](https://github.com/sgl-project/sglang/issues/58229) | [Bug] Agentic trace replay reads prompt_tokens from a skipped leading turn | 2026-12-15 | 0 |
| [#58221](https://github.com/sgl-project/sglang/issues/58221) | [Bug] LoRA adapter weights keep adapter_model.safetensors memory-mapped after loading | 2026-12-15 | 1 |
| [#58194](https://github.com/sgl-project/sglang/issues/58194) | [Bug] Non-streaming request keeps the start of a stop string when the stop string spans the 50-token flush boundary | 2026-12-15 | 1 |
| [#58040](https://github.com/sgl-project/sglang/issues/58040) | [Bug] Cumulative streaming sampling masks and logprobs grow after their response frame is selected | 2026-12-14 | 0 |
| [#58035](https://github.com/sgl-project/sglang/issues/58035) | [Bug] P/D handshake accepts incompatible FP16/BF16 KV because both roles advertise auto | 2026-12-14 | 0 |
| [#57979](https://github.com/sgl-project/sglang/issues/57979) | [Bug] Radix Cache can return stale expert IDs for a recomputed prompt token | 2026-12-14 | 0 |
| [#57924](https://github.com/sgl-project/sglang/issues/57924) | [Bug] Pi0.5 requires access to the gated google/paligemma-3b-pt-224 tokenizer even when requests carry tokens | 2026-12-14 | 0 |
| [#57923](https://github.com/sgl-project/sglang/issues/57923) | [Bug] Pi0.5 bench_pi05_openpi.py --sglang-api python fails: config namespace 'parallel' not published | 2026-12-14 | 0 |
| [#57895](https://github.com/sgl-project/sglang/issues/57895) | [Bug] qwen4: a <tool_call> the model quotes as text (answer, written file) is returned as a real tool call | 2026-12-14 | 0 |
| [#57888](https://github.com/sgl-project/sglang/issues/57888) | [Bug] Packed precomputed image rows remain bundled after spatial merging | 2026-12-14 | 0 |
| [#57877](https://github.com/sgl-project/sglang/issues/57877) | [Bug] prefill_attention.py: signed int32 offset overflow in context_attention_fwd on interleaved QKV tensors (>= 2^31) | 2026-12-14 | 0 |
| [#57838](https://github.com/sgl-project/sglang/issues/57838) | [Bug] qwen4-exp: leftover FP8 ngram_embedding.weight_scale silently scales a BF16 PLE table | 2026-12-14 | 0 |
| [#57813](https://github.com/sgl-project/sglang/issues/57813) | [Bug] MistralDetector silently drops the second tool call in parallel [TOOL_CALLS] arrays during streaming | 2026-12-13 | 1 |
| [#57812](https://github.com/sgl-project/sglang/issues/57812) | [Bug] HermesDetector scales superlinearly O(n^2) during streaming (1.66s for an 8 KB tool argument) | 2026-12-13 | 0 |
| [#57740](https://github.com/sgl-project/sglang/issues/57740) | [Bug] speculative/dflash_candidates: duplicate candidate IDs on -inf rows, non-pow2 TP compile crash, ignored strides (132 memcheck OOB reads), gridDim.y > 65535 crash, and int32 overflow | 2026-12-13 | 0 |
| [#57730](https://github.com/sgl-project/sglang/issues/57730) | [Bug] dsv4_request_window_copy: aliased overlapping copy CTA data race, negative-slot OOB read/write, ignored commit strides, and missing validation | 2026-12-13 | 0 |
| [#57711](https://github.com/sgl-project/sglang/issues/57711) | EOL/unsupported dependency pins (found with eolaudit) | 2026-12-13 | 0 |
| [#57699](https://github.com/sgl-project/sglang/issues/57699) | [Bug] row_parallel_weight_loader silently drops rows beyond tp_size × shard size | 2026-12-13 | 3 |
| [#57683](https://github.com/sgl-project/sglang/issues/57683) | [Bug] transformers: sglang_flash_attention_forward returns flattened 2D tensor without head dimension | 2026-12-13 | 0 |
| [#57661](https://github.com/sgl-project/sglang/issues/57661) | [Bug] interns1 tool parser misses every Intern-S1 tool call: start markers have no space | 2026-12-13 | 0 |
| [#57657](https://github.com/sgl-project/sglang/issues/57657) | [Bug] minimax-m3 tool parser streams an empty array parameter as {} instead of [] | 2026-12-13 | 0 |
| [#57656](https://github.com/sgl-project/sglang/issues/57656) | [Bug] Apertus-2509 tool calls are lost: <\|tools_suffix\|> is an EOS token and gets trimmed | 2026-12-13 | 0 |
| [#57645](https://github.com/sgl-project/sglang/issues/57645) | [Bug] `--lora-drain-wait-threshold` with `--pp-size > 1`: pipeline stages make different drain decisions and the server exits with a shape error | 2026-12-13 | 0 |
| [#57644](https://github.com/sgl-project/sglang/issues/57644) | [Bug] Native sessions with `--dp-size > 1`: streaming-session turns are answered from partial history, non-streaming follow-ups fail with "Invalid request session id" | 2026-12-13 | 1 |
| [#57643](https://github.com/sgl-project/sglang/issues/57643) | [Bug] `min_tokens` / `min_new_tokens` combined with structured output fails with HTTP 500 once the grammar completes early | 2026-12-13 | 1 |
| [#57641](https://github.com/sgl-project/sglang/issues/57641) | [Bug] `--enable-lora-overlap-loading`: a `--pp-size 2` server exits and a `--tp-size 2` server hangs | 2026-12-13 | 2 |
| [#57615](https://github.com/sgl-project/sglang/issues/57615) | [Bug] [InferHunt] Automatic parser detection fails on dictionary-valued Hugging Face chat templates | 2026-12-13 | 0 |
| [#57614](https://github.com/sgl-project/sglang/issues/57614) | [Bug] [InferHunt] ResponseParser prematurely commits shorter overlapping delimiters across streaming chunks | 2026-12-13 | 1 |
| [#57613](https://github.com/sgl-project/sglang/issues/57613) | [Bug] [InferHunt] MiniMax M3 streaming converts JSON null to a string for nullable string parameters | 2026-12-13 | 0 |
| [#57611](https://github.com/sgl-project/sglang/issues/57611) | [Bug] [InferHunt] Cohere Command 4 non-streaming parser silently drops subsequent action blocks | 2026-12-13 | 1 |
| [#57610](https://github.com/sgl-project/sglang/issues/57610) | [Bug] [InferHunt] MiniMax M3 streaming parser corrupts nested tool arguments with repeated tag names | 2026-12-13 | 0 |
| [#57609](https://github.com/sgl-project/sglang/issues/57609) | [Bug] [InferHunt] Harmony streaming emits analysis-channel tool arguments as reasoning before the call terminator | 2026-12-13 | 0 |
| [#57607](https://github.com/sgl-project/sglang/issues/57607) | [Bug] [InferHunt] MinimaxM2Detector converts non-null tool arguments to null for nullable schemas | 2026-12-13 | 0 |
| [#57606](https://github.com/sgl-project/sglang/issues/57606) | [Bug] [InferHunt] Harmony parser drops tool calls when JSON arguments contain an unmatched literal `<\|` | 2026-12-13 | 0 |
| [#57563](https://github.com/sgl-project/sglang/issues/57563) | [Bug] mamba: no_buffer + --strip-thinking-cache donates post-generation recurrent state under truncated prompt key | 2026-12-12 | 0 |
| [#57538](https://github.com/sgl-project/sglang/issues/57538) | [Bug] Rust OpenAI path ignores stream_options.include_usage=false when --stream-response-default-include-usage is on | 2026-12-12 | 0 |
| [#57444](https://github.com/sgl-project/sglang/issues/57444) | [Bug] A duplicate tensor across shards is resolved silently, and the copy that wins is not the one in weight_map | 2026-12-12 | 3 |
| [#57441](https://github.com/sgl-project/sglang/issues/57441) | [Bug] --json-model-override-args with a nested sub-config crashes boot on checkpoints that lack that sub-config (standalone DFlash/EAGLE draft + text_config) | 2026-12-12 | 0 |
| [#57360](https://github.com/sgl-project/sglang/issues/57360) | [Bug] $ref-typed tool parameters are returned as JSON strings by qwen3_coder and granite detectors | 2026-12-11 | 0 |
| [#57356](https://github.com/sgl-project/sglang/issues/57356) | [Bug] MistralDetector drops every tool call from tekken models that emit "[TOOL_CALLS][" with no space | 2026-12-11 | 0 |
| [#57308](https://github.com/sgl-project/sglang/issues/57308) | [Bug] qwen_vl: literal <\|vision_start\|><\|image_pad\|><\|vision_end\|> in message text is counted as an image placeholder | 2026-12-11 | 1 |
| [#57286](https://github.com/sgl-project/sglang/issues/57286) | [Bug] Qwen4-Exp PLE short_conv/ngram side-state pools are allocated but never priced into the per-request Mamba budget | 2026-12-11 | 0 |
| [#57233](https://github.com/sgl-project/sglang/issues/57233) | [Bug] [InferHunt] DeepSeekV32/V41Detector detect_and_parse silently drops valid tool call when argument contains literal closing DSML block tag | 2026-12-11 | 0 |
| [#57232](https://github.com/sgl-project/sglang/issues/57232) | [Bug] [InferHunt] MuseGlimmerDetector silently drops leading prose in non-streaming when unframed text starts with to=... and contains <\|message\|> | 2026-12-11 | 0 |
| [#57231](https://github.com/sgl-project/sglang/issues/57231) | [Bug] [InferHunt] Qwen4Detector prematurely closes tool call on mid-line </function>\\n</tool_call> inside parameter value | 2026-12-11 | 0 |
| [#57212](https://github.com/sgl-project/sglang/issues/57212) | [Bug] Decode requests can block later requests after a KV transfer stalls | 2026-12-11 | 0 |
| [#57111](https://github.com/sgl-project/sglang/issues/57111) | [Bug] --mamba-radix-cache-strategy no_buffer with --decode-context-parallel-size 2 crashes every scheduler after start-up (MambaComponent asserts page_size=1, gets the DCP-widened 2) | 2026-12-10 | 0 |
| [#57079](https://github.com/sgl-project/sglang/issues/57079) | [Bug] base64 logprob, sampling-mask and routed-experts fields are host-endian, garbled on big-endian hosts | 2026-12-10 | 0 |
| [#57059](https://github.com/sgl-project/sglang/issues/57059) | [Bug] Scheduler dies with AssertionError in add_input_logprob_return_values (len(input_token_logprobs_val) != relevant_tokens_len) when an echo+logprobs completion runs in a busy chunked-prefill batch (Qwen3.5-4B) | 2026-12-10 | 9 |
| [#57015](https://github.com/sgl-project/sglang/issues/57015) | [Bug] state_capturer: BaseTopkCapturer and TopkCaptureOutput crash when host_cache or device_cache is disabled | 2026-12-10 | 2 |
| [#56990](https://github.com/sgl-project/sglang/issues/56990) | [Bug] DSpark: a prefill that fits in free request slots can wait for the decode batch to drain | 2026-12-10 | 0 |
| [#56988](https://github.com/sgl-project/sglang/issues/56988) | [Bug] dp: Server stops dispatching after a DP rank fails with --load-balance-method total_requests/total_tokens | 2026-12-10 | 0 |
| [#56940](https://github.com/sgl-project/sglang/issues/56940) | [Bug] /v1/responses streaming returns an extra whitespace-only assistant message before tool calls | 2026-12-10 | 1 |
| [#56820](https://github.com/sgl-project/sglang/issues/56820) | [Bug] --prefill-decode-interval-min-bs checked per-rank under DP attention causes cluster-wide ITL collapse | 2026-12-09 | 1 |
| [#56819](https://github.com/sgl-project/sglang/issues/56819) | [Bug] PrefillDelayer legacy mode delays peer DP ranks and local tail budget during mandatory mid-chunk extend passes | 2026-12-09 | 0 |
| [#56747](https://github.com/sgl-project/sglang/issues/56747) | [Bug] Qwen3.6-35B-A3B, TP4 + `--ep-size 4` + `--enable-torch-compile`: greedy answers turn to garbage after the first token whenever decode runs at batch size 1 | 2026-12-09 | 2 |
| [#56700](https://github.com/sgl-project/sglang/issues/56700) | [Bug] nightly-cu134 does not get published for 6 days, as ARM build job fails | 2026-12-09 | 1 |
| [#56645](https://github.com/sgl-project/sglang/issues/56645) | [Bug] Continuing Mamba chunked prefills lose page alignment under tight KV budgets, misaligning radix state checkpoints | 2026-12-09 | 1 |
| [#56642](https://github.com/sgl-project/sglang/issues/56642) | [Bug] One TP rank silently slows a whole DSA server ~20x for hours: the MQA-logits budget ignores the PyTorch allocator cache | 2026-12-09 | 2 |
| [#56586](https://github.com/sgl-project/sglang/issues/56586) | [Bug] Mixtral: MixtralAttention ignores config.head_dim | 2026-12-09 | 0 |
| [#56575](https://github.com/sgl-project/sglang/issues/56575) | [Bug] HiCache storage keys omit the model revision, so a server loads KV pages computed by a different checkpoint of the same model | 2026-12-09 | 0 |
| [#56528](https://github.com/sgl-project/sglang/issues/56528) | [Bug] PD accepts a decode with a different --mamba-ssm-dtype of the same width | 2026-12-09 | 1 |
| [#56527](https://github.com/sgl-project/sglang/issues/56527) | [Bug] Unified-memory PD with a different decode attention TP reports success without writing KV | 2026-12-09 | 4 |
| [#56396](https://github.com/sgl-project/sglang/issues/56396) | [Bug] linker: prefetch mode evicts read-back KV before its request is scheduled | 2026-12-08 | 3 |
| [#56363](https://github.com/sgl-project/sglang/issues/56363) | [Bug] _fix_v5_tokenizer_components overwrites explicit normalizer kwargs (e.g. do_lower_case=True) | 2026-12-08 | 1 |
| [#56330](https://github.com/sgl-project/sglang/issues/56330) | [Bug] qwen4: Qwen4ReasoningDetector ends reasoning at a spelled </think>; Qwen4 spells it with ordinary tokens, so token-id matching fixes it | 2026-12-08 | 1 |
| [#56261](https://github.com/sgl-project/sglang/issues/56261) | [Bug] `lilicorr_topk_lse`: `-3e38` fill and unguarded `-inf` reductions produce `NaN` LSE, duplicate top-k IDs, and out-of-vocab IDs (`>= V`) | 2026-12-08 | 0 |
| [#56197](https://github.com/sgl-project/sglang/issues/56197) | [Bug] fp4_mx_block16 KV cache loses exact recall at 32k context | 2026-12-08 | 4 |
| [#56049](https://github.com/sgl-project/sglang/issues/56049) | [Bug] qsa: Qwen4 streaming session hits the `prefix_lens % ratio == 0` device-side assert and the server exits | 2026-12-07 | 0 |
| [#56048](https://github.com/sgl-project/sglang/issues/56048) | [Bug] --offload-group-size (OffloaderV2) fails with TypeError for models without a submodule_accessor, e.g. Qwen2 | 2026-12-07 | 0 |
| [#55941](https://github.com/sgl-project/sglang/issues/55941) | [Bug] LFM2 non-streaming tool-call parsing drops text between and after tool calls | 2026-12-07 | 0 |
| [#55882](https://github.com/sgl-project/sglang/issues/55882) | [Bug] Model loads successfully when the checkpoint is missing tensors | 2026-12-07 | 4 |
| [#55833](https://github.com/sgl-project/sglang/issues/55833) | [Bug] minimax-m3 tool parser returns the whole tool call as text when the model misnames a closing tag | 2026-12-06 | 1 |
| [#55813](https://github.com/sgl-project/sglang/issues/55813) | [Bug] QSA block selection is not run-to-run deterministic: JIT fast_topk returns indices in atomic order and breaks k-th ties by arrival | 2026-12-06 | 1 |
| [#55810](https://github.com/sgl-project/sglang/issues/55810) | [Bug] `release_memory_occupation` / `resume_memory_occupation` only stashes `tp_worker` static buffers, leaving `draft_worker` buffers zeroed | 2026-12-06 | 2 |
| [#55772](https://github.com/sgl-project/sglang/issues/55772) | [Bug] Qwen4 (qwen4_exp): QSA prefix_lens % 4 == 0 assert triggered under ForwardMode.MIXED (--enable-mixed-chunk) | 2026-12-06 | 0 |
| [#55761](https://github.com/sgl-project/sglang/issues/55761) | [Bug] Audio parts sent to a multimodal model without audio input are silently dropped (HTTP 200, no audio features) | 2026-12-06 | 4 |
| [#55739](https://github.com/sgl-project/sglang/issues/55739) | [Bug] Qwen4 (`qwen4` branch): `--kv-cache-dtype nvfp4` crashes at startup with `KeyError: 'float4_e2m1fn_x2'` instead of an argument error | 2026-12-06 | 1 |
| [#55707](https://github.com/sgl-project/sglang/issues/55707) | [Bug] tool_choice="required" drops legacy "definitions", so tools using "#/definitions/..." refs fail grammar compilation | 2026-12-06 | 3 |
| [#55609](https://github.com/sgl-project/sglang/issues/55609) | [Bug] dsv41: Engram host-table page-cache drop takes 5-19 min when several ranks start on one node | 2026-12-05 | 0 |
| [#55493](https://github.com/sgl-project/sglang/issues/55493) | [Bug] Qwen3 parses literal thinking tags when thinking is explicitly disabled | 2026-12-05 | 1 |
| [#55490](https://github.com/sgl-project/sglang/issues/55490) | [Bug] Qwen4: every image-bearing request logs the decode+retokenize fallback — Qwen4VLProcessor has no _get_num_multimodal_tokens | 2026-12-05 | 4 |
| [#55479](https://github.com/sgl-project/sglang/issues/55479) | [Bug] Qwen3-MoE loader silently skips fused-expert checkpoints (transformers 5 layout) and runs with uninitialised experts | 2026-12-05 | 1 |
| [#55413](https://github.com/sgl-project/sglang/issues/55413) | [Bug] Leaving RadixCache and chunked prefill enabled by default causes severe distortion on bidirectional encoder and CLIP models | 2026-12-04 | 0 |
| [#55360](https://github.com/sgl-project/sglang/issues/55360) | [Bug] quantization/gguf: missing weight-type and byte-length validation in GGUFLinearMethod, GGUFMoEMethod, and dequantize_gguf_weight | 2026-12-04 | 2 |
| [#55267](https://github.com/sgl-project/sglang/issues/55267) | [Bug] Multimodal preprocessing blocks TokenizerManager event loop when mm_processor_worker_num=1 | 2026-12-04 | 0 |
| [#55262](https://github.com/sgl-project/sglang/issues/55262) | [Bug] metrics: token_usage on hybrid SSM models tracks the Mamba pool, but its description does not say so | 2026-12-04 | 0 |
| [#55113](https://github.com/sgl-project/sglang/issues/55113) | [Bug] minimax-m3 tool parser: Optional[int] arguments come back as strings, and non-streaming strips trailing newlines from string values | 2026-12-03 | 0 |
| [#54972](https://github.com/sgl-project/sglang/issues/54972) | [Bug] DeepSeek-V4 HiSparse rejects valid decode page allocations when C4 is full | 2026-12-03 | 0 |
| [#54926](https://github.com/sgl-project/sglang/issues/54926) | [Bug] Streaming with stop_regex emits part of the stop sequence before the match completes | 2026-12-03 | 0 |
| [#54900](https://github.com/sgl-project/sglang/issues/54900) | [Bug] Xing4_0 drops JSON tool calls when argument text contains <param_key> | 2026-12-03 | 0 |
| [#54818](https://github.com/sgl-project/sglang/issues/54818) | [Bug] float16 hybrid (mamba/GDN) models crash at the first prefill: conv-state pool is always bfloat16 | 2026-12-02 | 0 |
| [#54801](https://github.com/sgl-project/sglang/issues/54801) | [Bug] Pi0.5 LIBERO: server runs chunk_size 50 from lerobot/pi05_libero_base, openpi's pi05_libero uses action_horizon 10 | 2026-12-02 | 0 |
| [#54781](https://github.com/sgl-project/sglang/issues/54781) | [Bug] /v1/responses preprocessing errors end with a literal "None" | 2026-12-02 | 0 |
| [#54778](https://github.com/sgl-project/sglang/issues/54778) | [Bug] gpt-oss reasoning parser ignores stream_reasoning=False | 2026-12-02 | 0 |
| [#54775](https://github.com/sgl-project/sglang/issues/54775) | [Bug] /separate_reasoning returns 500 for an unknown reasoning_parser | 2026-12-02 | 0 |
| [#54753](https://github.com/sgl-project/sglang/issues/54753) | [Bug] Kimi-K3.1-Pro: `reasoning_effort="medium"` returns HTTP 500 (encoder AssertionError) | 2026-12-02 | 0 |
| [#54740](https://github.com/sgl-project/sglang/issues/54740) | [Bug] DeepSeek-V4/V4.1: `chat_template_kwargs.enable_thinking` / `thinking_mode` are ignored | 2026-12-02 | 0 |
| [#54723](https://github.com/sgl-project/sglang/issues/54723) | [Bug] PyTorch top-p cutoff drops/keeps boundary tokens inconsistently with preceding CDF (sampler.py / uno_utils.py) | 2026-12-02 | 0 |
| [#54694](https://github.com/sgl-project/sglang/issues/54694) | [Bug] Kimi-K3 strict tool calls: string arguments with minLength/maxLength can contain <\|close\|>, so the <\|close\|>tools<\|sep\|> stop truncates the call | 2026-12-02 | 2 |
| [#54626](https://github.com/sgl-project/sglang/issues/54626) | [Bug] With --allow-auto-truncate, an over-long multi-item /v1/score request crashes the server | 2026-12-02 | 1 |
| [#54519](https://github.com/sgl-project/sglang/issues/54519) | [Bug] GDN ReplaySSM can omit accepted recurrent updates when adaptive verify widens | 2026-12-01 | 0 |
| [#54358](https://github.com/sgl-project/sglang/issues/54358) | [Bug] gemma4 reasoning parser: with `enable_thinking: true`, a reply that never opens `<\|channel>` is returned whole as `reasoning_content` (empty `content`, tool call not parsed) | 2026-12-01 | 2 |
| [#54161](https://github.com/sgl-project/sglang/issues/54161) | [Bug] Device memory outside the KV/mamba pool grows monotonically on a hybrid Mamba/GDN embedding server (v0.5.23); only a restart reclaims it | 2026-11-30 | 4 |
| [#54114](https://github.com/sgl-project/sglang/issues/54114) | [Bug] Kimi-K3: images in tool results are bound to the wrong tool call when results arrive out of call order | 2026-11-30 | 2 |
| [#54085](https://github.com/sgl-project/sglang/issues/54085) | [Bug] HiSparse + DeepSeek-V4 produces wrong results and illegal memory access in sparse prefill | 2026-11-30 | 0 |
| [#54042](https://github.com/sgl-project/sglang/issues/54042) | [Bug] `Pi05SegmentSchedulerMixin._get_next_pi05_segment_batch` crashes with `TypeError` on DP replicas >= 1 (`rank == 0` checks global rank instead of `tp_group.ranks[0]`) | 2026-11-30 | 1 |
| [#53934](https://github.com/sgl-project/sglang/issues/53934) | [Bug] --enable-return-routed-experts on ERNIE-4.5-VL: startup crash (config has `moe_k`, not `num_experts_per_tok`) and misplaced rows for mixed text/image batches | 2026-11-29 | 3 |
| [#53918](https://github.com/sgl-project/sglang/issues/53918) | [Bug] Native multimodal /generate batch occasionally returns another image’s description under the correct request ID | 2026-11-29 | 2 |
| [#53767](https://github.com/sgl-project/sglang/issues/53767) | [Bug] Hopper tiny BF16 GEMV accepts contiguous views with misaligned data pointers | 2026-11-28 | 1 |
| [#53766](https://github.com/sgl-project/sglang/issues/53766) | [Bug] With --completion-template, /v1/completions requests without suffix get the literal text "None" inserted into the prompt | 2026-11-28 | 4 |
| [#53741](https://github.com/sgl-project/sglang/issues/53741) | [Bug] Gemma 4 Unified fails the pipeline-parallel capability check | 2026-11-28 | 1 |
| [#53568](https://github.com/sgl-project/sglang/issues/53568) | [Bug] two servers on one host with attention DP: derived TCP port blocks overlap, second server dies with ZMQError Address already in use | 2026-11-27 | 0 |
| [#53567](https://github.com/sgl-project/sglang/issues/53567) | [Bug] attention DP + speculative decoding: a DP rank with zero local tokens enters _forward_prefill_batch and crashes | 2026-11-27 | 0 |
| [#53352](https://github.com/sgl-project/sglang/issues/53352) | [Bug] SIGQUIT handler logs from signal context; `RuntimeError: reentrant call inside <_io.BufferedWriter name='<stderr>'>` hides the child's real error | 2026-11-26 | 0 |
| [#53319](https://github.com/sgl-project/sglang/issues/53319) | [Bug] Qwen3 embedding pooling indexes global token positions in a sequence-parallel shard | 2026-11-26 | 0 |
| [#53309](https://github.com/sgl-project/sglang/issues/53309) | [Bug] TP startup hangs when same-host Pods share /dev/shm | 2026-11-26 | 3 |
| [#53154](https://github.com/sgl-project/sglang/issues/53154) | [Bug] Gumbel watermark initialization overflows int32 on multimodal padding IDs | 2026-11-25 | 2 |
| [#52995](https://github.com/sgl-project/sglang/issues/52995) | [Bug] Out-of-vocab or negative token ids in custom_logit_processor / token_ids_logprobs crash the engine or silently mis-ban tokens | 2026-11-25 | 1 |
| [#52808](https://github.com/sgl-project/sglang/issues/52808) | [Bug] MegaMoE compares DP-group token counts against per-rank cap under attention DP + SP-MoE | 2026-11-24 | 0 |
| [#52664](https://github.com/sgl-project/sglang/issues/52664) | [Bug] cache_aware prefix tree ignores cache_salt | 2026-11-23 | 0 |
| [#52612](https://github.com/sgl-project/sglang/issues/52612) | [Bug] Kimi-K3: a marker quoted in the answer cuts it short or is dropped with --reasoning-parser kimi_k3 | 2026-11-23 | 2 |
| [#52501](https://github.com/sgl-project/sglang/issues/52501) | [Bug] DeepSeek-V4.1 MegaMoE BCG tail capture calls full_like on absent DP counts | 2026-11-23 | 0 |
| [#52489](https://github.com/sgl-project/sglang/issues/52489) | [Bug] multimodal_gen: AttributeError: 'DiffusersTI2VPipelineConfig' object has no attribute 'distilled_sigmas' when serving Cosmos3-Edge with --backend diffusers | 2026-11-23 | 0 |
| [#52483](https://github.com/sgl-project/sglang/issues/52483) | [Bug] --max-running-requests 0 or negative is silently clamped to 1 | 2026-11-23 | 3 |
| [#52481](https://github.com/sgl-project/sglang/issues/52481) | [Bug] Negative --priority-scheduling-preemption-threshold livelocks same-priority requests | 2026-11-23 | 0 |
| [#52456](https://github.com/sgl-project/sglang/issues/52456) | [Bug] Humming does not apply checkpoint exclusions to fused layers | 2026-11-23 | 0 |
| [#52423](https://github.com/sgl-project/sglang/issues/52423) | [Bug] radix_eviction_policy=priority ignores --schedule-low-priority-values-first, evicting highest-priority prefixes first | 2026-11-23 | 4 |
| [#52408](https://github.com/sgl-project/sglang/issues/52408) | [Fix] sse: Drop the complete remainder of oversized physical lines | 2026-11-22 | 0 |
| [#52345](https://github.com/sgl-project/sglang/issues/52345) | [Bug] Unbounded `instances` list in `POST /vertex_generate` causes ZMQ REQ socket / file-descriptor exhaustion (`Too many open files`) and service degradation | 2026-11-22 | 3 |
| [#52091](https://github.com/sgl-project/sglang/issues/52091) | SGLang: /get_weights_by_name materializes the full weight tensor before truncation, enabling memory exhaustion from a single request | 2026-11-21 | 0 |
| [#52090](https://github.com/sgl-project/sglang/issues/52090) | SGLang: /parse_function_call triggers catastrophic regex backtracking in tool call detectors, blocking the event loop from a single request | 2026-11-21 | 5 |
| [#52041](https://github.com/sgl-project/sglang/issues/52041) | SGLang: stop_regex passes validation but a 24-byte pattern causes MemoryError that escapes the safety net and kills the scheduler | 2026-11-21 | 2 |
| [#52040](https://github.com/sgl-project/sglang/issues/52040) | SGLang: multimodal chunking parameters have no upper bound, enabling CPU and memory exhaustion from a single request | 2026-11-21 | 0 |
| [#52031](https://github.com/sgl-project/sglang/issues/52031) | [Bug] update_weights_from_disk: the rollback after a failed load reloads the new checkpoint, not the original | 2026-11-21 | 0 |
| [#51902](https://github.com/sgl-project/sglang/issues/51902) | [Bug] Hybrid models: no fork-point Mamba checkpoint when the fork lies in a prefill chunk that starts off the 64-token grid, so later siblings restore 0 | 2026-11-20 | 1 |
| [#51837](https://github.com/sgl-project/sglang/issues/51837) | SGLang: multimodal requests accept unvalidated local file paths, enabling server-side arbitrary file reads | 2026-11-20 | 0 |
| [#51836](https://github.com/sgl-project/sglang/issues/51836) | SGLang: /slow_down accepts an unbounded sleep value without authentication, stalling every subsequent inference | 2026-11-20 | 0 |
| [#51835](https://github.com/sgl-project/sglang/issues/51835) | SGLang: max_new_tokens and n have no server-side upper bounds, so one request can monopolize the scheduler | 2026-11-20 | 3 |
| [#51834](https://github.com/sgl-project/sglang/issues/51834) | SGLang: stop_regex is evaluated on the scheduler thread, so a crafted regex blocks all decoding for minutes | 2026-11-20 | 2 |
| [#51833](https://github.com/sgl-project/sglang/issues/51833) | SGLang: structured output parameters are compiled without length or complexity limits, enabling denial of service | 2026-11-20 | 0 |
| [#51832](https://github.com/sgl-project/sglang/issues/51832) | SGLang: /configure_logging dump folder is not validated, enabling arbitrary-path file writes | 2026-11-20 | 1 |
| [#51827](https://github.com/sgl-project/sglang/issues/51827) | [Bug] GLM-5.3-Flash PD decode with MTP and attention TP > 1 fails the PD warmup: `assert seq_lens.shape[0] >= batch` in the DSA kpool indexer | 2026-11-20 | 0 |
| [#51699](https://github.com/sgl-project/sglang/issues/51699) | [Bug] Sleep mode does not restore plain tensor attributes: only parameters and buffers survive release/resume | 2026-11-20 | 0 |
| [#51430](https://github.com/sgl-project/sglang/issues/51430) | [Bug] Chunked weight updates can lose cross-tensor loader state and commit partial updates | 2026-11-19 | 3 |
| [#51308](https://github.com/sgl-project/sglang/issues/51308) | [Bug] detokenizer: a token-id prompt that ends mid-character drops generated characters with byte-fallback tokenizers (Gemma-4) | 2026-11-18 | 0 |
| [#51275](https://github.com/sgl-project/sglang/issues/51275) | [Bug] dsv41: Candidate graph variants can differ across attention-DP ranks (decode and DSpark verify) | 2026-11-18 | 3 |
| [#51223](https://github.com/sgl-project/sglang/issues/51223) | [Bug] /v1/responses subtracts 2 from max_output_tokens and rejects max_output_tokens=1 | 2026-11-18 | 2 |
| [#51218](https://github.com/sgl-project/sglang/issues/51218) | [Bug] Legacy HTTP P/D router truncates SSE when a tool argument contains data: [DONE] | 2026-11-18 | 1 |
| [#51108](https://github.com/sgl-project/sglang/issues/51108) | [Bug] `mamba_chunk_scan_combined` varlen: a non-finite value in one sequence makes the other sequences in the same chunk NaN | 2026-11-18 | 1 |
| [#51107](https://github.com/sgl-project/sglang/issues/51107) | [Bug] PP speculative decoding: Mamba2, LFM2 and fused Qwen4 short-conv verify write intermediate states to batch rows, but the commit reads `req_pool_indices` rows | 2026-11-18 | 0 |
| [#51102](https://github.com/sgl-project/sglang/issues/51102) | [Bug] `sigmoid_gate_topk_renorm`: routing weights are NaN when all selected sigmoid scores underflow | 2026-11-18 | 1 |
| [#51100](https://github.com/sgl-project/sglang/issues/51100) | [Bug] `--lora-use-virtual-experts`: MoE LoRA fails with "arange's range must be a power of 2" for max LoRA rank 12, 24, 40 or 48 | 2026-11-17 | 0 |
| [#51097](https://github.com/sgl-project/sglang/issues/51097) | [Bug] `launch_reshape_and_cache_flash`: `k_scale` and `v_scale` do not work independently | 2026-11-17 | 3 |
| [#51095](https://github.com/sgl-project/sglang/issues/51095) | [Bug] `decode_attention_fwd`: MHA decode returns NaN in fp16 when one q*k product exceeds 65504 | 2026-11-17 | 2 |
| [#51036](https://github.com/sgl-project/sglang/issues/51036) | [Bug] openai: /v1/tokenize returns 500 with --skip-tokenizer-init | 2026-11-17 | 0 |
| [#51009](https://github.com/sgl-project/sglang/issues/51009) | [Bug] Qwen3.8-Flash-Next QSA: a verify window crossing a 4-token group overwrites the pending index-key ring (MTP 1-3 affected) | 2026-11-17 | 1 |
| [#50989](https://github.com/sgl-project/sglang/issues/50989) | [Bug] Dockerfile Pillow upgrade allows 13.x despite sglang requiring pillow<13 | 2026-11-17 | 3 |
| [#50945](https://github.com/sgl-project/sglang/issues/50945) | [Bug] GLM streaming parsing corrupts string argument boundaries | 2026-11-17 | 0 |
| [#50915](https://github.com/sgl-project/sglang/issues/50915) | [Bug] macOS: --device cpu fails with RuntimeError running 'lscpu' (get_cpu_ids_by_node) | 2026-11-17 | 9 |
| [#50905](https://github.com/sgl-project/sglang/issues/50905) | [Bug] deps: watchfiles and zstandard missing from non-default pyprojects (other/npu/xpu, watchfiles also cpu) | 2026-11-17 | 0 |
| [#50879](https://github.com/sgl-project/sglang/issues/50879) | [Bug] /generate rejects "return_hidden_states": "last" since 0.5.22 (0.5.21 accepted it) | 2026-11-17 | 1 |
| [#50873](https://github.com/sgl-project/sglang/issues/50873) | [Bug] Hybrid models: concurrent requests sharing a prefix lose most prefix-cache reuse at --hybrid-cache-checkpoints-level 2 | 2026-11-17 | 0 |
| [#50834](https://github.com/sgl-project/sglang/issues/50834) | [Bug] --enable-return-routed-experts crashes on Gemma 4 (capturer reads only num_experts_per_tok) | 2026-11-16 | 2 |
| [#50833](https://github.com/sgl-project/sglang/issues/50833) | [Bug] Laguna and Step-3.5 load_weights require every expert tensor in one call, so bucketed weight updates fail | 2026-11-16 | 0 |
| [#50737](https://github.com/sgl-project/sglang/issues/50737) | [Bug] Graceful shutdown: a request that arrives after the SIGTERM drain sent ShutdownReq is never answered, and the server does not exit until that client disconnects | 2026-11-16 | 0 |
| [#50735](https://github.com/sgl-project/sglang/issues/50735) | [Bug] Streaming output leaks the head of a stop string when the next character is split across tokens | 2026-11-16 | 0 |
| [#50644](https://github.com/sgl-project/sglang/issues/50644) | [Bug] Stale Tokens Corrupt LongCat N-Gram Embeddings on Slot Reuse | 2026-11-15 | 0 |
| [#50566](https://github.com/sgl-project/sglang/issues/50566) | [Bug][Humming backend] Tree K-partial reduction reports divergent barriers under synccheck | 2026-11-15 | 0 |
| [#50521](https://github.com/sgl-project/sglang/issues/50521) | [Bug][Humming] FP16 Stream-K GEMM produces NaNs for an exact-zero result | 2026-11-14 | 2 |
| [#50516](https://github.com/sgl-project/sglang/issues/50516) | [Bug] Forward the upstream Retry-After header in OpenAI gateway responses | 2026-11-14 | 2 |
| [#50424](https://github.com/sgl-project/sglang/issues/50424) | [Bug] Native serving benchmark counts a context-length stream error as a successful request | 2026-11-14 | 0 |
| [#50422](https://github.com/sgl-project/sglang/issues/50422) | [Bug] Spark2.5 rounds large integer tool arguments | 2026-11-14 | 1 |
| [#50416](https://github.com/sgl-project/sglang/issues/50416) | [Bug] Muse Spark: the hook's `SGLANG_OPT_UNIFIED_CACHE_FREE_OUT_OF_WINDOW_SLOTS=False` default collapses the prefix cache when SWA memory is tight | 2026-11-14 | 0 |
| [#50395](https://github.com/sgl-project/sglang/issues/50395) | [Bug] NGRAM speculative decoding is not deterministic with --enable-deterministic-inference | 2026-11-13 | 6 |
| [#50377](https://github.com/sgl-project/sglang/issues/50377) | [Bug]  qwen3_coder / granite_toolcall_parser: NaN/Infinity in array and object parameters give non-JSON arguments, and a set literal raises in streaming | 2026-11-13 | 1 |
| [#50351](https://github.com/sgl-project/sglang/issues/50351) | [Bug] Download cache paths ignore TMPDIR | 2026-11-13 | 1 |
| [#50221](https://github.com/sgl-project/sglang/issues/50221) | [Bug] one_batch crashes with --enable-dp-attention: int object has no attribute startswith | 2026-11-13 | 0 |
| [#50206](https://github.com/sgl-project/sglang/issues/50206) | [Bug] loader: Target GDS option leaks into a different draft loader | 2026-11-13 | 0 |
| [#50139](https://github.com/sgl-project/sglang/issues/50139) | [Bug] Session turn on a hybrid (Mamba/GDN) model keeps its state slot after admission is refused and later runs on it without a reset | 2026-11-12 | 0 |
| [#50138](https://github.com/sgl-project/sglang/issues/50138) | [Bug] --enable-deterministic-inference: Mamba-1 logprobs of a request depend on whether it is decoded alone or in a batch | 2026-11-12 | 0 |
| [#50132](https://github.com/sgl-project/sglang/issues/50132) | [Bug] router: non-idempotent POSTs are replayed after connection close even when the worker may have consumed them | 2026-11-12 | 1 |
| [#50030](https://github.com/sgl-project/sglang/issues/50030) | [Bug] --enable-hisparse fails at start-up for GLM-5.3-Flash: 'HybridLinearKVPool' object has no attribute 'register_mapping' | 2026-11-12 | 2 |
| [#49903](https://github.com/sgl-project/sglang/issues/49903) | [Bug] Cross-Client Token Leak in Multi-Tokenizer Mode via Duplicate rid State Merging | 2026-11-11 | 5 |
| [#49901](https://github.com/sgl-project/sglang/issues/49901) | [Bug] Cross-Tenant MCP Session Reuse via Incomplete Connection Pool Keys | 2026-11-11 | 2 |
| [#49626](https://github.com/sgl-project/sglang/issues/49626) | [Bug] Cross-Tenant Oracle Leak via NGRAM Speculative Decoding Metrics in SGLang | 2026-11-10 | 0 |
| [#49624](https://github.com/sgl-project/sglang/issues/49624) | [Bug] SGLang FlexKV Exposes Tenant and LoRA KV Cache Across Namespaces | 2026-11-10 | 1 |
| [#49550](https://github.com/sgl-project/sglang/issues/49550) | [Bug] /v1/responses: late system/developer messages are moved to the top of the prompt, so the prefix cache misses every turn | 2026-11-10 | 0 |
| [#49494](https://github.com/sgl-project/sglang/issues/49494) | [Bug] scheduler_0 crashes with exit code -3 (SIGQUIT) during normal decode operation — no Python exception logged, likely C++ layer crash | 2026-11-10 | 1 |
| [#49483](https://github.com/sgl-project/sglang/issues/49483) | [Bug] ModelOpt MIXED_PRECISION on Llama / Mistral 3: fused qkv_proj and gate_up_proj are built unquantized (the model classes declare no packed_modules_mapping) | 2026-11-10 | 0 |
| [#49378](https://github.com/sgl-project/sglang/issues/49378) | [Bug] MiniCPM5, Poolside V1 and Step3 detectors mistype Optional[...] tool arguments | 2026-11-09 | 0 |
| [#49361](https://github.com/sgl-project/sglang/issues/49361) | [Bug] Use-After-Free in SGLang UnifiedRadixCache Exposes Tenant KV Data | 2026-11-09 | 1 |
| [#49261](https://github.com/sgl-project/sglang/issues/49261) | [Bug] Profiling state conflicts return bare HTTP 500 responses | 2026-11-09 | 0 |
| [#49256](https://github.com/sgl-project/sglang/issues/49256) | [Bug] NIXL decode listener exits on malformed STAGING_REQ | 2026-11-09 | 0 |
| [#49250](https://github.com/sgl-project/sglang/issues/49250) | [Bug] ignore_eos requests finish early when their grammar terminates | 2026-11-09 | 0 |
| [#49202](https://github.com/sgl-project/sglang/issues/49202) | [Bug] TorchNativeLlamaForCausalLM / TorchNativePhi3ForCausalLM build plain torch.nn.Linear layers, so a quantized checkpoint's weights load without their scales | 2026-11-08 | 0 |
| [#49199](https://github.com/sgl-project/sglang/issues/49199) | [Bug] DFlash and EAGLE-3 drafts build their layers without layer names, so a draft's quantization exclusions never match | 2026-11-08 | 0 |
| [#49185](https://github.com/sgl-project/sglang/issues/49185) | [Bug] Qwen3-MoE: a router stored quantized (compressed-tensors) is never loaded, and the server answers garbage without an error | 2026-11-08 | 2 |
| [#49175](https://github.com/sgl-project/sglang/issues/49175) | [Bug] Non-positive n (n=0 or negative) crashes batch /generate with IndexError instead of a 400 | 2026-11-08 | 0 |
| [#49145](https://github.com/sgl-project/sglang/issues/49145) | [Bug] d3 decision checkpoints: the readout load erases the embedding matrix | 2026-11-08 | 0 |
| [#49129](https://github.com/sgl-project/sglang/issues/49129) | [Bug] macOS: /v1/loads returns no ranks because load snapshots use /dev/shm | 2026-11-08 | 0 |
| [#49108](https://github.com/sgl-project/sglang/issues/49108) | [Bug] Rust extension loader: cargo --version probe can deadlock in launcher spawn context (defensive timeout suggestion) | 2026-11-08 | 3 |
| [#49065](https://github.com/sgl-project/sglang/issues/49065) | [Bug] ComfyUI SGLD loader: Fun ControlNet on Qwen-Image 2.1 fails with AttributeError | 2026-11-07 | 0 |
| [#49061](https://github.com/sgl-project/sglang/issues/49061) | [Bug] Gemma 3 and Mistral 3 build ignored vision layers quantized: the quantization ignore list is not renamed like the weights | 2026-11-07 | 0 |
| [#48964](https://github.com/sgl-project/sglang/issues/48964) | [Bug] GLM-5.3-Flash: engine state corrupted after a 1M-token request on v0.5.23 (MTP accept rate 0.00, all subsequent requests degenerate); v0.5.22 clean | 2026-11-06 | 4 |
| [#48917](https://github.com/sgl-project/sglang/issues/48917) | [Bug] TorchNativeLlamaForCausalLM / TorchNativePhi3ForCausalLM load no checkpoint tensors and no KV-cache scales | 2026-11-06 | 0 |
| [#48819](https://github.com/sgl-project/sglang/issues/48819) | [Bug] SAIL/PPU memory capacity query incorrectly invokes nvidia-smi and warns about NVIDIA drivers | 2026-11-06 | 0 |
| [#48793](https://github.com/sgl-project/sglang/issues/48793) | [Bug] Model gateway silently drops `cache_salt` on chat completions | 2026-11-06 | 2 |
| [#48791](https://github.com/sgl-project/sglang/issues/48791) | [Bug] Reasoning parser splits on first occurrence of closing think tag: quoted </think> inside reasoning truncates reasoning_content and leaks the rest of the CoT into content | 2026-11-06 | 4 |
| [#48703](https://github.com/sgl-project/sglang/issues/48703) | [Doc] sglang-diffusion guide subclasses ImageSamplingParams, which does not exist (the base class is SamplingParams) | 2026-11-05 | 1 |
| [#48635](https://github.com/sgl-project/sglang/issues/48635) | [Bug] AttributeError: 'QwenImagePipelineConfig' object has no attribute 'sample_sigmas'。 | 2026-11-05 | 3 |
| [#48618](https://github.com/sgl-project/sglang/issues/48618) | [Bug] | 2026-11-05 | 0 |
| [#48561](https://github.com/sgl-project/sglang/issues/48561) | [Bug] DeepSeek V4.1: natural EOS with unclosed reasoning produces a successful empty answer | 2026-11-05 | 0 |
| [#48557](https://github.com/sgl-project/sglang/issues/48557) | [Bug] `/v1/responses` streaming returns HTTP 200 + `response.failed` for context-length-exceeded requests, while `/v1/chat/completions` returns HTTP 400 | 2026-11-05 | 4 |
| [#48502](https://github.com/sgl-project/sglang/issues/48502) | [Bug] DeepSeek-V4.1-Flash: every inference request crashes with IndexError at logits_processor.py:692 on sglang 26396bf566 (empty hidden_states from V4.1 forward) | 2026-11-05 | 1 |
| [#48336](https://github.com/sgl-project/sglang/issues/48336) | [Bug] GLM-5.3-Flash + glm47 tool grammar: enable_thinking=false bans </think>, so generation always runs to max_tokens | 2026-11-04 | 0 |
| [#48172](https://github.com/sgl-project/sglang/issues/48172) | [Bug] --tool-call-parser auto finds no parser on Qwen2.5-0.5B, Qwen3 2507 and Ling-mini-2.0, so tool calls come back as text | 2026-11-03 | 4 |
| [#47868](https://github.com/sgl-project/sglang/issues/47868) | [Bug] SMG PowerOfTwoPolicy does not track in-flight requests in regular HTTP routing | 2026-11-02 | 1 |
| [#47830](https://github.com/sgl-project/sglang/issues/47830) | [Bug] Hybrid Mamba model + EAGLE: KV-cache sizing error says to raise --mem-fraction-static when the Mamba state cache is what fills memory | 2026-11-02 | 4 |
| [#47759](https://github.com/sgl-project/sglang/issues/47759) | [Bug] Video input data still leak into logs at --log-requests-level 0/1 | 2026-11-01 | 0 |
| [#47420](https://github.com/sgl-project/sglang/issues/47420) | [Bug] benchmark: --dataset-name random silently requires the ShareGPT download; fails on offline/restricted networks | 2026-10-30 | 1 |
| [#47409](https://github.com/sgl-project/sglang/issues/47409) | [Bug] Attention-DP ranks are indistinguishable to routers and dashboards: `KvMetrics.data_parallel_rank` is always 0 and Prometheus series omit `dp_rank` | 2026-10-30 | 1 |
| [#47125](https://github.com/sgl-project/sglang/issues/47125) | [Bug] tokenizer post-load fixes ignore `--revision` (`revision` passed, `tokenizer_revision` read) | 2026-10-28 | 1 |
| [#45864](https://github.com/sgl-project/sglang/issues/45864) | [Bug] PD decode: Qwen3.8-Flash-Next resumes with another request's QSA indexer state after retraction | 2026-10-22 | 1 |
| [#44840](https://github.com/sgl-project/sglang/issues/44840) | [Bug] `pause_generation(abort)` + `release_memory_occupation` right after a client disconnect crashes scheduler | 2026-10-17 | 2 |
| [#44501](https://github.com/sgl-project/sglang/issues/44501) | [Bug] WeightChecker reset_tensors fills MRotaryEmbedding.axis_map with random values | 2026-10-15 | 3 |
| [#44187](https://github.com/sgl-project/sglang/issues/44187) | [Bug] Ordinary API key can trigger remote-instance weight export | 2026-10-14 | 1 |
| [#43979](https://github.com/sgl-project/sglang/issues/43979) | [Bug] qwen_vl: literal "<image>" in message text aborts requests with 500 "Mismatch: More IMAGE tokens found than corresponding data provided" | 2026-10-13 | 5 |
| [#43888](https://github.com/sgl-project/sglang/issues/43888) | [Bug] sgl-model-gateway: usage/billing token accounting wraps (u32) and passes negative worker reports through unchecked | 2026-10-12 | 1 |
| [#43857](https://github.com/sgl-project/sglang/issues/43857) | [Bug] sglang-mm: token-layout offsets wrap at u32 for prompts expanding past 2^32 tokens, silently corrupting M-RoPE positions | 2026-10-12 | 1 |
| [#42765](https://github.com/sgl-project/sglang/issues/42765) | [Bug] Glm47MoeDetector: a string parameter whose value is a quoted literal loses its quotes | 2026-10-06 | 1 |
| [#42648](https://github.com/sgl-project/sglang/issues/42648) | [Bug] PP + EAGLE/MTP spec decoding crashes with --enable-mixed-chunk: 'EagleDraftInput' object has no attribute 'rids' in _pp_spec_rebuild_verify_input | 2026-10-05 | 2 |
| [#42508](https://github.com/sgl-project/sglang/issues/42508) | [Bug] Scheduler aborts with `double free or corruption` inside the idle-loop invariant check (`session_held_tokens` walk); server hangs permanently afterwards | 2026-10-04 | 6 |
| [#42260](https://github.com/sgl-project/sglang/issues/42260) | [Bug] Anthropic streaming drops a tool call's closing "}" when whitespace text arrives between its arguments (multiple tool calls, qwen3_coder) | 2026-10-02 | 2 |
| [#42110](https://github.com/sgl-project/sglang/issues/42110) | [Bug] [Responses API] Replayed Codex turn is split into three assistant blocks (phase check in _merge_consecutive_assistant_messages), so the model learns to end its turn before the tool call | 2026-10-01 | 2 |
| [#42071](https://github.com/sgl-project/sglang/issues/42071) | [Bug] The three *_expert_distribution_record routes kill the server on any engine started without --expert-distribution-recorder-mode | 2026-10-01 | 1 |
| [#41351](https://github.com/sgl-project/sglang/issues/41351) | [Bug] Potential hybrid GDN Radix-cache selected-logprob drift on repeated branch scoring | 2026-09-26 | 9 |
| [#40903](https://github.com/sgl-project/sglang/issues/40903) | [Bug] DeepSeek chunked-prefix prefill merges base-2 LSE into a natural-log merge_state_v2 (silent accuracy loss on every prefix-cache hit) | 2026-09-23 | 2 |
| [#40835](https://github.com/sgl-project/sglang/issues/40835) | [Bug] LoRA adapters with use_rslora=True are served with the wrong scale | 2026-09-23 | 2 |
| [#39942](https://github.com/sgl-project/sglang/issues/39942) | [Bug] FP8 KV cache scales are silently dropped when loading Qwen3-MoE / Qwen2 / Mixtral and every layer falls back to scale 1.0 | 2026-09-17 | 1 |
| [#39092](https://github.com/sgl-project/sglang/issues/39092) | [Bug] SGLANG_GRAPH_BATCH_CAPTURE mislabels capture traces and crashes with IndexError when a bs bucket captures multiple graphs | 2026-09-11 | 1 |
| [#38183](https://github.com/sgl-project/sglang/issues/38183) | [Bug] transformers pin (5.12.1) incompatible with main: import sglang fails on both sides of the version line | 2026-09-06 | 3 |
| [#8174](https://github.com/sgl-project/sglang/issues/8174) | [Bug] Mllama ambiguous multi-image behaviour | 2025-07-19 | 3 |
| [#6357](https://github.com/sgl-project/sglang/issues/6357) | [Bug] The Prometheus metric `avg_request_queue_latency` is not being collected | 2025-05-16 | 6 |
## 3. 已解决归档

| Issue | 状态 | 解决提交 | 文档 |
|---|---|---|---|
| #63425 | 已修复，EDIDADA CI run 53159699619 success | `de4cc9be8d`（代码+测试）、`f040d9fa92`（结论回写） | `docs/issue-63425.md`、`docs/issue-63425-nixl-dcp-pp-span.md` |


## 4. 筛选口径与未纳入类别

- 数据快照：`sgl-project/sglang` open issue 共 1287 条（2027-01-02 拉取，已剔除 PR）。
- 纳入候选：标题为 `[Bug]` / `[Doc]` / `[Docs]` / `[Fix]` / `[Security]` 且看起来能通过 Python 逻辑修改 + CPU 单测/文档校验验证的问题。
- 未纳入自动候选的类别（如需扩展可单独增加定时任务批次）：
  - Feature / RFC / Proposal / Roadmap / Tracking / MeetUp / Question 类需求与讨论；
  - 明确依赖 GPU/CUDA/Triton kernel、FP8/FP4/AWQ/GPTQ/Marlin 量化内核、CUDA Graph、NCCL/DeepEP/P2P/RDMA、ROCm/AMD、Ascend NPU、Intel XPU、Apple MLX/MPS、Hygon、TPU 等硬件或分布式真机的问题；
  - 性能、吞吐、延迟、benchmark 调参与内存占用优化；
  - sgl-router / sglang-router / rust-server / model-gateway / sgl-kv-indexer 等 Rust 组件（当前 EDIDADA CI 只编译安装 Python HTTP server 并跑 `base-a-test-cpu`，未配置 `cargo test`；若后续在 workflow 增加 Rust 测试步骤，可把这类 issue 加入候选池）；
  - HiCache / Hisparse / 扩散模型 / RL 等需要专门环境或权重的大模块问题。
- 若定时任务遇到某 issue 实际无法在 CPU CI 复现，可在取号记录中标记跳过并继续取下一个；候选池剩余不足 50 条时再重新拉取全量 open issue 更新本文件。

## 5. 复杂/硬件相关备选索引（49 条，默认不建议自动取号）

以下问题属于 HiCache/HiSparse、量化内核/权重更新、GPU/分布式内存/流水线并行等复杂模块，通常需要多进程、专用 mock 或真实硬件/权重才能验证；只在人工确认可以 CPU 单测复现时再纳入定时任务：

| Issue | 标题 | 创建日期 | 评论数 |
|---|---|---|---|
| [#62766](https://github.com/sgl-project/sglang/issues/62766) | [Bug] HiCacheHF3FS.close() destroys client fds and SHM resources before draining executor workers | 2026-12-29 | 0 |
| [#62728](https://github.com/sgl-project/sglang/issues/62728) | [Bug] HiCache buffer_only: a request with embed overrides reuses token-keyed KV through the staged storage prefetch | 2026-12-29 | 0 |
| [#62343](https://github.com/sgl-project/sglang/issues/62343) | [Bug] A zero Mamba share can leave fixed-size HiCache initialization waiting across PP ranks | 2026-12-28 | 0 |
| [#62029](https://github.com/sgl-project/sglang/issues/62029) | [Bug] HiCache backup indexes layer zero on a pipeline stage with no Mamba layers | 2026-12-27 | 0 |
| [#61872](https://github.com/sgl-project/sglang/issues/61872) | [Bug] ergo_norm_residual_norm returns zero next-layer inputs for finite FP32 residuals | 2026-12-26 | 0 |
| [#60935](https://github.com/sgl-project/sglang/issues/60935) | [Bug] HiCache HF3FS: a read can return another key's page as a hit if the page is evicted and reused before the read | 2026-12-23 | 2 |
| [#60795](https://github.com/sgl-project/sglang/issues/60795) | [Bug] MiniMax-H3: "Inplace update to inference tensor outside InferenceMode" during warmup when serving without --quantization convrot_int8 | 2026-12-23 | 1 |
| [#60581](https://github.com/sgl-project/sglang/issues/60581) | [Bug] HiCache: a running `ignore_eos` request is aborted with "Out of memory even after retracting all other requests" while a finished request's KV is still being backed up to host | 2026-12-22 | 6 |
| [#59670](https://github.com/sgl-project/sglang/issues/59670) | [Bug] Hybrid-SWA KV pool is sized without --dcp-size: gpt-oss-20b with --tp-size 4 --dcp-size 2 OOMs at start-up (pools take 2x their budget) | 2026-12-19 | 1 |
| [#59189](https://github.com/sgl-project/sglang/issues/59189) | [Bug] Decode HiCache returns HTTP 500 on Mamba hybrid models when a match is under-reported | 2026-12-17 | 1 |
| [#59144](https://github.com/sgl-project/sglang/issues/59144) | [Bug] HiCache write_back misses stored KV on Mamba hybrid models when a match is under-reported | 2026-12-17 | 1 |
| [#59143](https://github.com/sgl-project/sglang/issues/59143) | [Bug] HiCache write_back with --enable-unified-memory crashes the scheduler: "cannot demote node" | 2026-12-17 | 0 |
| [#59128](https://github.com/sgl-project/sglang/issues/59128) | [Bug] HiCache File startup scan charges and evicts pages from another model with an overlapping suffix | 2026-12-17 | 0 |
| [#58987](https://github.com/sgl-project/sglang/issues/58987) | [Bug] HiCacheFastFile duplicate-write path races with `LRUFileEvictor._preevict_batch()` | 2026-12-17 | 1 |
| [#58886](https://github.com/sgl-project/sglang/issues/58886) | [Bug] HiCache write_back misses stored KV when a sliding-window match is under-reported | 2026-12-17 | 1 |
| [#57944](https://github.com/sgl-project/sglang/issues/57944) | [Bug] hicache/kvcr: use-after-close race between close() and in-flight _wait | 2026-12-14 | 0 |
| [#57725](https://github.com/sgl-project/sglang/issues/57725) | [Bug] HiCache buffer_only: grid-aligned final GDN/Mamba checkpoint can limit external-storage prefix reuse (32K: 87.5% → 99.8%) | 2026-12-13 | 6 |
| [#57676](https://github.com/sgl-project/sglang/issues/57676) | [Bug] gguf: ggml_dequantize segfaults (null function pointer) for unquantized F32/F16/BF16 and unsupported types | 2026-12-13 | 0 |
| [#57282](https://github.com/sgl-project/sglang/issues/57282) | [Bug] HiCache fast_file L3 aborts at startup on Qwen4/Mamba pools with PLE slot side states: _supports_direct_io treats NotImplementedError as fatal | 2026-12-11 | 1 |
| [#56575](https://github.com/sgl-project/sglang/issues/56575) | [Bug] HiCache storage keys omit the model revision, so a server loads KV pages computed by a different checkpoint of the same model | 2026-12-09 | 0 |
| [#56522](https://github.com/sgl-project/sglang/issues/56522) | [Bug] Online `--quantization mxfp8` weight hot-reload fails with `Unsupported dtype torch.float8_e4m3fn` and rebinds `.data` pointers across updates | 2026-12-09 | 1 |
| [#56521](https://github.com/sgl-project/sglang/issues/56521) | [Bug] `begin_weight_update` and `end_weight_update` omit the `--weight-cache-mode` guard, mutating shared CUDA IPC master weights in place | 2026-12-09 | 0 |
| [#56520](https://github.com/sgl-project/sglang/issues/56520) | [Bug] `TorchNativeLoRABackend` + `LoRAMemoryPool` misalign QKV/GateUp slices in decode CUDA graphs when `r < max_lora_rank` and leak evicted adapter rank tails | 2026-12-09 | 0 |
| [#56249](https://github.com/sgl-project/sglang/issues/56249) | [Bug] One `/v1/completions` request with `echo=true, logprobs=N` on a ~2.9K-token prompt OOMs in the input-logprob chunk and kills the whole server | 2026-12-08 | 4 |
| [#56122](https://github.com/sgl-project/sglang/issues/56122) | [Bug] GLM-5.3-Flash MTP + prefill CP: draft prefill extend crashes in cp_interleave_input_ids when the prompt pads to a larger prefill-graph bucket | 2026-12-08 | 3 |
| [#56109](https://github.com/sgl-project/sglang/issues/56109) | [Bug] HiCache storage still reloads stale KV after update_weights_from_disk(flush_cache=True) in v1.0.0 | 2026-12-08 | 3 |
| [#56067](https://github.com/sgl-project/sglang/issues/56067) | [Bug] HiCache: `DeepSeekV4PagedHostPool.size_per_token` is a per-page, per-layer size, so `load_back_bytes_total` and `hicache_backup_bytes_total` overcount 86-145x on DeepSeek-V4 | 2026-12-07 | 3 |
| [#55738](https://github.com/sgl-project/sglang/issues/55738) | [Bug] Qwen3-VL family: concurrent large images are encoded in one ViT forward, which OOMs the scheduler and kills the server | 2026-12-06 | 4 |
| [#55639](https://github.com/sgl-project/sglang/issues/55639) | [Bug] HiCache HF3FS and EIC L3: pipeline stages share storage keys and load each other's KV | 2026-12-05 | 1 |
| [#55558](https://github.com/sgl-project/sglang/issues/55558) | [Bug] hicache: FastFile closes the staging descriptor twice after NFS writeback errors | 2026-12-05 | 0 |
| [#55367](https://github.com/sgl-project/sglang/issues/55367) | [Bug] hicache: FastFile clear can drop pending write accounting or remove its temporary file | 2026-12-04 | 0 |
| [#53849](https://github.com/sgl-project/sglang/issues/53849) | [Bug] Dynamic HiCache storage attach hangs healthy ranks in _create_sync_groups when any rank is locally non-idle or fails backend creation | 2026-11-29 | 2 |
| [#52891](https://github.com/sgl-project/sglang/issues/52891) | [Bug] HiCache cache mode: with a store slower than prefill, recently used prompts end up in neither L2 nor L3 | 2026-11-24 | 1 |
| [#52215](https://github.com/sgl-project/sglang/issues/52215) | [Bug][CP] DeepSeek-V4.1-Flash pre_from_prev + CP8: vision MoE router input_ids shape mismatch in moe_fused_gate (a2a=none) | 2026-11-22 | 3 |
| [#51996](https://github.com/sgl-project/sglang/issues/51996) | [Bug] HiCache backup of oversized request evicts all host-cached prefixes before giving up | 2026-11-21 | 1 |
| [#51608](https://github.com/sgl-project/sglang/issues/51608) | [Bug] HiCache L3 storage prefetch never completes under CP (attn_cp_size=8) with fast_file — storage_hit stays 0 while writes accumulate; requests admitted only after the full retry cap | 2026-11-19 | 4 |
| [#51094](https://github.com/sgl-project/sglang/issues/51094) | [Bug] MoE LoRA applies the router weight to the wrong projection when `apply_router_weight_on_input=True` (Llama 4) | 2026-11-17 | 1 |
| [#51045](https://github.com/sgl-project/sglang/issues/51045) | [Bug] HiCache file storage reuses KV across --dtype changes (fp16 KV served to bf16) | 2026-11-17 | 2 |
| [#50892](https://github.com/sgl-project/sglang/issues/50892) | [Bug] HiCache load-back aborts scheduler with 'must commit all promised FULL tokens or none' on a valid partial load-back (hybrid SWA, regression from #39283) | 2026-11-17 | 1 |
| [#50835](https://github.com/sgl-project/sglang/issues/50835) | [Bug] Hyper-connection mix keeps a stale copy of input_mix_weight_up after online weight updates (batches <= 24 tokens) | 2026-11-16 | 0 |
| [#50790](https://github.com/sgl-project/sglang/issues/50790) | [Bug] HiCache `write_back`: prefill admits device KV that eviction cannot free, and the scheduler dies with "Prefill out of memory" | 2026-11-16 | 1 |
| [#50553](https://github.com/sgl-project/sglang/issues/50553) | [Bug] HiCache write_back: TP ranks diverge on reclaim victims with MiniMax-M3.1-Flash TP4 on MI355X | 2026-11-14 | 1 |
| [#50535](https://github.com/sgl-project/sglang/issues/50535) | [Bug] hicache: fast_file reuses space reserved by pending writes | 2026-11-14 | 2 |
| [#49221](https://github.com/sgl-project/sglang/issues/49221) | [Bug] HiCache L3 prefetch hits are evicted before admission under L2 pressure | 2026-11-09 | 1 |
| [#48802](https://github.com/sgl-project/sglang/issues/48802) | [Bug] Decode HiCache restore returns HTTP 500 under host-cache pressure with GLM-5.3-Flash | 2026-11-06 | 1 |
| [#48601](https://github.com/sgl-project/sglang/issues/48601) | [Bug] Decode HiCache returns HTTP 500 when a shorter prefix has no Mamba checkpoint | 2026-11-05 | 0 |
| [#45400](https://github.com/sgl-project/sglang/issues/45400) | [Bug] HiCache on hybrid GDN model: host-tier hits drop to zero once evicted working set exceeds ~3 long prefixes (host mamba pool exhausted while KV stays on host) | 2026-10-20 | 7 |
| [#42548](https://github.com/sgl-project/sglang/issues/42548) | [Bug] DeepSeek-V4 HiCache: SWA host pool is sized from the small SWA device pool, so idle prefixes miss the host tier long before the KV host pool fills | 2026-10-05 | 5 |
| [#42012](https://github.com/sgl-project/sglang/issues/42012) | [Bug] GLM-5.3-Flash on SM120: fa4 attention backend crashes at CUDA-graph capture (hybrid extend reshape) — triton is the only working backend | 2026-10-01 | 29 |
