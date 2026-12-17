# ops-compose-lab

[![CI](https://github.com/cutterofstones/ops-compose-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/cutterofstones/ops-compose-lab/actions/workflows/ci.yml)

**Why it matters:** rehearse the real ops loop — start a service, prove `/health` + `/metrics`, and know what you’d page on — before you trust a deploy.

A **Docker Compose + observability** lab: tiny HTTP service with `/health` and Prometheus-style `/metrics`, Compose healthchecks, external synthetic verification, and sample alert rules.

Portfolio piece for **run a service → prove it’s healthy → expose signals → know what you’d page on** — not a full monitoring product.

## When you’d use this

| Situation | What to run / open |
|-----------|--------------------|
| Locally rehearse “is the stack up?” | `scripts/up` → `scripts/check` → `scripts/down` |
| CI gate: don’t merge if health/metrics break | GitHub Actions `stack` job |
| Show metrics + alert thinking without standing up Prometheus | `observability/prometheus-rules.yml` + `/metrics` |
| Synthetic checks attached to real containers | `tools/check_health.py` (health **and** metric names) |

## Architecture

```
┌──────────────────────────────────────┐
│  docker compose (web)                │
│  /health  (JSON readiness)           │
│  /metrics (Prometheus text)          │
│  Compose HEALTHCHECK on /health      │
│  published as localhost:18080        │
└──────────────────┬───────────────────┘
                   │
        ┌──────────┴──────────┐
        ▼                     ▼
 tools/check_health.py   observability/
 (exit 0/1)              prometheus-rules.yml
                         (lab alert expressions)
```

### Why this deepens the portfolio

Earlier repos show single checks. This one ties **containers + synthetic verification + metrics + alert intent** together — closer to how platform/SRE teams reason about a service.

### Why no TLS / full Alertmanager here

Local HTTP on a loopback-mapped port. TLS and a real Alertmanager stack add install noise (and Docker Desktop weight) without teaching the core habit. Cert expiry lives in [`cert-expiry-checker`](https://github.com/cutterofstones/cert-expiry-checker).

## Requirements

- **Docker Desktop** (Windows/Mac) or Docker Engine + Compose (Linux) — **only** for the full local stack
- **Python 3.10+** for the checker / unit tests (stdlib only)
- Full stack is already proven in **GitHub Actions** if you skip local Docker

### Windows: Docker Desktop (optional)

1. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) only if you want the local compose demo.
2. Start it; confirm `docker version` in a **new** PowerShell.

### Windows: PowerShell execution policy

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Test it

### Unit tests (no Docker) — always available

```powershell
cd $HOME\ops-compose-lab
git pull
python -m unittest discover -s tests -v
```

Expect: all tests `OK` (includes alert-rules file check).

### Full stack — Windows (optional Docker Desktop)

```powershell
cd $HOME\ops-compose-lab
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

.\scripts\up.ps1
.\scripts\check.ps1
echo $LASTEXITCODE

.\scripts\down.ps1
```

**Expect:** healthy container; checker OK on `/health` **and** `/metrics` (metric names present); exit **0**.

### Full stack — Mac / Linux / Git Bash

```bash
bash ./scripts/up.sh
bash ./scripts/check.sh
echo $?
bash ./scripts/down.sh
```

### CI

On every push to `main`:

1. Offline unit tests  
2. `compose up` → wait healthy → verify health **+** metrics → tear down  

## What's inside

| Path | Purpose |
|------|---------|
| `app/` | HTTP service: `/health`, `/metrics` |
| `docker-compose.yml` | Port `18080`, Compose healthcheck |
| `tools/check_health.py` | Synthetic check (health + metrics) |
| `observability/prometheus-rules.yml` | Sample alert rules (lab docs) |
| `scripts/*.ps1` / `*.sh` | up / check / down |
| `tests/` | Offline checker + rules presence tests |

## Author

cutterofstones
