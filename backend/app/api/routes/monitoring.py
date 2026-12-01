from fastapi import APIRouter, Query

from backend.app.monitoring.system_metrics import get_system_metrics
from backend.app.monitoring.metrics_store import (
    get_recent_metrics,
    get_metrics_summary
)
from backend.app.monitoring.anomaly_detector import detect_anomalies


router = APIRouter(
    prefix="/api/v1/monitoring",
    tags=["Monitoring"]
)


@router.get("/system")
def get_system_status():
    return get_system_metrics()


@router.get("/history")
def get_metrics_history(limit: int = Query(default=50, ge=1, le=500)):
    records = get_recent_metrics(limit)

    return {
        "record_count": len(records),
        "records": records
    }


@router.get("/summary")
def get_monitoring_summary():
    return get_metrics_summary()


@router.get("/anomalies")
def get_monitoring_anomalies():
    records = get_recent_metrics(limit=31)
    return detect_anomalies(records)
