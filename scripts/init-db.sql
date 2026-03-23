-- Fábrica 4.0 — Database Initialization
-- Runs automatically on first container start.

CREATE EXTENSION IF NOT EXISTS vector;

CREATE SCHEMA IF NOT EXISTS memory;

CREATE TABLE IF NOT EXISTS memory.context (
    id          BIGSERIAL PRIMARY KEY,
    project     TEXT        NOT NULL,
    content     TEXT        NOT NULL,
    metadata    JSONB       NOT NULL DEFAULT '{}',
    embedding   vector(1536),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_memory_context_project
    ON memory.context (project);

CREATE INDEX IF NOT EXISTS idx_memory_context_embedding
    ON memory.context USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

-- Auto-update updated_at
CREATE OR REPLACE FUNCTION memory.set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_memory_context_updated_at ON memory.context;
CREATE TRIGGER trg_memory_context_updated_at
    BEFORE UPDATE ON memory.context
    FOR EACH ROW EXECUTE FUNCTION memory.set_updated_at();
