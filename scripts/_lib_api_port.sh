#!/usr/bin/env bash

load_api_local_port() {
  local current="${1:-${API_LOCAL_PORT:-}}"
  if [[ -n "$current" ]]; then
    export API_LOCAL_PORT="$current"
    return 0
  fi

  local script_dir root_dir env_file raw
  script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
  root_dir="$(cd -- "${script_dir}/.." && pwd)"
  env_file="${API_ENV_FILE:-${root_dir}/infra/compose/.env}"

  if [[ -f "$env_file" ]]; then
    raw="$(sed -n 's/^API_LOCAL_PORT=//p' "$env_file" | head -n1 | sed -e "s/^'//" -e "s/'$//" -e 's/^"//' -e 's/"$//')"
    if [[ -n "$raw" ]]; then
      export API_LOCAL_PORT="$raw"
      return 0
    fi
  fi

  export API_LOCAL_PORT="9011"
}
