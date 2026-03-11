-- 9.2.3_verify_rls_and_ab_tests_extended.sql
-- Execute apos aplicar docs/sql/001_init_schema_rls.sql
-- Script para SQL Editor em um unico RUN, cobrindo todas as tabelas.

-- =========================================================
-- A) Checagens iniciais
-- =========================================================
select
  relname,
  relrowsecurity,
  relforcerowsecurity
from pg_class
where relname in (
  'folders','conversations','messages','uploads','documents','chunks','jobs'
)
order by relname;

select schemaname, tablename, policyname, roles, cmd
from pg_policies
where schemaname = 'public'
  and tablename in (
    'folders','conversations','messages','uploads','documents','chunks','jobs'
  )
order by tablename, policyname;

-- =========================================================
-- B) Teste A (criacao) + Teste B (isolamento) no mesmo RUN
-- =========================================================
begin;
set local role authenticated;

select set_config(
  'request.jwt.claims',
  json_build_object('sub', gen_random_uuid()::text, 'role', 'authenticated')::text,
  true
);

select auth.uid() as uid_a;

create temp table tmp_ids (
  folder_id uuid,
  conv_id uuid,
  msg_id uuid,
  upload_id uuid,
  doc_id uuid,
  chunk_id uuid,
  job_id uuid
) on commit drop;

insert into tmp_ids default values;

-- folders
with ins as (
  insert into public.folders (user_id, name, language)
  values (auth.uid(), 'Pasta A', 'pt-BR')
  returning id
)
update tmp_ids
set folder_id = (select id from ins);

-- conversations
with ins as (
  insert into public.conversations (user_id, folder_id, title)
  values (auth.uid(), (select folder_id from tmp_ids), 'Conversa A')
  returning id
)
update tmp_ids
set conv_id = (select id from ins);

-- messages
with ins as (
  insert into public.messages (user_id, folder_id, conversation_id, role, content)
  values (
    auth.uid(),
    (select folder_id from tmp_ids),
    (select conv_id from tmp_ids),
    'user',
    'Ola do A'
  )
  returning id
)
update tmp_ids
set msg_id = (select id from ins);

-- uploads
with ins as (
  insert into public.uploads (user_id, folder_id, storage_path, original_filename, mime_type, size_bytes)
  values (
    auth.uid(),
    (select folder_id from tmp_ids),
    'uploads/a.txt',
    'a.txt',
    'text/plain',
    12
  )
  returning id
)
update tmp_ids
set upload_id = (select id from ins);

-- documents
with ins as (
  insert into public.documents (user_id, folder_id, upload_id, title, source, status)
  values (
    auth.uid(),
    (select folder_id from tmp_ids),
    (select upload_id from tmp_ids),
    'Doc A',
    'upload',
    'ready'
  )
  returning id
)
update tmp_ids
set doc_id = (select id from ins);

-- chunks
with ins as (
  insert into public.chunks (user_id, folder_id, document_id, chunk_index, content)
  values (
    auth.uid(),
    (select folder_id from tmp_ids),
    (select doc_id from tmp_ids),
    0,
    'Chunk do A'
  )
  returning id
)
update tmp_ids
set chunk_id = (select id from ins);

-- jobs
with ins as (
  insert into public.jobs (user_id, folder_id, type, payload, status)
  values (
    auth.uid(),
    (select folder_id from tmp_ids),
    'ingest',
    '{}'::jsonb,
    'queued'
  )
  returning id
)
update tmp_ids
set job_id = (select id from ins);

-- contagens A
select
  (select count(*) from public.folders) as folders_a,
  (select count(*) from public.conversations) as conversations_a,
  (select count(*) from public.messages) as messages_a,
  (select count(*) from public.uploads) as uploads_a,
  (select count(*) from public.documents) as documents_a,
  (select count(*) from public.chunks) as chunks_a,
  (select count(*) from public.jobs) as jobs_a;

-- =========================
-- C) Teste B (isolamento)
-- =========================
select set_config(
  'request.jwt.claims',
  json_build_object('sub', gen_random_uuid()::text, 'role', 'authenticated')::text,
  true
);

select auth.uid() as uid_b;

select
  (select count(*) from public.folders) as folders_b,
  (select count(*) from public.conversations) as conversations_b,
  (select count(*) from public.messages) as messages_b,
  (select count(*) from public.uploads) as uploads_b,
  (select count(*) from public.documents) as documents_b,
  (select count(*) from public.chunks) as chunks_b,
  (select count(*) from public.jobs) as jobs_b;

