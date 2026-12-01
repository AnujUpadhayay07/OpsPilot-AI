import json
import sqlite3
import uuid

from datetime import datetime, timezone
from pathlib import Path


DATABASE_PATH = Path(__file__).resolve().parents[3] / "ops_pilot.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_incident_table():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                id TEXT PRIMARY KEY,
                fingerprint TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                severity TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                source TEXT NOT NULL,
                evidence TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                resolved_at TEXT
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_incidents_created_at
            ON incidents(created_at)
        """)


def create_incident(
    fingerprint,
    title,
    description,
    severity,
    source,
    evidence
):
    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        existing = connection.execute("""
            SELECT *
            FROM incidents
            WHERE fingerprint = ?
              AND status != 'resolved'
            ORDER BY created_at DESC
            LIMIT 1
        """, (fingerprint,)).fetchone()

        if existing:
            result = dict(existing)
            result["evidence"] = json.loads(result["evidence"] or "[]")
            result["duplicate"] = True
            return result

        incident_id = str(uuid.uuid4())

        connection.execute("""
            INSERT INTO incidents (
                id, fingerprint, title, description,
                severity, status, source, evidence,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, 'open', ?, ?, ?, ?)
        """, (
            incident_id,
            fingerprint,
            title,
            description,
            severity,
            source,
            json.dumps(evidence),
            now,
            now
        ))

        connection.execute("""
            INSERT INTO incident_events (
                incident_id,
                event_type,
                description,
                details,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            incident_id,
            "incident_created",
            "Incident created",
            json.dumps({
                "severity": severity,
                "source": source
            }),
            now
        ))

        return {
            "id": incident_id,
            "fingerprint": fingerprint,
            "title": title,
            "description": description,
            "severity": severity,
            "status": "open",
            "source": source,
            "evidence": evidence,
            "created_at": now,
            "updated_at": now,
            "resolved_at": None,
            "duplicate": False
        }

def get_incident(incident_id):
    with get_connection() as connection:
        row = connection.execute("""
            SELECT * FROM incidents WHERE id = ?
        """, (incident_id,)).fetchone()

    if row is None:
        return None

    incident = dict(row)
    incident["evidence"] = json.loads(incident["evidence"] or "[]")

    return incident


def get_incidents(limit=50, status=None):
    with get_connection() as connection:
        if status:
            rows = connection.execute("""
                SELECT * FROM incidents
                WHERE status = ?
                ORDER BY created_at DESC
                LIMIT ?
            """, (status, limit)).fetchall()
        else:
            rows = connection.execute("""
                SELECT * FROM incidents
                ORDER BY created_at DESC
                LIMIT ?
            """, (limit,)).fetchall()

    incidents = []

    for row in rows:
        incident = dict(row)
        incident["evidence"] = json.loads(incident["evidence"] or "[]")
        incidents.append(incident)

    return incidents


