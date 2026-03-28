# Estado da Implementação — Fábrica 4.0

> Contraponto entre a visão original (*Fundamentação da Fábrica de Software*) e o que está efetivamente implementado em 2026-03-28.

---

## Resumo Executivo

| Componente | Status |
|---|---|
| Topologia (Vaio / Pop!OS / Tailscale) | ✅ Conforme |
| Dify (orquestração, RAG, interface) | ✅ RAG configurado — 4 docs indexados |
| n8n (automação determinística) | ⚠️ Parcial — sem pipeline de fabricação |
| Cloud LLMs (sem locais) | ✅ Conforme — Ollama removido |
| Roteamento Semântico (modelo certo por tipo de requisição) | ✅ LiteLLM hook + system tags (ADR-015) |
| LiteLLM (roteador central + observabilidade) | ✅ Usage-based routing ativo (ADR-012) |
| Langfuse (observabilidade) | ✅ Traces chegando — fix aplicado 2026-03-28 (ADR-013) |
| Supabase Cloud (BaaS por projeto) | ⚠️ Decisão correta, sem uso real ainda |
| MCP Servers | ⚠️ Parcial — ponte n8n ativa, falta integração Dify |
| Processo de Fabricação (pipeline completo) | ❌ Apenas fase Briefing implementada |
| GitOps (versionamento de estado) | ⚠️ Parcial — workflows n8n exportados, configs Dify não |

---

## 1. Topologia

**Fundamentação:** Ecossistema fechado via Tailscale. Pop!OS (15GB RAM) como Centro de Comando com Cursor/Cline. Vaio (7.6GB RAM) como Chão de Fábrica headless, rodando **menos de 3GB de RAM** em serviços.

**Realidade:**

| Item | Status |
|---|---|
| Vaio headless 24/7 | ✅ |
| Tailscale como bridge (100.97.151.92 / 100.118.124.113) | ✅ |
| Pop!OS como dev station puro (sem serviços) | ✅ |
| Meta de < 3GB RAM no Vaio | ⚠️ 4.1GB / 7.8GB usados — dentro do aceitável após remoção do Ollama |

**Nota:** O Ollama estava consumindo 7g dos 7.6g disponíveis, violando o princípio de "orquestração leve". Foi removido nesta sessão.

---

## 2. Dify — Painel de Controle e Cérebro

**Fundamentação:** Interface gráfica independente de CLIs. Gerencia workflows lógicos e RAG. Aponta para PostgreSQL central.

**Realidade:**

| Item | Status |
|---|---|
| Instalado (v1.13.2, porta 3000) | ✅ |
| Aponta para `fabrica-postgres` (pgvector) | ✅ |
| Providers configurados: Anthropic + OpenAI + Gemini + Groq | ✅ |
| App "Fábrica — Intake de Projetos" criado | ✅ |
| Langfuse tracing configurado no app | ✅ |
| RAG / base de conhecimento configurada | ✅ 4 docs: CLAUDE.md, ADRs, runbook, Estado da Implementacao |
| Configs exportadas para GitOps | ❌ Pendente |

---

## 3. n8n — Esteiras e Braços Robóticos

**Fundamentação:** Motor de automação determinística. Executa rotas definidas pelo Dify: sincroniza repositórios, aciona APIs.

**Realidade:**

| Item | Status |
|---|---|
| Rodando (porta 5678) | ✅ |
| Integrado com Langfuse via HTTP | ✅ |
| 1 workflow de produto (Auri — Mediação IA) | ✅ |
| MCP Terminal Bridge (`/webhook/.../mcp-terminal`) | ✅ Ativo e testado |
| MCP Git Bridge (`/webhook/.../mcp-git`) | ✅ Ativo (limitação: roda no container, não no host) |
| Pipeline de fabricação (Briefing → Dev → Deploy) | ❌ Não implementado |

**Limitação atual dos bridges MCP:** os workflows `Execute Command` rodam dentro do container `fabrica-n8n`. Para acessar o repositório do host (`/home/vlps/fabrica-4.0`), é necessário montar o volume no compose ou usar o n8n SSH node apontando para localhost. Isso é o próximo passo para fechar o loop.

