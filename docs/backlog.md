# Backlog do Projeto

Este backlog organiza Epics e Tasks por semana, com dependencias, criterios de aceite, DoD e riscos.

---

## Semana 01 (Concluida)

### Epic: Fundacao de infraestrutura e RLS

- Tasks concluidas
  - Infra de containers e rede local
  - Caddy como reverse proxy
  - API com healthcheck
  - SQL schema inicial com pgvector
  - RLS habilitado com policies base
  - Documentacao inicial (arquitetura, runbook, entrega)

Criterios de aceite
- API responde `/health` localmente e no dominio
- RLS ativo com policies e testes manuais descritos
- Schema versionado em SQL

---

## Semana 02 (Planejada)

### Epic: Autenticacao e endpoints base

- Tasks
  - Implementar fluxo de auth JWT (validacao, middleware)
  - Criar endpoints CRUD de pastas
  - Criar endpoints CRUD de conversas e mensagens
  - Integrar storage para uploads (metadados)
  - Observabilidade basica (logs estruturados)
  - Hardening: restringir rag-agent a `127.0.0.1` e/ou expor atras do Caddy com allowlist/autenticacao (nao implementar agora)

Dependencias
- SQL schema Semana 01 aplicado
- Segredos e variaveis de ambiente configurados em runtime

Criterios de aceite
- Endpoints CRUD operacionais e protegidos
- RLS impede acesso cruzado entre usuarios
- Logs com request_id e user_id (quando aplicavel)

---

## Semana 03 (Planejada)

### Epic: Ingestao e processamento

- Tasks
  - Pipeline de uploads -> documents
  - Queue de jobs e worker baseline
  - Parser de arquivos suportados (txt/pdf)
  - Status de processamento do documento

Dependencias
- Uploads funcionando
- Worker com acesso aos buckets

Criterios de aceite
- Documento processado gera chunks
- Jobs atualizam status corretamente

---

## Semana 04 (Planejada)

### Epic: Busca vetorial e RAG

- Tasks
  - Embeddings e indexacao
  - Endpoint de search semantico
  - Afinar indice vetorial (ivfflat/hnsw)
  - Testes de performance basicos

Dependencias
- Chunks criados e embeddings disponiveis

Criterios de aceite
- Busca retorna resultados relevantes
- Tempo medio de resposta abaixo do limite definido

---

## Semana 05 (Planejada)

### Epic: Seguranca, testes e hardening

- Tasks
  - Testes automatizados API (smoke + RLS)
  - Rate limiting e protecoes anti abuso
  - Backup e estrategia de restore
  - Revisao de permissao em infra

Dependencias
- Endpoints e jobs estaveis

Criterios de aceite
- Suite de testes passa no CI
- RLS e politicas validadas automaticamente

---

## Definicao de Pronto (DoD)

- Codigo revisado e testado localmente
- Documentacao atualizada
- Sem segredos em repositorio
- Logs e erros cobertos para fluxos criticos
- Deploy validado no ambiente alvo

---

## Riscos

- Falhas de isolamento por RLS se policies forem alteradas
- Performance do indice vetorial sem ajustes de parametros
- Custos de storage e embeddings sem limites
- Dependencia de credenciais externas para integracoes
- Porta publica `:8000` (rag-agent) exposta externamente
