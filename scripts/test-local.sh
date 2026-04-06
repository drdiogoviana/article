#!/usr/bin/env bash
set -euo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/_lib_api_port.sh"
load_api_local_port "${API_LOCAL_PORT:-}"


BASE_URL="http://127.0.0.1:${API_LOCAL_PORT:-9011}"

if ! command -v curl >/dev/null 2>&1; then
  echo "Rode no HOST/VPS"
  exit 0
fi

wait_for_api() {
  local start
  start=$(date +%s)
  while true; do
    if curl -fsS "${BASE_URL}/health" >/dev/null; then
      return 0
    fi
    if (( $(date +%s) - start >= 30 )); then
      echo "API nao respondeu em ${BASE_URL}/health apos 30s"
      return 1
    fi
    sleep 1
  done
}

wait_for_api

curl -i "${BASE_URL}/health" && echo
health_code=$(curl -sS -o /dev/null -w "%{http_code}" "${BASE_URL}/health" || true)
if [[ "${health_code}" != "200" ]]; then
  echo "GET /health retornou ${health_code}"
  exit 2
fi

head_code=$(curl -I -o /dev/null -w "%{http_code}" "${BASE_URL}/health" || true)
if [[ "${head_code}" != "200" ]]; then
  echo "HEAD /health retornou ${head_code}"
  exit 2
fi

if [[ -z "${APIARTICLE_AUTH_TOKEN:-}" ]]; then
  echo "APIARTICLE_AUTH_TOKEN nao definido"
  exit 1
fi

curl -i -H "Authorization: Bearer ${APIARTICLE_AUTH_TOKEN}" "${BASE_URL}/v1/ping" && echo
ping_code=$(curl -sS -o /dev/null -w "%{http_code}" -H "Authorization: Bearer ${APIARTICLE_AUTH_TOKEN}" "${BASE_URL}/v1/ping" || true)
if [[ "${ping_code}" != "200" ]]; then
  echo "/v1/ping retornou ${ping_code}"
  exit 3
fi
