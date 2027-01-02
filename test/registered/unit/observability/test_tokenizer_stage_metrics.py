"""Pure-CPU tests for issue #64174 stage latency Prometheus metrics."""

from __future__ import annotations

import unittest
from functools import partial
from types import SimpleNamespace

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram

from sglang.srt.constants import HEALTH_CHECK_RID_PREFIX
from sglang.srt.disaggregation.mode import DisaggregationMode
from sglang.srt.managers.tokenizer_manager import ReqState, TokenizerManager
from sglang.srt.observability.metrics_collector import TokenizerMetricsCollector
from sglang.srt.observability.req_time_stats import APIServerReqTimeStats
from sglang.srt.runtime_context import get_context
from sglang.test.ci.ci_register import register_cpu_ci
from sglang.test.test_utils import CustomTestCase

register_cpu_ci(est_time=2, suite="base-a-test-cpu")


class TestStageMetrics(CustomTestCase):
    def setUp(self):
        super().setUp()
        override = get_context().override_server_args(
            prompt_tokens_buckets=None,
            generation_tokens_buckets=None,
        )
        self.server_args = override.install()
        self.addCleanup(override.restore)

    def _build_collector(self):
        registry = CollectorRegistry()

        class _Collector(TokenizerMetricsCollector):
            _counter_cls = partial(Counter, registry=registry)
            _gauge_cls = partial(Gauge, registry=registry)
            _histogram_cls = partial(Histogram, registry=registry)

        base_labels = {
            "model_name": "test-model",
            "engine_type": "unified",
            "priority": "",
            "tenant": "",
        }
        collector = _Collector(
            server_args=self.server_args,
            labels=base_labels,
            bucket_time_to_first_token=[0.1, 1.0],
            bucket_inter_token_latency=[0.05, 0.5],
            bucket_e2e_request_latency=[0.1, 1.0],
        )
        return registry, collector

    def _assert_sample(self, registry, name, labels, expected):
        value = registry.get_sample_value(name, labels)
        self.assertIsNotNone(value, f"missing sample {name} for {labels}")
        self.assertAlmostEqual(value, expected)

    def test_collector_observes_metrics_with_request_labels(self):
        registry, collector = self._build_collector()
        labels = {
            "model_name": "test-model",
            "engine_type": "unified",
            "priority": "7",
            "tenant": "acme",
        }

        collector.observe_tokenizer_duration(labels, 1.25)
        collector.observe_api_server_dispatch_duration(labels, 0.25)

        self._assert_sample(
            registry,
            "sglang:tokenizer_duration_seconds_count",
            labels,
            1.0,
        )
        self._assert_sample(
            registry,
            "sglang:tokenizer_duration_seconds_sum",
            labels,
            1.25,
        )
        self._assert_sample(
            registry,
            "sglang:api_server_dispatch_duration_seconds_count",
            labels,
            1.0,
        )
        self._assert_sample(
            registry,
            "sglang:api_server_dispatch_duration_seconds_sum",
            labels,
            0.25,
        )

    def test_req_time_stats_duration_helpers(self):
        stats = APIServerReqTimeStats()
        self.assertIsNone(stats.get_tokenizer_duration())
        self.assertIsNone(stats.get_api_server_dispatch_duration())

        stats.created_time = 10.0
        stats.tokenize_finish_time = 13.5
        stats.api_server_dispatch_time = 14.0
        stats.api_server_dispatch_finish_time = 14.25
        self.assertAlmostEqual(stats.get_tokenizer_duration(), 3.5)
        self.assertAlmostEqual(stats.get_api_server_dispatch_duration(), 0.25)

        stats.tokenize_finish_time = 9.0
        stats.api_server_dispatch_finish_time = 13.0
        self.assertIsNone(stats.get_tokenizer_duration())
        self.assertIsNone(stats.get_api_server_dispatch_duration())

    def _make_state(self, *, time_stats, rid="req-1", log_metrics=True, finished=False):
        obj = SimpleNamespace(
            stream=True,
            custom_labels={"tenant": "acme"},
            priority=7,
            log_metrics=log_metrics,
            rid=rid,
        )
        return ReqState(
            out_list=[],
            finished=finished,
            event=None,  # collect_metrics does not touch the event.
            obj=obj,
            time_stats=time_stats,
            last_completion_tokens=1,
        )

    def _run_collect(self, collector, state, *, completion_tokens=4, finished=False):
        manager = SimpleNamespace(
            metrics_collector=collector,
            disaggregation_mode=DisaggregationMode.NULL,
            enable_priority_scheduling=True,
            _request_has_grammar=lambda obj: False,
        )
        state.finished = finished
        recv = SimpleNamespace(
            completion_tokens=[completion_tokens],
            finished_reasons=[{"type": "stop"} if finished else None],
        )
        request_stats = SimpleNamespace(
            prompt_tokens=100, cached_tokens=0, cached_tokens_details=None
        )
        TokenizerManager.collect_metrics(manager, state, recv, 0, request_stats)

    def _full_time_stats(self):
        stats = APIServerReqTimeStats()
        stats.created_time = 10.0
        stats.tokenize_finish_time = 13.5
        stats.api_server_dispatch_time = 14.0
        stats.api_server_dispatch_finish_time = 14.25
        stats.first_token_time = 15.0
        stats.last_time = 15.0
        return stats

    def test_collect_metrics_observes_stage_metrics_once(self):
        registry, collector = self._build_collector()
        state = self._make_state(time_stats=self._full_time_stats())
        expected_labels = {
            "model_name": "test-model",
            "engine_type": "unified",
            "priority": "7",
            "tenant": "acme",
        }

        self._run_collect(collector, state)
        self._run_collect(collector, state, completion_tokens=4)

        self.assertTrue(state.stage_metrics_observed)
        self._assert_sample(
            registry,
            "sglang:tokenizer_duration_seconds_count",
            expected_labels,
            1.0,
        )
        self._assert_sample(
            registry,
            "sglang:tokenizer_duration_seconds_sum",
            expected_labels,
            3.5,
        )
        self._assert_sample(
            registry,
            "sglang:api_server_dispatch_duration_seconds_count",
            expected_labels,
            1.0,
        )
        self._assert_sample(
            registry,
            "sglang:api_server_dispatch_duration_seconds_sum",
            expected_labels,
            0.25,
        )

    def test_collect_metrics_skips_health_checks_and_log_metrics_false(self):
        cases = [
            ("health_check_rid", HEALTH_CHECK_RID_PREFIX + "_probe", True),
            ("log_metrics_false", "req-1", False),
        ]
        for name, rid, log_metrics in cases:
            with self.subTest(name):
                registry, collector = self._build_collector()
                state = self._make_state(
                    time_stats=self._full_time_stats(),
                    rid=rid,
                    log_metrics=log_metrics,
                )
                self._run_collect(collector, state)

                labels = {
                    "model_name": "test-model",
                    "engine_type": "unified",
                    "priority": "7",
                    "tenant": "acme",
                }
                self.assertIsNone(
                    registry.get_sample_value(
                        "sglang:tokenizer_duration_seconds_count", labels
                    )
                )
                self.assertIsNone(
                    registry.get_sample_value(
                        "sglang:api_server_dispatch_duration_seconds_count", labels
                    )
                )

    def test_collect_metrics_skips_missing_stage_timestamps(self):
        registry, collector = self._build_collector()
        stats = self._full_time_stats()
        stats.api_server_dispatch_time = 0.0
        stats.api_server_dispatch_finish_time = 0.0
        state = self._make_state(time_stats=stats)

        self._run_collect(collector, state)

        labels = {
            "model_name": "test-model",
            "engine_type": "unified",
            "priority": "7",
            "tenant": "acme",
        }
        self._assert_sample(
            registry,
            "sglang:tokenizer_duration_seconds_count",
            labels,
            1.0,
        )
        self.assertIsNone(
            registry.get_sample_value(
                "sglang:api_server_dispatch_duration_seconds_count", labels
            )
        )


if __name__ == "__main__":
    unittest.main()
