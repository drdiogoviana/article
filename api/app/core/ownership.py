from fastapi import HTTPException, status

from app.core.auth import CurrentUser
from app.repositories import store
from app.repositories.memory import ConversationRecord, FolderRecord, MessageRecord


def get_user_id(user: CurrentUser) -> str:
    return user.user_id


def not_found_error() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not_found")


def require_folder(user_id: str, folder_id: str) -> FolderRecord:
    folder = store.get_folder(user_id, folder_id)
    if not folder:
        raise not_found_error()
    return folder


def require_conversation(
    user_id: str,
    conversation_id: str,
    *,
    folder_id: str | None = None,
) -> ConversationRecord:
    conversation = store.get_conversation(user_id, conversation_id)
    if not conversation:
        raise not_found_error()
    if folder_id and conversation.folder_id != folder_id:
        raise not_found_error()
    return conversation


def require_message(
    user_id: str,
    message_id: str,
    *,
    conversation_id: str | None = None,
) -> MessageRecord:
    message = store.get_message(user_id, message_id)
    if not message:
        raise not_found_error()
    if conversation_id and message.conversation_id != conversation_id:
        raise not_found_error()
    return message
