import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import redis

from app.core.config import (
    JOBS_QUEUE_KEY,
    JOBS_REDIS_URL,
    JOBS_STATUS_PREFIX,
    JOBS_STATUS_TTL_SECONDS,
)

_REDIS: Optional[redis.Redis] = None


def _get_redis() -> redis.Redis:
    global _REDIS
    if _REDIS is None:
        _REDIS = redis.Redis.from_url(JOBS_REDIS_URL, decode_responses=True)
    return _REDIS


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _job_key(job_id: str) -> str:
    return f"{JOBS_STATUS_PREFIX}:{job_id}"


def _serialize(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, separators=(",", ":"))
    return str(value)


def _deserialize_payload(raw: str) -> Dict[str, Any]:
    if not raw:
        return {}
    try:
        value = json.loads(raw)
        if isinstance(value, dict):
            return value
    except json.JSONDecodeError:
        return {}
    return {}


def _coerce_int(raw: str, default: int = 0) -> int:
    try:
        return int(raw)
    except (TypeError, ValueError):
        return default


def create_job_record(
    user_id: str,
    job_type: str,
    payload: Dict[str, Any],
    max_attempts: int,
) -> Dict[str, str]:
    job_id = str(uuid.uuid4())
    now = _now_iso()
    record = {
        "job_id": job_id,
        "user_id": user_id,
        "type": job_type,
        "status": "queued",
        "created_at": now,
        "updated_at": now,
        "started_at": "",
        "finished_at": "",
        "attempt": "0",
        "max_attempts": str(max_attempts),
        "payload": _serialize(payload),
        "error_code": "",
        "error_message": "",
    }
    return record


def save_job(record: Dict[str, str]) -> None:
    job_id = record["job_id"]
    key = _job_key(job_id)
    client = _get_redis()
    client.hset(key, mapping=record)
    client.expire(key, JOBS_STATUS_TTL_SECONDS)


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    key = _job_key(job_id)
    client = _get_redis()
    data = client.hgetall(key)
    if not data:
        return None
    return {
        "job_id": data.get("job_id", job_id),
        "user_id": data.get("user_id", ""),
        "type": data.get("type", ""),
        "status": data.get("status", ""),
        "created_at": data.get("created_at", ""),
        "updated_at": data.get("updated_at", ""),
        "started_at": data.get("started_at", ""),
        "finished_at": data.get("finished_at", ""),
        "attempt": _coerce_int(data.get("attempt", "0"), 0),
        "max_attempts": _coerce_int(data.get("max_attempts", "0"), 0),
        "payload": _deserialize_payload(data.get("payload", "")),
        "error_code": data.get("error_code", ""),
        "error_message": data.get("error_message", ""),
    }


def update_job(job_id: str, **fields: Any) -> None:
    key = _job_key(job_id)
    client = _get_redis()
    fields["updated_at"] = _now_iso()
    serialized = {k: _serialize(v) for k, v in fields.items()}
    client.hset(key, mapping=serialized)
    client.expire(key, JOBS_STATUS_TTL_SECONDS)


def enqueue_job(job_id: str) -> None:
    client = _get_redis()
    client.rpush(JOBS_QUEUE_KEY, job_id)


def pop_job(block_seconds: int) -> Optional[str]:
    client = _get_redis()
    result = client.blpop(JOBS_QUEUE_KEY, timeout=block_seconds)
    if not result:
        return None
    _, job_id = result
    return job_id