**URLs de produção dos bridges:**
```
Terminal: POST http://100.97.151.92:5678/webhook/f1a2b3c4-1111-1111-1111-000000000001/webhook/mcp-terminal
          Body: {"command": "echo hello"}

Git:      POST http://100.97.151.92:5678/webhook/f2a3b4c5-2222-2222-2222-000000000002/webhook/mcp-git
          Body: {"repo_path": "/workspace/projeto", "git_args": "log --oneline -5"}
```

---

## 4. Cloud LLMs — Motores Cognitivos

**Fundamentação:** *"Em vez de usar Ollama localmente (o que consumiria recursos massivos do hardware), a Fábrica conectará o Dify e o Cursor a APIs de IA em Nuvem."*

**Realidade:**

| Provider | Status |
|---|---|
| Anthropic Claude (principal) | ✅ Configurado no Dify e no LiteLLM |
| Google Gemini Flash | ✅ Configurado no Dify e no LiteLLM |
| OpenAI GPT-4o | ✅ Configurado no Dify e no LiteLLM |
| Groq (free tier, ~300 tokens/s) | ✅ Adição não prevista, valiosa como fallback |
| OpenRouter (fallback gerenciado) | ✅ Configurado no LiteLLM |
| **Ollama (LLMs locais)** | **✅ Removido** — contradizia a fundamentação, consumia 7g |

---

## 5. LiteLLM — Roteador Central (adição não prevista)

**Fundamentação:** Não mencionado.

**Realidade:** Evolução natural e positiva da arquitetura.

**Papel:** Proxy OpenAI-compatible unificando todos os providers. Qualquer cliente (Dify, n8n, scripts) faz chamadas para `http://fabrica-litellm:4000` com um único protocolo.

| Capacidade | Status |
|---|---|
| Roteamento multi-provider | ✅ Gemini ×2 / Groq / OpenRouter / Anthropic / OpenAI |
| Usage-based routing | ✅ Roteia para provider com maior quota disponível (ADR-012) |
| Fallback automático | ✅ Gemini+Groq pool → fallback OpenRouter |
| Observabilidade via Langfuse | ✅ Traces chegando em tempo real (fix ADR-013) |
| Modelo primário (`fabrica-default`) | ✅ Pool: Gemini Flash ×2 + Groq ×2, fallback OpenRouter |

**Arquitetura com LiteLLM:**
```
Dify / n8n / qualquer cliente
        ↓
  LiteLLM :4000  →  Langfuse (todos os traces centralizados)
        ↓
Anthropic / Gemini / OpenAI / Groq / OpenRouter
```

---

## 6. Langfuse — Câmera de Qualidade

**Fundamentação:** Sistema leve (~300 MB) que registra todos os prompts, custos e decisões.

**Realidade:**

| Item | Status |
|---|---|
| Instalado (v3, porta 3001) | ✅ |
| ClickHouse + MinIO + Redis + worker | ✅ Stack mais robusto que o previsto |
| API key ativa (projeto `fabrica-4.0`) | ✅ |
| Tracing configurado no app Dify | ✅ |
| Tracing via LiteLLM (todos os clientes) | ✅ Confirmado com traces reais em 2026-03-28 |
| Footprint real | ⚠️ ~800MB+ — maior que "300MB" da fundamentação |
| Nota: tabelas em `default.traces` (não `langfuse.traces`) | ℹ️ Sem impacto funcional |

---

## 7. Supabase Cloud — Almoxarifado Externo

**Fundamentação:** BaaS por projeto (Auth, Storage, DB). Não self-hosted. Provisionado via Fábrica.

**Realidade:**

| Item | Status |
|---|---|
| Decisão arquitetural mantida (ADR-004) | ✅ |
| Nenhum projeto real ainda | ⚠️ Em espera do pipeline de fabricação |

---

## 8. MCP Servers — Ferramentas de Bancada

**Fundamentação:** MCPs para Dify e n8n tocarem no mundo real: Terminal (crítico), Git, Database (Supabase externo).

**Realidade:**

