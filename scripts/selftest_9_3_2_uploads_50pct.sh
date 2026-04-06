#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/_lib_api_port.sh"
load_api_local_port "${API_LOCAL_PORT:-}"


base_url="${BASE_URL:-http://127.0.0.1:${API_LOCAL_PORT:-9011}}"
ts=$(date +%Y%m%d_%H%M%S)
log_dir="docs/semana04/exec_logs"
log_file="${log_dir}/9_3_2_uploads_100pct_${ts}.log"
mkdir -p "$log_dir"

exec > >(tee -a "$log_file") 2>&1

echo "selftest_9_3_2_uploads_100pct start ts=${ts}"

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
service_role="$(get_env SUPABASE_SERVICE_ROLE_KEY)"
db_dsn="$(get_env DATABASE_URL)"
if [[ -z "$db_dsn" ]]; then
  db_dsn="$(get_env SUPABASE_DB_DSN)"
fi

if [[ -z "$issuer" && -n "$supabase_url" ]]; then
  issuer="${supabase_url%/}/auth/v1"
fi

if [[ -z "$jwt_secret" || -z "$issuer" ]]; then
  echo "missing SUPABASE_JWT_SECRET or issuer/SUPABASE_URL"
  exit 1
fi
if [[ -z "$db_dsn" ]]; then
  echo "missing DATABASE_URL or SUPABASE_DB_DSN (required to insert uploads/documents)"
  exit 1
fi
if [[ -z "$supabase_url" || -z "$service_role" ]]; then
  echo "missing SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY (required to upload to Storage)"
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

run_db_insert() {
  local dsn="$1"
  local user_id="$2"
  local folder_id="$3"
  local storage_path="$4"
  local original_filename="$5"
  local size_bytes="$6"

  if python3 -c 'import psycopg' >/dev/null 2>&1; then
    python3 - "$dsn" "$user_id" "$folder_id" "$storage_path" "$original_filename" "$size_bytes" <<'PY'
import sys
import json
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import psycopg

dsn = sys.argv[1]
user_id = sys.argv[2]
folder_id = sys.argv[3]
storage_path = sys.argv[4]
original_filename = sys.argv[5]
size_bytes = int(sys.argv[6])

def ensure_sslmode(dsn: str) -> str:
    parsed = urlparse(dsn)
    if parsed.scheme not in ("postgres", "postgresql"):
        return dsn
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if "sslmode" not in query:
        query["sslmode"] = "require"
    new_query = urlencode(query)
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, new_query, parsed.fragment))

dsn = ensure_sslmode(dsn)

with psycopg.connect(dsn) as conn:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO public.uploads (user_id, folder_id, storage_bucket, storage_path, original_filename, mime_type, size_bytes)
            VALUES (%s::uuid, %s::uuid, 'uploads', %s, %s, 'text/plain', %s)
            RETURNING id::text;
            """,
            (user_id, folder_id, storage_path, original_filename, size_bytes),
        )
        upload_id = cur.fetchone()[0]
        cur.execute(
            """
            INSERT INTO public.documents (user_id, folder_id, upload_id, title, source, status)
            VALUES (%s::uuid, %s::uuid, %s::uuid, 'Selftest Document', 'upload', 'pending')
            RETURNING id::text;
            """,
            (user_id, folder_id, upload_id),
        )
        document_id = cur.fetchone()[0]

print(json.dumps({"upload_id": upload_id, "document_id": document_id}))
PY
    return
  fi

  if command -v docker >/dev/null 2>&1; then
    if docker exec article_saas_api python -c 'import psycopg' >/dev/null 2>&1; then
      docker exec -i article_saas_api python - "$dsn" "$user_id" "$folder_id" "$storage_path" "$original_filename" "$size_bytes" <<'PY'
import sys
import json
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import psycopg

dsn = sys.argv[1]
user_id = sys.argv[2]
folder_id = sys.argv[3]
storage_path = sys.argv[4]
original_filename = sys.argv[5]
size_bytes = int(sys.argv[6])

def ensure_sslmode(dsn: str) -> str:
    parsed = urlparse(dsn)
    if parsed.scheme not in ("postgres", "postgresql"):
        return dsn
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if "sslmode" not in query:
        query["sslmode"] = "require"
    new_query = urlencode(query)
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, new_query, parsed.fragment))

dsn = ensure_sslmode(dsn)

with psycopg.connect(dsn) as conn:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO public.uploads (user_id, folder_id, storage_bucket, storage_path, original_filename, mime_type, size_bytes)
            VALUES (%s::uuid, %s::uuid, 'uploads', %s, %s, 'text/plain', %s)
            RETURNING id::text;
            """,
            (user_id, folder_id, storage_path, original_filename, size_bytes),
        )
        upload_id = cur.fetchone()[0]
        cur.execute(
            """
            INSERT INTO public.documents (user_id, folder_id, upload_id, title, source, status)
            VALUES (%s::uuid, %s::uuid, %s::uuid, 'Selftest Document', 'upload', 'pending')
            RETURNING id::text;
            """,
            (user_id, folder_id, upload_id),
        )
        document_id = cur.fetchone()[0]

