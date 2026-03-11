# Progresso 9.2.1 — Auth (email/senha) + sessao + validacao JWT no backend — 60%

## Contexto
O Supabase emite o JWT de sessao (o estado do usuario fica no Supabase) e o backend apenas valida o JWT de forma stateless. Isso representa 60% do item porque o backend esta pronto para validar um token real, enquanto o frontend e os fluxos completos de autenticacao ainda ficam para o restante.

## Escopo entregue (checklist)
- [x] Validacao JWT do Supabase no backend via JWKS + cache
- [x] Rotas: /health publico, /v1/me protegido, /v1/ping protegido
- [x] Variaveis SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_JWT_AUD presentes no container

## Evidencias (comandos e resultado esperado)
- curl local health (200):
  - Comando: `curl -i http://127.0.0.1:9001/health`
  - Resultado esperado: HTTP 200
- curl /v1/me sem token (401):
  - Comando: `curl -i http://127.0.0.1:9001/v1/me`
  - Resultado esperado: HTTP 401
- Verificar env no container (SUPABASE_URL/ANON/AUD = OK):
  - Comando: `docker compose -f /workspace/infra/compose/docker-compose.yml exec api env | egrep 'SUPABASE_(URL|ANON_KEY|JWT_AUD)='`
  - Resultado esperado: as tres variaveis aparecem definidas
- Obter token do Supabase (login interativo) e testar /v1/me (200):
  - Comando (script interativo): `python3 /workspace/scripts/get_supabase_token.py`
  - Em seguida: `curl -i http://127.0.0.1:9001/v1/me -H "Authorization: Bearer <TOKEN>"`
  - Resultado esperado: HTTP 200
- Opcional (inspecao local do header do JWT):
  - Observacao: header do JWT mostra `alg=ES256` (sem expor o token)

## Artefatos
- `api/app/core/auth.py` (JWKS fetch/cache/verify)
- `api/app/core/config.py` (SUPABASE_* config)
- `api/app/api/v1/auth_routes.py` (/me /ping protegidos)
- `api/app/api/routes/health.py` (/health publico)

## O que ficou pendente (para completar 100%)
- Fluxos completos de login/signup/reset no frontend
- Refresh token/renovacao de sessao no client
- Hardening: rate limit, lockout, auditoria, MFA (quando aplicavel)
