from typing import List, Protocol

from app.integrations.llm.dtos import ChatMessage


class LLMProvider(Protocol):
    def chat_complete(self, messages: List[ChatMessage], **kwargs) -> str:
        ...

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        ...
