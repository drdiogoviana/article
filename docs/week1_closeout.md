# Fechamento — Semana 01 (05 a 11/Jan/2026)

| Item | Meta Semana 01 | Status | Evidencias |
| --- | --- | --- | --- |
| 9.1.1 | 100% | CONCLUIDO | `/workspace/docs/architecture.md`, `/workspace/docs/backlog.md`, `/workspace/docs/ADR-001.md` |
| 9.1.2 | 70% | PARCIAL | `/workspace/docs/sql/001_init_schema_rls.sql`, `/workspace/docs/sql/rls_manual_tests.md` |
| 9.2.1 | 60% | PARCIAL | `/workspace/docs/sql/001_init_schema_rls.sql`, `/workspace/docs/sql/supabase_apply_steps.md` |
| 9.2.3 | 30% | PARCIAL | `/workspace/docs/sql/rls_manual_tests.md`, `/workspace/docs/sql/supabase_apply_steps.md` |

## Evidencias

- `/workspace/docs/architecture.md`
- `/workspace/docs/backlog.md`
- `/workspace/docs/ADR-001.md`
- `/workspace/docs/sql/001_init_schema_rls.sql`
- `/workspace/docs/sql/rls_manual_tests.md`
- `/workspace/docs/sql/supabase_apply_steps.md`

## Comandos executaveis (sem segredos)

```bash
ss -ltnp | awk 'NR==1 || /:80 |:443 |:9001 |:8000 /'
```

```bash
curl -sS -o /dev/null -w "health=%{http_code}\n" http://127.0.0.1:9001/health
```

- Rodar o script de teste RLS com usuarios existentes conforme `docs/sql/rls_manual_tests.md`.

## Escopo fora da Semana 01

- Hardening do rag-agent pendente (restricao a localhost e/ou proxy com allowlist/autenticacao).
