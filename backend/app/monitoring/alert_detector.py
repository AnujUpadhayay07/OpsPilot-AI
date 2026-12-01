def detect_alerts(metrics):
    alerts = []

    cpu_usage = metrics["cpu"]["usage_percent"]
    memory_usage = metrics["memory"]["usage_percent"]
    disk_usage = metrics["disk"]["usage_percent"]

    if cpu_usage > 80:
        alerts.append({
            "type": "CPU",
            "severity": "warning",
            "message": f"High CPU usage detected: {cpu_usage}%"
        })

    if memory_usage > 85:
        alerts.append({
            "type": "MEMORY",
            "severity": "warning",
            "message": f"High memory usage detected: {memory_usage}%"
        })

    if disk_usage > 90:
        alerts.append({
            "type": "DISK",
            "severity": "critical",
            "message": f"Disk space is running low: {disk_usage}% used"
        })

    return {
        "alert_count": len(alerts),
        "alerts": alerts
    }
