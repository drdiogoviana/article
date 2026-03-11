import os
from typing import List

import httpx

from app.integrations.llm.dtos import ChatMessage


def _env(name: str, default: str) -> str:
    return os.getenv(name, default).strip()


def _base_url() -> str:
    raw = _env("OPENAI_API_BASE", "https://api.openai.com/v1")
    return raw[:-1] if raw.endswith("/") else raw


def _timeout() -> float:
    raw = os.getenv("LLM_TIMEOUT_SECONDS", "30").strip()
    try:
        value = float(raw)
    except ValueError:
        value = 30.0
    return max(1.0, value)


class OpenAIProvider:
    def __init__(self) -> None:
        self._api_key = _env("OPENAI_API_KEY", "")
        if not self._api_key:
            raise RuntimeError("OPENAI_API_KEY_not_set")
        self._chat_model = _env("LLM_MODEL", "gpt-4o-mini")
        self._embed_model = _env("LLM_EMBED_MODEL", "text-embedding-3-small")
        self._base_url = _base_url()
        self._timeout = _timeout()

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

    def chat_complete(self, messages: List[ChatMessage], **kwargs) -> str:
        payload = {
            "model": self._chat_model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": 0,
        }
        url = f"{self._base_url}/chat/completions"
        with httpx.Client(timeout=self._timeout) as client:
            resp = client.post(url, headers=self._headers(), json=payload)
            resp.raise_for_status()
            data = resp.json()
        choices = data.get("choices") or []
        if not choices:
            return ""
        message = choices[0].get("message") or {}
        return str(message.get("content") or "")

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        payload = {
            "model": self._embed_model,
            "input": texts,
        }
        url = f"{self._base_url}/embeddings"
        with httpx.Client(timeout=self._timeout) as client:
            resp = client.post(url, headers=self._headers(), json=payload)
            resp.raise_for_status()
            data = resp.json()
        items = data.get("data") or []
        vectors: List[List[float]] = []
        for item in items:
            vectors.append(item.get("embedding") or [])
        return vectors
