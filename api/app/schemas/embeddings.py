from typing import List

from pydantic import BaseModel, Field, constr


TextStr = constr(strip_whitespace=True, min_length=1, max_length=4000)


class EmbeddingsRequest(BaseModel):
    texts: List[TextStr] = Field(..., min_length=1)


class EmbeddingsResponse(BaseModel):
    vectors: List[List[float]]
    dim: int
