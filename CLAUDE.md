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
- Executar comandos via MCP-Terminal (diagnóstico, scripts de build)

**Parar e pedir aprovação:**
- Parar, reiniciar ou remover containers (`docker stop/rm/restart`)
- Instalar pacotes do sistema (`apt install`, `npm install -g`)
- `docker compose down` ou destruição de volumes
- `git push`, `git merge`, `git rebase`
- Qualquer operação em `/home/vlps/fabrica/` (infra legada)
- Modificar credenciais ou `.env`
- Deletar dados do banco (DROP, DELETE sem WHERE)

## 3. Infraestrutura

> **Importante:** Claude Code roda **diretamente no Vaio**. Nunca usar SSH para executar comandos locais.

### Serviços ativos

| Serviço | Endereço | Container |
|---|---|---|
| n8n UI | `http://100.97.151.92:5678` | `fabrica-n8n` |
| PostgreSQL (host) | `localhost:5432` | `fabrica-postgres` |
| PostgreSQL (Docker internal) | `fabrica-postgres:5432` | — |

### Serviços planejados (Fase 2+)

| Serviço | Papel | Status |
|---|---|---|
| Dify | Orquestração de agentes IA, RAG, independência do Claude Code CLI | A instalar |
| Langfuse | Observabilidade de chamadas LLM | A instalar |

**LLM strategy:** Anthropic (principal) + OpenAI + Gemini Flash via Dify. Sem modelos locais.
**BaaS por projeto:** Supabase Cloud (free tier) — não hospedado no Vaio.

Credenciais: ver `.env` — nunca hardcodar valores literais.

## 4. Convenções

- **Código**: inglês (variáveis, funções, comentários técnicos)
- **UI / mensagens para usuário**: português
- **Branches**: `feat/`, `fix/`, `chore/` prefix
- **Commits**: conventional commits (`feat:`, `fix:`, `chore:`, `docs:`)
- Todo código novo vai para branch; merge requer aprovação do Victor
- Workflows n8n exportados em `n8n/workflows/` — nunca deixar só no volume Docker

## 5. Segurança

- `.env` nunca vai para o git (`.gitignore` garante isso)
- Senhas e chaves: sempre via variáveis de ambiente — nunca hardcodar em workflows
- PostgreSQL exposto em `0.0.0.0` mas protegido pela rede Tailscale
- n8n e demais UIs acessíveis via Tailscale (rede privada) — não via internet pública
- Antes de instalar qualquer pacote: confirmar com Victor

## 6. MCP Servers Disponíveis

Configurados em `.mcp.json`:
- **filesystem** — acesso ao workspace `/home/vlps/fabrica-4.0/`
- **git** — operações git no repositório
- **postgres** — acesso ao banco `fabrica`
- **terminal** — execução de comandos shell no Vaio via `mcp-server-commands`

## 7. Projetos

Cada projeto novo em `projects/<nome>/` com seu próprio `CLAUDE.md`.
