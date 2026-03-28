"""
router_plugin.py — Hook fino: delega decisão de routing ao n8n (ADR-017)
"""

import aiohttp
import logging
from litellm.integrations.custom_logger import CustomLogger

logger = logging.getLogger(__name__)

N8N_CLASSIFIER_URL = "http://fabrica-n8n:5678/webhook/llm-classifier"


class RouterPlugin(CustomLogger):
    async def async_pre_call_hook(self, user_api_key_dict, cache, data, call_type):
        if data.get("model") != "fabrica-default":
            return data

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    N8N_CLASSIFIER_URL,
                    json={"messages": data.get("messages", [])},
                    timeout=aiohttp.ClientTimeout(total=2.0),
                ) as resp:
                    result = await resp.json()
                    # n8n responde com [{"model": "..."}] (lista) ou {"model": "..."}
                    if isinstance(result, list) and result:
                        result = result[0]
                    model = result.get("model", "fabrica-default")
                    if model and model != "fabrica-default":
                        data["model"] = model
        except Exception:
            pass  # n8n offline ou erro: mantém fabrica-default

        return data


router_plugin = RouterPlugin()
