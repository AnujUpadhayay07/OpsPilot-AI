from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from backend.app.monitoring.incident_store import (
    get_incident,
    get_incidents,
    get_incident_events,
    add_incident_event,
    update_incident_status
)
from backend.app.monitoring.incident_manager import evaluate_system


router = APIRouter(
    prefix="/api/v1/incidents",
    tags=["Incidents"]
)


class IncidentStatusUpdate(BaseModel):
    status: Literal["open", "investigating", "resolved"]


class IncidentNoteCreate(BaseModel):
    note: str = Field(min_length=1, max_length=2000)


@router.post("/evaluate")
def evaluate_incidents():
    return evaluate_system()


@router.get("/")
def list_incidents(
    limit: int = Query(default=50, ge=1, le=200),
    status: Literal["open", "investigating", "resolved"] | None = None
):
    incidents = get_incidents(limit=limit, status=status)

    return {
        "count": len(incidents),
        "incidents": incidents
    }


@router.post("/{incident_id}/notes")
def add_incident_note(
    incident_id: str,
    payload: IncidentNoteCreate
):
    incident = get_incident(incident_id)

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    note = payload.note.strip()

    if not note:
        raise HTTPException(
            status_code=422,
            detail="Note cannot be empty"
        )

    event = add_incident_event(
        incident_id=incident_id,
        event_type="note_added",
        description="Investigation note added",
        details={"note": note}
    )

    return {
        "message": "Incident note added successfully",
        "event": event
    }


@router.get("/{incident_id}/timeline")
def incident_timeline(incident_id: str):
    incident = get_incident(incident_id)

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    events = get_incident_events(incident_id)

    return {
        "incident_id": incident_id,
        "count": len(events),
        "events": events
    }


@router.get("/{incident_id}")
def incident_details(incident_id: str):
    incident = get_incident(incident_id)

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    return incident


@router.patch("/{incident_id}/status")
def change_incident_status(
    incident_id: str,
    payload: IncidentStatusUpdate
):
    try:
        incident = update_incident_status(
            incident_id,
            payload.status
        )
    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    return {
        "message": "Incident status updated successfully",
        "incident": incident
    }

