# Fábrica 4.0 — Workspace Rules

> **Status:** Projeto em bancada — revisão arquitetural em andamento (ADR-018). Ver `fabrica/Estado da Implementacao.md`.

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
| claude-proxy | `http://100.118.124.113:8282` | systemd (Pop!OS) |

**3 stacks separadas:** `docker-compose.yml` (fabrica), `dify/docker-compose.yaml`, `langfuse/docker-compose.yml`.

**Bancos:** `fabrica` (n8n, pgvector), `dify` (apps, providers), `langfuse` (traces). User: `fabrica`.

## 3. LLM Strategy

- **LiteLLM :4000** — proxy unificado, todas chamadas rastreadas no Langfuse
- **Routing: `usage-based-routing`** — roteia para o provider com maior quota disponível
- `fabrica-default` = pool: Gemini Flash x2 contas + kimi-k2 (Groq) -> fallback OpenRouter
- **Sem modelos locais** — Ollama removido (ADR-009); qwen3-32b removido (thinking mode forcado)
- **claude-proxy** (Pop!OS:8282) — assinatura Claude Code exposta como OpenAI-compatible (ADR-016)
- **n8n classifier** — routing semantico via workflow n8n (ADR-017; candidato a remocao — ADR-018)

**Roteamento semantico — tags no system prompt:**

| Tag | Modelo | Uso |
|---|---|---|
| `[TASK:CODE]` | `kimi-k2` | Groq — bash, git, docker |
| `[TASK:REASON]` | `claude-code-opus` | Claude Opus 4.6 via assinatura |
| `[TASK:FAST]` | `gemini-31-lite` | Gemini Flash Lite x2 contas |
| sem tag | `fabrica-default` | kimi-k2 + Gemini Flash (usage-based) |

**Modelos disponiveis:**

| Modelo | Provider | Tier |
|---|---|---|
| `fabrica-default` | Pool: kimi-k2 + Gemini Flash x2 | padrao |
| `gemini-31-pro` | Gemini 3.1 Pro Preview x2 | pool (fallback [TASK:REASON]) |
| `gemini-31-lite` | Gemini 3.1 Flash Lite Preview x2 | pool [TASK:FAST] |
| `gemini-3.1-pro-preview` | Google x2 contas | mais capaz |
| `gemini-3.1-flash-lite-preview` | Google x2 contas | mais rapido/barato |
| `gemini-3-pro-preview` | Google x2 contas | geracao anterior pro |
| `gemini-3-flash-preview` | Google x2 contas | geracao anterior flash |
| `gemini-2.5-pro` | Google x2 contas | estavel, pro |
| `gemini-2.5-flash` | Google x2 contas | estavel, flash |
| `gemini-2.5-flash-lite` | Google x2 contas | estavel, lite |
| `gemini-2.0-flash` | Google x2 contas | geracao anterior |
| `gemini-pro-latest` / `gemini-flash-latest` / `gemini-flash-lite-latest` | Google | aliases |
| `kimi-k2` | Groq | free tier, rapido |
| `claude-code-opus` | claude-proxy Pop!OS:8282 | **Opus 4.6 via assinatura** |
| `claude-code-sonnet` | claude-proxy Pop!OS:8282 | Sonnet 4.6 via assinatura |
| `claude-code-haiku` | claude-proxy Pop!OS:8282 | Haiku 4.5 via assinatura |
| `claude-sonnet` | Anthropic direto | sem creditos no momento |
| `gpt-4o` | OpenAI direto | verificar se ativo |
| `claude-sonnet-or` / `gpt-4o-or` | OpenRouter | pago, fallback |

## 4. MCP Bridges (n8n -> host)

```
Terminal: POST http://100.97.151.92:5678/webhook/f1a2b3c4-1111-1111-1111-000000000001/webhook/mcp-terminal
          Body: {"command": "ls /workspace"}

Git:      POST http://100.97.151.92:5678/webhook/f2a3b4c5-2222-2222-2222-000000000002/webhook/mcp-git
          Body: {"repo_path": "/workspace", "git_args": "log --oneline -5"}

/workspace = /home/vlps/fabrica-4.0 (montado no container)
```

