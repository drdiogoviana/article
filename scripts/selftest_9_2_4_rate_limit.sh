#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/_lib_api_port.sh"
load_api_local_port "${API_LOCAL_PORT:-}"


ts=$(date +%Y%m%d_%H%M%S)
log_file="docs/selftest_9_2_4_${ts}.log"

exec > >(tee -a "$log_file") 2>&1

echo "selftest_9_2_4_rate_limit start ts=${ts}"

echo "health request_id"
resp_headers=$(curl -s -i http://127.0.0.1:${API_LOCAL_PORT:-9011}/health)
req_id=$(printf "%s" "$resp_headers" | awk -F': ' 'tolower($1)=="x-request-id" {print $2}' | tr -d '\r')
echo "health request_id=${req_id}"
if [[ -z "$req_id" ]]; then
  echo "health request_id missing"
fi

echo "health request_id passthrough"
resp_headers=$(curl -s -i -H "X-Request-ID: mytest" http://127.0.0.1:${API_LOCAL_PORT:-9011}/health)
req_id=$(printf "%s" "$resp_headers" | awk -F': ' 'tolower($1)=="x-request-id" {print $2}' | tr -d '\r')
echo "health request_id_passthrough=${req_id}"
if [[ "$req_id" != "mytest" ]]; then
  echo "health request_id_passthrough mismatch"
fi

echo "rate limit loop /v1/ping"
count_total=0
rate_limited_at=0
last_code=""
first_code=""
for i in $(seq 1 120); do
  code=$(curl -s -o /dev/null -w "%{http_code}" \
    http://127.0.0.1:${API_LOCAL_PORT:-9011}/v1/ping || true)
  count_total=$((count_total + 1))
  last_code="$code"
  if [[ -z "$first_code" ]]; then
    first_code="$code"
    echo "rate limit first_code=${first_code}"
  fi
  if [[ "$code" == "429" ]]; then
    rate_limited_at=$count_total
    echo "rate limited at request ${count_total}"
    break
  fi
  sleep 0.01
done

echo "rate limit loop count_total=${count_total} rate_limited_at=${rate_limited_at} last_code=${last_code}"

echo "tail logs"
docker compose -f infra/compose/docker-compose.yml logs -n 50 api | grep -E "request_id=|rate_limited=|auth_failure=" || true

echo "selftest_9_2_4_rate_limit end"
