# Prompt para Lovable — Integrar Chat com Streaming SSE (sem mudar backend)

## Contexto
O frontend hoje apenas persiste a mensagem do usuario e lista mensagens. Precisamos integrar a resposta do assistant via **streaming SSE**.

Arquivos/pontos atuais (para orientar onde plugar):
- `src/pages/Folder.tsx` chama `sendMessage(content)`
- `src/hooks/useMessages.ts` faz `POST /v1/conversations/${conversationId}/messages` (somente user)
- `src/lib/apiClient.ts` tem `apiFetch()` que ja injeta `Authorization: Bearer <supabase_access_token>`

## Backend (ja pronto)
- Endpoint SSE: `POST {VITE_API_BASE_URL}/v1/conversations/{conversation_id}/assistant/stream`
- Headers:
  - `Authorization: Bearer <supabase_access_token>`
  - `Accept: text/event-stream`
- Eventos SSE:
  - `event: delta`
    - `data: {"token":"<string>","index":<number>}`
  - `event: done`
    - `data: {"message_id":"<uuid>","content":"<string>","finish_reason":"stop"}`

## Requisito importante
- **NAO usar EventSource** (nao permite `Authorization` header e so suporta GET). Usar `fetch()` + `ReadableStream`.

## O que implementar (minimo, cirurgico)

### 1) Criar helper de streaming SSE (ao lado do apiFetch)
- Arquivo sugerido: `src/lib/apiClient.ts`
- Nova funcao (exemplo de assinatura): `apiStreamSSE(path, { onDelta, onDone }, signal?)`

Requisitos do helper:
- Reusar base URL do `getApiBaseUrl()`/`validateApiBaseUrl()`.
- Reusar token do Supabase igual o `apiFetch()`:
  - `const { data: { session } } = await supabase.auth.getSession();`
  - usar `session.access_token` no header `Authorization`.
- Fazer `fetch(fullUrl, { method: "POST", headers: { Authorization, Accept: "text/event-stream" }, signal })`.
- Ler `response.body.getReader()` com `TextDecoder('utf-8')`.
- Parsear frames SSE separados por `\n\n`:
  - coletar `event:` e `data:`
  - para `event: delta`, fazer `onDelta(JSON.parse(data))`
  - para `event: done`, fazer `onDone(JSON.parse(data))` e encerrar.
- Nao logar tokens/segredos no console.

### 2) Plugar no fluxo real de envio (hook)
- Arquivo: `src/hooks/useMessages.ts`
- Ponto: dentro de `sendMessage()`, **logo apos** o POST do user em `/v1/conversations/${conversationId}/messages` retornar com sucesso.

Comportamento de UI recomendado:
1) Depois de persistir a mensagem do user, criar uma mensagem assistant "placeholder" no state (id temporario, role:"assistant", content:""), e atualizar incrementalmente.
2) Ao receber `delta`, concatenar `token` ao `content` do placeholder.
3) Ao receber `done`, substituir o id do placeholder por `message_id` (ou, alternativa simples: chamar `refetch()` para ressincronizar as mensagens persistidas).
4) Cancelamento: se o usuario trocar de conversa ou enviar outra mensagem, usar `AbortController` para abortar o stream anterior.

## Entregaveis
- Helper `apiStreamSSE()` implementado.
- `sendMessage()` passa a disparar stream do assistant apos salvar mensagem do user.
- UI atualiza em tempo real (deltas) e finaliza com persistencia (done + message_id).
