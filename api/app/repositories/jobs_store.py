from __future__ import annotations

from typing import Any, Dict, Optional

from app.core.config import settings
from app.core import jobs_store as redis_jobs_store
from app.repositories import jobs_postgres

_UNSET = object()

def _use_postgres() -> bool:
    return bool(settings.DATABASE_URL or settings.SUPABASE_DB_DSN)


def create_job(
    *,
    user_id: str,
    folder_id: Optional[str],
    job_type: str,
    status: str,
    payload: Dict[str, Any],
) -> Dict[str, Any]:
    if _use_postgres():
        row = jobs_postgres.create_job(
            user_id=user_id,
            folder_id=folder_id,
            job_type=job_type,
            status=status,
            payload=payload,
        )
        return {
            "job_id": row.id,
            "user_id": row.user_id,
            "folder_id": row.folder_id,
            "type": row.type,
            "status": row.status,
            "payload": jobs_postgres.payload_dict(row),
            "error": row.error,
            "created_at": row.created_at,
            "updated_at": row.updated_at,
        }
    record = redis_jobs_store.create_job_record(
        user_id=user_id,
        job_type=job_type,
        payload=payload,
        max_attempts=int(payload.get("_meta", {}).get("max_attempts") or 0) or 3,
    )
    record["status"] = status
    redis_jobs_store.save_job(record)
    return {
        "job_id": record["job_id"],
        "user_id": record["user_id"],
        "folder_id": folder_id,
        "type": record["type"],
        "status": record["status"],
        "payload": payload,
        "error": None,
        "created_at": record["created_at"],
        "updated_at": record["updated_at"],
    }


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    if not _use_postgres():
        data = redis_jobs_store.get_job(job_id)
        if not data:
            return None
        return {
            "job_id": data["job_id"],
            "user_id": data["user_id"],
            "folder_id": None,
            "type": data["type"],
            "status": data["status"],
            "payload": data.get("payload") or {},
            "error": None,
            "created_at": data["created_at"],
            "updated_at": data["updated_at"],
        }
    row = jobs_postgres.get_job(job_id)
    if not row:
        return None
    return {
        "job_id": row.id,
        "user_id": row.user_id,
        "folder_id": row.folder_id,
        "type": row.type,
        "status": row.status,
        "payload": jobs_postgres.payload_dict(row),
        "error": row.error,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }


def update_job(
    job_id: str,
    *,
    status: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
    error: Any = _UNSET,
) -> Optional[Dict[str, Any]]:
    if not _use_postgres():
        fields: Dict[str, Any] = {}
        meta = {}
        if isinstance(payload, dict):
            meta_raw = payload.get("_meta")
            meta = meta_raw if isinstance(meta_raw, dict) else {}
        fields["status"] = status or ""
        fields["payload"] = payload if payload is not None else {}
        fields["attempt"] = int(meta.get("attempt") or 0)
        fields["max_attempts"] = int(meta.get("max_attempts") or 0) or 3
        fields["started_at"] = meta.get("started_at") or ""
        fields["finished_at"] = meta.get("finished_at") or ""
        fields["error_code"] = meta.get("error_code") or ""
        fields["error_message"] = meta.get("error_message") or ""
        redis_jobs_store.update_job(job_id, **fields)
        data = redis_jobs_store.get_job(job_id)
        if not data:
            return None
        return {
            "job_id": data["job_id"],
            "user_id": data["user_id"],
            "folder_id": None,
            "type": data["type"],
            "status": data["status"],
            "payload": data.get("payload") or {},
            "error": None,
            "created_at": data["created_at"],
            "updated_at": data["updated_at"],
        }
    error_is_set = error is not _UNSET
    row = jobs_postgres.update_job(
        job_id,
        status=status,
        payload=payload,
        error=None if error is _UNSET else error,
        _error_is_set=error_is_set,
    )
    if not row:
        return None
    return {
        "job_id": row.id,
        "user_id": row.user_id,
        "folder_id": row.folder_id,
        "type": row.type,
        "status": row.status,
        "payload": jobs_postgres.payload_dict(row),
        "error": row.error,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }


def update_document_status(user_id: str, document_id: str, new_status: str) -> None:
    if not _use_postgres():
        return
    jobs_postgres.update_document_status(user_id, document_id, new_status)


def has_active_job_for_document(*, user_id: str, document_id: str, job_type: str) -> bool:
    if not _use_postgres():
        return False
    return jobs_postgres.has_active_job_for_document(
        user_id=user_id,
        document_id=document_id,
        job_type=job_type,
    )
