"""CPU regression tests for max_new_tokens as an output upper bound (#45841).

A request whose prompt fits must not be rejected just because its completion
cap also exceeds the remaining window. The cap is still rejected when it is
larger than the whole context window, and the scheduler clamps a fitting cap.
"""

import types
import unittest

from sglang.test.ci.ci_register import register_cpu_ci
from sglang.test.test_utils import CustomTestCase, maybe_stub_sgl_kernel

maybe_stub_sgl_kernel()

from sglang.srt.managers.io_struct import GenerateReqInput  # noqa: E402
from sglang.srt.managers.tokenizer_manager import TokenizerManager  # noqa: E402
from sglang.srt.runtime_context import get_context  # noqa: E402

register_cpu_ci(est_time=2, suite="base-a-test-cpu")


class TestMaxNewTokensBudget(CustomTestCase):
    def setUp(self):
        self._override = get_context().override_server_args()
        self._override.install()
        self.addCleanup(self._override.restore)

    def _make_manager(self, *, allow_auto_truncate=False, validate_total_tokens=True):
        manager = TokenizerManager.__new__(TokenizerManager)
        manager.is_single_token_read = False
        manager.max_req_len = 100
        manager.max_req_input_len = 94
        manager.num_reserved_tokens = 0
        manager.allow_auto_truncate = allow_auto_truncate
        manager.validate_total_tokens = validate_total_tokens
        manager.is_generation = True
        manager.model_config = types.SimpleNamespace(
            joint_head_config=None,
            pointer_head=None,
            token_id_vocab_size=1000,
        )
        return manager

    @staticmethod
    def _request(prompt_len, sampling_params):
        input_ids = [1] * prompt_len
        return GenerateReqInput(input_ids=input_ids, sampling_params=sampling_params)

    def test_cap_over_remaining_window_is_left_for_scheduler_clamp(self):
        manager = self._make_manager(allow_auto_truncate=False)
        req = self._request(90, {"max_new_tokens": 20})

        manager._validate_one_request(req, req.input_ids)

        # 90 + 20 > 100, but the cap (20) is within the whole window. The
        # scheduler clamps it to the 10 tokens the prompt leaves.
        self.assertEqual(req.sampling_params["max_new_tokens"], 20)

    def test_cap_over_remaining_window_still_clamped_with_auto_truncate(self):
        manager = self._make_manager(allow_auto_truncate=True)
        req = self._request(90, {"max_new_tokens": 20})

        manager._validate_one_request(req, req.input_ids)

        self.assertEqual(req.sampling_params["max_new_tokens"], 10)

    def test_cap_equal_to_whole_window_is_allowed(self):
        manager = self._make_manager(allow_auto_truncate=False)
        req = self._request(90, {"max_new_tokens": 100})

        manager._validate_one_request(req, req.input_ids)

        self.assertEqual(req.sampling_params["max_new_tokens"], 100)

    def test_cap_larger_than_whole_window_is_rejected(self):
        for allow_auto_truncate in (False, True):
            with self.subTest(allow_auto_truncate=allow_auto_truncate):
                manager = self._make_manager(
                    allow_auto_truncate=allow_auto_truncate
                )
                req = self._request(10, {"max_new_tokens": 101})

                with self.assertRaises(ValueError) as ctx:
                    manager._validate_one_request(req, req.input_ids)

                msg = str(ctx.exception)
                self.assertIn("max_new_tokens is too large: 101", msg)
                self.assertIn("at most 100 completion tokens", msg)
                self.assertEqual(req.sampling_params["max_new_tokens"], 101)

    def test_prompt_too_long_is_still_rejected(self):
        manager = self._make_manager(allow_auto_truncate=False)
        req = self._request(95, {"max_new_tokens": 1})

        with self.assertRaises(ValueError) as ctx:
            manager._validate_one_request(req, req.input_ids)

        self.assertIn("Input length (95 tokens)", str(ctx.exception))
        self.assertIn("maximum allowed length (94 tokens)", str(ctx.exception))

    def test_none_cap_and_disabled_total_validation_are_untouched(self):
        manager = self._make_manager(allow_auto_truncate=False)
        req = self._request(90, {"max_new_tokens": None})
        manager._validate_one_request(req, req.input_ids)
        self.assertIsNone(req.sampling_params["max_new_tokens"])

        manager = self._make_manager(
            allow_auto_truncate=False, validate_total_tokens=False
        )
        req = self._request(90, {"max_new_tokens": 101})
        manager._validate_one_request(req, req.input_ids)
        self.assertEqual(req.sampling_params["max_new_tokens"], 101)


if __name__ == "__main__":
    unittest.main()
