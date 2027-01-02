import json
import unittest
from types import SimpleNamespace

import torch

from sglang.srt.arg_groups.fields.exec_ import ExecFeatures
from sglang.srt.arg_groups.model_override_base import resolving_view
from sglang.srt.arg_groups.serving_hook import handle_watermark_config
from sglang.srt.sampling.watermarking import WatermarkDetector, detect
from sglang.srt.sampling.watermarking.config import (
    WatermarkConfigError,
    load_watermark_config,
)
from sglang.srt.sampling.watermarking.gumbel import adapter
from sglang.srt.server_args import ServerArgs
from sglang.test.ci.ci_register import register_cpu_ci
from sglang.test.test_utils import CustomTestCase

register_cpu_ci(est_time=5, suite="base-a-test-cpu")


class TestGumbelContextBudget(CustomTestCase):
    def test_load_watermark_config_validates_max_contexts(self):
        config = load_watermark_config(
            json.dumps({"max_contexts": 8192}), algorithm="gumbel"
        )
        self.assertEqual(config.max_contexts, 8192)
        for invalid in (0, -1, True, "4096", 1.5):
            with self.assertRaises(WatermarkConfigError):
                load_watermark_config(
                    json.dumps({"max_contexts": invalid}), algorithm="gumbel"
                )
        with self.assertRaisesRegex(WatermarkConfigError, "not supported"):
            load_watermark_config(
                json.dumps({"key": "1", "max_contexts": 8192}), algorithm="synthid"
            )

    def test_server_config_resolves_watermark_max_contexts(self):
        args = ServerArgs(
            model_path="dummy",
            device="cuda",
            enable_watermark=True,
            watermark_config=json.dumps({"max_contexts": 8192}),
        )
        handle_watermark_config(args)
        self.assertEqual(resolving_view(args).watermark_max_contexts, 8192)
        self.assertEqual(ExecFeatures().watermark_max_contexts, 4096)

    def test_default_and_pool_row_limit(self):
        for features, width, expected in (
            (ExecFeatures(), 8192, 4096),
            (ExecFeatures(watermark_max_contexts=2), 32, 2),
            (ExecFeatures(watermark_max_contexts=8192), 16384, 8192),
            (ExecFeatures(watermark_max_contexts=8192), 32, 32),
        ):
            state = adapter.make_engine(
                features,
                max_num_reqs=2,
                max_contexts_per_req=width,
                vocab_size=8,
                device="cpu",
            ).state
            self.assertEqual(state.watermarked_context_hashes.shape, (2, expected))
            self.assertEqual(state.context_history_positions.shape, (expected,))
        self.assertEqual(WatermarkDetector("1").max_contexts, 4096)

    def test_pd_handoff_compares_effective_budget(self):
        def settings(budget, width):
            features = ExecFeatures(watermark_max_contexts=budget)
            engine = adapter.make_engine(
                features,
                max_num_reqs=1,
                max_contexts_per_req=width,
                vocab_size=8,
                device="cpu",
            )
            return engine.handoff_settings(features)

        prefill = settings(8192, 4096)
        self.assertEqual(prefill, settings(4096, 8192))
        self.assertNotEqual(prefill, settings(8192, 8192))
        self.assertNotEqual(prefill, settings(2048, 4096))

    def test_retracted_request_and_detector_cross_4096(self):
        budget = 4100
        args = ServerArgs(
            model_path="dummy",
            device="cuda",
            enable_watermark=True,
            watermark_config=json.dumps(
                dict(
                    key="1",
                    context_window=1,
                    default_enabled=True,
                    max_contexts=budget,
                )
            ),
        )
        handle_watermark_config(args)
        features = resolving_view(args)
        state = adapter.make_engine(
            features,
            max_num_reqs=1,
            max_contexts_per_req=8192,
            vocab_size=budget + 2,
            device="cpu",
        ).state

        # The prompt and first output share ID 0, so this stream has one repeat.
        output = list(range(budget))
        req = SimpleNamespace(
            origin_input_ids=[0],
            output_ids=output,
            sampling_params=SimpleNamespace(watermark=None, top_k=2),
        )
        history = adapter._committed_context_hashes(req, features)
        self.assertEqual(len(history), budget - 1)
        slot = torch.tensor([0])
        state.init_from_prompt(slot, [[output[-1]]], [history])
        info = SimpleNamespace(
            facts=SimpleNamespace(max_top_k=2),
            temperatures=torch.ones(1),
            top_ks=torch.tensor([2]),
            top_ps=torch.ones(1),
            min_ps=torch.zeros(1),
        )
        logits = torch.full((1, budget + 2), -torch.inf)
        logits[:, -2:] = 0  # Both candidates give the next step a fresh context.
        original = logits.clone()
        params = (
            slot,
            info,
            torch.tensor([1]),
            torch.tensor([1]),
            torch.tensor([True]),
        )
        state.force(logits, *params)
        self.assertEqual(torch.isfinite(logits).sum().item(), 1)
        token = logits.argmax(dim=1)
        output.append(token.item())
        state.append(slot, token)
        logits = original.clone()
        state.force(logits, *params)
        self.assertTrue(torch.equal(logits, original))
        self.assertEqual(state.num_watermarked_contexts.item(), budget)

        detector = WatermarkDetector("1", context_window=1, max_contexts=budget)
        result = detector.detect_tokens(range(budget + 1))
        self.assertTrue(result.prefix_limit_reached)
        self.assertEqual(result.tokens_examined, budget + 1)
        self.assertEqual(result.key_a_all_positions.num_contexts, budget)
        default_result = WatermarkDetector("1", context_window=1).detect_tokens(
            range(budget + 1)
        )
        self.assertTrue(default_result.prefix_limit_reached)
        self.assertEqual(default_result.tokens_examined, 4097)
        self.assertEqual(default_result.key_a_all_positions.num_contexts, 4096)
        self.assertEqual(
            detect(range(budget + 1), key="1", context_window=1, max_contexts=budget)
            .tokens_examined,
            budget + 1,
        )
        with self.assertRaises(ValueError):
            WatermarkDetector("1", max_contexts=0)


if __name__ == "__main__":
    unittest.main()
