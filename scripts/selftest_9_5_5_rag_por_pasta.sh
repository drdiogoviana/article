#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/_lib_api_port.sh"
load_api_local_port "${API_LOCAL_PORT:-}"


base_url="${BASE_URL:-http://127.0.0.1:${API_LOCAL_PORT:-9011}}"
base_url="$(printf '%s' "$base_url" | tr -d '[:space:]')"
ts=$(date +%Y%m%d_%H%M%S)
log_dir="docs/semana07/exec_logs"
log_file="${log_dir}/9_5_5_rag_por_pasta_${ts}.log"
mkdir -p "$log_dir"

exec > >(tee -a "$log_file") 2>&1

echo "selftest_9_5_5_rag_por_pasta start ts=${ts}"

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
issuer="$(get_env SUPABASE_JWT_ISSUER)"
audience="$(get_env SUPABASE_JWT_AUD authenticated)"
jwt_secret="$(get_env SUPABASE_JWT_SECRET)"
access_token_env="$(get_env SUPABASE_ACCESS_TOKEN)"
access_token_b_env="$(get_env SUPABASE_ACCESS_TOKEN_B)"
jwt_a_env="${JWT_A:-}"
jwt_b_env="${JWT_B:-}"
db_dsn="$(get_env DATABASE_URL)"
if [[ -z "$db_dsn" ]]; then
  db_dsn="$(get_env SUPABASE_DB_DSN)"
fi

if [[ -z "$issuer" && -n "$supabase_url" ]]; then
  issuer="${supabase_url%/}/auth/v1"
fi

if [[ -z "$db_dsn" ]]; then
  echo "missing DATABASE_URL or SUPABASE_DB_DSN (required to insert documents)"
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

if [[ -n "$jwt_a_env" ]]; then
  jwt_a="$jwt_a_env"
elif [[ -n "$access_token_env" ]]; then
  jwt_a="$access_token_env"
else
  if [[ -n "$jwt_secret" && -n "$issuer" ]]; then
    mk_token "$user_a" "$tmp_a"
    jwt_a=$(cat "$tmp_a")
  else
    echo "missing JWT secret; set SUPABASE_ACCESS_TOKEN"
    exit 1
  fi
fi
jwt_a="$(printf '%s' "$jwt_a" | tr -d '[:space:]')"
if printf '%s' "$jwt_a" | grep -q '[[:space:]]'; then
  echo "warning: jwt_a contains whitespace" >&2
fi
if printf '%s' "$jwt_a" | grep -q '[^A-Za-z0-9._-]'; then
  echo "warning: jwt_a contains non-base64url chars" >&2
fi
echo "jwt_a_len=${#jwt_a}" >&2

if [[ -n "$jwt_b_env" ]]; then
  jwt_b="$jwt_b_env"
elif [[ -n "$access_token_b_env" ]]; then
  jwt_b="$access_token_b_env"
else
  if [[ -n "$jwt_secret" && -n "$issuer" ]]; then
    mk_token "$user_b" "$tmp_b"
    jwt_b=$(cat "$tmp_b")
  else
    jwt_b=""
  fi
fi
jwt_b="$(printf '%s' "$jwt_b" | tr -d '[:space:]')"

rm -f "$tmp_a" "$tmp_b"

health_code=$(curl -sS -o /dev/null -w "%{http_code}" "${base_url}/health")
echo "health status=${health_code}"
[[ "$health_code" == "200" ]] || { echo "health check failed"; exit 1; }

openapi="$(curl -sS "${base_url}/openapi.json")"
printf "%s" "$openapi" | grep -q '"/v1/folders/{folder_id}/rag/search"' || { echo "missing rag/search route"; exit 1; }

create_folder() {
  local name="$1"
  local out
  out=$(mktemp)
  local code
  code=$(curl -sS -o "$out" -w "%{http_code}" \
    -X POST "${base_url}/v1/folders" \
    -H "Authorization: Bearer ${jwt_a}" \
    -H "Content-Type: application/json" \
    -d "{\"name\":\"${name}\"}")
  echo "create folder status=${code}" >&2
  [[ "$code" == "201" ]] || { cat "$out"; echo; exit 1; }
  python3 - <<'PY' "$out"
import json, sys
print(json.load(open(sys.argv[1])).get("id", ""))
PY
  rm -f "$out"
}

