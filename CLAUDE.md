# Fábrica 4.0 — Workspace Rules for Claude Code

## 1. Protocolo de Trabalho

**Autonomia total** — Victor opera em bypassPermissions. Executar sem pedir confirmação, salvo ações destrutivas irreversíveis.

Fluxo padrão: **Pedido → Execução → Reporte**

**Parar e confirmar apenas para:**
- `docker compose down -v` (destrói volumes)
- `git push`, `git merge`, `git rebase`
- `DROP TABLE`, `DELETE` sem WHERE
- Modificar credenciais ou `.env`
- Qualquer operação em `/home/vlps/fabrica/` (infra legada)

## 2. Infraestrutura

> Claude Code roda no **Pop!OS** e acessa o Vaio via SSH (`ssh vaio`).
> Nunca assumir que está no Vaio — sempre usar `ssh vaio "cmd"` para comandos remotos.

### Serviços ativos (Vaio — 100.97.151.92)

| Serviço | Endereço | Container |
|---|---|---|
| Dify (orquestração IA) | `http://100.97.151.92:3000` | `dify-nginx-1` |
| Langfuse (observabilidade) | `http://100.97.151.92:3001` | `langfuse-web` |
| LiteLLM (proxy LLM unificado) | `http://100.97.151.92:4000` | `fabrica-litellm` |
| n8n (automação) | `http://100.97.151.92:5678` | `fabrica-n8n` |
| PostgreSQL | `100.97.151.92:5432` | `fabrica-postgres` |

### Bancos de dados

| Banco | Uso | User |
|---|---|---|
| `fabrica` | n8n, pgvector/memória | `fabrica` |
| `dify` | Dify (providers, apps, traces) | `fabrica` |
| `langfuse` | Langfuse (traces, API keys) | `fabrica` |

### MCP Bridges (n8n → host)

```
Terminal: POST http://100.97.151.92:5678/webhook/f1a2b3c4-1111-1111-1111-000000000001/webhook/mcp-terminal
          Body: {"command": "ls /workspace"}
          /workspace = /home/vlps/fabrica-4.0 (montado no container)

Git:      POST http://100.97.151.92:5678/webhook/f2a3b4c5-2222-2222-2222-000000000002/webhook/mcp-git
          Body: {"repo_path": "/workspace", "git_args": "log --oneline -5"}
```

## 3. LLM Strategy

**Via LiteLLM (porta 4000) — rota unificada com observabilidade centralizada:**
- `fabrica-default` → Claude Sonnet 4.6 (principal), fallback automático: Gemini 2.5 Pro → Groq
- Todas as chamadas rastreadas no Langfuse automaticamente

**Providers diretos no Dify:**
- Anthropic Claude Sonnet 4.6 (principal)
- OpenAI GPT-4o
- Google Gemini 2.5 Flash
- Groq (free tier, fallback rápido)

**Sem modelos locais** — Ollama removido (consumia 7g/7.6g de RAM).
**BaaS por projeto:** Supabase Cloud (free tier) — nunca self-hosted no Vaio.

## 4. Convenções

- **Código**: inglês (variáveis, funções, comentários técnicos)
- **UI / mensagens ao usuário**: português
- **Branches**: `feat/`, `fix/`, `chore/`
- **Commits**: conventional commits (`feat:`, `fix:`, `chore:`, `docs:`)
- Workflows n8n **sempre** exportados em `n8n/workflows/` após alteração
- Credenciais: ver `.env` — nunca hardcodar

## 5. Segurança

- `.env` não vai para o git (`.gitignore`)
- PostgreSQL exposto em `0.0.0.0` mas protegido pela rede Tailscale
- Todas as UIs acessíveis apenas via Tailscale (rede privada)

## 6. MCP Servers (Claude Code CLI)

Configurados em `.mcp.json`:
- **filesystem-vaio** — acesso ao workspace `/home/vlps/fabrica-4.0/` no Vaio
- **git** — operações git
- **postgres** — banco `fabrica`
- **terminal** — comandos shell via `mcp-server-commands`

## 7. Projetos

Cada projeto em `projects/<nome>/` com seu próprio `CLAUDE.md`.
Documentação estratégica em `fabrica/`.
Decisões arquiteturais em `docs/decisions.md`.
