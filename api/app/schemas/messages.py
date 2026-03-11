from datetime import datetime
from typing import List

from pydantic import BaseModel, Field, constr

IdStr = constr(strip_whitespace=True, min_length=1, max_length=200)
RoleStr = constr(strip_whitespace=True, min_length=1, max_length=40)
ContentStr = constr(strip_whitespace=True, min_length=1, max_length=4000)


class MessageCreate(BaseModel):
    role: RoleStr = Field(..., description="Message role (user/assistant/system)")
    content: ContentStr = Field(..., description="Message content")


class MessageOut(BaseModel):
    id: IdStr
    user_id: IdStr
    conversation_id: IdStr
    role: RoleStr
    content: ContentStr
    created_at: datetime


class MessageListOut(BaseModel):
    items: List[MessageOut]
