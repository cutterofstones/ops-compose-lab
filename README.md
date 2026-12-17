# ops-compose-lab

[![CI](https://github.com/cutterofstones/ops-compose-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/cutterofstones/ops-compose-lab/actions/workflows/ci.yml)

A small **Docker Compose** lab that runs a tiny HTTP service with `/health`, waits for Compose healthchecks, then verifies the stack with an external checker (same idea as [`http-health-checker`](https://github.com/cutterofstones/http-health-checker)).

This is the “platform shape” portfolio piece: **run a service → prove it’s healthy → tear it down** — not another standalone CLI.

## When you’d use this

| Situation | What to run |
|-----------|-------------|
| Locally rehearse “is the stack up?” before trusting a deploy | `scripts/up` → `scripts/check` → `scripts/down` |
| CI gate: don’t merge if the service won’t become healthy | GitHub Actions `stack` job |
| Show how synthetic HTTP checks attach to real containers | `tools/check_health.py` against `localhost:18080/health` |

## Architecture

```
┌─────────────────────────────┐
│  docker compose (web)       │
│  Python /health on :8080    │
│  Compose HEALTHCHECK        │
│  published as localhost:18080
└──────────────┬──────────────┘
               │
               ▼
     tools/check_health.py
     (exit 0/1 for humans + CI)
```

### Why no TLS / cert-expiry here?

This lab is **local HTTP on a loopback-mapped port**. Adding TLS would mean generating certs, trusting them on Windows/Linux runners, and fighting Docker hostname mismatch — noise for the learning goal. Cert work lives in [`cert-expiry-checker`](https://github.com/cutterofstones/cert-expiry-checker); this repo focuses on **compose + health verification**.

## Requirements

- **Docker Desktop** (Windows/Mac) or Docker Engine + Compose plugin (Linux)
- **Python 3.10+** for the external checker / unit tests (stdlib only)

### Windows: Docker Desktop

1. Install [Docker Desktop for Windows](https://www.docker.com/products/docker-desktop/).
2. Start it from the Start menu and wait until it says **Docker Desktop is running**.
3. Open a **new** PowerShell window and confirm:

```powershell
docker version
docker compose version
```

If `docker` is not recognized, Desktop isn’t installed, isn’t running, or PATH hasn’t refreshed — reboot or open a new terminal after install.

### Windows: PowerShell execution policy

`.ps1` scripts are often blocked by default. Allow them for **this window only** (same pattern as `ops-powershell-toolkit`):

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Choose **Y** if prompted. This does not permanently change machine policy.

## Test it

### Unit tests (no Docker)

```powershell
cd $HOME\ops-compose-lab
python -m unittest discover -s tests -v
```

### Full stack — Windows (Docker Desktop + PowerShell)

1. Start **Docker Desktop** and wait until it’s running (`docker version` works).
2. In PowerShell:

```powershell
cd $HOME\ops-compose-lab
git pull

Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

.\scripts\up.ps1
.\scripts\check.ps1
echo $LASTEXITCODE

.\scripts\down.ps1
```

**Expect:** `up` reaches `healthy`, `check` prints `OK` for `/health` with exit **0**.

If `up.ps1` fails with “Docker was not found”, fix Docker Desktop first — the checker alone cannot start containers.

### Full stack — Mac / Linux / Git Bash

```bash
cd ops-compose-lab
bash ./scripts/up.sh
bash ./scripts/check.sh
echo $?
bash ./scripts/down.sh
```

### CI

On every push to `main`, GitHub Actions:

1. Runs offline unit tests  
2. `docker compose up` + wait healthy  
3. Runs `check_health.py`  
4. Tears the stack down (`if: always()`)

## What's inside

| Path | Purpose |
|------|---------|
| `app/` | Tiny Python HTTP service + Dockerfile |
| `docker-compose.yml` | Publish `:18080`, Compose healthcheck |
| `tools/check_health.py` | External synthetic check (exit 0/1) |
| `scripts/*.ps1` / `*.sh` | up / check / down |
| `tests/` | Offline checker tests |

## Author

Matthew Gray (`cutterofstones`) — built for learning and job applications.
