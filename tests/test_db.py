from pathlib import Path
import pytest
from app import db


@pytest.fixture
def temp_db(tmp_path: Path):
    db_file = str(tmp_path / "test_ideonix.db")
    db.init_db(db_file)
    return db_file


def test_init_db_creates_tables(temp_db: str):
    # Running init_db twice should be idempotent
    db.init_db(temp_db)
    job = db.get_job("non-existent", temp_db)
    assert job is None


def test_create_and_get_job(temp_db: str):
    db.create_job("job-123", "UPI payments app for kirana stores", "queued", temp_db)
    job = db.get_job("job-123", temp_db)

    assert job is not None
    assert job["job_id"] == "job-123"
    assert job["idea"] == "UPI payments app for kirana stores"
    assert job["status"] == "queued"
    assert job["error_message"] is None
    assert job["created_at"] is not None


def test_update_job_status(temp_db: str):
    db.create_job("job-456", "Test idea", "processing", temp_db)
    updated = db.update_job_status("job-456", "completed", db_path=temp_db)
    assert updated is True

    job = db.get_job("job-456", temp_db)
    assert job["status"] == "completed"

    # Update error message
    db.update_job_status("job-456", "failed", error_message="Scraper timeout", db_path=temp_db)
    job = db.get_job("job-456", temp_db)
    assert job["status"] == "failed"
    assert job["error_message"] == "Scraper timeout"


def test_save_and_get_report(temp_db: str):
    db.create_job("job-789", "Kirana app", "completed", temp_db)
    report_data = {
        "idea": "Kirana app",
        "opportunity_score": 85,
        "verdict": "Build",
        "keywords": ["kirana", "upi", "khata"],
    }
    db.save_report("job-789", report_data, temp_db)

    retrieved = db.get_report("job-789", temp_db)
    assert retrieved == report_data

    # Persistence verification: new connection reads the same persisted report
    retrieved_again = db.get_report("job-789", temp_db)
    assert retrieved_again["opportunity_score"] == 85
