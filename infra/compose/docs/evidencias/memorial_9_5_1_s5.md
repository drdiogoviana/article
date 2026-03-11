# Memorial Descritivo — 9.5.1 (Semana 05 — 50%) — Fila + retries + rastreio de jobs + status (MVP)

- Data de consolidação: 2026-01-26
- Repositório backend/infra: `/opt/article-saas`
- Frontend (Lovable): `/opt/article-canvas` (**somente leitura neste repositório**; mudanças foram feitas pelo Lovable fora deste repo)

## 1) Objetivo e escopo (50% Semana 05)

Entregar um MVP de **jobs assíncronos** com:

- **Fila em Redis** + **worker** funcional executando jobs.
- **Enqueue** e **status** via API (JWT obrigatório) com **ownership por usuário**.
- **Retries básicos** (ex.: `max_attempts=3`).
- **Persistência durável** do status/histórico em **Supabase/Postgres** (tabela `public.jobs`), mantendo Redis apenas como fila.
- **Observabilidade mínima**: logs com `request_id` (API) e `job_id`/`attempt` (API/worker), sem vazamento de payload/segredos.
- **Evidência reprodutível**: selftest com logs em `docs/semana05/exec_logs`.

Escopo explicitamente fora do MVP (Semana 06): DLQ formal, backoff avançado, retenção/limpeza automatizada, tuning operacional e alertas completos.

## 2) Referência no cronograma

Conforme registrado nos logs de confirmação:

- `docs/inputs/00-cronograma.csv` **linha 23**: item `9.5.1` Semana 05 (50% semana / 50% acumulado)
- `docs/inputs/00-cronograma.csv` **linha 24**: item `9.5.1` Semana 06 (50% semana / 100% acumulado)

## 3) Arquitetura entregue (MVP)

### Componentes

- **API (FastAPI)**:
  - `POST /v1/jobs` cria job e enfileira no Redis.
  - `GET /v1/jobs/{job_id}` retorna status com enforcement de ownership (cross-user => `404`).
- **Redis**:
  - Atua como **fila** (`jobs:queue`) para desacoplar request e processamento.
- **Worker**:
  - Consome Redis e executa jobs (ex.: `fail_once`, `document_ingest`), atualizando status no Postgres.
- **Supabase/Postgres**:
  - Atua como fonte **durável** de status/histórico do job (`public.jobs`).

### Status: API vs. Banco

- Banco (`public.jobs.status`) segue a constraint observada: `queued | running | done | failed`.
- API mantém contrato externo: `queued | processing | done | failed`, mapeando `running -> processing`.

## 4) Contrato mínimo de API (MVP)

- `POST /v1/jobs` (JWT obrigatório)
  - body mínimo: `{ "type": "<job_type>", "payload": { ... } }`
  - resposta: `202` com `{ "job_id": "<uuid>", "status": "queued", ... }`
- `GET /v1/jobs/{job_id}` (JWT obrigatório)
  - resposta: `200` com status e metadados
  - ownership: `404` quando `job_id` não pertence ao usuário autenticado

## 5) Implementação no backend/infra (arquivos)

### Principais arquivos criados/alterados (registrados nos logs)

- Jobs (MVP inicial):
  - Criados: `api/app/core/jobs_store.py`, `api/app/schemas/jobs.py`, `api/app/services/jobs.py`, `api/app/api/v1/jobs.py`, `api/app/worker/jobs_worker.py`
  - Alterados: `api/app/core/config.py`, `api/app/api/router.py`, `infra/compose/docker-compose.yml`, `infra/compose/.env.example`, `.env.example`
- Persistência durável em Postgres/Supabase (mantendo Redis como fila):
  - Criados: `api/app/repositories/jobs_postgres.py`, `api/app/repositories/jobs_store.py`
  - Alterados: `api/app/services/jobs.py`, `api/app/worker/jobs_worker.py`
- Selftest e evidência:
  - `scripts/selftest_9_5_1_jobs.sh`
  - `docs/evidencias/9.5.1_jobs_50pct.md`

## 6) Validações executadas (selftests) e resultados

### Selftest do backend (jobs)

Script:
- `scripts/selftest_9_5_1_jobs.sh`

Comandos (conforme logs):
- `docker compose -f infra/compose/docker-compose.yml up -d --build`
- `bash scripts/selftest_9_5_1_jobs.sh`

Checagens cobertas no selftest:
- `/health` retorna `200`
- `POST /v1/jobs` retorna `202` e `job_id`
- `GET /v1/jobs/{job_id}` faz polling até status terminal (`done` esperado)
- **Cross-user**: status do job em outro usuário retorna `404`

