$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
Write-Host "=== ops-compose-lab: up ==="
docker compose up -d --build
Write-Host "Waiting for container health..."
for ($i = 1; $i -le 30; $i++) {
    try {
        $status = docker inspect -f "{{.State.Health.Status}}" ops-compose-lab-web 2>$null
    } catch {
        $status = "starting"
    }
    if (-not $status) { $status = "starting" }
    Write-Host "  attempt $i: $status"
    if ($status -eq "healthy") {
        Write-Host "Stack is healthy."
        exit 0
    }
    if ($status -eq "unhealthy") {
        Write-Error "FAIL: container reported unhealthy"
        docker compose ps
        exit 1
    }
    Start-Sleep -Seconds 2
}
Write-Error "FAIL: timed out waiting for healthy"
docker compose ps
exit 1
