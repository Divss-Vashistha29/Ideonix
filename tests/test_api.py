from pathlib import Path
from fastapi.testclient import TestClient
import pytest

from app import db
from app.main import app


@pytest.fixture
def client(tmp_path: Path):
    test_db = str(tmp_path / "test_api.db")
    db.init_db(test_db)
    # Monkeypatch db.DB_FILE to test_db
    original_db = db.DB_FILE
    db.DB_FILE = test_db
    with TestClient(app) as test_client:
        yield test_client
    db.DB_FILE = original_db


def test_analyze_returns_job_and_status_completes(client: TestClient) -> None:
    response = client.post("/api/analyze", json={"idea": "A local offers app"})

    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "queued"
    assert body["job_id"]


    status_response = client.get(f"/api/status/{body['job_id']}")
    assert status_response.status_code == 200
    assert status_response.json() == {
        "job_id": body["job_id"],
        "status": "completed",
    }


@pytest.mark.parametrize("payload", [{}, {"idea": ""}, {"idea": "   "}])
def test_analyze_rejects_invalid_ideas(
    client: TestClient,
    payload: dict,
) -> None:
    response = client.post("/api/analyze", json=payload)

    assert response.status_code == 422


def test_unknown_job_returns_404(client: TestClient) -> None:
    response = client.get("/api/status/unknown")

    assert response.status_code == 404


def test_report_is_not_ready_while_job_is_processing(
    client: TestClient,
) -> None:
    db.create_job(job_id="still-processing", idea="Test idea", status="processing")

    response = client.get("/api/report/still-processing")

    assert response.status_code == 409


def test_completed_job_returns_report(client: TestClient) -> None:
    analyze_response = client.post(
        "/api/analyze",
        json={"idea": "A local offers app"},
    )
    job_id = analyze_response.json()["job_id"]

    response = client.get(f"/api/report/{job_id}")

    assert response.status_code == 200
    report = response.json()
    assert report["idea"] == "A local offers app"
    assert "data_source" in report
    assert report["keywords"]
    assert report["target_users"]
    assert report["confidence"] is not None
    assert report["opportunity_score"] is not None
    assert report["verdict"]
    assert report["score_breakdown"]
    assert report["competitors"]
    assert report["sentiment_summary"]
    assert report["market_gaps"]
    assert report["india_specific_tags"]
    assert report["mvp_strategy"]



def test_unknown_report_returns_404(client: TestClient) -> None:
    response = client.get("/api/report/unknown")

    assert response.status_code == 404


def test_cors_headers_present(client: TestClient) -> None:
    response = client.options(
        "/api/analyze",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"

