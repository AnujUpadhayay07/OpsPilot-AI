from backend.app.monitoring.log_analyzer import analyze_log_patterns


def analyze_root_cause(service):
    analysis = analyze_log_patterns(
        limit=500,
        minimum_occurrences=2,
        service=service
    )

    hypotheses = []

    for pattern in analysis["patterns"]:
        message = pattern["pattern"]
        evidence = {
            "service": pattern["service"],
            "level": pattern["level"],
            "occurrences": pattern["occurrences"],
            "first_seen": pattern["first_seen"],
            "last_seen": pattern["last_seen"],
            "example_message": pattern["example_message"],
            "log_ids": pattern["log_ids"]
        }

        if "database connection timeout" in message:
            hypotheses.append({
                "category": "database_connectivity",
                "hypothesis": (
                    "The service may be experiencing database "
                    "connection timeouts."
                ),
                "evidence": evidence,
                "recommended_checks": [
                    "Check whether the database server is reachable.",
                    "Inspect database connection pool usage.",
                    "Review database connection timeout settings.",
                    "Check database server load and active connections."
                ]
            })

        elif "connection refused" in message:
            hypotheses.append({
                "category": "dependency_unavailable",
                "hypothesis": (
                    "A required service or dependency may be unavailable "
                    "or refusing connections."
                ),
                "evidence": evidence,
                "recommended_checks": [
                    "Verify that the dependent service is running.",
                    "Check the configured host and port.",
                    "Inspect network connectivity and firewall rules."
                ]
            })

        elif "deadlock" in message:
            hypotheses.append({
                "category": "database_contention",
                "hypothesis": (
                    "Database transactions may be competing for "
                    "resources and causing deadlocks."
                ),
                "evidence": evidence,
                "recommended_checks": [
                    "Inspect database deadlock logs.",
                    "Review transaction duration and lock ordering.",
                    "Check concurrent database operations."
                ]
            })

        elif "timeout" in message:
            hypotheses.append({
                "category": "operation_timeout",
                "hypothesis": (
                    "The service may be experiencing slow or "
                    "unresponsive operations."
                ),
                "evidence": evidence,
                "recommended_checks": [
                    "Inspect the affected operation's execution time.",
                    "Check dependent service response times.",
                    "Review timeout and retry configuration."
                ]
            })

        elif pattern["level"] in ("ERROR", "CRITICAL"):
            hypotheses.append({
                "category": "application_error",
                "hypothesis": (
                    "Repeated application errors require investigation."
                ),
                "evidence": evidence,
                "recommended_checks": [
                    "Inspect the application stack trace.",
                    "Review recent code and configuration changes.",
                    "Check the affected endpoint and dependencies."
                ]
            })

    return {
        "service": service,
        "analysis_status": (
            "completed" if analysis["logs_analyzed"] > 0
            else "no_logs"
        ),
        "logs_analyzed": analysis["logs_analyzed"],
        "patterns_found": analysis["pattern_count"],
        "hypothesis_count": len(hypotheses),
        "hypotheses": hypotheses,
        "limitations": [
            "These are rule-based hypotheses, not confirmed root causes.",
            "Only repeated log patterns are considered.",
            "Service-specific metrics and deployment history "
            "are not yet connected."
        ]
    }
