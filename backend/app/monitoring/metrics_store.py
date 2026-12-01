import sqlite3
from pathlib import Path


DATABASE_PATH = Path(__file__).resolve().parents[3] / "ops_pilot.db"


def initialize_database():
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS system_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                cpu_usage REAL NOT NULL,
                memory_usage REAL NOT NULL,
                disk_usage REAL NOT NULL
            )
        """)


def save_metrics(metrics):
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute("""
            INSERT INTO system_metrics (
                timestamp,
                cpu_usage,
                memory_usage,
                disk_usage
            )
            VALUES (?, ?, ?, ?)
        """, (
            metrics["timestamp"],
            metrics["cpu"]["usage_percent"],
            metrics["memory"]["usage_percent"],
            metrics["disk"]["usage_percent"]
        ))


def get_recent_metrics(limit=50):
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.row_factory = sqlite3.Row

        rows = connection.execute("""
            SELECT timestamp, cpu_usage, memory_usage, disk_usage
            FROM system_metrics
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

    return [dict(row) for row in reversed(rows)]


def get_metrics_summary():
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.row_factory = sqlite3.Row

        row = connection.execute("""
            SELECT
                COUNT(*) AS record_count,
                MIN(timestamp) AS first_record,
                MAX(timestamp) AS latest_record,

                ROUND(AVG(cpu_usage), 2) AS avg_cpu,
                ROUND(MAX(cpu_usage), 2) AS max_cpu,
                ROUND(MIN(cpu_usage), 2) AS min_cpu,

                ROUND(AVG(memory_usage), 2) AS avg_memory,
                ROUND(MAX(memory_usage), 2) AS max_memory,
                ROUND(MIN(memory_usage), 2) AS min_memory,

                ROUND(AVG(disk_usage), 2) AS avg_disk,
                ROUND(MAX(disk_usage), 2) AS max_disk,
                ROUND(MIN(disk_usage), 2) AS min_disk

            FROM system_metrics
        """).fetchone()

    if row["record_count"] == 0:
        return {
            "record_count": 0,
            "message": "No historical metrics available yet."
        }

    return {
        "record_count": row["record_count"],
        "first_record": row["first_record"],
        "latest_record": row["latest_record"],
        "cpu": {
            "average_percent": row["avg_cpu"],
            "maximum_percent": row["max_cpu"],
            "minimum_percent": row["min_cpu"]
        },
        "memory": {
            "average_percent": row["avg_memory"],
            "maximum_percent": row["max_memory"],
            "minimum_percent": row["min_memory"]
        },
        "disk": {
            "average_percent": row["avg_disk"],
            "maximum_percent": row["max_disk"],
            "minimum_percent": row["min_disk"]
        }
    }
