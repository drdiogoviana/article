[E6] 9.3.1 Front+Infra - selftests executados
- auth + /v1/me: 401 sem token e 200 com token válido.
- CRUD folders/conversations/messages: OK.
- streaming /assistant/stream: OK (delta/done + persistência).
- upload/process/polling: OK (job done + document ready).
- rag/search por pasta: OK + cross-user 404.