Logs de execução (ver seção “Lista de logs”):
- PASS: `docs/semana05/exec_logs/9_5_1_jobs_20260126_163920.log`
- PASS: `docs/semana05/exec_logs/9_5_1_jobs_20260126_182726.log`
- PASS: `docs/semana05/exec_logs/9_5_1_jobs_20260126_182906.log`
- Falhas transitórias:
  - `docs/semana05/exec_logs/9_5_1_jobs_20260126_163844.log` (API ainda inicializando; connection reset)
  - `docs/semana05/exec_logs/9_5_1_jobs_20260126_182315.log` (API ainda inicializando; connection reset)
  - `docs/semana05/exec_logs/9_5_1_jobs_20260126_182337.log` (job ficou `queued`; provável crash do worker durante mudança de persistência)

## 7) Incidentes/ajustes relevantes (com root cause e correção)

### A) Falha por constraint no Postgres (`jobs_status_check`)

- Sintoma (E19): worker crash com `psycopg.errors.CheckViolation` ao gravar status.
- Root cause: o banco aceitava `queued|running|done|failed`, mas o worker gravava `processing`.
- Correção:
  - Worker passou a gravar `running` no DB.
  - API passou a mapear `running -> processing` na resposta para manter o contrato do frontend.
  - Ajuste para limpar `error` (setar `NULL`) quando o job finaliza com sucesso.

### B) Falhas transitórias de startup

- Sintoma (E9): `curl: (56) Recv failure: Connection reset by peer`.
- Interpretação: API ainda inicializando no momento do selftest.
- Ação: reexecução do selftest após alguns segundos (E10), com PASS.

## 8) Integração com o front (Lovable) — observação de escopo

Nesta etapa, o repositório do front (`/opt/article-canvas`) foi **somente lido** para diagnóstico (E13).

Com base nas verificações e prompts, o Lovable implementou no front (fora deste repo):
- Card de diagnóstico de jobs (`/app/diagnostics`) para `POST /v1/jobs` + polling `GET /v1/jobs/{job_id}`.
- Pipeline de upload para **Supabase Storage** (bucket `uploads`) + inserts em `public.uploads`/`public.documents`.
- Enfileiramento de `document_ingest` via backend e polling do status do job.

Evidências externas (fornecidas pelo usuário) indicam:
- Objetos criados no bucket `uploads` com `owner=user_id`.
- Linhas em `public.uploads` e `public.documents` com status `ready`.
- Linhas em `public.jobs` com status `done` (durável) após `document_ingest`/`fail_once`.

## 9) Evidências e artefatos produzidos nesta etapa

- Evidência principal: `docs/evidencias/9.5.1_jobs_50pct.md`
- Selftest: `scripts/selftest_9_5_1_jobs.sh`
- Logs do selftest (execução): `docs/semana05/exec_logs/*.log`
- Logs de rastreabilidade (etapas): `logs/semana-05/*.md`
- UCM (memória em disco) atualizado durante a execução:
  - `docs/ucm/context.md`
  - `docs/ucm/todos.md`
  - `docs/ucm/insights.md`

## 10) Lista de logs (nomes e caminhos)

### 10.1) Logs de etapa (rastreabilidade)

- `/opt/article-saas/logs/semana-05/2026-01-26_1600_etapa-E0_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1601_etapa-E1_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1605_etapa-E2_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1606_etapa-E3_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1607_etapa-E4_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1608_etapa-E5_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1633_etapa-E6_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1633_etapa-E7_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1634_etapa-E8_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1640_etapa-E9_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1640_etapa-E10_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1641_etapa-E11_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1642_etapa-E12_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1653_etapa-E13_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1703_etapa-E14_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1718_etapa-E15_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1802_etapa-E16_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1815_etapa-E17_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1829_etapa-E18_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1830_etapa-E19_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_1831_etapa-E20_semana-05.md`
- `/opt/article-saas/logs/semana-05/2026-01-26_2208_etapa-E21_semana-05.md`

### 10.2) Logs de execução (selftest)

- `/opt/article-saas/docs/semana05/exec_logs/9_5_1_jobs_20260126_163844.log`
- `/opt/article-saas/docs/semana05/exec_logs/9_5_1_jobs_20260126_163920.log`
- `/opt/article-saas/docs/semana05/exec_logs/9_5_1_jobs_20260126_182315.log`
- `/opt/article-saas/docs/semana05/exec_logs/9_5_1_jobs_20260126_182337.log`
- `/opt/article-saas/docs/semana05/exec_logs/9_5_1_jobs_20260126_182726.log`
- `/opt/article-saas/docs/semana05/exec_logs/9_5_1_jobs_20260126_182906.log`
