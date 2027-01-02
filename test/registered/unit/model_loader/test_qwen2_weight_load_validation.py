"""Pure-CPU tests for Qwen2 checkpoint completeness validation (#55882)."""

import re
import unittest
from types import SimpleNamespace

import torch
from torch import nn

from sglang.srt.model_loader.loader import _load_validated_weights
from sglang.srt.models.qwen2 import Qwen2ForCausalLM
from sglang.test.ci.ci_register import register_cpu_ci
from sglang.test.test_utils import CustomTestCase

register_cpu_ci(est_time=3, suite="base-a-test-cpu")


class Qwen2WeightLoadValidationTest(CustomTestCase):
    CHECKPOINT_NAMES = (
        "model.layers.0.self_attn.q_proj.weight",
        "model.layers.0.self_attn.k_proj.weight",
        "model.layers.0.self_attn.v_proj.weight",
        "model.layers.0.self_attn.o_proj.weight",
        "model.layers.0.mlp.gate_proj.weight",
        "model.layers.0.mlp.up_proj.weight",
        "model.layers.0.mlp.down_proj.weight",
    )

    @staticmethod
    def _add_parameter(module, name):
        param = nn.Parameter(torch.zeros(1))

        def _load(param, weight, *args):
            with torch.no_grad():
                param.data.add_(weight)

        param.weight_loader = _load
        setattr(module, name, param)

    def _make_model(self):
        model = Qwen2ForCausalLM.__new__(Qwen2ForCausalLM)
        nn.Module.__init__(model)
        model.config = SimpleNamespace(tie_word_embeddings=False)
        model.quant_config = None

        inner = nn.Module()
        inner.start_layer = 0
        inner.end_layer = 1
        layer = nn.Module()
        layer.self_attn = nn.Module()
        for proj in ("qkv_proj", "o_proj"):
            submodule = nn.Module()
            self._add_parameter(submodule, "weight")
            setattr(layer.self_attn, proj, submodule)
        layer.mlp = nn.Module()
        for proj in ("gate_up_proj", "down_proj"):
            submodule = nn.Module()
            self._add_parameter(submodule, "weight")
            setattr(layer.mlp, proj, submodule)
        inner.layers = nn.ModuleList([layer])
        model.model = inner
        return model

    def _weights(self, missing=()):
        missing = set(missing)
        for name in self.CHECKPOINT_NAMES:
            if name not in missing:
                yield name, torch.ones(1)

    def test_complete_checkpoint_loads(self):
        model = self._make_model()
        _load_validated_weights(model, self._weights())
        self.assertFalse(model._track_full_weight_load)

    def test_missing_direct_parameter_raises(self):
        model = self._make_model()
        with self.assertRaisesRegex(
            ValueError,
            r"Following weights were not initialized from checkpoint: "
            r"\['model\.layers\.0\.self_attn\.o_proj\.weight'\]",
        ):
            _load_validated_weights(
                model,
                self._weights(("model.layers.0.self_attn.o_proj.weight",)),
            )

    def test_missing_fused_shard_raises(self):
        for missing, expected in (
            (
                "model.layers.0.mlp.up_proj.weight",
                "model.layers.0.mlp.up_proj.weight",
            ),
            (
                "model.layers.0.self_attn.k_proj.weight",
                "model.layers.0.self_attn.k_proj.weight",
            ),
        ):
            with self.subTest(missing=missing):
                model = self._make_model()
                expected_pattern = (
                    r"Following checkpoint weights were not applied to fused "
                    rf"parameters: \['{re.escape(expected)}'\]"
                )
                with self.assertRaisesRegex(ValueError, expected_pattern):
                    _load_validated_weights(model, self._weights((missing,)))

    def test_quantized_model_skips_completeness_check(self):
        model = self._make_model()
        model.quant_config = object()
        _load_validated_weights(
            model,
            self._weights(("model.layers.0.self_attn.o_proj.weight",)),
        )
        self.assertFalse(model._track_full_weight_load)


if __name__ == "__main__":
    unittest.main()
