from typing import List, Optional

from pydantic import BaseModel, Field, constr


IdStr = constr(strip_whitespace=True, min_length=1, max_length=200)
TextStr = constr(strip_whitespace=True, min_length=1, max_length=4000)


class RagSearchRequest(BaseModel):
    query_text: TextStr = Field(..., description="Search query")
    top_k: Optional[int] = Field(None, ge=1, le=100, description="Override top-k")


class RagChunkOut(BaseModel):
    document_id: IdStr
    chunk_index: int
    score: float
    content: str


class RagSearchResponse(BaseModel):
    items: List[RagChunkOut]
