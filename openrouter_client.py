import json
import logging
from typing import Any, Optional

import aiohttp

from config import GPT_MODEL, OPENROUTER_API_KEY, OPENROUTER_URL

logger = logging.getLogger(__name__)


class OpenRouterError(Exception):
    pass


async def translate_text(text: str, target_language_gpt_name: str) -> str:
    """
    Перевод через OpenRouter. Модель сама определяет исходный язык.
    """
    prompt = (
        f"Переведи следующий текст на {target_language_gpt_name}. "
        "Только перевод, без пояснений и без кавычек вокруг результата:\n\n"
        f"{text}"
    )
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": GPT_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
    }
    timeout = aiohttp.ClientTimeout(total=60)

    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                OPENROUTER_URL, json=payload, headers=headers
            ) as resp:
                raw = await resp.text()
                if resp.status != 200:
                    logger.error("OpenRouter HTTP %s: %s", resp.status, raw[:500])
                    raise OpenRouterError(f"HTTP {resp.status}")
                try:
                    data: Any = json.loads(raw)
                except json.JSONDecodeError:
                    logger.error("OpenRouter non-JSON: %s", raw[:500])
                    raise OpenRouterError("non-json response") from None
    except aiohttp.ClientError as e:
        logger.exception("OpenRouter network error: %s", e)
        raise OpenRouterError(str(e)) from e

    try:
        choice = data["choices"][0]
        message = choice.get("message") or {}
        content: Optional[str] = message.get("content")
        if not content or not str(content).strip():
            raise OpenRouterError("empty content")
        return str(content).strip()
    except (KeyError, IndexError, TypeError) as e:
        logger.error("OpenRouter unexpected JSON: %s", data)
        raise OpenRouterError("bad response shape") from e
