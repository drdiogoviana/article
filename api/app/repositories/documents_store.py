from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.repositories import documents_postgres


def _use_postgres() -> bool:
    return bool(settings.DATABASE_URL or settings.SUPABASE_DB_DSN)


def _row_to_api(row: documents_postgres.DocumentWithUploadRow) -> Dict[str, Any]:
    upload = None
    if row.upload_original_filename or row.upload_mime_type or row.upload_size_bytes is not None:
        upload = {
            "original_filename": row.upload_original_filename,
            "mime_type": row.upload_mime_type,
            "size_bytes": row.upload_size_bytes,
        }
    return {
        "id": row.id,
        "user_id": row.user_id,
        "folder_id": row.folder_id,
        "upload_id": row.upload_id,
        "title": row.title,
        "source": row.source,
        "status": row.status,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
        "upload": upload,
    }


def list_by_folder(user_id: str, folder_id: str, *, limit: int = 200) -> List[Dict[str, Any]]:
    if not _use_postgres():
        return []
    rows = documents_postgres.list_documents_by_folder(user_id, folder_id, limit=limit)
    return [_row_to_api(row) for row in rows]


def get(user_id: str, document_id: str) -> Optional[Dict[str, Any]]:
    if not _use_postgres():
        return None
    row = documents_postgres.get_document(user_id, document_id)
    return _row_to_api(row) if row else None


def get_for_processing(user_id: str, document_id: str) -> Optional[Dict[str, Any]]:
    if not _use_postgres():
        return None
    row = documents_postgres.get_document_for_processing(user_id, document_id)
    if not row:
        return None
    return {
        "document_id": row.document_id,
        "user_id": row.user_id,
        "folder_id": row.folder_id,
        "upload_id": row.upload_id,
        "document_status": row.document_status,
        "storage_bucket": row.storage_bucket,
        "storage_path": row.storage_path,
        "upload_original_filename": row.upload_original_filename,
        "upload_mime_type": row.upload_mime_type,
        "upload_size_bytes": row.upload_size_bytes,
    }


def get_for_embedding(user_id: str, document_id: str) -> Optional[Dict[str, Any]]:
    if not _use_postgres():
        return None
    row = documents_postgres.get_document_for_embedding(user_id, document_id)
    if not row:
        return None
    return {
        "document_id": row.document_id,
        "user_id": row.user_id,
        "folder_id": row.folder_id,
        "status": row.status,
        "content_text": row.content_text,
        "metadata": row.metadata or {},
    }


def update_status(user_id: str, document_id: str, new_status: str) -> None:
    if not _use_postgres():
        return
    documents_postgres.update_document_status(user_id, document_id, new_status)




def update_result(user_id: str, document_id: str, *, content_text: str | None, metadata: dict, error: str | None) -> None:
    if not _use_postgres():
        return
    documents_postgres.update_document_result(
        user_id,
        document_id,
        content_text=content_text,
        metadata=metadata,
        error=error,
    )


def update_metadata(user_id: str, document_id: str, metadata: dict) -> None:
    if not _use_postgres():
        return
    documents_postgres.update_document_metadata(user_id, document_id, metadata)


def list_needing_ingest(*, limit: int = 10) -> List[Dict[str, Any]]:
    if not _use_postgres():
        return []
    rows = documents_postgres.list_documents_needing_ingest(limit=limit)
    return [{"document_id": r.document_id, "user_id": r.user_id, "folder_id": r.folder_id} for r in rows]


def list_needing_embed(*, limit: int = 10) -> List[Dict[str, Any]]:
    if not _use_postgres():
        return []
    rows = documents_postgres.list_documents_needing_embed(limit=limit)
    return [{"document_id": r.document_id, "user_id": r.user_id, "folder_id": r.folder_id} for r in rows]
