# Estado da Implementação — Fábrica 4.0

> Contraponto entre a visão original (*Fundamentação da Fábrica de Software*) e o que está efetivamente implementado.
> **Status em 2026-03-29: Projeto em bancada — revisão arquitetural em andamento (ver ADR-018).**

---

## Resumo Executivo

| Componente | Status |
|---|---|
| Topologia (Vaio / Pop!OS / Tailscale) | ✅ Conforme |
| Dify (orquestração, RAG, interface) | ⚠️ Parcial — RAG com BM25 apenas (embeddings quebrados) |
| n8n (automação determinística) | ⚠️ Parcial — sem pipeline de fabricação; classifier no hot path (dívida técnica) |
| Cloud LLMs (sem locais) | ✅ Conforme — Ollama removido |
| Roteamento Semântico | ✅ Funcional via tags + router_plugin (ADR-015/017) |
| LiteLLM (roteador central + observabilidade) | ✅ Usage-based routing ativo (ADR-012) |
| Langfuse (observabilidade) | ✅ Traces chegando — dados ainda não analisados ativamente |
| claude-proxy (assinatura Claude Code) | ✅ Funcional com HTTP 429 em rate limit (ADR-016) |
| Supabase Cloud (BaaS por projeto) | ⚠️ Decisão correta, sem uso real ainda |
| MCP Servers | ✅ Bridges n8n ativos + Dify Agente de Configuração (ADR-014) |
| Memória persistente | ❌ Não existe — maior lacuna atual |
| Processo de Fabricação (pipeline completo) | ❌ Apenas fase Briefing implementada |
| GitOps (versionamento de estado) | ⚠️ Parcial — workflows n8n exportados, configs Dify não |

---

## 1. Topologia

**Fundamentação:** Ecossistema fechado via Tailscale. Pop!OS (15GB RAM) como Centro de Comando. Vaio (7.6GB RAM) como Chão de Fábrica headless, rodando **menos de 3GB de RAM** em serviços.

**Realidade:**

| Item | Status |
|---|---|
| Vaio headless 24/7 | ✅ |
| Tailscale como bridge (100.97.151.92 / 100.118.124.113) | ✅ |
| Pop!OS como dev station puro (sem serviços) | ✅ |
| Meta de < 3GB RAM no Vaio | ⚠️ ~4.1GB / 7.8GB usados — dentro do aceitável após remoção do Ollama |

---

## 2. Dify — Painel de Controle e Cérebro

**Realidade:**

| Item | Status |
|---|---|
| Instalado (v1.13.2, porta 3000) | ✅ |
| App "Fábrica — Intake de Projetos" | ✅ |
| App "Fábrica — Agente de Configuração" | ✅ Funcional (ADR-014) |
| Langfuse tracing | ✅ |
| RAG / Knowledge Base | ⚠️ BM25 apenas — embeddings Gemini v1beta incompatíveis |
| Configs exportadas para GitOps | ❌ Pendente |

**Dívida técnica:** Dify como agente de desenvolvimento é inferior ao Claude Code — 30 rounds máximos, cada tool call tem 3 hops (Dify → OpenAPI → n8n → host), sem contexto semântico de código.

---

## 3. n8n — Esteiras e Braços Robóticos

**Realidade:**

| Item | Status |
|---|---|
| Rodando (porta 5678) | ✅ |
| MCP Terminal Bridge | ✅ Ativo e testado |
| MCP Git Bridge | ✅ Ativo e testado |
| LLM Classifier workflow | ✅ Funcional (após múltiplos fixes — ver ADR-017) |
| Pipeline de fabricação (Briefing → Dev → Deploy) | ❌ Não implementado |

**URLs de produção dos bridges:**
```
Terminal: POST http://100.97.151.92:5678/webhook/f1a2b3c4-1111-1111-1111-000000000001/webhook/mcp-terminal
          Body: {"command": "echo hello"}

Git:      POST http://100.97.151.92:5678/webhook/f2a3b4c5-2222-2222-2222-000000000002/webhook/mcp-git
          Body: {"repo_path": "/workspace/projeto", "git_args": "log --oneline -5"}
```

**Dívida técnica:** n8n classifier no hot path de todo request `fabrica-default` adiciona 100-500ms de latência para executar um `if/else`. Candidato a remoção (ADR-018).

---

## 4. Cloud LLMs — Motores Cognitivos

| Provider | Status |
|---|---|
| Google Gemini Flash ×2 contas | ✅ Pool principal |
| kimi-k2 (Groq) | ✅ Substituto do qwen3-32b para [TASK:CODE] |
| ~~qwen3-32b (Groq)~~ | ❌ Removido — thinking mode forçado esgotava tokens |
| OpenRouter | ✅ Fallback final |
| claude-proxy → Opus/Sonnet/Haiku via assinatura | ✅ Funcional (ADR-016) |
| Anthropic API direta | ⚠️ Sem créditos |

---

## 5. LiteLLM — Roteador Central

