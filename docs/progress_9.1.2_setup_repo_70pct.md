# Progresso 9.1.2 — Setup repo + padrões de projeto + ambientes (dev/stage/prod) — 70%

## Definicao objetiva do que conta como 70%
- Repo organizado com estrutura base e documentacao central de arquitetura, backlog e decisoes
- Ambiente DEV definido e operacional via compose local (containerizacao e healthcheck)
- Padroes base registrados (ADR + arquitetura + checklist de aceite)
- Evidencias de artefatos de infraestrutura e docs sem expor segredos
- Pendencias de stage/prod explicitadas e separadas do escopo DEV

## Checklist (OK / PARCIAL / FALTA)
- OK: Estrutura do repositorio e docs base presentes (arquitetura, ADR, backlog, aceite)
- OK: Infra dev via compose documentada e existente em `infra/compose`
- PARCIAL: Validacao de runtime DEV (healthcheck local e containers) documentada, mas sem evidencias de execucao no stage/prod
- FALTA: Ambientes stage e prod com deploy e validacoes operacionais
- FALTA: Padroes de observabilidade, CI/CD e hardening aplicados em stage/prod

## Matriz de evidencias
- `docs/architecture.md` → descreve componentes e fluxos → /workspace/docs/architecture.md
- `docs/ADR-001.md` → decisao de RLS/JWT como padrao de projeto → /workspace/docs/ADR-001.md
- `docs/backlog.md` → backlog com criterios e DoD → /workspace/docs/backlog.md
- `docs/week1_acceptance.md` → checklist de aceite e comandos de validacao DEV → /workspace/docs/week1_acceptance.md
- `infra/compose/docker-compose.yml` → definicao de ambiente DEV → /workspace/infra/compose/docker-compose.yml
- `docs/` e `docs/sql/` → organizacao de documentacao e SQL inicial → /workspace/docs, /workspace/docs/sql

## Evidencia (comandos)
```bash
ls -la /workspace
find /workspace -maxdepth 3 -type f | sort
ls -la /workspace/infra/compose
ls -la /workspace/docs
ls -la /workspace/docs/sql
sed -n '1,120p' /workspace/docs/architecture.md
sed -n '1,120p' /workspace/docs/ADR-001.md
sed -n '1,140p' /workspace/docs/week1_acceptance.md
sed -n '1,200p' /workspace/docs/backlog.md
docker compose -f /workspace/infra/compose/docker-compose.yml ps
curl -sS -o /dev/null -w "health=%{http_code}\n" http://127.0.0.1:9001/health
```

## O que falta (30%)
- Stage: ambiente configurado com deploy, variaveis e validacoes de saude
- Prod: ambiente configurado com deploy, politicas de acesso e healthchecks externos
- Pipeline de entrega (CI/CD) entre dev → stage → prod
- Observabilidade e hardening especificos para stage/prod
- Documentacao de runbooks e criterios de aceite para stage/prod

## Conclusao
Item 9.1.2 considerado 70% concluido (DEV operacional + padroes/documentos base), com pendencias claras.
