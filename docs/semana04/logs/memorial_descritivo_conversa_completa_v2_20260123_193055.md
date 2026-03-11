# Memorial descritivo (detalhado) — Conversa completa

Data (UTC): 2026-01-23

Este documento registra, em formato de memorial descritivo, **tudo que foi efetivamente executado** nesta conversa: diagnostico de persistencia, inspecao do Supabase, implementacao do Caminho 1 (MVP) no backend, geracao/aplicacao de prompt para Lovable, e organizacao de evidencias.

Observacao importante:
- Nao existe acesso ao "log bruto" do chat; este memorial foi reconstruido a partir das acoes realizadas, arquivos alterados/criados e logs gravados em `docs/`.
- Nenhum segredo (tokens/keys/DSN completo) foi registrado aqui; os logs usam `present/len/sha256` e/ou metadados seguros.

## 0) Contexto e restricoes do trabalho
- Repo backend/infra: `/opt/article-saas`
- Repo frontend (Lovable baixado): `/opt/article-canvas` (SOMENTE LEITURA; nao foi modificado aqui)
- Historico e requisitos: `/opt/article-saas/docs/inputs/`
- Objetivo central do prompt inicial: concluir **onde** os dados eram persistidos e fazer o backend persistir `folders/conversations/messages` no **Supabase Postgres** (MVP primeiro), mantendo opcao de evoluir para "RLS real".

## 1) Requisitos levantados (EAP + cronograma)
Fontes analisadas:
- `docs/inputs/01-Projeto_Article.txt`
- `docs/inputs/00-cronograma.csv`

Pontos relevantes extraidos:
- Modelo de dados esperado em Supabase/Postgres:
  - `folders` (id uuid, user_id, name, language, created_at, etc)
  - `conversations` (id, user_id, folder_id, title, created_at)
  - `messages` (id, conversation_id, user_id, role, content, created_at)
- RLS considerado obrigatorio no documento (defesa em profundidade), mas foi decidido implementar **Caminho 1 primeiro** (persistencia funcional), deixando o "RLS real" (Caminho 2) para depois.

## 2) Diagnostico conclusivo do estado inicial (antes da mudanca)
### 2.1 Como o backend persistia dados
Verificado no codigo do backend:
- CRUD de `folders/conversations/messages` chamava `app.repositories.memory`.
- Nao havia camada de persistencia em banco (nem SQLAlchemy/asyncpg/psycopg).

Arquivos-chave observados:
- `api/app/repositories/memory.py`
- `api/app/services/folders.py`
- `api/app/services/conversations.py`
- `api/app/services/messages.py`
- `api/app/core/ownership.py`

Conclusao:
- Os dados estavam persistidos **apenas em memoria do processo** (perde ao reiniciar) e por isso o Supabase permanecia vazio.

### 2.2 Compose/infra
- `infra/compose/docker-compose.yml` nao definia um Postgres local.

## 3) Script de diagnostico (read-only) e logs
Foi criado e executado o script de diagnostico solicitado:
- Script: `/tmp/diag_supabase_persistence.sh`

O script:
- Inventaria envs relevantes em modo seguro (present/len/sha256)
- Identifica o modo de persistencia do backend
- Quando DSN existe, tenta consultar contagens no Postgres

Logs:
- `docs/semana03/exec_logs/diag_supabase_persistence_20260123_022658.log`

Observacao operacional:
- O primeiro run falhou por permissao ao escrever em `docs/` (fora do sandbox) e foi refeito com permissao escalada.
- O script foi ajustado para exportar `ENV_FILE` (para ler corretamente a `.env`).

## 4) Validacao/normalizacao de variaveis de ambiente
O usuario duplicou `DATABASE_URL`.
Verificacoes feitas:
- `DATABASE_URL == SUPABASE_DB_DSN`: TRUE
- `SUPABASE_URL != DATABASE_URL`: TRUE

