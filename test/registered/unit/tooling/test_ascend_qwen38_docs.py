"""Guard the Ascend 910B long-context tuning guide for Qwen3.8-27B."""

import json
import unittest
from pathlib import Path

from sglang.test.ci.ci_register import register_cpu_ci
from sglang.test.test_utils import CustomTestCase

register_cpu_ci(est_time=1, suite="base-a-test-cpu")

REPO_ROOT = Path(__file__).resolve().parents[4]
# Mintlify page paths in docs.json are relative to the docs/ directory.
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


class TestAscendQwen38Docs(CustomTestCase):
    def test_long_context_tuning_page_exists(self):
        self.assertTrue(DOC_PATH.is_file(), f"missing documentation page: {DOC_PATH}")

        content = DOC_PATH.read_text(encoding="utf-8")
        for expected in (
            'title: "Qwen3.8-27B"',
            "Ascend 910B3",
            "CANN 9.1.0",
            "128K input tokens",
            "4 concurrent requests",
            "90% shared-prefix",
            "chunked-prefill-size: -1",
            "mem-fraction-static: 0.85",
            "chunked-prefill-size: 8192",
            "mem-fraction-static: 0.75",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, content)

    def test_measured_results_are_recorded(self):
        content = DOC_PATH.read_text(encoding="utf-8")
        for expected in (
            "| Successful requests | 4 / 4 | 4 / 4 |",
            "| Output throughput | 60.54 tok/s | 70.48 tok/s |",
            "| Mean TPOT | 23.88 ms | 22.43 ms |",
            "| P95 TPOT | 45.95 ms | 40.99 ms |",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, content)

    def test_navigation_lists_the_page(self):
        data = json.loads(DOCS_JSON.read_text(encoding="utf-8"))
        strings = set(_iter_strings(data))
        self.assertIn(PAGE_RELATIVE_PATH, strings)


if __name__ == "__main__":
    unittest.main()
