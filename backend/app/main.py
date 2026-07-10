from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routers import jobs, candidates

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Smart Resume Screener",
    description="Parses resumes, extracts structured data, and scores candidate fit against a job description using an LLM.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten to your frontend origin in production
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(jobs.router)
app.include_router(candidates.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
