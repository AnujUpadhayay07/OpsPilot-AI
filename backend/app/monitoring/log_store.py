import json
import sqlite3

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


DATABASE_PATH = Path(__file__).resolve().parents[3] / "ops_pilot.db"


@contextmanager
def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_log_table():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS application_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                service TEXT NOT NULL,
                level TEXT NOT NULL,
                message TEXT NOT NULL,
                metadata TEXT
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_logs_timestamp
            ON application_logs(timestamp)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_logs_service_level
            ON application_logs(service, level)
        """)


def save_log(service, level, message, timestamp=None, metadata=None):
    log_timestamp = timestamp or datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        cursor = connection.execute("""
            INSERT INTO application_logs (
                timestamp, service, level, message, metadata
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            log_timestamp,
            service,
            level.upper(),
            message,
            json.dumps(metadata or {})
        ))

        return cursor.lastrowid


def get_logs(limit=100, service=None, level=None):
    query = """
        SELECT id, timestamp, service, level, message, metadata
        FROM application_logs
        WHERE 1 = 1
    """

    parameters = []

    if service:
        query += " AND service = ?"
        parameters.append(service)

    if level:
        query += " AND level = ?"
        parameters.append(level.upper())

    query += " ORDER BY id DESC LIMIT ?"
    parameters.append(limit)

    with get_connection() as connection:
        rows = connection.execute(
            query,
            parameters
        ).fetchall()

    logs = []

    for row in rows:
        log = dict(row)
        log["metadata"] = json.loads(log["metadata"] or "{}")
        logs.append(log)

    return logs
