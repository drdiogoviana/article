# Runbook 9.2.3 — RLS apply and test (Supabase)

Objetivo: aplicar o schema + RLS do arquivo `docs/sql/001_init_schema_rls.sql`, validar RLS ativo e executar testes A/B simulando JWT claims no SQL Editor.

## Aplicar o SQL

### Via Supabase SQL Editor
1) Abra o Supabase Dashboard do projeto.
2) SQL Editor -> New query.
3) Cole o conteudo de `docs/sql/001_init_schema_rls.sql` exatamente na ordem.
4) Execute tudo de uma vez.

### Via psql (opcional)
```bash
psql "<SUPABASE_DB_URL>" -f docs/sql/001_init_schema_rls.sql
```

Cuidados:
- O script e idempotente (usa `create table if not exists`, `create extension if not exists`, `drop policy if exists`).
- Execute com permissoes de owner/admin para criar extensoes `pgcrypto` e `vector`.

## Schema de referencia (extraido de `docs/sql/001_init_schema_rls.sql`)

### public.folders
- PK: `id uuid default gen_random_uuid()`
- Obrigatorias (NOT NULL sem default): `user_id`, `name`
- Defaults/constraints: `language` default `'pt-BR'` (check `pt-BR|en|es`), `created_at`/`updated_at` default `now()`

### public.conversations
- PK: `id uuid default gen_random_uuid()`
- FKs: `folder_id -> public.folders(id)`
- Obrigatorias: `user_id`, `folder_id`
- Defaults: `created_at`/`updated_at` default `now()`

### public.messages
- PK: `id uuid default gen_random_uuid()`
- FKs: `folder_id -> public.folders(id)`, `conversation_id -> public.conversations(id)`
- Obrigatorias: `user_id`, `folder_id`, `conversation_id`, `role`, `content`
- Constraints: `role in ('user','assistant','system','tool')`
- Defaults: `created_at`/`updated_at` default `now()`

### public.uploads
- PK: `id uuid default gen_random_uuid()`
- FKs: `folder_id -> public.folders(id)`
- Obrigatorias: `user_id`, `folder_id`, `storage_path`
- Defaults: `storage_bucket` default `'uploads'`, `created_at`/`updated_at` default `now()`

### public.documents
- PK: `id uuid default gen_random_uuid()`
- FKs: `folder_id -> public.folders(id)`, `upload_id -> public.uploads(id)`
- Obrigatorias: `user_id`, `folder_id`
- Defaults/constraints: `status` default `'pending'` (check `pending|processing|ready|failed`), `created_at`/`updated_at` default `now()`

### public.chunks
- PK: `id uuid default gen_random_uuid()`
- FKs: `folder_id -> public.folders(id)`, `document_id -> public.documents(id)`
- Obrigatorias: `user_id`, `folder_id`, `document_id`, `chunk_index`, `content`
- Unique: `(document_id, chunk_index)`
- Defaults: `created_at`/`updated_at` default `now()`

### public.jobs
- PK: `id uuid default gen_random_uuid()`
- FKs: `folder_id -> public.folders(id)` (opcional)
- Obrigatorias: `user_id`, `type`
- Defaults/constraints: `payload` default `'{}'::jsonb`, `status` default `'queued'` (check `queued|running|done|failed`), `created_at`/`updated_at` default `now()`

## Verificar RLS habilitado

Execute no SQL Editor:

```sql
select
  relname,
  relrowsecurity,
  relforcerowsecurity
from pg_class
where relname in (
  'folders','conversations','messages','uploads','documents','chunks','jobs'
)
order by relname;
```

Esperado:
- `relrowsecurity = true` para todas as tabelas.
- `relforcerowsecurity` pode ser false (depende do setup), mas RLS deve estar habilitado.

## Listar policies

```sql
select schemaname, tablename, policyname, roles, cmd
from pg_policies
where schemaname = 'public'
  and tablename in (
    'folders','conversations','messages','uploads','documents','chunks','jobs'
  )
order by tablename, policyname;
```

Esperado (minimo): policies de select/insert/update/delete para cada tabela conforme `docs/sql/001_init_schema_rls.sql`.

## Simular usuario no SQL Editor (auth.uid)

Use esta sequencia para simular o JWT:

```sql
set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"<UUID>","role":"authenticated"}', true);
select auth.uid();
```

Importante:
- O SQL Editor pode rodar como `service_role`/admin e bypassar RLS.
- Sempre use `set local role authenticated` e `request.jwt.claims` antes dos testes.

Se `auth.uid()` nao refletir o UUID:

```sql
select set_config('request.jwt.claim.sub', '<UUID>', true);
select auth.uid();
```

