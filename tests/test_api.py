from fastapi.testclient import TestClient
import pytest

from app.main import Job, app


@pytest.fixture
def client():
    app.state.jobs.clear()
    with TestClient(app) as test_client:
        yield test_client
    app.state.jobs.clear()


def test_analyze_returns_job_and_status_completes(client: TestClient) -> None:
    response = client.post("/api/analyze", json={"idea": "A local offers app"})

    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "processing"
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
    app.state.jobs["still-processing"] = Job(
        idea="Test idea",
        status="processing",
    )

    response = client.get("/api/report/still-processing")

    assert response.status_code == 409


def test_completed_job_returns_mock_report(client: TestClient) -> None:
    analyze_response = client.post(
        "/api/analyze",
        json={"idea": "A local offers app"},
    )
    job_id = analyze_response.json()["job_id"]

    response = client.get(f"/api/report/{job_id}")

    assert response.status_code == 200
    report = response.json()
    assert report["idea"] == "A local offers app"
    assert report["is_mock"] is True
    assert report["data_source"] == "mock"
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
