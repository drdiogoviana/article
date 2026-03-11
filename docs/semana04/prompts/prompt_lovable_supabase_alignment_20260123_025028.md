# Prompt para Lovable — Ajustes Frontend (Supabase + API Base)

## Contexto
- Backend FastAPI esta em /opt/article-saas e agora persiste em Supabase Postgres.
- O frontend esta em /opt/article-canvas (apenas leitura aqui). Voce deve editar somente o frontend.
- O backend espera JWT do Supabase Auth no header `Authorization: Bearer <token>`.
- Nao imprimir tokens, chaves, ou URLs completas com credenciais em logs ou UI.

## Objetivo
Deixar o frontend 100% alinhado com:
- Supabase Auth via env vars (sem hardcode de URL/chave).
- API base da FastAPI via `VITE_API_BASE_URL` (secret no Lovable).
- Diagnosticos de configuracao claros (mas sem expor segredos).

## Regras
- NAO mexer em backend.
- NAO logar tokens, chaves, ou DSNs.
- Apenas ajustar o frontend para usar env vars e exibir diagnosticos seguros.

## Tarefas (prioridade)
1) **Supabase client via env vars**
   - Em `src/integrations/supabase/client.ts`, remover valores hardcoded.
   - Usar `import.meta.env.VITE_SUPABASE_URL` e `import.meta.env.VITE_SUPABASE_ANON_KEY` (ou `VITE_SUPABASE_PUBLISHABLE_KEY` se o projeto ja usa esse nome).
   - Se qualquer um estiver ausente, mostrar erro amigavel em UI (nao crash silencioso) e orientar: "Configure VITE_SUPABASE_URL e VITE_SUPABASE_ANON_KEY nas secrets do Lovable".
   - Nunca renderizar valores reais no DOM.

2) **API Base URL**
   - Garantir que `VITE_API_BASE_URL` seja a fonte principal do endpoint da API.
   - Se ausente, exibir mensagem clara para o usuario/QA (sem tokens/segredos).
   - Confirmar que o app nao usa `SUPABASE_URL` como base da API.

3) **Diagnosticos seguros**
   - Atualizar o card de diagnostico (ex.: `RuntimeConfigCard`) para incluir:
     - Presenca de `VITE_SUPABASE_URL` e `VITE_SUPABASE_ANON_KEY` (somente ✓/✗).
     - Presenca de `VITE_API_BASE_URL`.
   - Nao exibir valores. Somente status (present/absent).

4) **Erros e UX**
   - Para 401/403: orientar login e reconectar sessao.
   - Para 5xx/timeout: mensagem clara sem detalhes sensiveis.
   - Nao logar `session.access_token` no console.

## Observacoes
- O frontend ja possui `apiClient.ts` com override local; pode manter para debug.
- O Supabase Auth gera `sub` UUID — isso alinha com o schema do banco.

## Aceite
- Build do frontend nao contem chaves hardcoded.
- App mostra alertas de configuracao quando envs faltam.
- API requests usam `VITE_API_BASE_URL` e JWT do Supabase.
