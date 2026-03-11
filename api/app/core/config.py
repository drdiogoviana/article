import os
from dataclasses import dataclass


def get_env(name: str, default: str = "") -> str:
    return os.getenv(name, default)

def get_env_int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default

def get_env_float(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default

def get_quota_user_daily(default: str = "1000/day") -> str:
    # Prefer explicit QUOTAS_USER_DAILY (ex.: "5/day")
    raw = os.getenv("QUOTAS_USER_DAILY", "").strip()
    if raw:
        return raw

    # Alias: QUOTAS_DAILY_LIMIT=2000 -> "2000/day"
    lim = os.getenv("QUOTAS_DAILY_LIMIT", "").strip()
    if lim:
        return lim if "/" in lim else f"{lim}/day"

    return default

@dataclass(frozen=True)
class Settings:
    APP_ENV: str = get_env("APP_ENV", "dev")
    LOG_LEVEL: str = get_env("LOG_LEVEL", "info")
    CORS_ORIGINS: str = get_env("CORS_ORIGINS", "")

    SUPABASE_URL: str = get_env("SUPABASE_URL", "")
    SUPABASE_SERVICE_ROLE_KEY: str = get_env("SUPABASE_SERVICE_ROLE_KEY", "")
    SUPABASE_JWT_AUD: str = get_env("SUPABASE_JWT_AUD", "authenticated")
    SUPABASE_JWT_ISSUER: str = get_env("SUPABASE_JWT_ISSUER", "")
    SUPABASE_JWKS_URL: str = get_env("SUPABASE_JWKS_URL", "")

    SUPABASE_DB_DSN: str = get_env("SUPABASE_DB_DSN", "")
    DATABASE_URL: str = get_env("DATABASE_URL", "")

    APIARTICLE_AUTH_TOKEN: str = get_env("APIARTICLE_AUTH_TOKEN", "")

    RATE_LIMIT_ENABLED: bool = get_env("RATE_LIMIT_ENABLED", "true").lower() == "true"
    RATE_LIMIT_REDIS_URL: str = get_env("RATE_LIMIT_REDIS_URL", "redis://redis:6379/0")
    RATE_LIMIT_IP: str = get_env("RATE_LIMIT_IP", "100/minute")
    RATE_LIMIT_USER: str = get_env("RATE_LIMIT_USER", "100/minute")
    RATE_LIMIT_FAIL_OPEN: bool = get_env("RATE_LIMIT_FAIL_OPEN", "true").lower() == "true"
    REDIS_URL: str = get_env("REDIS_URL", "redis://redis:6379/0")
    JOBS_REDIS_URL: str = get_env("JOBS_REDIS_URL", "")
    JOBS_QUEUE_KEY: str = get_env("JOBS_QUEUE_KEY", "jobs:queue")
    JOBS_STATUS_PREFIX: str = get_env("JOBS_STATUS_PREFIX", "jobs:status")
    JOBS_MAX_ATTEMPTS: int = get_env_int("JOBS_MAX_ATTEMPTS", 3)
    JOBS_STATUS_TTL_SECONDS: int = get_env_int("JOBS_STATUS_TTL_SECONDS", 86400)
    JOBS_PAYLOAD_MAX_BYTES: int = get_env_int("JOBS_PAYLOAD_MAX_BYTES", 20000)
    JOBS_WORKER_POLL_SECONDS: int = get_env_int("JOBS_WORKER_POLL_SECONDS", 5)

    PDF_MAX_BYTES: int = get_env_int("PDF_MAX_BYTES", 15000000)
    PDF_TIMEOUT_SECONDS: int = get_env_int("PDF_TIMEOUT_SECONDS", 30)
    CHUNK_SIZE: int = get_env_int("CHUNK_SIZE", 1000)
    CHUNK_OVERLAP: int = get_env_int("CHUNK_OVERLAP", 150)
    MAX_TEXT_BYTES: int = get_env_int("MAX_TEXT_BYTES", 2000000)
    MAX_CHUNKS: int = get_env_int("MAX_CHUNKS", 2000)
    EMBED_BATCH_SIZE: int = get_env_int("EMBED_BATCH_SIZE", 32)
    LLM_EMBED_DIM: int = get_env_int("LLM_EMBED_DIM", 1536)
    LLM_PROVIDER: str = get_env("LLM_PROVIDER", "mock")
    LLM_MODEL: str = get_env("LLM_MODEL", "gpt-4o-mini")
    LLM_EMBED_MODEL: str = get_env("LLM_EMBED_MODEL", "text-embedding-3-small")
    LLM_TIMEOUT_SECONDS: int = get_env_int("LLM_TIMEOUT_SECONDS", 30)
    OPENAI_API_BASE: str = get_env("OPENAI_API_BASE", "https://api.openai.com/v1")

    AUTOPROCESS_ENABLED: bool = get_env("AUTOPROCESS_ENABLED", "true").lower() == "true"
    AUTOPROCESS_SCAN_SECONDS: int = get_env_int("AUTOPROCESS_SCAN_SECONDS", 20)
    AUTOPROCESS_BATCH: int = get_env_int("AUTOPROCESS_BATCH", 5)

    RAG_ENABLED: bool = get_env("RAG_ENABLED", "true").lower() == "true"
    RAG_TOP_K: int = get_env_int("RAG_TOP_K", 6)
    RAG_TOP_K_MAX: int = get_env_int("RAG_TOP_K_MAX", 20)
    RAG_MAX_QUERY_CHARS: int = get_env_int("RAG_MAX_QUERY_CHARS", 4000)
    RAG_MAX_CONTEXT_CHARS: int = get_env_int("RAG_MAX_CONTEXT_CHARS", 6000)
    RAG_MIN_SCORE: float = get_env_float("RAG_MIN_SCORE", 0.0)
    RAG_DEBUG_SOURCES: bool = get_env("RAG_DEBUG_SOURCES", "false").lower() == "true"

    QUOTAS_ENABLED: bool = get_env("QUOTAS_ENABLED", "false").lower() == "true"
    QUOTAS_REDIS_URL: str = get_env("QUOTAS_REDIS_URL", "")
    QUOTAS_USER_DAILY: str = get_quota_user_daily("1000/day")
    QUOTAS_FAIL_OPEN: bool = get_env("QUOTAS_FAIL_OPEN", "true").lower() == "true"
    QUOTAS_PLAN_DEFAULT: str = get_env("QUOTAS_PLAN_DEFAULT", "free")
    QUOTAS_TODO_NOTE: str = get_env(
        "QUOTAS_TODO_NOTE",
        "Quota enforcement active when QUOTAS_ENABLED=true",
    )

    def __post_init__(self) -> None:
        issuer = self.SUPABASE_JWT_ISSUER
        if not issuer and self.SUPABASE_URL:
            issuer = self.SUPABASE_URL.rstrip("/") + "/auth/v1"

        jwks_url = self.SUPABASE_JWKS_URL
        if not jwks_url and issuer:
            jwks_url = issuer.rstrip("/") + "/.well-known/jwks.json"

        object.__setattr__(self, "SUPABASE_JWT_ISSUER", issuer)
        object.__setattr__(self, "SUPABASE_JWKS_URL", jwks_url)
        if not self.QUOTAS_REDIS_URL:
            object.__setattr__(self, "QUOTAS_REDIS_URL", self.RATE_LIMIT_REDIS_URL)
        if not self.JOBS_REDIS_URL:
            object.__setattr__(self, "JOBS_REDIS_URL", self.RATE_LIMIT_REDIS_URL)


settings = Settings()

APP_ENV = settings.APP_ENV
LOG_LEVEL = settings.LOG_LEVEL
CORS_ORIGINS = settings.CORS_ORIGINS
SUPABASE_URL = settings.SUPABASE_URL
SUPABASE_SERVICE_ROLE_KEY = settings.SUPABASE_SERVICE_ROLE_KEY
SUPABASE_JWT_AUD = settings.SUPABASE_JWT_AUD
SUPABASE_JWT_ISSUER = settings.SUPABASE_JWT_ISSUER
SUPABASE_JWKS_URL = settings.SUPABASE_JWKS_URL
SUPABASE_DB_DSN = settings.SUPABASE_DB_DSN
DATABASE_URL = settings.DATABASE_URL
APIARTICLE_AUTH_TOKEN = settings.APIARTICLE_AUTH_TOKEN
RATE_LIMIT_ENABLED = settings.RATE_LIMIT_ENABLED
RATE_LIMIT_REDIS_URL = settings.RATE_LIMIT_REDIS_URL
RATE_LIMIT_IP = settings.RATE_LIMIT_IP
RATE_LIMIT_USER = settings.RATE_LIMIT_USER
RATE_LIMIT_FAIL_OPEN = settings.RATE_LIMIT_FAIL_OPEN
REDIS_URL = settings.REDIS_URL
JOBS_REDIS_URL = settings.JOBS_REDIS_URL
JOBS_QUEUE_KEY = settings.JOBS_QUEUE_KEY
JOBS_STATUS_PREFIX = settings.JOBS_STATUS_PREFIX
JOBS_MAX_ATTEMPTS = settings.JOBS_MAX_ATTEMPTS
JOBS_STATUS_TTL_SECONDS = settings.JOBS_STATUS_TTL_SECONDS
JOBS_PAYLOAD_MAX_BYTES = settings.JOBS_PAYLOAD_MAX_BYTES
JOBS_WORKER_POLL_SECONDS = settings.JOBS_WORKER_POLL_SECONDS
PDF_MAX_BYTES = settings.PDF_MAX_BYTES
PDF_TIMEOUT_SECONDS = settings.PDF_TIMEOUT_SECONDS
CHUNK_SIZE = settings.CHUNK_SIZE
CHUNK_OVERLAP = settings.CHUNK_OVERLAP
MAX_TEXT_BYTES = settings.MAX_TEXT_BYTES
MAX_CHUNKS = settings.MAX_CHUNKS
EMBED_BATCH_SIZE = settings.EMBED_BATCH_SIZE
LLM_EMBED_DIM = settings.LLM_EMBED_DIM
LLM_PROVIDER = settings.LLM_PROVIDER
LLM_MODEL = settings.LLM_MODEL
LLM_EMBED_MODEL = settings.LLM_EMBED_MODEL
LLM_TIMEOUT_SECONDS = settings.LLM_TIMEOUT_SECONDS
OPENAI_API_BASE = settings.OPENAI_API_BASE
AUTOPROCESS_ENABLED = settings.AUTOPROCESS_ENABLED
AUTOPROCESS_SCAN_SECONDS = settings.AUTOPROCESS_SCAN_SECONDS
AUTOPROCESS_BATCH = settings.AUTOPROCESS_BATCH
RAG_ENABLED = settings.RAG_ENABLED
RAG_TOP_K = settings.RAG_TOP_K
RAG_TOP_K_MAX = settings.RAG_TOP_K_MAX
RAG_MAX_QUERY_CHARS = settings.RAG_MAX_QUERY_CHARS
RAG_MAX_CONTEXT_CHARS = settings.RAG_MAX_CONTEXT_CHARS
RAG_MIN_SCORE = settings.RAG_MIN_SCORE
RAG_DEBUG_SOURCES = settings.RAG_DEBUG_SOURCES
QUOTAS_ENABLED = settings.QUOTAS_ENABLED
QUOTAS_REDIS_URL = settings.QUOTAS_REDIS_URL
QUOTAS_USER_DAILY = settings.QUOTAS_USER_DAILY
QUOTAS_FAIL_OPEN = settings.QUOTAS_FAIL_OPEN
QUOTAS_PLAN_DEFAULT = settings.QUOTAS_PLAN_DEFAULT
QUOTAS_TODO_NOTE = settings.QUOTAS_TODO_NOTE
