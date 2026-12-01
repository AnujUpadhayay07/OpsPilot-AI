import re
from collections import defaultdict

from backend.app.monitoring.log_store import get_logs


def normalize_message(message):
    message = message.lower()

    # Replace UUIDs with a common placeholder.
    message = re.sub(
        r"\b[0-9a-f]{8}-[0-9a-f-]{27,}\b",
        "<id>",
        message
    )

    # Replace IP addresses.
    message = re.sub(
        r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
        "<ip>",
        message
    )

    # Replace standalone numbers.
    message = re.sub(r"\b\d+\b", "<number>", message)

    # Normalize extra whitespace.
    return " ".join(message.split())


def analyze_log_patterns(limit=500, minimum_occurrences=2, service=None):
    logs = get_logs(limit=limit, service=service)

    grouped_logs = defaultdict(list)

    for log in logs:
        normalized = normalize_message(log["message"])

        key = (
            log["service"],
            log["level"],
            normalized
        )

        grouped_logs[key].append(log)

    patterns = []

    for (service, level, normalized), matching_logs in grouped_logs.items():
        if len(matching_logs) < minimum_occurrences:
            continue

        latest_log = matching_logs[0]

        patterns.append({
            "service": service,
            "level": level,
            "pattern": normalized,
            "occurrences": len(matching_logs),
            "first_seen": matching_logs[-1]["timestamp"],
            "last_seen": latest_log["timestamp"],
            "example_message": latest_log["message"],
            "log_ids": [log["id"] for log in matching_logs]
        })

    patterns.sort(
        key=lambda item: item["occurrences"],
        reverse=True
    )

    return {
        "logs_analyzed": len(logs),
        "minimum_occurrences": minimum_occurrences,
        "pattern_count": len(patterns),
        "patterns": patterns
    }

