#!/usr/bin/env bash
set -euo pipefail

if ! command -v systemctl >/dev/null 2>&1 || ! command -v caddy >/dev/null 2>&1 || ! command -v ss >/dev/null 2>&1; then
  echo "Rode no HOST/VPS"
  exit 0
fi

systemctl status caddy --no-pager | sed -n '1,120p'
journalctl -u caddy -n 120 --no-pager
ss -lntp | grep -E ':(80|443)\b' || true
