from typing import List

from fastapi import HTTPException, status

from app.core import ownership
from app.repositories import documents_store
from app.schemas.documents import DocumentProcessOut
from app.schemas.jobs import JobEnqueue
from app.services import jobs as jobs_service


def list_by_folder(user_id: str, folder_id: str) -> List[dict]:
    ownership.require_folder(user_id, folder_id)
    return documents_store.list_by_folder(user_id, folder_id)


def get_document(user_id: str, document_id: str) -> dict:
    doc = documents_store.get(user_id, document_id)
    if not doc:
        raise ownership.not_found_error()
    return doc


def process_document(user_id: str, document_id: str) -> DocumentProcessOut:
    proc = documents_store.get_for_processing(user_id, document_id)
    if not proc:
        raise ownership.not_found_error()

    if proc.get("document_status") == "processing":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="document_processing")

    upload_id = proc.get("upload_id")
    storage_bucket = proc.get("storage_bucket")
    storage_path = proc.get("storage_path")
    folder_id = proc.get("folder_id")
    if not upload_id or not storage_bucket or not storage_path or not folder_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="document_missing_upload")

    documents_store.update_status(user_id, document_id, "pending")

    job = jobs_service.enqueue(
        user_id,
        JobEnqueue(
            type="document_ingest",
            payload={
                "upload_id": upload_id,
                "document_id": document_id,
                "folder_id": folder_id,
                "storage_bucket": storage_bucket,
                "storage_path": storage_path,
            },
        ),
    )

    return DocumentProcessOut(job_id=job.job_id, status=job.status)


def reindex_document(user_id: str, document_id: str) -> DocumentProcessOut:
    proc = documents_store.get_for_embedding(user_id, document_id)
    if not proc:
        raise ownership.not_found_error()
    if proc.get("status") == "processing":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="document_processing")
    if not proc.get("content_text"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="document_missing_text")

    documents_store.update_status(user_id, document_id, "pending")

    job = jobs_service.enqueue(
        user_id,
        JobEnqueue(
            type="document_embed",
            payload={
                "document_id": document_id,
                "folder_id": proc.get("folder_id"),
            },
        ),
    )
    return DocumentProcessOut(job_id=job.job_id, status=job.status)
