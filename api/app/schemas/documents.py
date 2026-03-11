from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, constr

IdStr = constr(strip_whitespace=True, min_length=1, max_length=200)
DocStatusStr = constr(strip_whitespace=True, min_length=1, max_length=32)


class UploadMetaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    original_filename: Optional[str] = None
    mime_type: Optional[str] = None
    size_bytes: Optional[int] = None


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: IdStr
    user_id: IdStr
    folder_id: IdStr
    upload_id: Optional[IdStr] = None
    title: Optional[str] = None
    source: Optional[str] = None
    status: DocStatusStr = Field(..., description="pending|processing|ready|failed")
    created_at: datetime
    updated_at: datetime
    upload: Optional[UploadMetaOut] = None


class DocumentListOut(BaseModel):
    items: List[DocumentOut]


class DocumentProcessOut(BaseModel):
    job_id: IdStr
    status: DocStatusStr

