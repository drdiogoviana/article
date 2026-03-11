# Ops Logs (Semana 03)

Esta pasta centraliza artefatos de coleta operacional (logs e comandos) para o item 9.4.1.

- `run_<timestamp>/`: saídas brutas coletadas por `scripts/collect_ops_logs_9_4_1.sh`.
- `_manifest_<timestamp>.txt`: lista de arquivos gerados por execução.

Regras:
- Nao versionar `run_<timestamp>/` (conteudo bruto).
- Versionar apenas README, .gitkeep e manifestos resumidos.
