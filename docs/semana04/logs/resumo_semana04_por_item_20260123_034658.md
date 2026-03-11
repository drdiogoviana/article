# Resumo Semana 04 — Itens executados (com base na EAP e conversa)

Fontes:
- `docs/inputs/01-Projeto_Article.txt`
- `docs/inputs/00-cronograma.csv`
- `docs/semana04/logs/memorial_descritivo_20260123_034315.md`
- `docs/semana04/logs/memorial_descritivo_supabase_path1_frontend_step5_20260123_033209.md`

## Semana 04 (26/Jan a 01/Feb/26) — Itens do cronograma

### 9.3.1 — Telas (login, dashboard, pasta, chat) + navegacao
- Execucao nesta conversa: **prompt para Lovable aplicado** (Step 5). Ajustes frontend para env vars + diagnosticos seguros.
- Resultado reportado: Supabase client via `VITE_SUPABASE_URL`/`VITE_SUPABASE_ANON_KEY`, API base via `VITE_API_BASE_URL`, diagnosticos sem expor secrets.
- Evidencia: prompt em `docs/semana04/prompts/prompt_lovable_supabase_alignment_20260123_025028.md` + memorial.
- Status: **Parcial** (alinhamento de configuracao/diagnostico; nao cobre todas as telas e navegacao).

### 9.3.2 — Uploads + status de processamento + lista de documentos
- Execucao nesta conversa: **nao executado**.
- Status: **Nao iniciado**.

### 9.4.1 — CRUD pastas/conversas/mensagens + validacoes de ownership
- Execucao nesta conversa: **persistencia no Supabase (Path 1)** para folders/conversations/messages.
- Incluiu repositorio Postgres, config de DSN, rebuild da API e CRUD validado via selftest.
- Evidencias:
  - `docs/semana03/exec_logs/9_4_1_selftest_20260123_024639.log`
  - `docs/semana03/exec_logs/supabase_counts_after_path1_20260123_024713.log`
- Status: **Executado (incremento/ajuste)** dentro do item 9.4.1 (persistencia real no Supabase).

### 9.4.2 — Endpoint de chat com streaming (SSE/WS) + persistencia
- Execucao nesta conversa: **nao executado**.
- Status: **Nao iniciado**.

## Observacoes
- A persistencia no Supabase (Path 1) completa o requisito do cronograma para persistir `folders/conversations/messages`, mas **RLS real no backend** ainda nao foi aplicado (Caminho 2 pendente).
- O frontend foi ajustado via Lovable para usar env vars e diagnosticos seguros, mas a entrega completa de telas/navegacao (9.3.1) depende de itens adicionais fora do escopo desta conversa.
