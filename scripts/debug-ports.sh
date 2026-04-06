#!/usr/bin/env bash
set -euo pipefail

if ! command -v docker >/dev/null 2>&1 || ! command -v ss >/dev/null 2>&1; then
  echo "Rode no HOST/VPS"
  exit 0
fi

docker ps --format "table {{.Names}}\t{{.Ports}}\t{{.Image}}" | sed -n '1,200p'

echo

ss -lntp | grep -E '(:8000|:9011)\b' || true
