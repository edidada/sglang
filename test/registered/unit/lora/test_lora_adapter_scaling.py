"""PEFT rsLoRA adapter scaling contract (CPU-only)."""

import math
import unittest
from types import SimpleNamespace

from sglang.srt.lora.lora import LoRAAdapter
from sglang.srt.lora.lora_config import LoRAConfig
from sglang.test.ci.ci_register import register_cpu_ci
from sglang.test.test_utils import CustomTestCase

register_cpu_ci(est_time=1, suite="base-a-test-cpu")


def _adapter_config(r: int, lora_alpha: int, use_rslora=None) -> LoRAConfig:
    config_dict = {
        "peft_type": "LORA",
        "target_modules": ["q_proj"],
        "r": r,
        "lora_alpha": lora_alpha,
    }
    if use_rslora is not None:
        config_dict["use_rslora"] = use_rslora
    return LoRAConfig.from_dict(config_dict)


def _adapter_scaling(r: int, lora_alpha: int, use_rslora=None) -> float:
    adapter = LoRAAdapter(
        uid="adapter",
        config=_adapter_config(r, lora_alpha, use_rslora),
        base_hf_config=SimpleNamespace(num_hidden_layers=0),
        load_config=None,
        lora_backend=None,
    )
    return adapter.scaling


class TestLoRAAdapterScaling(CustomTestCase):
    def test_standard_lora_scales_by_alpha_over_r(self):
        for r, alpha in ((8, 16), (16, 32), (64, 128)):
            with self.subTest(r=r, alpha=alpha):
                self.assertAlmostEqual(
                    _adapter_scaling(r, alpha, False), alpha / r, places=12
                )

    def test_use_rslora_defaults_to_false(self):
        config = _adapter_config(16, 32)
        self.assertFalse(config.use_rslora)
        self.assertAlmostEqual(_adapter_scaling(16, 32), 32 / 16, places=12)

    def test_rslora_scales_by_alpha_over_sqrt_r(self):
        for r, alpha in ((8, 16), (16, 32), (64, 128)):
            with self.subTest(r=r, alpha=alpha):
                self.assertAlmostEqual(
                    _adapter_scaling(r, alpha, True), alpha / math.sqrt(r), places=12
                )

    def test_rslora_issue_example_scale(self):
        self.assertAlmostEqual(_adapter_scaling(64, 128, False), 2.0, places=12)
        self.assertAlmostEqual(_adapter_scaling(64, 128, True), 16.0, places=12)


if __name__ == "__main__":
    unittest.main()
