# Roteiro de Teste Manual — RLS (Supabase)

Este roteiro valida que o isolamento por `user_id` e `folder_id` funciona com RLS:
- Usuário A vê apenas dados do A
- Usuário B vê apenas dados do B
- B não acessa pasta/conversa/mensagens/docs/chunks/uploads de A (e vice-versa)

> Observacao: no SQL Editor do Supabase, para simular o comportamento do PostgREST e das policies, use:
> - `set local role authenticated;`
> - `set local "request.jwt.claims" = '{"sub":"<UUID>","role":"authenticated"}';`
> Caso contrario, a sessao pode estar como admin e bypassar RLS.

---

## 1) Criar 2 usuarios no Supabase Auth (A e B)

No Dashboard:
1. Authentication -> Users -> Add user
2. Crie:
   - A: `a_teste@exemplo.com` / senha forte
   - B: `b_teste@exemplo.com` / senha forte

---

## 2) Obter UUID (id) do usuario A e B

No SQL Editor:

```sql
select id, email, created_at
from auth.users
where email in ('a_teste@exemplo.com', 'b_teste@exemplo.com')
order by created_at desc;
```

Anote:
- `<UUID_A>`
- `<UUID_B>`

---

## 3) Criar uma pasta e conversa do usuario A (SQL Editor)

```sql
begin;
set local role authenticated;
set local "request.jwt.claims" = '{"sub":"<UUID_A>","role":"authenticated"}';

insert into public.folders (user_id, name, language)
values ('<UUID_A>', 'Pasta A', 'pt-BR')
returning id;

-- Copie o id retornado para <FOLDER_A>

insert into public.conversations (user_id, folder_id, title)
values ('<UUID_A>', '<FOLDER_A>', 'Conversa A')
returning id;

-- Copie o id retornado para <CONV_A>
commit;
```

---

## 4) Criar mensagens e documentos do usuario A

```sql
begin;
set local role authenticated;
set local "request.jwt.claims" = '{"sub":"<UUID_A>","role":"authenticated"}';

insert into public.messages (user_id, folder_id, conversation_id, role, content)
values ('<UUID_A>', '<FOLDER_A>', '<CONV_A>', 'user', 'Ola do A')
returning id;

insert into public.uploads (user_id, folder_id, storage_path, original_filename, mime_type, size_bytes)
values ('<UUID_A>', '<FOLDER_A>', 'uploads/a.txt', 'a.txt', 'text/plain', 12)
returning id;

-- Copie o id retornado para <UPLOAD_A>

insert into public.documents (user_id, folder_id, upload_id, title, source, status)
values ('<UUID_A>', '<FOLDER_A>', '<UPLOAD_A>', 'Doc A', 'upload', 'ready')
returning id;

-- Copie o id retornado para <DOC_A>

insert into public.chunks (user_id, folder_id, document_id, chunk_index, content)
values ('<UUID_A>', '<FOLDER_A>', '<DOC_A>', 0, 'Chunk do A');

commit;
```

---

## 5) Validar que o usuario A enxerga apenas seus dados

```sql
begin;
set local role authenticated;
set local "request.jwt.claims" = '{"sub":"<UUID_A>","role":"authenticated"}';

select id, name from public.folders;
select id, title from public.conversations;
select id, content from public.messages;
select id, title from public.documents;
select id, content from public.chunks;
select id, storage_path from public.uploads;

commit;
```

Esperado: apenas registros do A.

---

## 6) Validar que o usuario B nao enxerga dados do A

```sql
begin;
set local role authenticated;
set local "request.jwt.claims" = '{"sub":"<UUID_B>","role":"authenticated"}';

select id, name from public.folders;
select id, title from public.conversations;
select id, content from public.messages;
select id, title from public.documents;
select id, content from public.chunks;
select id, storage_path from public.uploads;

commit;
```

Esperado: resultado vazio (ou apenas dados do B, se existirem).

---

## 7) B tenta acessar pasta/conversa do A (deve falhar)

```sql
begin;
set local role authenticated;
set local "request.jwt.claims" = '{"sub":"<UUID_B>","role":"authenticated"}';

-- Tentativa de inserir conversa usando pasta do A
insert into public.conversations (user_id, folder_id, title)
values ('<UUID_B>', '<FOLDER_A>', 'Invasao');

rollback;
```

Esperado: erro de RLS (violacao de policy).

---

## 8) B tenta atualizar registro do A (deve falhar)

```sql
begin;
set local role authenticated;
set local "request.jwt.claims" = '{"sub":"<UUID_B>","role":"authenticated"}';

update public.folders
set name = 'Pasta A hack'
where id = '<FOLDER_A>';

rollback;
```

Esperado: 0 rows updated ou erro de policy.

---

## 9) Teste rapido via API (opcional, PostgREST)

Use o endpoint do seu projeto Supabase e um JWT valido:
- URL base: `<INSIRA_URL_AQUI>`
- Anon key: `<INSIRA_ANON_KEY_AQUI>`
- JWT do usuario A: `<INSIRA_JWT_AQUI>`

### 9.1) 401 sem token

```bash
curl -i "<INSIRA_URL_AQUI>/rest/v1/folders" \
  -H "apikey: <INSIRA_ANON_KEY_AQUI>"
```

Esperado: `401`.

### 9.2) 200 com token (A)

```bash
curl -i "<INSIRA_URL_AQUI>/rest/v1/folders?select=id,name" \
  -H "apikey: <INSIRA_ANON_KEY_AQUI>" \
  -H "Authorization: Bearer <INSIRA_JWT_AQUI>"
```

Esperado: `200` com apenas registros do usuario A.

---

## 10) Conclusao

Se todos os passos passaram, o RLS esta isolando corretamente por usuario e pasta.
