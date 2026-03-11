# Runs Supabase Persistencia Path1 (MVP) - 20260123

## Resultado
- API rebuild com psycopg concluido e container reiniciado.
- CRUD via API gravou no Supabase (contagens > 0).

## Evidencias
- Rebuild/restart API: docs/semana03/exec_logs/path1_rebuild_api_20260123_024350.log
- Health check: docs/semana03/exec_logs/path1_health_20260123_024416.log
- Selftest CRUD: docs/semana03/exec_logs/9_4_1_selftest_20260123_024639.log
- Contagens Supabase: docs/semana03/exec_logs/supabase_counts_after_path1_20260123_024713.log
- Logs de erro inicial (UUID): docs/semana03/exec_logs/path1_api_logs_20260123_024549.log

## Observacoes
- O selftest foi ajustado para usar UUID no subject do JWT (compatível com schema UUID do Supabase).
- As tabelas possuem RLS habilitado, mas o Path1 nao depende de RLS.

## Criterios de aceite
- CRUD grava no Supabase e permanece apos restart (parcialmente validado via contagens).