-- =========================================================
-- D) Ataques B (expected failures)
-- =========================================================
create temp table tmp_attack (
  action text,
  result text,
  sqlstate text,
  sqlerrm text
) on commit drop;

DO $$
BEGIN
  insert into public.conversations (user_id, folder_id, title)
  values (auth.uid(), (select folder_id from tmp_ids), 'Invasao');
  insert into tmp_attack(action, result) values ('insert_conversations', 'UNEXPECTED_SUCCESS');
EXCEPTION WHEN others THEN
  insert into tmp_attack(action, result, sqlstate, sqlerrm)
  values ('insert_conversations', 'expected_failure', SQLSTATE, SQLERRM);
END $$;

DO $$
BEGIN
  insert into public.messages (user_id, folder_id, conversation_id, role, content)
  values (
    auth.uid(),
    (select folder_id from tmp_ids),
    (select conv_id from tmp_ids),
    'user',
    'Ataque'
  );
  insert into tmp_attack(action, result) values ('insert_messages', 'UNEXPECTED_SUCCESS');
EXCEPTION WHEN others THEN
  insert into tmp_attack(action, result, sqlstate, sqlerrm)
  values ('insert_messages', 'expected_failure', SQLSTATE, SQLERRM);
END $$;

DO $$
BEGIN
  insert into public.uploads (user_id, folder_id, storage_path)
  values (auth.uid(), (select folder_id from tmp_ids), 'uploads/b.txt');
  insert into tmp_attack(action, result) values ('insert_uploads', 'UNEXPECTED_SUCCESS');
EXCEPTION WHEN others THEN
  insert into tmp_attack(action, result, sqlstate, sqlerrm)
  values ('insert_uploads', 'expected_failure', SQLSTATE, SQLERRM);
END $$;

DO $$
BEGIN
  insert into public.documents (user_id, folder_id, upload_id, title, source, status)
  values (
    auth.uid(),
    (select folder_id from tmp_ids),
    (select upload_id from tmp_ids),
    'Doc B',
    'upload',
    'ready'
  );
  insert into tmp_attack(action, result) values ('insert_documents', 'UNEXPECTED_SUCCESS');
EXCEPTION WHEN others THEN
  insert into tmp_attack(action, result, sqlstate, sqlerrm)
  values ('insert_documents', 'expected_failure', SQLSTATE, SQLERRM);
END $$;

DO $$
BEGIN
  insert into public.chunks (user_id, folder_id, document_id, chunk_index, content)
  values (
    auth.uid(),
    (select folder_id from tmp_ids),
    (select doc_id from tmp_ids),
    0,
    'Chunk B'
  );
  insert into tmp_attack(action, result) values ('insert_chunks', 'UNEXPECTED_SUCCESS');
EXCEPTION WHEN others THEN
  insert into tmp_attack(action, result, sqlstate, sqlerrm)
  values ('insert_chunks', 'expected_failure', SQLSTATE, SQLERRM);
END $$;

DO $$
BEGIN
  insert into public.jobs (user_id, folder_id, type, payload, status)
  values (
    auth.uid(),
    (select folder_id from tmp_ids),
    'ingest',
    '{}'::jsonb,
    'queued'
  );
  insert into tmp_attack(action, result) values ('insert_jobs', 'UNEXPECTED_SUCCESS');
EXCEPTION WHEN others THEN
  insert into tmp_attack(action, result, sqlstate, sqlerrm)
  values ('insert_jobs', 'expected_failure', SQLSTATE, SQLERRM);
END $$;

DO $$
DECLARE
  affected int := 0;
BEGIN
  update public.folders
  set name = 'HACKED'
  where id = (select folder_id from tmp_ids);
  GET DIAGNOSTICS affected = ROW_COUNT;

  if affected > 0 then
    insert into tmp_attack(action, result) values ('update_folders', 'UNEXPECTED_SUCCESS');
  else
    insert into tmp_attack(action, result) values ('update_folders', 'expected_failure');
  end if;
EXCEPTION WHEN others THEN
  insert into tmp_attack(action, result, sqlstate, sqlerrm)
  values ('update_folders', 'expected_failure', SQLSTATE, SQLERRM);
END $$;

select * from tmp_attack order by action;

rollback;
