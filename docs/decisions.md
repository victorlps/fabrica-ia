# Decisões Arquiteturais — Fábrica 4.0

## ADR-001: Arquitetura MCP-First
**Data:** 2026-03-22
**Status:** Aceita

Agentes IA operam via MCP servers (Filesystem, Git, PostgreSQL) em vez de gerar texto descritivo sobre ações. Isso garante rastreabilidade e reversibilidade.

## ADR-002: Vaio como Servidor de Infraestrutura
**Data:** 2026-03-22
**Status:** Aceita

O Mac de Victor é client puro (terminal + browser). Toda infraestrutura pesada (Docker, PostgreSQL, n8n) roda no Vaio (Ubuntu 24.04, i5-6200U, 8GB RAM). Acesso via SSH/Tailscale.

**Motivação:** Evitar consumo de recursos no Mac de desenvolvimento; ter servidor dedicado sempre ligado.

## ADR-003: pgvector em vez de ChromaDB
**Data:** 2026-03-22
**Status:** Aceita

Vector store implementado como schema `memory` dentro do PostgreSQL principal (extensão pgvector). Elimina ChromaDB como serviço separado, reduzindo complexidade operacional.

## ADR-004: Supabase Cloud para Produtos
**Data:** 2026-03-22
**Status:** Aceita

Backends de produtos (ex: AI Concilia) usam Supabase Cloud free tier — separado da infra da fábrica. Self-hosted Supabase foi descartado por consumo de RAM excessivo.

## ADR-005: Sprint 1 Scope
**Data:** 2026-03-22
**Status:** Aceita

Sprint 1 foca em: PostgreSQL/pgvector + n8n + Git MCP + Filesystem MCP. Playwright MCP e integrações externas ficam para Sprint 2.

## ADR-006: Reset da Infra Anterior
**Data:** 2026-03-22
**Status:** Aceita

Containers da iteração anterior (n8n, postgres ankane/pgvector, nginx_proxy, portainer) foram removidos. Fábrica 4.0 usa imagens e volumes nomeados com prefixo `fabrica-`/`fabrica_` para isolamento.

## ADR-007: Dify como Interface de Orquestração
**Data:** 2026-03-27 | **Status:** Aceita
Dify v1.13.2 (porta 3000) como painel gráfico principal. Providers: Anthropic + OpenAI + Gemini + Groq. Aponta para `fabrica-postgres` com pgvector.
**Razão:** elimina CLI para criar/gerenciar agentes IA; interface visual para workflows e RAG.

## ADR-008: Langfuse v3 como Camada de Observabilidade
**Data:** 2026-03-27 | **Status:** Aceita
Langfuse v3 (porta 3001) com ClickHouse + MinIO + Redis. Rastreia prompts, custos e latências de Dify e LiteLLM.
**Razão:** auditar alucinações e controlar gastos com APIs em nuvem.

## ADR-009: Remoção do Ollama
**Data:** 2026-03-27 | **Status:** Aceita
Ollama removido do `docker-compose.yml` e `litellm/config.yaml`.
**Razão:** consumia 7g dos 7.6g de RAM disponíveis, contradizendo o princípio de "orquestração leve" da Fundamentação. Substituído por Groq (free tier) e Gemini Flash.

## ADR-010: LiteLLM como Proxy Unificado
**Data:** 2026-03-27 | **Atualizado:** 2026-03-28 | **Status:** Aceita
LiteLLM (porta 4000) como proxy OpenAI-compatible. `success_callback: ["langfuse"]` para traces centralizados.
**Razão:** qualquer cliente usa um único endpoint; fallback e observabilidade transparentes.
**Nota:** arquitetura de routing evoluída — ver ADR-012.

## ADR-011: n8n MCP Bridges
**Data:** 2026-03-27 | **Status:** Aceita
Dois webhooks n8n (`mcp-terminal`, `mcp-git`) expõem operações de shell e git para o Dify. `/workspace` = `/home/vlps/fabrica-4.0` montado no container. `NODES_EXCLUDE: "[]"` re-habilita `executeCommand` (bloqueado por padrão no n8n v2).
**Razão:** permite que agentes IA atuem no filesystem sem depender exclusivamente do Claude Code CLI.

