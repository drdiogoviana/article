import hashlib
import os
from typing import List

from app.integrations.llm.dtos import ChatMessage


def _embed_dim() -> int:
    raw = os.getenv("LLM_EMBED_DIM", "1536")
    try:
        dim = int(raw)
    except (TypeError, ValueError):
        dim = 16
    return dim if dim > 0 else 16


def _hash_bytes(text: str, length: int) -> bytes:
    seed = text.encode("utf-8")
    out = b""
    counter = 0
    while len(out) < length:
        payload = seed + counter.to_bytes(4, "big")
        out += hashlib.sha256(payload).digest()
        counter += 1
    return out[:length]


class MockProvider:
    def chat_complete(self, messages: List[ChatMessage], **kwargs) -> str:
        canonical = "\n".join(f"{msg.role}:{msg.content}" for msg in messages)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:8]
        snippet = ""
        for msg in reversed(messages):
            if msg.role == "user":
                snippet = msg.content.strip().replace("\n", " ")[:60]
                break
        if snippet:
            return f"[mock:{digest}] {snippet}"
        return f"[mock:{digest}]"

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        dim = _embed_dim()
        vectors: List[List[float]] = []
        for text in texts:
            raw = _hash_bytes(text, dim)
            vectors.append([(b / 255.0) * 2.0 - 1.0 for b in raw])
        return vectors
