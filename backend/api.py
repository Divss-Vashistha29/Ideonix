import csv
import json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from backend.nlp.idea_compare import compare_idea_for_api, CATEGORY_ORDER

app = FastAPI(title="Ideonix API", description="App idea comparison and market-gap analysis", version="1.1.0")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RUNS_ROOT = PROJECT_ROOT / "data" / "idea_runs"


class ComparisonRequest(BaseModel):
    idea: str = Field(min_length=3, max_length=2000)
    features: list[str] = Field(min_length=1, max_length=30)
    extra_keywords: list[str] = Field(default_factory=list)


@app.get("/")
def home():
    return {"message": "Ideonix API is running"}


@app.post("/compare")
def compare_idea(request: ComparisonRequest):
    idea = request.idea.strip()
    features = [x.strip() for x in request.features if x.strip()]
    if not idea:
        raise HTTPException(status_code=400, detail="Please enter an app idea.")
    if not features:
        raise HTTPException(status_code=400, detail="Please enter at least one feature.")
    try:
        result = compare_idea_for_api(idea, features, request.extra_keywords)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"Comparison failed: {error}")
    counts = {category: result["category_counts"].get(category, 0) for category in CATEGORY_ORDER}
    return {"run_id": result["run_id"], "category_counts": counts, "apps": result["results"]}


@app.get("/runs/{run_id}/apps/{app_id}")
def get_app_details(run_id: str, app_id: str):
    run_dir = (RUNS_ROOT / run_id).resolve()
    if run_dir.parent != RUNS_ROOT.resolve() or not run_dir.is_dir():
        raise HTTPException(status_code=404, detail="Comparison run not found.")
    csv_path = run_dir / "comparison.csv"
    if not csv_path.exists():
        raise HTTPException(status_code=404, detail="Comparison CSV not found.")
    selected = None
    with csv_path.open("r", newline="", encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            if row.get("app_id") == app_id:
                selected = row
                break
    if selected is None:
        raise HTTPException(status_code=404, detail="App not found in this comparison.")
    try:
        selected["feature_comparison"] = json.loads(selected.get("feature_comparison") or "[]")
    except (ValueError, TypeError):
        selected["feature_comparison"] = []
    try:
        selected["existing_features"] = json.loads(selected.get("existing_features") or "[]")
    except (ValueError, TypeError):
        selected["existing_features"] = []
    selected["saved_reviews"] = []
    review_path = run_dir / f"{app_id}_reviews.json"
    if review_path.exists():
        try:
            selected["saved_reviews"] = json.loads(review_path.read_text(encoding="utf-8")).get("reviews", [])
        except (ValueError, OSError, TypeError):
            pass
    return selected
