# Issue #63425：NIXL PD 分离 DCP 重排下 Prefill PP 阶段层号映射错位

- Issue：https://github.com/sgl-project/sglang/issues/63425
- 标题：`[Bug] disaggregation/nixl: _prepare_payload_xfer maps all PP stages to decode layers [0, n_src) under DCP relayout when kv_layer_ids is empty`
- 分支：`edidada/ci`
- 状态：**已修复，GitHub Actions 验证通过**

## 1. 问题现象

PD 分离（Prefill/Decode 分离）+ NIXL 传输后端，开启 Decode Context Parallel（DCP）重排
（Prefill `dcp_size=1` -> Decode `dcp_size>1`，`requires_dcp_relayout=True`），
同时 Prefill 使用流水线并行（`pp_size>1` -> Decode `pp_size=1`）时：

- 标准 CUDA MLA（`MLATokenToKVPool`）和 DSA（`DSATokenToKVPool`）池对外导出的
  `kv_layer_ids` 为空（`()`）。
- 每个 Prefill PP stage 把自己的 `n_src` 个局部层，全部映射到 Decode 的
  `[0, n_src)`，而不是本 stage 对应的全局层区间
  `[prefill_start_layer, prefill_start_layer + n_src)`。
- 结果：低层被多个 Prefill stage 并发写（写写竞争）；不均分时（如 27 层按
  `13 + 14` 切分）stage 1 的层 26 被写到 Decode 层 13，层 14..26 永远不会被写入；
  Decode 返回 HTTP 200 但输出静默截断，服务端日志没有任何报错。

## 2. 根因定位

1. `python/sglang/srt/mem_cache/static_kv_storage.py` 的 `_static_owner_region`：
   标准 CUDA MLA / DSA 池 `layer_router.wrapped_view()` 为 `None`，双方导出
   `kv_layer_ids = ()`。
2. `python/sglang/srt/disaggregation/nixl/conn.py` 的
   `NixlKVManager._prepare_payload_xfer`：DCP 分支无条件调用
   `resolve_dcp_dst_entry_indices(self.kv_args.kv_layer_ids, layout.kv_layer_ids, n_src, n_dst)`，
   没有像 Mooncake DCP 路径那样先判断 layer ids 是否为空。
3. `python/sglang/srt/disaggregation/utils.py` 的 `resolve_dcp_dst_entry_indices`：
   当 `src_layer_ids` 和 `dst_layer_ids` 均为空时直接返回 `list(range(n_src))`，
   完全忽略 `pp_size`、`prefill_start_layer`、`num_draft_entries`。
4. 对照实现：
   - NIXL 非 DCP 路径 `_build_transfer_dst_indices`：通过
     `_mla_kv_entry_span_with_pp` / `get_mla_kv_ptrs_with_pp` 保留 Prefill PP 层区间；
   - Mooncake DCP 路径 `send_kvcache_dcp`：先判断 `src_layer_ids or layout.kv_layer_ids`，
     为空时改用 `get_mla_kv_ptrs_with_pp` 保留 PP 区间；
   - Mori 的 `_get_mha_kv_key_slices` / `_get_mla_kv_key_slices` 同样先判断再走 PP 区间。
   只有 NIXL 的 DCP 分支漏了这个判断。

## 3. 修复思路

只改 `python/sglang/srt/disaggregation/nixl/conn.py` 的 `_prepare_payload_xfer` DCP 分支：

- 当 Prefill 或 Decode 任一方提供 `kv_layer_ids` 时，保持现有
  `resolve_dcp_dst_entry_indices` 的按层号配对逻辑不变。
- 当双方 `kv_layer_ids` 均为空（普通 MLA / DSA 池）时，改为调用
  `self.get_mla_kv_ptrs_with_pp(list(range(n_src)), list(range(n_dst)))` 取
  `dst_indices`：
  - 覆盖 Prefill 本 PP stage 的全局层区间
    `[prefill_start_layer, prefill_start_layer + (n_src - num_draft_entries))`；
  - Prefill 带 draft entries 时，把 draft 映射到 Decode 池尾部（`dst[-num_draft:]`）；
  - Decode 单侧开启投机解码新增的尾部 draft entries 不会被 Prefill 误写；
  - 与 NIXL 非 DCP 路径、Mooncake/Mori DCP 路径行为一致。
