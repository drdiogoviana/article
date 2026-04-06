#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/_lib_api_port.sh"
load_api_local_port "${API_LOCAL_PORT:-}"


base_url="${BASE_URL:-http://127.0.0.1:${API_LOCAL_PORT:-9011}}"
ts=$(date +%Y%m%d_%H%M%S)
log_dir="docs/semana06/exec_logs"
log_file="${log_dir}/9_5_4_batch_valid_files_${ts}.log"
mkdir -p "$log_dir"

exec > >(tee -a "$log_file") 2>&1

echo "selftest_9_5_4_batch_valid_files start ts=${ts}"

env_path="/opt/article-saas/infra/compose/.env"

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
service_role="$(get_env SUPABASE_SERVICE_ROLE_KEY)"
issuer="$(get_env SUPABASE_JWT_ISSUER)"
audience="$(get_env SUPABASE_JWT_AUD authenticated)"
jwt_secret="$(get_env SUPABASE_JWT_SECRET)"
db_dsn="$(get_env DATABASE_URL)"
if [[ -z "$db_dsn" ]]; then
  db_dsn="$(get_env SUPABASE_DB_DSN)"
fi

if [[ -z "$issuer" && -n "$supabase_url" ]]; then
  issuer="${supabase_url%/}/auth/v1"
fi

if [[ -z "$db_dsn" ]]; then
  echo "missing DATABASE_URL or SUPABASE_DB_DSN (required to insert uploads/documents)"
  exit 1
fi

if [[ -z "$jwt_secret" || -z "$issuer" ]]; then
  echo "missing SUPABASE_JWT_SECRET or issuer; required for cross-user 404 validation"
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

health_code=$(curl -sS -o /dev/null -w "%{http_code}" "${base_url}/health")
echo "health status=${health_code}"
[[ "$health_code" == "200" ]] || { echo "health check failed"; exit 1; }

openapi="$(curl -sS "${base_url}/openapi.json")"
printf "%s" "$openapi" | grep -q '"/v1/jobs"' || { echo "missing /v1/jobs"; exit 1; }
printf "%s" "$openapi" | grep -q '"/v1/documents/{document_id}/reindex"' || { echo "missing /v1/documents/{document_id}/reindex"; exit 1; }

folder_tmp=$(mktemp)
folder_code=$(curl -sS -o "$folder_tmp" -w "%{http_code}" \
  -X POST "${base_url}/v1/folders" \
  -H "Authorization: Bearer ${jwt_a}" \
  -H "Content-Type: application/json" \
  -d '{"name":"Selftest 9.5.4 batch files"}')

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

mime_for_ext() {
  case "$1" in
    pdf) echo "application/pdf" ;;
    txt) echo "text/plain" ;;
    csv) echo "text/csv" ;;
    docx) echo "application/vnd.openxmlformats-officedocument.wordprocessingml.document" ;;
    odt) echo "application/vnd.oasis.opendocument.text" ;;
    xlsx) echo "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" ;;
    ods) echo "application/vnd.oasis.opendocument.spreadsheet" ;;
    pptx) echo "application/vnd.openxmlformats-officedocument.presentationml.presentation" ;;
    odp) echo "application/vnd.oasis.opendocument.presentation" ;;
    *) echo "application/octet-stream" ;;
  esac
}

