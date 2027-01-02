# Issue #55882 设计：检查点缺失张量时在加载阶段失败

## 问题复现

- Issue: https://github.com/sgl-project/sglang/issues/55882
- 标题: `[Bug] Model loads successfully when the checkpoint is missing tensors`
- 状态复核: OPEN，无 assignee，无活跃关联 PR（历史 PR #55918 / #55919 均已关闭未合并），无 `docs/issue-55882.md`。

当 Qwen2 系列模型的 safetensors 检查点缺少一个必需的权重（例如删除
`model.layers.0.self_attn.o_proj.weight`，或删除 `gate_proj` / `up_proj`
中的一半）时，`DefaultModelLoader` 仍能完成加载，模型以未初始化的参数启动，
随后输出损坏。根因不是某一个模型的算术错误，而是默认权重加载路径只负责调用
`model.load_weights(weights)`，没有把实际写入的参数集合与 `model.named_parameters()`
比较。

## 根因

1. `python/sglang/srt/model_loader/loader.py` 中
   `DefaultModelLoader.load_weights_only` 通过 `_load_validated_weights` 调用
   `model.load_weights(weights)`。目前只有实现 `_FullWeightLoadValidatedModel`
   协议（`begin_full_weight_load` / `validate_loaded_weights`）的少数模型会做完整性校验。
2. `python/sglang/srt/models/qwen2.py` 的 `Qwen2ForCausalLM._legacy_load_weights`
   （默认路径）没有返回已加载参数集合，也没有实现上述协议；`Qwen2Attention.load_weights`
   和 `_load_weights_v2` 虽然返回了部分集合，但默认 legacy 路径完全丢弃了跟踪结果。
3. Qwen2 会把检查点里的 `q_proj` / `k_proj` / `v_proj` 合并写入 `qkv_proj.weight`，
   把 `gate_proj` / `up_proj` 合并写入 `gate_up_proj.weight`。仅比较运行时参数名时，
   只加载其中一半也会被误认为 `gate_up_proj.weight` 已存在，因此还需要额外检查
   融合参数的检查点分片是否完整。

## 修复方案

1. 在 `Qwen2ForCausalLM` 上实现已有的完整加载校验协议：
   - `begin_full_weight_load()`：重置本次完整加载的已加载运行时参数集合和已消费的检查点键集合；
   - `validate_loaded_weights()`：仅对未量化的 `Qwen2ForCausalLM` 检查：
     - `model.named_parameters()` 中的每个本地参数都出现在已加载运行时参数集合；
     - 对于 `qkv_proj` / `gate_up_proj` 这类融合参数，如果检查点提供了至少一个分片，
       则 `q_proj/k_proj/v_proj` 或 `gate_proj/up_proj` 的检查点键必须全部出现；
   - 通过 `type(self) is Qwen2ForCausalLM` 限制作用范围，避免影响 `Qwen2ForCausalLMEagle`
     等子类或复用 `_legacy_load_weights` 的分类/回归模型。
2. 修改 `Qwen2ForCausalLM.load_weights`：在校验跟踪开启时包装 `weights` 迭代器，
   记录实际消费的检查点键；调用完 legacy 或 v2 加载后保存返回的已加载运行时参数集合。
3. 修改 `_legacy_load_weights`：维护 `loaded: set[str]`，成功写入融合参数或直接参数时
   记录运行时参数名并返回；对 tied embedding 复制到 `lm_head` 时也记录 `lm_head.weight`。
4. 量化模型保持原行为（跳过完整性检查，避免把量化方法合成/重映射的 scale 参数误报为缺失）。
   在线权重更新仍通过 `validate_complete=False` 跳过全量完整性校验。

## 测试计划

新增 `test/registered/unit/model_loader/test_qwen2_weight_load_validation.py`，注册
`register_cpu_ci(est_time=3, suite="base-a-test-cpu")`，使用 CPU 上构造的最小
`Qwen2ForCausalLM`（`__new__` + `nn.Module` 层级参数，无需 GPU/权重下载）覆盖：

1. 完整检查点（含 q/k/v 与 gate/up 分片）加载成功，不抛异常；
2. 缺少 `model.layers.0.self_attn.o_proj.weight` 时抛出 `ValueError`，错误信息列出缺失参数；
3. 缺少 `gate_proj` / `up_proj` 中的一半时抛出 `ValueError`，错误信息列出缺失分片；
4. 量化配置下跳过检查，缺失 o_proj 不抛异常，保留量化加载兼容性；
5. 通过 `_load_validated_weights` 走真实协议入口，确认 `begin_full_weight_load` /
   `load_weights` / `validate_loaded_weights` 顺序生效。

本地不运行 pytest；推送后由 EDIDADA CI 编译、import 并在 `base-a-test-cpu` 中执行。