print(json.dumps({"upload_id": upload_id, "document_id": document_id}))
PY
      return
    fi
  fi

  echo "psycopg not available in host or api container"
  exit 1
}

health_code=$(curl -sS -o /dev/null -w "%{http_code}" "${base_url}/health")
echo "health status=${health_code}"
[[ "$health_code" == "200" ]] || { echo "health check failed"; exit 1; }

openapi="$(curl -sS "${base_url}/openapi.json")"
printf "%s" "$openapi" | grep -q '"/v1/folders/{folder_id}/documents"' || { echo "missing /v1/folders/{folder_id}/documents"; exit 1; }
printf "%s" "$openapi" | grep -q '"/v1/documents/{document_id}"' || { echo "missing /v1/documents/{document_id}"; exit 1; }
printf "%s" "$openapi" | grep -q '"/v1/documents/{document_id}/process"' || { echo "missing /v1/documents/{document_id}/process"; exit 1; }

folder_tmp=$(mktemp)
folder_code=$(curl -sS -o "$folder_tmp" -w "%{http_code}" \
  -X POST "${base_url}/v1/folders" \
  -H "Authorization: Bearer ${jwt_a}" \
  -H "Content-Type: application/json" \
  -d '{"name":"Selftest 9.3.2 uploads"}')

echo "create folder status=${folder_code}"
[[ "$folder_code" == "201" ]] || { cat "$folder_tmp"; echo; exit 1; }

folder_id=$(python3 - <<'PY' "$folder_tmp"
import json, sys
print(json.load(open(sys.argv[1])).get("id", ""))
PY
)
rm -f "$folder_tmp"
[[ -n "$folder_id" ]] || { echo "missing folder_id"; exit 1; }
echo "folder_id=${folder_id}"

payload_file=$(mktemp)
printf "hello" > "$payload_file"
size_bytes=$(python3 - <<'PY' "$payload_file"
import os, sys
print(os.path.getsize(sys.argv[1]))
PY
)
original_filename="selftest.txt"
storage_path="users/${user_a}/folders/${folder_id}/${ts}_${original_filename}"
echo "uploading storage_path=${storage_path}"
upload_code=$(curl -sS -o /dev/null -w "%{http_code}" \
  -X POST "${supabase_url%/}/storage/v1/object/uploads/${storage_path}" \
  -H "Authorization: Bearer ${service_role}" \
  -H "apikey: ${service_role}" \
  -H "Content-Type: text/plain" \
  --data-binary "@${payload_file}")
rm -f "$payload_file"
echo "storage upload status=${upload_code}"
[[ "$upload_code" == "200" || "$upload_code" == "201" ]] || { echo "storage upload failed"; exit 1; }

ids_tmp=$(mktemp)
run_db_insert "$db_dsn" "$user_a" "$folder_id" "$storage_path" "$original_filename" "$size_bytes" > "$ids_tmp"

upload_id=$(python3 - <<'PY' "$ids_tmp"
import json, sys
print(json.load(open(sys.argv[1])).get("upload_id", ""))
PY
)
document_id=$(python3 - <<'PY' "$ids_tmp"
import json, sys
print(json.load(open(sys.argv[1])).get("document_id", ""))
PY
)
rm -f "$ids_tmp"
[[ -n "$upload_id" && -n "$document_id" ]] || { echo "missing upload_id/document_id"; exit 1; }
echo "upload_id=${upload_id}"
echo "document_id=${document_id}"

list_tmp=$(mktemp)
list_code=$(curl -sS -o "$list_tmp" -w "%{http_code}" \
  -H "Authorization: Bearer ${jwt_a}" \
  "${base_url}/v1/folders/${folder_id}/documents")

