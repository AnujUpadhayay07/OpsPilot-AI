from typing import Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from backend.app.monitoring.log_store import save_log, get_logs
from backend.app.monitoring.log_analyzer import analyze_log_patterns


router = APIRouter(
    prefix="/api/v1/logs",
    tags=["Logs"]
)


class LogEntry(BaseModel):
    service: str = Field(min_length=1, max_length=100)
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    message: str = Field(min_length=1, max_length=5000)
    metadata: dict = Field(default_factory=dict)


@router.post("/")
def ingest_log(log: LogEntry):
    log_id = save_log(
        service=log.service,
        level=log.level,
        message=log.message,
        metadata=log.metadata
    )

    return {
        "message": "Log stored successfully",
        "log_id": log_id
    }


@router.get("/")
def list_logs(
    limit: int = Query(default=100, ge=1, le=500),
    service: str | None = None,
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] | None = None
):
    logs = get_logs(
        limit=limit,
        service=service,
        level=level
    )

    return {
        "count": len(logs),
        "logs": logs
    }


@router.get("/errors")
def get_error_logs(
    limit: int = Query(default=100, ge=1, le=500)
):
    error_logs = get_logs(limit=limit, level="ERROR")
    critical_logs = get_logs(limit=limit, level="CRITICAL")

    combined = sorted(
        error_logs + critical_logs,
        key=lambda item: item["id"],
        reverse=True
    )[:limit]

    return {
        "count": len(combined),
        "logs": combined
    }


@router.get("/patterns")
def get_log_patterns(
    limit: int = Query(default=500, ge=1, le=500),
    minimum_occurrences: int = Query(default=2, ge=2, le=100)
):
    return analyze_log_patterns(
        limit=limit,
        minimum_occurrences=minimum_occurrences
    )
