# Semana 01 - Checklist de Aceite

Use este checklist apos sincronizar `/workspace` -> `/opt/article-saas` no HOST.

---

## Checklist final

- [ ] Containers previstos estao ativos
- [ ] `/health` responde localmente e no dominio
- [ ] Sem token retorna 401
- [ ] Com token retorna 200
- [ ] Portas expostas apenas em `127.0.0.1:9001` e `caddy :80/:443`

---

## Comandos de validacao (HOST)

### 1) Verificar containers

```bash
cd /opt/article-saas

docker compose ps
```

### 2) Healthcheck local

```bash
curl -i http://127.0.0.1:9001/health
```

### 3) Healthcheck no dominio

```bash
curl -i https://<INSIRA_DOMINIO_AQUI>/health
```

### 4) 401 sem token (API)

```bash
curl -i https://<INSIRA_DOMINIO_AQUI>/v1/health
```

### 5) 200 com token (API)

```bash
curl -i https://<INSIRA_DOMINIO_AQUI>/v1/health \
  -H "Authorization: Bearer <INSIRA_JWT_AQUI>"
```

### 6) Confirmar portas expostas

```bash
ss -ltnp | awk 'NR==1 || /:80 |:443 |:9001 |:8000 /'
```

Esperado:
- `127.0.0.1:9001` apenas local (API) OK
- Caddy ouvindo em `:80` e `:443` OK
- `:8000` (rag-agent) publico em `0.0.0.0` e `[::]` -> Excecao fora do escopo

Critério de aceite do Article-SaaS (API/Caddy) atendido.
Hardening pendente (rag-agent) fora do escopo desta semana.

## Evidencia

```bash
ss -ltnp | awk 'NR==1 || /:80 |:443 |:9001 |:8000 /'
```

---

## 9.1.1 — Especificação técnica + arquitetura + backlog (CONCLUÍDO)

Declaração objetiva de conclusão (DoD):
- Especificação tecnica registrada e versionada
- Arquitetura documentada e revisada
- Backlog organizado por epics e semanas
- Checklist de aceite atualizado

Arquivos de evidencia:
- `docs/architecture.md`
- `docs/ADR-001.md`
- `docs/backlog.md`
- `docs/week1_acceptance.md`

### Evidencia (comandos no HOST)

```bash
ls -la /opt/article-saas/docs/ADR-001.md /opt/article-saas/docs/architecture.md /opt/article-saas/docs/backlog.md /opt/article-saas/docs/week1_acceptance.md
wc -l /opt/article-saas/docs/ADR-001.md /opt/article-saas/docs/architecture.md /opt/article-saas/docs/backlog.md /opt/article-saas/docs/week1_acceptance.md
head -n 30 /opt/article-saas/docs/architecture.md /opt/article-saas/docs/backlog.md
head -n 40 /opt/article-saas/docs/ADR-001.md
sha256sum /opt/article-saas/docs/ADR-001.md /opt/article-saas/docs/architecture.md /opt/article-saas/docs/backlog.md /opt/article-saas/docs/week1_acceptance.md
```
