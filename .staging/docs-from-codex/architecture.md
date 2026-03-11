# Arquitetura

## Componentes
- Frontend (Lovable hibrido)
- API (FastAPI)
- Worker (fila Redis)
- Redis (jobs)
- Supabase (Auth, DB, Storage, pgvector)

## Fluxos principais
- Criar pasta: Frontend -> API -> Supabase (RLS valida user_id)
- Upload: Frontend -> API -> Supabase Storage (privado) -> job na fila
- Job: Worker consome -> chunk + embedding -> grava vetores no DB (pgvector)
- Chat RAG: Frontend -> API -> recupera chunks por folder_id -> resposta

## Migracao de VPS
- Em /opt: API, Worker, Redis, assets de build
- No Supabase: Auth, DB (pgvector), Storage
