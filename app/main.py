from contextlib import asynccontextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from app import db

MOCK_REPORT_PATH = Path(__file__).with_name("mock_report.json")
with MOCK_REPORT_PATH.open(encoding="utf-8") as report_file:
    MOCK_REPORT: dict = json.load(report_file)

JobStatus = Literal[
    "queued",
    "processing",
    "extracting keywords",
    "finding competitors",
    "collecting reviews",
    "cleaning reviews",
    "generating report",
    "completed",
    "failed",
]


class AnalyzeRequest(BaseModel):
    idea: str = Field(min_length=1, max_length=1000)

    @field_validator("idea")
    @classmethod
    def idea_must_not_be_blank(cls, idea: str) -> str:
        normalized_idea = idea.strip()
        if not normalized_idea:
            raise ValueError("Idea must not be blank.")
        return normalized_idea


db.init_db()


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Ideonix API", version="0.1.0", lifespan=lifespan)


# Configure CORS for React frontend (Vite :5173, CRA :3000, and configurable origins)
allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "")
allowed_origins = [
    origin.strip()
    for origin in allowed_origins_env.split(",")
    if origin.strip()
] or [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


from app.pipeline import run_analysis


@app.post("/api/analyze", status_code=202)
def analyze_idea(
    request: AnalyzeRequest,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    job_id = uuid4().hex
    db.create_job(job_id=job_id, idea=request.idea, status="queued")
    background_tasks.add_task(run_analysis, job_id, request.idea)
    return {"job_id": job_id, "status": "queued"}



@app.get("/api/status/{job_id}")
def get_status(job_id: str) -> dict[str, str]:
    job = db.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Unknown job ID.")
    response: dict[str, str] = {"job_id": job_id, "status": job["status"]}
    if job.get("error_message"):
        response["error_message"] = job["error_message"]
    return response


@app.get("/api/report/{job_id}")
def get_report(job_id: str) -> dict:
    job = db.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Unknown job ID.")
    if job["status"] != "completed":
        raise HTTPException(
            status_code=409,
            detail="Report is not ready; check the job status and try again.",
        )

    report = db.get_report(job_id)
    if report is None:
        # Fallback to mock report if report record wasn't populated
        report = deepcopy(MOCK_REPORT)
        report["idea"] = job["idea"]

    return report

