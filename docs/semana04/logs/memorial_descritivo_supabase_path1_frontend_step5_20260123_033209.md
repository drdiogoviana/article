# Memorial descritivo — Persistencia Supabase (Path 1) + Alinhamento Frontend (Lovable Step 5)

Data (UTC): 2026-01-23

## Contexto e objetivo
- Objetivo: diagnosticar onde o backend estava persistindo dados e fazer o backend persistir `folders/conversations/messages` no Supabase Postgres, sem tocar no frontend local (/opt/article-canvas) — apenas gerar prompt para Lovable.
- Requisito de referencia: `docs/inputs/01-Projeto_Article.txt` (Supabase/Postgres + RLS obrigatorio, tabelas core).

## Diagnostico (estado inicial)
- Backend estava persistindo em memoria (repositorio `api/app/repositories/memory.py`).
- Nao havia dependencia/config de Postgres no backend (sem SQLAlchemy/asyncpg/psycopg).
- O compose nao tinha DB local.
- Conclusao: Supabase ficava vazio porque o backend nao escrevia no Postgres.

Evidencias:
- `docs/semana03/exec_logs/diag_supabase_persistence_20260123_022658.log`

## Supabase (inspecao)
- Variaveis de DB estavam presentes e `DATABASE_URL == SUPABASE_DB_DSN` (alias).
- Tabelas `folders`, `conversations`, `messages` existiam no schema `public`.
- RLS estava habilitado nas 3 tabelas, e as policies existiam.
- Contagens inicialmente estavam zeradas.

Evidencias:
- `docs/semana03/exec_logs/supabase_inspect_20260123_023049.log`
- `docs/semana03/exec_logs/supabase_columns_defaults_20260123_023543.log`

## Implementacao — Caminho 1 (MVP): persistencia no Supabase sem depender de RLS
- Implementado repositorio Postgres (psycopg) e um seletor (store) que usa Postgres quando DSN existe.
- Services e ownership passaram a usar o store.
- Adicionado suporte a `SUPABASE_DB_DSN` e `DATABASE_URL` no settings.
- Adicionada dependencia `psycopg[binary]` e rebuild do container `api`.

Arquivos principais:
- `api/app/repositories/postgres.py`
- `api/app/repositories/store.py`
- `api/app/core/config.py`
- `api/app/core/ownership.py`
- `api/app/services/folders.py`
- `api/app/services/conversations.py`
- `api/app/services/messages.py`
- `api/requirements.txt`

Validacao:
- Foi necessario ajustar o selftest para usar `sub` UUID no JWT (o Supabase schema usa `user_id uuid`).
- Selftest passou e as contagens no Supabase ficaram > 0.

Evidencias:
- `docs/semana03/exec_logs/path1_rebuild_api_20260123_024350.log`
- `docs/semana03/exec_logs/path1_health_20260123_024416.log`
- `docs/semana03/exec_logs/9_4_1_selftest_20260123_024639.log`
- `docs/semana03/exec_logs/supabase_counts_after_path1_20260123_024713.log`
- `docs/semana03/runs_supabase_persistence_path1_20260123_024740.md`

## Frontend (Lovable) — Step 5 (Env Vars & Diagnosticos)
- Prompt gerado para Lovable e aplicado no projeto frontend.
- Resultado reportado pelo Lovable:
  - Supabase client passou a usar `VITE_SUPABASE_URL` e `VITE_SUPABASE_ANON_KEY` (sem hardcode).
  - API base passou a usar `VITE_API_BASE_URL`.
  - Diagnosticos exibem apenas status (presente/ausente), sem expor secrets.

Prompt usado (movido para semana 04):
- `docs/semana04/prompts/prompt_lovable_supabase_alignment_20260123_025028.md`

## Conclusao
- Persistencia no Supabase (folders/conversations/messages) esta funcionando via backend (Caminho 1).
- Frontend esta alinhado via env vars e diagnosticos seguros (Step 5 Lovable) e conseguiu inserir dados no banco.

## Proximo passo (nao executado aqui)
- Caminho 2 (RLS real no backend): aplicar claims por request na transacao e reforcar validacoes no banco para defesa em profundidade.
