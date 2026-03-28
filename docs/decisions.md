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
**Data:** 2026-03-28 | **Status:** Aceita
`router_settings.routing_strategy: usage-based-routing` no `litellm/config.yaml`. `fabrica-default` é um pool de 4 entradas: Gemini Flash ×2 contas (1M TPM cada) + Groq qwen3-32b + Groq kimi-k2 (6K TPM cada). Fallback final para OpenRouter (pago).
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
**Data:** 2026-03-28 | **Status:** Aceita

Cada app Dify declara sua categoria via tag no system prompt. LiteLLM `async_pre_call_hook` (CustomLogger) intercepta chamadas para `fabrica-default` e roteia para o modelo adequado:

| Tag | Modelo | Uso |
|---|---|---|
| `[TASK:CODE]` | `qwen3-32b` (Groq) | bash, git, docker, programação |
| `[TASK:REASON]` | `gemini-2.5-pro` | análise arquitetural, decisões complexas |
| `[TASK:FAST]` | `gemini-2.5-flash` | lookup rápido, respostas curtas |
| sem tag | `fabrica-default` | pool usage-based existente |

**Razão:** n8n como proxy LLM é inviável por falta de SSE streaming. Dify Workflow perde as agent tools (mcp_terminal, mcp_git). Hook Python é universal, sem overhead, auditável via Langfuse. Tags são explícitas — evitam heurísticas frágeis baseadas em conteúdo.

**Implementação:** `litellm/router_plugin.py` montado em `/app/router_plugin.py` no container. Config: `litellm_settings.callbacks: ["router_plugin.router_plugin"]`. Agente de Configuração tem `[TASK:CODE]` no topo do system prompt. Exportar instância no módulo (`router_plugin = RouterPlugin()`) resolve `missing argument self` do LiteLLM.
