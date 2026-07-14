import os
import shutil
import tempfile
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

import database
import resume_parser
import matcher

app = FastAPI(title="Smart Resume Screener")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # fine for local/demo use
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"

@app.on_event("startup")
def startup():
    database.init_db()


@app.get("/api/health")
def health():
    llm_mode = "none"
    if os.environ.get("ANTHROPIC_API_KEY"):
        llm_mode = "claude"
    elif os.environ.get("GEMINI_API_KEY"):
        llm_mode = "gemini"
    return {"status": "ok", "llm_configured": llm_mode != "none", "llm_provider": llm_mode}


@app.post("/job-descriptions")
def create_jd(title: str = Form(...), text: str = Form(...)):
    jd_id = database.insert_jd(title, text)
    return {"jd_id": jd_id, "title": title}


@app.post("/resumes")
async def upload_resume(file: UploadFile = File(...)):
    suffix = Path(file.filename).suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        parsed = resume_parser.parse_resume(tmp_path, file.filename)
    finally:
        os.unlink(tmp_path)

    candidate_id = database.insert_candidate(
        name=parsed["name"],
        filename=file.filename,
        raw_text=parsed["raw_text"],
        parsed=parsed,
    )
    return {
        "candidate_id": candidate_id,
        "name": parsed["name"],
        "skills": parsed["skills"],
        "education": parsed["education"],
        "experience": parsed["experience"],
    }


@app.post("/match")
def run_match(candidate_id: int = Form(...), jd_id: int = Form(...)):
    candidate = database.get_candidate(candidate_id)
    jd = database.get_jd(jd_id)
    if not candidate or not jd:
        raise HTTPException(status_code=404, detail="Candidate or job description not found")

    import json
    skills = json.loads(candidate["skills"])
    result = matcher.score_resume(candidate["raw_text"], skills, jd["raw_text"])
    database.insert_match(candidate_id, jd_id, result["score"], result["justification"])

    return {
        "candidate": candidate["name"],
        "jd_title": jd["title"],
        "score": result["score"],
        "justification": result["justification"],
    }


@app.get("/job-descriptions/{jd_id}/shortlist")
def shortlist(jd_id: int, min_score: float = 0):
    matches = database.list_matches_for_jd(jd_id)
    filtered = [m for m in matches if m["score"] >= min_score]
    return JSONResponse(filtered)

app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")