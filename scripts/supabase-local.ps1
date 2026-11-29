param(
  [switch]$Start,
  [switch]$Stop,
  [switch]$Reset,
  [switch]$PrintEnv,
  [switch]$Status
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Require-Docker {
  if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Docker no está en el PATH. Instalá Docker Desktop y volvé a intentar."
  }
  $null = docker version --format '{{.Server.Version}}' 2>$null
  if ($LASTEXITCODE -ne 0) {
    throw "Docker no responde. Abrí Docker Desktop y esperá a que esté listo."
  }
}

function Invoke-Supabase {
  param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Args)
  & npx --yes supabase@latest @Args
  if ($LASTEXITCODE -ne 0) { throw "supabase $($Args -join ' ') falló (exit $LASTEXITCODE)" }
}

if ($Stop) {
  Invoke-Supabase stop
  exit 0
}

if ($PrintEnv) {
  Invoke-Supabase status -o env
  Write-Host ""
  Write-Host "# Copiá lo anterior a .env. API en Docker: SUPABASE_URL=http://host.docker.internal:55321"
  exit 0
}

if ($Status) {
  Invoke-Supabase status
  exit 0
}

if ($Reset) {
  Require-Docker
  Invoke-Supabase db reset
  exit 0
}

if ($Start) {
  Require-Docker
  Invoke-Supabase start
  Write-Host "Aplicando migraciones..."
  Invoke-Supabase db reset
  Write-Host ""
  Write-Host "Listo. Studio: http://127.0.0.1:55323 (ver supabase/config.toml si cambiaste puertos)"
  Invoke-Supabase status
  exit 0
}

Write-Host @"
Uso:
  .\scripts\supabase-local.ps1 -Start     # Docker + migraciones (sin nube)
  .\scripts\supabase-local.ps1 -Stop     # baja solo este project_id
  .\scripts\supabase-local.ps1 -Reset    # reaplica SQL
  .\scripts\supabase-local.ps1 -PrintEnv # claves para .env
  .\scripts\supabase-local.ps1 -Status
"@