import json
from typing import Iterable

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import StreamingResponse

from app.core.auth import CurrentUser, get_current_user
from app.core import ownership
from app.schemas.conversations import (
    ConversationCreate,
    ConversationListOut,
    ConversationOut,
    ConversationUpdate,
)
from app.integrations.llm.dtos import ChatMessage
from app.schemas.messages import MessageCreate, MessageListOut, MessageOut
from app.services import conversations as conversations_service
from app.services import messages as messages_service
from app.services.llm_service import LLMService
from app.services import rag as rag_service

router = APIRouter(prefix="/conversations", tags=["conversations"])
ASSISTANT_CONTEXT_LIMIT = 20
STREAM_CHUNK_SIZE = 24


def _chunk_text(content: str, chunk_size: int = STREAM_CHUNK_SIZE) -> Iterable[str]:
    if not content:
        return []
    return (content[i : i + chunk_size] for i in range(0, len(content), chunk_size))


@router.post("", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: ConversationCreate,
    user: CurrentUser = Depends(get_current_user),
) -> ConversationOut:
    user_id = ownership.get_user_id(user)
    conversation = conversations_service.create_conversation(user_id, payload.folder_id, payload.title)
    return conversation


@router.get("", response_model=ConversationListOut)
def list_conversations(
    folder_id: str = Query(..., min_length=1, max_length=200),
    user: CurrentUser = Depends(get_current_user),
) -> ConversationListOut:
    user_id = ownership.get_user_id(user)
    items = conversations_service.list_by_folder(user_id, folder_id)
    return ConversationListOut(items=items)


@router.get("/{conversation_id}", response_model=ConversationOut)
def get_conversation(
    conversation_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> ConversationOut:
    user_id = ownership.get_user_id(user)
    return conversations_service.get_conversation(user_id, conversation_id)


@router.patch("/{conversation_id}", response_model=ConversationOut)
def update_conversation(
    conversation_id: str,
    payload: ConversationUpdate,
    user: CurrentUser = Depends(get_current_user),
) -> ConversationOut:
    user_id = ownership.get_user_id(user)
    return conversations_service.update_conversation(user_id, conversation_id, payload.title)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> Response:
    user_id = ownership.get_user_id(user)
    conversations_service.delete_conversation(user_id, conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{conversation_id}/messages", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
def create_message(
    conversation_id: str,
    payload: MessageCreate,
    user: CurrentUser = Depends(get_current_user),
) -> MessageOut:
    user_id = ownership.get_user_id(user)
    return messages_service.create_message(user_id, conversation_id, payload.role, payload.content)


@router.get("/{conversation_id}/messages", response_model=MessageListOut)
def list_messages(
    conversation_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> MessageListOut:
    user_id = ownership.get_user_id(user)
    items = messages_service.list_by_conversation(user_id, conversation_id)
    items_out = [MessageOut.model_validate(m, from_attributes=True) for m in items]
    return MessageListOut(items=items_out)


@router.post("/{conversation_id}/assistant", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
def create_assistant_message(
    conversation_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> MessageOut:
    user_id = ownership.get_user_id(user)
    conversation = ownership.require_conversation(user_id, conversation_id)
    items = messages_service.list_by_conversation(user_id, conversation_id)
    recent = items[-ASSISTANT_CONTEXT_LIMIT:] if items else []
    messages = [ChatMessage(role=item.role, content=item.content) for item in recent]
    messages, _sources = rag_service.build_messages_with_context(
        user_id=user_id,
        folder_id=conversation.folder_id,
        messages=messages,
    )
    service = LLMService()
    reply = service.generate_assistant_reply(messages)
    return messages_service.create_message(user_id, conversation_id, "assistant", reply)


@router.post(
    "/{conversation_id}/assistant/stream",
    responses={200: {"content": {"text/event-stream": {}}}},
)
def stream_assistant_message(
    conversation_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> StreamingResponse:
    user_id = ownership.get_user_id(user)
    conversation = ownership.require_conversation(user_id, conversation_id)
    items = messages_service.list_by_conversation(user_id, conversation_id)
    recent = items[-ASSISTANT_CONTEXT_LIMIT:] if items else []
    messages = [ChatMessage(role=item.role, content=item.content) for item in recent]
    messages, sources = rag_service.build_messages_with_context(
        user_id=user_id,
        folder_id=conversation.folder_id,
        messages=messages,
    )
    service = LLMService()
    reply = service.generate_assistant_reply(messages)

    def event_stream() -> Iterable[str]:
        for index, token in enumerate(_chunk_text(reply)):
            payload = {"token": token, "index": index}
            yield f"event: delta\ndata: {json.dumps(payload)}\n\n"
        stored = messages_service.create_message(user_id, conversation_id, "assistant", reply)
        payload = {"message_id": stored.id, "content": stored.content, "finish_reason": "stop"}
        if rag_service.include_sources_in_stream() and sources:
            payload["sources"] = [
                {
                    "document_id": s.document_id,
                    "chunk_index": s.chunk_index,
                    "score": s.score,
                    "content": s.content,
                }
                for s in sources
            ]
        yield f"event: done\ndata: {json.dumps(payload)}\n\n"

    headers = {
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    }
    return StreamingResponse(event_stream(), media_type="text/event-stream", headers=headers)
