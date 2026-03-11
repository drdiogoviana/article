import hashlib
import logging
import time
import uuid
from typing import Callable, Optional

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.request_context import set_request_id

log = logging.getLogger("article_saas.audit")


def _hash_value(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:12]


def _sanitize_value(value: str) -> str:
    cleaned = "".join(ch if 32 <= ord(ch) <= 126 else "_" for ch in value)
    cleaned = "_".join(cleaned.split())
    return cleaned[:200]


def _get_client_ip(headers: Headers, scope: Scope) -> str:
    xff = headers.get("x-forwarded-for")
    if xff:
        first = xff.split(",", 1)[0].strip()
        if first:
            return first
    client = scope.get("client")
    if client and client[0]:
        return str(client[0])
    return "unknown"


class AuditMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        incoming_id = headers.get("x-request-id")
        request_id = incoming_id.strip() if incoming_id else uuid.uuid4().hex

        scope.setdefault("state", {})
        scope["state"]["request_id"] = request_id
        set_request_id(request_id)

        start = time.monotonic()
        status_code: Optional[int] = None

        async def send_wrapper(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message.get("status", 500)
                headers_mut = MutableHeaders(scope=message)
                headers_mut["X-Request-ID"] = request_id
            await send(message)

        await self.app(scope, receive, send_wrapper)

        duration_ms = int((time.monotonic() - start) * 1000)
        method = scope.get("method", "")
        path = scope.get("path", "")
        state = scope.get("state") or {}
        user_id = state.get("user_id")
        auth_failure = state.get("auth_failure")
        rate_limited = state.get("rate_limited")
        rate_limit_hit = bool(state.get("rate_limit_hit") or rate_limited)
        quota_hit = bool(state.get("quota_hit"))
        rate_limit_scope = state.get("rate_limit_scope")
        rate_limit_identifier = state.get("rate_limit_identifier")
        storage_unavailable = state.get("rate_limit_storage_unavailable")
        quota_storage_unavailable = state.get("quota_storage_unavailable")
        ip = _get_client_ip(headers, scope)
        user_agent = headers.get("user-agent")

        parts = [
            f"request_id={request_id}",
            f"method={method}",
            f"path={path}",
            f"status_code={status_code or 500}",
            f"duration_ms={duration_ms}",
            f"rate_limit_hit={'true' if rate_limit_hit else 'false'}",
            f"quota_hit={'true' if quota_hit else 'false'}",
        ]
        if user_id:
            parts.append(f"user_id={user_id}")
        if ip:
            parts.append(f"ip={ip}")
        if user_agent:
            parts.append(f"user_agent={_sanitize_value(user_agent)}")
        if auth_failure:
            parts.append(f"auth_failure={auth_failure}")
        if rate_limited:
            parts.append("rate_limited=true")
        if rate_limit_scope:
            parts.append(f"rate_limit_scope={rate_limit_scope}")
        if rate_limit_identifier:
            parts.append(f"rate_limit_identifier={_hash_value(str(rate_limit_identifier))}")
        if storage_unavailable:
            parts.append("rate_limit_storage_unavailable=true")
        if quota_storage_unavailable:
            parts.append("quota_storage_unavailable=true")

        log.info(" ".join(parts))
