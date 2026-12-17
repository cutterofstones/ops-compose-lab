#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"
echo "=== ops-compose-lab: up ==="
docker compose up -d --build
echo "Waiting for container health..."
for i in $(seq 1 30); do
  status="$(docker inspect -f '{{.State.Health.Status}}' ops-compose-lab-web 2>/dev/null || echo starting)"
  echo "  attempt $i: $status"
  if [[ "$status" == "healthy" ]]; then
    echo "Stack is healthy."
    exit 0
  fi
  if [[ "$status" == "unhealthy" ]]; then
    echo "FAIL: container reported unhealthy" >&2
    docker compose ps >&2 || true
    exit 1
  fi
  sleep 2
done
echo "FAIL: timed out waiting for healthy" >&2
docker compose ps >&2 || true
exit 1
