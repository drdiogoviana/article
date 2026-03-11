from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, Optional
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


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json_dumps(value: Dict[str, Any]) -> str:
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def _json_loads(value: str) -> Dict[str, Any]:
    if not value:
        return {}
    try:
        decoded = json.loads(value)
        return decoded if isinstance(decoded, dict) else {}
    except json.JSONDecodeError:
        return {}


@dataclass(frozen=True)
class JobRow:
    id: str
    user_id: str
    folder_id: Optional[str]
    type: str
    status: str
    payload: str
    error: Optional[str]
    created_at: datetime
    updated_at: datetime


def create_job(
    *,
    user_id: str,
    folder_id: Optional[str],
    job_type: str,
    status: str,
    payload: Dict[str, Any],
) -> JobRow:
    query = (
        "INSERT INTO public.jobs (user_id, folder_id, type, status, payload, error) "
        "VALUES (%s::uuid, %s::uuid, %s, %s, %s::jsonb, NULL) "
        "RETURNING id::text AS id, user_id::text AS user_id, folder_id::text AS folder_id, "
        "type, status, payload::text AS payload, error, created_at, updated_at;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(JobRow)) as cur:
            cur.execute(
                query,
                (
                    user_id,
                    folder_id,
                    job_type,
                    status,
                    _json_dumps(payload),
                ),
            )
            return cur.fetchone()


def get_job(job_id: str) -> Optional[JobRow]:
    query = (
        "SELECT id::text AS id, user_id::text AS user_id, folder_id::text AS folder_id, "
        "type, status, payload::text AS payload, error, created_at, updated_at "
        "FROM public.jobs WHERE id = %s::uuid;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(JobRow)) as cur:
            cur.execute(query, (job_id,))
            return cur.fetchone()


def update_job(
    job_id: str,
    *,
    status: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
    error: Any = None,
    _error_is_set: bool = False,
) -> Optional[JobRow]:
    updates = []
    params: list[Any] = []

    if status is not None:
        updates.append("status = %s")
        params.append(status)
    if payload is not None:
        updates.append("payload = %s::jsonb")
        params.append(_json_dumps(payload))
    if _error_is_set:
        updates.append("error = %s")
        params.append(error)

    updates.append("updated_at = now()")
    set_clause = ", ".join(updates)
    query = (
        "UPDATE public.jobs SET "
        + set_clause
        + " WHERE id = %s::uuid "
        "RETURNING id::text AS id, user_id::text AS user_id, folder_id::text AS folder_id, "
        "type, status, payload::text AS payload, error, created_at, updated_at;"
    )
    params.append(job_id)

    with _connect() as conn:
        with conn.cursor(row_factory=class_row(JobRow)) as cur:
            cur.execute(query, tuple(params))
            return cur.fetchone()


def payload_dict(row: JobRow) -> Dict[str, Any]:
    return _json_loads(row.payload)


def update_document_status(user_id: str, document_id: str, new_status: str) -> None:
    query = (
        "UPDATE public.documents SET status = %s, updated_at = now() "
        "WHERE id = %s::uuid AND user_id = %s::uuid;"
    )
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (new_status, document_id, user_id))


def has_active_job_for_document(*, user_id: str, document_id: str, job_type: str) -> bool:
    query = (
        "SELECT 1 "
        "FROM public.jobs "
        "WHERE user_id = %s::uuid "
        "AND type = %s "
        "AND status IN ('queued','running') "
        "AND (payload->'payload'->>'document_id') = %s "
        "LIMIT 1;"
    )
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (user_id, job_type, document_id))
            return cur.fetchone() is not None