## ADR-012: LiteLLM Usage-Based Routing
**Data:** 2026-03-28 | **Atualizado:** 2026-03-29 | **Status:** Aceita
`router_settings.routing_strategy: usage-based-routing` no `litellm/config.yaml`. `fabrica-default` é um pool de 3 entradas: Gemini Flash ×2 contas (1M TPM cada) + kimi-k2 (Groq, 6K TPM). Fallback final para OpenRouter (pago).

**Atualização 2026-03-29:** qwen3-32b removido do pool. O modelo força extended thinking no Groq (tags `<think>`) sem API para desabilitar — com tokens limitados, o thinking esgotava toda a quota sem produzir resposta útil. Substituído por kimi-k2 (Groq free tier, sem thinking mode).

**Razão:** roteamento estático em `fabrica-default` causava uso concentrado em uma conta e falha sem recovery automático quando quota esgotava. Usage-based-routing balanceia automaticamente por quota disponível em tempo real, sem intervenção manual.

## ADR-013: Fix Langfuse — Env Vars Estáticos no Container
**Data:** 2026-03-28 | **Status:** Aceita
`docker restart` não recarrega variáveis de ambiente. O container `fabrica-litellm` estava com env vars obsoletos (`LANGFUSE_BASE_URL` em vez de `LANGFUSE_HOST`; keys antigas). O SDK Python 2.x lê `LANGFUSE_HOST`; sem ele, conectava ao `cloud.langfuse.com` → 401. Correção: `docker compose up -d --force-recreate`.
**Regra:** sempre usar `docker compose up -d` (não restart) ao alterar `.env`. Traces estão em `default.traces` no ClickHouse (não no DB `langfuse` — sem impacto funcional, resultado de migration URL sem database especificado).

## ADR-014: Dify Agente de Configuração + n8n com Docker CLI
**Data:** 2026-03-28 | **Status:** Aceita

Dois cambios simultâneos:

**1. n8n com Docker CLI:** `docker-compose.yml` alterado para usar `build: ./docker/n8n` (Dockerfile multi-stage) em vez de `image: n8nio/n8n:latest`. O binário `docker` é copiado da imagem `docker:27-cli`. GID 988 (docker group no host) adicionado ao usuário `node`. Docker socket montado: `/var/run/docker.sock:/var/run/docker.sock`. `/workspace` agora montado read-write (era `:ro`).

**2. Dify Agente de Configuração:** App `agent-chat` criado no Dify (ID: `053f98f0-2b27-4ba3-b1ba-1ff57c4960b1`, API key: `app-TQ3LbZCqfmSJaHMV1HTZQ7TT`). Model: `fabrica-default` via LiteLLM. Strategy: `react`. Tools: `mcp_terminal` + `mcp_git` do provider `mcp-bridges` (UUID: `e8cbb2eb-3802-4b7b-8425-d34770fbd676`).

**Razão:** fechar o loop Dify → n8n → host. Antes, o n8n executava comandos dentro do container sem acesso ao Docker daemon nem ao workspace em modo escrita. Agora o Agente de Configuração tem capacidades equivalentes ao Claude Code CLI: leitura e escrita de arquivos, terminal bash completo, gestão de containers Docker.

**Nota técnica:** `provider_id` nas tools do `agent_mode` deve ser o UUID da `tool_api_providers.id`, não o nome. Usar o nome causa `invalid input syntax for type uuid` que aborta a transação e falha silenciosamente.

## ADR-015: Roteamento Semântico via LiteLLM Hook + System Tags
**Data:** 2026-03-28 | **Atualizado:** 2026-03-29 | **Status:** Aceita — Supersedida parcialmente por ADR-017

Cada app Dify declara sua categoria via tag no system prompt. LiteLLM `async_pre_call_hook` (CustomLogger) intercepta chamadas para `fabrica-default` e roteia para o modelo adequado.

**Estado atual (após ADR-016, ADR-017 e atualização 2026-03-29):**

