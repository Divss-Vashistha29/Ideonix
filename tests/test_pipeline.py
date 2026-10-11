from pathlib import Path
import pytest

from app import db
from app.pipeline import run_analysis


@pytest.fixture
def temp_db(tmp_path: Path):
    db_file = str(tmp_path / "test_pipeline.db")
    db.init_db(db_file)
    return db_file


def test_run_analysis_success(temp_db: str, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    job_id = "job-pipeline-1"
    idea = "An app helping small Indian shops manage UPI payments and daily expenses"

    db.create_job(job_id=job_id, idea=idea, status="queued", db_path=temp_db)
    report = run_analysis(job_id, idea, db_path=temp_db)

    # Check report fields
    assert report["idea"] == idea
    assert report["category"] == "Finance"
    assert len(report["keywords"]) >= 5
    assert len(report["competitors"]) >= 1
    assert "opportunity_score" in report
    assert "sentiment_summary" in report
    assert "market_gaps" in report
    assert "india_specific_tags" in report
    assert "mvp_strategy" in report

    # Check DB status
    job = db.get_job(job_id, db_path=temp_db)
    assert job["status"] == "completed"

    # Verify report persisted in DB
    persisted = db.get_report(job_id, db_path=temp_db)
    assert persisted["category"] == "Finance"


def test_run_analysis_failure_records_error(temp_db: str, monkeypatch: pytest.MonkeyPatch):
    job_id = "job-pipeline-fail"
    idea = "Valid idea"
    db.create_job(job_id=job_id, idea=idea, status="queued", db_path=temp_db)

    def failing_keywords(idea: str):
        raise RuntimeError("NLP extraction failed catastrophically")

    from app import pipeline
    monkeypatch.setattr(pipeline, "idea_to_keywords", failing_keywords)

    with pytest.raises(RuntimeError, match="catastrophically"):
        run_analysis(job_id, idea, db_path=temp_db)

    job = db.get_job(job_id, db_path=temp_db)
    assert job["status"] == "failed"
    assert "RuntimeError" in job["error_message"]
