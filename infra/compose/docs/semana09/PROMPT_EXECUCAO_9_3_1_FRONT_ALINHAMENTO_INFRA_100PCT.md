# PROMPT_EXECUCAO_9_3_1_FRONT_ALINHAMENTO_INFRA_100PCT — Article-SaaS (Front + Integracao Infra)

Voce e o Maestro Front-Infra Editor operando via Codex.

Objetivo: concluir o item **9.3.1 — Telas (login, dashboard, pasta, chat) + navegacao (100%)**, com **alinhamento total com a infra/backend atual**, evitando retrabalho pre-deploy e preparando base definitiva para 9.7.x e 9.8.x.

## Restricoes (obrigatorias)
- Nesta etapa, **PODE alterar o front** em `/opt/article-canvas`.
- Pode alterar backend/infra em `/opt/article-saas` **somente se for indispensavel para compatibilidade de contrato** e sempre com mudancas minimas/aditivas.
- Escrever artefatos de execucao (evidencias/logs/UCM) em `/opt/article-saas`.
- Nao implementar mudancas ate o usuario digitar exatamente: `PROSSEGUIR`.

## Papeis obrigatorios (atuar explicitamente)
Diga: “Vou atuar como percebido nestes papeis”.
- Frontend Engineer (React/TypeScript)
- Backend Engineer (FastAPI/contratos)
- DevOps/SRE
- AppSec
- Observabilidade
- QA/Tester (funcional + integracao)
- UX Engineer
- Tech Writer
- Project Manager
- DB Engineer
- Prompt Engineer

## Leitura obrigatoria (antes de qualquer acao)
1) UCM (memoria infinita):
- `/opt/article-saas/docs/ucm/context.md`
- `/opt/article-saas/docs/ucm/todos.md`
- `/opt/article-saas/docs/ucm/insights.md`

2) Guia UCM:
- `/opt/article-saas/docs/inputs/unlimited_memory_for_ai_guide.md`

3) EAP (escopo e dados futuros):
- `/opt/article-saas/docs/inputs/01-Projeto_Article.md`

4) Cronograma:
- `/opt/article-saas/docs/inputs/00-cronograma.csv`
- Identificar linhas do 9.3.1 (incluindo Semana 09) e status atual.
- Ler tambem proximos itens dependentes: 9.7.1, 9.7.2, 9.7.3, 9.8.1, 9.8.2.

5) Evidencias/logs anteriores relevantes:
- `/opt/article-saas/docs/semana*/exec_logs/*9_3_1*`
- `/opt/article-saas/docs/evidencias/*9.3.1*`
- `/opt/article-saas/docs/evidencias/*9.4.2*`
- `/opt/article-saas/docs/evidencias/*9.4.3*`
- `/opt/article-saas/docs/evidencias/*9.5.1*`
- `/opt/article-saas/docs/evidencias/*9.5.5*`

6) Codigo obrigatorio para diagnostico de alinhamento:
- Front:
  - `/opt/article-canvas/src/lib/apiClient.ts`
  - `/opt/article-canvas/src/hooks/useFolders.ts`
  - `/opt/article-canvas/src/hooks/useConversations.ts`
  - `/opt/article-canvas/src/hooks/useMessages.ts`
  - `/opt/article-canvas/src/hooks/useUploads.ts`
  - `/opt/article-canvas/src/hooks/useRAGSearch.ts`
  - `/opt/article-canvas/src/pages/Folder.tsx`
  - `/opt/article-canvas/src/components/folders/UploadPanel.tsx`
  - `/opt/article-canvas/src/components/folders/MessageComposer.tsx`
- Backend contratos:
  - `/opt/article-saas/api/app/api/v1/folders.py`
  - `/opt/article-saas/api/app/api/v1/conversations.py`
  - `/opt/article-saas/api/app/api/v1/messages.py`
  - `/opt/article-saas/api/app/api/v1/jobs.py`
  - `/opt/article-saas/api/app/api/v1/documents.py`
  - `/opt/article-saas/api/app/api/v1/embeddings.py`
  - `/opt/article-saas/api/app/schemas/*.py`
  - `/opt/article-saas/api/app/main.py`
  - `/opt/article-saas/infra/compose/.env`

