#!/usr/bin/env bash
set -euo pipefail

if ! command -v systemctl >/dev/null 2>&1 || ! command -v caddy >/dev/null 2>&1; then
  echo "Rode no HOST/VPS"
  exit 0
fi

SNIPPET="/opt/article-saas/infra/caddy/Caddyfile.snippet"
CADDYFILE="/etc/caddy/Caddyfile"
BACKUP="/etc/caddy/Caddyfile.bak.$(date +%Y%m%d-%H%M%S)"

if [[ ! -f "${SNIPPET}" ]]; then
  echo "Snippet nao encontrado: ${SNIPPET}"
  exit 1
fi

if [[ ! -f "${CADDYFILE}" ]]; then
  echo "Caddyfile nao encontrado: ${CADDYFILE}"
  exit 1
fi

cp "${CADDYFILE}" "${BACKUP}"
echo "Backup criado: ${BACKUP}"

if ! grep -q "^import /opt/article-saas/infra/caddy/Caddyfile\.snippet$" "${CADDYFILE}"; then
  echo "import /opt/article-saas/infra/caddy/Caddyfile.snippet" >> "${CADDYFILE}"
fi

if ! caddy validate --config /etc/caddy/Caddyfile; then
  echo "Validacao falhou, restaurando backup: ${BACKUP}"
  cp "${BACKUP}" "${CADDYFILE}"
  exit 1
fi

systemctl reload caddy
systemctl status caddy --no-pager | sed -n '1,120p'
