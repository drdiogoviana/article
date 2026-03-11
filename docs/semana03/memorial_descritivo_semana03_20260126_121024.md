# Memorial Descritivo - Semana 03 (Article SaaS) - 20260126_121024

Este memorial consolida o que foi executado na Semana 03 com base nos arquivos em:
- `/opt/article-saas/docs/inputs/` (fonte primaria / prompts)
- `/opt/article-saas/docs/semana03/` (runs + evidencias + exec_logs)
- `/opt/article-canvas/` (frontend Lovable export - somente leitura)

Regra de seguranca seguida nos artefatos: nao imprimir segredos (tokens, keys, .env). Quando necessario, foram registrados apenas `len` e `sha256`.

## 1) Inputs (Semana 03)

Arquivos de referencia (host):
- `docs/inputs/00-cronograma.csv`
  - Semana 03 (19 a 25/Jan/26) inclui:
    - 9.2.4: +50% (fechar 100%)
    - 9.3.1: +50% (acum 50%)
    - 9.4.1: +50% (acum 80%)
    - 9.4.3: +30% (acum 30%)
- `docs/inputs/04-Semana_03.md`
  - Prompt de execucao guiada (Codex), com restricoes de seguranca e entregaveis:
    - concluir 9.2.4 (rate limit + quotas + audit logs + testes + evidencias)
    - avancar 9.4.1 (CRUD seguro + ownership)
    - registrar exec_logs / evidencias

## 2) Frontend (Lovable export) - o que foi construido na Semana 03

Repositorio: `/opt/article-canvas` (somente leitura).

Fontes de evidencia no front:
- `src/pages/Logs.tsx` e subpaginas:
  - Step 3 (2026-01-20): Dashboard + Pastas (GET/POST /v1/folders)
  - Step 3 (2026-01-21): Diagnosticos avancados (RuntimeConfigCard / NetworkEvidence)
  - Step 3b (2026-01-22): Hotfix Dashboard/Folders (trim baseUrl, AbortController em useFolders, card de teste GET /v1/folders)
  - Step 4 (2026-01-22): Conversas & Mensagens (hooks + pagina Chat)
  - Step 5 (2026-01-23): Env Vars & Diagnosticos (VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY, VITE_API_BASE_URL; sem expor valores)

Endpoints integrados no front (por busca no codigo):
- `GET/POST /v1/folders` (hooks `src/hooks/useFolders.ts`)
- `GET/POST /v1/folders/:folderId/conversations` (hooks `src/hooks/useConversations.ts`)
- `GET/POST /v1/conversations/:conversationId/messages` (hooks `src/hooks/useMessages.ts`)

Configuracao de base URL no front:
- `src/lib/apiClient.ts`
  - prioridade: override via localStorage -> `VITE_API_BASE_URL` -> `API_BASE_URL` (fallback)
  - normaliza URL (trim + remove trailing slashes)
  - diagnosticos mostram origem e status (sem expor secrets)

## 3) Backend - entregas e correcoes (Semana 03)

Repositorio: `/opt/article-saas`.

### 3.1) 9.2.4 - Rate limit + quotas + audit logs (fechamento 100%)

Evidencias principais:
- `docs/semana03/evidence_9_2_4_limits_20260116_161917.md`
- `docs/semana03/runs_9_2_4_limits_20260116_162532.md`
- `docs/semana03/exec_logs/9_2_4_runs_20260116_162532/run.log`

O que foi validado:
- health 200
- endpoint autenticado 200
- rate limit nao acionou no teste (politica permissiva/nao atingida)
- quota acionou e retornou 429, e audit log registrou `quota_hit=true`
- logs estruturados por request sem vazar segredos

### 3.2) 9.4.1 - CRUD folders/conversations/messages + ownership (acum 80%)

Runs e evidencias:
- `docs/semana03/runs_9_4_1_crud_20260116_205914.md` (comandos sugeridos)
- `docs/semana03/runs_9_4_1_crud_20260119_174339.md` (validacao final)
- `docs/semana03/evidencias_9_4_1/07_final_validate_9_4_1_20260119_174339.log`

Resultados registrados:
- selftest CRUD PASS (criacao de folder, conversa, mensagem)
- isolamento cross-user com 404
- pytest ownership PASS

### 3.3) 9.4.3 - Integracao LLM (chat + embeddings) com provider abstrato (Mock offline) (30%)

Build steps e evidencias:
- `docs/semana03/exec_logs/9_4_3_llm_provider_build_steps_20260122_115935.log`
- `docs/semana03/exec_logs/9_4_3_llm_provider_summary_leigo_20260122_115935.log`
- `docs/semana03/runs_9_4_3_llm_provider_20260122_115229.md`
- `docs/semana03/exec_logs/9_4_3_llm_provider_20260122_141046.log`

Implementado no backend:
- abstracao de provider (chat + embeddings)
- MockProvider deterministico (offline)
- LLMService
- endpoints:
  - `POST /v1/embeddings`
  - `POST /v1/conversations/{conversation_id}/assistant` (grava mensagem assistant)
- testes pytest (offline)
- selftest (sem imprimir token; apenas len/sha256)

