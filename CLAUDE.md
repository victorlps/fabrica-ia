# Fábrica 4.0 — Workspace Rules

## 1. Protocolo

**Autonomia total** (bypassPermissions ativo). Fluxo: Pedido → Execução → Reporte.

Pausar apenas para: `docker compose down -v`, `git push/merge/rebase`, `DROP TABLE`, `DELETE` sem WHERE, modificar `.env`, ops em `/home/vlps/fabrica/` (infra legada).

> Claude Code roda no **Pop!OS**. Usar sempre `ssh vaio "cmd"` para comandos no Vaio.

## 2. Serviços (Vaio — 100.97.151.92)

| Serviço | URL | Container |
|---|---|---|
| Dify | `http://100.97.151.92:3000` | `dify-nginx-1` |
| Langfuse | `http://100.97.151.92:3001` | `langfuse-web` |
| LiteLLM | `http://100.97.151.92:4000` | `fabrica-litellm` |
| n8n | `http://100.97.151.92:5678` | `fabrica-n8n` |
| PostgreSQL | `100.97.151.92:5432` | `fabrica-postgres` |

**3 stacks separadas:** `docker-compose.yml` (fabrica), `dify/docker-compose.yaml`, `langfuse/docker-compose.yml`.

**Bancos:** `fabrica` (n8n, pgvector), `dify` (apps, providers), `langfuse` (traces). User: `fabrica`.

## 3. LLM Strategy

- **LiteLLM :4000** — proxy unificado, todas chamadas rastreadas no Langfuse
- **Routing: `usage-based-routing`** — roteia para o provider com maior quota disponível
- `fabrica-default` = pool: Gemini Flash ×2 contas + Groq (qwen3/kimi) → fallback OpenRouter
- **Sem modelos locais** — Ollama removido (ver ADR-009)
- **Supabase Cloud** para backends de produtos (nunca self-hosted no Vaio)
- Langfuse traces em `default.traces` no ClickHouse (não no DB `langfuse` — sem impacto funcional)
- **claude-proxy** (Pop!OS:8282) — assinatura Claude Code exposta como OpenAI-compatible (ADR-016)
- **n8n classifier** — routing decidido por workflow n8n visual, não em Python (ADR-017)

**Roteamento semântico (ADR-015/017) — tags no system prompt → n8n classifica:**

| Tag | Modelo | Uso |
|---|---|---|
| `[TASK:CODE]` | `qwen3-32b` | Groq — bash, git, docker |
| `[TASK:REASON]` | `claude-code-opus` | Claude Opus 4.6 via assinatura |
| `[TASK:FAST]` | `gemini-31-lite` | Gemini 3.1 Flash Lite ×2 contas |
| sem tag | `fabrica-default` | Groq + Gemini 3 Flash (usage-based) |

**23 modelos disponíveis:**

| Modelo | Provider | Tier |
|---|---|---|
| `fabrica-default` | Pool: Groq ×2 + Gemini 3 Flash ×2 | padrão |
| `gemini-31-pro` | Gemini 3.1 Pro Preview ×2 | pool (fallback [TASK:REASON]) |
| `gemini-31-lite` | Gemini 3.1 Flash Lite Preview ×2 | pool [TASK:FAST] |
| `gemini-3.1-pro-preview` | Google ×2 contas | mais capaz |
| `gemini-3.1-flash-lite-preview` | Google ×2 contas | mais rápido/barato |
| `gemini-3-pro-preview` | Google ×2 contas | geração anterior pro |
| `gemini-3-flash-preview` | Google ×2 contas | geração anterior flash |
| `gemini-2.5-pro` | Google ×2 contas | estável, pro |
| `gemini-2.5-flash` | Google ×2 contas | estável, flash |
| `gemini-2.5-flash-lite` | Google ×2 contas | estável, lite |
| `gemini-2.0-flash` | Google ×2 contas | geração anterior |
| `gemini-pro-latest` / `gemini-flash-latest` / `gemini-flash-lite-latest` | Google | aliases |
| `qwen3-32b` | Groq | free tier, rápido |
| `kimi-k2` | Groq | free tier, rápido |
| `claude-code-opus` | claude-proxy Pop!OS:8282 | **Opus 4.6 via assinatura** |
| `claude-code-sonnet` | claude-proxy Pop!OS:8282 | Sonnet 4.6 via assinatura |
| `claude-code-haiku` | claude-proxy Pop!OS:8282 | Haiku 4.5 via assinatura |
| `claude-sonnet` | Anthropic direto | sem créditos no momento |
| `gpt-4o` | OpenAI direto | verificar se ativo |
| `claude-sonnet-or` / `gpt-4o-or` | OpenRouter | pago, fallback |

