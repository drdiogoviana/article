#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/_lib_api_port.sh"
load_api_local_port "${API_LOCAL_PORT:-}"


base_url="${BASE_URL:-http://127.0.0.1:${API_LOCAL_PORT:-9011}}"
ts=$(date +%Y%m%d_%H%M%S)
log_file="docs/selftest_9_4_1_${ts}.log"
mkdir -p docs

exec > >(tee -a "$log_file") 2>&1

echo "selftest_9_4_1_crud_30pct start ts=${ts}"

echo "openapi paths"
openapi="$(curl -sS "${base_url}/openapi.json")"
printf "%s" "$openapi" | grep -q "\"/v1/folders\"" || { echo "missing /v1/folders"; exit 1; }
printf "%s" "$openapi" | grep -q "\"/v1/conversations\"" || { echo "missing /v1/conversations"; exit 1; }

echo "health"
health_code="$(curl -sS -o /dev/null -w "%{http_code}" "${base_url}/health")"
echo "health status=${health_code}"
[[ "$health_code" == "200" ]] || { echo "health check failed"; exit 1; }

echo "folders without token"
folders_code="$(curl -sS -o /dev/null -w "%{http_code}" "${base_url}/v1/folders")"
echo "folders status=${folders_code}"
[[ "$folders_code" == "401" ]] || { echo "expected 401 for /v1/folders without token"; exit 1; }

if [[ -n "${JWT_A:-}" && -n "${JWT_B:-}" ]]; then
  echo "jwt present: running ownership checks"

  tmp="$(mktemp)"
  code="$(curl -sS -o "$tmp" -w "%{http_code}" \
    -X POST "${base_url}/v1/folders" \
    -H "Authorization: Bearer ${JWT_A}" \
    -H "Content-Type: application/json" \
    -d '{"name":"Folder A"}')"
  echo "create folder status=${code}"
  if [[ "$code" != "201" ]]; then
    echo "create folder failed; body:"
    cat "$tmp"; echo
    rm -f "$tmp"
    exit 1
  fi

  folder_id="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("id",""))' "$tmp")"
  rm -f "$tmp"
  if [[ -z "$folder_id" ]]; then
    echo "failed to parse folder id"
    exit 1
  fi
  echo "folder_id=${folder_id}"

  code="$(curl -sS -o /dev/null -w "%{http_code}" \
    -H "Authorization: Bearer ${JWT_B}" \
    "${base_url}/v1/folders/${folder_id}")"
  echo "get folder as other user status=${code}"
  [[ "$code" == "404" ]] || { echo "expected 404 for other user's folder"; exit 1; }

  echo "selftest_9_4_1_crud_30pct end"
else
  echo "JWT_A/JWT_B not set; skipping authenticated checks"
  echo "selftest_9_4_1_crud_30pct end"
fi
