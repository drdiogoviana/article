Data/Hora: 2026-01-30T00:01:10+00:00
Etapa: Rebuild/restart API+worker (autoprocess)
Comandos:
- docker compose build worker api
- docker compose up -d worker api
Evidência:
- worker log indica autoprocess_enabled=True