- 不修改公共 helper `resolve_dcp_dst_entry_indices` 的语义，避免影响 Mooncake / Mori
  已经显式判空的调用方。

## 4. 测试方案

按约定：本地 Win11 与 WSL 都不编译/不跑 pytest，测试只在 GitHub Actions 上执行。

1. 新增 CPU 单元回归测试
   `test/registered/unit/disaggregation/test_nixl_dcp_pp_dst_indices.py`，
   通过 `register_cpu_ci(est_time=3, suite="base-a-test-cpu")` 注册到
   `base-a-test-cpu` 套件，由本仓库 `.github/workflows/edidada-ci.yml`
   （EDIDADA CI）在 push 到 `edidada/ci` 时编译并运行。
2. 测试用例（全部纯 CPU、无模型权重、无 NIXL RDMA）：
   - 8 层、Prefill `PP=2`（`4+4`）-> Decode `PP=1, DCP=2`：两个 stage 的
     `dcp_dst_region_indices` 分别为 `[0,1,2,3]`、`[4,5,6,7]`；
   - 27 层不均分 `13+14`：两个 stage 区间无重叠，并集恰好覆盖 `0..26`；
   - Decode 单侧带尾部 draft entry（`n_dst = n_src + 1`）：索引不包含 draft 尾部；
   - Prefill 带 draft entries：目标层映射到本 stage 区间，draft 映射到 Decode 尾部；
   - 双方提供 `kv_layer_ids` 时仍按层号配对（回归保护）。
3. 通过 EDIDADA CI 的 `Compile and install SGLang from source`、`Verify build`、
   `Run CPU unit tests (base-a-test-cpu)` 全部步骤后，把实际运行结论补写回本文档。

## 5. 涉及文件

- `python/sglang/srt/disaggregation/nixl/conn.py`（修复）
- `test/registered/unit/disaggregation/test_nixl_dcp_pp_dst_indices.py`（新增回归测试）
- `docs/issue-63425-nixl-dcp-pp-span.md`（本文档）

## 6. 验证结论

- 修复提交：`de4cc9be8d`（`fix(nixl): keep prefill PP layer span in DCP relayout when kv_layer_ids is empty (#63425)`）
- GitHub Actions 运行：EDIDADA CI，run `53159699619`
  - 链接：https://github.com/edidada/sglang/actions/runs/53159699619
  - 结果：**success**（2027-01-01T15:35:48Z -> 2027-01-01T16:13:17Z，约 37 分钟）
  - 所有步骤通过：`Compile and install SGLang from source`、`Verify build`、
    `Run CPU unit tests (base-a-test-cpu)` 等
- 新增回归测试 `test/registered/unit/disaggregation/test_nixl_dcp_pp_dst_indices.py`
  已纳入 `base-a-test-cpu` 套件并在该次运行中执行：
  `{"file": "test/registered/unit/disaggregation/test_nixl_dcp_pp_dst_indices.py", "passed": true, "elapsed": 2}`
- 覆盖的 5 个用例全部通过：
  1. `test_even_split_maps_each_stage_to_its_layer_span`：8 层 `4+4`，两个 Prefill
     PP stage 分别映射到 `[0,1,2,3]`、`[4,5,6,7]`；
  2. `test_uneven_split_tiles_decode_layers_exactly_once`：27 层 `13+14`，两个 stage
     区间无重叠，并集恰好覆盖 `0..26`；
  3. `test_decode_only_draft_tail_is_not_targeted`：Decode 单侧 draft 尾部不被 Prefill 写入；
  4. `test_prefill_draft_entries_map_to_decode_tail`：Prefill draft entries 映射到 Decode 尾部；
  5. `test_explicit_layer_ids_still_pair_by_layer_id`：显式 `kv_layer_ids` 仍按层号配对。
- 说明：按约定本地 Win11 与 WSL 均未编译、未跑 pytest，全部编译与测试由 GitHub Actions
  完成；本次仅做 CPU 单元级验证，未复现 issue 中的 4x GB200 真实模型 E2E，
  但修复后每个 Prefill PP stage 写回 Decode 的层区间与 Mooncake/Mori 及 NIXL 非 DCP
  路径保持一致，不再出现重叠写与漏写。
