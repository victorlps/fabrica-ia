# Fábrica 4.0 — Workspace Rules for Claude Code

## 1. Protocolo de Trabalho

Toda tarefa segue: **Pedido → Entendimento → Validação → Execução**

1. **Pedido** — Victor descreve o objetivo
2. **Entendimento** — Claude Code confirma entendimento e lista os passos
3. **Validação** — Victor aprova (ou corrige) antes de qualquer ação irreversível
4. **Execução** — Claude Code executa, reporta resultado

## 2. Critérios de Autonomia

**Autônomo (sem pedir aprovação):**
- Criar/editar arquivos em `/home/vlps/fabrica-4.0/`
- Criar branches git
- Rodar testes e scripts de diagnóstico
- `docker logs`, `docker ps`, `docker inspect`
- Consultas SELECT no banco

**Parar e pedir aprovação:**
- Parar, reiniciar ou remover containers (`docker stop/rm/restart`)
- Instalar pacotes do sistema (`apt install`, `npm install -g`)
- `docker compose down` ou destruição de volumes
- `git push`, `git merge`, `git rebase`
- Qualquer operação em `/home/vlps/fabrica/` (infra legada)
- Modificar credenciais ou `.env`
- Deletar dados do banco (DROP, DELETE sem WHERE)

## 3. Infraestrutura

| Recurso | Endereço |
|---|---|
| Vaio SSH | `vlps@100.97.151.92` (Tailscale — estável) |
| Vaio SSH (local) | `vlps@100.97.151.92` (pode mudar) |
| n8n UI | `http://100.97.151.92:5678` |
| PostgreSQL (host) | `100.97.151.92:5432` |
| PostgreSQL (Docker internal) | `fabrica-postgres:5432` |

Credenciais: ver `.env` — nunca hardcodar valores literais.

## 4. Convenções

- **Código**: inglês (variáveis, funções, comentários técnicos)
- **UI / mensagens para usuário**: português
- **Branches**: `feat/`, `fix/`, `chore/` prefix
- **Commits**: conventional commits (`feat:`, `fix:`, `chore:`, `docs:`)
- Todo código novo vai para branch; merge requer aprovação do Victor

## 5. Segurança

- `.env` nunca vai para o git (`.gitignore` garante isso)
- Senhas e chaves: sempre via variáveis de ambiente
- PostgreSQL bind em `127.0.0.1` — não exposto diretamente à internet
- n8n exposto via Tailscale (rede privada) — não via internet pública
- Antes de instalar qualquer pacote: confirmar com Victor

## 6. MCP Servers Disponíveis

Configurados em `.mcp.json`:
- **filesystem** — acesso ao workspace `/home/vlps/fabrica-4.0/`
- **git** — operações git no repositório
- **postgres** — acesso ao banco `fabrica` via `memory.*` schema

## 7. Projetos

Cada projeto novo em `projects/<nome>/` com seu próprio `CLAUDE.md`.
