# Portfolio Geral — Article-SaaS (Backend/Infra)

Data do snapshot: 2026-02-21

## 1) Visao do Produto
SaaS de pastas de estudo com:
- Upload de conteudos (PDF; futuramente audio e YouTube).
- Pipeline de ingestao (extracao -> chunking -> embeddings -> indexacao).
- Chat com RAG por pasta (busca vetorial limitada ao `user_id + folder_id`).
- Multi-tenant com foco em seguranca (Supabase Auth + Postgres + RLS, validacoes no backend, rate limit e quotas).

Fonte (EAP): `docs/inputs/01-Projeto_Article.md`.

## 2) Repositorios e Restricoes
- Backend/Infra: `/opt/article-saas` (editavel).
- Front (Lovable): `/opt/article-canvas` (somente leitura por politica do projeto; qualquer ajuste vira um pedido separado para o Lovable).

## 3) Arquitetura (MVP)
Componentes principais (Docker Compose): `infra/compose/docker-compose.yml`
- `article_saas_api` (FastAPI) exposto em `127.0.0.1:9001`.
- `article_saas_worker` (worker Python) consumindo a fila.
- `article_saas_redis` (fila de jobs).
- Supabase (externo): Auth + Postgres + Storage + pgvector.

Fluxos:
- Upload/Processamento: API cria registros e enfileira job -> worker processa -> persiste resultados no Postgres (Supabase).
- Chat RAG: API recupera chunks filtrando por `user_id + folder_id` -> chama provider LLM -> persiste historico.

Fonte (arquitetura resumida): `docs/architecture.md`.

## 4) Entregas Tecnicas (com evidencias)
Evidencias (Markdown): `docs/evidencias/`

| Item | Entrega | Status | Evidencia | Selftest / Log |
| --- | --- | --- | --- | --- |
| 9.2.1 | Auth (JWT Supabase) no backend | 100% | `docs/evidencias/9.2.1_auth_jwt_100pct.md` | (ver evidencias da semana 02 em `docs/`) |
| 9.2.4 | Rate limit + quotas + logs basicos | 100% | `docs/evidencias/9.2.4_limits_audit_100pct.md` | `scripts/selftest_9_2_4_rate_limit.sh` / `scripts/selftest_9_2_4_limits.sh` |
| 9.4.1 | CRUD pastas/conversas/mensagens + ownership | 100% | `docs/evidencias/9.4.1_crud_100pct.md` | `scripts/selftest_9_4_1_crud.sh` |
| 9.4.2 | Chat com streaming (SSE) + persistencia | 40% | `docs/evidencias/9.4.2_stream_40pct.md` | `scripts/selftest_9_4_2_stream.sh` |
| 9.3.2 | Uploads + status + lista documentos | 50% | `docs/evidencias/9.3.2_uploads_50pct.md` | `docs/semana04/exec_logs/9_3_2_uploads_20260127_005119.log` |
| 9.5.1 | Fila + retries + rastreio + status (jobs) | 100% | `docs/evidencias/9.5.1_jobs_100pct.md` | `docs/semana06/exec_logs/9_5_1_jobs_20260220_113357.log` |
| 9.5.2 | PDF -> texto (extracao + limpeza + metadados) | 100% | `docs/evidencias/9.5.2_pdf_to_text_100pct.md` | `docs/semana06/exec_logs/9_5_2_pdf_to_text_20260128_014108.log` |
| 9.5.4 | Chunking + embeddings + indexacao (pgvector) | 100% | `docs/evidencias/9.5.4_chunking_embeddings_100pct.md` | `docs/semana06/exec_logs/9_5_4_chunking_embeddings_20260128_044147.log` |
| 9.5.5 | RAG por pasta (busca vetorial + contexto) | 100% | `docs/evidencias/9.5.5_rag_por_pasta_100pct.md` | `docs/semana07/exec_logs/9_5_5_rag_por_pasta_20260129_230945.log` |

