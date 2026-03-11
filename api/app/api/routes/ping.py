from fastapi import APIRouter, Depends

from app.core.auth import require_internal_token

router = APIRouter()


@router.get("/ping")
def ping(_: None = Depends(require_internal_token)) -> dict:
    return {"status": "ok", "ping": "pong"}
