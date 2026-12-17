#!/usr/bin/env python3
"""Tiny lab HTTP service with /health — portfolio demo only."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


STARTED = datetime.now(timezone.utc).isoformat()
READY = os.environ.get("APP_READY", "true").lower() in {"1", "true", "yes"}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path in {"/", "/health"}:
            if READY:
                self._send(
                    200,
                    {
                        "status": "ok",
                        "service": "ops-compose-lab",
                        "started": STARTED,
                    },
                )
            else:
                self._send(503, {"status": "not_ready", "service": "ops-compose-lab"})
            return
        self._send(404, {"status": "not_found", "path": self.path})

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        # Keep container logs quiet unless useful
        return


def main() -> None:
    host = os.environ.get("APP_HOST", "0.0.0.0")
    port = int(os.environ.get("APP_PORT", "8080"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"ops-compose-lab listening on {host}:{port} ready={READY}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
