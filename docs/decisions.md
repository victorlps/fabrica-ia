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
