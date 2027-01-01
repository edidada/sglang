"""Unit tests for sglang.srt.layers.quantization.quark.utils — CPU-only, no model loading."""

from sglang.test.ci.ci_register import register_cpu_ci

register_cpu_ci(est_time=2, suite="base-a-test-cpu")

import builtins
import importlib.util
import sys
import unittest
from unittest.mock import patch

import torch

import sglang.srt.layers.quantization.quark.utils as quark_utils
from sglang.srt.layers.quantization.quark.utils import (
    e8m0_to_f32,
    should_ignore_layer,
)
from sglang.test.test_utils import CustomTestCase


class TestShouldIgnoreLayer(CustomTestCase):
    """MiniMax-M3 MXFP4: sparse index_qkv_proj packs only q/k (the DSA value
    projection is disabled, so index_v_proj is absent on disk)."""

    _LAYER = "language_model.model.layers.3.self_attn.index_qkv_proj"
    _IGNORE = (
        "language_model.model.layers.3.self_attn.index_q_proj",
        "language_model.model.layers.3.self_attn.index_k_proj",
    )
    # The fix lives in the model: index_qkv_proj maps to only q/k (no v).
    _MAPPING = {
        "index_qkv_proj": ["index_q_proj", "index_k_proj"],
    }

    def test_minimax_dsa_index_qkv_ignored(self):
        # Both present shards are excluded -> fused module stays bf16, no raise.
        self.assertTrue(should_ignore_layer(self._LAYER, self._IGNORE, self._MAPPING))

    def test_mixed_schemes_raise(self):
        # Safety net preserved: if a fused module genuinely mixes excluded and
        # quantized shards, the loader must fail loudly rather than guess.
        layer = "model.layers.0.self_attn.qkv_proj"
        ignore = (
            "model.layers.0.self_attn.q_proj",
            "model.layers.0.self_attn.k_proj",
        )  # v_proj NOT excluded -> inconsistent with q/k
        mapping = {"qkv_proj": ["q_proj", "k_proj", "v_proj"]}
        with self.assertRaises(ValueError):
            should_ignore_layer(layer, ignore, mapping)


class TestE8M0ToF32(CustomTestCase):
    """Cover OCP MX-format v1.0 e8m0 decoding:
    encoded 0..254 -> 2^(x-127); encoded 255 -> NaN.
    """

    # ---- Bug-catchers: must FAIL on unfixed code ----------------------------

    def test_scale_128_is_not_nan(self):
        # Bug facet 1: legit scale 128.0 (x=134) was being poisoned to NaN.
        x = torch.tensor([134], dtype=torch.uint8)
        out = e8m0_to_f32(x)
        self.assertEqual(out.item(), 128.0)
        self.assertFalse(torch.isnan(out).any().item())

    def test_only_255_is_nan(self):
        # Exactly one of 0..255 should be NaN, and it must be index 255.
        # Build the range in the default int dtype then cast — passing the
        # uint8 dtype directly to `arange(0, 256, dtype=uint8)` raises on
        # PyTorch versions that bounds-check the end value (256 is out of
        # uint8 range).
        x = torch.arange(256).to(torch.uint8)
        out = e8m0_to_f32(x)
        nan_idx = torch.isnan(out).nonzero().flatten().tolist()
        self.assertEqual(nan_idx, [255])

    def test_known_powers_of_two(self):
        x = torch.tensor([0, 125, 126, 127, 128, 129, 134, 254], dtype=torch.uint8)
        expected = torch.tensor(
            [2.0**-127, 0.25, 0.5, 1.0, 2.0, 4.0, 128.0, 2.0**127],
            dtype=torch.float32,
        )
        torch.testing.assert_close(e8m0_to_f32(x), expected)

    # ---- Guardrails: pass on both buggy and fixed code ----------------------


QKV_MAPPING = {"qkv_proj": ["q_proj", "k_proj", "v_proj"]}


class TestShouldIgnoreLayerFusedNames(CustomTestCase):
    """An `exclude` entry naming an already-fused module, or naming experts
    individually, must exclude the fused module SGLang builds; otherwise an
    MXFP4-packed parameter is allocated for a BF16 tensor and loading aborts."""

    # ---- Bug-catchers: must FAIL on unfixed code ---------------------------

    def test_directly_excluded_fused_qkv_is_ignored(self):
        name = "visual.blocks.0.attn.qkv_proj"
        self.assertTrue(
            should_ignore_layer(name, ignore=[name], fused_mapping=QKV_MAPPING)
        )

    def test_per_expert_excludes_ignore_the_fused_moe_module(self):
        layer = "model.layers.6.mlp.experts"
        ignore = [
            f"{layer}.{i}.{proj}"
            for i in range(3)
            for proj in ("down_proj", "gate_proj", "up_proj")
        ]
        self.assertTrue(
            should_ignore_layer(layer, ignore=ignore, fused_mapping=QKV_MAPPING)
        )

    # ---- Guards: behavior that must NOT change -----------------------------

    def test_unrelated_moe_layer_is_not_ignored(self):
        # a prefix match must not bleed into a neighboring layer index
        ignore = ["model.layers.6.mlp.experts.0.down_proj"]
        self.assertFalse(
            should_ignore_layer(
                "model.layers.7.mlp.experts",
                ignore=ignore,
                fused_mapping=QKV_MAPPING,
            )
        )


class TestLazyAiterImport(CustomTestCase):
    """Importing pure Quark utilities must not import the optional AITER backend."""

    @staticmethod
    def _load_isolated_module():
        module_name = "_test_quark_utils_lazy_aiter"
        spec = importlib.util.spec_from_file_location(
            module_name, quark_utils.__file__
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        try:
            spec.loader.exec_module(module)
        finally:
            sys.modules.pop(module_name, None)
        return module

    @staticmethod
    def _guarded_import(imported):
        real_import = builtins.__import__

        def guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "aiter" or name.startswith("aiter."):
                imported.append(name)
                raise OSError("simulated read-only AITER cache")
            return real_import(name, globals, locals, fromlist, level)

        return guarded_import

    def test_import_does_not_resolve_aiter(self):
        imported = []
        with patch("builtins.__import__", new=self._guarded_import(imported)):
            module = self._load_isolated_module()
        self.assertEqual(imported, [])
        self.assertTrue(hasattr(module, "deep_compare"))

    def test_first_quantization_call_resolves_aiter(self):
        module = self._load_isolated_module()
        imported = []

        class _FakeTensor:
            shape = (1, 2, 4)

            def reshape(self, *args):
                return self

        with patch("builtins.__import__", new=self._guarded_import(imported)):
            with self.assertRaisesRegex(OSError, "simulated read-only AITER cache"):
                module.b_dynamic_mxfp4_quant(_FakeTensor())
        self.assertTrue(any(name.startswith("aiter") for name in imported))

    def test_missing_aiter_raises_helpful_import_error(self):
        module = self._load_isolated_module()
        real_import = builtins.__import__

        def missing_aiter(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "aiter" or name.startswith("aiter."):
                raise ImportError("No module named 'aiter'")
            return real_import(name, globals, locals, fromlist, level)

        class _FakeTensor:
            shape = (1, 2, 4)

            def reshape(self, *args):
                return self

        with patch("builtins.__import__", new=missing_aiter):
            with self.assertRaisesRegex(ImportError, "Failed to import aiter"):
                module.b_dynamic_mxfp4_quant(_FakeTensor())


if __name__ == "__main__":
    unittest.main()
