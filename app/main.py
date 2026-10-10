from copy import deepcopy
from pathlib import Path
from typing import Literal
from uuid import uuid4
import json

from fastapi import BackgroundTasks, FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator


MOCK_REPORT_PATH = Path(__file__).with_name("mock_report.json")
with MOCK_REPORT_PATH.open(encoding="utf-8") as report_file:
    MOCK_REPORT: dict = json.load(report_file)

JobStatus = Literal["processing", "completed"]


class AnalyzeRequest(BaseModel):
    idea: str = Field(min_length=1, max_length=1000)

    @field_validator("idea")
    @classmethod
    def idea_must_not_be_blank(cls, idea: str) -> str:
        normalized_idea = idea.strip()
        if not normalized_idea:
            raise ValueError("Idea must not be blank.")
        return normalized_idea


class Job(BaseModel):
    idea: str
    status: JobStatus


app = FastAPI(title="Ideonix API", version="0.1.0")
app.state.jobs: dict[str, Job] = {}


def _complete_mock_job(job_id: str) -> None:
    job = app.state.jobs.get(job_id)
    if job is not None:
        job.status = "completed"


@app.post("/api/analyze", status_code=202)
def analyze_idea(
    request: AnalyzeRequest,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    job_id = uuid4().hex
    app.state.jobs[job_id] = Job(idea=request.idea, status="processing")
    background_tasks.add_task(_complete_mock_job, job_id)
    return {"job_id": job_id, "status": "processing"}


@app.get("/api/status/{job_id}")
def get_status(job_id: str) -> dict[str, str]:
    job = app.state.jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Unknown job ID.")
    return {"job_id": job_id, "status": job.status}


@app.get("/api/report/{job_id}")
def get_report(job_id: str) -> dict:
    job = app.state.jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Unknown job ID.")
    if job.status != "completed":
        raise HTTPException(
            status_code=409,
            detail="Report is not ready; check the job status and try again.",
        )

    report = deepcopy(MOCK_REPORT)
    report["idea"] = job.idea
    return report
