from typing import List

from app.core import ownership
from app.repositories import store
from app.repositories.memory import MessageRecord


def create_message(
    user_id: str,
    conversation_id: str,
    role: str,
    content: str,
) -> MessageRecord:
    ownership.require_conversation(user_id, conversation_id)
    return store.create_message(user_id, conversation_id, role, content)


def list_by_conversation(user_id: str, conversation_id: str) -> List[MessageRecord]:
    ownership.require_conversation(user_id, conversation_id)
    return store.list_messages(user_id, conversation_id)


def get_message(user_id: str, message_id: str) -> MessageRecord:
    return ownership.require_message(user_id, message_id)


def delete_message(user_id: str, message_id: str) -> None:
    ownership.require_message(user_id, message_id)
    deleted = store.delete_message(user_id, message_id)
    if not deleted:
        raise ownership.not_found_error()
