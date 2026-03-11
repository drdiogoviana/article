# SaaS - Pastas de Estudo com RAG por Pasta

## Visao geral
Este repositorio organiza um SaaS de pastas de estudo com upload de arquivos e conversas assistidas por RAG por pasta. Cada pasta possui seu proprio contexto, isolado por usuario, permitindo buscar e conversar com o conteudo carregado.

## Stack
- Supabase Auth/DB/Storage
- FastAPI
- pgvector
- OpenAI embeddings
- Redis (fila)

## Como rodar local
Placeholder: instrucoes de execucao local serao adicionadas quando os scripts e imagens estiverem prontos.

## Seguranca
- RLS obrigatorio em todas as tabelas sensiveis
- Isolamento por user_id + folder_id em queries e policies
- Storage privado com acesso controlado por politicas
- Sem segredos no frontend ou em arquivos versionados
- Backend valida JWT em toda request autenticada
