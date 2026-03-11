from typing import List, Optional

from app.core import ownership
from app.repositories import store
from app.repositories.memory import FolderRecord


def create_folder(user_id: str, name: str) -> FolderRecord:
    return store.create_folder(user_id, name)


def list_folders(user_id: str) -> List[FolderRecord]:
    return store.list_folders(user_id)


def get_folder(user_id: str, folder_id: str) -> FolderRecord:
    return ownership.require_folder(user_id, folder_id)


def update_folder(user_id: str, folder_id: str, name: Optional[str]) -> FolderRecord:
    if name is None:
        return ownership.require_folder(user_id, folder_id)
    updated = store.update_folder(user_id, folder_id, name)
    if not updated:
        raise ownership.not_found_error()
    return updated


def delete_folder(user_id: str, folder_id: str) -> bool:
    ownership.require_folder(user_id, folder_id)
    deleted = store.delete_folder(user_id, folder_id)
    if not deleted:
        raise ownership.not_found_error()
    return deleted