run_db_insert() {
  local dsn="$1"
  local user_id="$2"
  local folder_id="$3"
  local storage_path="$4"
  local original_filename="$5"
  local mime_type="$6"
  local size_bytes="$7"

  if python3 -c 'import psycopg' >/dev/null 2>&1; then
    python3 - "$dsn" "$user_id" "$folder_id" "$storage_path" "$original_filename" "$mime_type" "$size_bytes" <<'PY'
import sys
import json
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import psycopg

dsn = sys.argv[1]
user_id = sys.argv[2]
folder_id = sys.argv[3]
storage_path = sys.argv[4]
original_filename = sys.argv[5]
mime_type = sys.argv[6]
size_bytes = int(sys.argv[7])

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
            VALUES (%s::uuid, %s::uuid, 'uploads', %s, %s, %s, %s)
            RETURNING id::text;
            """,
            (user_id, folder_id, storage_path, original_filename, mime_type, size_bytes),
        )
        upload_id = cur.fetchone()[0]
        cur.execute(
            """
            INSERT INTO public.documents (user_id, folder_id, upload_id, title, source, status)
            VALUES (%s::uuid, %s::uuid, %s::uuid, %s, 'upload', 'pending')
            RETURNING id::text;
            """,
            (user_id, folder_id, upload_id, original_filename),
        )
        document_id = cur.fetchone()[0]

print(json.dumps({"upload_id": upload_id, "document_id": document_id}))
PY
    return
  fi

  if command -v docker >/dev/null 2>&1; then
    if docker exec article_saas_api python -c 'import psycopg' >/dev/null 2>&1; then
      docker exec -i article_saas_api python - "$dsn" "$user_id" "$folder_id" "$storage_path" "$original_filename" "$mime_type" "$size_bytes" <<'PY'
import sys
import json
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import psycopg

dsn = sys.argv[1]
user_id = sys.argv[2]
folder_id = sys.argv[3]
storage_path = sys.argv[4]
original_filename = sys.argv[5]
mime_type = sys.argv[6]
size_bytes = int(sys.argv[7])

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
            VALUES (%s::uuid, %s::uuid, 'uploads', %s, %s, %s, %s)
            RETURNING id::text;
            """,
            (user_id, folder_id, storage_path, original_filename, mime_type, size_bytes),
        )
        upload_id = cur.fetchone()[0]
        cur.execute(
            """
            INSERT INTO public.documents (user_id, folder_id, upload_id, title, source, status)
            VALUES (%s::uuid, %s::uuid, %s::uuid, %s, 'upload', 'pending')
            RETURNING id::text;
            """,
            (user_id, folder_id, upload_id, original_filename),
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

poll_status() {
  local job_id="$1"
  local tries=180
  local delay=1
  while (( tries > 0 )); do
    sleep "$delay"
    resp=$(curl -sS "${base_url}/v1/jobs/${job_id}" -H "Authorization: Bearer ${jwt_a}")
    status=$(python3 - <<'PY' "$resp"
import json, sys
try:
    data = json.loads(sys.argv[1])
except Exception:
    data = {}
print(data.get("status", ""))
PY
)
    echo "job status=${status}"
    if [[ "$status" == "done" ]]; then
      return 0
    fi
    if [[ "$status" == "failed" ]]; then
      echo "$resp"
      return 1
    fi
    tries=$((tries - 1))
  done
  echo "job polling timeout"
  return 1
}

query_chunks() {
  local dsn="$1"
  local user_id="$2"
  local document_id="$3"

  if python3 -c 'import psycopg' >/dev/null 2>&1; then
    python3 - "$dsn" "$user_id" "$document_id" <<'PY'
import sys
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import psycopg

dsn = sys.argv[1]
user_id = sys.argv[2]
document_id = sys.argv[3]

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
            SELECT count(*) AS chunks_total,
                   sum((embedding is not null)::int) AS chunks_with_embedding
            FROM public.chunks
            WHERE user_id = %s::uuid AND document_id = %s::uuid;
            """,
            (user_id, document_id),
        )
        row = cur.fetchone()
        print(f"chunks_total={row[0]}")
        print(f"chunks_with_embedding={row[1]}")
PY
    return
  fi

  if command -v docker >/dev/null 2>&1; then
    if docker exec article_saas_api python -c 'import psycopg' >/dev/null 2>&1; then
      docker exec -i article_saas_api python - "$dsn" "$user_id" "$document_id" <<'PY'
import sys
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import psycopg

dsn = sys.argv[1]
user_id = sys.argv[2]
document_id = sys.argv[3]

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
            SELECT count(*) AS chunks_total,
                   sum((embedding is not null)::int) AS chunks_with_embedding
            FROM public.chunks
            WHERE user_id = %s::uuid AND document_id = %s::uuid;
            """,
            (user_id, document_id),
        )
        row = cur.fetchone()
        print(f"chunks_total={row[0]}")
        print(f"chunks_with_embedding={row[1]}")
PY
      return
    fi
  fi

  echo "psycopg not available in host or api container"
  exit 1
}

if [[ -n "${FILES:-}" ]]; then
  read -r -a files <<<"${FILES}"
