# Dev setup (5 minutes)

## Pre-reqs
- Docker Engine + Docker Compose v2 (docker compose)

## Quick start
1) Copy env file
```bash
cp infra/compose/.env.example infra/compose/.env
```
2) Fill required vars in `infra/compose/.env` (see placeholders).
3) Start services
```bash
make up
```
4) Check status
```bash
make ps
```
5) Smoke tests (health + ping)
```bash
make smoke
```

## Makefile commands
- `make help`
- `make up` / `make down` / `make restart`
- `make logs` (api) / `make logs-all`
- `make ps`
- `make build-api`
- `make fmt` (black)
- `make lint` (ruff)
- `make test` (pytest)
- `make smoke` (GET /health + GET /v1/ping with token from infra/compose/.env)
- `make evidence-9.1.2` (generate week02 evidence 9.1.2)
- `make evidence-9-1-2` (generate week02 evidence 9.1.2, alias)
- `make doctor` (host diagnostics for prerequisites and API reachability)

## Security notes
- Never commit secrets or real tokens/keys.
- Keep `infra/compose/.env` local only.
