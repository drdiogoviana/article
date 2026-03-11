#!/usr/bin/env bash
set -Eeuo pipefail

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
anon_key="$(get_env SUPABASE_ANON_KEY)"
issuer="$(get_env SUPABASE_JWT_ISSUER)"

if [[ -z "$supabase_url" ]]; then
  echo "missing SUPABASE_URL"
  exit 1
fi
if [[ -z "$anon_key" ]]; then
  echo "missing SUPABASE_ANON_KEY (needed for password grant)"
  exit 1
fi
if [[ -z "$issuer" ]]; then
  issuer="${supabase_url%/}/auth/v1"
fi

read -r -p "Email: " email
read -r -s -p "Senha: " password
echo

resp=$(curl -sS -X POST "${issuer%/}/token?grant_type=password" \
  -H "apikey: ${anon_key}" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"${email}\",\"password\":\"${password}\"}")

token=$(python3 - <<'PY' "$resp"
import json, sys
try:
    data = json.loads(sys.argv[1])
except Exception:
    print("")
    raise
print(data.get("access_token",""))
PY
)

if [[ -z "$token" ]]; then
  echo "failed to get access_token"
  echo "$resp"
  exit 1
fi

echo "$token"