def update_incident_status(incident_id, status):
    allowed_transitions = {
        "open": ["investigating", "resolved"],
        "investigating": ["open", "resolved"],
        "resolved": ["open"]
    }

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        existing = connection.execute("""
            SELECT status
            FROM incidents
            WHERE id = ?
        """, (incident_id,)).fetchone()

        if existing is None:
            return None

        previous_status = existing["status"]

        if previous_status == status:
            return get_incident(incident_id)

        if status not in allowed_transitions.get(previous_status, []):
            raise ValueError(
                f"Invalid status transition: {previous_status} -> {status}"
            )

        connection.execute("""
            UPDATE incidents
            SET status = ?,
                updated_at = ?,
                resolved_at = ?
            WHERE id = ?
        """, (
            status,
            now,
            now if status == "resolved" else None,
            incident_id
        ))

        connection.execute("""
            INSERT INTO incident_events (
                incident_id,
                event_type,
                description,
                details,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            incident_id,
            "status_changed",
            "Incident status changed",
            json.dumps({
                "previous_status": previous_status,
                "new_status": status
            }),
            now
        ))

    return get_incident(incident_id)

def create_or_update_rca_incident(
    fingerprint,
    title,
    description,
    severity,
    evidence
):
    now = datetime.now(timezone.utc).isoformat()

    severity_rank = {
        "warning": 1,
        "high": 2,
        "critical": 3
    }

    with get_connection() as connection:
        existing = connection.execute("""
            SELECT *
            FROM incidents
            WHERE fingerprint = ?
              AND status != 'resolved'
            ORDER BY created_at DESC
            LIMIT 1
        """, (fingerprint,)).fetchone()

        if existing:
            incident = dict(existing)
            stored_evidence = json.loads(
                incident["evidence"] or "[]"
            )

            evidence_key = (
                evidence.get("category"),
                tuple(evidence.get("evidence", {}).get("log_ids", []))
            )

            already_exists = any(
                (
                    item.get("category"),
                    tuple(item.get("evidence", {}).get("log_ids", []))
                ) == evidence_key
                for item in stored_evidence
                if isinstance(item, dict)
            )

            current_severity = incident["severity"]

            severity_changed = (
                severity_rank.get(severity, 0)
                > severity_rank.get(current_severity, 0)
            )

            evidence_changed = not already_exists

            if not evidence_changed and not severity_changed:
                incident["evidence"] = stored_evidence
                incident["duplicate"] = True
                incident["updated"] = False
                return incident

            if evidence_changed:
                stored_evidence.append(evidence)

                connection.execute("""
                    INSERT INTO incident_events (
                        incident_id,
                        event_type,
                        description,
                        details,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    incident["id"],
                    "rca_evidence_added",
                    "New RCA evidence added",
                    json.dumps({
                        "category": evidence.get("category"),
                        "log_ids": evidence.get("evidence", {}).get("log_ids", [])
                    }),
                    now
                ))

            if severity_changed:
                previous_severity = current_severity
                current_severity = severity

                connection.execute("""
                    INSERT INTO incident_events (
                        incident_id,
                        event_type,
                        description,
                        details,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    incident["id"],
                    "severity_escalated",
                    "Incident severity escalated",
                    json.dumps({
                        "previous_severity": previous_severity,
                        "new_severity": current_severity
                    }),
                    now
                ))

            connection.execute("""
                UPDATE incidents
                SET evidence = ?,
                    severity = ?,
                    description = ?,
                    updated_at = ?
                WHERE id = ?
            """, (
                json.dumps(stored_evidence),
                current_severity,
                description,
                now,
                incident["id"]
            ))

            return {
                **incident,
                "evidence": stored_evidence,
                "severity": current_severity,
                "description": description,
                "updated_at": now,
                "duplicate": True,
                "updated": True
            }

        incident_id = str(uuid.uuid4())

        connection.execute("""
            INSERT INTO incidents (
                id, fingerprint, title, description,
                severity, status, source, evidence,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, 'open', ?, ?, ?, ?)
        """, (
            incident_id,
            fingerprint,
            title,
            description,
            severity,
            "application_logs",
            json.dumps([evidence]),
            now,
            now
        ))

        connection.execute("""
            INSERT INTO incident_events (
                incident_id,
                event_type,
                description,
                details,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            incident_id,
            "incident_created",
            "RCA incident created",
            json.dumps({
                "severity": severity,
                "source": "application_logs",
                "category": evidence.get("category")
            }),
            now
        ))

        return {
            "id": incident_id,
            "fingerprint": fingerprint,
            "title": title,
            "description": description,
            "severity": severity,
            "status": "open",
            "source": "application_logs",
            "evidence": [evidence],
            "created_at": now,
            "updated_at": now,
            "resolved_at": None,
            "duplicate": False,
            "updated": False
        }

def initialize_incident_events_table():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS incident_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                description TEXT NOT NULL,
                details TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (incident_id)
                    REFERENCES incidents(id)
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_incident_events_timeline
            ON incident_events(incident_id, created_at)
        """)


def add_incident_event(
    incident_id,
    event_type,
    description,
    details=None
):
    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        connection.execute("""
            INSERT INTO incident_events (
                incident_id,
                event_type,
                description,
                details,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            incident_id,
            event_type,
            description,
            json.dumps(details or {}),
            now
        ))

    return {
        "incident_id": incident_id,
        "event_type": event_type,
        "description": description,
        "details": details or {},
        "created_at": now
    }


def get_incident_events(incident_id):
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT *
            FROM incident_events
            WHERE incident_id = ?
            ORDER BY created_at ASC, id ASC
        """, (incident_id,)).fetchall()

    events = []

    for row in rows:
        event = dict(row)
        event["details"] = json.loads(event["details"] or "{}")
        events.append(event)

    return events

