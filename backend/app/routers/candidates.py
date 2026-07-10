from typing import List

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas, llm_service
from app.database import get_db
from app.resume_parser import extract_text

router = APIRouter(prefix="/api/jobs/{job_id}", tags=["candidates"])


@router.post("/resumes", response_model=List[schemas.CandidateOut])
async def upload_resumes(
    job_id: int,
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    job = db.query(models.Job).get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    created = []
    for file in files:
        resume_text = await extract_text(file)

        fields = llm_service.extract_resume_fields(resume_text)
        match = llm_service.score_match(resume_text, job.description)

        candidate = models.Candidate(
            job_id=job_id,
            filename=file.filename,
            resume_text=resume_text,
            skills=fields["skills"],
            experience=fields["experience"],
            education=fields["education"],
            match_score=match["score"],
            justification=match["justification"],
        )
        db.add(candidate)
        created.append(candidate)

    db.commit()
    for c in created:
        db.refresh(c)
    return created


@router.get("/candidates", response_model=List[schemas.CandidateOut])
def list_candidates(job_id: int, db: Session = Depends(get_db)):
    job = db.query(models.Job).get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    return (
        db.query(models.Candidate)
        .filter(models.Candidate.job_id == job_id)
        .order_by(models.Candidate.match_score.desc())
        .all()
    )
