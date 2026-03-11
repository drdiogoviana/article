Data/Hora: 2026-01-29T12:01:25+00:00
Etapa: Subir serviços API/Redis + validar bind
Comandos:
- docker compose up -d redis api
- curl http://127.0.0.1:9001/health
Evidência:
- health status=200
Decisões:
- Manter BASE_URL padrão 127.0.0.1:9001 (compose mapeia 127.0.0.1:9001->8000).
