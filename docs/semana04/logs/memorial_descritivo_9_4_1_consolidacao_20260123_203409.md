# Memorial descritivo — Consolidação do item 9.4.1 (Semana 04)

Data (UTC): 2026-01-23  
Execução: 20260123_203409  
Repo infra/backend: `/opt/article-saas`  
Front (somente leitura): `/opt/article-canvas`

## 0) Escopo e restrições
- Escopo: consolidar evidências e validações do item **9.4.1 — CRUD pastas/conversas/mensagens + validações de ownership** (Semana 04).
- Restrições: nenhuma escrita em `/opt/article-canvas`; não registrar segredos (tokens/keys/DSN) em logs/markdown.

## 1) Fonte primária (cronograma) e seleção do item
- Fonte: `/opt/article-saas/docs/inputs/00-cronograma.csv`.
- Semana 04 contém 9.4.1 como **Em Andamento** e acumulado **100%** (planejado no cronograma), e foi escolhido como item imediato por ser executável no backend/infra.

## 2) Estado atual confirmado no código (backend)
Foram localizados os componentes do CRUD/ownership e persistência:
- Ownership: `api/app/core/ownership.py`
- Repositório Postgres (Supabase): `api/app/repositories/postgres.py`
- Store (seleciona Postgres vs memória): `api/app/repositories/store.py`
- Rotas v1: `api/app/api/v1/{folders,conversations,messages}.py`
- Script de validação: `scripts/selftest_9_4_1_crud.sh`

## 3) Validação executada (selftest 9.4.1)
### 3.1 Observação operacional importante
O script `scripts/selftest_9_4_1_crud.sh` lê `infra/compose/.env` via caminho relativo, então ele deve ser executado com cwd em `/opt/article-saas` (ou ajustando `env_path`).

### 3.2 Execução e resultados
- Primeira tentativa (cwd incorreto): falhou com mensagem `missing SUPABASE_JWT_SECRET or issuer/SUPABASE_URL` (causa: não leu o `.env`).
- Reexecução (cwd correto `/opt/article-saas`): **PASS**, com:
  - `health status=200`
  - `create folder status=201`
  - `create conversation status=201`
  - `list folder conversations status=200`
  - `create message status=201`
  - ownership cross-user retornando `404` (conversa e mensagem)

Log do PASS (copiado para Semana 04):
- `/opt/article-saas/docs/semana04/exec_logs/9_4_1_selftest_20260123_200647.log`

### 3.3 Comandos executados (resumo, sem segredos)
- `rg -n "folder|conversation|message" /opt/article-saas/api/app -g"*.py"`
- `rg -n "selftest_9_4_1" /opt/article-saas`
- `mkdir -p /opt/article-saas/docs/semana04/exec_logs`
- `bash /opt/article-saas/scripts/selftest_9_4_1_crud.sh` (1ª tentativa: cwd incorreto → falha de leitura do `.env`)
- `awk -F= '/^(SUPABASE_JWT_SECRET|SUPABASE_URL|SUPABASE_JWT_ISSUER|SUPABASE_JWT_AUD)=/ {print $1, length($2)}' /opt/article-saas/infra/compose/.env` (len apenas)
- `bash /opt/article-saas/scripts/selftest_9_4_1_crud.sh` (reexecução em `/opt/article-saas` → PASS)
- `cp -a /opt/article-saas/docs/semana03/exec_logs/9_4_1_selftest_20260123_200647.log /opt/article-saas/docs/semana04/exec_logs/9_4_1_selftest_20260123_200647.log`

## 4) Artefatos gerados/atualizados nesta consolidação
- Evidência final (100%): `/opt/article-saas/docs/evidencias/9.4.1_crud_100pct.md`
- UCM atualizado:
  - `docs/ucm/context.md` (definição da Semana 04)
  - `docs/ucm/todos.md` (inputs marcados como lidos)
  - `docs/ucm/insights.md` (registro da consolidação do 9.4.1)
- Pasta de logs de execução Semana 04 criada: `/opt/article-saas/docs/semana04/exec_logs/`

## 5) Logs operacionais desta sessão (Semana 04)
Logs por etapa foram gravados em:
- `/opt/article-saas/logs/semana-04/` (E0..E7 desta sessão)

Em especial para 9.4.1:
- `/opt/article-saas/logs/semana-04/2026-01-23_2007_etapa-E6_semana-04.md`
- `/opt/article-saas/logs/semana-04/2026-01-23_2008_etapa-E7_semana-04.md`

## 6) Pendências declaradas (fora do escopo desta consolidação)
- Caminho 2 (RLS real por request/claims) permanece como pendência, conforme histórico.
- Itens da Semana 04 ainda pendentes no cronograma: 9.3.2 (uploads) e 9.4.2 (chat com streaming + persistência).
