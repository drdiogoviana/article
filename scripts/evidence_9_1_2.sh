#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/_lib_api_port.sh"
load_api_local_port "${API_LOCAL_PORT:-}"


ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="$ROOT_DIR/infra/compose/.env"
COMPOSE_FILE="$ROOT_DIR/infra/compose/docker-compose.yml"
OUT_DIR="$ROOT_DIR/docs/evidence"

cd "$ROOT_DIR"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "ENV file not found: $ENV_FILE" >&2
  exit 1
fi

token=$(grep -E '^APIARTICLE_AUTH_TOKEN=' "$ENV_FILE" | head -n1 | cut -d= -f2-)
if [[ -z "$token" ]]; then
  echo "APIARTICLE_AUTH_TOKEN missing in $ENV_FILE" >&2
  exit 1
fi

TS=$(date -u +%Y%m%d-%H%M%S)
out_file="$OUT_DIR/9.1.2_week02_evidence_${TS}.md"

mkdir -p "$OUT_DIR"

host_fingerprint=$(APIARTICLE_AUTH_TOKEN="$token" python3 - <<'PY'
import hashlib
import os

token = os.environ.get("APIARTICLE_AUTH_TOKEN", "")
if not token:
    raise SystemExit("APIARTICLE_AUTH_TOKEN missing")

fingerprint = hashlib.sha256(token.encode()).hexdigest()
print(f"len={len(token)} sha256={fingerprint}")
PY
)

api_fingerprint=$(docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" exec -T api python3 - <<'PY'
import hashlib
import os

token = os.environ.get("APIARTICLE_AUTH_TOKEN", "")
if not token:
    raise SystemExit("APIARTICLE_AUTH_TOKEN missing")

fingerprint = hashlib.sha256(token.encode()).hexdigest()
print(f"len={len(token)} sha256={fingerprint}")
PY
)

{
  echo "# Evidence 9.1.2 - Week02"
  echo
  echo "## Host"
  echo "- host: $(hostname)"
  echo "- pwd: $(pwd)"
  echo "- date_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo
  echo "## Token fingerprint"
  echo "- host: $host_fingerprint"
  echo "- api: $api_fingerprint"
  echo
  echo "## HTTP"
  echo "\`\`\`"
  echo "\$ curl -sS -i http://127.0.0.1:${API_LOCAL_PORT:-9011}/health | head -n 12"
  curl -sS -i http://127.0.0.1:${API_LOCAL_PORT:-9011}/health | head -n 12
  echo
  echo "\$ curl -sS -i -H \"Authorization: Bearer ***\" http://127.0.0.1:${API_LOCAL_PORT:-9011}/v1/ping | head -n 12"
  curl -sS -i -H "Authorization: Bearer $token" http://127.0.0.1:${API_LOCAL_PORT:-9011}/v1/ping | head -n 12
  echo "\`\`\`"
} > "$out_file"

echo "OK: evidência salva em: $out_file"

tail -n 60 "$out_file"
