Insights (com datas)
- 2026-01-23: 00-cronograma.csv indica SEMANA 04 com itens 9.3.1 (Em Andamento, 50% semana, acumulado 100), 9.3.2 (pendente, 50% semana, acumulado 50), 9.4.1 (Em Andamento, 20% semana, acumulado 100), 9.4.2 (pendente, 40% semana, acumulado 40).
- 2026-01-23: 01-Projeto_Article.md reforça prioridades de segurança (RLS + validações backend + rate limit) e fluxo de upload/worker/chat com streaming; riscos críticos incluem isolamento multi-tenant e exposição de storage.
- 2026-01-23: 02-Semana_01.md registra stack com FastAPI + Docker Compose + Caddy; API exposta em 127.0.0.1:9001, /health público, /v1/me protegido; RLS e testes A/B concluídos; compose e backups documentados.
- 2026-01-23: 03-Semana_02.md define metas: fechar 9.2.1 (JWT), avançar 9.2.3 (RLS), iniciar 9.4.1 (CRUD), iniciar 9.2.4 (rate limit/logs), e concluir 9.1.2 (setup). Há evidências de ajustes em /internal/ping com token interno e /v1/ping somente JWT.
- 2026-01-23: 04-Semana_03.md direciona foco em fechar 9.2.4 (rate limit/quotas/logs) e traz prática de logs de execução; evidências mostram endpoints CRUD expostos no OpenAPI e smoke em /health.
- 2026-01-23: 05-Semana_04_a.md registra execução do Caminho 1 (persistência em Supabase) para folders/conversations/messages, criação de prompt para Lovable e organização de logs em semana04; pendências declaradas: Caminho 2 (RLS real) e itens Semana 04 como 9.3.2 (uploads) e 9.4.2 (streaming).
- 2026-01-23: Selftest 9.4.1 reexecutado com sucesso e evidência 100% criada em /opt/article-saas/docs/evidencias/9.4.1_crud_100pct.md.
- 2026-01-26: Foco da sessão mudou para antecipar 9.5.1 (Semana 05 — 50%) como fundação para destravar 9.3.2; nenhuma mudança de infra/backend será implementada até PROSSEGUIR.
- 2026-01-26: 00-cronograma.csv contém 2 linhas para 9.5.1 (linhas 23 e 24): Semana 05 (50% semana / 50% acumulado) e Semana 06 (50% semana / 100% acumulado), tarefa "Fila + retries + rastreio de jobs + status".
- 2026-01-26: infra/compose/docker-compose.yml define apenas services codex, redis e api; não há worker dedicado ainda, então 9.5.1 exigirá adicionar serviço de worker e armazenamento de status (Postgres/Supabase ou Redis com TTL).
- 2026-01-26: Implementado MVP 9.5.1 com endpoints /v1/jobs e worker via Redis (fila + status + retries básicos) e compose atualizado para serviço worker.
- 2026-01-26: Selftest criado (scripts/selftest_9_5_1_jobs.sh) e evidência inicial em docs/evidencias/9.5.1_jobs_50pct.md; execução do selftest ainda pendente.
- 2026-01-26: Selftest 9.5.1 executado com sucesso; log em /opt/article-saas/docs/semana05/exec_logs/9_5_1_jobs_20260126_163920.log.
- 2026-01-26: Evolução 9.5.1: Redis permanece como fila, mas o status/histórico de jobs agora é persistido no Supabase/Postgres em public.jobs; API mapeia status DB 'running' para 'processing' no contrato externo.
- 2026-01-26: Cronograma atualizado indica Semana 04 com 9.3.2 (Uploads + status + lista) ainda sem Status; recomendação de próximo item é fechar 9.3.2 (Semana 04 — 50%) aproveitando jobs persistidos em public.jobs.

- 2026-01-27: Sessão retomada; E0 log exigiu permissão escalada; UCM atualizado para foco 9.3.2 (Semana 04 — 50%).

- 2026-01-27: Planejado 9.3.2 (Semana 04 — 50%): endpoints /v1/folders/{folder_id}/documents, /v1/documents/{document_id}, /v1/documents/{document_id}/process; status via public.documents.status atualizado pelo worker/jobs.

- 2026-01-27: 9.3.2 (Semana 04 — 50%) concluído. Endpoints /v1/folders/{folder_id}/documents, /v1/documents/{document_id}, /v1/documents/{document_id}/process; selftest ok (log: /opt/article-saas/docs/semana04/exec_logs/9_3_2_uploads_20260127_005119.log) e evidência em /opt/article-saas/docs/evidencias/9.3.2_uploads_50pct.md.
- 2026-02-25: Sessao iniciada para fechar 9.3.2 (Semana 05 — 50%) e completar 100%; foco em selftest com upload real no Storage, evidencia 100% e cronograma atualizado.
- 2026-02-25: 9.3.2 (Semana 04/05 — 100%) concluido. Selftest com upload real no Storage executado (log: /opt/article-saas/docs/semana04/exec_logs/9_3_2_uploads_100pct_20260225_030644.log) e evidencia criada em /opt/article-saas/docs/evidencias/9.3.2_uploads_100pct.md. Cronograma linha Semana 05 marcada como Concluido.

