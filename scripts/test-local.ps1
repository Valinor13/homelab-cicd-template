<#
.SYNOPSIS
    One-command local verification for PM/Executive self-testing.
    Checks architecture governance docs, validates Compose, runs Docker unit tests, boots the
    hardened container, and probes /healthz.
.EXAMPLE
    .\scripts\test-local.ps1
.EXAMPLE
    .\scripts\test-local.ps1 -KeepRunning
#>

param(
    [int]$Port = 8080,
    [string]$HealthPath = "/healthz",
    [switch]$KeepRunning
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $repoRoot

try {
    Write-Host "=== 1/4: Checking architecture governance collateral ===" -ForegroundColor Cyan
    foreach ($file in @("docs\architecture\STATUS.md", "docs\architecture\requirements.md")) {
        if (-not (Test-Path $file)) {
            throw "Missing required architecture collateral file: $file"
        }
    }
    Write-Host "  OK: Architecture STATUS.md and requirements.md present." -ForegroundColor Green

    Write-Host "`n=== 2/4: Validating Docker Compose config ===" -ForegroundColor Cyan
    docker compose -f compose.yml config -q
    if ($LASTEXITCODE -ne 0) { throw "compose.yml validation failed." }
    Write-Host "  OK: compose.yml is valid." -ForegroundColor Green

    Write-Host "`n=== 3/4: Running containerized unit tests (--target test) ===" -ForegroundColor Cyan
    docker build --target test .
    if ($LASTEXITCODE -ne 0) { throw "Docker test stage failed." }
    Write-Host "  OK: Containerized unit tests passed." -ForegroundColor Green

    Write-Host "`n=== 4/4: Starting hardened container and probing $HealthPath ===" -ForegroundColor Cyan
    $shortSha = "local-dev"
    try {
        $gitSha = (git rev-parse --short HEAD 2>$null)
        if ($gitSha) { $shortSha = $gitSha.Trim() }
    } catch {}

    $env:APP_PORT = "$Port"
    $env:SEC_BUILD_SHA = $shortSha
    $env:SEC_EVAL_TIMESTAMP = (Get-Date).ToUniversalTime().ToString("yyyy-MM-dd HH:mm UTC")
    $env:SEC_ARCH_STATE = "pass"
    $env:SEC_ARCH_STATUS = "STATUS.md & requirements.md verified locally"
    $env:SEC_TESTS_STATE = "pass"
    $env:SEC_TESTS_STATUS = "Compose valid + Docker --target test passed"
    docker compose -f compose.yml -f compose.dev.yml up -d --build --wait
    if ($LASTEXITCODE -ne 0) { throw "Container failed to start or become healthy." }

    $url = "http://127.0.0.1:$Port$HealthPath"
    $response = Invoke-RestMethod -Uri $url -TimeoutSec 5
    Write-Host "  OK: $url returned:" -ForegroundColor Green
    Write-Host ("  " + ($response | ConvertTo-Json -Compress)) -ForegroundColor Gray

    if ($KeepRunning) {
        Write-Host "`nApp is running for your hands-on testing at: http://localhost:$Port" -ForegroundColor Yellow
        Write-Host "Stop it anytime with: docker compose -f compose.yml -f compose.dev.yml down" -ForegroundColor Yellow
    }
    else {
        Write-Host "`nCleaning up test container..." -ForegroundColor Cyan
        docker compose -f compose.yml -f compose.dev.yml down
        Write-Host "=== ALL LOCAL CHECKS PASSED ===" -ForegroundColor Green
    }
}
catch {
    Write-Host "`nLOCAL TEST FAILED: $_" -ForegroundColor Red
    docker compose -f compose.yml -f compose.dev.yml logs --tail=30 2>$null
    docker compose -f compose.yml -f compose.dev.yml down 2>$null
    exit 1
}
finally {
    Pop-Location
}
