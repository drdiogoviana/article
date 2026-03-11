#!/usr/bin/env bash
set -euo pipefail

if ! command -v systemctl >/dev/null 2>&1 || ! command -v docker >/dev/null 2>&1 || ! command -v bash >/dev/null 2>&1 || ! command -v curl >/dev/null 2>&1 || ! command -v ss >/dev/null 2>&1 || ! command -v getent >/dev/null 2>&1 || ! command -v caddy >/dev/null 2>&1; then
  echo "Rode no HOST/VPS"
  exit 0
fi

if [[ -z "${APIARTICLE_AUTH_TOKEN:-}" ]]; then
  echo "APIARTICLE_AUTH_TOKEN nao definido. Exporte e tente novamente."
  exit 1
fi

set +e
bash /opt/article-saas/scripts/host-preflight-domain.sh
preflight_status=$?

bash /opt/article-saas/scripts/host-validate-api.sh
validate_status=$?

(cd /opt/article-saas/infra/compose && docker compose up -d --build api)
compose_status=$?

bash /opt/article-saas/scripts/test-local.sh
local_status=$?

bash /opt/article-saas/scripts/caddy-apply.sh
apply_status=$?

bash /opt/article-saas/scripts/test-domain.sh
test_status=$?
set -e

if [[ ${preflight_status} -ne 0 || ${validate_status} -ne 0 || ${compose_status} -ne 0 || ${local_status} -ne 0 || ${apply_status} -ne 0 || ${test_status} -ne 0 ]]; then
  echo
  echo "Proximos comandos de diagnostico:"
  echo "systemctl status caddy --no-pager"
  echo "journalctl -u caddy -n 200 --no-pager"
  echo "ss -lntp | grep -E ':(80|443)\\b' || true"
  echo "getent hosts apiarticle.drdiogoviana.com.br || true"
  echo "curl -vk https://apiarticle.drdiogoviana.com.br/health || true"
  exit 1
fi

echo "OK"
