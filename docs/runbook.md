# Runbook Operacional — Fábrica 4.0

## Acesso

```bash
# SSH ao Vaio (usar Tailscale para IP estável)
ssh vlps@100.97.151.92

# n8n UI
open http://100.97.151.92:5678
```

## Operações Diárias

```bash
# Status dos serviços
cd /home/vlps/fabrica-4.0
docker compose ps

# Logs em tempo real
docker logs -f fabrica-n8n
docker logs -f fabrica-postgres

# Health check completo
bash scripts/health-check.sh
```

## Iniciar / Parar

```bash
cd /home/vlps/fabrica-4.0

# Iniciar tudo
docker compose up -d

# Parar tudo (mantém dados)
docker compose down

# Parar e destruir volumes — CUIDADO: apaga dados!
docker compose down -v
```

## Backup e Restore

```bash
# Backup manual
bash /home/vlps/fabrica-4.0/scripts/backup.sh

# Restore
gunzip -c backups/fabrica_TIMESTAMP.sql.gz \
  | docker exec -i fabrica-postgres psql -U fabrica
```

## Banco de Dados

```bash
# Conectar ao PostgreSQL
docker exec -it fabrica-postgres psql -U fabrica -d fabrica

# Verificar pgvector
SELECT * FROM pg_extension WHERE extname='vector';

# Consultar memória de contexto
SELECT project, content, created_at FROM memory.context ORDER BY created_at DESC LIMIT 10;
```

## Troubleshooting

### n8n não sobe
```bash
docker logs fabrica-n8n --tail 50
# Se banco ainda não está pronto, aguardar healthcheck do postgres
docker compose ps fabrica-postgres
```

### PostgreSQL sem espaço
```bash
df -h /
docker system prune -f  # remove imagens/layers não usados
```

### Tailscale caiu
```bash
ssh vlps@192.168.0.64  # fallback para IP local
sudo tailscale up
tailscale status
```

### Resetar senha do n8n
Editar `.env`, alterar `N8N_BASIC_AUTH_PASSWORD`, então:
```bash
docker compose restart fabrica-n8n
```

## Escalar para Cloud

Quando o Vaio não for suficiente:
1. Exportar volumes: `docker run --rm -v fabrica_pg_data:/data -v $(pwd):/backup alpine tar czf /backup/pg_data.tar.gz /data`
2. Provisionar VPS (Hetzner CX21 ou DigitalOcean 2GB)
3. Importar volumes e atualizar IPs no `CLAUDE.md` e `.mcp.json`
