#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/_lib_api_port.sh"
load_api_local_port "${API_LOCAL_PORT:-}"


base_url="${BASE_URL:-http://127.0.0.1:${API_LOCAL_PORT:-9011}}"
ts=$(date +%Y%m%d_%H%M%S)
log_dir="docs/semana06/exec_logs"
log_file="${log_dir}/9_5_1_jobs_${ts}.log"
mkdir -p "$log_dir"

exec > >(tee -a "$log_file") 2>&1

echo "selftest_9_5_1_jobs start ts=${ts}"

env_path="infra/compose/.env"

get_env() {
  local key="$1"
  local default="${2:-}"
  if [[ -n "${!key:-}" ]]; then
    echo "${!key}"
    return
  fi
  if [[ ! -f "$env_path" ]]; then
    echo "$default"
    return
  fi
  local line
  while IFS= read -r line; do
    if [[ "$line" == "#"* ]] || [[ -z "$line" ]]; then
      continue
    fi
    if [[ "$line" == "$key="* ]]; then
      echo "${line#*=}" | sed -e "s/^'//" -e "s/'$//" -e 's/^\"//' -e 's/\"$//'
      return
    fi
  done < "$env_path"
  echo "$default"
}

supabase_url="$(get_env SUPABASE_URL)"
issuer="$(get_env SUPABASE_JWT_ISSUER)"
audience="$(get_env SUPABASE_JWT_AUD authenticated)"
jwt_secret="$(get_env SUPABASE_JWT_SECRET)"
jobs_payload_max_bytes="$(get_env JOBS_PAYLOAD_MAX_BYTES 20000)"

if [[ -z "$issuer" && -n "$supabase_url" ]]; then
  issuer="${supabase_url%/}/auth/v1"
fi

if [[ -z "$jwt_secret" || -z "$issuer" ]]; then
  echo "missing SUPABASE_JWT_SECRET or issuer/SUPABASE_URL"
  exit 1
fi

