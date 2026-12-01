from statistics import mean, stdev


METRICS = {
    "cpu": "cpu_usage",
    "memory": "memory_usage",
    "disk": "disk_usage"
}


def detect_anomalies(records, threshold=2.5, minimum_history=10):
    if len(records) < minimum_history + 1:
        return {
            "status": "insufficient_data",
            "message": f"At least {minimum_history + 1} records are required.",
            "anomaly_count": 0,
            "anomalies": []
        }

    latest = records[-1]
    history = records[:-1][-30:]

    anomalies = []

    for metric_name, field in METRICS.items():
        historical_values = [
            record[field] for record in history
        ]

        average = mean(historical_values)
        deviation = stdev(historical_values)
        current_value = latest[field]

        # A constant baseline cannot produce a meaningful Z-score.
        if deviation == 0:
            continue

        z_score = (current_value - average) / deviation

        if abs(z_score) >= threshold:
            anomalies.append({
                "metric": metric_name,
                "current_value": current_value,
                "historical_average": round(average, 2),
                "z_score": round(z_score, 2),
                "direction": "above" if z_score > 0 else "below",
                "severity": "high" if abs(z_score) >= 3.5 else "warning",
                "message": (
                    f"Unusual {metric_name} usage detected. "
                    f"Current value: {current_value}%, "
                    f"historical average: {round(average, 2)}%."
                )
            })

    return {
        "status": "completed",
        "records_analyzed": len(history),
        "latest_timestamp": latest["timestamp"],
        "threshold": threshold,
        "anomaly_count": len(anomalies),
        "anomalies": anomalies
    }
