import logging
import time
from dataclasses import dataclass
from typing import Optional

from redis import asyncio as redis

from app.core.config import QUOTAS_FAIL_OPEN, QUOTAS_REDIS_URL

log = logging.getLogger("article_saas.quota")


@dataclass(frozen=True)
class QuotaResult:
    allowed: bool
    count: int
    limit: int
    window_seconds: int
    reset_seconds: int
    storage_unavailable: bool = False


_REDIS: Optional[redis.Redis] = None


def _get_redis() -> redis.Redis:
    global _REDIS
    if _REDIS is None:
        _REDIS = redis.from_url(QUOTAS_REDIS_URL, decode_responses=True)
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


async def hit_quota(scope: str, identifier: str, limit: str) -> QuotaResult:
    count, window_seconds = _parse_limit(limit)
    now = int(time.time())
    window_epoch = now // window_seconds
    key = f"quota:{scope}:{identifier}:{window_epoch}"
    try:
        client = _get_redis()
        current = await client.incr(key)
        if current == 1:
            await client.expire(key, window_seconds)
        allowed = current <= count
        reset_seconds = window_seconds - (now % window_seconds)
        return QuotaResult(
            allowed=allowed,
            count=int(current),
            limit=count,
            window_seconds=window_seconds,
            reset_seconds=reset_seconds,
        )
    except Exception as exc:
        log.warning("quota storage unavailable: %s", str(exc))
        if QUOTAS_FAIL_OPEN:
            return QuotaResult(
                allowed=True,
                count=0,
                limit=count,
                window_seconds=window_seconds,
                reset_seconds=0,
                storage_unavailable=True,
            )
        raise
