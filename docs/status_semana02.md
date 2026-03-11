# Status Semana 02 — Auditoria Tecnica (Article-SaaS)

## Mapa do que existe

### Estrutura do repo (pastas principais)
- `api/` (FastAPI backend)
- `worker/` (worker, ainda sem rotas expostas)
- `infra/compose/` (docker-compose para dev)
- `infra/caddy/` (configs de proxy)
- `docs/` (arquitetura, SQL, evidencias, progresso)
- `scripts/` (scripts utilitarios)

Evidencia:
```bash
find /workspace -maxdepth 2 -type d | sed 's#/workspace#.#' | sort
```
Saida (trecho):
```
.
./api
./docs
./infra
./infra/compose
./scripts
./worker
```

### Servicos do compose (nomes, portas, health)
- `codex` (container de desenvolvimento local; sem portas externas)
- `redis` (healthcheck via `redis-cli ping`)
- `api` (porta `127.0.0.1:9001:8000`; healthcheck em `/health`)

Evidencia:
```bash
sed -n '1,200p' /workspace/infra/compose/docker-compose.yml
```
Saida (trecho relevante):
```
  codex:
    container_name: article_saas_codex
  redis:
    container_name: article_saas_redis
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
  api:
    container_name: article_saas_api
    ports:
      - "127.0.0.1:9001:8000"
    healthcheck:
      test: ["CMD", "curl", "-fsS", "http://localhost:8000/health"]
```

Observacao operacional (neste ambiente de auditoria):
```bash
docker compose -f /workspace/infra/compose/docker-compose.yml ps
```
Saida:
```
/bin/bash: line 1: docker: command not found
```

### Rotas FastAPI existentes (arquivos e prefixos)
- Router principal: `api/app/api/router.py` (inclui `/health` e `/v1/*`)
- Rotas:
  - `api/app/api/routes/health.py` -> `/health`
  - `api/app/api/v1/auth_routes.py` -> `/v1/me`, `/v1/ping`
  - `api/app/api/routes/ping.py` existe mas nao esta registrado no router (nao exposto)

Evidencia:
```bash
grep -RIn "APIRouter|include_router" /workspace/api
```
Saida (trecho):
```
/api/app/api/router.py:8:api_router.include_router(health.router)
/api/app/api/router.py:9:api_router.include_router(auth_routes.router, prefix="/v1")
```

Evidencia (rotas):
```bash
grep -RIn -E "@router\.(get|post|put|patch|delete)" /workspace/api/app
```
Saida:
```
/api/app/api/v1/auth_routes.py:18:@router.get("/me")
/api/app/api/v1/auth_routes.py:23:@router.get("/ping")
/api/app/api/routes/health.py:6:@router.get("/health")
/api/app/api/routes/ping.py:9:@router.get("/ping")
```

### Auth/JWT (validacao de token, config)
- Validacao JWT: `api/app/core/auth.py` (JWKS + cache; verifica `iss`, `aud`, `kid`)
- Config: `api/app/core/config.py` (SUPABASE_* e APIARTICLE_AUTH_TOKEN)
- Rotas protegidas: `api/app/api/v1/auth_routes.py` (`/v1/me` usa `require_auth`)

Evidencia:
```bash
sed -n '1,200p' /workspace/api/app/core/auth.py
```
Saida (trecho):
```
def require_auth(creds: HTTPAuthorizationCredentials = Depends(bearer)) -> Dict[str, Any]:
    if creds is None or not creds.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")
    return verify_supabase_jwt(creds.credentials)
```

Evidencia:
```bash
sed -n '1,120p' /workspace/api/app/api/v1/auth_routes.py
```
Saida (trecho):
```
@router.get("/me")
def me(claims: dict = Depends(require_auth)) -> dict:
    return {"sub": claims.get("sub"), "email": claims.get("email")}
```

### Migracoes/SQL e politicas RLS
- SQL base: `docs/sql/001_init_schema_rls.sql`
- Roteiro de aplicacao: `docs/sql/supabase_apply_steps.md`
- Roteiro de testes manuais RLS: `docs/sql/rls_manual_tests.md`

Tabelas listadas no SQL: `folders`, `conversations`, `messages`, `uploads`, `documents`, `chunks`, `jobs`

Evidencia:
```bash
sed -n '1,240p' /workspace/docs/sql/001_init_schema_rls.sql
```
Saida (trecho):
```
create table if not exists public.folders (
...
create table if not exists public.conversations (
...
create table if not exists public.messages (
...
create table if not exists public.uploads (
...
create table if not exists public.documents (
...
create table if not exists public.chunks (
...
create table if not exists public.jobs (
...
alter table public.folders enable row level security;
alter table public.conversations enable row level security;
...
create policy folders_select_own on public.folders
for select using (user_id = auth.uid());
```

Evidencia (roteiro de testes RLS A/B):
```bash
sed -n '1,200p' /workspace/docs/sql/rls_manual_tests.md
```

### Observabilidade e rate limit (middleware/logs/request_id)
- Logging basico configurado em `api/app/core/logging.py` (sem request_id)
- Nenhum middleware de rate limit encontrado

Evidencia:
```bash
grep -RIn "rate limit|ratelimit|request_id|request-id|middleware" /workspace/api
```
Saida:
```
(sem matches)
```

### CRUD e ownership (multi-tenant)
- Nao ha endpoints CRUD de folders/conversations/messages/etc no backend

