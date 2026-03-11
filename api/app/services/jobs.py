import logging
from datetime import datetime
import json
import uuid
from typing import Any, Dict, Optional

from fastapi import HTTPException, status

from app.core.config import JOBS_MAX_ATTEMPTS, JOBS_PAYLOAD_MAX_BYTES
from app.core.jobs_store import enqueue_job
from app.core.request_context import get_request_id
from app.core.ownership import not_found_error
from app.repositories import jobs_store
from app.schemas.jobs import JobEnqueue, JobEnqueueOut, JobStatusOut, JobErrorOut

log = logging.getLogger("article_saas.jobs")


def _payload_size(payload: Dict[str, Any]) -> int:
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return len(raw)

def _parse_uuid(value: str, *, field: str) -> str:
    try:
        return str(uuid.UUID(value))
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"invalid_{field}")


def _sanitize_job_payload(job_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    if job_type in ("noop", "fail_once"):
        return {}

    if job_type == "document_ingest":
        safe: Dict[str, Any] = {}
        for k in ("upload_id", "document_id", "folder_id", "storage_bucket", "storage_path"):
            if k in payload:
                safe[k] = payload[k]
        if not isinstance(safe.get("storage_bucket"), str) or not safe["storage_bucket"]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid_storage_bucket")
        if not isinstance(safe.get("storage_path"), str) or not safe["storage_path"]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid_storage_path")

        safe["upload_id"] = _parse_uuid(str(safe.get("upload_id", "")), field="upload_id")
        safe["document_id"] = _parse_uuid(str(safe.get("document_id", "")), field="document_id")
        safe["folder_id"] = _parse_uuid(str(safe.get("folder_id", "")), field="folder_id")
        return safe

    if job_type == "document_embed":
        safe = {}
        for k in ("document_id", "folder_id"):
            if k in payload:
                safe[k] = payload[k]
        safe["document_id"] = _parse_uuid(str(safe.get("document_id", "")), field="document_id")
        safe["folder_id"] = _parse_uuid(str(safe.get("folder_id", "")), field="folder_id")
        return safe

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid_job_type")


def _extract_meta(payload: Dict[str, Any]) -> Dict[str, Any]:
    meta = payload.get("_meta")
    return meta if isinstance(meta, dict) else {}


def _dt_or_none(value: Any) -> Optional[datetime]:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except Exception:
        return None

def enqueue(user_id: str, payload: JobEnqueue) -> JobEnqueueOut:
    size = _payload_size(payload.payload)
    if size > JOBS_PAYLOAD_MAX_BYTES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="payload_too_large")

    job_type = payload.type.strip()
    safe_payload = _sanitize_job_payload(job_type, payload.payload)
    folder_id = safe_payload.get("folder_id")
    durable_payload = {
        "payload": safe_payload,
        "_meta": {
            "attempt": 0,
            "max_attempts": JOBS_MAX_ATTEMPTS,
            "started_at": None,
            "finished_at": None,
            "error_code": "",
            "error_message": "",
        },
    }
    created = jobs_store.create_job(
        user_id=user_id,
        folder_id=folder_id if isinstance(folder_id, str) else None,
        job_type=job_type,
        status="queued",
        payload=durable_payload,
    )
    enqueue_job(created["job_id"])

    request_id = get_request_id() or "unknown"
    log.info(
        "request_id=%s job_id=%s status=queued type=%s payload_bytes=%s",
        request_id,
        created["job_id"],
        job_type,
        size,
    )

    return JobEnqueueOut(
        job_id=created["job_id"],
        status=created["status"],
        attempt=0,
        max_attempts=JOBS_MAX_ATTEMPTS,
        created_at=created["created_at"],
    )


def get_status(user_id: str, job_id: str) -> JobStatusOut:
    job = jobs_store.get_job(job_id)
    if not job or job.get("user_id") != user_id:
        raise not_found_error()

    api_status = job["status"]
    if api_status == "running":
        api_status = "processing"

    meta = _extract_meta(job.get("payload") or {})
    attempt = int(meta.get("attempt") or 0)
    max_attempts = int(meta.get("max_attempts") or 0) or JOBS_MAX_ATTEMPTS
    started_at = _dt_or_none(meta.get("started_at"))
    finished_at = _dt_or_none(meta.get("finished_at"))
    error_code = str(meta.get("error_code") or "")
    error_message = str(meta.get("error_message") or "")

    error = None
    if error_code or error_message:
        error = JobErrorOut(
            code=error_code,
            message=error_message,
        )

    return JobStatusOut(
        job_id=job["job_id"],
        type=job["type"],
        status=api_status,
        attempt=attempt,
        max_attempts=max_attempts,
        created_at=job["created_at"],
        updated_at=job["updated_at"],
        started_at=started_at,
        finished_at=finished_at,
        error=error,
    )
