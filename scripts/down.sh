#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"
echo "=== ops-compose-lab: down ==="
docker compose down --remove-orphans