- 2026-01-28: UCM atualizado para foco 9.5.2 (Semana 06 — 100- 2026-01-28: UCM atualizado para foco 9.5.2 (Semana 06 — 100%); logs de semana-06 e exec_logs garantidos; nenhuma implementação antes de PROSSEGUIR.
- 2026-01-28: Cronograma confirma 9.5.2 na Semana 06 (linha 25 do CSV) — PDF -> texto, 100% semana e acumulado.
- 2026-01-28: Worker `document_ingest` está stub; `public.documents` não tem `content_text/metadata/error` e precisa migração aditiva.
- 2026-01-28: Front usa Supabase direto para uploads/documents e enfileira jobs via `/v1/jobs`; polling atualiza status no client.
- 2026-01-28: Plano 9.5.2 define extração com `pypdf`, limites (bytes/timeout) e metadados mínimos persistidos.
- 2026-01-28: Criada migração 002_documents_text.sql (content_text, metadata, error) e adicionadas envs SUPABASE_SERVICE_ROLE_KEY, PDF_MAX_BYTES, PDF_TIMEOUT_SECONDS.
- 2026-01-28: Worker `document_ingest` implementado com download via service role e extração por `pypdf`, persistindo texto + metadados e erro sanitizado.
- 2026-01-28: Selftest 9.5.2 e evidência criados; execução do selftest pendente por depender de Storage/credenciais.
- 2026-01-28: Selftest 9.5.2 executado com sucesso (rodado pelo Codex); log: docs/semana06/exec_logs/9_5_2_pdf_to_text_20260128_014108.log
- 2026-01-28: Criado prompt de execução 9.5.4 (chunking + embeddings + pgvector) em docs/semana06/PROMPT_REVISADO_9_5_4_SEMANA06_100PCT.md
- 2026-01-28: UCM atualizado para foco 9.5.2 (Semana 06 — 100%); logs de semana-06 e exec_logs garantidos; nenhuma implementação antes de PROSSEGUIR.
- 2026-01-28: UCM atualizado para foco 9.5.4 (Semana 06 — 100%): chunking + embeddings + indexação (pgvector); nenhuma implementação antes de PROSSEGUIR.
- 2026-01-28: Implementado 9.5.4 (chunking + embeddings + pgvector) com job document_embed, endpoint /v1/documents/{id}/reindex, stores de chunks e envs de limites; selftest 9.5.4 criado e pendente de execução.
- 2026-01-28: Selftest 9.5.4 executado (log 9_5_4_chunking_embeddings_20260128_044147.log); chunks gerados com embeddings. Check cross-user retornou 401 por JWT inválido — precisa token válido para validar 404.
- 2026-01-28: Batch com arquivos válidos (pdf/txt/csv/docx/odt/xlsx/ods/pptx/odp) executado; validação cross-user retornou 404 com JWT válido; logs em 9_5_4_batch_valid_files_20260128_044803.log, 9_5_4_batch_valid_files_20260128_045221.log (parciais) e 9_5_4_batch_valid_files_20260128_045924.log (concluído pptx/odp).
- 2026-01-28: Iniciada preparacao do 9.5.5 (RAG por pasta). Cronograma tem 2 linhas para 9.5.5 (Semana 07 50% e Semana 08 50%); objetivo e entregar 100% somando ambas.
- 2026-01-28: Prompt de execucao do 9.5.5 criado em /opt/article-saas/docs/semana07/PROMPT_REVISADO_9_5_5_SEMANA07_08_100PCT.md (inclui contrato de RAG search e integracao com assistant/stream + pedido para Lovable).
- 2026-01-29: Início da sessão 9.5.5; E0 concluído (escopo/pastas). UCM revisado e re-alinhado para 9.5.5; sem mudanças de código até o usuário digitar PROSSEGUIR.
- 2026-01-29: 00-cronograma.csv confirma 9.5.5 em 2 linhas: linha 28 (Semana 07: 50% semana / 50% acumulado) e linha 29 (Semana 08: 50% semana / 100% acumulado), tarefa 'RAG por pasta (busca vetorial + contexto)'; marco da Semana 08: 1/mar./2026.
- 2026-01-29: Revalidação E3 concluída (modelo correto). Confirmados: public.chunks com ivfflat, endpoint /assistant/stream ativo, front chama /assistant/stream; log 9.5.4 indica chunks+embeddings. Logs E0–E3 reemitidos no formato exigido em /logs/semana-07.
- 2026-01-29: E4 planejado: contrato RAG por pasta (/v1/folders/{folder_id}/rag/search) + RAG no assistant/stream; retrieval pgvector com filtro user_id+folder_id; limites RAG_*; prompt com citações [doc_id:chunk_index]; selftest 9.5.5 e evidência definidos.
- 2026-01-29: Implementado 9.5.5 (RAG por pasta): endpoint /v1/folders/{folder_id}/rag/search, integração no /assistant e /assistant/stream com contexto e fontes, envs RAG_* adicionadas, selftest + evidência criados.
- 2026-01-30: 9.5.5 finalizado: RAG por pasta ativo, OpenAI provider em uso, autoprocess habilitado; selftest ok (log 9_5_5_rag_por_pasta_20260129_230945.log). Jobs travados foram reencaminhados e chunks gerados (423).
- 2026-02-20: Sessao iniciada para 9.5.1 (Semana 05/06 — 100%); UCM atualizado para foco em fila+retries+status; nenhuma implementacao antes de PROSSEGUIR.
- 2026-02-20: 9.5.1 (100%) em execucao: selftest atualizado para escrever em docs/semana06/exec_logs e novos cenarios (missing job, invalid type, payload_too_large); execucao bloqueada por falta de SUPABASE_JWT_SECRET ou SUPABASE_URL/SUPABASE_JWT_ISSUER.
- 2026-02-20: Selftest 9.5.1 executado com sucesso; log: /opt/article-saas/docs/semana06/exec_logs/9_5_1_jobs_20260220_113357.log.
- 2026-02-25: Sessao iniciada para fechar 9.4.2 (Semana 04 + Semana 08 = 100%). Endpoint SSE /v1/conversations/{conversation_id}/assistant/stream confirmado com eventos delta/done e persistencia do assistant via public.messages; evidencia anterior 40% em docs/evidencias/9.4.2_stream_40pct.md.
- 2026-02-25: Selftest 9.4.2 executado com sucesso (log: /opt/article-saas/docs/semana04/exec_logs/9_4_2_stream_20260225_041034.log) e evidencia 100% criada em /opt/article-saas/docs/evidencias/9.4.2_streaming_100pct.md. Cronograma Semana 08 do 9.4.2 marcado como Concluido.
- 2026-02-27: Selftest 9.4.2 reexecutado (log: /opt/article-saas/docs/semana04/exec_logs/9_4_2_stream_20260227_212416.log) e evidencia 100% atualizada com a data de hoje.

- 2026-03-02: Sessao 9.4.3 iniciada (Semana 09 — 100- 2026-03-02: Sessao 9.4.3 iniciada (Semana 09 — 100%). Confirmadas linhas 15 e 22 do cronograma; provider LLM abstrato existe (mock/openai) e LLMService usado por /assistant, /assistant/stream e /embeddings. Pastas de logs semana-09 e exec_logs semana09 criadas; sem mudanças de codigo ainda.
- 2026-03-02: Selftest 9.4.3 100% (semana09) falhou por falta de JWT nao-interativo (get_supabase_token.py requer /dev/tty). Necessario fornecer JWT_A/JWT_B ou outra forma nao-interativa.
- 2026-03-02: 9.4.3 (Semana 09 — 100%) concluído. Selftest 100% executado (chat + embeddings + stream) com log em docs/semana09/exec_logs/9_4_3_llm_provider_100pct_20260302_224255.log; evidência criada em docs/evidencias/9.4.3_llm_provider_100pct.md; cronograma atualizado como Concluído.

- 2026-03-11: Sessao 9.3.1 iniciada e fechada (100%) com foco em alinhamento Front+Infra para destravar 9.7.x/9.8.x.
- 2026-03-11: Front ajustado para compatibilidade de contrato: /v1/me normalizado (sub->user_id), Message com campos opcionais reais do backend, bloqueio de envio durante stream e uso de AbortSignal nas listagens.
- 2026-03-11: useUploads removeu update direto de status em public.documents durante polling; status final passa pela API de jobs para reduzir acoplamento indevido no cliente.
- 2026-03-11: Infra CORS atualizada em /opt/article-saas/infra/compose/.env com CORS_ORIGINS=https://article.drdiogoviana.com.br.
- 2026-03-11: Selftests 9.3.1 executados com sucesso (auth/me, CRUD, streaming, upload/process, rag/search). Logs em docs/semana09/exec_logs com prefixo 9_3_1_front_infra_*.
- 2026-03-11: Evidência 100% criada em docs/evidencias/9.3.1_front_alinhamento_infra_100pct.md e cronograma (linha 9.3.1 Semana 09) marcado como Concluído.
