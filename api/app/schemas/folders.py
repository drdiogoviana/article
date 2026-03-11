from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, constr, ConfigDict

NameStr = constr(strip_whitespace=True, min_length=1, max_length=200)
IdStr = constr(strip_whitespace=True, min_length=1, max_length=200)


class FolderCreate(BaseModel):
    name: NameStr = Field(..., description="Folder name")


class FolderUpdate(BaseModel):
    name: Optional[NameStr] = Field(None, description="Folder name")


class FolderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: IdStr
    user_id: IdStr
    name: NameStr
    created_at: datetime
    updated_at: datetime


class FolderListOut(BaseModel):
    items: List[FolderOut]
