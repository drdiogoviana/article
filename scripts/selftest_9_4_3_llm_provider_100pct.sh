#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/_lib_api_port.sh"
load_api_local_port "${API_LOCAL_PORT:-}"


base_url="${BASE_URL:-http://127.0.0.1:${API_LOCAL_PORT:-9011}}"
ts="$(date +%Y%m%d_%H%M%S)"
log_dir="docs/semana09/exec_logs"
log_file="${log_dir}/9_4_3_llm_provider_100pct_${ts}.log"

mkdir -p "$log_dir" docs/semana09
exec > >(tee -a "$log_file") 2>&1

echo "selftest_9_4_3_llm_provider_100pct start ts=${ts}"

get_token() {
  if [[ -n "${1:-}" ]]; then
    printf "%s" "${1}"
    return 0
  fi
  python3 scripts/get_supabase_token.py
}

token_a_raw="$(get_token "${JWT_A:-}")"
token_b_raw="$(get_token "${JWT_B:-}")"

extract_jwt() {
  python3 - <<'PY' "$1"
import re, sys
raw = sys.argv[1] if len(sys.argv) > 1 else ""
raw = "".join(raw.split())
match = re.search(r"[A-Za-z0-9_+=/-]+\.[A-Za-z0-9_+=/-]+\.[A-Za-z0-9_+=/-]+", raw)
print(match.group(0) if match else "")
PY
}

token_a="$(extract_jwt "$token_a_raw")"
token_b="$(extract_jwt "$token_b_raw")"

if [[ -z "$token_a" || -z "$token_b" ]]; then
  echo "missing JWTs"
  exit 1
fi

token_a_len="${#token_a}"
token_b_len="${#token_b}"
token_a_sha="$(python3 - <<'PY' "$token_a"
import hashlib, sys
print(hashlib.sha256(sys.argv[1].encode("utf-8")).hexdigest())
PY
)"
token_b_sha="$(python3 - <<'PY' "$token_b"
import hashlib, sys
print(hashlib.sha256(sys.argv[1].encode("utf-8")).hexdigest())
PY
)"

echo "jwt_a_len=${token_a_len} jwt_a_sha256=${token_a_sha}"
echo "jwt_b_len=${token_b_len} jwt_b_sha256=${token_b_sha}"

python3 - <<'PY' "$token_a"
import re, sys, base64, json
token = sys.argv[1]
dot_count = token.count(".")
has_ws = bool(re.search(r"\s", token))
parts = token.split(".")
lengths = [len(p) for p in parts]
invalid_chars = sorted({ch for ch in parts[0] if not re.match(r"[A-Za-z0-9_+=/-]", ch)})
print(f"jwt_a_dot_count={dot_count}")
print(f"jwt_a_has_whitespace={'true' if has_ws else 'false'}")
print(f"jwt_a_part_lengths={lengths}")
print(f"jwt_a_header_invalid_chars={''.join(invalid_chars)}")
try:
    if len(parts) >= 2:
        padded = parts[0] + "=" * (-len(parts[0]) % 4)
        header = json.loads(base64.urlsafe_b64decode(padded.encode()).decode())
        print(f"jwt_a_header_ok=true")
        print(f"jwt_a_header_alg={header.get('alg','')}")
    else:
        print("jwt_a_header_ok=false")
except Exception:
    print("jwt_a_header_ok=false")
PY

if [[ ! "$token_a" =~ ^[A-Za-z0-9_+=/-]+\.[A-Za-z0-9_+=/-]+\.[A-Za-z0-9_+=/-]+$ ]]; then
  echo "jwt_a_invalid_format"
  exit 1
fi

if [[ ! "$token_b" =~ ^[A-Za-z0-9_+=/-]+\.[A-Za-z0-9_+=/-]+\.[A-Za-z0-9_+=/-]+$ ]]; then
  echo "jwt_b_invalid_format"
  exit 1
fi

python3 - <<'PY' "$token_a"
import json, sys
from jose import jwt

token = sys.argv[1]
try:
    header = jwt.get_unverified_header(token)
    claims = jwt.get_unverified_claims(token)
except Exception:
    print("jwt_a_header_parse_failed=true")
    raise SystemExit(0)

print(f"jwt_a_alg={header.get('alg','')}")
print(f"jwt_a_kid={header.get('kid','')}")
print(f"jwt_a_iss={claims.get('iss','')}")
print(f"jwt_a_aud={claims.get('aud','')}")
PY

echo "embeddings"
tmp="$(mktemp)"
code="$(curl -sS -o "$tmp" -w "%{http_code}" \
  -X POST "${base_url}/v1/embeddings" \
  -H "Authorization: Bearer ${token_a}" \
  -H "Content-Type: application/json" \
  -d '{"texts":["hello","world"]}')"
echo "embeddings status=${code}"
if [[ "$code" != "200" ]]; then
  cat "$tmp"
  rm -f "$tmp"
  exit 1
fi
python3 - <<'PY' "$tmp"
import json, sys

