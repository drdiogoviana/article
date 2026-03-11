# Coverage 9.2.3 (RLS)

Fonte: docs/sql/001_init_schema_rls.sql, docs/sql/9.2.3_verify_rls_and_ab_tests.sql, docs/sql/9.2.3_verify_rls_and_ab_tests_extended.sql, docs/sql/9.2.3_supabase_sql_editor_pack.md, docs/evidence/9.2.3_week02_evidence.md

## Sumario
- Schema tables detectadas: chunks, conversations, documents, folders, jobs, messages, uploads
- pg_class query presente: sim
- pg_policies query presente: sim
- Evidencia possui secao pg_class: sim
- Evidencia possui secao pg_policies: sim
- Extended cobre todas as tabelas: sim

## Checklist por tabela
### folders
- Existe no schema: sim
- RLS habilitado checado (pg_class inclui tabela): sim
- Policies listadas (pg_policies inclui tabela): sim
- Testes/acoes citam a tabela: sim
- Evidencia contem saida pg_class: sim
- Evidencia contem saida pg_policies: sim
- Evidencia contem teste/ataque relacionado: sim

### conversations
- Existe no schema: sim
- RLS habilitado checado (pg_class inclui tabela): sim
- Policies listadas (pg_policies inclui tabela): sim
- Testes/acoes citam a tabela: sim
- Evidencia contem saida pg_class: sim
- Evidencia contem saida pg_policies: sim
- Evidencia contem teste/ataque relacionado: sim

### messages
- Existe no schema: sim
- RLS habilitado checado (pg_class inclui tabela): sim
- Policies listadas (pg_policies inclui tabela): sim
- Testes/acoes citam a tabela: sim
- Evidencia contem saida pg_class: sim
- Evidencia contem saida pg_policies: sim
- Evidencia contem teste/ataque relacionado: sim

### uploads
- Existe no schema: sim
- RLS habilitado checado (pg_class inclui tabela): sim
- Policies listadas (pg_policies inclui tabela): sim
- Testes/acoes citam a tabela: sim
- Evidencia contem saida pg_class: sim
- Evidencia contem saida pg_policies: sim
- Evidencia contem teste/ataque relacionado: sim

### documents
- Existe no schema: sim
- RLS habilitado checado (pg_class inclui tabela): sim
- Policies listadas (pg_policies inclui tabela): sim
- Testes/acoes citam a tabela: sim
- Evidencia contem saida pg_class: sim
- Evidencia contem saida pg_policies: sim
- Evidencia contem teste/ataque relacionado: sim

### chunks
- Existe no schema: sim
- RLS habilitado checado (pg_class inclui tabela): sim
- Policies listadas (pg_policies inclui tabela): sim
- Testes/acoes citam a tabela: sim
- Evidencia contem saida pg_class: sim
- Evidencia contem saida pg_policies: sim
- Evidencia contem teste/ataque relacionado: sim

### jobs
- Existe no schema: sim
- RLS habilitado checado (pg_class inclui tabela): sim
- Policies listadas (pg_policies inclui tabela): sim
- Testes/acoes citam a tabela: sim
- Evidencia contem saida pg_class: sim
- Evidencia contem saida pg_policies: sim
- Evidencia contem teste/ataque relacionado: sim
