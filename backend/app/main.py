import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.monitoring import router as monitoring_router
from backend.app.api.routes.alerts import router as alerts_router
from backend.app.api.routes.incidents import router as incidents_router
from backend.app.api.routes.logs import router as logs_router
from backend.app.api.routes.analysis import router as analysis_router

from backend.app.core.config import settings
from backend.app.monitoring.metrics_store import initialize_database
from backend.app.monitoring.incident_store import initialize_incident_table
from backend.app.monitoring.incident_store import initialize_incident_events_table
from backend.app.monitoring.collector import collect_metrics_periodically
from backend.app.monitoring.log_store import initialize_log_table


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    initialize_incident_table()
    initialize_incident_events_table()
    initialize_log_table()

    collector_task = asyncio.create_task(
        collect_metrics_periodically(interval_seconds=30)
    )

    try:
        yield
    finally:
        collector_task.cancel()

        with suppress(asyncio.CancelledError):
            await collector_task


app = FastAPI(
    title=settings.APP_NAME,
    description="Agentic AI-powered DevOps and SRE Intelligence Platform",
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan
)

app.include_router(health_router)
app.include_router(monitoring_router)
app.include_router(alerts_router)
app.include_router(incidents_router)
app.include_router(logs_router)
app.include_router(analysis_router)
