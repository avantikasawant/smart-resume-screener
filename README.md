# Smart Resume Screener

Parses resumes, extracts structured candidate data, and scores fit against a
job description using an LLM — with a ranked-candidate dashboard on top.

## Architecture

```
┌──────────────┐      multipart/form-data       ┌───────────────────┐
│   React UI   │ ───────────────────────────────▶│   FastAPI backend  │
│ (Vite, JS)   │◀─────────── JSON ────────────────│                    │
└──────────────┘                                  │  ┌──────────────┐  │
                                                    │  │ resume_parser │  │  PDF/TXT → raw text
                                                    │  └──────┬───────┘  │
                                                    │         ▼          │
                                                    │  ┌──────────────┐  │
                                                    │  │ llm_service   │──┼──▶ OpenAI / Claude API
                                                    │  │ (extract +    │  │    (swappable via .env)
                                                    │  │  score)       │  │
                                                    │  └──────┬───────┘  │
                                                    │         ▼          │
                                                    │  ┌──────────────┐  │
                                                    │  │  SQLAlchemy   │──┼──▶ SQLite (resume_screener.db)
                                                    │  │  (Job,        │  │
                                                    │  │   Candidate)  │  │
                                                    │  └──────────────┘  │
                                                    └───────────────────┘
```

**Flow:** create a Job (title + description) → upload one or more resumes
against it → each resume's text is extracted, sent to the LLM twice (once to
pull structured fields, once to score fit against the job description) →
results are persisted and returned ranked by score, highest first.

### Why this shape

- **Two focused LLM calls instead of one** — extraction and scoring are
  separate concerns with separate prompts. This keeps each prompt small,
  makes failures easier to debug, and lets the extracted fields (skills,
  experience, education) be reused for filtering/search later without
  re-scoring.
- **Provider-agnostic `llm_service.py`** — `LLM_PROVIDER=openai|anthropic`
  in `.env` switches the entire app between OpenAI and Claude with no other
  code changes, since both are prompted for strict JSON and parsed the same
  way downstream.
- **SQLite by default** — zero setup for local dev and demos; swap
  `DATABASE_URL` for a Postgres connection string in production, no code
  changes needed since it's all through SQLAlchemy.

## Tech stack

| Layer | Choice |
|---|---|
| Backend | FastAPI, SQLAlchemy, pypdf |
| LLM | OpenAI (`gpt-4o-mini`) or Anthropic (`claude-sonnet-5`) — configurable |
| Database | SQLite (dev) — swappable to Postgres |
| Frontend | React + Vite, no CSS framework (hand-rolled) |

## Project structure

```
smart-resume-screener/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app, CORS, router registration
│   │   ├── config.py          # env-driven settings
│   │   ├── database.py        # SQLAlchemy engine/session
│   │   ├── models.py          # Job, Candidate ORM models
│   │   ├── schemas.py         # Pydantic request/response schemas
│   │   ├── resume_parser.py   # PDF/TXT -> raw text
│   │   ├── llm_service.py     # OpenAI/Claude calls + prompts
│   │   └── routers/
│   │       ├── jobs.py        # POST/GET /api/jobs
│   │       └── candidates.py  # POST /api/jobs/{id}/resumes, GET .../candidates
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── src/
│       ├── App.jsx            # job setup, upload, candidate list
│       ├── CandidateCard.jsx  # one ranked candidate
│       ├── api.js             # fetch wrapper
│       └── index.css
├── samples/                   # demo job description + 2 sample resumes
└── README.md
```

## LLM prompts

Both prompts force strict JSON output so the API layer never has to guess at
parsing free text.

**1. Field extraction** (`extract_resume_fields`) — run once per uploaded resume:

```
You are a resume parser. Read the resume text below and extract structured data.

Resume:
"""{resume_text}"""

Return ONLY valid JSON in this exact shape, no prose, no markdown fences:
{
  "skills": ["skill1", "skill2", ...],
  "experience": ["Role @ Company (duration) - one-line summary", ...],
  "education": ["Degree, Institution, Year", ...]
}
If a section is missing from the resume, return an empty list for it.
```

**2. Match scoring** (`score_match`) — run once per resume against the active job:

```
Compare the following resume with this job description and rate fit on a 1-10 scale with justification.

Job Description:
"""{job_description}"""

Resume:
"""{resume_text}"""

Score on: skill overlap, relevant experience, and education fit.
Return ONLY valid JSON in this exact shape, no prose, no markdown fences:
{
  "score": <integer 1-10>,
  "justification": "2-3 sentence explanation citing specific matched or missing skills/experience"
}
```

Responses are parsed defensively (`_safe_json_parse` strips markdown fences
and regex-extracts the JSON object) so an occasional chatty response from the
model doesn't break the request.

## Setup

### Backend

```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edit .env: set LLM_PROVIDER (openai/anthropic) and the matching API key
uvicorn app.main:app --reload --port 8000
```

API docs available at `http://localhost:8000/docs` once running.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Opens at `http://localhost:5173`, proxying `/api` to the backend on port 8000.

### Try it with the sample data

1. Create a job using `samples/sample_job_description.txt` as the description.
2. Upload both files from `samples/` as resumes.
3. You should see `sample_resume_strong_fit.txt` rank above
   `sample_resume_weak_fit.txt`, with justifications citing the actual
   skill overlap (FastAPI, PostgreSQL, REST APIs) vs. the mismatch
   (frontend/design background).

## API reference

| Method | Route | Description |
|---|---|---|
| POST | `/api/jobs` | Create a job `{title, description}` |
| GET | `/api/jobs` | List all jobs |
| POST | `/api/jobs/{job_id}/resumes` | Upload resume file(s) (`multipart/form-data`, field `files`) — parses, extracts, and scores each |
| GET | `/api/jobs/{job_id}/candidates` | List candidates for a job, ranked by `match_score` descending |
| GET | `/api/health` | Health check |

## Known limitations / next steps

- Resume text is truncated to ~8k characters before hitting the LLM to keep
  token cost predictable — very long resumes lose trailing content.
- No auth — fine for a local assessment/demo, not for production.
- No de-duplication if the same resume is uploaded twice to the same job.
- Score is a single LLM call, not an ensemble — for higher-stakes screening,
  averaging multiple scored samples would reduce variance.
