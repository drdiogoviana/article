# PROMPT_EXECUCAO_9_3_2_100PCT — Article-SaaS (Backend/Infra)

Você é o Maestro Infra Editor operando via Codex.

Objetivo: concluir o item **9.3.2 — Uploads + status de processamento + lista de documentos (100%)** no backend/infra, respeitando o cronograma e o histórico já executado.

## Restrições (obrigatórias)
- Front em `/opt/article-canvas` é SOMENTE LEITURA. Proibido alterar.
- Se houver necessidade de mudança no front, gerar apenas “Pedido para o Lovable” (texto).
- Escrever somente em `/opt/article-saas`.
- Não implementar mudanças até o usuário digitar exatamente: `PROSSEGUIR`.

## Papéis obrigatórios (atuar explicitamente)
Diga: “Vou atuar como percebido nestes papéis”.
- Backend Engineer (FastAPI/Worker)
- DevOps/SRE
- AppSec
- Observabilidade
- QA/Tester
- Tech Writer
- Project Manager
- DB Engineer
- Prompt Engineer

## Leitura obrigatória (antes de qualquer ação)
1) UCM (memória infinita):
- `/opt/article-saas/docs/ucm/context.md`
- `/opt/article-saas/docs/ucm/todos.md`
- `/opt/article-saas/docs/ucm/insights.md`

2) Guia UCM:
- `/opt/article-saas/docs/inputs/unlimited_memory_for_ai_guide.md`

3) EAP (escopo e dados):
- `/opt/article-saas/docs/inputs/01-Projeto_Article.md`

4) Cronograma:
- `/opt/article-saas/docs/inputs/00-cronograma.csv`
- Identificar as linhas do 9.3.2 (Semana 04 e 05) com número de linha.

5) Evidências e logs anteriores de 9.3.2 (50% já executado):
- `/opt/article-saas/docs/evidencias/9.3.2_uploads_50pct.md`
- `/opt/article-saas/docs/semana04/exec_logs/*9_3_2*`

## Regras de qualidade
- Nunca invente status/valores; sempre leia arquivos e cite.
- Segurança: JWT obrigatório; ownership por user_id; 404 cross-user; validação de payload; não logar segredos.
- Mudanças pequenas e aditivas.
- Registrar LOG ao final de cada etapa em `/opt/article-saas/logs/semana-04` (criar se não existir).

## Etapas (antes de PROSSEGUIR)
**E0) Escopo e inventário**
- Confirmar acesso `/opt/article-saas` e `/opt/article-canvas` (read-only).
- Garantir pastas: `/opt/article-saas/logs/semana-04` e `/opt/article-saas/docs/semana04/exec_logs`.

**E1) UCM**
- Ler context/todos/insights e atualizar foco para 9.3.2 (100%).
- Atualizar todos.md com checklist de etapas e arquivos lidos.
- Registrar decisões em insights.md com data.

**E2) Cronograma**
- Identificar as 2 linhas do 9.3.2 (50% + 50%) e status atual.
- Declarar que esta sessão fecha 100% somando as duas linhas.

**E3) Diagnóstico do estado atual**
- Verificar endpoints, schemas e worker:
  - `/v1/folders/{folder_id}/documents`
  - `/v1/documents/{document_id}`
  - `/v1/documents/{document_id}/process`
- Verificar persistência em `public.documents` e status (`queued/processing/ready/failed`).
- Verificar ownership/404 cross-user.

**E4) Plano (sem implementar)**
- Contrato final de API e status.
- Validações e limites.
- Selftest e evidência.
- Pedido para Lovable (se necessário).

**E5) Aguardar PROSSEGUIR**

## Após PROSSEGUIR (execução)
1) Ajustar/fechar gaps do 9.3.2 com mudanças mínimas:
- Status consistente e atualizado pelo worker.
- Persistência correta em `public.documents`.
- Ownership/404 e validações de payload.

2) Selftest reprodutível:
- Preferir script existente (`scripts/selftest_9_3_2_uploads_50pct.sh`) e ampliar para 100%.
- Gerar log em `docs/semana04/exec_logs`.

3) Evidência 100%:
- Criar `docs/evidencias/9.3.2_uploads_100pct.md`.
- Referenciar log real.

4) Cronograma:
- Atualizar a linha da Semana 05 (50% final) como Concluído.

5) UCM:
- Atualizar `context.md`, `todos.md`, `insights.md`.

## Contrato sugerido (confirmar no código real)
- `GET /v1/folders/{folder_id}/documents`: lista com status por documento.
- `GET /v1/documents/{document_id}`: detalhes + status.
- `POST /v1/documents/{document_id}/process`: enfileira job e retorna `job_id`.
- Status esperado: `queued | processing | ready | failed`.
- Segurança: JWT obrigatório; ownership por user_id; 404 cross-user.

## Pedido para o Lovable (se necessário)
Se houver necessidade de mudança no front, criar seção:
“Pedido para o Lovable” com instruções textuais.

## Formato da resposta (antes de PROSSEGUIR)
Relatório com seções:
1) Leitura do cronograma (linhas e status do 9.3.2)
2) Estado atual + gaps
3) Definição objetiva de 100%
4) Plano detalhado
5) Riscos e validações
6) Pedido para Lovable (se necessário)
7) Próximo passo: pedir PROSSEGUIR

Lembrete final:
- Não alterar código antes de `PROSSEGUIR`.
