# Issue #40835 修复设计：rsLoRA 适配器缩放应使用 `lora_alpha / sqrt(r)`

- Issue: <https://github.com/sgl-project/sglang/issues/40835>
- 标题: `[Bug] LoRA adapters with use_rslora=True are served with the wrong scale`
- 仓库/分支: `D:\develops\git\github\py\sglang`，`edidada/ci`
- 目标: 让 SGLang SRT LoRA 加载路径识别 PEFT 适配器配置中的 `use_rslora`，在 rsLoRA 模式下按 PEFT 语义使用 `lora_alpha / sqrt(r)` 计算缩放；普通 LoRA 保持 `lora_alpha / r` 不变，不直接向上游提 PR。

## 1. 问题复现

1. 使用 PEFT 保存一个 `use_rslora=True` 的 LoRA 适配器，例如 `r=64, lora_alpha=128`。
2. PEFT 计算出的缩放为 `128 / sqrt(64) = 16.0`。
3. SGLang 的 `LoRAAdapter` 只读取 `lora_alpha` 和 `r`，始终计算 `128 / 64 = 2.0`。
4. 适配器可以正常加载、不报错，但推理时 LoRA 增量整体偏小 `sqrt(r)` 倍（`r=16` 时 4 倍，`r=64` 时 8 倍），服务输出与训练时的适配器不一致。

纯 CPU 复现路径：构造 `LoRAConfig`（包含 `peft_type=LORA`、`r`、`lora_alpha`、`use_rslora=True`）和 `LoRAAdapter`，检查 `adapter.scaling`。不需要 GPU、模型权重或实际注意力计算。

## 2. 根因

- `python/sglang/srt/lora/lora_config.py::LoRAConfig.__init__` 只解析了 `target_modules`、`r`、`lora_alpha`、`use_dora`，没有读取 `use_rslora`。
- `python/sglang/srt/lora/lora.py::LoRAAdapter.__init__` 固定执行 `self.scaling = self.config.lora_alpha / self.config.r`。
- PEFT 对普通 LoRA 使用 `lora_alpha / r`，对 rsLoRA 使用 `lora_alpha / sqrt(r)`；`use_rslora` 缺省为 `False`，因此旧适配器不受影响。

## 3. 修复方案

1. 在 `LoRAConfig` 中解析配置字段：`self.use_rslora = bool(self.hf_config.get("use_rslora", False))`。
2. 在 `LoRAAdapter` 中按标志选择分母：
   - `use_rslora == True`：`self.config.lora_alpha / math.sqrt(self.config.r)`
   - 否则：`self.config.lora_alpha / self.config.r`
3. 只改 SRT LoRA 缩放计算；不修改权重加载、LoRA backend、wire 协议或其他模型代码。

行为矩阵：

| 适配器配置 | `use_rslora` | 期望 `adapter.scaling` |
|---|---:|---:|
| 普通 LoRA | 缺省/`False` | `lora_alpha / r` |
| rsLoRA | `True` | `lora_alpha / sqrt(r)` |
| 普通 LoRA（显式关闭） | `False` | `lora_alpha / r` |

## 4. 测试计划

新增 `test/registered/unit/lora/test_lora_adapter_scaling.py`，使用 `register_cpu_ci(est_time=1, suite="base-a-test-cpu")` 注册为纯 CPU 单测，不依赖 GPU、PEFT 运行时或真实模型：

1. 参数化多组 `(r, lora_alpha)`，验证普通 LoRA（缺省和显式 `False`）的 `LoRAAdapter.scaling` 等于 `alpha / r`，并验证 `LoRAConfig.use_rslora` 缺省为 `False`。
2. 参数化多组 `(r, lora_alpha)`，验证 `use_rslora=True` 时 `scaling` 等于 `alpha / sqrt(r)`，且对 `r > 1` 大于普通 LoRA 缩放。
3. 覆盖 issue 中的具体数值 `r=64, alpha=128`：普通 LoRA 为 `2.0`，rsLoRA 为 `16.0`。

本地 Win11 与 WSL 均不编译、不运行 pytest/benchmark；代码提交并 push 到 `edidada/ci` 后，由 GitHub Actions `EDIDADA CI` 完成编译、import 校验与 `base-a-test-cpu` 套件执行。CI success 后再回写 `docs/issue-40835.md`，更新候选池与已解决索引。
