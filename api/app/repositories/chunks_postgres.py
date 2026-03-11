from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import psycopg
from psycopg.rows import class_row

from app.core.config import settings


def _ensure_sslmode(dsn: str) -> str:
    parsed = urlparse(dsn)
    if parsed.scheme not in ("postgres", "postgresql"):
        return dsn
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if "sslmode" not in query:
        query["sslmode"] = "require"
    new_query = urlencode(query)
    return urlunparse(
        (
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            parsed.params,
            new_query,
            parsed.fragment,
        )
    )


def _dsn() -> str:
    raw = settings.DATABASE_URL or settings.SUPABASE_DB_DSN
    if not raw:
        raise RuntimeError("DATABASE_URL_not_set")
    return _ensure_sslmode(raw)


def _connect() -> psycopg.Connection:
    return psycopg.connect(_dsn())


@dataclass(frozen=True)
class ChunkRow:
    id: str
    document_id: str
    chunk_index: int
    content: str


@dataclass(frozen=True)
class RagChunkRow:
    document_id: str
    chunk_index: int
    content: str
    score: float


def delete_document_chunks(user_id: str, document_id: str) -> int:
    query = "DELETE FROM public.chunks WHERE user_id = %s::uuid AND document_id = %s::uuid;"
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (user_id, document_id))
            return cur.rowcount or 0


def insert_chunks(
    *,
    user_id: str,
    folder_id: str,
    document_id: str,
    chunks: Iterable[dict],
) -> int:
    query = (
        "INSERT INTO public.chunks (user_id, folder_id, document_id, chunk_index, content, embedding) "
        "VALUES (%s::uuid, %s::uuid, %s::uuid, %s, %s, %s::vector);"
    )
    batch: List[tuple] = []
    for chunk in chunks:
        batch.append(
            (
                user_id,
                folder_id,
                document_id,
                int(chunk["chunk_index"]),
                str(chunk["content"]),
                str(chunk["embedding"]),
            )
        )
    if not batch:
        return 0
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.executemany(query, batch)
            return len(batch)


def search_chunks(
    *,
    user_id: str,
    folder_id: str,
    embedding: str,
    top_k: int,
) -> List[RagChunkRow]:
    query = (
        "SELECT document_id::text AS document_id, chunk_index, content, "
        "1 - (embedding <=> %s::vector) AS score "
        "FROM public.chunks "
        "WHERE user_id = %s::uuid AND folder_id = %s::uuid AND embedding IS NOT NULL "
        "ORDER BY embedding <=> %s::vector "
        "LIMIT %s;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(RagChunkRow)) as cur:
            cur.execute(query, (embedding, user_id, folder_id, embedding, top_k))
            return list(cur.fetchall())
