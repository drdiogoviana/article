from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List, Optional
from uuid import uuid4


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class FolderRecord:
    id: str
    user_id: str
    name: str
    created_at: datetime
    updated_at: datetime


@dataclass
class ConversationRecord:
    id: str
    user_id: str
    folder_id: str
    title: Optional[str]
    created_at: datetime
    updated_at: datetime


@dataclass
class MessageRecord:
    id: str
    user_id: str
    conversation_id: str
    role: str
    content: str
    created_at: datetime


_folders: Dict[str, FolderRecord] = {}
_conversations: Dict[str, ConversationRecord] = {}
_messages: Dict[str, MessageRecord] = {}


def reset_storage() -> None:
    _folders.clear()
    _conversations.clear()
    _messages.clear()


def create_folder(user_id: str, name: str) -> FolderRecord:
    now = _now()
    folder = FolderRecord(
        id=uuid4().hex,
        user_id=user_id,
        name=name,
        created_at=now,
        updated_at=now,
    )
    _folders[folder.id] = folder
    return folder


def list_folders(user_id: str) -> List[FolderRecord]:
    return sorted(
        (folder for folder in _folders.values() if folder.user_id == user_id),
        key=lambda folder: folder.created_at,
    )


def get_folder(user_id: str, folder_id: str) -> Optional[FolderRecord]:
    folder = _folders.get(folder_id)
    if folder and folder.user_id == user_id:
        return folder
    return None


def update_folder(user_id: str, folder_id: str, name: str) -> Optional[FolderRecord]:
    folder = _folders.get(folder_id)
    if not folder or folder.user_id != user_id:
        return None
    folder.name = name
    folder.updated_at = _now()
    return folder


def delete_folder(user_id: str, folder_id: str) -> bool:
    folder = _folders.get(folder_id)
    if not folder or folder.user_id != user_id:
        return False
    del _folders[folder_id]
    to_delete = [cid for cid, conv in _conversations.items() if conv.folder_id == folder_id]
    for cid in to_delete:
        del _conversations[cid]
    for mid, msg in list(_messages.items()):
        if msg.conversation_id in to_delete:
            del _messages[mid]
    return True


def create_conversation(
    user_id: str,
    folder_id: str,
    title: Optional[str],
) -> ConversationRecord:
    now = _now()
    conversation = ConversationRecord(
        id=uuid4().hex,
        user_id=user_id,
        folder_id=folder_id,
        title=title,
        created_at=now,
        updated_at=now,
    )
    _conversations[conversation.id] = conversation
    return conversation


def list_conversations(user_id: str, folder_id: str) -> List[ConversationRecord]:
    return sorted(
        (
            conv
            for conv in _conversations.values()
            if conv.user_id == user_id and conv.folder_id == folder_id
        ),
        key=lambda conv: conv.created_at,
    )


def get_conversation(user_id: str, conversation_id: str) -> Optional[ConversationRecord]:
    conversation = _conversations.get(conversation_id)
    if conversation and conversation.user_id == user_id:
        return conversation
    return None


def update_conversation(
    user_id: str,
    conversation_id: str,
    title: Optional[str],
) -> Optional[ConversationRecord]:
    conversation = _conversations.get(conversation_id)
    if not conversation or conversation.user_id != user_id:
        return None
    conversation.title = title
    conversation.updated_at = _now()
    return conversation


def delete_conversation(user_id: str, conversation_id: str) -> bool:
    conversation = _conversations.get(conversation_id)
    if not conversation or conversation.user_id != user_id:
        return False
    del _conversations[conversation_id]
    for mid, msg in list(_messages.items()):
        if msg.conversation_id == conversation_id:
            del _messages[mid]
    return True


def create_message(
    user_id: str,
    conversation_id: str,
    role: str,
    content: str,
) -> MessageRecord:
    now = _now()
    message = MessageRecord(
        id=uuid4().hex,
        user_id=user_id,
        conversation_id=conversation_id,
        role=role,
        content=content,
        created_at=now,
    )
    _messages[message.id] = message
    return message


def list_messages(user_id: str, conversation_id: str) -> List[MessageRecord]:
    return sorted(
        (
            msg
            for msg in _messages.values()
            if msg.user_id == user_id and msg.conversation_id == conversation_id
        ),
        key=lambda msg: msg.created_at,
    )


def get_message(user_id: str, message_id: str) -> Optional[MessageRecord]:
    message = _messages.get(message_id)
    if message and message.user_id == user_id:
        return message
    return None


def delete_message(user_id: str, message_id: str) -> bool:
    message = _messages.get(message_id)
    if not message or message.user_id != user_id:
        return False
    del _messages[message_id]
    return True
