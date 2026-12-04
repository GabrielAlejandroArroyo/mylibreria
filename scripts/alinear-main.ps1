# Trae main desde GitHub sin pelear con cambios locales del catálogo (skip-worktree).
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

& python (Join-Path $RepoRoot "scripts\git_catalog_local.py") --clear
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

git pull --ff-only
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

& python (Join-Path $RepoRoot "scripts\git_catalog_local.py")
exit $LASTEXITCODE