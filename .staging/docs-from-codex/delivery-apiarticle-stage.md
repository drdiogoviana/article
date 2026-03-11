# Entrega - apiarticle (Caddy + API)

## Resumo
- API FastAPI exposta localmente em `127.0.0.1:9001` (container 8000).
- Dominio `apiarticle.drdiogoviana.com.br` termina no Caddy (systemd).
- `/health` publico (GET/HEAD) e `/v1/ping` protegido por `APIARTICLE_AUTH_TOKEN`.
- Scripts HOST-only para apply/test/diagnose/rollback.

## Arquitetura
- Caddy (443) -> `127.0.0.1:9001` -> container API `:8000`.

## Configuracao do token (HOST)
- Opcao A (efemera): `export APIARTICLE_AUTH_TOKEN='...'`
- Opcao B (recomendada): criar `/opt/article-saas/infra/compose/.env` com `APIARTICLE_AUTH_TOKEN=...` e `chmod 600`.
- Nao commitar `.env` no repositorio.

## Comandos de aceite (HOST)
- `export APIARTICLE_AUTH_TOKEN='...'`
- `curl -i http://127.0.0.1:9001/health`
- `curl -I http://127.0.0.1:9001/health`
- `curl -i -H "Authorization: Bearer ${APIARTICLE_AUTH_TOKEN}" http://127.0.0.1:9001/v1/ping`
- `curl -i https://apiarticle.drdiogoviana.com.br/health`
- `curl -I https://apiarticle.drdiogoviana.com.br/health`
- `curl -i -H "Authorization: Bearer ${APIARTICLE_AUTH_TOKEN}" https://apiarticle.drdiogoviana.com.br/v1/ping`

## Rollback (Caddyfile)
- `cp /etc/caddy/Caddyfile.bak.YYYYMMDD-HHMMSS /etc/caddy/Caddyfile`
- `systemctl reload caddy`

## Checklist de seguranca
- Nenhum segredo versionado; tokens apenas no ambiente do host.
- API nao publicada em `0.0.0.0:8000`.
- Apenas Caddy exposto publicamente (443).
- Backups do Caddyfile sempre com timestamp.

## Risco lateral: porta 8000 (rag-agent)
- Se houver servico expondo `0.0.0.0:8000` no host, mitigue com bind em `127.0.0.1`, firewall, reverse proxy + autenticacao.
- Se for intencional, registrar a excecao e o racional.
