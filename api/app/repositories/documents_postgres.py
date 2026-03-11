from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import psycopg
from psycopg.types.json import Json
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
class DocumentWithUploadRow:
    id: str
    user_id: str
    folder_id: str
    upload_id: Optional[str]
    title: Optional[str]
    source: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime
    upload_original_filename: Optional[str]
    upload_mime_type: Optional[str]
    upload_size_bytes: Optional[int]


@dataclass(frozen=True)
class DocumentProcessRow:
    document_id: str
    user_id: str
    folder_id: str
    upload_id: Optional[str]
    document_status: str
    storage_bucket: Optional[str]
    storage_path: Optional[str]
    upload_original_filename: Optional[str]
    upload_mime_type: Optional[str]
    upload_size_bytes: Optional[int]


@dataclass(frozen=True)
class DocumentEmbedRow:
    document_id: str
    user_id: str
    folder_id: str
    status: str
    content_text: Optional[str]
    metadata: Dict[str, Any]


@dataclass(frozen=True)
class DocumentAutoProcessRow:
    document_id: str
    user_id: str
    folder_id: str


def list_documents_by_folder(
    user_id: str,
    folder_id: str,
    *,
    limit: int = 200,
) -> List[DocumentWithUploadRow]:
    query = (
        "SELECT "
        "d.id::text AS id, d.user_id::text AS user_id, d.folder_id::text AS folder_id, "
        "d.upload_id::text AS upload_id, d.title, d.source, d.status, d.created_at, d.updated_at, "
        "u.original_filename AS upload_original_filename, u.mime_type AS upload_mime_type, u.size_bytes AS upload_size_bytes "
        "FROM public.documents d "
        "LEFT JOIN public.uploads u ON u.id = d.upload_id "
        "WHERE d.user_id = %s::uuid AND d.folder_id = %s::uuid "
        "ORDER BY d.created_at DESC "
        "LIMIT %s;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(DocumentWithUploadRow)) as cur:
            cur.execute(query, (user_id, folder_id, max(1, min(int(limit), 500))))
            return list(cur.fetchall())


def get_document(user_id: str, document_id: str) -> Optional[DocumentWithUploadRow]:
    query = (
        "SELECT "
        "d.id::text AS id, d.user_id::text AS user_id, d.folder_id::text AS folder_id, "
        "d.upload_id::text AS upload_id, d.title, d.source, d.status, d.created_at, d.updated_at, "
        "u.original_filename AS upload_original_filename, u.mime_type AS upload_mime_type, u.size_bytes AS upload_size_bytes "
        "FROM public.documents d "
        "LEFT JOIN public.uploads u ON u.id = d.upload_id "
        "WHERE d.id = %s::uuid AND d.user_id = %s::uuid;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(DocumentWithUploadRow)) as cur:
            cur.execute(query, (document_id, user_id))
            return cur.fetchone()


def get_document_for_processing(user_id: str, document_id: str) -> Optional[DocumentProcessRow]:
    query = (
        "SELECT "
        "d.id::text AS document_id, d.user_id::text AS user_id, d.folder_id::text AS folder_id, "
        "d.upload_id::text AS upload_id, d.status AS document_status, "
        "u.storage_bucket AS storage_bucket, u.storage_path AS storage_path, u.original_filename AS upload_original_filename, u.mime_type AS upload_mime_type, u.size_bytes AS upload_size_bytes "
        "FROM public.documents d "
        "LEFT JOIN public.uploads u ON u.id = d.upload_id "
        "WHERE d.id = %s::uuid AND d.user_id = %s::uuid;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(DocumentProcessRow)) as cur:
            cur.execute(query, (document_id, user_id))
            return cur.fetchone()


def get_document_for_embedding(user_id: str, document_id: str) -> Optional[DocumentEmbedRow]:
    query = (
        "SELECT "
        "d.id::text AS document_id, d.user_id::text AS user_id, d.folder_id::text AS folder_id, "
        "d.status, d.content_text, d.metadata "
        "FROM public.documents d "
        "WHERE d.id = %s::uuid AND d.user_id = %s::uuid;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(DocumentEmbedRow)) as cur:
            cur.execute(query, (document_id, user_id))
            return cur.fetchone()


def update_document_status(user_id: str, document_id: str, new_status: str) -> None:
    query = (
        "UPDATE public.documents SET status = %s, updated_at = now() "
        "WHERE id = %s::uuid AND user_id = %s::uuid;"
    )
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (new_status, document_id, user_id))




def update_document_result(user_id: str, document_id: str, *, content_text: str | None, metadata: dict, error: str | None) -> None:
    query = (
        "UPDATE public.documents SET content_text = %s, metadata = %s::jsonb, error = %s, updated_at = now() "
        "WHERE id = %s::uuid AND user_id = %s::uuid;"
    )
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (content_text, Json(metadata), error, document_id, user_id))


def update_document_metadata(user_id: str, document_id: str, metadata: dict) -> None:
    query = (
        "UPDATE public.documents SET metadata = coalesce(metadata, '{}'::jsonb) || %s::jsonb, updated_at = now() "
        "WHERE id = %s::uuid AND user_id = %s::uuid;"
    )
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (Json(metadata), document_id, user_id))


def list_documents_needing_ingest(*, limit: int = 10) -> List[DocumentAutoProcessRow]:
    query = (
        "SELECT d.id::text AS document_id, d.user_id::text AS user_id, d.folder_id::text AS folder_id "
        "FROM public.documents d "
        "WHERE (d.content_text IS NULL OR length(trim(d.content_text)) = 0) "
        "AND d.upload_id IS NOT NULL "
        "AND (d.error IS NULL OR d.error = '') "
        "AND coalesce(d.status, '') <> 'processing' "
        "ORDER BY d.updated_at ASC "
        "LIMIT %s;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(DocumentAutoProcessRow)) as cur:
            cur.execute(query, (max(1, min(int(limit), 200)),))
            return list(cur.fetchall())


def list_documents_needing_embed(*, limit: int = 10) -> List[DocumentAutoProcessRow]:
    query = (
        "SELECT d.id::text AS document_id, d.user_id::text AS user_id, d.folder_id::text AS folder_id "
        "FROM public.documents d "
        "WHERE d.content_text IS NOT NULL AND length(trim(d.content_text)) > 0 "
        "AND (d.error IS NULL OR d.error = '') "
        "AND coalesce(d.status, '') <> 'processing' "
        "AND NOT EXISTS ("
        "  SELECT 1 FROM public.chunks c "
        "  WHERE c.user_id = d.user_id AND c.document_id = d.id AND c.embedding IS NOT NULL "
        "  LIMIT 1"
        ") "
        "ORDER BY d.updated_at ASC "
        "LIMIT %s;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(DocumentAutoProcessRow)) as cur:
            cur.execute(query, (max(1, min(int(limit), 200)),))
            return list(cur.fetchall())
