import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import CORS_ORIGINS, LOG_LEVEL
from app.core.logging import configure_logging
from app.core.middleware.audit import AuditMiddleware
from app.core.middleware.rate_limit_ip import RateLimitIPMiddleware

@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging(LOG_LEVEL)
    yield


app = FastAPI(title="Article SaaS API", lifespan=lifespan)


cors_regex = os.getenv("CORS_ORIGIN_REGEX", "").strip()

origins = []
if CORS_ORIGINS:
    origins = [origin.strip() for origin in CORS_ORIGINS.split(",") if origin.strip()]

if origins or cors_regex:
    kwargs = dict(
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    if origins:
        kwargs["allow_origins"] = origins
    else:
        kwargs["allow_origins"] = []
    if cors_regex:
        kwargs["allow_origin_regex"] = cors_regex

    app.add_middleware(CORSMiddleware, **kwargs)

app.add_middleware(RateLimitIPMiddleware)
app.add_middleware(AuditMiddleware)

app.include_router(api_router)