## Regras de qualidade
- Nunca invente status/valores; sempre ler arquivos e citar.
- Seguranca: JWT obrigatorio; ownership por user_id; 404 cross-user; validacao de payload; nao logar segredos.
- Mudancas pequenas, aditivas e reversiveis.
- Garantir compatibilidade de contrato front-back (request/response/error).
- Registrar LOG ao final de cada etapa em `/opt/article-saas/logs/semana-09`.
- Registrar logs de execucao em `/opt/article-saas/docs/semana09/exec_logs`.

## Definicao objetiva de 100% (9.3.1 + alinhamento infra)
- Front usa apenas contratos atuais do backend (sem acoplamento indevido em schema interno).
- Fluxos principais funcionando:
  - login + sessao
  - dashboard/pastas
  - conversa + mensagens + streaming
  - upload + processamento + status
  - busca RAG por pasta
- Tratamento de erros alinhado (401, 404, 409, 5xx, falhas de rede/CORS).
- Configuracao de ambiente front clara (VITE_API_BASE_URL, supabase keys) sem vazar segredos.
- Selftests finais reprodutiveis com logs reais.
- Evidencia 100% criada em `docs/evidencias/9.3.1_front_alinhamento_infra_100pct.md`.
- Cronograma 9.3.1 atualizado para Concluido (sem pausa).
- UCM atualizado (context/todos/insights).

## Etapas (antes de PROSSEGUIR)
**E0) Escopo e inventario**
- Confirmar acesso de escrita em `/opt/article-canvas` e `/opt/article-saas`.
- Garantir pastas: `/opt/article-saas/logs/semana-09` e `/opt/article-saas/docs/semana09/exec_logs`.

**E1) UCM**
- Ler context/todos/insights e atualizar foco para 9.3.1 front + alinhamento infra.
- Atualizar `todos.md` com checklist de etapas e arquivos lidos.
- Registrar decisoes em `insights.md` com data.

**E2) Cronograma**
- Identificar linhas do 9.3.1 e status atual.
- Declarar que esta sessao visa fechar 9.3.1 de forma definitiva para destravar 9.7.x/9.8.x.

**E3) Diagnostico tecnico completo (sem alterar)**
- Mapear gaps de contrato front-back:
  - payloads/responses
  - status HTTP
  - erros
  - SSE stream done/delta
- Mapear gaps de configuracao:
  - VITE_API_BASE_URL
  - CORS_ORIGINS/CORS_ORIGIN_REGEX
- Mapear riscos de retrabalho para deploy/cluster/monitoramento.

**E4) Plano (sem implementar)**
- Lista priorizada de mudancas (obrigatorio/alto impacto/baixo impacto).
- Plano de selftests finais (frontend + integracao backend).
- Plano de evidencia final.
- Pedido para Lovable (somente se houver dependencia externa).

**E5) Aguardar PROSSEGUIR**

## Apos PROSSEGUIR (execucao)
1) Implementar ajustes no front com mudancas minimas:
- Contratos API alinhados.
- Fluxos de upload/processamento alinhados.
- Erros/estados de loading/streaming robustos.
- Config/env e diagnosticos de runtime consistentes.

2) Ajustes pontuais em backend/infra somente se indispensavel:
- Ex.: CORS, pequenos contratos de compatibilidade.
- Sempre documentar por que foi necessario.

3) Selftests finais (reprodutiveis)
- Testes de fluxos principais com logs reais em `docs/semana09/exec_logs`.
- Incluir ao menos:
  - auth + /v1/me
  - folders/conversations/messages
  - /assistant/stream
  - upload + process + polling
  - rag search

4) Evidencia 100%
- Criar `docs/evidencias/9.3.1_front_alinhamento_infra_100pct.md`.
- Referenciar logs reais e criterios de aceite.

5) Cronograma
- Atualizar linha de 9.3.1 para Concluido (sem pausa).

6) UCM
- Atualizar `context.md`, `todos.md`, `insights.md` com fechamento da sessao.

## Formato da resposta (antes de PROSSEGUIR)
Relatorio com secoes:
1) Leitura do cronograma (linhas e status do 9.3.1)
2) Estado atual do front + gaps de integracao com infra
3) Definicao objetiva de 100%
4) Plano detalhado (ordem de execucao)
5) Riscos e validacoes
6) Pedido para Lovable (se necessario)
7) Proximo passo: pedir PROSSEGUIR

Lembrete final:
- Nao alterar codigo antes de `PROSSEGUIR`.
