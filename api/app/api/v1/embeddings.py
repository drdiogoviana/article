from fastapi import APIRouter, Depends

from app.core.auth import CurrentUser, get_current_user
from app.core import ownership
from app.schemas.embeddings import EmbeddingsRequest, EmbeddingsResponse
from app.services.llm_service import LLMService

router = APIRouter(prefix="/embeddings", tags=["embeddings"])


@router.post("", response_model=EmbeddingsResponse)
def create_embeddings(
    payload: EmbeddingsRequest,
    user: CurrentUser = Depends(get_current_user),
) -> EmbeddingsResponse:
    ownership.get_user_id(user)
    service = LLMService()
    vectors, dim = service.generate_embeddings(payload.texts)
    return EmbeddingsResponse(vectors=vectors, dim=dim)
