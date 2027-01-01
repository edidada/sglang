# Issue #60086 修复设计：Dense Prefill 的空 `state_wire` 不应绕过 Decode 的 DFLASH Ring 校验

- Issue: <https://github.com/sgl-project/sglang/issues/60086>
- 标题: `[Bug] Empty state_wire ([]) stripped to None silently bypasses check_state_wire for Decode-only DRAFT_RING / CORRECTOR_RING`
- 仓库/分支: `D:\develops\git\github\py\sglang`，`edidada/ci`
- 目标: 修复 Decode 侧把“现代 dense prefill 明确注册的空 state 列表 `[]`”误判为“未上报 state 的旧版 prefill（`None`）”，导致 `check_state_wire` 提前返回、Decode-only DFLASH draft KV ring 检查被绕过的问题；不改变现有 PD `/route` 线格式的向后兼容语义，不直接向上游提 PR。

## 1. 问题复现

1. Prefill 是 dense/MLA 模型，不注册任何 state entry：`state_wire(kv_args) == []`。
2. Prefill 在 bootstrap 注册和 `_handle_route_get` 中因为 `if wire:` / `if not info.state_wire:` 把 `[]` 省略，Decode 反序列化得到 `info.state_wire is None`。
3. Decode 启用 DFLASH draft KV ring，自己的 `decode_wire == [["draft_ring", None], ["request_row", None]]`。
4. `CommonKVManager._check_prefill_state_entries` 调用 `check_state_wire(None, decode_wire)`；该函数在 `prefill_wire is None` 时直接返回，跳过了 `utils.py` 中针对 `DRAFT_RING`/`CORRECTOR_RING` 的显式不匹配检查。
5. Decode 接受不兼容的 Prefill，后续可能在未初始化或陈旧的 ring 内存上执行 draft attention。

现状下“没有 state entry 的旧版 prefill”不携带 `aux_item_lens`；当前版本的 prefill 无论是否有 state entry 都会上报 `aux_item_lens`（即使为空列表或普通 metadata 行大小列表）。这个字段差异可以在不改变 `/route` 响应字段集合的前提下区分两种情况。

复现的核心纯 Python 路径是：

- `PrefillServerInfo.state_wire` 为 `None`
- `PrefillServerInfo.aux_item_lens` 非 `None`
- Decode 的 `state_wire(self.kv_args)` 非空（例如带 `draft_ring` / `request_row`）

## 2. 根因

- `python/sglang/srt/disaggregation/common/conn.py::CommonKVManager._check_prefill_state_entries` 只把 `info.state_wire` 和 `info.state_wires` 原样传给校验函数。
- `CommonKVManager.register_to_bootstrap` 与 `CommonKVBootstrapServer._handle_route_get` 为兼容旧 Decode，省略空的 `state_wire`/`state_wires`；于是当前 dense Prefill 的“空列表”与旧 Prefill 的“未上报”在 Decode 侧都变成 `None`。
- `python/sglang/srt/disaggregation/utils.py::check_state_wire` 将 `None` 定义为“对方未上报，跳过校验”。

## 3. 修复方案

只修改 Decode 侧的 `_check_prefill_state_entries`，在进入 `check_state_wire` 前补全语义：

```python
prefill_wire = info.state_wire
if prefill_wire is None and info.aux_item_lens is not None:
    # Current prefills always state their aux rows, even when they have no
    # state entries. The empty wire is omitted on the wire for older decodes.
    prefill_wire = []
check_state_wire(prefill_wire, decode_wire)
```

行为矩阵：

| Prefill 情况 | `state_wire` | `aux_item_lens` | Decode 侧处理 |
|---|---:|---:|---|
| 当前 dense Prefill（显式空 state） | `None`（线上省略） | 非 `None` | 推断 `prefill_wire = []`，参与 `check_state_wire`，Decode 带 ring 时报错 |
| 旧版未上报 state 的 Prefill | `None` | `None` | 保持 `None`，仍跳过校验，保持向后兼容 |
| 当前有 state entry 的 Prefill | 非空列表 | 非 `None` | 走原逻辑逐个位置校验 |
| 多 PP stage 且 stage 间 state 不同 | `None`，`state_wires` 非空 | 非 `None` | 仍走原 `state_wires` 分支 |

选择只做 Decode 侧推断，而不是修改 `/route` 响应去显式发送 `"state_wire": []`：这样旧 Decode 看到的响应字段集合不变，也保留现有回归测试 `test_a_dense_prefill_answers_as_before_state_entries` 的兼容性保证；同时足够堵住当前 Decode 静默接受 Decode-only ring 的路径。

## 4. 测试计划

在 `test/registered/unit/disaggregation/test_unified_window_wire.py`（已注册 `register_cpu_ci(est_time=2, suite="base-a-test-cpu")`）补充纯 CPU 单元测试，不依赖 GPU/模型权重：

1. **当前 dense prefill + Decode DFLASH ring**：通过 `CommonKVBootstrapServer` 注册 `state_wire=[]`、`aux_item_lens=[]` 的 prefill；确认 `/route` 响应仍省略 `state_wire` 但保留空 `aux_item_lens`；构造带 `draft_ring`/`request_row` 的 Decode，调用 `_check_prefill_state_entries`，断言抛出包含 `only the decode server registers a DFLASH draft KV ring` 的 `RuntimeError`。
2. **当前 dense prefill + dense Decode**：双方 state wire 均为空，校验通过，不误报。
3. **旧版 prefill + Decode DFLASH ring**：`state_wire=None` 且 `aux_item_lens=None`，校验保持跳过（向后兼容）。
4. **当前 dense prefill + 普通 state entry Decode**：推断 `[]` 后触发 `PD state entry mismatch`，而不是静默接受。

本地 Win11 和 WSL 均不编译、不运行 pytest/benchmark；提交并 push 到 `edidada/ci` 后由 GitHub Actions `EDIDADA CI` 负责编译、import 校验及 `base-a-test-cpu` suite 执行。CI 通过后再回写 `docs/issue-60086.md`，更新候选池和已解决索引。
