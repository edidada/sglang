# SGLang 待解决 Issue 候选列表（供每小时定时任务取号）

- 整理日期：2027-01-02（`sgl-project/sglang` open issue 快照，执行前必须用 `gh issue view` 复核是否仍 open、是否已被认领/已有 PR）
- 目标仓库：`edidada/sglang`，分支 `edidada/ci`
- 参考模板：`docs/issue-63425.md`（已解决 issue #63425 的完整流程：选号 -> docs 先提交设计 -> 改代码 -> GitHub Actions 验证 -> 回写结论）
- 约束：本地 Win11 / WSL 均不编译，只由 `.github/workflows/edidada-ci.yml` 在 GitHub Actions 编译和跑 CPU 单测

## 筛选标准

1. 纯 Python（或少量配置/文档）可修，不依赖 GPU、RDMA、多机真实模型权重即可写 CPU 回归测试；
2. 问题定位范围清晰、改动面小（1~2 个文件为主），能在单次 CI（约 40 分钟）内验证；
3. 非 RFC/性能优化/需要硬件（NPU、GB200、Blackwell、MLX 真机）的问题；
4. 按“确定性高 -> 中”排序，定时任务每次从列表中取第一个仍可用的 issue。

## 候选列表（按建议取号顺序）

| 优先级 | Issue | 类型 | 标题摘要 | 初步判断可解原因 | 预计涉及模块 | CPU 测试方式 |
|---|---|---|---|---|---|---|
| P0 | #63551 | Bug | `--enable-eplb` 未开 EP 时启动报空 `AssertionError` | 已知定位 `parallel_hook.py` 的 `assert ep_size > 1`，改成带信息 `ValueError` 并同步文档即可 | `python/sglang/srt/arg_groups/parallel_hook.py`、相关 docs | `ServerArgs` 参数校验单测：不传 EP 传 `--enable-eplb` 期望明确报错文案 |
| P0 | #63815 | Bug | `Qwen2ForCausalLM.set_embed_and_head()` 对 tied embedding 权重重复 `del`，speculative decoding 启动 `AttributeError` | 单方法修复，参照已合入的 llama 修复 PR #62690 给 Qwen2（及同类 tied-weight 模型）加判断，避免二次删除 | `python/sglang/srt/models/qwen2.py` 等 | 用轻量 stub 权重对象构造 lm_head/embed_tokens 为同一 tensor，调用两次不抛异常 |
| P0 | #63096 | Bug | 多轮 `server_traffic` 在请求覆盖 `stream=false` 时仍发送 `stream_options` | 请求字段拼装逻辑问题，小范围条件判断 | 请求/采样参数构造相关模块（以 issue 原文指向为准） | 单测构造请求 `stream=false` + 覆盖参数，断言 payload 不含 `stream_options` |
| P0 | #63106 | Bug | InternLM streaming 在丢弃未定义 tool 后输出幽灵无名 `"{}"` tool call | 流式 tool 解析状态机边界问题，属确定性单测友好型 | InternLM 工具解析器模块 | 构造 token 流单测：丢弃未定义 tool 后断言不再产生 `{}` tool call |
| P0 | #63508 | Bug | Mistral compact streaming 把未知 tool markup 当文本输出并丢弃后续合法调用 | 工具解析器对未知标记的容错问题，可离线 token 流复现 | Mistral 工具解析器模块 | 构造未知 markup + 合法 tool call 序列，断言只输出合法调用且不吞后续内容 |
| P0 | #63379 | Doc | `server_arguments.mdx` 有 13 行列出的可选值少于 CLI 实际支持 | 对比 `ServerArgs` 定义/CLI 元数据与文档表格逐项修正，无需编译推理 | `docs/.../server_arguments.mdx` | 可加轻量一致性脚本/单测比对文档选项与 `ServerArgs` 可选项 |
| P0 | #63235 | Doc | 文档仍让用户传 SGLang 1.0 已移除的 `--enable-dp-attention` | 全局检索替换/补充迁移说明，改动明确 | `docs/` 下相关页面 | 文档改动无需运行测试，CI 走 `[skip ci]` 或通用 docs 检查 |
| P1 | #63627 | Bug | minimax-m3 流式 tool 参数重复输出 JSON key，非流式折叠为 list | 参数增量合并/去重逻辑，纯 Python 可离线构造参数分片单测 | minimax-m3 工具解析/参数合并模块 | 单测喂重复 key 的参数分片，断言流式输出合法 JSON 且无重复 key |
| P1 | #63465 | Bug | Gemma3 loader 静默接受缺失权重（完整性检查被禁用） | 加载器开关/校验逻辑改动，小范围；需确认是否涉及权重文件读入单测 | Gemma3 模型加载器 | 构造缺 key 的权重字典，断言 loader 显式报错 |
| P1 | #63689 | Bug | `ignore_eos` 请求在 #56979 后仍被两处 scheduler 检查全额计费，队列提前关闭 | scheduler 计量口径问题，可用 mock 请求/内存状态做 CPU 单测 | `python/sglang/srt/managers/scheduler*` / 内存池检查逻辑 | 单测构造 `ignore_eos=True` 请求 + 剩余 KV 状态，断言队列不被误关 |
| P1 | #63342 | Bug | LPM 负载统计在等待队列 129 时忽略 128 个新命中前缀 | 统计/计数边界（off-by-one/容量截断）问题，纯调度数据结构 | LPM 调度器相关模块 | 单测构造 129 个等待请求 + 128 个前缀命中，断言统计值正确 |
| P2 | #63544 | Bug | stop string 被模型用更多 token 写出时漏截断 | 停止串匹配窗口逻辑，需兼容 tokenizer 边界；可用 stub tokenizer 构造多 token 场景 | 采样/停止条件检测模块 | 用 stub tokenizer 构造多 token 命中，断言输出在 stop string 处截断 |
| P2 | #63759 | Bug | `--sampling-backend pytorch` 下 grammar 允许 token 全被 logit processor 禁用时单请求打挂服务 | 边界保护/错误返回逻辑，需单测模拟全 `-inf` logits | pytorch sampling backend | 单测构造全禁 token 的 grammar 掩码，断言不崩溃并返回明确错误 |

## 已解决归档

| Issue | 状态 | 解决提交 | 文档 |
|---|---|---|---|
| #63425 | 已修复，EDIDADA CI run 53159699619 success | `de4cc9be8d`（代码+测试）、`f040d9fa92`（结论回写） | `docs/issue-63425.md`、`docs/issue-63425-nixl-dcp-pp-span.md` |

## 后续每小时定时任务建议流程

1. 用 `gh issue list --repo sgl-project/sglang --state open` 与 `gh issue view <number>` 重新核对候选是否仍 open、无 assignee、无已关联 PR；
2. 从本列表 P0 起取第一个仍可解决的 issue number，先在回复中告知用户编号；
3. 在 `docs/issue-<number>.md` 写问题分析、根因与修复思路，先 `git commit` 并 push（docs-only 可用 `[skip ci]`）；
4. 改代码 + 新增 `test/registered/unit/...` 下 `register_cpu_ci` 回归测试，push 触发 EDIDADA CI；
5. `gh run view <run-id>` 确认 success 后，把测试与结论回写 `docs/issue-<number>.md` 并再次 push；
6. 更新本列表状态（移入“已解决归档”）。
