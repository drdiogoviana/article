-- 9.2.3_verify_rls_and_ab_tests.sql (SQL Editor - single run)
-- Execute após aplicar docs/sql/001_init_schema_rls.sql
-- Observação: o SQL Editor pode rodar como admin; para testar RLS use `set local role authenticated`
-- e `request.jwt.claims`. Se `set local role authenticated` falhar, o teste pode não refletir RLS.
-- Nota: este script evita depender de session settings entre execuções.

-- =========================================================
-- B) Verificar RLS habilitado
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

-- =========================================================
-- C) Listar policies
-- =========================================================
select schemaname, tablename, policyname, roles, cmd
from pg_policies
where schemaname = 'public'
  and tablename in (
    'folders','conversations','messages','uploads','documents','chunks','jobs'
  )
order by tablename, policyname;

-- =========================================================
-- D) Teste A/B (um unico run; sem dependencias de session)
-- =========================================================
begin;
set local role authenticated;

-- Usuario A: cria dados
select set_config(
  'request.jwt.claims',
  json_build_object('sub', gen_random_uuid()::text, 'role', 'authenticated')::text,
  true
);

create temp table tmp_folder(id uuid) on commit drop;

with f as (
  insert into public.folders (user_id, name, language)
  values (auth.uid(), 'Pasta A (evidencia)', 'pt-BR')
  returning id
)
insert into tmp_folder(id)
select id from f;

select auth.uid() as uid_a, count(*) as folders_a
from public.folders;

-- Usuario B: tenta acessar/alterar
select set_config(
  'request.jwt.claims',
  json_build_object('sub', gen_random_uuid()::text, 'role', 'authenticated')::text,
  true
);

select auth.uid() as uid_b;
select count(*) as folders_b from public.folders;

DO $$
BEGIN
  update public.folders
  set name = 'HACKED'
  where id = (select id from tmp_folder);
EXCEPTION WHEN others THEN
  NULL;
END $$;

select
  case
    when exists (select 1 from public.folders where name = 'HACKED') then 'UNEXPECTED_SUCCESS'
    else 'expected_failure'
  end as attack_update_result;

rollback;
