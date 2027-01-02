"""Pure-CPU tests for multi-node Rust server endpoint host selection (#47509)."""

import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from sglang.test.ci.ci_register import register_cpu_ci
from sglang.test.test_utils import CustomTestCase, maybe_stub_sgl_kernel

maybe_stub_sgl_kernel()

from sglang.srt.rust_server import server as server_module  # noqa: E402
from sglang.srt.rust_server.server import RustServer  # noqa: E402

register_cpu_ci(est_time=2, suite="base-a-test-cpu")


class _FakeUdpSocket:
    def __init__(self, local_host="10.0.0.7"):
        self.local_host = local_host
        self.connected_to = None
        self.closed = False

    def connect(self, sockaddr):
        self.connected_to = sockaddr

    def getsockname(self):
        return (self.local_host, 40000)

    def close(self):
        self.closed = True


class RustServerEndpointHostTest(CustomTestCase):
    @staticmethod
    def _parallel(nnodes=2, dist_init_addr="10.0.0.1:29500"):
        return SimpleNamespace(
            nnodes=nnodes,
            dist_init_addr=dist_init_addr,
            attn_dp_size=1,
            attn_dp_rank=0,
            dp_rank=0,
            world_group=SimpleNamespace(all_gather_object=lambda own: [own]),
        )

    @staticmethod
    def _serving(host="0.0.0.0", port=30000):
        return SimpleNamespace(host=host, port=port, ssl_port=None)

    def test_multinode_wildcard_uses_rendezvous_route(self):
        fake = _FakeUdpSocket("10.0.0.7")
        parallel = self._parallel()
        serving = self._serving()
        get_local = Mock(return_value="192.168.1.50")
        with (
            patch.dict(
                os.environ, {"SGLANG_HOST_IP": "", "HOST_IP": ""}, clear=False
            ),
            patch.object(
                server_module,
                "get_exec",
                return_value=SimpleNamespace(
                    moe=SimpleNamespace(is_ep_joiner=False)
                ),
            ),
            patch.object(server_module, "get_parallel", return_value=parallel),
            patch.object(server_module, "get_serving", return_value=serving),
            patch.object(RustServer, "_port_offset", return_value=0),
            patch.object(server_module.secrets, "token_urlsafe", return_value="token"),
            patch.object(server_module.socket, "socket", return_value=fake),
            patch.object(server_module, "get_local_ip_auto", get_local),
        ):
            (entry,) = RustServer.gather_server_endpoints(hosts_listener=True)
        self.assertEqual(fake.connected_to, ("10.0.0.1", 29500))
        self.assertTrue(fake.closed)
        self.assertEqual(entry["endpoint"], "http://10.0.0.7:30000")
        get_local.assert_not_called()

    def test_multinode_probe_failure_falls_back_to_auto_detection(self):
        parallel = self._parallel()
        serving = self._serving()
        get_local = Mock(return_value="10.20.30.40")
        with (
            patch.dict(
                os.environ, {"SGLANG_HOST_IP": "", "HOST_IP": ""}, clear=False
            ),
            patch.object(
                server_module,
                "get_exec",
                return_value=SimpleNamespace(
                    moe=SimpleNamespace(is_ep_joiner=False)
                ),
            ),
            patch.object(server_module, "get_parallel", return_value=parallel),
            patch.object(server_module, "get_serving", return_value=serving),
            patch.object(RustServer, "_port_offset", return_value=0),
            patch.object(server_module.secrets, "token_urlsafe", return_value="token"),
            patch.object(
                server_module.socket, "socket", side_effect=OSError("no route")
            ),
            patch.object(server_module, "get_local_ip_auto", get_local),
        ):
            (entry,) = RustServer.gather_server_endpoints(hosts_listener=True)
        self.assertEqual(entry["endpoint"], "http://10.20.30.40:30000")
        get_local.assert_called_once_with(fallback="127.0.0.1")

    def test_multinode_loopback_endpoint_is_rejected(self):
        cases = [
            ("127.0.0.1", None, "10.0.0.1:29500"),
            ("0.0.0.0", "127.0.0.1", "10.0.0.1:29500"),
        ]
        for host, detected, dist_init in cases:
            parallel = self._parallel(dist_init_addr=dist_init)
            serving = self._serving(host=host)
            with self.subTest(host=host, detected=detected):
                with (
                    patch.dict(
                        os.environ,
                        {"SGLANG_HOST_IP": "", "HOST_IP": ""},
                        clear=False,
                    ),
                    patch.object(
                        server_module,
                        "get_exec",
                        return_value=SimpleNamespace(
                            moe=SimpleNamespace(is_ep_joiner=False)
                        ),
                    ),
                    patch.object(
                        server_module, "get_parallel", return_value=parallel
                    ),
                    patch.object(
                        server_module, "get_serving", return_value=serving
                    ),
                    patch.object(RustServer, "_port_offset", return_value=0),
                    patch.object(
                        server_module.secrets,
                        "token_urlsafe",
                        return_value="token",
                    ),
                    patch.object(
                        server_module,
                        "_local_ip_towards",
                        return_value=detected,
                    ),
                    patch.object(
                        server_module,
                        "get_local_ip_auto",
                        return_value="127.0.0.1",
                    ),
                ):
                    with self.assertRaisesRegex(
                        ValueError,
                        "DP rank 0 advertises loopback endpoint "
                        "http://127\\.0\\.0\\.1:30000.*"
                        "2 nodes rendezvous at '10\\.0\\.0\\.1:29500'",
                    ):
                        RustServer.gather_server_endpoints(hosts_listener=True)

    def test_multinode_local_loopback_rendezvous_is_allowed(self):
        parallel = self._parallel(dist_init_addr="127.0.0.1:29500")
        serving = self._serving(host="127.0.0.1")
        with (
            patch.object(
                server_module,
                "get_exec",
                return_value=SimpleNamespace(
                    moe=SimpleNamespace(is_ep_joiner=False)
                ),
            ),
            patch.object(server_module, "get_parallel", return_value=parallel),
            patch.object(server_module, "get_serving", return_value=serving),
            patch.object(RustServer, "_port_offset", return_value=0),
            patch.object(server_module.secrets, "token_urlsafe", return_value="token"),
        ):
            (entry,) = RustServer.gather_server_endpoints(hosts_listener=True)
        self.assertEqual(entry["endpoint"], "http://127.0.0.1:30000")

    def test_explicit_host_ip_overrides_rendezvous_probe(self):
        parallel = self._parallel()
        serving = self._serving()
        probe = Mock(side_effect=AssertionError("probe should not be called"))
        get_local = Mock(return_value="10.5.5.5")
        with (
            patch.dict(
                os.environ, {"SGLANG_HOST_IP": "10.5.5.5", "HOST_IP": ""}, clear=False
            ),
            patch.object(
                server_module,
                "get_exec",
                return_value=SimpleNamespace(
                    moe=SimpleNamespace(is_ep_joiner=False)
                ),
            ),
            patch.object(server_module, "get_parallel", return_value=parallel),
            patch.object(server_module, "get_serving", return_value=serving),
            patch.object(RustServer, "_port_offset", return_value=0),
            patch.object(server_module.secrets, "token_urlsafe", return_value="token"),
            patch.object(server_module, "_local_ip_towards", probe),
            patch.object(server_module, "get_local_ip_auto", get_local),
        ):
            (entry,) = RustServer.gather_server_endpoints(hosts_listener=True)
        self.assertEqual(entry["endpoint"], "http://10.5.5.5:30000")
        probe.assert_not_called()


if __name__ == "__main__":
    unittest.main()
