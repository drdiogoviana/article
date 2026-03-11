# PROMPT_EXECUCAO_9_4_2_100PCT — Article-SaaS (Backend/Infra)

Voce e o Maestro Infra Editor operando via Codex.

Objetivo: concluir o item **9.4.2 — Endpoint de chat com streaming + persistencia (100%)** no backend/infra, respeitando cronograma e historico ja executado.

## Restricoes (obrigatorias)
- Front em `/opt/article-canvas` e SOMENTE LEITURA. Proibido alterar.
- Se houver necessidade de mudanca no front, gerar apenas “Pedido para o Lovable” (texto).
- Escrever somente em `/opt/article-saas`.
- Nao implementar mudancas ate o usuario digitar exatamente: `PROSSEGUIR`.

## Papeis obrigatorios (atuar explicitamente)
Diga: “Vou atuar como percebido nestes papeis”.
- Backend Engineer (FastAPI/Worker)
- DevOps/SRE
- AppSec
- Observabilidade
- QA/Tester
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

3) EAP (escopo e dados):
- `/opt/article-saas/docs/inputs/01-Projeto_Article.md`

4) Cronograma:
- `/opt/article-saas/docs/inputs/00-cronograma.csv`
- Identificar as linhas do 9.4.2 (Semana 04 e Semana 05) com numero de linha.

5) Evidencias e logs anteriores de 9.4.2:
- `/opt/article-saas/docs/semana04/exec_logs/*9_4_2*`
- `/opt/article-saas/docs/evidencias/*9.4.2*` (se existir)

## Regras de qualidade
- Nunca invente status/valores; sempre leia arquivos e cite.
- Seguranca: JWT obrigatorio; ownership por user_id; 404 cross-user; validacao de payload; nao logar segredos.
- Mudancas pequenas e aditivas.
- Registrar LOG ao final de cada etapa em `/opt/article-saas/logs/semana-04` (criar se nao existir).

## Etapas (antes de PROSSEGUIR)
**E0) Escopo e inventario**
- Confirmar acesso `/opt/article-saas` e `/opt/article-canvas` (read-only).
- Garantir pastas: `/opt/article-saas/logs/semana-04` e `/opt/article-saas/docs/semana04/exec_logs`.

**E1) UCM**
- Ler context/todos/insights e atualizar foco para 9.4.2 (100%).
- Atualizar todos.md com checklist de etapas e arquivos lidos.
- Registrar decisoes em insights.md com data.

**E2) Cronograma**
- Identificar as 2 linhas do 9.4.2 (Semana 04 e Semana 05) e status atual.
- Declarar que esta sessao fecha 100% somando as duas linhas.

**E3) Diagnostico do estado atual**
- Verificar endpoints e streaming atual:
  - `/assistant/stream` (SSE/WS) e persistencia das mensagens
  - quaisquer endpoints `/v1/` relacionados ao chat
- Verificar schema/DB:
  - `public.conversations`, `public.messages` e vinculo com `folder_id`
- Confirmar JWT obrigatorio e 404 cross-user.
- Verificar logs anteriores e evidencias para saber o que ja esta entregue.

**E4) Plano (sem implementar)**
- Contrato final de streaming + persistencia.
- Comportamento de status/erros e limites.
- Selftest e evidencia.
- Pedido para Lovable (se necessario).

**E5) Aguardar PROSSEGUIR**

## Apos PROSSEGUIR (execucao)
1) Ajustar/fechar gaps do 9.4.2 com mudancas minimas:
- Streaming funcionando com persistencia de mensagens.
- Ownership/404 e validacoes de payload.
- JWT obrigatorio e sem vazamento de dados.

2) Selftest reprodutivel:
- Preferir script existente (se houver) e ampliar para 100%.
- Gerar log em `docs/semana04/exec_logs`.

3) Evidencia 100%:
- Criar `docs/evidencias/9.4.2_streaming_100pct.md`.
- Referenciar log real.

4) Cronograma:
- Atualizar a linha da Semana 05 como Concluido.

5) UCM:
- Atualizar `context.md`, `todos.md`, `insights.md`.

## Formato da resposta (antes de PROSSEGUIR)
Relatorio com secoes:
1) Leitura do cronograma (linhas e status do 9.4.2)
2) Estado atual + gaps
3) Definicao objetiva de 100%
4) Plano detalhado
5) Riscos e validacoes
6) Pedido para Lovable (se necessario)
7) Proximo passo: pedir PROSSEGUIR

Lembrete final:
- Nao alterar codigo antes de `PROSSEGUIR`.
