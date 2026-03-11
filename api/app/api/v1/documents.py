from fastapi import APIRouter, Depends, status

from app.core.auth import CurrentUser, get_current_user
from app.schemas.documents import DocumentOut, DocumentProcessOut
from app.services import documents as documents_service

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> DocumentOut:
    return documents_service.get_document(user.user_id, document_id)


@router.post(
    "/{document_id}/process",
    response_model=DocumentProcessOut,
    status_code=status.HTTP_202_ACCEPTED,
)
def process_document(
    document_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> DocumentProcessOut:
    return documents_service.process_document(user.user_id, document_id)


@router.post(
    "/{document_id}/reindex",
    response_model=DocumentProcessOut,
    status_code=status.HTTP_202_ACCEPTED,
)
def reindex_document(
    document_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> DocumentProcessOut:
    return documents_service.reindex_document(user.user_id, document_id)