data = json.load(open(sys.argv[1]))
dim = data.get("dim")
vectors = data.get("vectors") or []
assert isinstance(dim, int) and dim > 0, data
assert len(vectors) == 2, data
assert all(isinstance(vec, list) and len(vec) == dim for vec in vectors), data
PY
rm -f "$tmp"

echo "assistant"
tmp="$(mktemp)"
code="$(curl -sS -o "$tmp" -w "%{http_code}" \
  -X POST "${base_url}/v1/folders" \
  -H "Authorization: Bearer ${token_a}" \
  -H "Content-Type: application/json" \
  -d '{"name":"Folder LLM"}')"
echo "create folder status=${code}"
if [[ "$code" != "201" ]]; then
  cat "$tmp"
  rm -f "$tmp"
  exit 1
fi
folder_id="$(python3 - <<'PY' "$tmp"
import json, sys
print(json.load(open(sys.argv[1])).get("id",""))
PY
)"
rm -f "$tmp"
if [[ -z "$folder_id" ]]; then
  echo "missing folder_id"
  exit 1
fi

tmp="$(mktemp)"
code="$(curl -sS -o "$tmp" -w "%{http_code}" \
  -X POST "${base_url}/v1/folders/${folder_id}/conversations" \
  -H "Authorization: Bearer ${token_a}" \
  -H "Content-Type: application/json" \
  -d '{"title":"Chat LLM"}')"
echo "create conversation status=${code}"
if [[ "$code" != "201" ]]; then
  cat "$tmp"
  rm -f "$tmp"
  exit 1
fi
conversation_id="$(python3 - <<'PY' "$tmp"
import json, sys
print(json.load(open(sys.argv[1])).get("id",""))
PY
)"
rm -f "$tmp"
if [[ -z "$conversation_id" ]]; then
  echo "missing conversation_id"
  exit 1
fi

code="$(curl -sS -o /dev/null -w "%{http_code}" \
  -X POST "${base_url}/v1/conversations/${conversation_id}/messages" \
  -H "Authorization: Bearer ${token_a}" \
  -H "Content-Type: application/json" \
  -d '{"role":"user","content":"hello"}')"
echo "create user message status=${code}"
[[ "$code" == "201" ]] || { echo "failed to create user message"; exit 1; }

tmp="$(mktemp)"
code="$(curl -sS -o "$tmp" -w "%{http_code}" \
  -X POST "${base_url}/v1/conversations/${conversation_id}/assistant" \
  -H "Authorization: Bearer ${token_a}")"
echo "assistant reply status=${code}"
if [[ "$code" != "201" ]]; then
  cat "$tmp"
  rm -f "$tmp"
  exit 1
fi
python3 - <<'PY' "$tmp"
import json, sys

data = json.load(open(sys.argv[1]))
assert data.get("role") == "assistant", data
content = (data.get("content") or "").strip()
assert content, data
PY
rm -f "$tmp"

code="$(curl -sS -o /dev/null -w "%{http_code}" \
  -X POST "${base_url}/v1/conversations/${conversation_id}/assistant" \
  -H "Authorization: Bearer ${token_b}")"
echo "assistant cross-user status=${code}"
[[ "$code" == "404" ]] || { echo "expected 404 for cross-user assistant"; exit 1; }

echo "assistant stream"
stream_tmp="$(mktemp)"
code="$(curl -sS -N -o "$stream_tmp" -w "%{http_code}" \
  -X POST "${base_url}/v1/conversations/${conversation_id}/assistant/stream" \
  -H "Authorization: Bearer ${token_a}")"
echo "assistant stream status=${code}"
if [[ "$code" != "200" ]]; then
  cat "$stream_tmp"
  rm -f "$stream_tmp"
  exit 1
fi
python3 - <<'PY' "$stream_tmp"
import json, sys

lines = open(sys.argv[1], "r", encoding="utf-8", errors="replace").read().splitlines()
current_event = None
had_delta = False
payload = None
for line in lines:
    if line.startswith("event:"):
        current_event = line.split(":", 1)[1].strip()
        continue
    if line.startswith("data:"):
        data = line.split(":", 1)[1].strip()
        if current_event == "delta":
            had_delta = True
        if current_event == "done":
            payload = data

assert had_delta, "missing delta events"
assert payload, "missing done payload"
parsed = json.loads(payload)
assert parsed.get("message_id"), parsed
content = (parsed.get("content") or "").strip()
assert content, parsed
assert parsed.get("finish_reason") == "stop", parsed
PY
rm -f "$stream_tmp"

code="$(curl -sS -o /dev/null -w "%{http_code}" \
  -X POST "${base_url}/v1/conversations/${conversation_id}/assistant/stream" \
  -H "Authorization: Bearer ${token_b}")"
echo "assistant stream cross-user status=${code}"
[[ "$code" == "404" ]] || { echo "expected 404 for cross-user assistant/stream"; exit 1; }

echo "PASS"
