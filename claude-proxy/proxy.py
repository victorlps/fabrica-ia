"""
claude-proxy — OpenAI-compatible HTTP proxy para a assinatura Claude Code (ADR-016)

Envolve o `claude` CLI (OAuth/assinatura) como se fosse uma API OpenAI-compatible.
Roda no Pop!OS (100.118.124.113:8282), acessível pelo Vaio via Tailscale.

Modelos disponíveis:
  claude-code-opus    → claude-opus-4-6
  claude-code-sonnet  → claude-sonnet-4-6
  claude-code-haiku   → claude-haiku-4-5-20251001
"""

import asyncio
import json
import time
import uuid
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

app = FastAPI(title="claude-proxy", version="1.0.0")

MODEL_MAP = {
    "claude-code-opus":   "claude-opus-4-6",
    "claude-code-sonnet": "claude-sonnet-4-6",
    "claude-code-haiku":  "claude-haiku-4-5-20251001",
    # passthrough de nomes completos
    "claude-opus-4-6":          "claude-opus-4-6",
    "claude-sonnet-4-6":        "claude-sonnet-4-6",
    "claude-haiku-4-5-20251001": "claude-haiku-4-5-20251001",
}

# Sem MCPs = startup muito mais rápido por chamada
EMPTY_MCP_CONFIG = json.dumps({"mcpServers": {}})


def resolve_model(model: str) -> str:
    return MODEL_MAP.get(model, "claude-sonnet-4-6")


def build_prompt_and_system(messages: list) -> tuple[str, Optional[str]]:
    """
    Extrai system prompt e última mensagem do usuário.
    Histórico multi-turn é formatado dentro do system prompt.
    """
    system_parts = []
    conversation = []

    for msg in messages:
        role = msg.get("role", "")
        content = msg.get("content", "")
        # Suporta content como lista de blocos (formato Dify/Anthropic)
        if isinstance(content, list):
            content = " ".join(
                b.get("text", "") for b in content
                if isinstance(b, dict) and b.get("type") == "text"
            )
        if role == "system":
            system_parts.append(content)
        elif role in ("user", "assistant"):
            conversation.append({"role": role, "content": content})

    system_prompt = "\n\n".join(system_parts) if system_parts else None

    if not conversation:
        return "", system_prompt

    # Histórico multi-turn → injetado no system prompt como contexto
    if len(conversation) > 1:
        history_lines = []
        for msg in conversation[:-1]:
            label = "Usuário" if msg["role"] == "user" else "Assistente"
            history_lines.append(f"{label}: {msg['content']}")
        history_block = "--- Conversa anterior ---\n" + "\n".join(history_lines) + "\n---"
        if system_prompt:
            system_prompt = f"{system_prompt}\n\n{history_block}"
        else:
            system_prompt = history_block

    last_user = next(
        (m["content"] for m in reversed(conversation) if m["role"] == "user"),
        ""
    )
    return last_user, system_prompt


async def run_claude_stream(prompt: str, system: Optional[str], model: str):
    """Executa claude CLI e faz yield das linhas stream-json."""
    cmd = [
        "claude", "-p", prompt,
        "--output-format", "stream-json",
        "--verbose",
        "--no-session-persistence",
        "--mcp-config", EMPTY_MCP_CONFIG,
        "--strict-mcp-config",
        "--model", model,
    ]
    if system:
        cmd += ["--system-prompt", system]

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    async for raw in proc.stdout:
        line = raw.decode("utf-8", errors="replace").strip()
        if line:
            yield line
    await proc.wait()


RATE_LIMIT_PHRASES = ("you've hit your limit", "hit your limit", "rate limit", "resets ")


def extract_result(events: list[dict]) -> tuple[str, bool]:
    """
    Retorna (texto, is_error).
    is_error=True indica rate limit ou erro do CLI — LiteLLM deve acionar fallback.
    """
    for ev in reversed(events):
        if ev.get("type") == "result":
            text = ev.get("result", "")
            is_error = bool(ev.get("is_error")) or any(
                p in text.lower() for p in RATE_LIMIT_PHRASES
            )
            return text, is_error
    # Fallback: bloco de texto do evento assistant
    for ev in events:
        if ev.get("type") == "assistant":
            for block in ev.get("message", {}).get("content", []):
                if block.get("type") == "text":
                    return block.get("text", ""), False
    return "", False


def extract_result_text(events: list[dict]) -> str:
    """Compatibilidade — retorna apenas o texto."""
    text, _ = extract_result(events)
    return text


@app.get("/v1/models")
async def list_models():
    return {
        "object": "list",
        "data": [
            {"id": k, "object": "model", "created": 1700000000, "owned_by": "anthropic-subscription"}
            for k in MODEL_MAP
        ],
    }


@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    try:
        data = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="JSON inválido")

    messages = data.get("messages", [])
    raw_model = data.get("model", "claude-code-sonnet")
    do_stream = data.get("stream", False)
    model = resolve_model(raw_model)

    prompt, system = build_prompt_and_system(messages)
    if not prompt.strip():
        raise HTTPException(status_code=400, detail="Nenhuma mensagem de usuário encontrada")

    req_id = f"chatcmpl-{uuid.uuid4().hex[:12]}"
    created = int(time.time())

    if do_stream:
        async def sse():
            events = []
            async for line in run_claude_stream(prompt, system, model):
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

            text, is_error = extract_result(events)
            if is_error:
                # Retorna erro como SSE error event — LiteLLM triggera fallback
                err = json.dumps({"error": {"message": text, "type": "rate_limit_error", "code": 429}})
                yield f"data: {err}\n\n"
                return

            chunk = {
                "id": req_id, "object": "chat.completion.chunk",
                "created": created, "model": model,
                "choices": [{"index": 0, "delta": {"role": "assistant", "content": text}, "finish_reason": None}],
            }
            yield f"data: {json.dumps(chunk)}\n\n"

            done_chunk = {
                "id": req_id, "object": "chat.completion.chunk",
                "created": created, "model": model,
                "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
            }
            yield f"data: {json.dumps(done_chunk)}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(sse(), media_type="text/event-stream")

    else:
        events = []
        async for line in run_claude_stream(prompt, system, model):
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                continue

        text, is_error = extract_result(events)
        if is_error:
            return JSONResponse(
                status_code=429,
                content={"error": {"message": text, "type": "rate_limit_error", "code": 429}},
            )
        return JSONResponse({
            "id": req_id, "object": "chat.completion",
            "created": created, "model": model,
            "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
        })


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8282)
