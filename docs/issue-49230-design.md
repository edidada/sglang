# Issue #49230 修复设计：Quark 工具模块延迟解析可选的 AITER 量化器

- Issue: <https://github.com/sgl-project/sglang/issues/49230>
- 标题: `[Bug] Quark utility import writes optional AITER cache before quantization`
- 仓库/分支: `D:\develops\git\github\py\sglang`，`edidada/ci`
- 目标: 导入 `sglang.srt.layers.quantization.quark.utils` 时不再立即导入可选依赖 AITER；只有实际调用 MXFP4 动态量化函数 `b_dynamic_mxfp4_quant` 时才解析 `aiter.ops.triton.quant.dynamic_mxfp4_quant`。不直接向上游提 PR。

## 1. 问题复现

1. `python/sglang/srt/layers/quantization/quark/utils.py` 在模块顶层执行：

   ```python
   try:
       from aiter.ops.triton.quant import dynamic_mxfp4_quant
   except ImportError:
       def raise_aiter_import_error(*args, **kwargs):
           raise ImportError(
               "Failed to import aiter. Make sure AITER is installed and accessible."
           )
       dynamic_mxfp4_quant = raise_aiter_import_error
   ```

2. 在安装有 AITER 的 ROCm 镜像中，导入 AITER 会初始化/复制其 JIT 缓存到 `HOME`。当进程是非 root 且 `HOME` 只读时，这个顶层导入抛出 `OSError: [Errno 30] Read-only file system`，而 `except ImportError` 捕不到。
3. 即使调用方只想使用纯 Python 工具函数（例如 `deep_compare`、`should_ignore_layer`、`e8m0_to_f32`），导入 `quark.utils` 也会因为可选 AITER 的导入副作用而失败。
4. 期望：纯工具模块可正常导入；真正请求 MXFP4 量化时再解析 AITER，AITER 缺失时给出原有清晰 `ImportError`，AITER 导入本身的其它异常（如只读缓存 `OSError`）在量化调用时继续暴露。

纯 CPU/无 GPU 复现路径：用 import hook 模拟 `aiter.ops.triton.quant` 在导入时抛出 `OSError("simulated read-only AITER cache")`，加载 `quark/utils.py`：
- 修复前：模块顶层导入即抛出 `OSError`。
- 修复后：模块导入成功；调用 `b_dynamic_mxfp4_quant` 时才触发该 `OSError`。

## 2. 根因

- `quark/utils.py` 把可选量化后端 AITER 的导入放在模块顶层，而不是放在唯一使用它的函数 `b_dynamic_mxfp4_quant` 内。
- `try/except ImportError` 只覆盖“未安装 AITER”的情况，无法隔离 AITER 自己在导入阶段产生的文件系统/缓存副作用。

## 3. 修复方案

只修改 `python/sglang/srt/layers/quantization/quark/utils.py`：

1. 删除模块顶层对 `aiter.ops.triton.quant.dynamic_mxfp4_quant` 的导入和 `raise_aiter_import_error` 占位函数。
2. 新增内部辅助函数 `_resolve_dynamic_mxfp4_quant()`，在函数体内延迟导入 AITER；仅把 `ImportError` 包装为原有的可读错误信息，其它异常原样传播：

   ```python
   def _resolve_dynamic_mxfp4_quant():
       try:
           from aiter.ops.triton.quant import dynamic_mxfp4_quant
       except ImportError as exc:
           raise ImportError(
               "Failed to import aiter. Make sure AITER is installed and accessible."
           ) from exc
       return dynamic_mxfp4_quant
   ```

3. 在 `b_dynamic_mxfp4_quant(x)` 内调用该辅助函数获取 `dynamic_mxfp4_quant` 后再执行量化；`deep_compare`、`should_ignore_layer`、`mxfp4_to_f32`、`e8m0_to_f32` 等纯工具函数不再触发 AITER 导入。

行为矩阵：

| 场景 | 修复前 | 修复后 |
|---|---|---|
| 仅导入 `quark.utils`，AITER 未安装 | 成功（占位函数） | 成功，且不尝试导入 AITER |
| 仅导入 `quark.utils`，AITER 已安装但 HOME 只读 | 顶层导入 `OSError`，模块加载失败 | 成功，不触发 AITER 导入 |
| 导入 `quark.utils` 后调用纯工具 `deep_compare`/`e8m0_to_f32` | 在只读 HOME 下已随导入失败 | 成功，不触发 AITER 导入 |
| 实际调用 `b_dynamic_mxfp4_quant`，AITER 缺失 | 抛 `ImportError: Failed to import aiter...` | 抛同样的 `ImportError` |
| 实际调用 `b_dynamic_mxfp4_quant`，AITER 导入抛 `OSError` | 在模块导入阶段失败 | 调用阶段抛出原始 `OSError` |
| 实际调用 `b_dynamic_mxfp4_quant`，AITER 正常 | 正常调用量化 | 正常调用量化，结果不变 |

## 4. 测试计划

扩展现有纯 CPU 单测 `test/registered/unit/layers/quantization/test_quark_utils.py`（已注册 `register_cpu_ci(est_time=2, suite="base-a-test-cpu")`），不依赖 GPU、真实 AITER 或模型权重：

1. **导入隔离测试**：用 `builtins.__import__` 钩子拦截所有 `aiter`/`aiter.*` 导入并抛出 `OSError("simulated read-only AITER cache")`；通过 `importlib.util.spec_from_file_location` 重新执行 `quark/utils.py`，断言模块成功加载且没有发起任何 `aiter` 导入。
2. **首次使用才解析测试**：加载隔离模块后，在同一个拦截钩子下调用 `b_dynamic_mxfp4_quant`，断言抛出 `OSError` 且确实尝试导入了 `aiter`，证明导入被延迟到实际量化调用。
3. **AITER 缺失错误信息测试**：拦截 `aiter` 导入并抛出 `ImportError`，调用 `b_dynamic_mxfp4_quant` 断言抛出包含 `Failed to import aiter` 的 `ImportError`。
4. **既有回归测试**保持不变，`e8m0_to_f32`、`should_ignore_layer` 等纯工具继续通过。

本地 Win11 与 WSL 均不编译、不运行 pytest/benchmark；代码提交并 push 到 `edidada/ci` 后由 GitHub Actions `EDIDADA CI` 完成编译、import 校验与 `base-a-test-cpu` 套件执行。CI success 后回写 `docs/issue-49230.md`，更新候选池与已解决索引。
