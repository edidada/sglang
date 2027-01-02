# Issue #50479 设计：补充 Qwen3.8-27B 在 Ascend 910B 上的长上下文显存调优文档

## 问题复现

上游 issue：[sgl-project/sglang#50479](https://github.com/sgl-project/sglang/issues/50479)

在 SGLang NPU MeetUp 评测中，使用 4 张 Ascend 910B3、CANN 9.1.0 部署 Qwen3.8-27B（BF16）和 Qwen3.8-27B-W8A8。长上下文 serving 负载约为 128K 输入、1K 输出、4 并发、90% 共享前缀。

评测按参考部署配置启动：

| 参数 | 初始值 |
|---|---|
| `chunked-prefill-size` | `-1` |
| `mem-fraction-static` | `0.85` |

结果 BF16 和 W8A8 两个模型都在长上下文压测中发生 NPU OOM，4 个并发请求无法全部完成。现有 Ascend 文档缺少针对长上下文场景的显存调优指导，用户遇到 OOM 时无法判断应该先调整 `chunked-prefill-size` 还是 `mem-fraction-static`。

## 根因

- `chunked-prefill-size: -1` 会关闭 chunked prefill，使长 prompt 以整段 prefill 方式调度，长上下文请求的瞬时激活显存峰值更高。
- `mem-fraction-static: 0.85` 将更大比例的显存划入静态区（模型权重与 KV cache 池），留给 prefill 临时激活显存的余量更小。
- 两项配置叠加后，128K 长上下文请求在 910B3 64 GB 卡上触发 OOM。
- 现有 `ascend-npus/model-deployment/best-practices/` 下没有 Qwen3.8-27B 的长上下文调优页面，也没有说明这两个参数在长上下文 OOM 场景下的取舍。

## 修复方案

这是一个文档问题，不修改 SGLang 运行时逻辑：

1. 新增 `docs/docs/hardware-platforms/ascend-npus/model-deployment/best-practices/qwen3_8_27b.mdx`：
   - 记录 BF16 / W8A8 在 4× Ascend 910B3、CANN 9.1.0 上的长上下文测试条件；
   - 给出参考配置（`chunked-prefill-size: -1`、`mem-fraction-static: 0.85`）发生 OOM 的现象；
   - 给出调优后的起始配置（`chunked-prefill-size: 8192`、`mem-fraction-static: 0.75`）；
   - 记录调优后两个模型均完成 4/4 个请求及吞吐、TPOT 数据；
   - 说明 chunked prefill、静态显存比例与长上下文峰值显存之间的关系，并给出 OOM 排查顺序。
2. 在 `docs/docs.json` 的 Ascend NPU “Best Practices” 导航中加入该页面。
3. 新增纯 CPU 静态回归测试 `test/registered/unit/tooling/test_ascend_qwen38_docs.py`，读取文档与 `docs.json`，防止页面、导航或关键调优参数在后续修改中丢失。

## 测试计划

新增的 `test_ascend_qwen38_docs.py` 使用 `register_cpu_ci(est_time=1, suite="base-a-test-cpu")` 注册，包含：

- 文档页面存在且包含 Qwen3.8-27B、Ascend 910B3、CANN 9.1.0 与长上下文测试条件；
- 文档同时记录初始 OOM 配置与推荐的 `chunked-prefill-size: 8192`、`mem-fraction-static: 0.75`；
- 文档包含 BF16 / W8A8 的吞吐、Mean TPOT、P95 TPOT 数据；
- `docs/docs.json` 是合法 JSON，且 Best Practices 导航包含新增页面路径、对应 `.mdx` 文件存在。

本地 Win11 / WSL 不编译、不运行 pytest；仅做 `git diff --check`、JSON 解析和 Python 语法检查，最终由 push 后的 GitHub Actions **EDIDADA CI** 执行编译、import 与完整 `base-a-test-cpu` 套件验证。
