
import sqlite3
from datetime import datetime, timezone

DATABASE = "evidence.db"


def get_connection():
    return sqlite3.connect(DATABASE)


def init_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS evidence (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id TEXT NOT NULL,
                investigator TEXT NOT NULL,
                filename TEXT NOT NULL,
                stored_name TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                uploaded_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS custody_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                evidence_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                investigator TEXT NOT NULL,
                event_time TEXT NOT NULL,
                notes TEXT,
                FOREIGN KEY (evidence_id) REFERENCES evidence(id)
            )
        """)


def add_evidence(case_id, investigator, filename, stored_name, sha256):
    uploaded_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO evidence
            (case_id, investigator, filename, stored_name, sha256, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            case_id, investigator, filename,
            stored_name, sha256, uploaded_at
        ))

        return cursor.lastrowid


def get_all_evidence():
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute(
            "SELECT * FROM evidence ORDER BY id DESC"
        ).fetchall()


def get_evidence(evidence_id):
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute(
            "SELECT * FROM evidence WHERE id = ?",
            (evidence_id,)
        ).fetchone()


def add_custody_event(evidence_id, action, investigator, notes=""):
    event_time = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO custody_logs
            (evidence_id, action, investigator, event_time, notes)
            VALUES (?, ?, ?, ?, ?)
        """, (
            evidence_id, action, investigator, event_time, notes
        ))


def get_custody_events(evidence_id):
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute("""
            SELECT * FROM custody_logs
            WHERE evidence_id = ?
            ORDER BY id ASC
        """, (evidence_id,)).fetchall()