### 3.4) CORS (Lovable <-> API) - fix para origins dinamicas

Motivacao:
- Lovable alterna origin (lovableproject.com, lovable.app, lovable.dev) e pode incluir subdominios multiplos.
- Sintoma no browser: "Failed to fetch" / Status 0.

Runs e logs:
- `docs/semana03/runs_9_3_1_cors_fix_20260122_210306.md`
- `docs/semana03/exec_logs/codex_fix_cors_lovable_20260122_210306.log`
- `docs/semana03/exec_logs/cors_lovable_fix_20260122_214139.log`
- `docs/semana03/exec_logs/cors_lovable_fix_depth_20260122_214955.log`

Configuracao aplicada:
- `.env` do compose (nao versionado) com `CORS_ORIGIN_REGEX` robusta:
  - `^https://([a-z0-9-]+\.)*(lovable\.app|lovableproject\.com|lovable\.dev)$`

Provas:
- preflight OPTIONS e GET com header Origin retornaram `access-control-allow-origin` e allow-headers com `authorization,content-type` para as origins testadas.

Prompts para Lovable (config):
- `docs/semana03/inputs/prompt_lovable_env_vite_api_base_url.md`
- `docs/semana03/inputs/prompt_lovable_step4_followup_20260123_010724.md`

### 3.5) Regressao Step 4 (Dashboard falha em /v1/folders apos criar) - root cause e fix

Root cause (backend):
- `GET /v1/folders` quebrava ao retornar lista com itens por incompatibilidade Pydantic v2 com dataclass record.
- Fix: `FolderOut` passou a aceitar `from_attributes=True`.

Evidencias:
- `docs/semana03/exec_logs/final_9_4_x_cors_and_folders_fix_20260122_223752.log`
- `docs/semana03/exec_logs/diag_step4_regression_20260123_010425.log`

Validacao do fluxo autenticado (JWT) com endpoints Step 3/4:
- `docs/semana03/runs_jwt_flow_check_20260123_013024.md`
- `docs/semana03/exec_logs/jwt_flow_check_20260123_013024.log`

Resultado do jwt_flow_check:
- `/v1/me`: PASS
- `/v1/folders` (GET + POST + GET): PASS
- `/v1/folders/:id/conversations` (GET + POST): PASS
- `/v1/conversations/:id/messages` (GET + POST): PASS

### 3.6) Persistencia em Supabase Postgres (plano + Path1 MVP)

Objetivo:
- Sair de armazenamento em memoria e persistir folders/conversations/messages no Postgres do Supabase.

Diagnostico e plano:
- `docs/semana03/runs_supabase_persistence_plan_20260123_023136.md`

Path1 (MVP) executado:
- `docs/semana03/runs_supabase_persistence_path1_20260123_024119.md`
- `docs/semana03/runs_supabase_persistence_path1_20260123_024744.md`

Evidencias de execucao:
- rebuild/restart API: `docs/semana03/exec_logs/path1_rebuild_api_20260123_024350.log`
- selftest CRUD: `docs/semana03/exec_logs/9_4_1_selftest_20260123_024639.log`
- contagens no Supabase apos CRUD: `docs/semana03/exec_logs/supabase_counts_after_path1_20260123_024713.log`

Observacoes registradas:
- IDs no Supabase sao UUID; houve necessidade de alinhar o subject do JWT (UUID) para compatibilidade.
- RLS estava habilitado, mas o Path1 MVP nao dependeu de RLS.

## 4) Linha do tempo (por data / evidencias)

- 2026-01-16
  - Fechamento 9.2.4 (quotas + audit logs + testes + evidencias).
  - Arquivos: `evidence_9_2_4_limits_20260116_161917.md`, `runs_9_2_4_limits_20260116_162532.md`.

- 2026-01-16 a 2026-01-19
  - Avanco e validacao final 9.4.1 (CRUD + ownership), com selftest e pytest.
  - Arquivo chave: `docs/semana03/evidencias_9_4_1/07_final_validate_9_4_1_20260119_174339.log`.

- 2026-01-20 a 2026-01-23 (frontend)
  - Step 3/3b/4/5 no Lovable export (`/opt/article-canvas`) com hooks e pagina de Diagnostics.

- 2026-01-22
  - 9.4.3 (LLM Mock offline) implementado + testes + selftest.
  - CORS fix iniciado e consolidado (Lovable origins).

- 2026-01-23
  - Diagnostico e fix de regressao Step4 (folders list) + validacao com JWT.
  - Plano e execucao de persistencia Supabase (Path1 MVP) + rebuild e evidencias.

## 5) Checklist final (Semana 03)

- 9.2.4 (100%): evidenciado e com selftest/pytest.
- 9.4.1 (acum 80%): CRUD + ownership validado (selftest + pytest).
- 9.4.3 (30%): MockProvider offline + endpoints embeddings/assistant + testes + selftest.
- 9.3.1 (front 50%): Dashboard/folders + conversas/mensagens + diagnostics + env vars.
- CORS Lovable: regex robusta + probes OPTIONS/GET.
- Regressao Step4 (/v1/folders): corrigida e validada por fluxo JWT.
- Supabase persistencia: plano + Path1 MVP executado e evidenciado.

