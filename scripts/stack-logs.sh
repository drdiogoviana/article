#!/usr/bin/env bash
set -euo pipefail

cd /opt/article-saas/infra/compose
docker compose logs -f --tail=200 api redis
