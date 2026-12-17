#!/usr/bin/env python3
"""Stack verifier — health + metrics (same habit as http-health-checker).

Defaults to the compose-mapped ports. Exit 1 if any check fails.
Stdlib only. Portfolio/lab use.
"""

from __future__ import annotations

import argparse
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


DEFAULT_HEALTH = "http://127.0.0.1:18080/health"
DEFAULT_METRICS = "http://127.0.0.1:18080/metrics"
EXPECTED_METRICS = (
    "ops_compose_lab_up",
    "ops_compose_lab_ready",
    "ops_compose_lab_http_requests_total",
)


@dataclass
class Result:
    url: str
    ok: bool
    status: int | None
    latency_ms: float
    detail: str


def check_url(
    url: str,
    timeout: float,
    expect_substrings: list[str] | None = None,
) -> Result:
    started = time.perf_counter()
    try:
        req = urllib.request.Request(
            url,
            method="GET",
            headers={"User-Agent": "ops-compose-lab-check/1.1"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", None) or resp.getcode()
            body = resp.read().decode("utf-8", errors="replace")
            latency_ms = (time.perf_counter() - started) * 1000
            ok = 200 <= int(status) < 300
            detail = "OK"
            if ok and expect_substrings:
                missing = [s for s in expect_substrings if s not in body]
                if missing:
                    ok = False
                    detail = f"missing expected text: {missing!r}"
            elif not ok:
                detail = f"unexpected status {status}"
            return Result(url, ok, int(status), latency_ms, detail)
    except urllib.error.HTTPError as exc:
        latency_ms = (time.perf_counter() - started) * 1000
        return Result(url, False, int(exc.code), latency_ms, f"HTTP {exc.code}")
    except Exception as exc:  # noqa: BLE001
        latency_ms = (time.perf_counter() - started) * 1000
        return Result(url, False, None, latency_ms, f"{type(exc).__name__}: {exc}")


def format_report(results: list[Result]) -> str:
    lines = ["=== ops-compose-lab stack check ==="]
    for r in results:
        status = str(r.status) if r.status is not None else "-"
        mark = "OK  " if r.ok else "FAIL"
        lines.append(
            f"{mark}  {status:>3}  {r.latency_ms:7.1f} ms  {r.url}  ({r.detail})"
        )
    failed = sum(1 for r in results if not r.ok)
    lines.append(f"--- {len(results)} checked, {failed} failed ---")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify lab stack /health and /metrics; exit 1 if unhealthy."
    )
    parser.add_argument(
        "--health-url",
        default=DEFAULT_HEALTH,
        help=f"Health URL (default: {DEFAULT_HEALTH})",
    )
    parser.add_argument(
        "--metrics-url",
        default=DEFAULT_METRICS,
        help=f"Metrics URL (default: {DEFAULT_METRICS})",
    )
    parser.add_argument(
        "--skip-metrics",
        action="store_true",
        help="Only check /health (legacy/simple mode)",
    )
    parser.add_argument("--timeout", type=float, default=5.0)
    # Positional URLs override defaults when provided (kept for older calls)
    parser.add_argument(
        "urls",
        nargs="*",
        help="Optional explicit URLs (if set, used instead of --health/--metrics)",
    )
    args = parser.parse_args(argv)

    results: list[Result] = []
    if args.urls:
        for u in args.urls:
            expects = (
                list(EXPECTED_METRICS)
                if u.rstrip("/").endswith("/metrics")
                else ['"status": "ok"']
            )
            results.append(check_url(u, args.timeout, expects))
    else:
        results.append(
            check_url(args.health_url, args.timeout, ['"status": "ok"'])
        )
        if not args.skip_metrics:
            results.append(
                check_url(args.metrics_url, args.timeout, list(EXPECTED_METRICS))
            )

    print(format_report(results))
    return 0 if all(r.ok for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
