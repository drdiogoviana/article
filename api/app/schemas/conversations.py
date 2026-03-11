from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, constr, ConfigDict

TitleStr = constr(strip_whitespace=True, min_length=1, max_length=200)
IdStr = constr(strip_whitespace=True, min_length=1, max_length=200)


class ConversationCreate(BaseModel):
    folder_id: IdStr = Field(..., description="Folder id")
    title: Optional[TitleStr] = Field(None, description="Conversation title")


class ConversationCreateInFolder(BaseModel):
    title: Optional[TitleStr] = Field(None, description="Conversation title")


class ConversationUpdate(BaseModel):
    title: Optional[TitleStr] = Field(None, description="Conversation title")


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: IdStr
    user_id: IdStr
    folder_id: IdStr
    title: Optional[TitleStr]
    created_at: datetime
    updated_at: datetime


class ConversationListOut(BaseModel):
    items: List[ConversationOut]
