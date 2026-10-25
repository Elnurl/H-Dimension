import sqlite3

from app.storage.telemetry_db import initialize_telemetry_database


def test_initialize_telemetry_database_creates_tables(tmp_path):
    db_path = tmp_path / "telemetry.db"
    initialize_telemetry_database(db_path)
    conn = sqlite3.connect(str(db_path))
    names = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    conn.close()
    assert {"telemetry_data", "anomalies", "alert_incidents", "alert_lifecycle_events"} <= names
