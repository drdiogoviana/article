#!/usr/bin/env bash
set -euo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/_lib_api_port.sh"
load_api_local_port "${API_LOCAL_PORT:-}"


if ! command -v systemctl >/dev/null 2>&1 || ! command -v ss >/dev/null 2>&1 || ! command -v curl >/dev/null 2>&1 || ! command -v getent >/dev/null 2>&1; then
  echo "Rode no HOST/VPS"
  exit 0
fi

echo "== Caddy service =="
systemctl status caddy --no-pager | sed -n '1,120p' || true

echo
echo "== Ports 80/443 =="
ss -lntp | grep -E ':(80|443)\b' || true

echo
echo "== DNS apiarticle.drdiogoviana.com.br =="
getent hosts apiarticle.drdiogoviana.com.br || true

echo
echo "== Local API (9011) =="
curl -i --connect-timeout 3 --max-time 10 http://127.0.0.1:${API_LOCAL_PORT:-9011}/health || true

echo
echo "== Remote health (HTTPS) =="
if ! curl -I --connect-timeout 5 --max-time 15 https://apiarticle.drdiogoviana.com.br/health; then
  echo
  echo "== Remote health (HTTPS) verbose =="
  curl -vk --connect-timeout 5 --max-time 15 https://apiarticle.drdiogoviana.com.br/health || true
fi
