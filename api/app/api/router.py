from fastapi import APIRouter

from app.api.routes import health, ping
from app.api.v1 import auth_routes, conversations, documents, embeddings, folders, jobs, messages

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(ping.router, prefix="/internal")
api_router.include_router(auth_routes.router, prefix="/v1")
api_router.include_router(folders.router, prefix="/v1")
api_router.include_router(documents.router, prefix="/v1")
api_router.include_router(conversations.router, prefix="/v1")
api_router.include_router(messages.router, prefix="/v1")
api_router.include_router(jobs.router, prefix="/v1")
api_router.include_router(embeddings.router, prefix="/v1")
