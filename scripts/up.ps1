$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Error @"
Docker was not found on PATH.
Install/start Docker Desktop, then open a NEW PowerShell window and run: docker version
"@
    exit 1
}

Write-Host "=== ops-compose-lab: up ==="
docker compose up -d --build
if ($LASTEXITCODE -ne 0) {
    Write-Error "docker compose up failed (is Docker Desktop running?)"
    exit $LASTEXITCODE
}

Write-Host "Waiting for container health..."
for ($i = 1; $i -le 30; $i++) {
    try {
        $status = docker inspect -f "{{.State.Health.Status}}" ops-compose-lab-web 2>$null
    } catch {
        $status = "starting"
    }
    if (-not $status) { $status = "starting" }
    # Use ${i} so PowerShell does not treat "$i:" as a drive-qualified variable
    Write-Host ("  attempt {0}: {1}" -f $i, $status)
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
