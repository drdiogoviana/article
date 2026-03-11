# Memorial descritivo completo — Conversa de diagnóstico, integração Supabase e alinhamento frontend

Data (UTC): 2026-01-23

## Escopo solicitado
- Diagnosticar onde o backend estava persistindo dados (memoria vs Postgres/Supabase).
- Comparar com o cronograma e requisitos da EAP (`docs/inputs/01-Projeto_Article.txt`).
- Propor e executar o Caminho 1 (MVP): persistência no Supabase sem depender de RLS.
- Gerar prompt para Lovable para ajustes no frontend (sem tocar no repo front local).
- Produzir logs e evidências em `docs/<semana>/exec_logs/` e resumos em `docs/<semana>/runs_*.md`.

## Contexto de entrada (prompt inicial)
- Backend/infra em `/opt/article-saas`.
- Frontend em `/opt/article-canvas` (somente leitura).
- Objetivo principal: persistir `folders/conversations/messages` no Supabase Postgres, idealmente com RLS; Supabase Auth apenas para JWT.
- Instruções de segurança: não expor segredos, usar logs seguros (present/len/sha256), criar evidências.

## Tarefas executadas (linha do tempo)

### 1) Inventário inicial e diagnóstico (Task A)
- Revisão do cronograma e EAP:
  - `docs/inputs/01-Projeto_Article.txt`: Supabase Postgres + RLS obrigatório, tabelas core (folders, conversations, messages).
  - `docs/inputs/00-cronograma.csv`: itens 9.4.1 (CRUD), 9.4.2 (streaming + persistência), 9.3.1 (telas) etc.
- Verificação do backend:
  - Serviços apontavam para `api/app/repositories/memory.py`.
  - Nenhuma dependência de Postgres presente (sem SQLAlchemy/asyncpg/psycopg).
  - Compose não tinha DB local.

Evidências:
- `docs/semana03/exec_logs/diag_supabase_persistence_20260123_022658.log`

### 2) Supabase (Task B)
- Verificado DSN:
  - `SUPABASE_DB_DSN` presente e `DATABASE_URL` depois duplicada; `SUPABASE_URL` é endpoint HTTP, não é DSN.
- Inspeção do Supabase com `psql` via container:
  - Tabelas `folders`, `conversations`, `messages` existiam, RLS habilitado, policies presentes.
  - Contagens iniciais zeradas.

Evidências:
- `docs/semana03/exec_logs/supabase_inspect_20260123_023049.log`
- `docs/semana03/exec_logs/supabase_columns_defaults_20260123_023543.log`

### 3) Plano de integração (Task C)
- Definidos dois caminhos:
  - Caminho 1 (MVP): persistir no Supabase sem depender de RLS.
  - Caminho 2 (recomendado): persistência + RLS real via claims/roles.
- Decisão do usuário: seguir Caminho 1.

Resumo em:
- `docs/semana03/runs_supabase_persistence_plan_20260123_023136.md`

### 4) Implementação do Caminho 1 (MVP)
- Criado repositório Postgres e seletor (store) para alternar entre Postgres e memória.
- Atualizados services e ownership para usar o store.
- Adicionadas variáveis em config: `SUPABASE_DB_DSN`, `DATABASE_URL`.
- Adicionada dependência `psycopg[binary]`.
- Rebuild/restart do container `api`.

Arquivos principais alterados:
- `api/app/repositories/postgres.py`
- `api/app/repositories/store.py`
- `api/app/services/folders.py`
- `api/app/services/conversations.py`
- `api/app/services/messages.py`
- `api/app/core/ownership.py`
- `api/app/core/config.py`
- `api/requirements.txt`
- `.env.example`, `infra/compose/.env.example`

Evidências:
- `docs/semana03/exec_logs/path1_rebuild_api_20260123_024350.log`
- `docs/semana03/exec_logs/path1_health_20260123_024416.log`

### 5) Validação do CRUD no Supabase
- O selftest falhou inicialmente por `user_id` não ser UUID (schema Supabase exige UUID).
- Selftest ajustado para emitir `sub` UUID.
- Selftest passou e dados foram gravados no Supabase.

Evidências:
- `docs/semana03/exec_logs/9_4_1_selftest_20260123_024639.log`
- `docs/semana03/exec_logs/supabase_counts_after_path1_20260123_024713.log`

Resultado:
- `folders|2`, `conversations|2`, `messages|2` no Supabase.

### 6) Prompt para Lovable (frontend)
- Criado prompt para ajuste do frontend:
  - Supabase client via `VITE_SUPABASE_URL` e `VITE_SUPABASE_ANON_KEY`.
  - API base via `VITE_API_BASE_URL`.
  - Diagnósticos seguros (present/absent) sem expor segredos.

Prompt movido para:
- `docs/semana04/prompts/prompt_lovable_supabase_alignment_20260123_025028.md`

### 7) Resultado do Lovable (Step 5)
- Aplicado no frontend:
  - Supabase client sem hardcode.
  - API base via env.
  - Diagnósticos com status ✓/✗.
  - Erros amigáveis e sem leak de secrets.
- Usuário confirmou: testes feitos e dados inseridos no banco.

### 8) Resumos e documentação
- Memorial e resumo do Caminho 1 + frontend:
  - `docs/semana04/logs/memorial_descritivo_supabase_path1_frontend_step5_20260123_033209.md`
- Resumo da Semana 04 por item (EAP/cronograma):
  - `docs/semana04/logs/resumo_semana04_por_item_20260123_034658.md`

## Conclusão consolidada
- Persistência no Supabase (folders/conversations/messages) está ativa via backend (Caminho 1).
- RLS está habilitado no banco, mas o backend ainda não aplica claims por transação (Caminho 2 pendente).
- Frontend ajustado via Lovable para usar env vars e diagnósticos seguros.

## Pendências declaradas (não executadas)
- Caminho 2 (RLS real): SET LOCAL de claims por request, role sem bypass, revisão de policies.
- Itens da Semana 04 não relacionados ao ajuste de persistência (ex.: 9.3.2, 9.4.2) não foram executados.

## Evidências principais (referência rápida)
- Diagnóstico inicial: `docs/semana03/exec_logs/diag_supabase_persistence_20260123_022658.log`
- Inspeção Supabase: `docs/semana03/exec_logs/supabase_inspect_20260123_023049.log`
- Rebuild API: `docs/semana03/exec_logs/path1_rebuild_api_20260123_024350.log`
- Selftest CRUD: `docs/semana03/exec_logs/9_4_1_selftest_20260123_024639.log`
- Contagens Supabase: `docs/semana03/exec_logs/supabase_counts_after_path1_20260123_024713.log`
- Prompt Lovable (movido): `docs/semana04/prompts/prompt_lovable_supabase_alignment_20260123_025028.md`
- Memorial parcial: `docs/semana04/logs/memorial_descritivo_supabase_path1_frontend_step5_20260123_033209.md`
- Resumo Semana 04 por item: `docs/semana04/logs/resumo_semana04_por_item_20260123_034658.md`
