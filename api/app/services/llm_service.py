import os
from typing import List, Tuple

from app.integrations.llm.base import LLMProvider
from app.integrations.llm.dtos import ChatMessage
from app.integrations.llm.factory import get_provider


def _default_embed_dim() -> int:
    raw = os.getenv("LLM_EMBED_DIM", "1536")
    try:
        dim = int(raw)
    except (TypeError, ValueError):
        dim = 16
    return dim if dim > 0 else 16


class LLMService:
    def __init__(self, provider: LLMProvider | None = None) -> None:
        self._provider = provider or get_provider()

    def generate_embeddings(self, texts: List[str]) -> Tuple[List[List[float]], int]:
        vectors = self._provider.embed_texts(texts)
        dim = len(vectors[0]) if vectors else _default_embed_dim()
        return vectors, dim

    def generate_assistant_reply(self, messages: List[ChatMessage]) -> str:
        return self._provider.chat_complete(messages)
