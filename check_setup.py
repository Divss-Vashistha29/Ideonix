"""Check that the Ideonix NLP files are in the right place and are the latest versions.

Run from the project root (the folder that contains backend/ and tests/):
    python check_setup.py

It reports, for each file:
  [OK]       in backend/nlp/ and the latest version
  [OLD]      in backend/nlp/ but an older version; replace it with the new file
  [MISSING]  not in backend/nlp/; if found elsewhere, the location is shown so you can move it
  [EXTRA]    an unexpected .py file in backend/nlp/ (duplicate or old); delete it
Exit code is 0 only when everything is OK.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NLP = ROOT / "backend" / "nlp"

# file name -> a line that only the latest version contains
EXPECTED_NLP = {
    "config.py": "RUN_TIME_BUDGET_SECONDS",
    "text_utils.py": "def clean_text",
    "budget.py": "class RunBudget",
    "llm_client.py": "def generate_json",
    "sentiment.py": "def analyze_batch",
    "idea_input.py": "def extract_keywords",
    "description_matching.py": "def score_app",
    "feature_matching.py": "def match_idea_features",
    "idea_compare.py": "ThreadPoolExecutor",
    "cleaning.py": "def clean_review_file",
    "analyze_saved_reviews.py": "def build_run_summary",
    "scraper.py": "def search_apps",
    "category_analysis.py": "def analyze_categories",
    "report_builder.py": "def build_final_report",
    "pipeline.py": "def warm_up",
}
EXPECTED_TESTS = {"tests/test_pipeline_mock.py": "def test_full_run_no_skipping"}
IGNORED_NAMES = {"__init__.py"}


def has_marker(path: Path, marker: str) -> bool:
    try:
        return marker in path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False


EXCLUDED_DIRS = {".venv", "venv", "env", "__pycache__", ".git", "node_modules", "site-packages"}


def find_elsewhere(name: str):
    """Search the project for a file with this name, skipping virtual environments and caches.
    Pruning the walk keeps this fast and avoids matching library files inside .venv."""
    matches = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDED_DIRS]
        current = Path(dirpath)
        if name in filenames and current != NLP:
            matches.append((current / name).relative_to(ROOT))
    return matches


def main() -> int:
    problems = 0
    print(f"Project root: {ROOT}\n")

    if not NLP.exists():
        print(f"[MISSING] backend/nlp/ folder not found. Create it and put the NLP files inside.")
        return 1

    for name, marker in EXPECTED_NLP.items():
        target = NLP / name
        rel = f"backend/nlp/{name}"
        if target.exists() and has_marker(target, marker):
            print(f"[OK]       {rel}")
        elif target.exists():
            problems += 1
            print(f"[OLD]      {rel}  (older version, replace with the new file)")
        else:
            problems += 1
            elsewhere = find_elsewhere(name)
            print(f"[MISSING]  {rel}")
            for found in elsewhere:
                print(f"           found at: {found}  -> move it to backend/nlp/")

    for rel, marker in EXPECTED_TESTS.items():
        target = ROOT / rel
        if target.exists() and has_marker(target, marker):
            print(f"[OK]       {rel}")
        elif target.exists():
            problems += 1
            print(f"[OLD]      {rel}  (older version, replace with the new file)")
        else:
            problems += 1
            print(f"[MISSING]  {rel}")
            for found in find_elsewhere(Path(rel).name):
                print(f"           found at: {found}  -> move it to tests/")

    extras = sorted(
        p for p in NLP.glob("*.py")
        if p.name not in EXPECTED_NLP and p.name not in IGNORED_NAMES
    )
    for extra in extras:
        problems += 1
        print(f"[EXTRA]    backend/nlp/{extra.name}  (not part of the new package; delete it)")

    print()
    if problems == 0:
        print("All files are in place and up to date. Next step: python tests/test_pipeline_mock.py")
        return 0
    print(f"{problems} issue(s) found. Fix the lines marked above, then run this check again.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
