from fastapi import APIRouter, Depends, Response, status

from app.core.auth import CurrentUser, get_current_user
from app.core import ownership
from app.schemas.conversations import (
    ConversationCreateInFolder,
    ConversationListOut,
    ConversationOut,
)
from app.schemas.documents import DocumentListOut
from app.schemas.folders import FolderCreate, FolderListOut, FolderOut, FolderUpdate
from app.schemas.rag import RagSearchRequest, RagSearchResponse
from app.services import conversations as conversations_service
from app.services import documents as documents_service
from app.services import folders as folders_service
from app.services import rag as rag_service

router = APIRouter(prefix="/folders", tags=["folders"])


@router.post("", response_model=FolderOut, status_code=status.HTTP_201_CREATED)
def create_folder(
    payload: FolderCreate,
    user: CurrentUser = Depends(get_current_user),
) -> FolderOut:
    folder = folders_service.create_folder(user.user_id, payload.name)
    return folder


@router.get("", response_model=FolderListOut)
def list_folders(user: CurrentUser = Depends(get_current_user)) -> FolderListOut:
    items = folders_service.list_folders(user.user_id)
    return FolderListOut(items=items)


@router.get("/{folder_id}", response_model=FolderOut)
def get_folder(
    folder_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> FolderOut:
    return folders_service.get_folder(user.user_id, folder_id)


@router.patch("/{folder_id}", response_model=FolderOut)
def update_folder(
    folder_id: str,
    payload: FolderUpdate,
    user: CurrentUser = Depends(get_current_user),
) -> FolderOut:
    return folders_service.update_folder(user.user_id, folder_id, payload.name)


@router.delete("/{folder_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_folder(
    folder_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> Response:
    folders_service.delete_folder(user.user_id, folder_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{folder_id}/conversations", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def create_folder_conversation(
    folder_id: str,
    payload: ConversationCreateInFolder,
    user: CurrentUser = Depends(get_current_user),
) -> ConversationOut:
    user_id = ownership.get_user_id(user)
    conversation = conversations_service.create_conversation(user_id, folder_id, payload.title)
    return conversation


@router.get("/{folder_id}/conversations", response_model=ConversationListOut)
def list_folder_conversations(
    folder_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> ConversationListOut:
    user_id = ownership.get_user_id(user)
    items = conversations_service.list_by_folder(user_id, folder_id)
    return ConversationListOut(items=items)


@router.get("/{folder_id}/documents", response_model=DocumentListOut)
def list_folder_documents(
    folder_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> DocumentListOut:
    items = documents_service.list_by_folder(user.user_id, folder_id)
    return DocumentListOut(items=items)


@router.post("/{folder_id}/rag/search", response_model=RagSearchResponse)
def rag_search(
    folder_id: str,
    payload: RagSearchRequest,
    user: CurrentUser = Depends(get_current_user),
) -> RagSearchResponse:
    user_id = ownership.get_user_id(user)
    items = rag_service.search_folder(
        user_id=user_id,
        folder_id=folder_id,
        query_text=payload.query_text,
        top_k=payload.top_k,
    )
    return RagSearchResponse(items=items)
