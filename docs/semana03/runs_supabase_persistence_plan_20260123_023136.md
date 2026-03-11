# Supabase Persistencia - Diagnostico e Plano

## O que o cronograma exige
- Supabase Postgres como banco principal (com pgvector).
- Tabelas core: folders, conversations, messages (IDs UUID) com ownership por user_id.
- RLS obrigatorio (policies por tabela: user_id = auth.uid()).
- Validacao de relacionamento (ex.: conversations.folder_id pertence ao mesmo user).

## Como esta hoje
- Persistencia esta em memoria (repositorio `memory`).
- Nao existe integracao com Postgres (sem SQLAlchemy/asyncpg/psycopg).
- Compose nao define DB local.
- DSN Supabase presente na .env, mas nao consumido pelo backend.

## Onde os dados sao gravados (agora)
- Memoria do processo da API (dados perdem ao reiniciar).
- Nenhuma escrita ocorre no Supabase hoje.

## Supabase esta pronto?
- Tabelas `folders`, `conversations`, `messages` existem e estao vazias.
- RLS habilitado nas 3 tabelas.
- Policies existem para SELECT/INSERT/UPDATE/DELETE.

## Diferencas de schema (backend vs Supabase)
- Backend atual usa IDs string (uuid4 hex) e nao possui `folder_id`/`updated_at` em messages.
- Supabase tem `folder_id` e `updated_at` em messages.
- `folders` no Supabase nao possui `description` (consta no documento inicial).
- Tipos no Supabase sao UUID para IDs e user_id; backend atual usa string livre.

Observacao de seguranca:
- Policy de messages referencia `c.folder_id = c.folder_id` (tautologia). Provavel bug; ideal `messages.folder_id = c.folder_id`.

## Plano de integracao

### Caminho 1 (MVP) — Persistir no Supabase sem depender de RLS
1) Introduzir repositorio Postgres para folders/conversations/messages.
2) Usar `SUPABASE_DB_DSN`/`DATABASE_URL` com `sslmode=require`.
3) Ajustar servicos para usar repositorio Postgres (manter ownership no backend).
4) Garantir DDL/migrations alinhados ao schema do Supabase atual.

Criterios de aceite:
- CRUD via API grava no Supabase e permanece apos restart.

### Caminho 2 (Recomendado) — Persistencia + RLS real
1) Conectar com role que nao bypassa RLS.
2) Em cada request, aplicar `set_config('request.jwt.claim.sub', <user_id>, true)` na transacao.
3) Revisar policies de `messages` (relacao com folders/conversations).
4) Testar isolamento cross-user direto no DB.

Criterios de aceite:
- Cross-user bloqueado no banco mesmo com bug no backend.

## Rollback
- Voltar servicos para repositorio em memoria.
- Remover DSN da .env.
- Reverter migrations (se aplicadas).
