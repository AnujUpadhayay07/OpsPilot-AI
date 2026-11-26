from fastapi import FastAPI

from backend.app.api.routes.health import router as health_router
from backend.app.core.config import settings


app = FastAPI(
    title=settings.APP_NAME,
    description="Agentic AI-powered DevOps and SRE Intelligence Platform",
    version=settings.APP_VERSION,
    debug=settings.DEBUG
)

app.include_router(health_router)