# Fábrica 4.0

Workspace de automação e projetos baseado em n8n + PostgreSQL.

## Acesso

| Serviço | URL | Usuário | Senha |
|---|---|---|---|
| n8n | http://100.97.151.92:5678 | admin@fabrica.ai | Admin@fabrica4 |
| PostgreSQL | localhost:5432 | fabrica | ver `.env` |

## Estrutura

```
fabrica-4.0/
├── docker-compose.yml   # Infraestrutura principal
├── .env                 # Credenciais (nunca vai para o git)
└── projects/            # Projetos de automação
```

## Subir a infraestrutura

```bash
docker compose up -d
```
