from backend.app.monitoring.system_metrics import get_system_metrics
from backend.app.monitoring.alert_detector import detect_alerts
from backend.app.monitoring.metrics_store import get_recent_metrics
from backend.app.monitoring.anomaly_detector import detect_anomalies
from backend.app.monitoring.incident_store import create_incident


SEVERITY_RANK = {
    "warning": 1,
    "critical": 2
}


def evaluate_system():
    metrics = get_system_metrics()
    alert_result = detect_alerts(metrics)

    history = get_recent_metrics(limit=31)
    anomaly_result = detect_anomalies(history)

    findings = {}

    for alert in alert_result["alerts"]:
        metric = alert["type"].lower()

        findings.setdefault(metric, []).append({
            "source": "threshold_alert",
            "severity": alert["severity"],
            "message": alert["message"],
            "evidence": alert
        })

    for anomaly in anomaly_result.get("anomalies", []):
        metric = anomaly["metric"]

        findings.setdefault(metric, []).append({
            "source": "statistical_anomaly",
            "severity": anomaly["severity"],
            "message": anomaly["message"],
            "evidence": anomaly
        })

    incidents = []

    for metric, metric_findings in findings.items():
        severity = max(
            (item["severity"] for item in metric_findings),
            key=lambda value: SEVERITY_RANK.get(value, 0)
        )

        messages = [
            item["message"] for item in metric_findings
        ]

        incident = create_incident(
            fingerprint=f"system_metric:{metric}",
            title=f"System {metric.upper()} issue detected",
            description=" ".join(messages),
            severity=severity,
            source="monitoring",
            evidence=[
                {
                    "timestamp": metrics["timestamp"],
                    "current_metrics": metrics,
                    "findings": metric_findings
                }
            ]
        )

        incidents.append(incident)

    return {
        "evaluation_status": "completed",
        "current_metrics": metrics,
        "threshold_alert_count": alert_result["alert_count"],
        "anomaly_status": anomaly_result["status"],
        "anomaly_count": anomaly_result["anomaly_count"],
        "incident_count": len(incidents),
        "incidents": incidents
    }
