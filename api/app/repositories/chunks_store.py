from __future__ import annotations

from typing import Iterable, List

from app.core.config import settings
from app.repositories import chunks_postgres


def _use_postgres() -> bool:
    return bool(settings.DATABASE_URL or settings.SUPABASE_DB_DSN)


def delete_document_chunks(user_id: str, document_id: str) -> int:
    if not _use_postgres():
        return 0
    return chunks_postgres.delete_document_chunks(user_id, document_id)


def insert_chunks(
    *,
    user_id: str,
    folder_id: str,
    document_id: str,
    chunks: Iterable[dict],
) -> int:
    if not _use_postgres():
        return 0
    return chunks_postgres.insert_chunks(
        user_id=user_id,
        folder_id=folder_id,
        document_id=document_id,
        chunks=chunks,
    )


def search_chunks(
    *,
    user_id: str,
    folder_id: str,
    embedding: str,
    top_k: int,
) -> List[chunks_postgres.RagChunkRow]:
    if not _use_postgres():
        return []
    return chunks_postgres.search_chunks(
        user_id=user_id,
        folder_id=folder_id,
        embedding=embedding,
        top_k=top_k,
    )
