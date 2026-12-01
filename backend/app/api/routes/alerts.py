from fastapi import APIRouter

from backend.app.monitoring.system_metrics import get_system_metrics
from backend.app.monitoring.alert_detector import detect_alerts


router = APIRouter(
    prefix="/api/v1/alerts",
    tags=["Alerts"]
)


@router.get("/")
def get_active_alerts():
    metrics = get_system_metrics()
    return detect_alerts(metrics)
