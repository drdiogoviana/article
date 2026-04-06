#!/usr/bin/env bash
set -euo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/_lib_api_port.sh"
load_api_local_port "${API_LOCAL_PORT:-}"


TOKEN="${1:-}"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
COMPOSE_FILE="${SCRIPT_DIR}/../infra/compose/docker-compose.yml"

section() {
  printf "\n== %s ==\n" "$1"
}

section "Health publico (/health)"
if curl -fsS -o /dev/null -w "StatusCode: %{http_code}\n" "http://127.0.0.1:${API_LOCAL_PORT:-9011}/health"; then
  true
else
  echo "Falha no /health"
fi

section "Me protegido sem token (/v1/me)"
http_code="$(curl -sS -o /dev/null -w "%{http_code}" "http://127.0.0.1:${API_LOCAL_PORT:-9011}/v1/me")" || true
echo "StatusCode: ${http_code}"

section "Variaveis SUPABASE no container"
if docker compose -f "$COMPOSE_FILE" exec api env | grep -E "SUPABASE_(URL|ANON_KEY|JWT_AUD)="; then
  true
else
  echo "Falha ao ler env do container"
fi

section "Testar /v1/me com token"
if [ -n "$TOKEN" ]; then
  http_code="$(curl -sS -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $TOKEN" "http://127.0.0.1:${API_LOCAL_PORT:-9011}/v1/me")" || true
  echo "StatusCode: ${http_code}"
else
  echo "Token nao informado. Obtenha com:"
  echo "  python /workspace/scripts/get_supabase_token.py"
  echo ""
  echo "Depois rode:"
  echo "  /workspace/scripts/check_9.2.1.sh <TOKEN>"
fi