else
  files=(
    "/opt/article-saas/docs/semana06/selftest.pdf"
    "/opt/article-saas/docs/semana06/fixtures/teste1.txt"
    "/opt/article-saas/docs/semana06/fixtures/teste1.csv"
    "/opt/article-saas/docs/semana06/fixtures/teste1.docx"
    "/opt/article-saas/docs/semana06/fixtures/teste1.odt"
    "/opt/article-saas/docs/semana06/fixtures/teste1.xlsx"
    "/opt/article-saas/docs/semana06/fixtures/teste1.ods"
    "/opt/article-saas/docs/semana06/fixtures/teste1.pptx"
    "/opt/article-saas/docs/semana06/fixtures/teste1.odp"
  )
fi

for file_path in "${files[@]}"; do
  [[ -f "$file_path" ]] || { echo "missing file: $file_path"; exit 1; }
  filename=$(basename "$file_path")
  ext="${filename##*.}"
  mime_type=$(mime_for_ext "$ext")
  size_bytes=$(python3 - <<'PY' "$file_path"
import os, sys
print(os.path.getsize(sys.argv[1]))
PY
  )

  if [[ -z "$supabase_url" || -z "$service_role" ]]; then
    echo "missing SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY (required to upload)"
    exit 1
  fi

  storage_path="users/${user_a}/folders/${folder_id}/${ts}_${filename}"
  echo "uploading ${filename} to storage_path=${storage_path}"
  upload_code=$(curl -sS -o /dev/null -w "%{http_code}" \
    -X POST "${supabase_url%/}/storage/v1/object/uploads/${storage_path}" \
    -H "Authorization: Bearer ${service_role}" \
    -H "apikey: ${service_role}" \
    -H "Content-Type: ${mime_type}" \
    --data-binary "@${file_path}")
  echo "storage upload status=${upload_code}"
  [[ "$upload_code" == "200" || "$upload_code" == "201" ]] || { echo "storage upload failed"; exit 1; }

  ids_tmp=$(mktemp)
  run_db_insert "$db_dsn" "$user_a" "$folder_id" "$storage_path" "$filename" "$mime_type" "$size_bytes" > "$ids_tmp"
  document_id=$(python3 - <<'PY' "$ids_tmp"
import json, sys
print(json.load(open(sys.argv[1])).get("document_id", ""))
PY
  )
  rm -f "$ids_tmp"
  [[ -n "$document_id" ]] || { echo "missing document_id"; exit 1; }
  echo "document_id=${document_id} file=${filename}"

  proc_tmp=$(mktemp)
  proc_code=$(curl -sS -o "$proc_tmp" -w "%{http_code}" \
    -X POST "${base_url}/v1/documents/${document_id}/process" \
    -H "Authorization: Bearer ${jwt_a}" \
    -H "Content-Type: application/json" \
    -d '{}')
  echo "process doc status=${proc_code}"
  [[ "$proc_code" == "202" ]] || { cat "$proc_tmp"; echo; exit 1; }
  ingest_job=$(python3 - <<'PY' "$proc_tmp"
import json, sys
print(json.load(open(sys.argv[1])).get("job_id", ""))
PY
  )
  rm -f "$proc_tmp"
  [[ -n "$ingest_job" ]] || { echo "missing ingest job_id"; exit 1; }
  echo "ingest job_id=${ingest_job}"
  poll_status "$ingest_job"

  reindex_tmp=$(mktemp)
  reindex_code=$(curl -sS -o "$reindex_tmp" -w "%{http_code}" \
    -X POST "${base_url}/v1/documents/${document_id}/reindex" \
    -H "Authorization: Bearer ${jwt_a}" \
    -H "Content-Type: application/json" \
    -d '{}')
  echo "reindex doc status=${reindex_code}"
  [[ "$reindex_code" == "202" ]] || { cat "$reindex_tmp"; echo; exit 1; }
  embed_job=$(python3 - <<'PY' "$reindex_tmp"
import json, sys
print(json.load(open(sys.argv[1])).get("job_id", ""))
PY
  )
  rm -f "$reindex_tmp"
  [[ -n "$embed_job" ]] || { echo "missing embed job_id"; exit 1; }
  echo "embed job_id=${embed_job}"
  poll_status "$embed_job"

  doc_code=$(curl -sS -o /dev/null -w "%{http_code}" \
    -X GET "${base_url}/v1/documents/${document_id}" \
    -H "Authorization: Bearer ${jwt_b}")
  echo "cross-user get doc status=${doc_code}"
  [[ "$doc_code" == "404" ]] || { echo "expected 404 for cross-user"; exit 1; }

  query_chunks "$db_dsn" "$user_a" "$document_id"
done

echo "selftest_9_5_4_batch_valid_files done"
