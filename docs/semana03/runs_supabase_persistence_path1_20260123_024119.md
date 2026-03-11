# Runs Supabase Persistencia Path1 (MVP) - 20260123

## Resultado
- Backend agora suporta repositorio Postgres (Supabase) com fallback para memoria.
- /health verificado.

## Mudancas
- Adicionado repositorio Postgres e store selector.
- Servicos e ownership apontam para store (Postgres quando DSN presente).
- Config inclui SUPABASE_DB_DSN/DATABASE_URL.
- requirements incluem psycopg[binary].
- .env.example atualizado com DATABASE_URL (alias).

## Evidencias
- Log health check: docs/semana03/exec_logs/path1_supabase_integration_20260123_024056.log

## Observacoes
- Necessario rebuild do container da API para instalar psycopg.
- Schema Supabase atual usado (folders/conversations/messages).

## Criterios de aceite
- CRUD via API grava no Supabase (tabelas deixam de estar zeradas).
- Dados permanecem apos restart da API.
