from __future__ import annotations

from typing import List, Optional

from app.core.config import settings
from app.repositories import memory
from app.repositories import postgres
from app.repositories.memory import FolderRecord, ConversationRecord, MessageRecord


def _use_postgres() -> bool:
    return bool(settings.DATABASE_URL or settings.SUPABASE_DB_DSN)


def create_folder(user_id: str, name: str) -> FolderRecord:
    if _use_postgres():
        return postgres.create_folder(user_id, name)
    return memory.create_folder(user_id, name)


def list_folders(user_id: str) -> List[FolderRecord]:
    if _use_postgres():
        return postgres.list_folders(user_id)
    return memory.list_folders(user_id)


def get_folder(user_id: str, folder_id: str) -> Optional[FolderRecord]:
    if _use_postgres():
        return postgres.get_folder(user_id, folder_id)
    return memory.get_folder(user_id, folder_id)


def update_folder(user_id: str, folder_id: str, name: str) -> Optional[FolderRecord]:
    if _use_postgres():
        return postgres.update_folder(user_id, folder_id, name)
    return memory.update_folder(user_id, folder_id, name)


def delete_folder(user_id: str, folder_id: str) -> bool:
    if _use_postgres():
        return postgres.delete_folder(user_id, folder_id)
    return memory.delete_folder(user_id, folder_id)


def create_conversation(
    user_id: str,
    folder_id: str,
    title: Optional[str],
) -> ConversationRecord:
    if _use_postgres():
        return postgres.create_conversation(user_id, folder_id, title)
    return memory.create_conversation(user_id, folder_id, title)


def list_conversations(user_id: str, folder_id: str) -> List[ConversationRecord]:
    if _use_postgres():
        return postgres.list_conversations(user_id, folder_id)
    return memory.list_conversations(user_id, folder_id)


def get_conversation(user_id: str, conversation_id: str) -> Optional[ConversationRecord]:
    if _use_postgres():
        return postgres.get_conversation(user_id, conversation_id)
    return memory.get_conversation(user_id, conversation_id)


def update_conversation(
    user_id: str,
    conversation_id: str,
    title: Optional[str],
) -> Optional[ConversationRecord]:
    if _use_postgres():
        return postgres.update_conversation(user_id, conversation_id, title)
    return memory.update_conversation(user_id, conversation_id, title)


def delete_conversation(user_id: str, conversation_id: str) -> bool:
    if _use_postgres():
        return postgres.delete_conversation(user_id, conversation_id)
    return memory.delete_conversation(user_id, conversation_id)


def create_message(
    user_id: str,
    conversation_id: str,
    role: str,
    content: str,
) -> Optional[MessageRecord]:
    if _use_postgres():
        return postgres.create_message(user_id, conversation_id, role, content)
    return memory.create_message(user_id, conversation_id, role, content)


def list_messages(user_id: str, conversation_id: str) -> List[MessageRecord]:
    if _use_postgres():
        return postgres.list_messages(user_id, conversation_id)
    return memory.list_messages(user_id, conversation_id)


def get_message(user_id: str, message_id: str) -> Optional[MessageRecord]:
    if _use_postgres():
        return postgres.get_message(user_id, message_id)
    return memory.get_message(user_id, message_id)


def delete_message(user_id: str, message_id: str) -> bool:
    if _use_postgres():
        return postgres.delete_message(user_id, message_id)
    return memory.delete_message(user_id, message_id)
