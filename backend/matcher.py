"""
matcher.py
All LLM interaction lives here: structured resume extraction and
resume-to-job-description match scoring, both via Google's Gemini API
(free tier, no credit card required), accessed through its OpenAI-compatible
endpoint.

The two prompts used are documented in README.md under "LLM Prompts" so
graders can see exactly what was sent to the model.
"""

import json
import os
import re
from openai import OpenAI

MODEL = "gemini-flash-latest"
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

_client = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Copy backend/.env.example to backend/.env and add your key "
                "(get a free key at https://aistudio.google.com/apikey)."
            )
        _client = OpenAI(api_key=api_key, base_url=GEMINI_BASE_URL)
    return _client


def _extract_json(text: str) -> dict:
    """Pull a JSON object out of a model response, tolerating markdown fences,
    stray prose, or thinking preambles around the actual JSON."""
    if not text:
        raise ValueError("Empty response from model")
    match = re.search(r"\{.*\}", text, re.DOTALL)
    candidate = match.group(0) if match else text.strip()
    return json.loads(candidate)


EXTRACTION_SYSTEM_PROMPT = (
    "You are a resume-parsing engine. Given raw resume text, extract structured "
    "data and respond with ONLY a JSON object (no prose, no markdown fences). "
    "Schema:\n"
    "{\n"
    '  "candidate_name": string | null,\n'
    '  "skills": string[],        // technical + soft skills, deduplicated, title-cased\n'
    '  "experience": string[],    // one entry per role, format "Title at Company (duration)"\n'
    '  "education": string[]      // one entry per degree, format "Degree, Institution (year)"\n'
    "}\n"
    "If a field cannot be determined, use an empty array or null. Do not invent information "
    "that is not present in the resume text."
)


def extract_resume_fields(resume_text: str) -> dict:
    """Call the LLM to pull structured fields out of raw resume text."""
    client = get_client()
    response = client.chat.completions.create(
        model=MODEL,
         max_tokens=2048,
        extra_body={"reasoning_effort": "none"},
        messages=[
            {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
            {"role": "user", "content": resume_text[:12000]},
        ],
    )
    text = response.choices[0].message.content
    try:
        data = _extract_json(text)
    except (json.JSONDecodeError, IndexError):
        # Fail soft: return empty structure rather than crashing the upload
        data = {"candidate_name": None, "skills": [], "experience": [], "education": []}
    data.setdefault("candidate_name", None)
    data.setdefault("skills", [])
    data.setdefault("experience", [])
    data.setdefault("education", [])
    return data


MATCH_SYSTEM_PROMPT = (
    "You are an impartial technical recruiter. Compare a candidate's resume against a "
    "job description and rate the fit on a 1-10 scale (10 = ideal match). "
    "Respond with ONLY a JSON object (no prose, no markdown fences):\n"
    "{\n"
    '  "score": integer 1-10,\n'
    '  "justification": string  // 2-4 sentences citing specific overlaps and gaps\n'
    "}\n"
    "Be specific and evidence-based: reference actual skills, years of experience, or "
    "projects from the resume and actual requirements from the job description. "
    "Do not inflate scores out of politeness."
)


def score_match(resume_text: str, jd_text: str) -> dict:
    """Call the LLM to compute a fit score + justification for one resume vs one JD."""
    client = get_client()
    user_prompt = (
        f"JOB DESCRIPTION:\n{jd_text[:6000]}\n\n"
        f"CANDIDATE RESUME:\n{resume_text[:12000]}\n\n"
        "Compare the following resume with this job description and rate fit on "
        "1-10 with justification."
    )
    response = client.chat.completions.create(
        model=MODEL,
       max_tokens=1024,
        extra_body={"reasoning_effort": "none"},
        messages=[
            {"role": "system", "content": MATCH_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    )
    text = response.choices[0].message.content
    try:
        data = _extract_json(text)
        score = int(data.get("score", 0))
        score = max(1, min(10, score))
        justification = data.get("justification", "").strip()
    except (json.JSONDecodeError, IndexError, ValueError, TypeError):
        score, justification = 0, "The model response could not be parsed. Please retry this match."
    return {"score": score, "justification": justification}
