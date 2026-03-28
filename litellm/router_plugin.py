"""
router_plugin.py — Roteamento Semântico via System Tags (ADR-015)

Intercepta chamadas para fabrica-default e roteia pelo modelo ideal:
  [TASK:CODE]   -> qwen3-32b       — bash, git, docker, código
  [TASK:REASON] -> gemini-31-pro   — análise, decisões, arquitetura
  [TASK:FAST]   -> gemini-31-lite  — lookup rápido, respostas curtas

Sem tag: mantém fabrica-default (pool Groq + Gemini 3 Flash, usage-based routing).
Override só ocorre em chamadas para fabrica-default — modelos diretos não são afetados.
"""

from litellm.integrations.custom_logger import CustomLogger
import litellm

TASK_MODEL_MAP = {
    "[TASK:CODE]":   "qwen3-32b",
    "[TASK:REASON]": "gemini-31-pro",
    "[TASK:FAST]":   "gemini-31-lite",
}


class RouterPlugin(CustomLogger):
    async def async_pre_call_hook(self, user_api_key_dict, cache, data, call_type):
        original_model = data.get("model", "")

        # Only intercept fabrica-default — direct model calls unchanged
        if original_model != "fabrica-default":
            return data

        # Extract system message
        messages = data.get("messages", [])
        system_content = ""
        for msg in messages:
            if isinstance(msg, dict) and msg.get("role") == "system":
                system_content = msg.get("content", "")
                break

        # Match tag -> model pool
        for tag, model in TASK_MODEL_MAP.items():
            if tag in system_content:
                data["model"] = model
                litellm.utils.print_verbose(
                    f"[RouterPlugin] {tag} -> {model} (was: {original_model})"
                )
                return data

        return data


# Module-level instance — get_instance_fn returns the attribute directly,
# so exporting an instance (not the class) ensures proper method binding.
router_plugin = RouterPlugin()
