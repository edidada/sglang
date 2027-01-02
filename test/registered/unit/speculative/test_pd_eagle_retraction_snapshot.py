"""CPU regression tests for preserving EAGLE draft state across PD retraction."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import torch

from sglang.srt.managers import schedule_batch as batch_module
from sglang.srt.runtime_context import get_context
from sglang.srt.speculative import eagle_disaggregation
from sglang.srt.speculative.eagle_disaggregation import (
    build_eagle_disagg_draft_input,
    should_snapshot_retracted_eagle_input,
    snapshot_retracted_eagle_input,
)
from sglang.test.ci.ci_register import register_cpu_ci
from sglang.test.test_utils import CustomTestCase

register_cpu_ci(est_time=2, suite="base-a-test-cpu")

VOCAB = 11


def _spec(rejection_sampling=True):
    return SimpleNamespace(
        speculative_eagle_topk=1,
        speculative_num_steps=3,
        enable_multi_layer_eagle=False,
        speculative_use_rejection_sampling=rejection_sampling,
    )


def _batch(reqs):
    return SimpleNamespace(
        reqs=reqs,
        device="cpu",
        model_config=SimpleNamespace(
            vocab_size=VOCAB,
            hf_config=SimpleNamespace(),
        ),
    )


class TestPdEagleRetractionSnapshot(CustomTestCase):
    def test_overlap_snapshot_survives_row_reuse_and_restores_proposal(self):
        req = SimpleNamespace(
            kv=SimpleNamespace(req_pool_idx=2),
            output_topk_p=None,
            output_topk_index=None,
            hidden_states_tensor=torch.full((4,), -1.0),
            output_dsa_topk_indices=None,
            retraction_draft_probs=None,
        )
        relay = SimpleNamespace(
            topk_p_buf=torch.tensor([[0.0], [0.0], [0.75]]),
            topk_index_buf=torch.tensor([[0], [0], [8]]),
            hidden_states_buf=torch.arange(12, dtype=torch.float32).view(3, 4),
            draft_probs_buf=torch.tensor(
                [[0.1] * VOCAB, [0.1] * VOCAB, [0.2] * VOCAB]
            ),
        )
        snapshot_retracted_eagle_input(
            req, 0, _batch([req]), relay, overlap=True
        )

        # The released row is reused immediately after retraction.
        relay.topk_index_buf[2].fill_(3)
        relay.hidden_states_buf[2].zero_()
        relay.draft_probs_buf[2].zero_()

        torch.testing.assert_close(req.output_topk_p, torch.tensor([0.75]))
        torch.testing.assert_close(req.output_topk_index, torch.tensor([8]))
        torch.testing.assert_close(
            req.hidden_states_tensor, torch.tensor([8.0, 9.0, 10.0, 11.0])
        )
        torch.testing.assert_close(
            req.retraction_draft_probs, torch.full((VOCAB,), 0.2)
        )

        fresh = SimpleNamespace(
            output_topk_p=[0.25],
            output_topk_index=[7],
            hidden_states_tensor=torch.full((4,), 1.0),
            output_dsa_topk_indices=None,
            retraction_draft_probs=None,
        )
        batch = _batch([req, fresh])
        with (
            patch.object(eagle_disaggregation, "get_spec", return_value=_spec()),
            get_context().override_server_args(disable_overlap_schedule=True),
        ):
            spec_info = build_eagle_disagg_draft_input(batch, torch.tensor([1, 2]), None)

        torch.testing.assert_close(
            spec_info.topk_index, torch.tensor([[8], [7]])
        )
        torch.testing.assert_close(spec_info.draft_probs[0], torch.full((VOCAB,), 0.2))
        expected_fresh = torch.nn.functional.one_hot(torch.tensor(7), VOCAB).float()
        torch.testing.assert_close(spec_info.draft_probs[1], expected_fresh)
        self.assertIsNone(req.retraction_draft_probs)

    def test_overlap_snapshot_without_hidden_or_draft_probs_keeps_placeholder(self):
        original_hidden = torch.tensor([1.0, 2.0])
        req = SimpleNamespace(
            kv=SimpleNamespace(req_pool_idx=0),
            output_topk_p=None,
            output_topk_index=None,
            hidden_states_tensor=original_hidden.clone(),
            retraction_draft_probs="stale",
        )
        relay = SimpleNamespace(
            topk_p_buf=torch.tensor([[0.6, 0.7, 0.8]]),
            topk_index_buf=torch.tensor([[2, 3, 4]]),
            hidden_states_buf=None,
            draft_probs_buf=None,
        )
        snapshot_retracted_eagle_input(
            req, 0, _batch([req]), relay, overlap=True
        )
        torch.testing.assert_close(req.hidden_states_tensor, original_hidden)
        torch.testing.assert_close(req.output_topk_index, torch.tensor([2, 3, 4]))
        self.assertIsNone(req.retraction_draft_probs)

    def test_synchronous_snapshot_uses_request_batch_index(self):
        req = SimpleNamespace(
            kv=SimpleNamespace(req_pool_idx=0),
            output_topk_p=None,
            output_topk_index=None,
            hidden_states_tensor=torch.zeros(2),
            retraction_draft_probs=None,
        )
        info = SimpleNamespace(
            topk_p=torch.tensor([[0.3], [0.9]]),
            topk_index=torch.tensor([[4], [9]]),
            hidden_states=torch.tensor([[1.0, 2.0], [3.0, 4.0]]),
            draft_probs=None,
        )
        batch = SimpleNamespace(spec_info=info)
        snapshot_retracted_eagle_input(req, 1, batch, None, overlap=False)
        torch.testing.assert_close(req.output_topk_p, torch.tensor([0.9]))
        torch.testing.assert_close(req.output_topk_index, torch.tensor([9]))
        torch.testing.assert_close(req.hidden_states_tensor, torch.tensor([3.0, 4.0]))
        self.assertIsNone(req.retraction_draft_probs)

    def test_before_retract_callback_runs_before_row_release(self):
        reqs = [
            SimpleNamespace(beam_group=None, kv=SimpleNamespace(req_pool_idx=i))
            for i in range(2)
        ]
        events = []

        class Retirer:
            def retract(self, req, *, evict_for_req_count, offload_kv):
                events.append(("release", req.kv.req_pool_idx))
                req.kv.req_pool_idx = None
                return True

        batch = SimpleNamespace(
            reqs=reqs,
            check_decode_mem=lambda selected_indices=None: len(selected_indices) <= 1,
            filter_batch=lambda keep_indices: events.append(("filter", keep_indices)),
        )
        with (
            patch.object(
                batch_module, "decode_retraction_order", return_value=[0, 1]
            ),
            patch.object(
                batch_module, "beam_retraction_order", side_effect=lambda order, _: order
            ),
        ):
            retracted, aborted = batch_module.retract_decode(
                batch=batch,
                request_retirer=Retirer(),
                before_retract=lambda req, idx: events.append(
                    ("snapshot", req.kv.req_pool_idx, idx)
                ),
            )
        self.assertEqual(
            events,
            [
                ("snapshot", 1, 1),
                ("release", 1),
                ("filter", [0]),
            ],
        )
        self.assertEqual(retracted, [reqs[1]])
        self.assertEqual(aborted, [])

    def test_should_snapshot_only_for_qwen_eagle_decode(self):
        eagle = SimpleNamespace(is_eagle=lambda: True, is_frozen_kv_mtp=lambda: False)
        frozen = SimpleNamespace(is_eagle=lambda: True, is_frozen_kv_mtp=lambda: True)
        plain = SimpleNamespace(is_eagle=lambda: False, is_frozen_kv_mtp=lambda: False)

        def batch(spec, architectures):
            return SimpleNamespace(
                spec_algorithm=spec,
                model_config=SimpleNamespace(
                    hf_config=SimpleNamespace(architectures=architectures)
                ),
            )

        qwen = ["Qwen3_5MoeForConditionalGeneration"]
        self.assertTrue(should_snapshot_retracted_eagle_input(batch(eagle, qwen), "decode"))
        self.assertFalse(
            should_snapshot_retracted_eagle_input(batch(eagle, qwen), "prefill")
        )
        self.assertFalse(
            should_snapshot_retracted_eagle_input(
                batch(eagle, ["SomeOtherForConditionalGeneration"]), "decode"
            )
        )
        self.assertFalse(should_snapshot_retracted_eagle_input(batch(frozen, qwen), "decode"))
        self.assertFalse(
            should_snapshot_retracted_eagle_input(
                batch(plain, ["Qwen4ExpForConditionalGeneration"]), "decode"
            )
        )


if __name__ == "__main__":
    unittest.main()
