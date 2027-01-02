# Issue #50461 设计：补充 Qwen3.8-27B 在 Ascend 910B 上的长上下文部署配置与基准测试协议

## 问题复现

上游 issue：[sgl-project/sglang#50461](https://github.com/sgl-project/sglang/issues/50461)

该 issue 记录 Qwen3.8-27B 在 Ascend 910B 上的长上下文部署评测。评测使用 TP4、BF16 和 ModelSlim W8A8 两种权重，考核 128K 输入 / 1K 输出 / 约 90% 共享前缀、客户端并发 8、共 16 个请求的场景。报告发现：

- 默认 BF16 配置使用 TP4 + attention DP2，虽然设置 `--max-running-requests 64`，但每个 attention DP worker 的有效并发被 Mamba 状态缓存限制在约 2；同时默认 KV 池约 38,016 tokens，无法容纳单条 128K 输入。
- 部署文档没有解释 `max-running-requests`、Mamba 状态缓存、KV 池容量和有效并发之间的关系。
- 文档没有给出共享前缀负载的缓存清理、预热、命中率测量方法，也没有区分 Mean TPOT 与 P95 TPOT。
- BF16 与 W8A8 的精度、吞吐和尾延迟取舍没有集中记录。

现有 Qwen3.8-27B 页面只覆盖了 4 并发、4×910B3、CANN 9.1.0 的 OOM 调优结果，缺少上述配置关系、标准化压测协议以及另一组完整的 BF16/W8A8 对比数据。

## 根因

这是文档覆盖缺口，不涉及 SGLang 运行时缺陷：

- `ascend-npus/model-deployment/best-practices/qwen3_8_27b.mdx` 记录了长上下文 OOM 的参数调整，但没有给出完整的 Qwen3.8-27B 长上下文服务配置。
- 文档没有说明 Ascend 910B 上 Mamba 状态缓存和 KV 池会共同限制有效并发，也没有给出长上下文场景下的推荐设置。
- 文档缺少可复现的共享前缀压测流程，以及 Mean/P95 TPOT、TTFT、吞吐和 cache hit rate 的报告模板。
- 文档没有对比 BF16 与 W8A8 在 GSM8K 精度和长上下文性能上的差异。

## 修复方案

该 issue 作为文档问题处理，不修改 SGLang 运行时逻辑，也没有新增 GPU/NPU 代码路径：

1. 扩展 `docs/docs/hardware-platforms/ascend-npus/model-deployment/best-practices/qwen3_8_27b.mdx`，新增“Long-Context Deployment and Benchmark Protocol”章节：
   - 记录 128K 输入场景的推荐配置：TP4、attention DP1、`chunked-prefill-size 8192`、`max-prefill-tokens 8192`、`max-running-requests 8`、`max-mamba-cache-size 48`、`mamba-radix-cache-strategy extra_buffer`、decode graph batch sizes `1 2 4 8`，以及 NEXTN 3 steps / top-k 1 / 4 draft tokens；
   - 说明有效并发由 Mamba 状态缓存和 KV 池共同限制；
   - 给出共享前缀负载的标准化压测协议：128,000 输入、1,000 输出、约 90% 共享前缀、客户端并发 8、16 个请求、每次测试前清缓存、正式测量前预热 1 个请求，并记录 Mean/P95/P99 TTFT、Mean/P95/P99 TPOT、输出吞吐、成功请求数和实际缓存命中率；
   - 汇总 BF16 / W8A8 在该协议下的 GSM8K 精度与长上下文结果，并说明 Mean TPOT 达标但 P95 TPOT 仍高于目标值时的报告方式；
   - 保留完整启动命令、环境变量、服务端日志和逐请求结果的要求。
2. 新增纯 CPU 静态回归测试 `test/registered/unit/tooling/test_ascend_qwen38_long_context_protocol.py`，防止上述配置、协议和测量数据在后续文档改动中丢失。

## 测试计划

新增测试使用 `register_cpu_ci(est_time=1, suite="base-a-test-cpu")` 注册并继承 `CustomTestCase`，仅读取本地文档文件：

- 确认 Qwen3.8-27B 文档存在，并包含长上下文部署配置中的关键参数；
- 确认文档包含共享前缀压测协议、Mean/P95 TPOT 与缓存命中率要求；
- 确认 BF16 / W8A8 的 GSM8K 精度和性能结果表关键数值存在；
- 断言文档明确说明有效并发受 Mamba 状态缓存与 KV 池共同限制。

本地 Win11 / WSL 禁止编译和运行 pytest；只执行 `git diff --check` 与 Python 语法检查（使用 `py_compile` 或 AST 解析），实际编译、import 与 CPU 单测由 push 后的 GitHub Actions **EDIDADA CI** 验证。
