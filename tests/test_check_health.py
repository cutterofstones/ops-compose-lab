#!/usr/bin/env python3
"""Offline tests for the lab health checker (local HTTP server, no Docker required)."""

from __future__ import annotations

import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from check_health import check_url, format_report, main  # noqa: E402


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            body = b'{"status": "ok", "service": "ops-compose-lab"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/down":
            self.send_response(503)
            self.end_headers()
            self.wfile.write(b'{"status":"down"}')
        else:
            self.send_response(404)
            self.end_headers()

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
        r = check_url(f"{self.base}/health", 2.0, '"status": "ok"')
        self.assertTrue(r.ok)
        self.assertEqual(r.status, 200)

    def test_unhealthy_status(self) -> None:
        r = check_url(f"{self.base}/down", 2.0, None)
        self.assertFalse(r.ok)
        self.assertEqual(r.status, 503)

    def test_missing_expect(self) -> None:
        r = check_url(f"{self.base}/health", 2.0, "NOT_PRESENT")
        self.assertFalse(r.ok)

    def test_main_exit_codes(self) -> None:
        self.assertEqual(main([f"{self.base}/health", "--timeout", "2"]), 0)
        self.assertEqual(main([f"{self.base}/down", "--timeout", "2", "--expect", ""]), 1)

    def test_report(self) -> None:
        results = [
            check_url(f"{self.base}/health", 2.0, '"status": "ok"'),
            check_url(f"{self.base}/down", 2.0, None),
        ]
        report = format_report(results)
        self.assertIn("1 failed", report)


if __name__ == "__main__":
    unittest.main()