Observacao: ha evidencias e logs adicionais em `docs/` (ex.: semana03/semana04/semana06/semana07).

## 5) Como Rodar (Dev)
Doc oficial: `docs/README_DEV.md`

Resumo:
1) Criar env local
```bash
cp infra/compose/.env.example infra/compose/.env
```
2) Preencher variaveis obrigatorias em `infra/compose/.env` (sem commitar).
3) Subir stack
```bash
make up
```
4) Validar saude
```bash
curl -fsS http://127.0.0.1:9001/health
```

## 6) Selftests (Reprodutibilidade)
Scripts: `scripts/`
- `scripts/selftest_9_4_1_crud.sh`
- `scripts/selftest_9_4_2_stream.sh`
- `scripts/selftest_9_5_1_jobs.sh`
- `scripts/selftest_9_5_2_pdf_to_text.sh`
- `scripts/selftest_9_5_4_chunking_embeddings.sh`
- `scripts/selftest_9_5_5_rag_por_pasta.sh`

Logs de execucao (por semana):
- `docs/semana04/exec_logs/`
- `docs/semana06/exec_logs/`
- `docs/semana07/exec_logs/`

## 7) Seguranca (Resumo)
Diretrizes e implementacoes (alto nivel):
- JWT obrigatorio no backend para endpoints autenticados (Supabase).
- Isolamento multi-tenant em 2 niveis: RLS no Postgres + validacoes de ownership no backend.
- Anti-enumeracao: recursos inexistentes ou cross-user devem responder `404`.
- Rate limit + quotas por usuario + logs basicos de auditoria.

Fonte: `docs/inputs/01-Projeto_Article.md` (Secao 3) + evidencias de itens 9.2.x.

## 8) Observabilidade (Minimo Viavel)
- Logs de operacao e selftests versionados em `docs/**/exec_logs/`.
- Jobs: logs devem carregar `job_id`, `attempt`, `max_attempts` e status (sem payloads/segredos).

## 9) Estado do Cronograma (Snapshot)
Arquivo fonte: `docs/inputs/00-cronograma.csv`
- Total de linhas: 39
- `Status=Concluido`: 23
- Linhas em aberto (Status vazio / Em Andamento / Pausa): 16

Itens em aberto por semana (conforme campo `semana` do CSV):
- Semana 08 - 23/Feb a 01/Mar/26: 9.3.2, 9.4.2, 9.5.1
- Semana 09 - 02/Mar a 08/Mar/26: 9.3.1 (Pausa), 9.4.3, 9.7.1
- Semana 10 - 09/Mar a 15/Mar/26: 9.7.2, 9.7.3 (duas linhas)
- Semana 11 - 16/Mar a 22/Mar/26: 9.8.1
- Semana 12 - 23/Mar a 29/Mar/26: 9.8.2
- Semana 13 - 30/Mar a 05/Apr/26: 9.2.2, 9.5.3
- Semana 14 - 06/Apr a 12/Apr/26: 9.6.1 (duas linhas), 9.5.3

Inconsistencias conhecidas (a revisar no cronograma):
- 9.5.1 aparece com `Status=Em Andamento` na Semana 08, mas ha evidencias e selftest indicando 100% (`docs/evidencias/9.5.1_jobs_100pct.md`).

## 10) Proximos Passos Recomendados (Menor Retrabalho / Melhor Performance)
1) Fechar 9.3.2 para 100% (uploads/status/lista) aproveitando stack de jobs ja estabilizada (9.5.1).
2) Fechar 9.4.2 (streaming) e 9.4.3 (provider abstrato) para consolidar chat.
3) Infra/operacao: 9.7.x (deploy prod, replicas/rollout, monitoramento/alertas).
4) Qualidade: 9.8.x (testes integrados, hardening final).
5) Fase 2 (para o final, conforme plano): 9.2.2 (Google OAuth), 9.5.3 (audio), 9.6.1 (YouTube).
