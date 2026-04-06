# Runbook - Dominio apiarticle.drdiogoviana.com.br

## Contexto
- Dominio `apiarticle.drdiogoviana.com.br` termina no Caddy.
- O Caddy faz `reverse_proxy` para `127.0.0.1:9011` (API).
- A API nao expõe 8000 publicamente; apenas bind local e/ou via Caddy (443).

## Checklist Cloudflare
- Registro DNS para `apiarticle` apontando para o IP da VPS.
- Proxy (laranja) vs DNS only (cinza):
  - Se der problema de TLS/ACME, teste temporariamente em DNS only para validar a origem.
- Modo SSL/TLS recomendado: Full/Strict (apos cert valido no origin).

## Checklist VPS
- Portas 80/443 acessiveis.
- Caddy ativo.
- API respondendo local em `http://127.0.0.1:9011/health`.

## Execucao recomendada (HOST)
- Opcao A (efemera): `export APIARTICLE_AUTH_TOKEN='...'`
- Opcao B (recomendada): criar `/opt/article-saas/infra/compose/.env` com `APIARTICLE_AUTH_TOKEN=...` e `chmod 600`.
- `bash /opt/article-saas/scripts/host-smoke-apiarticle.sh`

## Passo a passo (HOST)
1) Exportar o token no ambiente (nao salvar em arquivo) ou usar `.env` no host com permissao restrita.
2) Rebuild da API (se necessario).
3) Rodar diagnostico.
4) Aplicar snippet no Caddy (gera backup timestamp).
5) Testar dominio (GET e HEAD).

## Rollback
- Restaurar um backup:
  - `cp /etc/caddy/Caddyfile.bak.YYYYMMDD-HHMMSS /etc/caddy/Caddyfile`
  - `systemctl reload caddy`

## Criterios de aceite
- GET e HEAD em `/health` retornam 200.
- `/v1/ping` retorna 200 com `Authorization: Bearer <token>` valido.
- Sem segredos no repositorio.
- API acessivel apenas via 127.0.0.1:9011 e/ou Caddy.

## Risco lateral: porta 8000 (rag-agent)
- Se houver servico expondo `0.0.0.0:8000` no host, mitigue com bind em `127.0.0.1`, firewall, reverse proxy + autenticacao.
- Se for intencional, registrar a excecao e o racional.
