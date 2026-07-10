from datetime import datetime
from typing import List
from pydantic import BaseModel, ConfigDict


class JobCreate(BaseModel):
    title: str
    description: str


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    created_at: datetime


class CandidateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    filename: str
    skills: List[str]
    experience: List[str]
    education: List[str]
    match_score: float
    justification: str
    created_at: datetime