secret_len=${#jwt_secret}
secret_sha=$(JWT_SECRET="$jwt_secret" python3 - <<'PY'
import hashlib
import os
secret = os.environ.get("JWT_SECRET", "")
print(hashlib.sha256(secret.encode("utf-8")).hexdigest())
PY
)

echo "jwt_secret_len=${secret_len}"
echo "jwt_secret_sha256=${secret_sha}"
echo "jobs_payload_max_bytes=${jobs_payload_max_bytes}"

mk_token() {
  local subject="$1"
  local outfile="$2"
  python3 - <<'PY' "$jwt_secret" "$issuer" "$audience" "$subject" "$outfile"
import sys
import time
from jose import jwt

secret = sys.argv[1]
issuer = sys.argv[2]
aud = sys.argv[3]
sub = sys.argv[4]
outfile = sys.argv[5]
now = int(time.time())
payload = {
    "sub": sub,
    "iss": issuer,
    "aud": aud,
    "iat": now,
    "exp": now + 3600,
}

token = jwt.encode(payload, secret, algorithm="HS256")
with open(outfile, "w", encoding="utf-8") as f:
    f.write(token)
PY
}

tmp_a=$(mktemp)
tmp_b=$(mktemp)
user_a=$(python3 - <<'PY'
import uuid
print(uuid.uuid4())
PY
)
user_b=$(python3 - <<'PY'
import uuid
print(uuid.uuid4())
PY
)

mk_token "$user_a" "$tmp_a"
mk_token "$user_b" "$tmp_b"

jwt_a=$(cat "$tmp_a")
jwt_b=$(cat "$tmp_b")
rm -f "$tmp_a" "$tmp_b"

health_code=$(curl -sS -o /dev/null -w "%{http_code}" "${base_url}/health")
echo "health status=${health_code}"
[[ "$health_code" == "200" ]] || { echo "health check failed"; exit 1; }

openapi="$(curl -sS "${base_url}/openapi.json")"
printf "%s" "$openapi" | grep -q '"/v1/jobs"' || { echo "missing /v1/jobs"; exit 1; }
printf "%s" "$openapi" | grep -q '"/v1/jobs/{job_id}"' || { echo "missing /v1/jobs/{job_id}"; exit 1; }

enqueue_tmp=$(mktemp)
enqueue_code=$(curl -sS -o "$enqueue_tmp" -w "%{http_code}" \
  -X POST "${base_url}/v1/jobs" \
  -H "Authorization: Bearer ${jwt_a}" \
  -H "Content-Type: application/json" \
  -d '{"type":"fail_once","payload":{"note":"selftest"}}')

echo "enqueue status=${enqueue_code}"
[[ "$enqueue_code" == "202" ]] || { cat "$enqueue_tmp"; echo; exit 1; }

job_id=$(python3 - <<'PY' "$enqueue_tmp"
import json
import sys
print(json.load(open(sys.argv[1])).get("job_id", ""))
PY
)
rm -f "$enqueue_tmp"
[[ -n "$job_id" ]] || { echo "missing job_id"; exit 1; }
echo "job_id=${job_id}"

missing_id=$(python3 - <<'PY'
import uuid
print(uuid.uuid4())
PY
)
missing_code=$(curl -sS -o /dev/null -w "%{http_code}" \
  -H "Authorization: Bearer ${jwt_a}" \
  "${base_url}/v1/jobs/${missing_id}")
echo "missing job status=${missing_code}"
[[ "$missing_code" == "404" ]] || { echo "expected 404 for missing job"; exit 1; }

invalid_tmp=$(mktemp)
invalid_code=$(curl -sS -o "$invalid_tmp" -w "%{http_code}" \
  -X POST "${base_url}/v1/jobs" \
  -H "Authorization: Bearer ${jwt_a}" \
  -H "Content-Type: application/json" \
  -d '{"type":"invalid_type","payload":{}}')
echo "invalid type status=${invalid_code}"
[[ "$invalid_code" == "400" ]] || { cat "$invalid_tmp"; echo; exit 1; }
rm -f "$invalid_tmp"

big_payload=$(python3 - <<'PY' "$jobs_payload_max_bytes"
import json
import sys
limit = int(sys.argv[1])
payload = {"type": "noop", "payload": {"blob": "x" * (limit + 200)}}
print(json.dumps(payload))
PY
)
too_large_tmp=$(mktemp)
too_large_code=$(curl -sS -o "$too_large_tmp" -w "%{http_code}" \
  -X POST "${base_url}/v1/jobs" \
  -H "Authorization: Bearer ${jwt_a}" \
  -H "Content-Type: application/json" \
  -d "$big_payload")
echo "payload too large status=${too_large_code}"
[[ "$too_large_code" == "400" ]] || { cat "$too_large_tmp"; echo; exit 1; }
rm -f "$too_large_tmp"

status=""
max_wait=30
for ((i=1; i<=max_wait; i++)); do
  status_tmp=$(mktemp)
  status_code=$(curl -sS -o "$status_tmp" -w "%{http_code}" \
    -H "Authorization: Bearer ${jwt_a}" \
    "${base_url}/v1/jobs/${job_id}")
  echo "poll ${i} status_code=${status_code}"
  if [[ "$status_code" != "200" ]]; then
    cat "$status_tmp"
    rm -f "$status_tmp"
    exit 1
  fi
  status=$(python3 - <<'PY' "$status_tmp"
import json
import sys
print(json.load(open(sys.argv[1])).get("status", ""))
PY
)
  rm -f "$status_tmp"
  echo "job_status=${status}"
  if [[ "$status" == "done" || "$status" == "failed" ]]; then
    break
  fi
  sleep 1
done

[[ "$status" == "done" ]] || { echo "job did not complete: status=${status}"; exit 1; }

cross_code=$(curl -sS -o /dev/null -w "%{http_code}" \
  -H "Authorization: Bearer ${jwt_b}" \
  "${base_url}/v1/jobs/${job_id}")
echo "cross-user job status=${cross_code}"
[[ "$cross_code" == "404" ]] || { echo "expected 404 for cross-user job"; exit 1; }

echo "selftest_9_5_1_jobs end"
