import tempfile
import unittest
from pathlib import Path

import torch

from sglang.srt.debug_utils.dumper import DumperConfig, _Dumper
from sglang.test.ci.ci_register import register_cpu_ci
from sglang.test.test_utils import CustomTestCase

register_cpu_ci(est_time=2, suite="base-a-test-cpu")


class _DraftStage(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.proj = torch.nn.Linear(4, 4)

    def forward(self, x):
        return self.proj(x)


class _DraftWithoutRootForward(torch.nn.Module):
    """Draft-like graph whose root has no forward(); a worker drives stages."""

    def __init__(self):
        super().__init__()
        self.stage = _DraftStage()


class TestDumperStepGrouping(CustomTestCase):
    def test_child_dumps_group_by_explicit_step_without_root_forward(self):
        with tempfile.TemporaryDirectory() as tmp_path:
            dumper = _Dumper(
                config=DumperConfig(
                    enable=True,
                    dir=tmp_path,
                    exp_name="test",
                    non_intrusive_mode="all",
                    enable_output_console=False,
                )
            )
            draft = _DraftWithoutRootForward()
            dumper.register_non_intrusive_dumper(draft)
            x = torch.randn(2, 4)

            @dumper.ctx(phase="draft")
            def run_draft_step(inputs):
                # Child module is invoked directly by the worker; the root hook
                # never fires because the draft model has no root forward().
                draft.stage(inputs)
                dumper.dump("manual_before", inputs)
                dumper.step()
                dumper.dump("manual_after", inputs)

            run_draft_step(x)

            files = sorted(Path(tmp_path).rglob("*.pt"))
            self.assertGreater(len(files), 0)
            records = [
                torch.load(path, map_location="cpu", weights_only=False)
                for path in files
            ]
            by_name = {record["meta"]["name"]: record for record in records}

            self.assertIn("manual_before", by_name)
            self.assertIn("manual_after", by_name)
            self.assertEqual(by_name["manual_before"]["meta"]["step"], 0)
            self.assertEqual(by_name["manual_after"]["meta"]["step"], 1)
            self.assertEqual(by_name["manual_before"]["meta"]["phase"], "draft")
            self.assertEqual(by_name["manual_after"]["meta"]["phase"], "draft")

            child_records = [
                record
                for record in records
                if "stage" in record["meta"]["name"]
            ]
            self.assertGreater(len(child_records), 0)
            for record in child_records:
                self.assertEqual(record["meta"]["step"], 0)
                self.assertEqual(record["meta"]["phase"], "draft")

            self.assertTrue(any("step=0" in path.name for path in files))
            self.assertTrue(any("step=1" in path.name for path in files))

    def test_disabled_dumper_step_is_noop_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp_path:
            dumper = _Dumper(
                config=DumperConfig(
                    enable=False,
                    dir=tmp_path,
                    exp_name="test",
                    non_intrusive_mode="all",
                    enable_output_console=False,
                )
            )
            draft = _DraftWithoutRootForward()
            dumper.register_non_intrusive_dumper(draft)
            x = torch.randn(2, 4)

            draft.stage(x)
            dumper.dump("manual_disabled", x)
            dumper.step()

            self.assertEqual(dumper.get_state()["step"], 0)
            self.assertEqual(list(Path(tmp_path).rglob("*.pt")), [])

    def test_documentation_mentions_step_and_ctx_for_no_root_forward(self):
        docs_path = (
            Path(__file__).resolve().parents[4]
            / "docs"
            / "docs"
            / "developer_guide"
            / "benchmark_and_profiling.mdx"
        )
        text = docs_path.read_text(encoding="utf-8")
        self.assertIn("dumper.step()", text)
        self.assertIn("dumper.ctx", text)
        self.assertIn("no root `forward()`", text)


if __name__ == "__main__":
    unittest.main()