Interpretacao (importante para o time):
- `SUPABASE_URL` = endpoint HTTP do projeto Supabase (Auth/API)
- `DATABASE_URL`/`SUPABASE_DB_DSN` = DSN Postgres (conexao ao banco)

## 5) Inspecao do Supabase (estado do banco)
Como `psql` nao estava disponivel no host, foi usado um client via Docker:
- Pull: `postgres:15-alpine`
- Execucao de consultas via `docker run ... psql "$DSN"`

Resultados:
- Tabelas `folders`, `conversations`, `messages` existem em `public`.
- RLS habilitado nas 3 tabelas.
- Policies existentes para SELECT/INSERT/UPDATE/DELETE.
- Contagens iniciais: 0 em todas.
- Foi observado um possivel bug em policy de `messages` (tautologia `c.folder_id = c.folder_id`), anotado para revisao futura.

Logs:
- `docs/semana03/exec_logs/supabase_inspect_20260123_023049.log`
- `docs/semana03/exec_logs/supabase_columns_defaults_20260123_023543.log`

## 6) Decisao do caminho e implementacao
Decisao explicita nesta conversa:
- Seguir **Caminho 1 (MVP)**: persistir no Supabase sem depender de RLS.

### 6.1 Backups
Antes de alterar arquivos criticos, foram criados backups com timestamp (extensao `.bak.<TS>`).

### 6.2 Mudancas no backend (Caminho 1)
Implementado um repositorio Postgres (psycopg) e um seletor (store) para alternar:
- Se `DATABASE_URL`/`SUPABASE_DB_DSN` estiver presente: usar Postgres
- Caso contrario: fallback para `memory`

Arquivos criados:
- `api/app/repositories/postgres.py`
- `api/app/repositories/store.py`

Arquivos alterados:
- `api/app/core/config.py` (adicionado `SUPABASE_DB_DSN` e `DATABASE_URL`)
- `api/app/core/ownership.py` (ownership consultando store)
- `api/app/services/folders.py` (CRUD via store)
- `api/app/services/conversations.py` (CRUD via store)
- `api/app/services/messages.py` (CRUD via store)
- `api/requirements.txt` (adicionado `psycopg[binary]`)
- `.env.example` e `infra/compose/.env.example` (adicionado `DATABASE_URL` como alias)

Observacoes tecnicas:
- O repositorio Postgres foi escrito para respeitar o schema atual do Supabase (UUIDs no DB, retornando `id::text` para manter compatibilidade com schemas Pydantic atuais).
- Para `messages`, foi necessario obter `folder_id` via `conversations` ao inserir (porque o schema do Supabase inclui `messages.folder_id`).

### 6.3 Rebuild/restart do container da API
- Rebuild do container `api` para instalar `psycopg`.
- Validacao do endpoint `/health` apos restart.

Logs:
- `docs/semana03/exec_logs/path1_rebuild_api_20260123_024350.log`
- `docs/semana03/exec_logs/path1_health_20260123_024416.log`

## 7) Validacao E2E (selftest) + correcoes
### 7.1 Falha inicial e diagnostico
- Ao rodar `scripts/selftest_9_4_1_crud.sh`, ocorreu erro 500 no POST `/v1/folders`.
- Foi coletado log do container `api` e identificado o root cause:
  - `psycopg.errors.InvalidTextRepresentation: invalid input syntax for type uuid: "user-a"`

Log:
- `docs/semana03/exec_logs/path1_api_logs_20260123_024549.log`

### 7.2 Correcao aplicada
- Ajustado `scripts/selftest_9_4_1_crud.sh` para gerar `sub` como UUID (compatibilidade com `user_id uuid` no Supabase).

Arquivo alterado:
- `scripts/selftest_9_4_1_crud.sh`

### 7.3 Selftest final (PASS) e prova de persistencia
- Selftest passou (CRUD + ownership baseline).
- Contagens no Supabase confirmaram escrita real:
  - folders|2
  - conversations|2
  - messages|2

