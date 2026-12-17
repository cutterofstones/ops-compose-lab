#!/usr/bin/env python3
"""Offline tests for the lab stack checker (local HTTP server, no Docker)."""

from __future__ import annotations

import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from check_health import EXPECTED_METRICS, check_url, format_report, main  # noqa: E402


METRICS_SAMPLE = (
    "# HELP ops_compose_lab_up 1 if the process is serving HTTP\n"
    "# TYPE ops_compose_lab_up gauge\n"
    "ops_compose_lab_up 1\n"
    "# HELP ops_compose_lab_ready 1 if the readiness flag is true\n"
    "# TYPE ops_compose_lab_ready gauge\n"
    "ops_compose_lab_ready 1\n"
    "# HELP ops_compose_lab_http_requests_total Requests handled by this process\n"
    "# TYPE ops_compose_lab_http_requests_total counter\n"
    "ops_compose_lab_http_requests_total 3\n"
)


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            body = b'{"status": "ok", "service": "ops-compose-lab"}'
            ctype = "application/json"
            code = 200
        elif self.path == "/metrics":
            body = METRICS_SAMPLE.encode("utf-8")
            ctype = "text/plain; version=0.0.4; charset=utf-8"
            code = 200
        elif self.path == "/down":
            body = b'{"status":"down"}'
            ctype = "application/json"
            code = 503
        elif self.path == "/metrics-bad":
            body = b"not_the_metrics_you_want 1\n"
            ctype = "text/plain"
            code = 200
        else:
            body = b"{}"
            ctype = "application/json"
            code = 404
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        return


class CheckHealthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = HTTPServer(("127.0.0.1", 0), _Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_healthy(self) -> None:
        r = check_url(f"{self.base}/health", 2.0, ['"status": "ok"'])
        self.assertTrue(r.ok)
        self.assertEqual(r.status, 200)

    def test_metrics_contains_expected_names(self) -> None:
        r = check_url(f"{self.base}/metrics", 2.0, list(EXPECTED_METRICS))
        self.assertTrue(r.ok)
        for name in EXPECTED_METRICS:
            self.assertIn(name, METRICS_SAMPLE)

    def test_metrics_missing_names_fail(self) -> None:
        r = check_url(f"{self.base}/metrics-bad", 2.0, list(EXPECTED_METRICS))
        self.assertFalse(r.ok)

    def test_unhealthy_status(self) -> None:
        r = check_url(f"{self.base}/down", 2.0, None)
        self.assertFalse(r.ok)
        self.assertEqual(r.status, 503)

    def test_main_checks_health_and_metrics(self) -> None:
        code = main(
            [
                "--health-url",
                f"{self.base}/health",
                "--metrics-url",
                f"{self.base}/metrics",
                "--timeout",
                "2",
            ]
        )
        self.assertEqual(code, 0)

    def test_main_fails_on_bad_metrics(self) -> None:
        code = main(
            [
                "--health-url",
                f"{self.base}/health",
                "--metrics-url",
                f"{self.base}/metrics-bad",
                "--timeout",
                "2",
            ]
        )
        self.assertEqual(code, 1)

    def test_alert_rules_file_present(self) -> None:
        path = ROOT / "observability" / "prometheus-rules.yml"
        text = path.read_text(encoding="utf-8")
        self.assertIn("OpsComposeLabDown", text)
        self.assertIn("ops_compose_lab_up", text)

    def test_report(self) -> None:
        results = [
            check_url(f"{self.base}/health", 2.0, ['"status": "ok"']),
            check_url(f"{self.base}/down", 2.0, None),
        ]
        report = format_report(results)
        self.assertIn("1 failed", report)


if __name__ == "__main__":
    unittest.main()
