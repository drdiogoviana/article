#!/usr/bin/env bash
set -Eeuo pipefail

ts=$(date +%Y%m%d_%H%M%S)
run_dir="docs/semana03/ops_logs/run_${ts}"
mkdir -p "$run_dir"

redact_file() {
  local target="$1"
  if [[ -f "$target" ]]; then
    sed -E \
      -e 's/(Authorization: Bearer )[[:alnum:]._-]+/\1[REDACTED]/g' \
      -e 's/(Authorization": "Bearer )[^\"]+"/\1[REDACTED]"/g' \
      "$target" > "${target}.redacted"
    mv "${target}.redacted" "$target"
  fi
}

run_cmd() {
  local outfile="$run_dir/$1"
  shift
  set +e
  "$@" > "$outfile" 2>&1
  local status=$?
  set -e
  echo "exit_code=${status}" >> "$outfile"
  redact_file "$outfile"
}

{
  echo "timestamp=${ts}"
  echo "host=$(hostname)"
  echo "pwd=$(pwd)"
} > "$run_dir/00_meta.txt"

run_cmd "01_git_last_commit.txt" git show -1 --oneline
run_cmd "02_git_status.txt" git status -sb
run_cmd "03_docker_ps.txt" docker ps --filter "name=article_saas" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
run_cmd "04_compose_ps.txt" docker compose -f infra/compose/docker-compose.yml ps

api_container=$(docker ps --filter "name=article_saas_api" --format "{{.Names}}" | head -n1)
if [[ -n "$api_container" ]]; then
  run_cmd "05_api_logs_tail.txt" docker logs --tail 200 "$api_container"
else
  echo "api container not found" > "$run_dir/05_api_logs_tail.txt"
fi

run_cmd "06_pytest.txt" pytest -q
run_cmd "07_selftest_9_4_1.txt" bash scripts/selftest_9_4_1_crud.sh

ls -1 "$run_dir" > "$run_dir/08_manifest.txt"

manifest_root="docs/semana03/ops_logs/_manifest_${ts}.txt"
{
  echo "run_dir=${run_dir}"
  echo "files:"
  cat "$run_dir/08_manifest.txt"
} > "$manifest_root"

redact_file "$manifest_root"

printf "ops logs collected at %s\n" "$run_dir"
