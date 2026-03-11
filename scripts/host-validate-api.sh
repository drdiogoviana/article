#!/usr/bin/env bash
set -euo pipefail

if ! command -v docker >/dev/null 2>&1; then
  echo "Rode no HOST/VPS"
  exit 0
fi

docker run --rm \
  -v /opt/article-saas:/workspace \
  -w /workspace \
  python:3.12-slim \
  python -m py_compile \
    /workspace/api/app/main.py \
    /workspace/api/app/api/router.py \
    /workspace/api/app/api/routes/health.py \
    /workspace/api/app/api/routes/ping.py \
    /workspace/api/app/core/config.py \
    /workspace/api/app/core/logging.py

echo "OK: py_compile"
