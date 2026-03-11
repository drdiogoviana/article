# Memorial Descritivo — 9.5.2 (Semana 06 — 100%) — PDF → texto

Data de execução (infra/backend): **2026-01-28**  
Referência de cronograma: **Semana 06 — 09 a 15/Feb/26** (`docs/inputs/00-cronograma.csv`, item **9.5.2**)  
Commit (repo): **73c9d40**

> Este memorial descreve o que foi entregue para o item 9.5.2: **extração de texto de PDF (upload) com limpeza mínima e metadados**, executado por worker assíncrono, com persistência no Postgres/Supabase, segurança mínima e evidências reprodutíveis.

---

## 1) Objetivo e definição de pronto (DoD)

### Objetivo funcional
- Dado um upload PDF referenciado por `public.uploads.storage_bucket/storage_path`, o worker processa o job `document_ingest`.
- O worker:
  - baixa o PDF do Supabase Storage,
  - extrai texto (por página),
  - normaliza o texto (whitespace e quebras),
  - persiste `content_text` e `metadata`,
  - atualiza status de `public.documents` e `public.jobs` de forma coerente.

### Critérios mínimos atendidos
- `public.documents.status`: **pending → processing → ready|failed**.
- Metadados mínimos persistidos em `public.documents.metadata`:
  - `pages_count`, `method`, `warnings`, `bytes`, `mime_type`, `original_filename`, `storage_bucket`, `storage_path`.
- Erros sanitizados (sem segredos e sem conteúdo completo do PDF).
- JWT obrigatório nas rotas; ownership por `user_id`; cross-user retorna **404**.
- Selftest reprodutível com log de execução e evidência em markdown.

### Fora de escopo (explicitamente)
- OCR (PDF imagem) — apenas extração de texto “nativo”.
- Chunking/embeddings/indexação (9.5.4) e RAG por pasta (9.5.5).
- Mudanças no front (`/opt/article-canvas` é read-only).

---

## 2) Visão geral da arquitetura (antes/depois)

### Componentes envolvidos
- **Supabase Storage**: bucket `uploads`, objetos em paths `users/<user_id>/folders/<folder_id>/...`.
- **Postgres/Supabase**:
  - `public.uploads`: referência do objeto no storage + metadados básicos do arquivo.
  - `public.documents`: status e (agora) texto extraído e metadados do processamento.
  - `public.jobs`: fonte durável do status/histórico do job.
- **API (FastAPI)**:
  - Enfileira jobs (`POST /v1/jobs`) e expõe status (`GET /v1/jobs/{job_id}`).
  - Permite “processar documento” (`POST /v1/documents/{document_id}/process`) criando job `document_ingest`.
- **Redis**:
  - Fila (`jobs:queue`) desacoplando request/worker.
- **Worker**:
  - Consome Redis, executa `document_ingest`, atualiza `public.jobs` e `public.documents`.

### Fluxo de ponta a ponta (upload → texto)
1. Front (ou script) faz upload do arquivo para o Storage (bucket `uploads`).
2. Insere `public.uploads` com `storage_bucket`, `storage_path`, `original_filename`, `mime_type`, `size_bytes`.
3. Insere `public.documents` com `status=pending` e `upload_id`.
4. API cria job `document_ingest` apontando para `document_id` e `storage_*`.
5. Worker:
   - marca `documents.status=processing`,
   - baixa o PDF do Storage (server-side),
   - extrai e normaliza texto,
   - persiste `documents.content_text` + `documents.metadata`,
   - marca `documents.status=ready` e `jobs.status=done`.

---

## 3) Contrato de dados e migração (schema)

### Migração aditiva aplicada
Arquivo: `docs/sql/002_documents_text.sql`

Inclui em `public.documents`:
- `content_text text null`
- `metadata jsonb not null default '{}'::jsonb`
- `error text null`

