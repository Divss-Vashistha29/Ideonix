import json
import os
from pathlib import Path
import sqlite3
from typing import Any, Optional

DB_FILE = os.getenv("SQLITE_DB_PATH", str(Path(__file__).resolve().parents[1] / "ideonix.db"))


def get_db_path(db_path: Optional[str] = None) -> str:
    """Resolve current DB path, falling back to module's DB_FILE."""
    return db_path if db_path is not None else DB_FILE


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Create a sqlite3 connection with WAL mode and row factory."""
    resolved_path = get_db_path(db_path)
    conn = sqlite3.connect(resolved_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn



def init_db(db_path: Optional[str] = None) -> None:
    """Safely initialize the jobs and reports tables."""
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                job_id TEXT PRIMARY KEY,
                idea TEXT NOT NULL,
                status TEXT NOT NULL,
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                job_id TEXT PRIMARY KEY,
                report_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(job_id) REFERENCES jobs(job_id)
            )
            """
        )
        conn.commit()


def create_job(job_id: str, idea: str, status: str = "queued", db_path: Optional[str] = None) -> dict[str, Any]:
    """Insert a new job record with parameterized query."""
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO jobs (job_id, idea, status)
            VALUES (?, ?, ?)
            """,
            (job_id, idea, status),
        )
        conn.commit()
    return {"job_id": job_id, "idea": idea, "status": status}


def update_job_status(
    job_id: str,
    status: str,
    error_message: Optional[str] = None,
    db_path: Optional[str] = None,
) -> bool:
    """Update job status and optional error message."""
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE jobs
            SET status = ?, error_message = ?, updated_at = CURRENT_TIMESTAMP
            WHERE job_id = ?
            """,
            (status, error_message, job_id),
        )
        conn.commit()
        return cursor.rowcount > 0


def get_job(job_id: str, db_path: Optional[str] = None) -> Optional[dict[str, Any]]:
    """Retrieve job details by job_id."""
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT job_id, idea, status, error_message, created_at, updated_at
            FROM jobs
            WHERE job_id = ?
            """,
            (job_id,),
        )
        row = cursor.fetchone()
        if row:
            return dict(row)
        return None


def save_report(job_id: str, report_data: dict[str, Any], db_path: Optional[str] = None) -> None:
    """Persist the JSON report for a completed job."""
    report_json = json.dumps(report_data, ensure_ascii=False)
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO reports (job_id, report_json)
            VALUES (?, ?)
            ON CONFLICT(job_id) DO UPDATE SET
                report_json = excluded.report_json,
                created_at = CURRENT_TIMESTAMP
            """,
            (job_id, report_json),
        )
        conn.commit()


def get_report(job_id: str, db_path: Optional[str] = None) -> Optional[dict[str, Any]]:
    """Retrieve and deserialize report JSON for a given job_id."""
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT report_json
            FROM reports
            WHERE job_id = ?
            """,
            (job_id,),
        )
        row = cursor.fetchone()
        if row:
            return json.loads(row["report_json"])
        return None

