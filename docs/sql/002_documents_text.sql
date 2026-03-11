-- 9.5.2 (Semana 06) — PDF -> texto (extração + limpeza + metadados)
-- Migração aditiva para persistir texto e metadados do documento

alter table public.documents
  add column if not exists content_text text;

alter table public.documents
  add column if not exists metadata jsonb not null default '{}'::jsonb;

alter table public.documents
  add column if not exists error text;
