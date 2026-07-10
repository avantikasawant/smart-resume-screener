"""
All LLM calls live here. Two responsibilities:
  1. extract_resume_fields() - pull structured skills/experience/education out of raw resume text
  2. score_match()           - rate a resume against a job description on a 1-10 scale with justification

Supports OpenAI and Anthropic (Claude) interchangeably via LLM_PROVIDER in .env.
Both prompts force strict JSON output so the API layer never has to guess at parsing.
"""
import json
import re

from app.config import settings

EXTRACTION_PROMPT = """You are a resume parser. Read the resume text below and extract structured data.

Resume:
\"\"\"{resume_text}\"\"\"

Return ONLY valid JSON in this exact shape, no prose, no markdown fences:
{{
  "skills": ["skill1", "skill2", ...],
  "experience": ["Role @ Company (duration) - one-line summary", ...],
  "education": ["Degree, Institution, Year", ...]
}}
If a section is missing from the resume, return an empty list for it."""

MATCH_PROMPT = """Compare the following resume with this job description and rate fit on a 1-10 scale with justification.

Job Description:
\"\"\"{job_description}\"\"\"

Resume:
\"\"\"{resume_text}\"\"\"

Score on: skill overlap, relevant experience, and education fit.
Return ONLY valid JSON in this exact shape, no prose, no markdown fences:
{{
  "score": <integer 1-10>,
  "justification": "2-3 sentence explanation citing specific matched or missing skills/experience"
}}"""


def _call_openai(prompt: str) -> str:
    from openai import OpenAI

    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not set. Add it to backend/.env")

    client = OpenAI(api_key=settings.openai_api_key)
    response = client.chat.completions.create(
        model=settings.openai_model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
        max_tokens=1024,
        response_format={"type": "json_object"},
    )
    return response.choices[0].message.content.strip()


def _call_anthropic(prompt: str) -> str:
    from anthropic import Anthropic

    if not settings.anthropic_api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set. Add it to backend/.env")

    client = Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=1024,
        temperature=0.2,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text.strip()


def _call_llm(prompt: str) -> dict:
    if settings.llm_provider == "anthropic":
        raw = _call_anthropic(prompt)
    else:
        raw = _call_openai(prompt)
    return _safe_json_parse(raw)


def _safe_json_parse(content: str) -> dict:
    """LLMs occasionally wrap JSON in markdown fences or add stray text; strip that defensively."""
    content = re.sub(r"^```(json)?|```$", "", content.strip(), flags=re.MULTILINE).strip()
    match = re.search(r"\{.*\}", content, re.DOTALL)
    if not match:
        raise ValueError(f"LLM did not return parseable JSON: {content[:200]}")
    return json.loads(match.group(0))


def extract_resume_fields(resume_text: str) -> dict:
    data = _call_llm(EXTRACTION_PROMPT.format(resume_text=resume_text[:8000]))
    return {
        "skills": data.get("skills", []) or [],
        "experience": data.get("experience", []) or [],
        "education": data.get("education", []) or [],
    }


def score_match(resume_text: str, job_description: str) -> dict:
    data = _call_llm(MATCH_PROMPT.format(
        job_description=job_description[:4000],
        resume_text=resume_text[:8000],
    ))
    score = float(data.get("score", 0))
    score = max(1.0, min(10.0, score))  # clamp defensively
    return {
        "score": score,
        "justification": data.get("justification", "").strip(),
    }