| Tag | Modelo | Uso |
|---|---|---|
| `[TASK:CODE]` | `kimi-k2` (Groq) | bash, git, docker, programação |
| `[TASK:REASON]` | `claude-code-opus` | análise arquitetural, via claude-proxy (assinatura) |
| `[TASK:FAST]` | `gemini-31-lite` | lookup rápido, respostas curtas |
| sem tag | `fabrica-default` | pool usage-based existente |

**Nota:** routing por keywords de conteúdo foi removido. Apenas tags explícitas no system prompt acionam modelos específicos. Keyword routing para claude-code-opus causava timeouts (30-90s por request).

**Implementação:** `litellm/router_plugin.py` montado em `/app/router_plugin.py` no container. Config: `litellm_settings.callbacks: ["router_plugin.router_plugin"]`. A classificação foi movida para n8n (ADR-017) e depois simplificada de volta ao Python inline (ADR-018).

## ADR-016: claude-proxy — Assinatura Claude Code via FastAPI (Pop!OS)
**Data:** 2026-03-28 | **Atualizado:** 2026-03-29 | **Status:** Aceita

Servidor FastAPI no Pop!OS (100.118.124.113:8282) que envolve o `claude` CLI como endpoint OpenAI-compatible. Permite que Dify/n8n/LiteLLM usem Opus 4.6, Sonnet 4.6 e Haiku 4.5 da assinatura Claude Code sem créditos de API.

**Modelos expostos:**
- `claude-code-opus` → `claude-opus-4-6`
- `claude-code-sonnet` → `claude-sonnet-4-6`
- `claude-code-haiku` → `claude-haiku-4-5-20251001`

**Implementação:** `claude-proxy/proxy.py` (FastAPI + uvicorn). Serviço systemd `~/.config/systemd/user/claude-proxy.service` com `loginctl enable-linger`. Executa: `claude -p PROMPT --output-format stream-json --verbose --no-session-persistence --mcp-config '{"mcpServers":{}}' --strict-mcp-config --model MODEL`. Converte stream-json → SSE OpenAI-compatible (pseudo-streaming: resposta completa em um chunk). Acessível via Tailscale de qualquer serviço no Vaio.

**Fix 2026-03-29:** Quando Claude atinge o limite diário da assinatura, o CLI retorna uma mensagem de erro como texto normal. O proxy retornava HTTP 200 com esse texto — LiteLLM não acionava fallback. Corrigido: `extract_result()` detecta frases de rate limit e retorna HTTP 429, acionando o fallback configurado no LiteLLM.

**Razão:** API Claude tem crédito zero; assinatura Claude Code usa OAuth interno do CLI — inacessível por Dify/LiteLLM diretamente. Proxy local resolve ambos: usa OAuth existente e expõe interface padrão OpenAI.

## ADR-017: n8n como Classificador de Modelo
**Data:** 2026-03-28 | **Atualizado:** 2026-03-29 | **Status:** Aceita — Candidata a remoção (ver ADR-018)

A lógica de routing de modelos foi movida do `router_plugin.py` para um workflow n8n visual. O `router_plugin.py` virou um cliente HTTP fino que consulta o n8n.

**Arquitetura:**
```
Dify → LiteLLM:4000 → router_plugin.async_pre_call_hook
                         POST /webhook/llm-classifier {messages}
                       n8n classifica (JavaScript inline)
                         retorna: {model: "claude-code-opus"}
                       LiteLLM redireciona → modelo real → Dify
```

n8n NÃO fica no caminho da resposta. Apenas classifica (timeout 2s). Streaming Dify ↔ LiteLLM ↔ modelo permanece intacto.

**Workflow n8n:** ID `RjnkiIOPAN6sg1Zv`, webhook `/webhook/llm-classifier`. Exportado em `n8n/workflows/llm-classifier.json`.

