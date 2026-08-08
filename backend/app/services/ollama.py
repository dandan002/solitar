from __future__ import annotations

import json
from collections.abc import AsyncIterator
from dataclasses import dataclass

import httpx

from app.config import get_settings


@dataclass
class ChatChunk:
    content: str = ""
    thinking: str = ""


class OllamaService:
    def __init__(self) -> None:
        self._settings = get_settings()

    async def stream_chat(self, messages: list[dict]) -> AsyncIterator[ChatChunk]:
        url = f"{self._settings.ollama_base_url}/api/chat"
        payload = {
            "model": self._settings.ollama_model,
            "messages": messages,
            "stream": True,
        }
        timeout = httpx.Timeout(connect=5.0, read=120.0, write=5.0, pool=5.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", url, json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    data = json.loads(line)
                    message = data.get("message") or {}
                    chunk = ChatChunk(
                        content=message.get("content") or "",
                        thinking=message.get("thinking") or "",
                    )
                    yield chunk
                    if data.get("done"):
                        return


ollama = OllamaService()
