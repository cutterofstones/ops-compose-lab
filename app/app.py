#!/usr/bin/env python3
"""Tiny lab HTTP service with /health and /metrics — portfolio demo only."""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


STARTED = datetime.now(timezone.utc).isoformat()
READY = os.environ.get("APP_READY", "true").lower() in {"1", "true", "yes"}
_REQUESTS = 0
_LOCK = threading.Lock()


def _bump() -> None:
    global _REQUESTS
    with _LOCK:
        _REQUESTS += 1


def _request_count() -> int:
    with _LOCK:
        return _REQUESTS


def metrics_body() -> str:
    ready = 1 if READY else 0
    # Prometheus text exposition format (lab-scale)
    return (
        "# HELP ops_compose_lab_up 1 if the process is serving HTTP\n"
        "# TYPE ops_compose_lab_up gauge\n"
        "ops_compose_lab_up 1\n"
        "# HELP ops_compose_lab_ready 1 if the readiness flag is true\n"
        "# TYPE ops_compose_lab_ready gauge\n"
        f"ops_compose_lab_ready {ready}\n"
        "# HELP ops_compose_lab_http_requests_total Requests handled by this process\n"
        "# TYPE ops_compose_lab_http_requests_total counter\n"
        f"ops_compose_lab_http_requests_total {_request_count()}\n"
    )


class Handler(BaseHTTPRequestHandler):
    def _send_bytes(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, code: int, payload: dict) -> None:
        self._send_bytes(
            code,
            json.dumps(payload).encode("utf-8"),
            "application/json",
        )

    def do_GET(self) -> None:  # noqa: N802
        _bump()
        if self.path in {"/", "/health"}:
            if READY:
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "service": "ops-compose-lab",
                        "started": STARTED,
                    },
                )
            else:
                self._send_json(
                    503, {"status": "not_ready", "service": "ops-compose-lab"}
                )
            return
        if self.path == "/metrics":
            self._send_bytes(
                200,
                metrics_body().encode("utf-8"),
                "text/plain; version=0.0.4; charset=utf-8",
            )
            return
        self._send_json(404, {"status": "not_found", "path": self.path})

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        return


def main() -> None:
    host = os.environ.get("APP_HOST", "0.0.0.0")
    port = int(os.environ.get("APP_PORT", "8080"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(
        f"ops-compose-lab listening on {host}:{port} ready={READY} "
        "(endpoints: /health /metrics)",
        flush=True,
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
