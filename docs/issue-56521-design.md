# Issue #56521 设计：为 `begin_weight_update` / `end_weight_update` 补齐 weight-cache 守卫

- Issue：<https://github.com/sgl-project/sglang/issues/56521>
- 状态：OPEN，无 assignee，无关联 PR（历史 PR #57066 已关闭且未合并）
- 范围：`python/sglang/srt/model_executor/model_runner_components/weight_updater.py`
- 测试：`test/registered/unit/model_executor/test_derived_weight_cache.py`（已注册 `base-a-test-cpu`，纯 CPU）

## 1. 问题复现

使用 `--weight-cache-mode client` 或 `daemon` 时，模型参数直接映射 Weight Cache Daemon 的共享 CUDA IPC 内存，多个挂载同一 daemon 的引擎共享同一份主权重。

`WeightUpdater` 的加载入口已经通过 `assert_weight_cache_inactive(op)` / `load_rejection(op)` 拒绝原地修改，但以下两个方法没有守卫：

1. `WeightUpdater.begin_weight_update()`：调用 `DefaultModelLoader.restore_weights_before_loading(model, device)`。对于 packed MoE 权重（例如 `UnquantizedFusedMoEMethod`），`restore_weights_before_loading` 会原地 unpermute `w13_weight` / `w2_weight`，直接改写 daemon 的共享主权重。
2. `WeightUpdater.end_weight_update()`：调用 `post_load_weights(model)` 与 `DefaultModelLoader.postprocess_weights(model, device)`，可能原地 repack / 后处理参数；直接调用或 P2P/RDMA 会话结束时缺少拒绝逻辑。

因此，即使 scheduler 侧在 `begin_weight_update` 前通过 `load_rejection("begin_weight_update")` 做了检查，模型执行器层的直接调用者（以及绕过 scheduler 的 P2P/RDMA 路径）仍可触发共享权重被原地篡改，且错误没有在进入 `weight_scope` 后、调用 loader 前被拦截。

## 2. 根因

`weight_cache/utils.py` 中的 `assert_weight_cache_inactive(op)` 会根据当前模型配置的 `weight_cache_mode` 拒绝非 `off` 的原地权重修改。加载路径（`update_weights_from_disk`、`load_weights_from_distributed`、`load_weights_from_tensor` 等）调用了该守卫，但 `WeightUpdater.begin_weight_update` 和 `WeightUpdater.end_weight_update` 在重构后遗漏了同一检查。两个方法都带 `@_in_weight_scope`，但没有在方法体开头校验 weight cache 状态。

## 3. 修复方案

在 `WeightUpdater` 的两个会话边界方法入口增加幂等的权重缓存守卫：

- `begin_weight_update()` 第一行调用 `assert_weight_cache_inactive("begin_weight_update")`，在 `restore_weights_before_loading`、`_discard_pending_weight_halves` 之前拒绝。
- `end_weight_update()` 第一行调用 `assert_weight_cache_inactive("end_weight_update")`，在 `post_load_weights`、`postprocess_weights`、`_unpaired_weight_halves_error` 之前拒绝。
- 保持现有 `weight_cache_mode == "off"` 行为完全不变；异常类型与消息复用现有 `RuntimeError("[weight_cache] <op> is not supported while the weight cache is active ...")`，与其它加载入口一致。
- 不修改 scheduler 侧已经存在的 `_weight_update_error` / `load_rejection` 检查，不改变 `load_rejection` 的返回语义。

## 4. 行为矩阵

| `weight_cache_mode` | `begin_weight_update()` | `end_weight_update(run_post_load=True)` |
|---|---|---|
| `off` | 正常执行 restore + discard pending halves | 正常执行 post_load + postprocess |
| `client` | 抛 `RuntimeError`，不调用 restore / discard | 抛 `RuntimeError`，不调用 post_load / postprocess / unpaired check |
| `daemon` | 抛 `RuntimeError`，不调用 restore / discard | 抛 `RuntimeError`，不调用 post_load / postprocess / unpaired check |

## 5. 测试计划

在 `test/registered/unit/model_executor/test_derived_weight_cache.py` 增加 `TestWeightCacheSessionGuard`（沿用该文件已有的 `register_cpu_ci(est_time=1, suite="base-a-test-cpu")`）：

- 用 `unittest.mock.patch("sglang.srt.weight_cache.utils.get_model", return_value=SimpleNamespace(weight_cache_mode=mode))` 模拟 `client`、`daemon` 模式。
- mock `DefaultModelLoader.restore_weights_before_loading`、`postprocess_weights`、模块内 `post_load_weights`、`_discard_pending_weight_halves`、`_unpaired_weight_halves_error`，断言两个方法都先抛 `RuntimeError` 且所有 loader/postprocess hook 均未被调用。
- 增加 `off` 模式回归：断言 begin/end 仍按原顺序调用各 hook，`end_weight_update` 返回 `None`。
- 现有直接调用 `begin_weight_update` / `end_weight_update` 的纯 CPU 测试若未发布 runtime model 配置命名空间，则在测试内把 `weight_cache.utils.get_model` patch 为 `weight_cache_mode="off"`，保持其原有语义（已更新 `test/registered/unit/models/test_deepseek_quark_block_fp8_loading.py`）。
- 纯 CPU、无 CUDA / IPC 依赖；本地 Win11/WSL 不运行测试，交由 GitHub Actions `EDIDADA CI` 的 `base-a-test-cpu` 验证。