echo "list docs status=${list_code}"
[[ "$list_code" == "200" ]] || { cat "$list_tmp"; echo; exit 1; }
python3 - <<'PY' "$list_tmp" "$document_id"
import json, sys
body = json.load(open(sys.argv[1]))
doc_id = sys.argv[2]
items = body.get("items") or []
assert any(i.get("id") == doc_id for i in items), "document not found in list"
print("list contains document")
PY
rm -f "$list_tmp"

doc_tmp=$(mktemp)
doc_code=$(curl -sS -o "$doc_tmp" -w "%{http_code}" \
  -H "Authorization: Bearer ${jwt_a}" \
  "${base_url}/v1/documents/${document_id}")

echo "get doc status=${doc_code}"
[[ "$doc_code" == "200" ]] || { cat "$doc_tmp"; echo; exit 1; }
rm -f "$doc_tmp"

proc_tmp=$(mktemp)
proc_code=$(curl -sS -o "$proc_tmp" -w "%{http_code}" \
  -X POST "${base_url}/v1/documents/${document_id}/process" \
  -H "Authorization: Bearer ${jwt_a}" \
  -H "Content-Type: application/json" \
  -d '{}')

echo "process doc status=${proc_code}"
[[ "$proc_code" == "202" ]] || { cat "$proc_tmp"; echo; exit 1; }
job_id=$(python3 - <<'PY' "$proc_tmp"
import json, sys
print(json.load(open(sys.argv[1])).get("job_id", ""))
PY
)
rm -f "$proc_tmp"
[[ -n "$job_id" ]] || { echo "missing job_id"; exit 1; }
echo "job_id=${job_id}"

status=""
max_wait=30
for ((i=1; i<=max_wait; i++)); do
  status_tmp=$(mktemp)
  status_code=$(curl -sS -o "$status_tmp" -w "%{http_code}" \
    -H "Authorization: Bearer ${jwt_a}" \
    "${base_url}/v1/jobs/${job_id}")
  echo "poll ${i} job_status_code=${status_code}"
  [[ "$status_code" == "200" ]] || { cat "$status_tmp"; rm -f "$status_tmp"; exit 1; }
  status=$(python3 - <<'PY' "$status_tmp"
import json, sys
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

doc_status=""
for ((i=1; i<=max_wait; i++)); do
  tmp=$(mktemp)
  code=$(curl -sS -o "$tmp" -w "%{http_code}" \
    -H "Authorization: Bearer ${jwt_a}" \
    "${base_url}/v1/documents/${document_id}")
  [[ "$code" == "200" ]] || { cat "$tmp"; rm -f "$tmp"; exit 1; }
  doc_status=$(python3 - <<'PY' "$tmp"
import json, sys
print(json.load(open(sys.argv[1])).get("status", ""))
PY
)
  rm -f "$tmp"
  echo "doc_status=${doc_status}"
  if [[ "$doc_status" == "ready" || "$doc_status" == "failed" ]]; then
    break
  fi
  sleep 1
done

[[ "$doc_status" == "ready" ]] || { echo "document did not reach ready: status=${doc_status}"; exit 1; }

cross_doc_code=$(curl -sS -o /dev/null -w "%{http_code}" \
  -H "Authorization: Bearer ${jwt_b}" \
  "${base_url}/v1/documents/${document_id}")

echo "cross-user get doc status=${cross_doc_code}"
[[ "$cross_doc_code" == "404" ]] || { echo "expected 404 for cross-user doc"; exit 1; }

cross_list_code=$(curl -sS -o /dev/null -w "%{http_code}" \
  -H "Authorization: Bearer ${jwt_b}" \
  "${base_url}/v1/folders/${folder_id}/documents")

echo "cross-user list docs status=${cross_list_code}"
[[ "$cross_list_code" == "404" ]] || { echo "expected 404 for cross-user folder documents"; exit 1; }

cross_proc_code=$(curl -sS -o /dev/null -w "%{http_code}" \
  -X POST "${base_url}/v1/documents/${document_id}/process" \
  -H "Authorization: Bearer ${jwt_b}" \
  -H "Content-Type: application/json" \
  -d '{}')

echo "cross-user process doc status=${cross_proc_code}"
[[ "$cross_proc_code" == "404" ]] || { echo "expected 404 for cross-user process"; exit 1; }

echo "selftest_9_3_2_uploads_100pct end"
echo "log_file=${log_file}"
