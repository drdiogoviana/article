import ipaddress
import logging
import time
from dataclasses import dataclass
from typing import Optional

from fastapi import Request
from redis import asyncio as redis

from app.core.config import RATE_LIMIT_FAIL_OPEN, RATE_LIMIT_REDIS_URL

log = logging.getLogger("article_saas.rate_limit")


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    count: int
    limit: int
    window_seconds: int
    retry_after: int
    storage_unavailable: bool = False


_REDIS: Optional[redis.Redis] = None


def _get_redis() -> redis.Redis:
    global _REDIS
    if _REDIS is None:
        _REDIS = redis.from_url(RATE_LIMIT_REDIS_URL, decode_responses=True)
    return _REDIS


def _parse_limit(limit: str) -> tuple[int, int]:
    if not limit:
        raise ValueError("limit vazio")
    raw = limit.strip().lower()
    if "/" not in raw:
        raise ValueError("limit sem unidade")
    count_raw, unit_raw = raw.split("/", 1)
    try:
        count = int(count_raw.strip())
    except ValueError as exc:
        raise ValueError("limit invalido") from exc
    unit = unit_raw.strip()
    if unit.endswith("s"):
        unit = unit[:-1]
    if unit in {"sec", "second"}:
        window_seconds = 1
    elif unit in {"min", "minute"}:
        window_seconds = 60
    elif unit in {"hr", "hour"}:
        window_seconds = 3600
    elif unit in {"day", "daily", "d"}:
        window_seconds = 86400
    else:
        raise ValueError("unidade desconhecida")
    if count <= 0:
        raise ValueError("limit invalido")
    return count, window_seconds


def get_client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for")
    if xff:
        first = xff.split(",", 1)[0].strip()
        if first:
            try:
                ipaddress.ip_address(first)
                return first
            except ValueError:
                pass
    client = request.client
    return client.host if client else "unknown"


async def hit(scope: str, identifier: str, limit: str) -> RateLimitResult:
    count, window_seconds = _parse_limit(limit)
    now = int(time.time())
    window_epoch = now // window_seconds
    key = f"rl:{scope}:{identifier}:{window_epoch}"
    try:
        client = _get_redis()
        current = await client.incr(key)
        if current == 1:
            await client.expire(key, window_seconds)
        allowed = current <= count
        retry_after = window_seconds - (now % window_seconds)
        return RateLimitResult(
            allowed=allowed,
            count=int(current),
            limit=count,
            window_seconds=window_seconds,
            retry_after=retry_after,
        )
    except Exception as exc:
        log.warning("rate limit storage unavailable: %s", str(exc))
        if RATE_LIMIT_FAIL_OPEN:
            return RateLimitResult(
                allowed=True,
                count=0,
                limit=count,
                window_seconds=window_seconds,
                retry_after=0,
                storage_unavailable=True,
            )
        raise
