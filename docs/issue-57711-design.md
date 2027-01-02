# Issue #57711 设计：清理 EOL / 不受支持的依赖版本声明

## 问题复现

上游 issue：[sgl-project/sglang#57711](https://github.com/sgl-project/sglang/issues/57711)

`eolaudit` 扫描仓库声明的语言版本与依赖锁文件，发现以下不受支持或已无法解析的 pin：

| 文件 | 发现 | 问题 |
|---|---|---|
| `3rdparty/amd/wheel/sglang/pyproject.toml` | `requires-python = ">=3.10"` | Python 3.10 已于 2026-10-01 EOL |
| `examples/plugins/forward_hot_reload/pyproject.toml` | `requires-python = ">=3.10"` | 同上 |
| `python/sglang/kernels/ops/attention/flash_attn/cute/pyproject.toml` | `requires-python = ">=3.10"` 及 `Programming Language :: Python :: 3.10` classifier | 同上 |
| `sgl-router/pyproject.toml` | `requires-python = ">=3.8"` | Python 3.8 已于 2024-10-07 EOL |
| `tools/sglang-simulator/bindings/python/pyproject.toml` | 路径已变为 `tools/sglang-simulator/pyproject.toml`，且缺少 `requires-python` | 未声明最低 Python 版本 |
| `rust/rust-toolchain.toml`、`sgl-router/rust-toolchain.toml` | `channel = "1.92"` | Rust 1.92 已不受支持，当前稳定版为 1.101.0 |
| `rust/Cargo.lock` | `chacha20 0.10.1`、`pin-project-lite 0.2.17` | 版本已从 crates.io yanked |
| `sgl-router/Cargo.lock` | `pin-project-lite 0.2.17` | 版本已从 crates.io yanked |

主 Python 包 `python/pyproject.toml` 已声明 `requires-python = ">=3.11"`，但上述独立构建的子工程没有同步，导致从源码构建这些组件时仍会接受或请求不受支持的运行时。

## 根因

- 子工程（AMD wheel、插件示例、Flash Attention CUTE kernel、sgl-router、simulator）各自维护 `pyproject.toml`，最低 Python 版本声明长期未跟随主线最低版本（3.11）。
- 两个 Rust 工作区固定了 1.92 工具链，而 Rust 只支持当前稳定版；锁文件里还残留了两个被 yanked 的 crate 版本。
- 缺少一个静态守卫测试，因此 EOL 依赖声明可以悄悄回归。

## 修复方案

1. **Python 最低版本统一到 3.11**：上述四个 `requires-python` 改为 `>=3.11`；simulator 的 `pyproject.toml` 新增 `requires-python = ">=3.11"`；CUTE 的 `pyproject.toml` 移除 Python 3.10 classifier。
2. **Rust 工具链固定到当前稳定版**：两个 `rust-toolchain.toml` 的 `channel` 从 `1.92` 更新为 `1.101`（当前稳定版 1.101.0）。
3. **更新 yanked crate**：用 `cargo update -p chacha20 -p pin-project-lite` 解析同一兼容线内的补丁版本：
   - `rust/Cargo.lock`: `chacha20 0.10.1 -> 0.10.2`，`pin-project-lite 0.2.17 -> 0.2.19`；
   - `sgl-router/Cargo.lock`: `pin-project-lite 0.2.17 -> 0.2.19`（`chacha20` 已是 0.10.2）。
4. 不修改 Python 运行时逻辑；这是一次构建/依赖声明配置修复。

## 测试计划

新增纯 CPU 单测 `test/registered/unit/tooling/test_dependency_support_pins.py`（`register_cpu_ci(est_time=1, suite="base-a-test-cpu")`）：

- 解析每个相关 `pyproject.toml` 的 `requires-python`，断言下界不低于 3.11，且不存在 Python 3.10 classifier；
- 解析两个 `rust-toolchain.toml`，断言 channel 不低于 `1.101`；
- 解析两个 `Cargo.lock`，断言其中不再包含 yanked 的 `chacha20 0.10.1` 与 `pin-project-lite 0.2.17`。

本地 Win11 / WSL 不编译、不运行 pytest；由 push 后的 GitHub Actions **EDIDADA CI** 执行 Rust 构建、Python 编译/import 和完整 `base-a-test-cpu` 套件验证。