## 4. MCP Bridges (n8n → host)

```
Terminal: POST http://100.97.151.92:5678/webhook/f1a2b3c4-1111-1111-1111-000000000001/webhook/mcp-terminal
          Body: {"command": "ls /workspace"}

Git:      POST http://100.97.151.92:5678/webhook/f2a3b4c5-2222-2222-2222-000000000002/webhook/mcp-git
          Body: {"repo_path": "/workspace", "git_args": "log --oneline -5"}

/workspace = /home/vlps/fabrica-4.0 (montado no container)
```

## 5. Dify — Apps e Tool Providers

| App | ID | API Key | Tipo | Função |
|---|---|---|---|---|
| Fábrica — Intake de Projetos | (ver DB) | (console) | agent-chat | Coleta briefing de novos projetos |
| Fábrica — Agente de Configuração | `053f98f0-2b27-4ba3-b1ba-1ff57c4960b1` | `app-TQ3LbZCqfmSJaHMV1HTZQ7TT` | agent-chat | Terminal bash + Git + Docker + Knowledge Base |

**Knowledge Base "Fábrica 4.0"** — ID: `415f7e79-f30f-4428-a634-af7d108ba97a`
- 4 documentos indexados: CLAUDE.md, docs/decisions.md, docs/runbook.md, Estado da Implementacao.md
- Modo: `economy` (keyword search BM25) — sem embeddings (Gemini plugin v1beta incompatível)
- Atualizar docs: reupload via Console API `POST /console/api/datasets/{id}/documents`

Tool provider `mcp-bridges` configurado (OpenAPI spec → n8n webhooks acima).
- UUID no DB: `e8cbb2eb-3802-4b7b-8425-d34770fbd676`
- **IMPORTANTE:** ao configurar tools em `agent_mode`, usar o UUID da `tool_api_providers.id`, não o nome. Usar o nome causa `invalid input syntax for type uuid` silencioso.

## 6. Dify — Como Configurar (sem browser)

**Hierarquia:** Console API → SQL direto → browser (último recurso).

### Console API (método preferido)

```bash
# Login — senha em Base64 (requisito do Dify v1.13+)
PASS_B64=$(echo -n "fabrica4.0" | base64)
curl -s -c /tmp/dify_cookies.txt \
  -X POST http://100.97.151.92:3000/console/api/login \
  -H 'Content-Type: application/json' \
  -d "{\"email\":\"victorlps@gmail.com\",\"password\":\"$PASS_B64\"}" > /dev/null

CSRF=$(grep 'csrf_token' /tmp/dify_cookies.txt | awk '{print $NF}')

# Chamadas subsequentes (header X-CSRF-Token obrigatório, não X-CSRFToken)
curl -s -b /tmp/dify_cookies.txt -H "X-CSRF-Token: $CSRF" \
  'http://100.97.151.92:3000/console/api/apps?limit=10'
```

| Endpoint | Método | Função |
|---|---|---|
| `/console/api/apps` | GET | Listar apps |
| `/console/api/apps/{id}/model-config` | POST | Atualizar modelo/prompt |
| `/console/api/workspaces/current/tool-providers` | GET | Listar tool providers |
| `/console/api/workspaces/current/providers` | GET | Listar LLM providers |

### SQL direto (fallback)

```bash
# Sem -it — não funciona via SSH sem TTY
ssh vaio "docker exec fabrica-postgres psql -U fabrica -d dify -c 'SELECT name FROM tool_api_providers;'"
```

| Tabela | O que contém |
|---|---|
| `providers` | LLM providers e API keys |
| `tool_api_providers` | Tool providers customizados (mcp-bridges) |
| `apps` | Apps criados |
| `app_model_configs` | Modelo e system prompt por app (inclui `dataset_configs`) |
| `tracing_app_configs` | Configuração Langfuse por app |
| `datasets` | Knowledge bases criadas |
| `document_segments` | Chunks indexados das knowledge bases |

## 7. Convenções

- **Código**: inglês | **UI/mensagens**: português
- **Branches**: `feat/`, `fix/`, `chore/` | **Commits**: conventional commits
- Workflows n8n exportados em `n8n/workflows/` após alteração
- Credenciais em `.env` — nunca hardcodar

## 8. MCP Servers (Claude Code CLI)

`.mcp.json` no Vaio: filesystem, git, postgres (`fabrica`), terminal.

## 9. Referências

- Decisões arquiteturais: `docs/decisions.md` (ADR-001 a ADR-014)
- Runbook operacional: `docs/runbook.md`
- Estado vs. Fundamentação: `fabrica/Estado da Implementacao.md`
- Projetos: `projects/<nome>/CLAUDE.md`
