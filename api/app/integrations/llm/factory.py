import os

from app.integrations.llm.base import LLMProvider
from app.integrations.llm.mock_provider import MockProvider
from app.integrations.llm.openai_provider import OpenAIProvider


def get_provider() -> LLMProvider:
    provider_name = os.getenv("LLM_PROVIDER", "mock").strip().lower()
    if provider_name == "mock":
        return MockProvider()
    if provider_name == "openai":
        return OpenAIProvider()
    raise NotImplementedError(f"LLM provider '{provider_name}' is not implemented.")