**Lógica atual (após fixes 2026-03-29):**
```javascript
// Tags explícitas apenas — sem keyword routing para modelos lentos
if (sys.indexOf('[TASK:CODE]') !== -1)   return [{json: {model: 'kimi-k2'}}];
if (sys.indexOf('[TASK:REASON]') !== -1) return [{json: {model: 'claude-code-opus'}}];
if (sys.indexOf('[TASK:FAST]') !== -1)   return [{json: {model: 'gemini-31-lite'}}];

// Keywords roteiam apenas para modelos rápidos
var isCode = ['docker','bash','git','container','deploy'].some(...);
if (isCode) return [{json: {model: 'kimi-k2'}}];
return [{json: {model: 'fabrica-default'}}];
```

**Bugs resolvidos durante implementação (2026-03-28/29):**
- `respondToWebhook` com `respondWith: "json"` retornava body vazio → corrigido para `allIncomingItems`
- `$input` removido pelo sandbox n8n no Code node v2 → usar `items[0].json` (typeVersion 1)
- n8n executa de `workflow_history.activeVersionId`, não de `workflow_entity.nodes` → edições via REST API devem atualizar ambas as tabelas
- Body do webhook em `items[0].json.body.messages`, não `items[0].json.messages`

**Razão:** lógica de routing em Python é invisível/inauditável. n8n oferece edição visual e histórico de execuções.

**Nota crítica:** essa arquitetura adiciona 100-500ms de latência de rede a cada request para `fabrica-default`. Um `if/else` com hop de rede. A "visualidade" do n8n justifica essa latência apenas se a lógica for realmente editada com frequência. Ver ADR-018.

## ADR-018: Bancada de Projeto — Diagnóstico e Próxima Fase
**Data:** 2026-03-29 | **Status:** Aceita

Sessão de revisão identificou dívida técnica na camada de inteligência. Projeto movido para bancada de redesign.

**O que funciona bem (manter):**
- LiteLLM usage-based routing — acesso máximo a free tiers sem configuração manual
- claude-proxy — assinatura Claude Code via OAuth, HTTP 429 em rate limit funciona
- Langfuse — observabilidade presente, mas dados ainda não analisados ativamente
- n8n para automações assíncronas (triggers, pipelines) — fora do hot path
- Infraestrutura Docker/Vaio/Tailscale — estável

**Dívida técnica identificada:**

| # | Problema | Impacto |
|---|---|---|
| 1 | n8n no hot path de routing | 100-500ms por request, class de bugs (versioning, sandbox, body path) |
| 2 | Dify como agente de desenvolvimento | Inferior ao Claude Code: 30 rounds, 3 hops por tool call, sem contexto de código |
| 3 | Knowledge Base BM25 | Embeddings Gemini v1beta incompatíveis; busca por palavra-chave, não semântica |
| 4 | Sem memória persistente | Cada sessão começa do zero; contexto do projeto reaprendido a cada conversa |
| 5 | Token waste em claude-proxy | Histórico serializado como texto no system prompt; sem compressão |

**Próxima fase planejada (prioridade decrescente):**

1. **Memória semântica persistente** — maior delta de qualidade. MCP server que mantém contexto de decisões, padrões e estado do projeto entre sessões. (mem0, pgvector com embeddings locais, ou custom)
2. **Remover n8n do routing hot path** — inline `if/else` em `router_plugin.py`. Elimina latência, classe de bugs e complexidade de operações. n8n continua para automações assíncronas.
3. **Corrigir embeddings** — trocar Gemini embedding v1beta por provider funcional (Groq não tem; OpenAI `text-embedding-3-small`; ou modelo local via ollama leve)
4. **Claude Code headless para automações complexas** — `claude -p "tarefa"` como executor em vez de Dify agent para tarefas de desenvolvimento. Dify mantido apenas como interface web se necessário.
5. **Análise ativa do Langfuse** — identificar quais modelos, em quais tarefas, produzem respostas aceitáveis com menor latência. Otimizar routing por qualidade, não só custo.

**Razão:** A Fábrica tem excelente infraestrutura de acesso a modelos (free tiers, assinatura, fallback automático) mas fraca infraestrutura de inteligência (sem memória, sem contexto semântico, routing com latência desnecessária). A próxima fase inverte essa prioridade.