| MCP | Onde funciona | Status |
|---|---|---|
| MCP-Filesystem | Claude Code CLI | ✅ |
| MCP-Git | Claude Code CLI | ✅ |
| MCP-PostgreSQL | Claude Code CLI | ✅ |
| MCP-Terminal | Claude Code CLI + n8n bridge | ✅ |
| **MCP via Dify** | Não conectado | ❌ Dify não tem acesso direto |
| MCP-Database (Supabase externo) | Não implementado | ❌ Pendente |

**Divergência arquitetural:** A fundamentação prevê MCPs no Dify. Atualmente os MCPs plenos funcionam via Claude Code CLI. A ponte n8n (`mcp-terminal`, `mcp-git` webhooks) resolve parcialmente — Dify pode chamar n8n, que executa comandos — mas os comandos rodam no container, não no host. Próximo passo: montar volume do workspace no container n8n.

---

## 9. Processo de Fabricação

**Fundamentação:** Pipeline agnóstico em 5 etapas:
1. Entrada de Insumos (Briefing no Dify)
2. Moldagem (Design/Arquitetura via MCP-Database → Supabase)
3. Montagem (Desenvolvimento via MCP-Terminal)
4. Acabamento e Testes (QA via n8n + Langfuse)
5. Expedição (Deploy via MCP-Git → GitHub Actions)

**Realidade:**

| Etapa | Status |
|---|---|
| 1. Briefing no Dify (app Intake + template) | ✅ |
| 2. Design/Arquitetura via Supabase | ❌ Sem projeto real ainda |
| 3. Desenvolvimento via MCP-Terminal | ❌ Bridge existe, pipeline não |
| 4. QA via n8n + Langfuse | ❌ Sem workflow de testes |
| 5. Deploy via MCP-Git → GitHub Actions | ❌ Não configurado |

**Único projeto real:** `hello-fabrica` (teste manual, não passou pelo pipeline).

---

## 10. Resiliência e GitOps

**Fundamentação:** Tudo versionado no GitHub. Reconstrução em minutos a partir do Git.

**Realidade:**

| Item | Status |
|---|---|
| `docker-compose.yml` versionado | ✅ |
| Workflows n8n exportados em `n8n/workflows/` | ✅ (3 workflows) |
| Scripts de inicialização em `scripts/` | ✅ |
| Configs do Dify exportadas | ❌ Apenas prompt em `dify/prompts/` |
| `.env` não versionado (.gitignore) | ✅ |
| `.env.example` atualizado | ✅ |
| Runbook operacional (`docs/runbook.md`) | ✅ |
| Decisões arquiteturais (`docs/decisions.md`) | ✅ ADR-001 a ADR-006 |

---

## Pendências Prioritárias

1. ~~**Montar workspace no container n8n**~~ — ✅ `/workspace` montado em `docker-compose.yml`, bridges operam no repo do host
2. ~~**Conectar Dify → n8n**~~ — ✅ Tool `mcp-bridges` inserido em `tool_api_providers` (OpenAPI spec com Terminal + Git)
3. ~~**RAG no Dify**~~ — ✅ Knowledge base ativa (4 docs, economy mode, keyword search)
4. **Implementar pipeline n8n** — workflow completo: Intake aprovado → Supabase → código → deploy
5. ~~**Exportar configs Dify para GitOps**~~ — ✅ System prompt em `dify/prompts/`; model settings via DB
6. **Primeiro projeto real** — passar pelo pipeline completo (Briefing → Deploy)

---

## Infraestrutura Ativa (2026-03-28)

```
Vaio (100.97.151.92) — 18 containers, ~4.1GB RAM usado

Serviço                 Porta    Container
─────────────────────────────────────────────
PostgreSQL (pgvector)   5432     fabrica-postgres
n8n                     5678     fabrica-n8n
Dify (nginx)            3000     dify-nginx-1
Langfuse web            3001     langfuse-web
LiteLLM                 4000     fabrica-litellm
─────────────────────────────────────────────
+ dify-api-1, dify-worker-1, dify-web-1,
  dify-redis-1, dify-sandbox-1, dify-ssrf_proxy-1,
  dify-worker_beat-1, dify-plugin_daemon-1,
  langfuse-worker, langfuse-clickhouse,
  langfuse-redis, langfuse-minio
```
