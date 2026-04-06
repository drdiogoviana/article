#!/usr/bin/env bash
set -Eeuo pipefail

cd /opt/article-saas

ts="$(date +%Y%m%d_%H%M%S)"
log_dir="docs/semana09/exec_logs"
backup_dir="docs/semana09/backups"
mkdir -p "$log_dir" "$backup_dir"
log_file="$log_dir/9_7_1_backup_restore_smoke_${ts}.log"

exec > >(tee -a "$log_file") 2>&1

echo "backup_restore_smoke_9_7_1 start ts=${ts}"
pg_image="postgres:17-alpine"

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

db_url="$(get_env DATABASE_URL)"
if [[ -z "$db_url" ]]; then
  echo "DATABASE_URL ausente"
  exit 1
fi

schema_dump="$backup_dir/jobs_schema_${ts}.sql"
data_dump="$backup_dir/jobs_data_${ts}.sql"
schema_restore="$backup_dir/jobs_schema_restore_${ts}.sql"

echo "[1/5] Dump schema public.jobs"
docker run --rm -e DATABASE_URL="$db_url" "$pg_image" sh -lc \
  'pg_dump "$DATABASE_URL" --schema-only --table=public.jobs --no-owner --no-privileges' > "$schema_dump"

echo "[2/5] Dump data public.jobs"
docker run --rm -e DATABASE_URL="$db_url" "$pg_image" sh -lc \
  'pg_dump "$DATABASE_URL" --data-only --table=public.jobs --inserts --column-inserts --no-owner --no-privileges' > "$data_dump"

schema_bytes=$(wc -c < "$schema_dump" | tr -d ' ')
data_bytes=$(wc -c < "$data_dump" | tr -d ' ')

echo "schema_dump=${schema_dump} bytes=${schema_bytes}"
echo "data_dump=${data_dump} bytes=${data_bytes}"

if [[ "$schema_bytes" -le 0 ]]; then
  echo "schema dump vazio"
  exit 1
fi

cat > "$schema_restore" <<'SQL'
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE TABLE IF NOT EXISTS public.jobs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL,
  folder_id uuid,
  type text NOT NULL,
  payload jsonb NOT NULL DEFAULT '{}'::jsonb,
  status text NOT NULL DEFAULT 'queued',
  error text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT jobs_status_check CHECK (status IN ('queued','running','done','failed'))
);
CREATE INDEX IF NOT EXISTS idx_jobs_user_folder_status ON public.jobs (user_id, folder_id, status);
SQL

pg_name="article_backup_smoke_pg_${ts}"

echo "[3/5] Subir Postgres temporario"
docker rm -f "$pg_name" >/dev/null 2>&1 || true
docker run -d --rm --name "$pg_name" -e POSTGRES_PASSWORD=postgres "$pg_image" >/dev/null

cleanup() {
  docker rm -f "$pg_name" >/dev/null 2>&1 || true
}
trap cleanup EXIT

echo "[4/5] Aguardar readiness"
for _ in $(seq 1 40); do
  if docker exec "$pg_name" pg_isready -U postgres >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

docker exec "$pg_name" pg_isready -U postgres >/dev/null

echo "[5/5] Restore smoke (schema + data)"
docker exec -i "$pg_name" psql -v ON_ERROR_STOP=1 -U postgres -d postgres < "$schema_restore"
docker exec -i "$pg_name" psql -v ON_ERROR_STOP=1 -U postgres -d postgres < "$data_dump"

restored_count=$(docker exec "$pg_name" psql -U postgres -d postgres -Atc 'select count(*) from public.jobs;')

echo "restored_jobs_count=${restored_count}"
echo "backup_restore_smoke_9_7_1 end ts=${ts}"
