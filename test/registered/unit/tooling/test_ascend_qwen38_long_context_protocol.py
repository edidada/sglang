"""Guard the Qwen3.8-27B long-context benchmark protocol on Ascend 910B."""

import json
import unittest
from pathlib import Path

from sglang.test.ci.ci_register import register_cpu_ci
from sglang.test.test_utils import CustomTestCase

register_cpu_ci(est_time=1, suite="base-a-test-cpu")

REPO_ROOT = Path(__file__).resolve().parents[4]
PAGE_RELATIVE_PATH = (
    "docs/hardware-platforms/ascend-npus/model-deployment/"
    "best-practices/qwen3_8_27b"
)
DOC_PATH = REPO_ROOT / "docs" / f"{PAGE_RELATIVE_PATH}.mdx"
DOCS_JSON = REPO_ROOT / "docs/docs.json"


def _iter_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _iter_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _iter_strings(item)


class TestAscendQwen38LongContextProtocol(CustomTestCase):
    def test_recommended_service_settings_are_recorded(self):
        self.assertTrue(DOC_PATH.is_file(), f"missing documentation page: {DOC_PATH}")
        content = DOC_PATH.read_text(encoding="utf-8")

        for expected in (
            "## Long-Context Deployment and Benchmark Protocol",
            "### Recommended Service Settings",
            "| Attention data parallel size | 1 |",
            "| `chunked-prefill-size` | `8192` |",
            "| `max-prefill-tokens` | `8192` |",
            "| `max-running-requests` | `8` |",
            "| `max-mamba-cache-size` | `48` |",
            "| `mamba-radix-cache-strategy` | `extra_buffer` |",
            "| Decode graph batch sizes | `1 2 4 8` |",
            "Effective concurrency is jointly limited by the Mamba state cache and the KV pool capacity.",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, content)

    def test_benchmark_protocol_and_results_are_recorded(self):
        content = DOC_PATH.read_text(encoding="utf-8")
        for expected in (
            "Input length: 128,000 tokens; output length: 1,000 tokens.",
            "Shared-prefix ratio: about 90%.",
            "Client concurrency: 8; number of requests: 16.",
            "Record Mean/P95/P99 TTFT, Mean/P95/P99 TPOT, output throughput, "
            "successful requests, and actual cache hit rate.",
            "| GSM8K accuracy | 197/200, 98.5% | 196/200, 98.0% |",
            "| Mean TTFT | 18.969 s | 15.788 s |",
            "| Mean TPOT | 41.927 ms | 44.208 ms |",
            "| P95 TPOT | 60.668 ms | 73.176 ms |",
            "| Output throughput | 127.470 token/s | 131.798 token/s |",
            "| Actual cache hit rate | 90.35% | 90.35% |",
            "mean-latency compliant",
            "0.5 percentage points lower",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, content)

    def test_navigation_still_lists_the_page(self):
        data = json.loads(DOCS_JSON.read_text(encoding="utf-8"))
        self.assertIn(PAGE_RELATIVE_PATH, set(_iter_strings(data)))


if __name__ == "__main__":
    unittest.main()
