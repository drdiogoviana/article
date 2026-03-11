from fastapi import APIRouter, Depends, Request

from app.core.auth import CurrentUser, get_current_user

router = APIRouter()


@router.get("/me")
def me(user: CurrentUser = Depends(get_current_user)) -> dict:
    return {"sub": user.user_id, "email": user.claims.get("email")}


@router.get("/ping")
def ping(
    request: Request,
    user: CurrentUser = Depends(get_current_user),
) -> dict:
    return {"status": "ok", "ping": "pong", "user_id": request.state.user_id, "sub": user.user_id}
