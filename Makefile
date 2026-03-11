SHELL := /bin/bash
.DEFAULT_GOAL := help

COMPOSE_FILE := infra/compose/docker-compose.yml
ENV_FILE := infra/compose/.env
COMPOSE := docker compose -f $(COMPOSE_FILE) --env-file $(ENV_FILE)

.PHONY: help up down restart logs logs-all ps build-api fmt lint test smoke evidence-9.1.2 evidence-9-1-2 doctor

help: ## List commands
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z0-9_.-]+:.*##/ {printf "  %-12s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

up: ## Start services
	@$(COMPOSE) up -d

down: ## Stop services
	@$(COMPOSE) down

restart: ## Restart services
	@$(COMPOSE) down
	@$(COMPOSE) up -d

logs: ## Tail api logs
	@$(COMPOSE) logs -f api

logs-all: ## Tail all logs
	@$(COMPOSE) logs -f

ps: ## List containers
	@$(COMPOSE) ps

build-api: ## Build api image
	@$(COMPOSE) build api

fmt: ## Format python (black)
	@python -m black api

lint: ## Lint python (ruff)
	@python -m ruff check api

test: ## Run pytest
	@python -m pytest -q

smoke: ## Smoke test health and ping
	@set -euo pipefail; \
	env_file="$(ENV_FILE)"; \
	token=$$(grep -E '^APIARTICLE_AUTH_TOKEN=' "$$env_file" | head -n1 | cut -d= -f2-); \
	if [ -z "$$token" ]; then echo "APIARTICLE_AUTH_TOKEN missing in $$env_file"; exit 1; fi; \
	echo "GET /health"; \
	curl -fsS http://localhost:9001/health >/dev/null; \
	token_sha=$$(printf "%s" "$$token" | sha256sum | awk '{print $$1}'); \
	echo "GET /v1/ping (token len=$${#token} sha256=$$token_sha)"; \
	curl -fsS -H "Authorization: Bearer $$token" http://localhost:9001/v1/ping >/dev/null; \
	echo "smoke ok"

evidence-9.1.2: ## Generate evidence for week02 step 9.1.2
	@bash scripts/evidence_9_1_2.sh

evidence-9-1-2: ## Generate evidence for week02 step 9.1.2 (alias)
	@bash scripts/evidence_9_1_2.sh

doctor: ## Diagnose host prerequisites and api reachability
	@bash scripts/doctor_host.sh
