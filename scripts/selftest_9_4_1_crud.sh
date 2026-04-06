#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/_lib_api_port.sh"
load_api_local_port "${API_LOCAL_PORT:-}"


base_url="${BASE_URL:-http://127.0.0.1:${API_LOCAL_PORT:-9011}}"
ts=$(date +%Y%m%d_%H%M%S)
log_dir="docs/semana03/exec_logs"
log_file="${log_dir}/9_4_1_selftest_${ts}.log"
mkdir -p "$log_dir"

exec > >(tee -a "$log_file") 2>&1

echo "selftest_9_4_1_crud start ts=${ts}"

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
      echo "${line#*=}" | sed -e "s/^'//" -e "s/'$//" -e 's/^"//' -e 's/"$//'
      return
    fi
  done < "$env_path"
  echo "$default"
}

supabase_url="$(get_env SUPABASE_URL)"
issuer="$(get_env SUPABASE_JWT_ISSUER)"
audience="$(get_env SUPABASE_JWT_AUD authenticated)"
jwt_secret="$(get_env SUPABASE_JWT_SECRET)"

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

mk_token() {
  local subject="$1"
  local outfile="$2"
  python3 - <<'PY' "$jwt_secret" "$issuer" "$audience" "$subject" "$outfile"
import json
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
printf "%s" "$openapi" | grep -q '"/v1/folders"' || { echo "missing /v1/folders"; exit 1; }
printf "%s" "$openapi" | grep -q '"/v1/conversations"' || { echo "missing /v1/conversations"; exit 1; }
printf "%s" "$openapi" | grep -q '"/v1/conversations/{conversation_id}/messages"' || { echo "missing /v1/conversations/{conversation_id}/messages"; exit 1; }
printf "%s" "$openapi" | grep -q '"/v1/messages/{message_id}"' || { echo "missing /v1/messages/{message_id}"; exit 1; }

folder_tmp=$(mktemp)
folder_code=$(curl -sS -o "$folder_tmp" -w "%{http_code}" \
  -X POST "${base_url}/v1/folders" \
  -H "Authorization: Bearer ${jwt_a}" \
  -H "Content-Type: application/json" \
  -d '{"name":"Folder A"}')

echo "create folder status=${folder_code}"
[[ "$folder_code" == "201" ]] || { cat "$folder_tmp"; echo; exit 1; }

folder_id=$(python3 - <<'PY' "$folder_tmp"
import json
import sys
print(json.load(open(sys.argv[1])).get("id", ""))
PY
)
rm -f "$folder_tmp"
[[ -n "$folder_id" ]] || { echo "missing folder_id"; exit 1; }

conv_tmp=$(mktemp)
conv_code=$(curl -sS -o "$conv_tmp" -w "%{http_code}" \
  -X POST "${base_url}/v1/folders/${folder_id}/conversations" \
  -H "Authorization: Bearer ${jwt_a}" \
  -H "Content-Type: application/json" \
  -d '{"title":"Chat A"}')

echo "create conversation status=${conv_code}"
[[ "$conv_code" == "201" ]] || { cat "$conv_tmp"; echo; exit 1; }

conversation_id=$(python3 - <<'PY' "$conv_tmp"
import json
import sys
print(json.load(open(sys.argv[1])).get("id", ""))
PY
)
rm -f "$conv_tmp"
[[ -n "$conversation_id" ]] || { echo "missing conversation_id"; exit 1; }

list_tmp=$(mktemp)
list_code=$(curl -sS --max-time 10 -o "$list_tmp" -w "%{http_code}" \
  -H "Authorization: Bearer ${jwt_a}" \
  "${base_url}/v1/folders/${folder_id}/conversations")

echo "list folder conversations status=${list_code}"
if [[ "$list_code" != "200" ]]; then
  echo "list folder conversations body:"
  cat "$list_tmp" || true
  echo
  rm -f "$list_tmp"
  exit 1
fi
rm -f "$list_tmp"

msg_tmp=$(mktemp)
msg_code=$(curl -sS -o "$msg_tmp" -w "%{http_code}" \
  -X POST "${base_url}/v1/conversations/${conversation_id}/messages" \
  -H "Authorization: Bearer ${jwt_a}" \
  -H "Content-Type: application/json" \
  -d '{"role":"user","content":"hi"}')

echo "create message status=${msg_code}"
[[ "$msg_code" == "201" ]] || { cat "$msg_tmp"; echo; exit 1; }

message_id=$(python3 - <<'PY' "$msg_tmp"
import json
import sys
print(json.load(open(sys.argv[1])).get("id", ""))
PY
)
rm -f "$msg_tmp"
[[ -n "$message_id" ]] || { echo "missing message_id"; exit 1; }

cross_code=$(curl -sS -o /dev/null -w "%{http_code}" \
  -H "Authorization: Bearer ${jwt_b}" \
  "${base_url}/v1/conversations/${conversation_id}")

echo "cross-user conversation status=${cross_code}"
[[ "$cross_code" == "404" ]] || { echo "expected 404 for cross-user conversation"; exit 1; }

cross_msg_code=$(curl -sS -o /dev/null -w "%{http_code}" \
  -H "Authorization: Bearer ${jwt_b}" \
  "${base_url}/v1/messages/${message_id}")

echo "cross-user message status=${cross_msg_code}"
[[ "$cross_msg_code" == "404" ]] || { echo "expected 404 for cross-user message"; exit 1; }

echo "selftest_9_4_1_crud end"
