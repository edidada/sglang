"""CPU regression tests for issue #63425.

NIXL PD disaggregation with DCP relayout (prefill dcp=1 -> decode dcp>1) and a
pipelined prefill (pp>1 -> decode pp=1): plain MLA/DSA pools export empty
kv_layer_ids, so `_prepare_payload_xfer` must map each Prefill PP stage to its
own global layer span on the unpipelined Decode peer instead of `[0, n_src)`.
"""

import unittest
from types import SimpleNamespace

from sglang.srt.disaggregation.nixl.conn import NixlKVManager
from sglang.test.ci.ci_register import register_cpu_ci
from sglang.test.nixl_utils import nixl_peer, nixl_peer_layout
from sglang.test.test_utils import CustomTestCase

register_cpu_ci(est_time=3, suite="base-a-test-cpu")

PAGE_SIZE = 4
TOKEN_BYTES = 64
PAGE_BYTES = PAGE_SIZE * TOKEN_BYTES


def _pp_layer_split(total: int, pp: int):
    """(start_layer, num_layers) per PP rank, remainder to the last ranks."""
    base, rem = divmod(total, pp)
    out, start = [], 0
    for rank in range(pp):
        num = base + (1 if rank >= pp - rem else 0)
        out.append((start, num))
        start += num
    return out


def _prefill_manager(
    *,
    pp_size: int,
    pp_rank: int,
    start_layer: int,
    num_layers: int,
    num_draft_entries: int = 0,
    kv_layer_ids=(),
):
    target_layers = num_layers - num_draft_entries
    mgr = object.__new__(NixlKVManager)
    mgr.is_mla_backend = True
    mgr.is_hybrid_mla_backend = False
    mgr.pp_size = pp_size
    mgr.pp_rank = pp_rank
    mgr.attn_tp_size = 1
    mgr.dcp_size = 1
    mgr.dcp_rank = 0
    mgr.kv_args = SimpleNamespace(
        page_size=PAGE_SIZE,
        prefill_start_layer=start_layer,
        prefill_end_layer=start_layer + target_layers,
        kv_data_ptrs=[0x1000 + i * 0x1000 for i in range(num_layers)],
        kv_item_lens=[PAGE_BYTES] * num_layers,
        kv_layer_ids=list(kv_layer_ids),
        num_draft_entries=num_draft_entries,
        mla_compression_ratios=None,
    )
    return mgr


def _decode_peer(
    *,
    num_target: int,
    num_draft: int = 0,
    dcp_size: int = 2,
    dcp_rank: int = 0,
    kv_layer_ids=(),
):
    n_dst = num_target + num_draft
    item_lens = [PAGE_BYTES] * num_target + [PAGE_BYTES * dcp_size] * num_draft
    return nixl_peer(
        None,
        "decode_0",
        addr=("127.0.0.1", 5555),
        kv=[0x2000 + i * 0x1000 for i in range(n_dst)],
        aux=(0,),
        layout=nixl_peer_layout(
            dcp_size=dcp_size,
            dcp_rank=dcp_rank,
            kv_item_len=PAGE_BYTES,
            kv_item_lens=item_lens,
            kv_mem_kinds=["VRAM"] * n_dst,
            kv_layer_ids=list(kv_layer_ids),
        ),
        dst_homogeneous_mem_kind="VRAM",
    )


class TestNixlDcpPpDstIndices(CustomTestCase):
    def _dst_indices(self, mgr, peer):
        prepared = mgr._prepare_payload_xfer(peer)
        return prepared.dcp_dst_region_indices

    def test_even_split_maps_each_stage_to_its_layer_span(self):
        num_layers = 8
        for rank, (start, num) in enumerate(_pp_layer_split(num_layers, 2)):
            with self.subTest(pp_rank=rank):
                mgr = _prefill_manager(
                    pp_size=2,
                    pp_rank=rank,
                    start_layer=start,
                    num_layers=num,
                )
                peer = _decode_peer(num_target=num_layers)
                self.assertEqual(
                    self._dst_indices(mgr, peer), list(range(start, start + num))
                )

    def test_uneven_split_tiles_decode_layers_exactly_once(self):
        num_layers = 27
        covered = []
        for rank, (start, num) in enumerate(_pp_layer_split(num_layers, 2)):
            mgr = _prefill_manager(
                pp_size=2,
                pp_rank=rank,
                start_layer=start,
                num_layers=num,
            )
            peer = _decode_peer(num_target=num_layers)
            indices = self._dst_indices(mgr, peer)
            self.assertEqual(indices, list(range(start, start + num)))
            covered += indices
        self.assertEqual(sorted(covered), list(range(num_layers)))
        self.assertEqual(len(covered), len(set(covered)))

    def test_decode_only_draft_tail_is_not_targeted(self):
        num_layers = 8
        num_draft = 2
        for rank, (start, num) in enumerate(_pp_layer_split(num_layers, 2)):
            with self.subTest(pp_rank=rank):
                mgr = _prefill_manager(
                    pp_size=2,
                    pp_rank=rank,
                    start_layer=start,
                    num_layers=num,
                )
                peer = _decode_peer(num_target=num_layers, num_draft=num_draft)
                indices = self._dst_indices(mgr, peer)
                self.assertEqual(indices, list(range(start, start + num)))
                self.assertTrue(all(i < num_layers for i in indices))

    def test_prefill_draft_entries_map_to_decode_tail(self):
        num_layers = 8
        num_draft = 2
        for rank, (start, num) in enumerate(_pp_layer_split(num_layers, 2)):
            with self.subTest(pp_rank=rank):
                mgr = _prefill_manager(
                    pp_size=2,
                    pp_rank=rank,
                    start_layer=start,
                    num_layers=num + num_draft,
                    num_draft_entries=num_draft,
                )
                peer = _decode_peer(num_target=num_layers, num_draft=num_draft)
                indices = self._dst_indices(mgr, peer)
                self.assertEqual(
                    indices,
                    list(range(start, start + num))
                    + list(range(num_layers, num_layers + num_draft)),
                )

    def test_explicit_layer_ids_still_pair_by_layer_id(self):
        num_layers = 8
        start, num = 4, 4
        mgr = _prefill_manager(
            pp_size=2,
            pp_rank=1,
            start_layer=start,
            num_layers=num,
            kv_layer_ids=list(range(start, start + num)),
        )
        peer = _decode_peer(
            num_target=num_layers, kv_layer_ids=list(range(num_layers))
        )
        self.assertEqual(self._dst_indices(mgr, peer), list(range(start, start + num)))


if __name__ == "__main__":
    unittest.main()
