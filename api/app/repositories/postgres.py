from __future__ import annotations

from typing import List, Optional
from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse

import psycopg
from psycopg.rows import class_row

from app.core.config import settings
from app.repositories.memory import FolderRecord, ConversationRecord, MessageRecord


def _ensure_sslmode(dsn: str) -> str:
    parsed = urlparse(dsn)
    if parsed.scheme not in ("postgres", "postgresql"):
        return dsn
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if "sslmode" not in query:
        query["sslmode"] = "require"
    new_query = urlencode(query)
    return urlunparse(
        (
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            parsed.params,
            new_query,
            parsed.fragment,
        )
    )


def _dsn() -> str:
    raw = settings.DATABASE_URL or settings.SUPABASE_DB_DSN
    if not raw:
        raise RuntimeError("DATABASE_URL_not_set")
    return _ensure_sslmode(raw)


def _connect() -> psycopg.Connection:
    return psycopg.connect(_dsn())


def create_folder(user_id: str, name: str) -> FolderRecord:
    query = (
        "INSERT INTO public.folders (user_id, name) "
        "VALUES (%s, %s) "
        "RETURNING id::text AS id, user_id::text AS user_id, name, created_at, updated_at;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(FolderRecord)) as cur:
            cur.execute(query, (user_id, name))
            return cur.fetchone()


def list_folders(user_id: str) -> List[FolderRecord]:
    query = (
        "SELECT id::text AS id, user_id::text AS user_id, name, created_at, updated_at "
        "FROM public.folders WHERE user_id = %s ORDER BY created_at;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(FolderRecord)) as cur:
            cur.execute(query, (user_id,))
            return list(cur.fetchall())


def get_folder(user_id: str, folder_id: str) -> Optional[FolderRecord]:
    query = (
        "SELECT id::text AS id, user_id::text AS user_id, name, created_at, updated_at "
        "FROM public.folders WHERE id = %s AND user_id = %s;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(FolderRecord)) as cur:
            cur.execute(query, (folder_id, user_id))
            return cur.fetchone()


def update_folder(user_id: str, folder_id: str, name: str) -> Optional[FolderRecord]:
    query = (
        "UPDATE public.folders SET name = %s, updated_at = now() "
        "WHERE id = %s AND user_id = %s "
        "RETURNING id::text AS id, user_id::text AS user_id, name, created_at, updated_at;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(FolderRecord)) as cur:
            cur.execute(query, (name, folder_id, user_id))
            return cur.fetchone()


def delete_folder(user_id: str, folder_id: str) -> bool:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM public.folders WHERE id = %s AND user_id = %s;",
                (folder_id, user_id),
            )
            if cur.fetchone() is None:
                return False
            cur.execute(
                "DELETE FROM public.messages WHERE folder_id = %s AND user_id = %s;",
                (folder_id, user_id),
            )
            cur.execute(
                "DELETE FROM public.conversations WHERE folder_id = %s AND user_id = %s;",
                (folder_id, user_id),
            )
            cur.execute(
                "DELETE FROM public.folders WHERE id = %s AND user_id = %s;",
                (folder_id, user_id),
            )
            return cur.rowcount > 0


def create_conversation(
    user_id: str,
    folder_id: str,
    title: Optional[str],
) -> ConversationRecord:
    query = (
        "INSERT INTO public.conversations (user_id, folder_id, title) "
        "VALUES (%s, %s, %s) "
        "RETURNING id::text AS id, user_id::text AS user_id, folder_id::text AS folder_id, "
        "title, created_at, updated_at;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(ConversationRecord)) as cur:
            cur.execute(query, (user_id, folder_id, title))
            return cur.fetchone()


def list_conversations(user_id: str, folder_id: str) -> List[ConversationRecord]:
    query = (
        "SELECT id::text AS id, user_id::text AS user_id, folder_id::text AS folder_id, "
        "title, created_at, updated_at "
        "FROM public.conversations WHERE user_id = %s AND folder_id = %s "
        "ORDER BY created_at;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(ConversationRecord)) as cur:
            cur.execute(query, (user_id, folder_id))
            return list(cur.fetchall())


def get_conversation(user_id: str, conversation_id: str) -> Optional[ConversationRecord]:
    query = (
        "SELECT id::text AS id, user_id::text AS user_id, folder_id::text AS folder_id, "
        "title, created_at, updated_at "
        "FROM public.conversations WHERE id = %s AND user_id = %s;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(ConversationRecord)) as cur:
            cur.execute(query, (conversation_id, user_id))
            return cur.fetchone()


def update_conversation(
    user_id: str,
    conversation_id: str,
    title: Optional[str],
) -> Optional[ConversationRecord]:
    query = (
        "UPDATE public.conversations SET title = %s, updated_at = now() "
        "WHERE id = %s AND user_id = %s "
        "RETURNING id::text AS id, user_id::text AS user_id, folder_id::text AS folder_id, "
        "title, created_at, updated_at;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(ConversationRecord)) as cur:
            cur.execute(query, (title, conversation_id, user_id))
            return cur.fetchone()


def delete_conversation(user_id: str, conversation_id: str) -> bool:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM public.conversations WHERE id = %s AND user_id = %s;",
                (conversation_id, user_id),
            )
            if cur.fetchone() is None:
                return False
            cur.execute(
                "DELETE FROM public.messages WHERE conversation_id = %s AND user_id = %s;",
                (conversation_id, user_id),
            )
            cur.execute(
                "DELETE FROM public.conversations WHERE id = %s AND user_id = %s;",
                (conversation_id, user_id),
            )
            return cur.rowcount > 0


def create_message(
    user_id: str,
    conversation_id: str,
    role: str,
    content: str,
) -> Optional[MessageRecord]:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT folder_id::text FROM public.conversations "
                "WHERE id = %s AND user_id = %s;",
                (conversation_id, user_id),
            )
            row = cur.fetchone()
            if row is None:
                return None
            folder_id = row[0]
        with conn.cursor(row_factory=class_row(MessageRecord)) as cur:
            cur.execute(
                "INSERT INTO public.messages (user_id, folder_id, conversation_id, role, content) "
                "VALUES (%s, %s, %s, %s, %s) "
                "RETURNING id::text AS id, user_id::text AS user_id, "
                "conversation_id::text AS conversation_id, role, content, created_at;",
                (user_id, folder_id, conversation_id, role, content),
            )
            return cur.fetchone()


def list_messages(user_id: str, conversation_id: str) -> List[MessageRecord]:
    query = (
        "SELECT id::text AS id, user_id::text AS user_id, "
        "conversation_id::text AS conversation_id, role, content, created_at "
        "FROM public.messages WHERE user_id = %s AND conversation_id = %s "
        "ORDER BY created_at;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(MessageRecord)) as cur:
            cur.execute(query, (user_id, conversation_id))
            return list(cur.fetchall())


def get_message(user_id: str, message_id: str) -> Optional[MessageRecord]:
    query = (
        "SELECT id::text AS id, user_id::text AS user_id, "
        "conversation_id::text AS conversation_id, role, content, created_at "
        "FROM public.messages WHERE id = %s AND user_id = %s;"
    )
    with _connect() as conn:
        with conn.cursor(row_factory=class_row(MessageRecord)) as cur:
            cur.execute(query, (message_id, user_id))
            return cur.fetchone()


def delete_message(user_id: str, message_id: str) -> bool:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM public.messages WHERE id = %s AND user_id = %s;",
                (message_id, user_id),
            )
            return cur.rowcount > 0
