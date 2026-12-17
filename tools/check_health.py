#!/usr/bin/env python3
"""Stack health verifier — same idea as http-health-checker, scoped to this lab.

Hits one or more URLs (default: local compose /health) and exits 1 on failure.
Stdlib only. Portfolio/lab use.
"""

from __future__ import annotations

import argparse
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass
class Result:
    url: str
    ok: bool
    status: int | None
    latency_ms: float
    detail: str


def check_url(url: str, timeout: float, expect_substring: str | None) -> Result:
    started = time.perf_counter()
    try:
        req = urllib.request.Request(
            url,
            method="GET",
            headers={"User-Agent": "ops-compose-lab-check/1.0"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", None) or resp.getcode()
            body = resp.read().decode("utf-8", errors="replace")
            latency_ms = (time.perf_counter() - started) * 1000
            ok = 200 <= int(status) < 300
            detail = "OK"
            if ok and expect_substring and expect_substring not in body:
                ok = False
                detail = f"missing expected body text: {expect_substring!r}"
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
    lines = ["=== ops-compose-lab health check ==="]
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
        description="Verify lab stack HTTP health; exit 1 if unhealthy."
    )
    parser.add_argument(
        "urls",
        nargs="*",
        default=["http://127.0.0.1:18080/health"],
        help="URLs to check (default: compose-mapped /health)",
    )
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument(
        "--expect",
        default='"status": "ok"',
        help="Substring that must appear in a 2xx body (empty to skip)",
    )
    args = parser.parse_args(argv)
    expect = args.expect if args.expect else None
    results = [check_url(u, args.timeout, expect) for u in args.urls]
    print(format_report(results))
    return 0 if all(r.ok for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