## 5. Dify — Apps e Tool Providers

| App | ID | API Key | Tipo | Funcao |
|---|---|---|---|---|
| Fabrica — Intake de Projetos | (ver DB) | (console) | agent-chat | Coleta briefing de novos projetos |
| Fabrica — Agente de Configuracao | `053f98f0-2b27-4ba3-b1ba-1ff57c4960b1` | `app-TQ3LbZCqfmSJaHMV1HTZQ7TT` | agent-chat | Terminal bash + Git + Docker + Knowledge Base |

**Knowledge Base "Fabrica 4.0"** — ID: `415f7e79-f30f-4428-a634-af7d108ba97a`
- 4 documentos indexados: CLAUDE.md, docs/decisions.md, docs/runbook.md, Estado da Implementacao.md
- Modo: `economy` (keyword search BM25) — embeddings Gemini v1beta incompativeis (divida tecnica)
- Atualizar docs: reupload via Console API `POST /console/api/datasets/{id}/documents`

Tool provider `mcp-bridges` configurado (OpenAPI spec -> n8n webhooks acima).
- UUID no DB: `e8cbb2eb-3802-4b7b-8425-d34770fbd676`
- **IMPORTANTE:** ao configurar tools em `agent_mode`, usar o UUID da `tool_api_providers.id`, nao o nome.

## 6. Dify — Como Configurar (sem browser)

**Hierarquia:** Console API -> SQL direto -> browser (ultimo recurso).

### Console API (metodo preferido)

```bash
# Login — senha em Base64 (requisito do Dify v1.13+)
PASS_B64=$(echo -n "fabrica4.0" | base64)
curl -s -c /tmp/dify_cookies.txt \
  -X POST http://100.97.151.92:3000/console/api/login \
  -H 'Content-Type: application/json' \
  -d "{\"email\":\"victorlps@gmail.com\",\"password\":\"$PASS_B64\"}" > /dev/null

CSRF=$(grep 'csrf_token' /tmp/dify_cookies.txt | awk '{print $NF}')

# Chamadas subsequentes (header X-CSRF-Token obrigatorio, nao X-CSRFToken)
curl -s -b /tmp/dify_cookies.txt -H "X-CSRF-Token: $CSRF" \
  'http://100.97.151.92:3000/console/api/apps?limit=10'
```

| Endpoint | Metodo | Funcao |
|---|---|---|
| `/console/api/apps` | GET | Listar apps |
| `/console/api/apps/{id}/model-config` | POST | Atualizar modelo/prompt |
| `/console/api/workspaces/current/tool-providers` | GET | Listar tool providers |
| `/console/api/workspaces/current/providers` | GET | Listar LLM providers |

### SQL direto (fallback)

```bash
ssh vaio "docker exec fabrica-postgres psql -U fabrica -d dify -c 'SELECT name FROM tool_api_providers;'"
```

| Tabela | O que contem |
|---|---|
| `providers` | LLM providers e API keys |
| `tool_api_providers` | Tool providers customizados (mcp-bridges) |
| `apps` | Apps criados |
| `app_model_configs` | Modelo e system prompt por app |
| `tracing_app_configs` | Configuracao Langfuse por app |
| `datasets` | Knowledge bases criadas |
| `document_segments` | Chunks indexados das knowledge bases |

## 7. Convencoes

- **Codigo**: ingles | **UI/mensagens**: portugues
- **Branches**: `feat/`, `fix/`, `chore/` | **Commits**: conventional commits
- Workflows n8n exportados em `n8n/workflows/` apos alteracao
- Credenciais em `.env` — nunca hardcodar

## 8. MCP Servers (Claude Code CLI)

`.mcp.json` no Vaio: filesystem, git, postgres (`fabrica`), terminal.

## 9. Referencias

- Decisoes arquiteturais: `docs/decisions.md` (ADR-001 a ADR-018)
- Runbook operacional: `docs/runbook.md`
- Estado vs. Fundamentacao: `fabrica/Estado da Implementacao.md`
- Projetos: `projects/<nome>/CLAUDE.md`
