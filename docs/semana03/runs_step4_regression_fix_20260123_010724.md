# Runs — Step4 Regression Fix — 20260123_010724

## Contexto
- Regressao reportada: Dashboard falha ao listar /v1/folders apos criar pasta/conversa.
- Hipoteses: CORS (origins Lovable) e erro de serializacao Pydantic v2.
- Log completo: `docs/semana03/exec_logs/diag_step4_regression_20260123_010425.log`

## Evidencias (principais)
- Frontend usa endpoints:
  - `/v1/folders`
  - `/v1/folders/:folderId/conversations`
  - `/v1/conversations/:conversationId/messages`
- CORS runtime e env:
  - `CORS_ORIGIN_REGEX=^https://([a-z0-9-]+\.)*(lovable\.app|lovableproject\.com|lovable\.dev)$`
  - Preflight e GET com Origin retornaram `access-control-allow-origin` para:
    - `https://c747208a-eb27-4b09-becd-9a16c0c49252.lovableproject.com`
    - `https://id-preview--c747208a-eb27-4b09-becd-9a16c0c49252.lovable.app`
    - `https://lovable.dev`
- Fix de serializacao:
  - `api/app/schemas/folders.py` contem `model_config = ConfigDict(from_attributes=True)` em `FolderOut`.

## Acoes executadas
- Validacao de CORS e env no container API.
- Probes CORS (OPTIONS/GET) para 3 origins Lovable.
- Rebuild/recreate do service `api` via docker compose.
- Health check local OK.

## Pendencias / Passos manuais
- Fluxo autenticado (JWT) nao foi executado neste log (requer input interativo).
  Comandos sugeridos (sem imprimir token):

```bash
export JWT_A="$(./.venv/bin/python scripts/get_supabase_token.py)"
jwt_len=${#JWT_A}; jwt_sha256=$(printf '%s' "$JWT_A" | sha256sum | awk '{print $1}')

# Teste basico do fluxo
curl -sS https://apiarticle.drdiogoviana.com.br/v1/folders -H "Authorization: Bearer $JWT_A"
```

## Resultado parcial
- CORS: PASS (3 origins testadas).
- /v1/folders sem token: PASS (401 esperado + CORS headers).
- /v1/folders com token e pos-criacao: PENDENTE (requer JWT interativo).
