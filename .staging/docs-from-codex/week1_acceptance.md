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
ss -ltnp | awk 'NR==1 || /:80 |:443 |:9001 /'
```

Esperado:
- `127.0.0.1:9001` apenas local
- Caddy ouvindo em `:80` e `:443`
- Nenhuma outra porta publica inesperada
