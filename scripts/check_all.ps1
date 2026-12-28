$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $RepoRoot
try {
    Write-Host "==> ruff format --check" -ForegroundColor Cyan
    uv run ruff format --check .
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "==> ruff check" -ForegroundColor Cyan
    uv run ruff check .
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "==> audit data/logic separation" -ForegroundColor Cyan
    uv run python scripts/audit_data_boundary.py
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "==> aforge validate" -ForegroundColor Cyan
    uv run aforge validate
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "==> check root AGENTS.md sync" -ForegroundColor Cyan
    uv run aforge build --plugin engineering --target agents-md --out . --check
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "==> pytest" -ForegroundColor Cyan
    uv run pytest
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "`nAll checks passed!" -ForegroundColor Green
} finally {
    Pop-Location
}