Logs:
- `docs/semana03/exec_logs/9_4_1_selftest_20260123_024639.log`
- `docs/semana03/exec_logs/supabase_counts_after_path1_20260123_024713.log`

Resumo do run:
- `docs/semana03/runs_supabase_persistence_path1_20260123_024740.md`

## 8) Prompt para Lovable (frontend) e resultado
### 8.1 Criacao do prompt
Foi criado prompt para o Lovable alinhar o frontend (sem editar `/opt/article-canvas` neste repo):
- Supabase client via env vars (sem hardcode)
- API base via `VITE_API_BASE_URL`
- Diagnosticos seguros (apenas presença ✓/✗)

O prompt foi movido para pasta de Semana 04:
- `docs/semana04/prompts/prompt_lovable_supabase_alignment_20260123_025028.md`

### 8.2 Resultado reportado pelo usuario (Lovable Step 5)
O usuario reportou execucao do Step 5 no Lovable:
- `VITE_SUPABASE_URL` e `VITE_SUPABASE_ANON_KEY` passaram a ser usados no Supabase client.
- `VITE_API_BASE_URL` passou a ser usado para a FastAPI.
- Runtime diagnostics exibindo apenas status (sem segredos).
- Testes feitos e dados inseridos no banco.

## 9) Organizacao de artefatos (Semana 04)
Pastas criadas:
- `docs/semana04/prompts/`
- `docs/semana04/logs/`

Arquivos criados/movidos:
- `docs/semana04/prompts/prompt_lovable_supabase_alignment_20260123_025028.md` (movido)
- `docs/semana04/logs/memorial_descritivo_supabase_path1_frontend_step5_20260123_033209.md`
- `docs/semana04/logs/resumo_atividades_por_semana_cronograma_20260123_033253.md` (gerado, mas nao era o formato final desejado)
- `docs/semana04/logs/resumo_semana04_por_item_20260123_034658.md` (formato ajustado conforme pedido)
- `docs/semana04/logs/memorial_descritivo_conversa_completa_20260123_191207.md` (versao anterior)

## 10) Conclusao (estado atual apos a conversa)
- Backend FastAPI esta persistindo `folders/conversations/messages` no Supabase Postgres (Caminho 1 concluido).
- Supabase tem tabelas e RLS habilitado; a persistencia foi comprovada por contagens e selftest.
- Frontend foi alinhado via Lovable para usar env vars e diagnosticos seguros (Step 5 concluido pelo usuario).

## 11) Pendencias / proximos passos (nao executados)
- Caminho 2 (RLS real no backend):
  - Role sem bypass de RLS
  - Aplicar claims por request na transacao (ex.: `set_config('request.jwt.claim.sub', ...)`)
  - Revisar policies (principalmente `messages`) e validar isolamento direto no DB
- Itens de Semana 04 nao executados neste escopo: 9.3.2 (uploads), 9.4.2 (streaming + persistencia), etc.

## 12) Referencias rapidas (evidencias principais)
- Diagnostico: `docs/semana03/exec_logs/diag_supabase_persistence_20260123_022658.log`
- Supabase inspect: `docs/semana03/exec_logs/supabase_inspect_20260123_023049.log`
- Rebuild API: `docs/semana03/exec_logs/path1_rebuild_api_20260123_024350.log`
- Health: `docs/semana03/exec_logs/path1_health_20260123_024416.log`
- Selftest PASS: `docs/semana03/exec_logs/9_4_1_selftest_20260123_024639.log`
- Contagens Supabase: `docs/semana03/exec_logs/supabase_counts_after_path1_20260123_024713.log`
- Prompt Lovable (Semana 04): `docs/semana04/prompts/prompt_lovable_supabase_alignment_20260123_025028.md`
- Memorial parcial: `docs/semana04/logs/memorial_descritivo_supabase_path1_frontend_step5_20260123_033209.md`
- Resumo Semana 04 por item: `docs/semana04/logs/resumo_semana04_por_item_20260123_034658.md`