folder_a=$(create_folder "Selftest RAG A")
folder_b=$(create_folder "Selftest RAG B")
echo "folder_a=${folder_a}"
echo "folder_b=${folder_b}"

run_db_insert() {
  local dsn="$1"
  local user_id="$2"
  local folder_id="$3"
  local title="$4"
  local content="$5"

  if python3 -c 'import psycopg' >/dev/null 2>&1; then
    python3 - "$dsn" "$user_id" "$folder_id" "$title" "$content" <<'PY'
import sys
import json
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
import psycopg

dsn = sys.argv[1]
user_id = sys.argv[2]
folder_id = sys.argv[3]
title = sys.argv[4]
content_text = sys.argv[5]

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
            INSERT INTO public.documents (user_id, folder_id, title, source, status, content_text, metadata)
            VALUES (%s::uuid, %s::uuid, %s, 'selftest', 'ready', %s, '{}'::jsonb)
            RETURNING id::text;
            """,
            (user_id, folder_id, title, content_text),
        )
        document_id = cur.fetchone()[0]

print(json.dumps({"document_id": document_id}))
PY
    return
  fi

  if command -v docker >/dev/null 2>&1 && docker ps --format '{{.Names}}' | grep -q '^article_saas_api$'; then
    docker exec -i article_saas_api python - "$dsn" "$user_id" "$folder_id" "$title" "$content" <<'PY'
import sys
import json
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
import psycopg

dsn = sys.argv[1]
user_id = sys.argv[2]
folder_id = sys.argv[3]
title = sys.argv[4]
content_text = sys.argv[5]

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
            INSERT INTO public.documents (user_id, folder_id, title, source, status, content_text, metadata)
            VALUES (%s::uuid, %s::uuid, %s, 'selftest', 'ready', %s, '{}'::jsonb)
            RETURNING id::text;
            """,
            (user_id, folder_id, title, content_text),
        )
        document_id = cur.fetchone()[0]

print(json.dumps({"document_id": document_id}))
PY
    return
  fi

  echo "psycopg not available (host or api container); cannot insert test document"
  exit 1
}

content_a="conteudo_unico_pasta_a_${ts} " 
content_b="conteudo_unico_pasta_b_${ts} "
doc_a=$(run_db_insert "$db_dsn" "$user_a" "$folder_a" "RAG A" "${content_a}documento A" | tail -n 1)
doc_b=$(run_db_insert "$db_dsn" "$user_a" "$folder_b" "RAG B" "${content_b}documento B" | tail -n 1)