| Capacidade | Status |
|---|---|
| Roteamento multi-provider | ✅ |
| Usage-based routing | ✅ |
| Fallback automático | ✅ |
| Observabilidade via Langfuse | ✅ |
| router_plugin (semantic routing) | ✅ Consulta n8n classifier (ADR-017) |
| request_timeout | ✅ 120s (aumentado de 60s para claude-proxy) |

---

## 6. claude-proxy — Assinatura Claude Code

| Item | Status |
|---|---|
| FastAPI em Pop!OS:8282 | ✅ |
| Serviço systemd com linger | ✅ |
| Modelos: opus/sonnet/haiku 4.x | ✅ |
| HTTP 429 em rate limit | ✅ Fix 2026-03-29 — LiteLLM aciona fallback |
| Fallback configurado: gemini-31-pro | ✅ |

---

## 7. Langfuse — Câmera de Qualidade

| Item | Status |
|---|---|
| Instalado (v3, porta 3001) | ✅ |
| Tracing via LiteLLM | ✅ |
| Análise ativa dos dados | ❌ Pendente — dados chegando mas não usados para otimização |

---

## 8. MCP Servers — Ferramentas de Bancada

| MCP | Onde funciona | Status |
|---|---|---|
| MCP-Filesystem | Claude Code CLI | ✅ |
| MCP-Git | Claude Code CLI | ✅ |
| MCP-PostgreSQL | Claude Code CLI | ✅ |
| MCP-Terminal | Claude Code CLI + n8n bridge | ✅ |
| MCP via Dify | Agente de Configuração | ✅ Terminal + Git via mcp-bridges |
| Memória persistente (MCP) | Nenhum | ❌ Maior gap atual |

---

## 9. Processo de Fabricação

| Etapa | Status |
|---|---|
| 1. Briefing no Dify | ✅ |
| 2. Design/Arquitetura via Supabase | ❌ |
| 3. Desenvolvimento via MCP-Terminal | ⚠️ Capacidade existe, pipeline formal não |
| 4. QA via n8n + Langfuse | ❌ |
| 5. Deploy via MCP-Git → GitHub Actions | ❌ |

---

## 10. Dívida Técnica Identificada (2026-03-29)

Análise aprofundada da sessão de 2026-03-29 identificou os seguintes problemas:

### 10.1 n8n no hot path de routing
Cada request para `fabrica-default` faz um POST ao n8n (100-500ms, sujeito a falhas) para executar um `if/else`. Latência desnecessária, gerou múltiplos bugs de implementação (versioning do workflow, sandbox do Code node, path do body). A "visualidade" do n8n justificaria a complexidade apenas se a lógica fosse editada frequentemente — não é o caso.

### 10.2 Dify como agente de desenvolvimento
Para tarefas de desenvolvimento e infraestrutura, o Dify é inferior ao Claude Code:
- 30 rounds máximos no ReAct loop
- Cada tool call tem 3 hops de latência (Dify → OpenAPI spec → n8n webhook → execução no host)
- Sem indexação semântica de código
- Sem contexto persistente entre sessões

O Claude Code tem execução direta, sem limite de rounds, e nativamente entende arquivos e código.

### 10.3 Knowledge Base BM25
O plugin de embeddings Gemini v1beta está incompatível com a versão atual do Dify. O modo `economy` usa BM25 (busca por palavra-chave, 2001). Busca por "como colocar em produção?" não retorna documentos sobre "deploy".

### 10.4 Sem memória persistente
Cada sessão começa do zero. O contexto da Fábrica (decisões, estado, padrões) precisa ser reaprendido a cada conversa. CLAUDE.md ajuda mas é estático e não aprende com o uso.

### 10.5 Token waste em claude-proxy
O histórico de conversa é serializado como bloco de texto no system prompt (não como turnos reais). O modelo processa esse contexto com menor eficiência que usaria em conversa multi-turn nativa. Sem compressão de histórico longo.

---

## 11. Próxima Fase (Bancada)

Ver ADR-018 para detalhes. Prioridade:

1. **Memória semântica persistente** — MCP server com pgvector + embeddings funcionais
2. **Remover n8n do routing hot path** — inline em router_plugin.py, 0ms de overhead
3. **Corrigir embeddings** — provider funcional para Knowledge Base semântica
4. **Claude Code headless** — executor de tarefas complexas em vez de Dify agent
5. **Análise Langfuse** — otimizar routing por qualidade de resposta, não só custo

---

## Infraestrutura Ativa (2026-03-29)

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

Pop!OS (100.118.124.113)
  claude-proxy           8282     systemd user service
```

## Apps Dify Ativos

| App | API Key | Capacidades |
|---|---|---|
| Fábrica — Intake de Projetos | (console) | Coleta briefing de projetos |
| Fábrica — Agente de Configuração | `app-TQ3LbZCqfmSJaHMV1HTZQ7TT` | Terminal bash + Git + Docker via mcp-bridges |
