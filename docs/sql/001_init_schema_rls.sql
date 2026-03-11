-- 001_init_schema_rls.sql
-- Article SaaS (Semana 01) — schema mínimo + pgvector + RLS base
-- Alvo: Supabase (Postgres) com Auth habilitado

-- ===== EXTENSÕES =====
create extension if not exists pgcrypto;
create extension if not exists vector;

-- ===== TIPOS / CONSTRAINTS =====
-- Idioma por pasta (simples e portável)
-- (alternativa seria ENUM, mas CHECK é mais fácil de evoluir)
-- valores: pt-BR | en | es

-- ===== TABELAS =====

-- Pastas do usuário (unidade de isolamento principal)
create table if not exists public.folders (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null,
  name text not null,
  language text not null default 'pt-BR' check (language in ('pt-BR','en','es')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_folders_user_id on public.folders(user_id);

-- Conversas (por pasta)
create table if not exists public.conversations (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null,
  folder_id uuid not null references public.folders(id) on delete cascade,
  title text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_conversations_user_folder on public.conversations(user_id, folder_id);

-- Mensagens (por conversa)
create table if not exists public.messages (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null,
  folder_id uuid not null references public.folders(id) on delete cascade,
  conversation_id uuid not null references public.conversations(id) on delete cascade,
  role text not null check (role in ('user','assistant','system','tool')),
  content text not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_messages_user_folder_conv on public.messages(user_id, folder_id, conversation_id);

-- Uploads (metadados de arquivos enviados)
create table if not exists public.uploads (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null,
  folder_id uuid not null references public.folders(id) on delete cascade,
  storage_bucket text not null default 'uploads',
  storage_path text not null, -- caminho no storage
  original_filename text,
  mime_type text,
  size_bytes bigint,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_uploads_user_folder on public.uploads(user_id, folder_id);

-- Documents (um upload pode gerar um documento processado)
create table if not exists public.documents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null,
  folder_id uuid not null references public.folders(id) on delete cascade,
  upload_id uuid references public.uploads(id) on delete set null,
  title text,
  source text, -- ex: 'upload','youtube','url'
  status text not null default 'pending' check (status in ('pending','processing','ready','failed')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_documents_user_folder on public.documents(user_id, folder_id);

-- Chunks (pgvector)
-- ATENÇÃO: ajuste a dimensão do embedding conforme o modelo escolhido
-- text-embedding-3-small => 1536 (comum), mas CONFIRME no seu setup.
-- Por enquanto deixamos 1536 como padrão da Semana 01.
create table if not exists public.chunks (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null,
  folder_id uuid not null references public.folders(id) on delete cascade,
  document_id uuid not null references public.documents(id) on delete cascade,
  chunk_index int not null,
  content text not null,
  embedding vector(1536),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique(document_id, chunk_index)
);

create index if not exists idx_chunks_user_folder_doc on public.chunks(user_id, folder_id, document_id);

-- Índice vetorial (Supabase suporta IVFFLAT em pgvector; HNSW depende da versão)
-- IVFFLAT requer ANALYZE e "lists" ajustado depois conforme volume.
create index if not exists idx_chunks_embedding_ivfflat
on public.chunks using ivfflat (embedding vector_cosine_ops) with (lists = 100);

-- Jobs (fila de processamento / ingestão)
create table if not exists public.jobs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null,
  folder_id uuid references public.folders(id) on delete cascade,
  type text not null, -- ex: 'ingest','transcribe','embed'
  payload jsonb not null default '{}'::jsonb,
  status text not null default 'queued' check (status in ('queued','running','done','failed')),
  error text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_jobs_user_folder_status on public.jobs(user_id, folder_id, status);

-- ===== RLS =====
-- Observação Supabase:
-- auth.uid() retorna UUID do usuário autenticado no JWT.
-- Para service role (admin) normalmente usa-se bypass RLS via role.
-- Aqui fazemos policies base para usuários finais.

alter table public.folders enable row level security;
alter table public.conversations enable row level security;
alter table public.messages enable row level security;
alter table public.uploads enable row level security;
alter table public.documents enable row level security;
alter table public.chunks enable row level security;
alter table public.jobs enable row level security;

-- ===== POLICIES (BASE) =====
-- Folders: só dono
drop policy if exists folders_select_own on public.folders;
create policy folders_select_own on public.folders
for select using (user_id = auth.uid());

drop policy if exists folders_insert_own on public.folders;
create policy folders_insert_own on public.folders
for insert with check (user_id = auth.uid());

drop policy if exists folders_update_own on public.folders;
create policy folders_update_own on public.folders
for update using (user_id = auth.uid()) with check (user_id = auth.uid());

drop policy if exists folders_delete_own on public.folders;
create policy folders_delete_own on public.folders
for delete using (user_id = auth.uid());

-- Conversations: só dono e só dentro de pasta do dono
drop policy if exists conversations_select_own on public.conversations;
create policy conversations_select_own on public.conversations
for select using (
  user_id = auth.uid()
  and exists (
    select 1 from public.folders f
    where f.id = folder_id and f.user_id = auth.uid()
  )
);

drop policy if exists conversations_insert_own on public.conversations;
create policy conversations_insert_own on public.conversations
for insert with check (
  user_id = auth.uid()
  and exists (
    select 1 from public.folders f
    where f.id = folder_id and f.user_id = auth.uid()
  )
);

drop policy if exists conversations_update_own on public.conversations;
create policy conversations_update_own on public.conversations
for update using (
  user_id = auth.uid()
  and exists (
    select 1 from public.folders f
    where f.id = folder_id and f.user_id = auth.uid()
  )
)
with check (
  user_id = auth.uid()
  and exists (
    select 1 from public.folders f
    where f.id = folder_id and f.user_id = auth.uid()
  )
);

drop policy if exists conversations_delete_own on public.conversations;
create policy conversations_delete_own on public.conversations
for delete using (
  user_id = auth.uid()
  and exists (
    select 1 from public.folders f
    where f.id = folder_id and f.user_id = auth.uid()
  )
);

-- Messages: dono + pasta do dono + conversa do dono
drop policy if exists messages_select_own on public.messages;
create policy messages_select_own on public.messages
for select using (
  user_id = auth.uid()
  and exists (select 1 from public.folders f where f.id = folder_id and f.user_id = auth.uid())
  and exists (select 1 from public.conversations c where c.id = conversation_id and c.user_id = auth.uid() and c.folder_id = folder_id)
);

drop policy if exists messages_insert_own on public.messages;
create policy messages_insert_own on public.messages
for insert with check (
  user_id = auth.uid()
  and exists (select 1 from public.folders f where f.id = folder_id and f.user_id = auth.uid())
  and exists (select 1 from public.conversations c where c.id = conversation_id and c.user_id = auth.uid() and c.folder_id = folder_id)
);

drop policy if exists messages_update_own on public.messages;
create policy messages_update_own on public.messages
for update using (
  user_id = auth.uid()
  and exists (select 1 from public.folders f where f.id = folder_id and f.user_id = auth.uid())
  and exists (select 1 from public.conversations c where c.id = conversation_id and c.user_id = auth.uid() and c.folder_id = folder_id)
)
with check (
  user_id = auth.uid()
  and exists (select 1 from public.folders f where f.id = folder_id and f.user_id = auth.uid())
  and exists (select 1 from public.conversations c where c.id = conversation_id and c.user_id = auth.uid() and c.folder_id = folder_id)
);

drop policy if exists messages_delete_own on public.messages;
create policy messages_delete_own on public.messages
for delete using (
  user_id = auth.uid()
  and exists (select 1 from public.folders f where f.id = folder_id and f.user_id = auth.uid())
  and exists (select 1 from public.conversations c where c.id = conversation_id and c.user_id = auth.uid() and c.folder_id = folder_id)
);

-- Uploads: dono + pasta do dono
drop policy if exists uploads_select_own on public.uploads;
create policy uploads_select_own on public.uploads
for select using (
  user_id = auth.uid()
  and exists (select 1 from public.folders f where f.id = folder_id and f.user_id = auth.uid())
);

drop policy if exists uploads_insert_own on public.uploads;
create policy uploads_insert_own on public.uploads
for insert with check (
  user_id = auth.uid()
  and exists (select 1 from public.folders f where f.id = folder_id and f.user_id = auth.uid())
);

drop policy if exists uploads_update_own on public.uploads;
create policy uploads_update_own on public.uploads
for update using (user_id = auth.uid())
with check (
  user_id = auth.uid()
  and exists (select 1 from public.folders f where f.id = folder_id and f.user_id = auth.uid())
);

drop policy if exists uploads_delete_own on public.uploads;
create policy uploads_delete_own on public.uploads
for delete using (user_id = auth.uid());

-- Documents: dono + pasta do dono
drop policy if exists documents_select_own on public.documents;
create policy documents_select_own on public.documents
for select using (
  user_id = auth.uid()
  and exists (select 1 from public.folders f where f.id = folder_id and f.user_id = auth.uid())
);

drop policy if exists documents_insert_own on public.documents;
create policy documents_insert_own on public.documents
for insert with check (
  user_id = auth.uid()
  and exists (select 1 from public.folders f where f.id = folder_id and f.user_id = auth.uid())
);

drop policy if exists documents_update_own on public.documents;
create policy documents_update_own on public.documents
for update using (user_id = auth.uid())
with check (
  user_id = auth.uid()
  and exists (select 1 from public.folders f where f.id = folder_id and f.user_id = auth.uid())
);

drop policy if exists documents_delete_own on public.documents;
create policy documents_delete_own on public.documents
for delete using (user_id = auth.uid());

-- Chunks: dono + pasta do dono + doc do dono
drop policy if exists chunks_select_own on public.chunks;
create policy chunks_select_own on public.chunks
for select using (
  user_id = auth.uid()
  and exists (select 1 from public.folders f where f.id = folder_id and f.user_id = auth.uid())
  and exists (select 1 from public.documents d where d.id = document_id and d.user_id = auth.uid() and d.folder_id = folder_id)
);

drop policy if exists chunks_insert_own on public.chunks;
create policy chunks_insert_own on public.chunks
for insert with check (
  user_id = auth.uid()
  and exists (select 1 from public.folders f where f.id = folder_id and f.user_id = auth.uid())
  and exists (select 1 from public.documents d where d.id = document_id and d.user_id = auth.uid() and d.folder_id = folder_id)
);

drop policy if exists chunks_update_own on public.chunks;
create policy chunks_update_own on public.chunks
for update using (user_id = auth.uid())
with check (
  user_id = auth.uid()
  and exists (select 1 from public.folders f where f.id = folder_id and f.user_id = auth.uid())
  and exists (select 1 from public.documents d where d.id = document_id and d.user_id = auth.uid() and d.folder_id = folder_id)
);

drop policy if exists chunks_delete_own on public.chunks;
create policy chunks_delete_own on public.chunks
for delete using (user_id = auth.uid());

-- Jobs: dono (folder opcional)
drop policy if exists jobs_select_own on public.jobs;
create policy jobs_select_own on public.jobs
for select using (
  user_id = auth.uid()
  and (
    folder_id is null
    or exists (
      select 1 from public.folders f
      where f.id = folder_id and f.user_id = auth.uid()
    )
  )
);

drop policy if exists jobs_insert_own on public.jobs;
create policy jobs_insert_own on public.jobs
for insert with check (
  user_id = auth.uid()
  and (
    folder_id is null
    or exists (
      select 1 from public.folders f
      where f.id = folder_id and f.user_id = auth.uid()
    )
  )
);

drop policy if exists jobs_update_own on public.jobs;
create policy jobs_update_own on public.jobs
for update using (
  user_id = auth.uid()
  and (
    folder_id is null
    or exists (
      select 1 from public.folders f
      where f.id = folder_id and f.user_id = auth.uid()
    )
  )
)
with check (
  user_id = auth.uid()
  and (
    folder_id is null
    or exists (
      select 1 from public.folders f
      where f.id = folder_id and f.user_id = auth.uid()
    )
  )
);

drop policy if exists jobs_delete_own on public.jobs;
create policy jobs_delete_own on public.jobs
for delete using (
  user_id = auth.uid()
  and (
    folder_id is null
    or exists (
      select 1 from public.folders f
      where f.id = folder_id and f.user_id = auth.uid()
    )
  )
);

-- ===== NOTAS OPERACIONAIS =====
-- Após criar volume de chunks, rode ANALYZE e ajuste o índice IVFFLAT (lists).
-- Se sua versão suportar HNSW e preferir, troque o índice.
