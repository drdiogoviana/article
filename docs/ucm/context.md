Objetivo
- Concluir o item 9.3.1 — Telas (login, dashboard, pasta, chat) + navegação (Semana 03 + Semana 09 = 100%), com alinhamento completo Front + Infra + Backend para destravar 9.7.x e 9.8.x.

O que importa
- Contratos backend usados no front sem acoplamento indevido a schema interno.
- Fluxos obrigatórios: login/sessão, dashboard/pastas, conversa+mensagens+streaming, upload+processamento+status, RAG por pasta.
- Segurança: JWT obrigatório, ownership por user_id, 404 cross-user, validação de payload, não logar segredos.
- Observabilidade: logs por etapa em logs/semana-09 e logs de execução em docs/semana09/exec_logs.

Estado final (confirmado)
- Ajustes de compatibilidade no front aplicados (`/v1/me`, tipos de mensagens, bloqueio de envio durante stream, abort signals nas listagens).
- Fluxo de upload no front com menor acoplamento indevido (sem update direto de status em `public.documents` durante polling).
- Infra CORS alinhada com `https://article.drdiogoviana.com.br` em `infra/compose/.env`.
- Selftests de integração executados com sucesso (auth/me, CRUD, streaming, upload/process, rag/search).
- Evidência 100% criada em `docs/evidencias/9.3.1_front_alinhamento_infra_100pct.md`.
- Cronograma 9.3.1 (Semana 09) atualizado para Concluído em 11/mar./2026.

Restrições de edição
- Front em /opt/article-canvas permitido.
- Backend/infra em /opt/article-saas apenas ajustes mínimos/aditivos (nesta sessão, somente CORS na infra).
- Não logar segredos (somente len/sha256 quando necessário).

Definição de pronto (9.3.1 — 100%)
- Front alinhado com contratos backend atuais.
- Fluxos principais validados por selftests com logs reais.
- Evidência 100%, cronograma e UCM atualizados.
