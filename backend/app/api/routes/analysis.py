from datetime import datetime, timezone

from fastapi import APIRouter, Query

from backend.app.monitoring.root_cause_analyzer import analyze_root_cause
from backend.app.monitoring.incident_store import (
    create_or_update_rca_incident
)


router = APIRouter(
    prefix="/api/v1/analysis",
    tags=["Root Cause Analysis"]
)


@router.get("/root-cause")
def get_root_cause_analysis(
    service: str = Query(min_length=1, max_length=100)
):
    return analyze_root_cause(service)


@router.post("/root-cause/incidents")
def create_incidents_from_root_cause(
    service: str = Query(min_length=1, max_length=100)
):
    analysis = analyze_root_cause(service)

    severity_map = {
        "WARNING": "warning",
        "ERROR": "high",
        "CRITICAL": "critical"
    }

    incidents = []

    for finding in analysis["hypotheses"]:
        evidence_data = finding["evidence"]

        log_level = evidence_data.get("level", "WARNING").upper()
        severity = severity_map.get(log_level, "warning")

        pattern = evidence_data.get(
            "example_message", ""
        ).strip().lower()

        fingerprint = (
            f"application_rca:{service}:"
            f"{finding['category']}:{pattern}"
        )

        rca_evidence = {
            "type": "root_cause_analysis",
            "category": finding["category"],
            "hypothesis": finding["hypothesis"],
            "evidence": evidence_data,
            "recommended_checks": finding["recommended_checks"],
            "analyzed_at": datetime.now(timezone.utc).isoformat()
        }

        incident = create_or_update_rca_incident(
            fingerprint=fingerprint,
            title=(
                f"Application issue: "
                f"{finding['category'].replace('_', ' ').title()} "
                f"in {service}"
            ),
            description=finding["hypothesis"],
            severity=severity,
            evidence=rca_evidence
        )

        incidents.append(incident)

    created_count = sum(
        1 for incident in incidents
        if not incident["duplicate"]
    )

    updated_count = sum(1 for incident in incidents if incident.get("updated", False))

    return {
        "service": service,
        "analysis_status": analysis["analysis_status"],
        "hypothesis_count": analysis["hypothesis_count"],
        "incident_count": len(incidents),
        "created_count": created_count,
        "updated_count": updated_count,
        "incidents": incidents,
        "limitations": analysis["limitations"]
    }