### Campos de metadados (JSONB) — mínimo implementado
Exemplo (real do selftest):
```json
{
  "bytes": 24835,
  "method": "pypdf",
  "warnings": [],
  "mime_type": "application/pdf",
  "pages_count": 1,
  "storage_bucket": "uploads",
  "storage_path": "users/<user_id>/folders/<folder_id>/<arquivo>.pdf",
  "original_filename": "selftest.pdf"
}
```

### Tabelas (contexto)
- `public.uploads`: fonte de `storage_bucket/storage_path` + metadados do arquivo.
- `public.documents`: status + texto extraído + metadados do processamento.
- `public.jobs`: status durável do job (`queued|running|done|failed`) e payload com `_meta`.

---

## 4) API: endpoints e segurança

### Endpoints relevantes (backend)
- `POST /v1/documents/{document_id}/process`
  - JWT obrigatório.
  - Ownership: documento deve pertencer ao `user_id` do token; cross-user retorna **404**.
  - Enfileira `document_ingest` com payload sanitizado:
    - `upload_id`, `document_id`, `folder_id`, `storage_bucket`, `storage_path`.

- `POST /v1/jobs`
  - JWT obrigatório.
  - Sanitiza payload por tipo de job.

- `GET /v1/jobs/{job_id}`
  - JWT obrigatório.
  - Ownership: cross-user retorna **404**.
  - Mapeia status interno `running` → `processing` na resposta da API.

### AppSec (defesa em profundidade)
- **Não vazar segredos** em logs:
  - não logar tokens, DSN, service role.
- **Não vazar conteúdo completo**:
  - logs do worker registram IDs e contadores (bytes/páginas/warnings), não o texto completo.
- **Anti-enumeração**:
  - recursos de outros usuários retornam **404**.

---

## 5) Worker: `document_ingest` (PDF → texto)

### Biblioteca escolhida
- `pypdf` (extração de texto nativo).
  - Observação: sem OCR.

### Normalização mínima aplicada
- Normaliza quebras `CRLF/CR` → `LF`.
- `strip()` em linhas e colapsa múltiplas linhas em branco.
- Junta páginas com `\\n\\n`.

### Download do PDF (Storage)
- O worker baixa o PDF via endpoint do Supabase Storage:
  - `GET {SUPABASE_URL}/storage/v1/object/{bucket}/{path}`
- Autenticação server-side:
  - `Authorization: Bearer {SUPABASE_SERVICE_ROLE_KEY}`
  - `apikey: {SUPABASE_SERVICE_ROLE_KEY}`

### Limites e validações
- `PDF_MAX_BYTES` (default: `15000000`)
  - valida `content-length` quando disponível e valida `len(bytes)` após download.
- `PDF_TIMEOUT_SECONDS` (default: `30`)
- Validação “assinatura” básica:
  - conteúdo deve iniciar com `%PDF` (após `lstrip()`).

### Erros (sanitizados) e retries
- Erros viram `error_code`/`error_message` em `_meta` e `documents.error` (curto/sanitizado).
- Retries seguem `JOBS_MAX_ATTEMPTS`.
- Quando falha terminal:
  - job `failed`,
  - documento `failed`,
  - documento recebe `error` e metadata com `error_code`/`error_message`.

---

## 6) Observabilidade e troubleshooting

### Logs principais
Worker registra (sem conteúdo sensível):
- tipo do job, `document_id`, `pages_count`, número de warnings, bytes.

### Pontos de falha e sinais típicos
- Job fica em `processing` e não termina:
  - verificar logs do worker (crash/restart).
  - checar se migração foi aplicada (colunas existem).
  - checar credenciais do storage (service role).

### Incidentes ocorridos e correções aplicadas (timeline real)
- Falta de `SUPABASE_SERVICE_ROLE_KEY` ao tentar upload no selftest → resolvido com env + rebuild.
- `500` no `POST /v1/documents/{id}/process` por mismatch de dataclass (`DocumentProcessRow`) → corrigido adicionando campos.
- Worker crash por `cannot adapt type 'dict'` ao gravar JSONB → corrigido com adapter JSON (`psycopg.types.json.Json`).
- Worker crash por `column content_text does not exist` → migração aplicada no Supabase.

