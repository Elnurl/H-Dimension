"""SQLite schema for telemetry, anomalies, and alert incidents."""

from __future__ import annotations

import sqlite3
from pathlib import Path


def initialize_telemetry_database(db_path: str | Path) -> None:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    cursor = conn.cursor()
    cursor.executescript(
        """
        CREATE TABLE IF NOT EXISTS telemetry_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME,
            source TEXT,
            sensor TEXT,
            value REAL,
            metadata TEXT
        );
        CREATE TABLE IF NOT EXISTS anomalies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME,
            detection_time DATETIME,
            source TEXT,
            sensor TEXT,
            value REAL,
            anomaly_type TEXT,
            detection_method TEXT,
            severity INTEGER,
            anomaly_score REAL,
            description TEXT
        );
        CREATE TABLE IF NOT EXISTS model_evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME,
            model_type TEXT,
            model_name TEXT,
            parameters TEXT,
            metrics TEXT,
            training_time REAL
        );
        CREATE TABLE IF NOT EXISTS alert_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME,
            anomaly_id INTEGER,
            alert_type TEXT,
            recipients TEXT,
            status TEXT,
            FOREIGN KEY (anomaly_id) REFERENCES anomalies(id)
        );
        CREATE TABLE IF NOT EXISTS data_sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            type TEXT,
            connection_string TEXT,
            polling_interval INTEGER,
            is_active BOOLEAN,
            last_poll DATETIME,
            config TEXT
        );
        CREATE TABLE IF NOT EXISTS alert_incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fingerprint TEXT,
            status TEXT,
            severity TEXT,
            message TEXT,
            model_name TEXT,
            first_seen DATETIME,
            last_seen DATETIME,
            occurrence_count INTEGER DEFAULT 1,
            acknowledged_by TEXT,
            acknowledged_at DATETIME,
            escalated INTEGER DEFAULT 0,
            next_escalation_at DATETIME,
            last_payload TEXT
        );
        CREATE TABLE IF NOT EXISTS alert_lifecycle_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_id INTEGER,
            event_time DATETIME,
            event_type TEXT,
            severity TEXT,
            channel TEXT,
            status TEXT,
            details TEXT,
            FOREIGN KEY (incident_id) REFERENCES alert_incidents(id)
        );
        """
    )
    conn.commit()
    conn.close()