Evidencia:
```bash
grep -RIn -E "@router\.(get|post|put|patch|delete)" /workspace/api/app
```
Saida:
```
/api/app/api/v1/auth_routes.py:18:@router.get("/me")
/api/app/api/v1/auth_routes.py:23:@router.get("/ping")
/api/app/api/routes/health.py:6:@router.get("/health")
/api/app/api/routes/ping.py:9:@router.get("/ping")
```

## Andamento da Semana 02 (status real)

### 9.1.2 — Setup repo/padroes/ambientes
- Status: PARCIAL (evidencias de DEV e scripts; sem comprovacao de stage/prod)
- Evidencias existentes no repo:
  - `docs/progress_9.1.2_setup_repo_70pct.md`
  - evidencias salvas em `docs/evidence/`

Evidencia:
```bash
ls -la /workspace/docs/evidence
```
Saida (trecho):
```
9.1.2_week02_evidence_20260114-004048.md
9.1.2_week02_evidence_20260114-012147.md
9.1.2_week02_evidence_20260114-012741.md
...
```

### 9.2.1 — Auth/JWT (backend)
- Status: PARCIAL (validacao JWT implementada; testes limitados)
- Testes automatizados existentes: `api/tests/test_ping.py` (somente /v1/ping)
- Rotas protegidas: `/v1/me` com `require_auth`

Evidencia:
```bash
sed -n '1,200p' /workspace/api/tests/test_ping.py
```

### 9.2.3 — RLS/policies (DB)
- Status: PARCIAL (SQL + roteiro de testes existem; nao ha evidencia de aplicacao real no Supabase)
- Scripts e roteiros: `docs/sql/001_init_schema_rls.sql`, `docs/sql/supabase_apply_steps.md`, `docs/sql/rls_manual_tests.md`

### 9.2.4 — Rate limit/logs
- Status: NAO INICIADO (nao ha middleware de rate limit ou request_id)
- Logging atual: basicConfig sem correlacao de request

### 9.4.1 — CRUD com ownership
- Status: NAO INICIADO (nao ha endpoints CRUD para entidades multi-tenant)

## Proxima tarefa a atacar agora (prioridade)

**Escolha recomendada: 9.2.3 — RLS/policies (aplicacao e validacao real no Supabase)**

Justificativa (dependencias e risco):
- RLS e o mecanismo principal de isolamento multi-tenant; sem ele, CRUD (9.4.1) e qualquer acesso via API/DB ficam inseguros.
- Ja existe SQL e roteiro de teste, mas nao ha evidencia de aplicacao efetiva nem validacao no ambiente real.

Proximo passo (max 5 bullets):
- Aplicar `docs/sql/001_init_schema_rls.sql` no Supabase (SQL Editor) conforme `docs/sql/supabase_apply_steps.md`.
- Executar o roteiro `docs/sql/rls_manual_tests.md` com usuarios A/B e registrar resultados.
- Capturar evidencias (comandos + outputs) e salvar em `docs/evidence/`.
- Validar que RLS esta habilitado (`pg_class.relrowsecurity`) para as tabelas alvo.
- Bloquear qualquer CRUD futuro ate RLS validado (gate de seguranca).

## Comandos executados (auditoria local) + outputs

```bash
ls -la /workspace
```
Saida (trecho):
```
Makefile
api
docs
infra
scripts
worker
```

```bash
find /workspace -maxdepth 2 -type d | sed 's#/workspace#.#' | sort
```
Saida (trecho):
```
.
./api
./docs
./infra
./infra/compose
./scripts
./worker
```

```bash
sed -n '1,200p' /workspace/infra/compose/docker-compose.yml
```
Saida (trecho):
```
services:
  codex:
  redis:
  api:
```

```bash
grep -RIn "APIRouter|include_router" /workspace/api
```
Saida (trecho):
```
/api/app/api/router.py:8:api_router.include_router(health.router)
/api/app/api/router.py:9:api_router.include_router(auth_routes.router, prefix="/v1")
```

```bash
grep -RIn -E "@router\.(get|post|put|patch|delete)" /workspace/api/app
```
Saida:
```
/api/app/api/v1/auth_routes.py:18:@router.get("/me")
/api/app/api/v1/auth_routes.py:23:@router.get("/ping")
/api/app/api/routes/health.py:6:@router.get("/health")
/api/app/api/routes/ping.py:9:@router.get("/ping")
```

```bash
sed -n '1,200p' /workspace/api/app/core/auth.py
```
Saida (trecho):
```
def require_auth(...):
    ...
    return verify_supabase_jwt(creds.credentials)
```

```bash
sed -n '1,120p' /workspace/docs/sql/001_init_schema_rls.sql
```
Saida (trecho):
```
create table if not exists public.folders (
...
alter table public.folders enable row level security;
...
create policy folders_select_own on public.folders
```

```bash
grep -RIn "rate limit|ratelimit|request_id|request-id|middleware" /workspace/api
```
Saida:
```
(sem matches)
```

```bash
ls -la /workspace/docs/evidence
```
Saida (trecho):
```
9.1.2_week02_evidence_20260114-004048.md
9.1.2_week02_evidence_20260114-012147.md
...
```

```bash
docker compose -f /workspace/infra/compose/docker-compose.yml ps
```
Saida:
```
/bin/bash: line 1: docker: command not found
```

```bash
curl -sS -i http://127.0.0.1:9001/health | head -n 12
```
Saida:
```
curl: (7) Failed to connect to 127.0.0.1 port 9001 after 0 ms: Couldn't connect to server
```
