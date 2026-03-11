from typing import List, Optional

from app.core import ownership
from app.repositories import store
from app.repositories.memory import ConversationRecord


def create_conversation(
    user_id: str,
    folder_id: str,
    title: Optional[str],
) -> ConversationRecord:
    ownership.require_folder(user_id, folder_id)
    return store.create_conversation(user_id, folder_id, title)


def list_by_folder(
    user_id: str,
    folder_id: str,
) -> List[ConversationRecord]:
    ownership.require_folder(user_id, folder_id)
    return store.list_conversations(user_id, folder_id)


def get_conversation(user_id: str, conversation_id: str) -> ConversationRecord:
    return ownership.require_conversation(user_id, conversation_id)


def update_conversation(
    user_id: str,
    conversation_id: str,
    title: Optional[str],
) -> ConversationRecord:
    ownership.require_conversation(user_id, conversation_id)
    updated = store.update_conversation(user_id, conversation_id, title)
    if not updated:
        raise ownership.not_found_error()
    return updated


def delete_conversation(user_id: str, conversation_id: str) -> None:
    ownership.require_conversation(user_id, conversation_id)
    deleted = store.delete_conversation(user_id, conversation_id)
    if not deleted:
        raise ownership.not_found_error()
