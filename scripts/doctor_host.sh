#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/_lib_api_port.sh"
load_api_local_port "${API_LOCAL_PORT:-}"


ok=1

note() {
  printf '%s\n' "$*"
}

check_cmd() {
  local name="$1"
  local cmd="$2"
  local version_cmd="$3"

  if ! command -v "$cmd" >/dev/null 2>&1; then
    note "missing: $name"
    ok=0
    return
  fi

  if [[ -n "$version_cmd" ]]; then
    if ! eval "$version_cmd" >/dev/null 2>&1; then
      note "unable to get version for: $name"
      ok=0
    fi
  fi
}

check_cmd "make" "make" "make --version"
check_cmd "docker" "docker" "docker --version"
check_cmd "docker compose" "docker" "docker compose version"
check_cmd "python3" "python3" "python3 --version"
check_cmd "curl" "curl" "curl --version"
check_cmd "sha256sum" "sha256sum" "sha256sum --version"
check_cmd "ss" "ss" "ss -V"

if [[ ! -d "/opt/article-saas" ]]; then
  note "missing: /opt/article-saas (expected repo path on host)"
  ok=0
fi

if ! ss -lntp | grep -qE "127\\.0\\.0\\.1:${API_LOCAL_PORT:-9011}\\b"; then
  note "port ${API_LOCAL_PORT:-9011} not listening on 127.0.0.1"
  ok=0
fi

if ! curl -sS http://127.0.0.1:${API_LOCAL_PORT:-9011}/health >/dev/null; then
  note "health check failed: http://127.0.0.1:${API_LOCAL_PORT:-9011}/health"
  ok=0
fi

if ! docker ps --format '{{.Names}}' | grep -q '^article_saas_api$'; then
  note "container missing: article_saas_api"
  ok=0
fi

if ! docker ps --format '{{.Names}}' | grep -q '^article_saas_codex$'; then
  note "container missing: article_saas_codex"
  ok=0
fi

if [[ "$ok" -eq 1 ]]; then
  note "OK: host diagnostics passed"
  exit 0
fi

note "FAIL: host diagnostics found issues"
exit 1