document_id_a=$(python3 - <<'PY' "$doc_a" | tr -d '\r\n' | tr -cd '0-9a-fA-F-'
import json, sys
print(json.loads(sys.argv[1]).get("document_id",""))
PY
)
document_id_b=$(python3 - <<'PY' "$doc_b" | tr -d '\r\n' | tr -cd '0-9a-fA-F-'
import json, sys
print(json.loads(sys.argv[1]).get("document_id",""))
PY
)
if [[ ${#document_id_a} -ne 36 || ${#document_id_b} -ne 36 ]]; then
  echo "invalid document_id length (a=${#document_id_a}, b=${#document_id_b})"
  exit 1
fi
echo "document_id_a=${document_id_a}"
echo "document_id_b=${document_id_b}"

reindex() {
  local doc_id
  doc_id="$(printf '%s' "$1" | tr -cd '0-9a-fA-F-')"
  if [[ ${#doc_id} -ne 36 ]]; then
    echo "invalid document_id for reindex len=${#doc_id}" >&2
    exit 1
  fi
  local url="${base_url}/v1/documents/${doc_id}/reindex"
  printf 'reindex url=%s\n' "$url" >&2
  local out
  out=$(mktemp)
  local code
  code=$(python3 - "$url" "$jwt_a" "$out" <<'PY'
import sys
import urllib.request
import urllib.error

url = sys.argv[1]
token = sys.argv[2]
out = sys.argv[3]

req = urllib.request.Request(url, method="POST")
req.add_header("Authorization", f"Bearer {token}")
req.add_header("Content-Type", "application/json")
try:
    with urllib.request.urlopen(req, timeout=10) as resp:
        body = resp.read().decode("utf-8")
        status = resp.status
except urllib.error.HTTPError as e:
    body = e.read().decode("utf-8", errors="ignore")
    status = e.code
except Exception as e:
    body = str(e)
    status = 0

with open(out, "w", encoding="utf-8") as f:
    f.write(body)
print(status)
PY
  )
  echo "reindex status=${code} doc_id=${doc_id}" >&2
  [[ "$code" == "202" ]] || { cat "$out"; echo; exit 1; }
  python3 - <<'PY' "$out"
import json, sys
print(json.load(open(sys.argv[1])).get("job_id",""))
PY
  rm -f "$out"
}

poll_job() {
  local job_id
  job_id="$(printf '%s' "$1" | tr -cd '0-9a-fA-F-')"
  if [[ ${#job_id} -ne 36 ]]; then
    echo "invalid job_id len=${#job_id}" >&2
    exit 1
  fi
  local attempt=0
  while [[ $attempt -lt 60 ]]; do
    attempt=$((attempt+1))
    local out
    out=$(mktemp)
    local code
    code=$(curl -sS -o "$out" -w "%{http_code}" \
      -H "Authorization: Bearer ${jwt_a}" \
      "${base_url}/v1/jobs/${job_id}")
    if [[ "$code" != "200" ]]; then
      cat "$out"
      rm -f "$out"
      echo "job status failed"
      exit 1
    fi
    local status
    status=$(python3 - <<'PY' "$out"
import json, sys
print(json.load(open(sys.argv[1])).get("status",""))
PY
)
    rm -f "$out"
    echo "job status=${status}"
    if [[ "$status" == "done" ]]; then
      return
    fi
    if [[ "$status" == "failed" ]]; then
      echo "job failed"
      exit 1
    fi
    sleep 2
  done
  echo "job timeout"
  exit 1
}

job_a=$(reindex "$document_id_a")
poll_job "$job_a"
job_b=$(reindex "$document_id_b")
poll_job "$job_b"

rag_search() {
  local folder_id="$1"
  local query="$2"
  local token="$3"
  local out
  out=$(mktemp)
  local code
  code=$(curl -sS -o "$out" -w "%{http_code}" \
    -X POST "${base_url}/v1/folders/${folder_id}/rag/search" \
    -H "Authorization: Bearer ${token}" \
    -H "Content-Type: application/json" \
    -d "{\"query_text\":\"${query}\",\"top_k\":5}")
  echo "rag/search status=${code}"
  cat "$out"
  echo
  rm -f "$out"
  return $code
}

rag_response_a=$(curl -sS -X POST "${base_url}/v1/folders/${folder_a}/rag/search" \
  -H "Authorization: Bearer ${jwt_a}" \
  -H "Content-Type: application/json" \
  -d "{\"query_text\":\"${content_a}\",\"top_k\":5}")
echo "rag_response_a=${rag_response_a}"

python3 - <<'PY' "$rag_response_a" "$document_id_a"
import json, sys
data = json.loads(sys.argv[1])
items = data.get("items") or []
if not items:
    raise SystemExit("no_items_returned")
doc_id = sys.argv[2]
for item in items:
    if item.get("document_id") != doc_id:
        raise SystemExit("unexpected_document_id")
print("rag_search_ok")
PY

rag_response_b=$(curl -sS -X POST "${base_url}/v1/folders/${folder_b}/rag/search" \
  -H "Authorization: Bearer ${jwt_a}" \
  -H "Content-Type: application/json" \
  -d "{\"query_text\":\"${content_b}\",\"top_k\":5}")
echo "rag_response_b=${rag_response_b}"

python3 - <<'PY' "$rag_response_b" "$document_id_b"
import json, sys
data = json.loads(sys.argv[1])
items = data.get("items") or []
if not items:
    raise SystemExit("no_items_returned")
doc_id = sys.argv[2]
for item in items:
    if item.get("document_id") != doc_id:
        raise SystemExit("unexpected_document_id")
print("rag_search_ok")
PY

if [[ -n "${jwt_b}" ]]; then
  code=$(curl -sS -o /dev/null -w "%{http_code}" \
    -X POST "${base_url}/v1/folders/${folder_a}/rag/search" \
    -H "Authorization: Bearer ${jwt_b}" \
    -H "Content-Type: application/json" \
    -d "{\"query_text\":\"${content_a}\",\"top_k\":5}")
  echo "cross-user rag/search status=${code}"
  [[ "$code" == "404" ]] || { echo "expected 404 for cross-user"; exit 1; }
else
  echo "cross-user check skipped (no jwt_b)"
fi

echo "selftest_9_5_5_rag_por_pasta done"
