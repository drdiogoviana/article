#!/usr/bin/env bash
set -euo pipefail

cd /opt/article-saas/infra/compose
docker compose up -d --build redis api
