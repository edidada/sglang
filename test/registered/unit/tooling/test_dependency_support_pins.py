"""Guard the declared Python/Rust baselines and yanked Cargo pins."""

import re
import tomllib
import unittest
from pathlib import Path

from packaging.specifiers import SpecifierSet
from packaging.version import Version

from sglang.test.ci.ci_register import register_cpu_ci
from sglang.test.test_utils import CustomTestCase

register_cpu_ci(est_time=1, suite="base-a-test-cpu")

REPO_ROOT = Path(__file__).resolve().parents[4]

PYPROJECTS = (
    "3rdparty/amd/wheel/sglang/pyproject.toml",
    "examples/plugins/forward_hot_reload/pyproject.toml",
    "python/pyproject.toml",
    "python/sglang/kernels/ops/attention/flash_attn/cute/pyproject.toml",
    "sgl-router/pyproject.toml",
    "tools/sglang-simulator/pyproject.toml",
)
MIN_PYTHON = Version("3.11")

RUST_TOOLCHAINS = (
    "rust/rust-toolchain.toml",
    "sgl-router/rust-toolchain.toml",
)
MIN_RUST = (1, 101)

CARGO_LOCKS = (
    "rust/Cargo.lock",
    "sgl-router/Cargo.lock",
)
# Versions removed from crates.io; a lockfile must not reintroduce them.
YANKED_PACKAGES = {
    ("chacha20", "0.10.1"),
    ("pin-project-lite", "0.2.17"),
}
PYTHON_CLASSIFIER_RE = re.compile(r"^Programming Language :: Python :: 3\.(\d+)$")


def _load_toml(relative_path: str) -> dict:
    path = REPO_ROOT / relative_path
    return tomllib.loads(path.read_text(encoding="utf-8"))


class TestPythonBaseline(CustomTestCase):
    def test_subproject_requires_python_supports_only_3_11_or_newer(self):
        for relative_path in PYPROJECTS:
            with self.subTest(pyproject=relative_path):
                project = _load_toml(relative_path)["project"]
                requires_python = project.get("requires-python")
                self.assertIsNotNone(requires_python, "requires-python is missing")
                spec = SpecifierSet(requires_python)
                self.assertIn(MIN_PYTHON, spec)
                self.assertNotIn(Version("3.10.99"), spec)

                for classifier in project.get("classifiers", []):
                    match = PYTHON_CLASSIFIER_RE.match(classifier)
                    if match:
                        self.assertGreaterEqual(int(match.group(1)), MIN_PYTHON.minor)


class TestRustBaseline(CustomTestCase):
    def test_toolchain_channels_are_supported(self):
        for relative_path in RUST_TOOLCHAINS:
            with self.subTest(toolchain=relative_path):
                channel = _load_toml(relative_path)["toolchain"]["channel"]
                version = tuple(int(part) for part in channel.split(".")[:2])
                self.assertGreaterEqual(version, MIN_RUST)


class TestCargoLockPins(CustomTestCase):
    def test_yanked_packages_are_not_locked(self):
        for relative_path in CARGO_LOCKS:
            with self.subTest(lockfile=relative_path):
                packages = {
                    (package["name"], package["version"])
                    for package in _load_toml(relative_path)["package"]
                }
                self.assertFalse(packages & YANKED_PACKAGES)


if __name__ == "__main__":
    unittest.main()
