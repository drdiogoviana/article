# Caddy reverse proxy (API)

## Snippet no repo
- Local: `infra/caddy/Caddyfile.snippet`

## Substituir dominio
- Troque `apiarticle.drdiogoviana.com.br` pelo dominio real da API, se necessario.

## Onde rodar os scripts
- Todos os scripts de Caddy/DNS/testes sao HOST-only e devem ser executados na VPS.
- Tokens devem ficar somente no ambiente do host, nunca no repositorio.
- Observacao: identifique os backups do caddy com data e hora no nome para que todos permaneçam, sem que se perca os backups anteriores.

## Modo A: Caddy como servico (systemd)
- Validar configuracao: `caddy validate --config /etc/caddy/Caddyfile`
- Reload seguro: `sudo systemctl reload caddy`
- Status: `systemctl status caddy --no-pager`
- Logs: `journalctl -u caddy -n 200 --no-pager`

## Modo B: Caddy em container
- Monte o snippet no container e inclua no Caddyfile principal (ou use `import`).
- Reload:
  - Se o container expuser o admin: `caddy reload --config /etc/caddy/Caddyfile`
  - Ou recrie o container conforme seu compose.

## Testes pos-aplicacao
- `curl -i https://apiarticle.drdiogoviana.com.br/health`
- `curl -I https://apiarticle.drdiogoviana.com.br/health`
- `export APIARTICLE_AUTH_TOKEN='...'`
- `curl -i -H "Authorization: Bearer ${APIARTICLE_AUTH_TOKEN}" https://apiarticle.drdiogoviana.com.br/v1/ping`

## Cloudflare checklist
- Subdominio `apiarticle.drdiogoviana.com.br` apontando para o IP da VPS.
- Para TLS automatico do Caddy, portas 80/443 precisam estar acessiveis.
- Se usar proxy da Cloudflare, garantir modo SSL compativel (Full/Strict conforme seu setup).

## Checklist rapido
- TLS ativo (cadeia valida)
- Resposta 200 em `/health` via GET e HEAD
- Headers de seguranca presentes
