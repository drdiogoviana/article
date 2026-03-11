import logging
from typing import Callable

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.config import RATE_LIMIT_ENABLED, RATE_LIMIT_IP
from app.core.rate_limit import get_client_ip, hit

log = logging.getLogger("article_saas.rate_limit")


class RateLimitIPMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: Callable) -> JSONResponse:
        path = request.url.path
        should_limit = path.startswith("/v1/")
        if not RATE_LIMIT_ENABLED or path == "/health" or not should_limit:
            return await call_next(request)

        identifier = get_client_ip(request)
        result = await hit("ip", identifier, RATE_LIMIT_IP)
        if result.storage_unavailable:
            request.state.rate_limit_storage_unavailable = True

        if not result.allowed:
            request.state.rate_limit_hit = True
            request.state.rate_limited = True
            request.state.rate_limit_scope = "ip"
            request.state.rate_limit_identifier = identifier
            headers = {"Retry-After": str(result.retry_after)} if result.retry_after else None
            return JSONResponse(
                status_code=429,
                content={"detail": "rate_limited"},
                headers=headers,
            )

        return await call_next(request)
