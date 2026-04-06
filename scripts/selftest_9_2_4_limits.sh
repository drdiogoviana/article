#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/_lib_api_port.sh"
load_api_local_port "${API_LOCAL_PORT:-}"


ts=$(date +%Y%m%d_%H%M%S)
log_file="docs/selftest_9_2_4_limits_${ts}.log"

exec > >(tee -a "$log_file") 2>&1

API_BASE="${API_BASE:-http://127.0.0.1:${API_LOCAL_PORT:-9011}}"
TEST_JWT="${TEST_JWT:-REDACTED}"
RATE_LIMIT_LOOP_MAX="${RATE_LIMIT_LOOP_MAX:-30}"
QUOTA_LOOP_MAX="${QUOTA_LOOP_MAX:-30}"
CURL_OPTS=(-s --connect-timeout 2 --max-time 5)

echo "selftest_9_2_4_limits start ts=${ts}"
echo "api_base=${API_BASE}"

echo "health request_id"
resp_headers=$(curl "${CURL_OPTS[@]}" -i "${API_BASE}/health" || true)
req_id=$(printf "%s" "$resp_headers" | awk -F': ' 'tolower($1)=="x-request-id" {print $2}' | tr -d '\r')
echo "health request_id=${req_id}"
if [[ -z "$req_id" ]]; then
  echo "health request_id missing"
fi

echo "health request_id passthrough"
resp_headers=$(curl "${CURL_OPTS[@]}" -i -H "X-Request-ID: mytest" "${API_BASE}/health" || true)
req_id=$(printf "%s" "$resp_headers" | awk -F': ' 'tolower($1)=="x-request-id" {print $2}' | tr -d '\r')
echo "health request_id_passthrough=${req_id}"
if [[ "$req_id" != "mytest" ]]; then
  echo "health request_id_passthrough mismatch"
fi

echo "auth ping (expects 200 with real token)"
auth_code=$(curl "${CURL_OPTS[@]}" -o /dev/null -w "%{http_code}" \
  -H "Authorization: Bearer ${TEST_JWT}" \
  "${API_BASE}/v1/ping" || true)
echo "auth_ping_code=${auth_code}"

echo "rate limit loop /v1/ping (token required)"
count_total=0
rate_limited_at=0
last_code=""
first_code=""
for i in $(seq 1 "${RATE_LIMIT_LOOP_MAX}"); do
  code=$(curl "${CURL_OPTS[@]}" -o /dev/null -w "%{http_code}" \
    -H "Authorization: Bearer ${TEST_JWT}" \
    "${API_BASE}/v1/ping" || true)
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

echo "quota loop /v1/ping (token required)"
count_total=0
quota_hit_at=0
last_code=""
first_code=""
for i in $(seq 1 "${QUOTA_LOOP_MAX}"); do
  code=$(curl "${CURL_OPTS[@]}" -o /dev/null -w "%{http_code}" \
    -H "Authorization: Bearer ${TEST_JWT}" \
    "${API_BASE}/v1/ping" || true)
  count_total=$((count_total + 1))
  last_code="$code"
  if [[ -z "$first_code" ]]; then
    first_code="$code"
    echo "quota first_code=${first_code}"
  fi
  if [[ "$code" == "429" ]]; then
    quota_hit_at=$count_total
    echo "quota hit at request ${count_total}"
    break
  fi
  sleep 0.01
done

echo "quota loop count_total=${count_total} quota_hit_at=${quota_hit_at} last_code=${last_code}"

echo "tail logs"
docker compose -f infra/compose/docker-compose.yml logs -n 80 api | grep -E "request_id=|rate_limit_hit=|quota_hit=|auth_failure=" || true

echo "selftest_9_2_4_limits end"
