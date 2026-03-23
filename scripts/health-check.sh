#!/usr/bin/env bash
# Fábrica 4.0 — Health Check
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
PASS=0; FAIL=0

ok()   { echo "  [OK]  $1"; PASS=$((PASS + 1)); }
fail() { echo "  [FAIL] $1"; FAIL=$((FAIL + 1)); }
section() { echo; echo "=== $1 ==="; }

section "System"
command -v docker &>/dev/null && ok "docker available" || fail "docker not found"
command -v git    &>/dev/null && ok "git available"    || fail "git not found"
command -v node   &>/dev/null && ok "node available ($(node --version 2>/dev/null))" || fail "node not found"
[ -f "$ROOT_DIR/.env" ]       && ok ".env exists"      || fail ".env missing"
[ -f "$ROOT_DIR/.mcp.json" ]  && ok ".mcp.json exists" || fail ".mcp.json missing"
[ -f "$ROOT_DIR/CLAUDE.md" ]  && ok "CLAUDE.md exists" || fail "CLAUDE.md missing"

section "Docker Containers"
docker ps --format '{{.Names}}\t{{.Status}}' | while IFS=$'\t' read -r name status; do
    case "$name" in
        fabrica-postgres|fabrica-n8n)
            [[ "$status" == *"healthy"* || "$status" == *"Up"* ]] \
                && ok "$name: $status" \
                || fail "$name: $status"
            ;;
    esac
done

section "PostgreSQL"
PG_CONN=$(grep POSTGRES_PASSWORD "$ROOT_DIR/.env" | cut -d= -f2)
PG_USER=$(grep POSTGRES_USER "$ROOT_DIR/.env" | cut -d= -f2)
PG_DB=$(grep POSTGRES_DB "$ROOT_DIR/.env" | cut -d= -f2 | head -1)

docker exec fabrica-postgres pg_isready -U "$PG_USER" -d "$PG_DB" &>/dev/null \
    && ok "postgres accepting connections" \
    || fail "postgres not ready"

VECTOR_CHECK=$(docker exec fabrica-postgres psql -U "$PG_USER" -d "$PG_DB" -tAc \
    "SELECT 1 FROM pg_extension WHERE extname='vector';" 2>/dev/null || echo "")
[ "$VECTOR_CHECK" = "1" ] && ok "pgvector extension installed" || fail "pgvector extension missing"

SCHEMA_CHECK=$(docker exec fabrica-postgres psql -U "$PG_USER" -d "$PG_DB" -tAc \
    "SELECT 1 FROM information_schema.tables WHERE table_schema='memory' AND table_name='context';" 2>/dev/null || echo "")
[ "$SCHEMA_CHECK" = "1" ] && ok "memory.context table exists" || fail "memory.context table missing"

section "n8n"
N8N_STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:5678/healthz 2>/dev/null || echo "000")
[ "$N8N_STATUS" = "200" ] \
    && ok "n8n healthz: HTTP 200" \
    || fail "n8n healthz: HTTP $N8N_STATUS"

section "Git"
[ -d "$ROOT_DIR/.git" ] && ok "git repository initialized" || fail "git repository not initialized"

echo
echo "=============================="
echo "  PASS: $PASS  |  FAIL: $FAIL"
echo "=============================="
[ "$FAIL" -eq 0 ] && exit 0 || exit 1