Observacoes:
- No SQL Editor, o default pode ser admin e bypassar RLS, por isso o `set local role authenticated`.
- Use UUIDs reais de usuarios criados no Supabase Auth.

## Testes A/B (copiavel)

Premissas:
- Ja existem dois usuarios no Supabase Auth (A e B).
- Voce tem os UUIDs `<UUID_A>` e `<UUID_B>`.

Modo recomendado:
- Copie/cole `docs/sql/9.2.3_verify_rls_and_ab_tests.sql` no SQL Editor (script completo com validacoes e testes A/B).
- O script evita depender de session settings entre execucoes do SQL Editor.

Opcional:
- Para cobertura completa por tabela, rode `docs/sql/9.2.3_verify_rls_and_ab_tests_extended.sql`.

### A) Usuario A cria dados e consulta

```sql
begin;
set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"<UUID_A>","role":"authenticated"}', true);

-- Folder A
insert into public.folders (user_id, name, language)
values ('<UUID_A>', 'Pasta A', 'pt-BR')
returning id;

-- Substitua <FOLDER_A> pelo id retornado acima

-- Conversation A
insert into public.conversations (user_id, folder_id, title)
values ('<UUID_A>', '<FOLDER_A>', 'Conversa A')
returning id;

-- Substitua <CONV_A> pelo id retornado acima

-- Message A
insert into public.messages (user_id, folder_id, conversation_id, role, content)
values ('<UUID_A>', '<FOLDER_A>', '<CONV_A>', 'user', 'Ola do A')
returning id;

-- Upload A
insert into public.uploads (user_id, folder_id, storage_path, original_filename, mime_type, size_bytes)
values ('<UUID_A>', '<FOLDER_A>', 'uploads/a.txt', 'a.txt', 'text/plain', 12)
returning id;

-- Substitua <UPLOAD_A> pelo id retornado acima

-- Document A
insert into public.documents (user_id, folder_id, upload_id, title, source, status)
values ('<UUID_A>', '<FOLDER_A>', '<UPLOAD_A>', 'Doc A', 'upload', 'ready')
returning id;

-- Substitua <DOC_A> pelo id retornado acima

-- Chunk A
insert into public.chunks (user_id, folder_id, document_id, chunk_index, content)
values ('<UUID_A>', '<FOLDER_A>', '<DOC_A>', 0, 'Chunk do A')
returning id;

-- Job A
insert into public.jobs (user_id, folder_id, type, payload, status)
values ('<UUID_A>', '<FOLDER_A>', 'ingest', '{}'::jsonb, 'queued')
returning id;

-- Validar que A enxerga seus dados
select id, name from public.folders;
select id, title from public.conversations;
select id, content from public.messages;
select id, storage_path from public.uploads;
select id, title, status from public.documents;
select id, content from public.chunks;
select id, type, status from public.jobs;

commit;
```

Esperado:
- Inserts retornam IDs.
- Selects retornam somente registros do usuario A.

### B) Usuario B tenta acessar dados do A

```sql
begin;
set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"<UUID_B>","role":"authenticated"}', true);

-- B nao deve ver dados do A
select id, name from public.folders;
select id, title from public.conversations;
select id, content from public.messages;
select id, storage_path from public.uploads;
select id, title, status from public.documents;
select id, content from public.chunks;
select id, type, status from public.jobs;

-- B tenta atualizar pasta do A (deve falhar ou afetar 0 rows)
update public.folders
set name = 'Pasta A hack'
where id = '<FOLDER_A>';

-- B tenta criar conversa na pasta do A (deve falhar por RLS)
insert into public.conversations (user_id, folder_id, title)
values ('<UUID_B>', '<FOLDER_A>', 'Invasao');

-- B tenta criar upload na pasta do A (deve falhar por RLS)
insert into public.uploads (user_id, folder_id, storage_path)
values ('<UUID_B>', '<FOLDER_A>', 'uploads/b.txt');

rollback;
```

Esperado:
- Selects vazios (ou apenas dados do B, se existirem).
- Update retorna 0 rows affected ou erro de RLS.
- Insert falha com erro de policy.

## Criterios de aceite 9.2.3 (Semana 02)

- [ ] SQL `docs/sql/001_init_schema_rls.sql` aplicado no Supabase sem erros.
- [ ] RLS habilitado (`relrowsecurity = true`) nas 7 tabelas alvo.
- [ ] Policies listadas em `pg_policies` para todas as tabelas.
- [ ] Teste A: usuario A cria e le seus dados com sucesso.
- [ ] Teste B: usuario B nao le nem altera dados de A (RLS bloqueia).
- [ ] Evidencias registradas em `docs/evidence/9.2.3_week02_evidence.md`.