---

## 7) QA / Selftest reprodutível

### Arquivos de teste
- PDF usado: `docs/semana06/selftest.pdf`

### Script de selftest
- `scripts/selftest_9_5_2_pdf_to_text.sh`
  - cria folder via API
  - faz upload do PDF para o bucket `uploads` (exige service role)
  - insere `uploads` + `documents` no DB
  - chama `POST /v1/documents/{document_id}/process`
  - faz polling do job (`GET /v1/jobs/{job_id}`) até terminal
  - valida `documents.status=ready`
  - valida cross-user **404** (get/process)

### Log do selftest (execução “golden”)
Arquivo:
- `infra/compose/docs/semana06/exec_logs/9_5_2_pdf_to_text_20260128_014108.log`

> Nota: este log foi gerado executando o script a partir de `/opt/article-saas/infra/compose`, por isso ficou sob `infra/compose/docs/...`. O conteúdo é o mesmo; para distribuição, pode ser copiado para `docs/semana06/exec_logs/`.

### Evidência “humana” (passo a passo)
- `docs/evidencias/9.5.2_pdf_to_text_100pct.md`

### Query de validação (usada na verificação final)
```sql
select id, status, left(content_text, 120) as content_preview, metadata
from public.documents
order by updated_at desc
limit 3;
```

---

## 8) Operação e runbook (curto)

### Variáveis necessárias (`infra/compose/.env`)
- Storage:
  - `SUPABASE_URL`
  - `SUPABASE_SERVICE_ROLE_KEY` (server-side)
- DB:
  - `DATABASE_URL` ou `SUPABASE_DB_DSN`
- Auth (para JWT HS* em ambiente local):
  - `SUPABASE_JWT_SECRET`
  - `SUPABASE_JWT_ISSUER` (ou `SUPABASE_URL`)
- Limites:
  - `PDF_MAX_BYTES` (opcional)
  - `PDF_TIMEOUT_SECONDS` (opcional)

### Rebuild/restart (quando mudar `.env` ou dependências)
```bash
cd /opt/article-saas/infra/compose
docker compose up -d --build
```

### Aplicar migração (Supabase)
Aplicar manualmente via Supabase SQL Editor:
- `docs/sql/002_documents_text.sql`

---

## 9) Limpeza/housekeeping (executado durante validação)

Durante troubleshooting foi solicitado:
- marcar 1 documento preso em `processing` como `failed`;
- apagar documentos com `content_text IS NULL`.

⚠️ Atenção (produção): `content_text IS NULL` pode incluir documentos **ainda não processados**. Esta limpeza deve ser usada apenas para ambiente de teste/diagnóstico, ou com filtro adicional por `source/selftest`/`created_at`.

Log dessa ação:
- `logs/semana-06/2026-01-28_0148_etapa-E16_semana-06.md`

---

## 10) Pedido para o Lovable (front — SOMENTE LEITURA aqui)

Sem editar `/opt/article-canvas`, o front deve:
1. Listar documentos por pasta via `GET /v1/folders/{folder_id}/documents` (mostrar status + filename/title).
2. Tela de detalhes do documento via `GET /v1/documents/{document_id}`.
3. Botão “Reprocessar” chamando `POST /v1/documents/{document_id}/process` e polling `GET /v1/jobs/{job_id}`.
4. Exibir erro quando `status=failed` e permitir retry.

---

## 11) Checklist final de evidências (o que apresentar)

- Evidência principal: `docs/evidencias/9.5.2_pdf_to_text_100pct.md`
- Migração aplicada: `docs/sql/002_documents_text.sql`
- Log do selftest (golden): `infra/compose/docs/semana06/exec_logs/9_5_2_pdf_to_text_20260128_014108.log`
- Log operacional da execução: `logs/semana-06/2026-01-28_0141_etapa-E15_semana-06.md`

