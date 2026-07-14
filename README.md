# Smart Resume Screener

Parses resumes, extracts skills/education/experience, and computes an
LLM-based fit score (1–10) with justification against a job description.

## Setup

```bash
cd backend
python -m venv venv
venv\Scripts\Activate.ps1        # Windows
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Open **http://127.0.0.1:8000/** — this single URL serves both the app and the API.

## Enabling LLM scoring (optional)

Runs with zero setup using a keyword-overlap fallback. For real AI scoring, set before starting the server:

```bash
$env:GEMINI_API_KEY="your-key-here"     # free tier: aistudio.google.com/app/apikey
```

If not set, the app automatically uses the fallback scorer — no code changes needed.

## Architecture

- `backend/main.py` — FastAPI app, serves both API and frontend
- `backend/resume_parser.py` — extracts text/skills/education/experience from resumes
- `backend/matcher.py` — LLM scoring (Gemini) with fallback
- `backend/database.py` — SQLite storage
- `frontend/` — HTML/CSS/JS UI

## LLM Prompt Used

## Note

No API keys are committed to this repo. Run with your own `GEMINI_API_KEY` for live scoring, or leave it unset to use the fallback.