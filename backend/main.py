"""
main.py
FastAPI entrypoint for the Smart Resume Screener.

Endpoints
---------
POST /api/resumes              upload a resume (PDF/TXT) -> parsed + stored
POST /api/job-descriptions     submit a job description -> stored
POST /api/match                score one resume against one JD via the LLM
POST /api/match-all             score every stored resume against one JD
GET  /api/resumes              list all uploaded resumes
GET  /api/job-descriptions     list all job descriptions
GET  /api/matches/{jd_id}      ranked candidate list for a job description
GET  /api/health               basic health check
"""

import json
import os
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import database as db
import parser as resume_parser
import matcher

app = FastAPI(title="Smart Resume Screener API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    db.init_db()


# ---------- Schemas ----------

class JobDescriptionIn(BaseModel):
    title: str = ""
    text: str


class MatchIn(BaseModel):
    resume_id: int
    jd_id: int


class MatchAllIn(BaseModel):
    jd_id: int


# ---------- Routes ----------

@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/resumes")
async def upload_resume(file: UploadFile = File(...)):
    file_bytes = await file.read()
    try:
        raw_text = resume_parser.extract_text_from_upload(file.filename, file_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    fields = matcher.extract_resume_fields(raw_text)

    resume_id = db.insert_resume(
        filename=file.filename,
        candidate_name=fields.get("candidate_name"),
        raw_text=raw_text,
        skills=fields.get("skills", []),
        experience=fields.get("experience", []),
        education=fields.get("education", []),
    )
    resume = db.get_resume(resume_id)
    return _serialize_resume(resume)


@app.post("/api/job-descriptions")
def create_jd(payload: JobDescriptionIn):
    if not payload.text.strip():
        raise HTTPException(status_code=400, detail="Job description text cannot be empty.")
    jd_id = db.insert_jd(payload.title or "Untitled Role", payload.text)
    return db.get_jd(jd_id)


@app.get("/api/resumes")
def list_resumes():
    return [_serialize_resume(r) for r in db.list_resumes()]


@app.get("/api/job-descriptions")
def list_jds():
    return db.list_jds()


@app.post("/api/match")
def match_one(payload: MatchIn):
    resume = db.get_resume(payload.resume_id)
    jd = db.get_jd(payload.jd_id)
    if not resume or not jd:
        raise HTTPException(status_code=404, detail="Resume or job description not found.")

    result = matcher.score_match(resume["raw_text"], jd["raw_text"])
    match_id = db.insert_match(resume["id"], jd["id"], result["score"], result["justification"])
    return {
        "match_id": match_id,
        "resume_id": resume["id"],
        "jd_id": jd["id"],
        "candidate_name": resume["candidate_name"],
        "filename": resume["filename"],
        "score": result["score"],
        "justification": result["justification"],
    }


@app.post("/api/match-all")
def match_all(payload: MatchAllIn):
    jd = db.get_jd(payload.jd_id)
    if not jd:
        raise HTTPException(status_code=404, detail="Job description not found.")

    resumes = db.list_resumes()
    results = []
    for resume in resumes:
        result = matcher.score_match(resume["raw_text"], jd["raw_text"])
        db.insert_match(resume["id"], jd["id"], result["score"], result["justification"])
        results.append(
            {
                "resume_id": resume["id"],
                "candidate_name": resume["candidate_name"],
                "filename": resume["filename"],
                "score": result["score"],
                "justification": result["justification"],
            }
        )
    results.sort(key=lambda r: r["score"], reverse=True)
    return results


@app.get("/api/matches/{jd_id}")
def matches_for_jd(jd_id: int):
    jd = db.get_jd(jd_id)
    if not jd:
        raise HTTPException(status_code=404, detail="Job description not found.")
    return db.list_matches_for_jd(jd_id)


# ---------- Helpers ----------

def _serialize_resume(resume: dict) -> dict:
    return {
        **resume,
        "skills": json.loads(resume["skills"] or "[]"),
        "experience": json.loads(resume["experience"] or "[]"),
        "education": json.loads(resume["education"] or "[]"),
    }
