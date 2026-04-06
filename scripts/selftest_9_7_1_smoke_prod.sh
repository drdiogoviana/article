#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/_lib_api_port.sh"
load_api_local_port "${API_LOCAL_PORT:-}"


cd /opt/article-saas

base_url="${BASE_URL:-http://127.0.0.1:${API_LOCAL_PORT:-9011}}"
public_api_url="${PUBLIC_API_URL:-https://apiarticle.drdiogoviana.com.br}"
ts="$(date +%Y%m%d_%H%M%S)"
log_dir="docs/semana09/exec_logs"
mkdir -p "$log_dir"
log_file="$log_dir/9_7_1_smoke_prod_${ts}.log"

exec > >(tee -a "$log_file") 2>&1

echo "selftest_9_7_1_smoke_prod start ts=${ts}"
echo "base_url=${base_url}"
echo "public_api_url=${public_api_url}"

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

echo "[1/8] health local"
health_code=$(curl -sS -o /dev/null -w "%{http_code}" "${base_url}/health")
echo "health_local_status=${health_code}"
[[ "$health_code" == "200" ]] || exit 1

echo "[2/8] health public + headers (best effort)"
public_code=$(curl -sS -o /dev/null -w "%{http_code}" "${public_api_url}/health" || true)
echo "health_public_status=${public_code}"
curl -sS -I "${public_api_url}/health" | rg -n "strict-transport-security|x-content-type-options|x-frame-options|content-security-policy|permissions-policy" -i || true

echo "[3/8] auth /v1/me"
me_tmp=$(mktemp)
me_code=$(curl -sS -o "$me_tmp" -w "%{http_code}" -H "Authorization: Bearer ${jwt_a}" "${base_url}/v1/me")
echo "me_status=${me_code}"
[[ "$me_code" == "200" ]] || { cat "$me_tmp"; rm -f "$me_tmp"; exit 1; }
rm -f "$me_tmp"

echo "[4/8] CRUD folders/conversations/messages + 404 cross-user"
folder_tmp=$(mktemp)
folder_code=$(curl -sS -o "$folder_tmp" -w "%{http_code}" -X POST "${base_url}/v1/folders" -H "Authorization: Bearer ${jwt_a}" -H "Content-Type: application/json" -d '{"name":"Prod Smoke Folder"}')
[[ "$folder_code" == "201" ]] || { cat "$folder_tmp"; rm -f "$folder_tmp"; exit 1; }
folder_id=$(python3 - <<'PY' "$folder_tmp"
import json,sys
print(json.load(open(sys.argv[1])).get("id",""))
PY
)
rm -f "$folder_tmp"

conv_tmp=$(mktemp)
conv_code=$(curl -sS -o "$conv_tmp" -w "%{http_code}" -X POST "${base_url}/v1/folders/${folder_id}/conversations" -H "Authorization: Bearer ${jwt_a}" -H "Content-Type: application/json" -d '{"title":"Prod Smoke Conversation"}')
[[ "$conv_code" == "201" ]] || { cat "$conv_tmp"; rm -f "$conv_tmp"; exit 1; }
conversation_id=$(python3 - <<'PY' "$conv_tmp"
import json,sys
print(json.load(open(sys.argv[1])).get("id",""))
PY
)
rm -f "$conv_tmp"

msg_tmp=$(mktemp)
msg_code=$(curl -sS -o "$msg_tmp" -w "%{http_code}" -X POST "${base_url}/v1/conversations/${conversation_id}/messages" -H "Authorization: Bearer ${jwt_a}" -H "Content-Type: application/json" -d '{"role":"user","content":"healthcheck stream and rag"}')
[[ "$msg_code" == "201" ]] || { cat "$msg_tmp"; rm -f "$msg_tmp"; exit 1; }
message_id=$(python3 - <<'PY' "$msg_tmp"
import json,sys
print(json.load(open(sys.argv[1])).get("id",""))
PY
)
rm -f "$msg_tmp"

cross_code=$(curl -sS -o /dev/null -w "%{http_code}" -H "Authorization: Bearer ${jwt_b}" "${base_url}/v1/messages/${message_id}")
echo "cross_user_message_status=${cross_code}"
[[ "$cross_code" == "404" ]] || exit 1

echo "[5/8] stream assistant"
stream_tmp=$(mktemp)
curl -sS -N -X POST -H "Authorization: Bearer ${jwt_a}" -H "Accept: text/event-stream" "${base_url}/v1/conversations/${conversation_id}/assistant/stream" > "$stream_tmp"
done_payload=$(python3 - <<'PY' "$stream_tmp"
import json,sys
lines=[line.strip() for line in open(sys.argv[1],"r",encoding="utf-8")]
for i,line in enumerate(lines):
    if line=="event: done" and i+1 < len(lines):
        nxt=lines[i+1]
        if nxt.startswith("data: "):
            print(nxt[6:])
            break
PY
)
rm -f "$stream_tmp"
[[ -n "$done_payload" ]] || exit 1
stream_message_id=$(python3 - <<'PY' "$done_payload"
import json,sys
print(json.loads(sys.argv[1]).get("message_id",""))
PY
)
[[ -n "$stream_message_id" ]] || exit 1

echo "[6/8] jobs enqueue/status"
job_tmp=$(mktemp)
job_code=$(curl -sS -o "$job_tmp" -w "%{http_code}" -X POST "${base_url}/v1/jobs" -H "Authorization: Bearer ${jwt_a}" -H "Content-Type: application/json" -d '{"type":"fail_once","payload":{}}')
[[ "$job_code" == "202" ]] || { cat "$job_tmp"; rm -f "$job_tmp"; exit 1; }
job_id=$(python3 - <<'PY' "$job_tmp"
import json,sys
print(json.load(open(sys.argv[1])).get("job_id",""))
PY
)
rm -f "$job_tmp"

status=""
for _ in $(seq 1 30); do
  status_tmp=$(mktemp)
  status_code=$(curl -sS -o "$status_tmp" -w "%{http_code}" -H "Authorization: Bearer ${jwt_a}" "${base_url}/v1/jobs/${job_id}")
  [[ "$status_code" == "200" ]] || { cat "$status_tmp"; rm -f "$status_tmp"; exit 1; }
  status=$(python3 - <<'PY' "$status_tmp"
import json,sys
print(json.load(open(sys.argv[1])).get("status",""))
PY
)
  rm -f "$status_tmp"
  [[ "$status" == "done" || "$status" == "failed" ]] && break
  sleep 1
done
[[ "$status" == "done" ]] || exit 1

echo "[7/8] rag search endpoint"
rag_tmp=$(mktemp)
rag_code=$(curl -sS -o "$rag_tmp" -w "%{http_code}" -X POST "${base_url}/v1/folders/${folder_id}/rag/search" -H "Authorization: Bearer ${jwt_a}" -H "Content-Type: application/json" -d '{"query_text":"smoke rag query","top_k":3}')
echo "rag_status=${rag_code}"
[[ "$rag_code" == "200" ]] || { cat "$rag_tmp"; rm -f "$rag_tmp"; exit 1; }
rm -f "$rag_tmp"

echo "[8/8] /internal/ping expected 401 sem token"
internal_code=$(curl -sS -o /dev/null -w "%{http_code}" "${base_url}/internal/ping")
echo "internal_ping_without_token_status=${internal_code}"
[[ "$internal_code" == "401" ]] || exit 1

echo "selftest_9_7_1_smoke_prod end ts=${ts}"
