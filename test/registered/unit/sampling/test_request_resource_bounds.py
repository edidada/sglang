"""Pure-CPU tests for server-side max_new_tokens and n request bounds."""

import unittest

from sglang.srt.environ import envs
from sglang.srt.sampling.sampling_params import SamplingParams
from sglang.test.ci.ci_register import register_cpu_ci
from sglang.test.test_utils import CustomTestCase

register_cpu_ci(est_time=3, suite="base-a-test-cpu")


class RequestResourceBoundsTest(CustomTestCase):
    VOCAB_SIZE = 32000

    def _make(self, **kwargs):
        defaults = dict(temperature=1.0, top_p=1.0, top_k=10, min_p=0.0)
        defaults.update(kwargs)
        return SamplingParams(**defaults)

    def test_default_bounds_are_limited(self):
        self.assertEqual(envs.SGLANG_MAX_NEW_TOKENS_LIMIT.default, 4096)
        self.assertEqual(envs.SGLANG_MAX_BATCH_REQS_PER_HTTP_REQ.default, 128)

    def test_max_new_tokens_above_default_limit_is_rejected(self):
        with envs.SGLANG_MAX_NEW_TOKENS_LIMIT.override(4096):
            self._make(max_new_tokens=4096).verify(self.VOCAB_SIZE)
            self._make(max_new_tokens=None).verify(self.VOCAB_SIZE)
            for value in (4097, 100000):
                with self.subTest(value=value):
                    with self.assertRaisesRegex(
                        ValueError,
                        rf"max_new_tokens must be at most 4096 "
                        rf"\(SGLANG_MAX_NEW_TOKENS_LIMIT\), got {value}\.",
                    ):
                        self._make(max_new_tokens=value).verify(self.VOCAB_SIZE)

    def test_max_new_tokens_limit_override_and_disable(self):
        with envs.SGLANG_MAX_NEW_TOKENS_LIMIT.override(16):
            self._make(max_new_tokens=16).verify(self.VOCAB_SIZE)
            with self.assertRaisesRegex(ValueError, "at most 16"):
                self._make(max_new_tokens=17).verify(self.VOCAB_SIZE)

        for disabled in (0, -1):
            with self.subTest(disabled=disabled):
                with envs.SGLANG_MAX_NEW_TOKENS_LIMIT.override(disabled):
                    self._make(max_new_tokens=10**7).verify(self.VOCAB_SIZE)

    def test_existing_max_new_tokens_validations_are_preserved(self):
        with envs.SGLANG_MAX_NEW_TOKENS_LIMIT.override(4096):
            with self.assertRaisesRegex(ValueError, "max_new_tokens must be at least 0"):
                self._make(max_new_tokens=-1).verify(self.VOCAB_SIZE)
            with self.assertRaisesRegex(
                ValueError, r"min_new_tokens must be in \[0, max_new_tokens\(10\)\]"
            ):
                self._make(
                    max_new_tokens=10, min_new_tokens=11
                ).verify(self.VOCAB_SIZE)

    def test_default_n_bound_is_128(self):
        with envs.SGLANG_MAX_BATCH_REQS_PER_HTTP_REQ.override(128):
            for value in (1, 128):
                self._make(n=value).verify(self.VOCAB_SIZE)
            for value in (-1, 0, 129, True, "2"):
                with self.subTest(value=value):
                    with self.assertRaisesRegex(
                        ValueError, r"n must be an integer in \[1, 128\]"
                    ):
                        self._make(n=value).verify(self.VOCAB_SIZE)

        with envs.SGLANG_MAX_BATCH_REQS_PER_HTTP_REQ.override(4096):
            self._make(n=4096).verify(self.VOCAB_SIZE)
            with self.assertRaisesRegex(ValueError, r"in \[1, 4096\]"):
                self._make(n=4097).verify(self.VOCAB_SIZE)

        with envs.SGLANG_MAX_BATCH_REQS_PER_HTTP_REQ.override(-1):
            self._make(n=10**6).verify(self.VOCAB_SIZE)
            with self.assertRaisesRegex(ValueError, "n must be an integer >= 1"):
                self._make(n=0).verify(self.VOCAB_SIZE)


if __name__ == "__main__":
    unittest.main()
