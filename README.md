# Ideonix backend foundation

This repository currently contains the FastAPI backend foundation. Analysis jobs
and report contents are mock data; the Gemini client is provided separately and
is not called by the mock `/api/analyze` workflow.

## Run locally (PowerShell)

```powershell
Set-Location D:\ideonix
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Add a Gemini API key to `.env` only if you want to run the live connectivity
test. Do not commit `.env`.

Start the API:

```powershell
python -m uvicorn app.main:app --reload
```

Interactive API documentation is available at <http://127.0.0.1:8000/docs>.

## API

- `POST /api/analyze` accepts `{"idea":"..."}` and returns a job ID with its
  initial `processing` status. The mock background task marks it `completed`.
- `GET /api/status/{job_id}` returns the job's current status.
- `GET /api/report/{job_id}` returns the mock report when ready, `409` while
  processing, and `404` for an unknown job.
- Invalid ideas return `422`.

The in-memory job store is for local development only and is cleared when the
server restarts.

## Tests

Run the endpoint and Gemini-client unit tests without an API key:

```powershell
python -m pytest -q
```

Run the separate real Gemini connectivity test after setting `GEMINI_API_KEY`
in `.env`:

```powershell
python -m pytest -q tests\test_gemini_live.py
```

The client uses Google's `google-genai` SDK and Interactions API. The model can
be changed with `GEMINI_MODEL`; its default is `gemini-3.8-flash`.
