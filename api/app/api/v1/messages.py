from fastapi import APIRouter, Depends, Response, status

from app.core import ownership
from app.core.auth import CurrentUser, get_current_user
from app.schemas.messages import MessageOut
from app.services import messages as messages_service

router = APIRouter(prefix="/messages", tags=["messages"])


@router.get("/{message_id}", response_model=MessageOut)
def get_message(
    message_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> MessageOut:
    user_id = ownership.get_user_id(user)
    return messages_service.get_message(user_id, message_id)


@router.delete("/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_message(
    message_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> Response:
    user_id = ownership.get_user_id(user)
    messages_service.delete_message(user_id, message_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
