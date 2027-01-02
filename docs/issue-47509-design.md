# Issue #47509 设计：多节点 Rust server 不应发布 loopback 控制端点

## 问题复现

- Issue: https://github.com/sgl-project/sglang/issues/47509
- 标题: `[Bug] rust-server: gather_server_endpoints can advertise a loopback or unroutable address to other nodes, and only warns`
- 状态复核: OPEN，无 assignee，`closedByPullRequestsReferences` 为空，无 `docs/issue-47509.md`；关联的历史 PR #47534 / #60135 均已关闭，#47519 仅处理 relayed control request 的目标 rank 归属，不解决端点地址选择。

在 `SGLANG_RUST_SERVER=1`、`--nnodes > 1` 且开启 DP/attention-DP 时，每个节点会调用 `RustServer.gather_server_endpoints()` 发布本 rank 的 Rust listener 地址，其他节点的控制面请求（`/flush_cache`、`/start_profile`、`/weights_checker`、`/internal_states` 等）通过该表做 fan-out。

当前实现有两个缺口：

1. `_advertised_host()` 在绑定 wildcard 地址（`""` / `0.0.0.0` / `::`）时直接调用 `get_local_ip_auto(fallback="127.0.0.1")`，它只按网卡枚举或默认路由探测选择地址，不保证位于各 rank 实际 rendezvous 的网络上；在 multi-homed 主机上可能发布管理网、容器网桥地址，探测失败时还会 fallback 到 `127.0.0.1`。
2. `gather_server_endpoints()` 对多节点 + loopback 只打印 warning，仍然把 `http://127.0.0.1:<port>` 发布到 `rust_server_endpoints`。由于每个节点的 listener 端口是相同的 node-local offset，其他节点拨号 `127.0.0.1:<port>` 会连到自己节点上相同 offset 的 listener，控制请求被错误 rank 处理，产生错误路由或假成功。

## 根因

`python/sglang/srt/rust_server/server.py` 中：

- wildcard 绑定地址只依赖通用本机 IP 探测，没有利用 `parallel.dist_init_addr` 已经给出的“节点之间实际可达网络”信息；
- loopback 校验仅 `logger.warning`，没有作为配置错误进入已有的 per-rank `address_error` 汇总路径，因此不会在所有 rank 的 collective 结果校验阶段统一拒绝启动。

## 修复方案

1. 新增纯 Python 辅助函数 `_local_ip_towards(dist_init_addr)`：解析 rendezvous 地址后，用 UDP socket 对目标 `connect()`（只做内核路由选择，不发送报文），读取 `getsockname()[0]` 得到本机通往其他节点的接口地址；解析或 socket 操作失败时返回 `None`，由调用方回退到既有 `get_local_ip_auto()`。
2. 调整 `RustServer._advertised_host()`：
   - 仅当绑定地址是 wildcard、`nnodes > 1` 且用户没有显式设置 `SGLANG_HOST_IP` / `HOST_IP` 时，优先用 `_local_ip_towards(parallel.dist_init_addr)` 推导发布地址；
   - 无法推导时保持原行为调用 `get_local_ip_auto(fallback="127.0.0.1")`；
   - 单节点、显式 `--host`、显式 `SGLANG_HOST_IP` 以及原有 IPv4 listener 对 IPv6 loopback 的特例行为不变。
3. 调整 `RustServer.gather_server_endpoints()`：
   - 当 `nnodes > 1`、发布地址是 loopback（`localhost` / `127.0.0.1` / `::1` 等）且 rendezvous 地址不是 loopback 时，不再只 warning，而是在 listener 的条目上写入 `address_error`（包含 dp rank、loopback endpoint、节点数与 `dist_init_addr`），复用 gather 后的统一错误检查让所有 rank 一致抛出 `ValueError` 拒绝启动；
   - 多节点但在本机用 loopback rendezvous 模拟的场景仍允许 loopback；
   - 原 IPv4/IPv6 绑定不匹配的 `address_error` 逻辑保持不变。

## 测试计划

新增 `test/registered/unit/entrypoints/test_rust_server_endpoint_host.py`，注册 `register_cpu_ci(est_time=2, suite="base-a-test-cpu")`，纯 CPU mock 测试（不需要 GPU、Rust 扩展或真实网络）：

1. 多节点 wildcard 绑定 + 非 loopback rendezvous 时，通过 mock UDP socket 验证 `_advertised_host()` 从 `connect()` 到 rendezvous 的路由结果取得发布地址，而不是使用管理网/默认探测返回的地址；
2. UDP 探测抛 `OSError` 时正确回退到 `get_local_ip_auto()`；
3. 多节点显式 loopback `--host` 或探测结果 loopback + 非 loopback rendezvous 时，`gather_server_endpoints()` 抛出包含 loopback endpoint 与 rendezvous 地址的 `ValueError`；
4. 多节点但 rendezvous 本身为 loopback 时允许发布 loopback 地址；
5. 显式设置 `SGLANG_HOST_IP` 时保留用户覆盖，不覆盖为 UDP 探测结果。

本地不编译、不运行 pytest；提交后推送触发 EDIDADA CI，由 `base-a-test-cpu` 执行验证。
