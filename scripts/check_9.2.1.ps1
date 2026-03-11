$ErrorActionPreference = "Stop"

param(
  [string]$Token = ""
)

function Write-Section($title) {
  Write-Host ""
  Write-Host "== $title ==" -ForegroundColor Cyan
}

Write-Section "Health publico (/health)"
try {
  $resp = Invoke-WebRequest -Uri "http://127.0.0.1:9001/health" -Method Get -UseBasicParsing
  Write-Host "StatusCode: $($resp.StatusCode)"
} catch {
  Write-Host "Falha no /health: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Section "Me protegido sem token (/v1/me)"
try {
  $resp = Invoke-WebRequest -Uri "http://127.0.0.1:9001/v1/me" -Method Get -UseBasicParsing
  Write-Host "StatusCode: $($resp.StatusCode)"
} catch {
  if ($_.Exception.Response -and $_.Exception.Response.StatusCode) {
    Write-Host "StatusCode: $($_.Exception.Response.StatusCode.value__)"
  } else {
    Write-Host "Falha no /v1/me: $($_.Exception.Message)" -ForegroundColor Red
  }
}

Write-Section "Variaveis SUPABASE no container"
try {
  docker compose -f /workspace/infra/compose/docker-compose.yml exec api env | Select-String "SUPABASE_(URL|ANON_KEY|JWT_AUD)="
} catch {
  Write-Host "Falha ao ler env do container: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Section "Testar /v1/me com token"
if ($Token) {
  try {
    $resp = Invoke-WebRequest -Uri "http://127.0.0.1:9001/v1/me" -Headers @{ Authorization = "Bearer $Token" } -UseBasicParsing
    Write-Host "StatusCode: $($resp.StatusCode)"
  } catch {
    if ($_.Exception.Response -and $_.Exception.Response.StatusCode) {
      Write-Host "StatusCode: $($_.Exception.Response.StatusCode.value__)"
    } else {
      Write-Host "Falha no /v1/me com token: $($_.Exception.Message)" -ForegroundColor Red
    }
  }
} else {
  Write-Host "Token nao informado. Obtenha com:"
  Write-Host "  python /workspace/scripts/get_supabase_token.py"
  Write-Host ""
  Write-Host "Depois rode o script com:"
  Write-Host "  pwsh -File /workspace/scripts/check_9.2.1.ps1 -Token <TOKEN>"
}
