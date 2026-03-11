#!/usr/bin/env bash
set -euo pipefail

DOMAIN="apiarticle.drdiogoviana.com.br"
CURL_OPTS=(--connect-timeout 5 --max-time 20)

if ! command -v curl >/dev/null 2>&1 || ! command -v getent >/dev/null 2>&1; then
  echo "Rode no HOST/VPS"
  exit 0
fi

echo "== DNS =="
getent hosts "${DOMAIN}" || true

echo
echo "== /health GET =="
if ! curl -i "${CURL_OPTS[@]}" "https://${DOMAIN}/health"; then
  echo
  echo "Falha em /health, tentando verbose TLS."
  curl -vk "${CURL_OPTS[@]}" "https://${DOMAIN}/health" || true
  echo
  echo "== IPs resolvidos =="
  getent hosts "${DOMAIN}" || true
  echo
  echo "== HEAD HTTPS =="
  curl -I "${CURL_OPTS[@]}" "https://${DOMAIN}/health" || true
  exit 2
fi
health_code=$(curl -sS "${CURL_OPTS[@]}" -o /dev/null -w "%{http_code}" "https://${DOMAIN}/health" || true)
if [[ "${health_code}" != "200" ]]; then
  echo "GET /health retornou ${health_code}"
  exit 2
fi

echo
echo "== /health HEAD =="
head_code=$(curl -I "${CURL_OPTS[@]}" -o /dev/null -w "%{http_code}" "https://${DOMAIN}/health" || true)
if [[ "${head_code}" != "200" ]]; then
  echo "HEAD /health retornou ${head_code}"
  exit 2
fi

echo
if [[ -z "${APIARTICLE_AUTH_TOKEN:-}" ]]; then
  echo "APIARTICLE_AUTH_TOKEN nao definido. Exporte e tente novamente."
  exit 1
fi

echo "== /v1/ping =="
curl -i "${CURL_OPTS[@]}" -H "Authorization: Bearer ${APIARTICLE_AUTH_TOKEN}" "https://${DOMAIN}/v1/ping"
ping_code=$(curl -sS "${CURL_OPTS[@]}" -o /dev/null -w "%{http_code}" -H "Authorization: Bearer ${APIARTICLE_AUTH_TOKEN}" "https://${DOMAIN}/v1/ping" || true)
if [[ "${ping_code}" != "200" ]]; then
  echo "/v1/ping retornou ${ping_code}"
  exit 3
fi
