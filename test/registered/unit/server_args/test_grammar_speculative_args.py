import unittest

from sglang.srt.server_args import ServerArgs, prepare_server_args
from sglang.test.ci.ci_register import register_cpu_ci
from sglang.test.test_utils import CustomTestCase

register_cpu_ci(est_time=2, suite="base-a-test-cpu")


class TestGrammarBackendSpeculativeArgs(CustomTestCase):
    @staticmethod
    def _args(**kwargs):
        return ServerArgs(
            model_path="dummy",
            served_model_name="dummy",
            chunked_prefill_size=-1,
            **kwargs,
        )

    def test_outlines_is_rejected_with_speculative_decoding(self):
        for algorithm in ("NEXTN", "EAGLE", "NGRAM"):
            with self.subTest(algorithm=algorithm):
                with self.assertRaisesRegex(
                    ValueError,
                    "--grammar-backend outlines is not supported with speculative decoding",
                ):
                    self._args(
                        grammar_backend="outlines",
                        speculative_algorithm=algorithm,
                    ).check_server_args()

    def test_outlines_without_speculative_still_works(self):
        self._args(grammar_backend="outlines").check_server_args()

    def test_supported_grammar_backends_with_speculative_still_work(self):
        for backend in ("xgrammar", "llguidance"):
            with self.subTest(backend=backend):
                self._args(
                    grammar_backend=backend,
                    speculative_algorithm="NEXTN",
                ).check_server_args()

    def test_cli_outlines_with_speculative_is_rejected(self):
        args = prepare_server_args(
            [
                "--model-path",
                "dummy",
                "--served-model-name",
                "dummy",
                "--chunked-prefill-size=-1",
                "--grammar-backend",
                "outlines",
                "--speculative-algorithm",
                "NEXTN",
            ]
        )
        with self.assertRaisesRegex(
            ValueError,
            "--grammar-backend outlines is not supported with speculative decoding",
        ):
            args.check_server_args()


if __name__ == "__main__":
    unittest.main()
