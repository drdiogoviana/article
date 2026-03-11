# Aplicar SQL no Supabase (Semana 01)

Guia direto para aplicar o arquivo `001_init_schema_rls.sql` no Supabase.

---

## 1) Onde colar e em qual ordem

1. Abra o Supabase Dashboard do projeto.
2. Acesse: SQL Editor -> New query.
3. Cole o conteudo do arquivo `docs/sql/001_init_schema_rls.sql` na ordem original (sem reordenar).
4. Clique em Run para executar o script inteiro de uma vez.

---

## 2) Alertas importantes

- Extensoes: o script usa `pgcrypto` e `vector` (pgvector). Certifique-se de que o projeto permite extensoes.
- Permissoes: execute como owner/admin do projeto para permitir `create extension`.
- Schema: o script cria tabelas no schema `public`.
- RLS: o script habilita RLS e cria policies. Nao execute com usuario final.

---

## 3) Checklist pos-aplicar

### 3.1) Tabelas criadas

```sql
select tablename
from pg_tables
where schemaname = 'public'
  and tablename in (
    'folders','conversations','messages','uploads','documents','chunks','jobs'
  )
order by tablename;
```

### 3.2) RLS habilitado

```sql
select relname, relrowsecurity
from pg_class
where relname in (
  'folders','conversations','messages','uploads','documents','chunks','jobs'
)
order by relname;
```

### 3.3) Policies existentes

```sql
select schemaname, tablename, policyname
from pg_policies
where schemaname = 'public'
  and tablename in (
    'folders','conversations','messages','uploads','documents','chunks','jobs'
  )
order by tablename, policyname;
```

---

## 4) Proximo passo: testes manuais de RLS

Siga o roteiro completo em:
- `docs/sql/rls_manual_tests.md`

No Dashboard, os menus relevantes sao:
- Authentication -> Users -> Add user (criar usuarios A e B)
- SQL Editor -> New query (executar os passos do roteiro)

---

## 5) Teste rapido via API (opcional)

Use o endpoint do seu projeto Supabase e um JWT valido:
- URL base: `<INSIRA_URL_AQUI>`
- Anon key: `<INSIRA_ANON_KEY_AQUI>`
- JWT do usuario A: `<INSIRA_JWT_AQUI>`

### 5.1) 401 sem token

```bash
curl -i "<INSIRA_URL_AQUI>/rest/v1/folders" \
  -H "apikey: <INSIRA_ANON_KEY_AQUI>"
```

### 5.2) 200 com token (A)

```bash
curl -i "<INSIRA_URL_AQUI>/rest/v1/folders?select=id,name" \
  -H "apikey: <INSIRA_ANON_KEY_AQUI>" \
  -H "Authorization: Bearer <INSIRA_JWT_AQUI>"
```
