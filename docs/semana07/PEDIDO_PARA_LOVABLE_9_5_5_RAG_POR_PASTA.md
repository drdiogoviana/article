# Pedido para o Lovable — 9.5.5 (Semana 07/08) — RAG por pasta (busca vetorial + contexto)

Contexto:
- O backend/infra está em `/opt/article-saas`.
- O front roda no Lovable. **Não editar nada em `/opt/article-canvas`** (aqui é somente referência).

Objetivo:
- Integrar UI do front com o RAG por pasta já implementado no backend:
  - Exibir **fontes** retornadas pelo backend no SSE `done`.
  - Criar busca manual “Buscar na pasta” via endpoint dedicado.

## 1) Chat (SSE): exibir fontes quando vierem no `done`

### Endpoint (já existente)
- `POST /v1/conversations/{conversation_id}/assistant/stream`

### Eventos SSE esperados
- `event: delta` → `data: { token: string, index: number }`
- `event: done` → `data: { message_id: string, content: string, finish_reason: "stop", sources?: Source[] }`

> Observação: `sources` só vem quando o backend estiver com `RAG_DEBUG_SOURCES=true` (env do backend).

### Contrato de `sources`
```ts
type Source = {
  document_id: string;   // uuid
  chunk_index: number;   // int
  score: number;         // float (maior = mais similar)
  content: string;       // texto do chunk (pode vir truncado)
};
```

### Mudanças no front (alto nível)
1. No handler do SSE `onDone(data)`, capturar `data.sources` (quando existir).
2. Persistir as fontes no estado da mensagem do assistant (ex.: `message.sources`).
3. Renderizar um bloco “Fontes” abaixo da resposta do assistant, contendo lista de fontes com:
   - `document_id` (pode truncar para 8–12 chars no UI)
   - `chunk_index`
   - `preview` (primeiros ~160–240 chars do `content`)
4. Se `sources` não vier ou vier vazio, mostrar “Sem fontes” (ou ocultar a seção).

### UX recomendada
- Em cada fonte, permitir “expandir/colapsar” o preview.
- Mostrar score opcionalmente (ex.: “similaridade: 0.73”).

## 2) Busca manual por pasta (debug/usuário): “Buscar na pasta”

### Endpoint (novo no backend)
- `POST /v1/folders/{folder_id}/rag/search`

### Request
```json
{
  "query_text": "string (1..4000)",
  "top_k": 5
}
```

### Response
```json
{
  "items": [
    { "document_id": "uuid", "chunk_index": 0, "score": 0.12, "content": "..." }
  ]
}
```

### Mudanças no front (alto nível)
1. Adicionar uma UI “Buscar na pasta” dentro do contexto de uma pasta (`folder_id`).
2. Campo `query_text` + botão “Buscar”.
3. (Opcional) controle `top_k` (default 5; max recomendado 20).
4. Renderizar lista de resultados com os mesmos campos de `Source`.
5. Se `items` vier vazio: mostrar “Sem resultados nesta pasta”.

## 3) Tratamento de erros (obrigatório)

Para ambos endpoints:
- `401` → pedir login / sessão expirada
- `404` → “Recurso não encontrado” (anti-enumeração; pode ser cross-user)
- `409` → “Processando” (ex.: documento ainda em processamento)
- `400` → “Consulta inválida” (ex.: query muito longa)
- `5xx` → “Erro no servidor, tente novamente”

## 4) Observações de segurança/privacidade
- Não logar no front o conteúdo completo dos chunks em console (evitar vazamentos acidentais).
- Truncar previews por padrão.

## 5) Checklist de aceite (DoD)
- Chat continua funcionando via SSE (`delta` e `done`).
- Quando `done.sources` existir, as fontes aparecem na UI do chat.
- Busca manual por pasta funciona e não traz resultados de outras pastas.
- Erros 401/404/409 exibem mensagens claras.
