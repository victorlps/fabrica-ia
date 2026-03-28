"""
router_plugin.py — Roteamento Semântico via System Tags (ADR-015)

Cada app declara sua intenção via tag no system prompt:
  [TASK:CODE]   -> qwen3-32b (Groq) — bash, git, docker, programação
  [TASK:REASON] -> gemini-2.5-pro   — análise arquitetural, decisões complexas
  [TASK:FAST]   -> gemini-2.5-flash — lookup rápido, respostas curtas

Apps sem tag recebem fabrica-default (usage-based routing existente).
O override só acontece quando o model requisitado é 'fabrica-default'.
"""

from litellm.integrations.custom_logger import CustomLogger
import litellm

TASK_MODEL_MAP = {
    "[TASK:CODE]":   "qwen3-32b",
    "[TASK:REASON]": "gemini-2.5-pro",
    "[TASK:FAST]":   "gemini-2.5-flash",
}


class RouterPlugin(CustomLogger):
    async def async_pre_call_hook(self, user_api_key_dict, cache, data, call_type):
        original_model = data.get("model", "")

        # Only intercept fabrica-default calls — direct model calls are left alone
        if original_model != "fabrica-default":
            return data

        # Extract system message
        messages = data.get("messages", [])
        system_content = ""
        for msg in messages:
            if isinstance(msg, dict) and msg.get("role") == "system":
                system_content = msg.get("content", "")
                break

        # Match tag -> model
        for tag, model in TASK_MODEL_MAP.items():
            if tag in system_content:
                data["model"] = model
                litellm.utils.print_verbose(
                    f"[RouterPlugin] {tag} -> {model} (was: {original_model})"
                )
                return data

        # No tag found — keep fabrica-default
        return data

# Module-level instance — LiteLLM's get_instance_fn returns the attribute,
# so we export an instance (not the class) to get proper method binding.
router_plugin = RouterPlugin()
