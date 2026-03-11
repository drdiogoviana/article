import logging
import time
from typing import Iterable, List, Tuple

from fastapi import HTTPException, status

from app.core import ownership
from app.core.config import (
    LLM_EMBED_DIM,
    RAG_DEBUG_SOURCES,
    RAG_ENABLED,
    RAG_MAX_CONTEXT_CHARS,
    RAG_MAX_QUERY_CHARS,
    RAG_MIN_SCORE,
    RAG_TOP_K,
    RAG_TOP_K_MAX,
)
from app.core.request_context import get_request_id
from app.integrations.llm.dtos import ChatMessage
from app.repositories import chunks_store
from app.schemas.rag import RagChunkOut
from app.services.llm_service import LLMService

log = logging.getLogger("article_saas.rag")

SYSTEM_PROMPT = (
    "Voce e um assistente de estudo.\n"
    "Regras:\n"
    "- Responda somente com base no CONTEXTO fornecido quando a pergunta depender de documentos.\n"
    "- Se o contexto nao contem a resposta, diga explicitamente que nao encontrou nos documentos desta pasta.\n"
    "- Sempre cite fontes no formato [document_id:chunk_index] quando usar o contexto.\n"
    "- Nao invente citacoes.\n"
    "- Nao exponha segredos, tokens, nem logs.\n"
)


def _vector_literal(vec: List[float]) -> str:
    return "[" + ",".join(repr(float(x)) for x in vec) + "]"


def _truncate(value: str, max_chars: int) -> str:
    if max_chars <= 0:
        return ""
    if len(value) <= max_chars:
        return value
    return value[:max_chars].rstrip()


def _sanitize_top_k(value: int | None) -> int:
    top_k = value if isinstance(value, int) and value > 0 else RAG_TOP_K
    return min(max(1, top_k), max(1, RAG_TOP_K_MAX))


def _get_query_from_messages(messages: Iterable[ChatMessage]) -> str:
    for msg in reversed(list(messages)):
        if msg.role == "user":
            return str(msg.content or "").strip()
    return ""


def _build_context(chunks: List[RagChunkOut]) -> str:
    if not chunks:
        return ""
    parts: List[str] = []
    current = 0
    for chunk in chunks:
        label = f"[{chunk.document_id}:{chunk.chunk_index}] "
        body = chunk.content or ""
        block = label + body
        remaining = RAG_MAX_CONTEXT_CHARS - current
        if remaining <= 0:
            break
        if len(block) > remaining:
            block = _truncate(block, remaining)
        parts.append(block)
        current += len(block)
    return "\n\n".join(parts).strip()


def search_folder(
    *,
    user_id: str,
    folder_id: str,
    query_text: str,
    top_k: int | None = None,
) -> List[RagChunkOut]:
    ownership.require_folder(user_id, folder_id)
    if not RAG_ENABLED:
        return []
    query_text = (query_text or "").strip()
    if not query_text:
        return []
    if len(query_text) > RAG_MAX_QUERY_CHARS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="query_too_long")

    start = time.perf_counter()
    service = LLMService()
    vectors, dim = service.generate_embeddings([query_text])
    if dim != LLM_EMBED_DIM:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="embedding_dim_mismatch")
    if not vectors:
        return []

    embedding = _vector_literal(vectors[0])
    top_k_value = _sanitize_top_k(top_k)
    rows = chunks_store.search_chunks(
        user_id=user_id,
        folder_id=folder_id,
        embedding=embedding,
        top_k=top_k_value,
    )
    items: List[RagChunkOut] = []
    for row in rows:
        if row.score is None:
            continue
        if RAG_MIN_SCORE and row.score < RAG_MIN_SCORE:
            continue
        items.append(
            RagChunkOut(
                document_id=row.document_id,
                chunk_index=int(row.chunk_index),
                score=float(row.score),
                content=str(row.content or ""),
            )
        )

    latency_ms = int((time.perf_counter() - start) * 1000)
    request_id = get_request_id() or "unknown"
    log.info(
        "request_id=%s folder_id=%s top_k=%s chunks=%s latency_ms=%s",
        request_id,
        folder_id,
        top_k_value,
        len(items),
        latency_ms,
    )
    return items


def build_messages_with_context(
    *,
    user_id: str,
    folder_id: str,
    messages: List[ChatMessage],
) -> Tuple[List[ChatMessage], List[RagChunkOut]]:
    if not RAG_ENABLED:
        return messages, []
    query_text = _get_query_from_messages(messages)
    if not query_text:
        return messages, []
    if len(query_text) > RAG_MAX_QUERY_CHARS:
        query_text = query_text[:RAG_MAX_QUERY_CHARS]

    chunks = search_folder(
        user_id=user_id,
        folder_id=folder_id,
        query_text=query_text,
        top_k=None,
    )
    context = _build_context(chunks)
    if not context:
        return messages, chunks

    system = ChatMessage(
        role="system",
        content=f"{SYSTEM_PROMPT}\n\nCONTEXTO:\n{context}",
    )
    return [system, *messages], chunks


def include_sources_in_stream() -> bool:
    return bool(RAG_DEBUG_SOURCES)
