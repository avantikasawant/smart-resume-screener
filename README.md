# Smart Resume Screener

Parses resumes (PDF/TXT), extracts structured candidate data, and uses an LLM
to score each candidate's fit against a job description — with a ranked,
justified shortlist.

## Objective

Intelligently parse resumes, extract skills, and match them with job
descriptions, surfacing shortlisted candidates with clear justification.

## Architecture

```
                ┌────────────────────┐
                │   React Frontend    │  (Vite, port 5173)
                │  upload · JD form   │
                │  ranked results UI  │
                └─────────┬───────────┘
                          │ REST (fetch, proxied /api → :8000)
                ┌─────────▼───────────┐
                │   FastAPI Backend    │  (port 8000)
                │  main.py — routes    │
                ├───────────┬──────────┤
                │ parser.py │matcher.py│
                │ (PDF/TXT  │ (Anthropic│
                │  → text)  │  API calls)│
                └─────┬─────┴─────┬────┘
                      │           │
              ┌───────▼───┐  ┌────▼─────────┐
              │  SQLite    │  │ Anthropic API │
              │(database.py)│  │ (claude-sonnet-5) │
              └────────────┘  └──────────────┘
```

**Flow:**
1. User uploads a resume (PDF/TXT) → `parser.py` extracts raw text.
2. `matcher.py` calls the Anthropic API once to pull structured fields
   (name, skills, experience, education) as JSON.
3. Resume is stored in SQLite (`database.py`).
4. User pastes a job description → stored as its own record.
5. "Run matching" calls the Anthropic API once per resume to score fit
   (1–10) with a written justification, stores the match, and the frontend
   renders a ranked, color-coded shortlist.

## Tech Stack

| Layer      | Choice                                              |
|------------|------------------------------------------------------|
| Backend    | FastAPI (Python), SQLite                             |
| Frontend   | React + Vite                                          |
| LLM        | Anthropic API (`claude-sonnet-5`)                     |
| Parsing    | `pdfplumber` for PDF text extraction                  |

## Project Structure

```
smart-resume-screener/
├── backend/
│   ├── main.py          # FastAPI routes
│   ├── database.py      # SQLite schema + queries
│   ├── parser.py        # PDF/TXT → raw text
│   ├── matcher.py        # LLM prompts: extraction + scoring
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── App.jsx
    │   └── components/
    │       ├── ResumeUpload.jsx
    │       ├── JobDescriptionForm.jsx
    │       └── CandidateResults.jsx
    └── package.json
```

## Setup

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# edit .env and set ANTHROPIC_API_KEY=sk-ant-...

uvicorn main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The Vite dev server proxies `/api` requests
to the backend on port 8000 (see `vite.config.js`).

> **Never commit your real `.env` file.** `.gitignore` already excludes it;
> only `.env.example` (with a placeholder) is tracked.

## LLM Prompts

Both prompts live in `backend/matcher.py` and are reproduced here for
transparency.

**1. Structured extraction** (`extract_resume_fields`) — one call per
uploaded resume. System prompt instructs the model to return only JSON
matching a fixed schema (`candidate_name`, `skills`, `experience`,
`education`), extracting only what's actually present in the text.

**2. Fit scoring** (`score_match`) — one call per resume/job-description
pair. The model is asked to act as an impartial recruiter and:

> "Compare the following resume with this job description and rate fit on
> 1–10 with justification."

It must return only JSON: `{"score": 1-10, "justification": "..."}`, with
the system prompt requiring specific, evidence-based reasoning (naming
actual skills/experience/gaps) rather than a generic answer.

## API Endpoints

| Method | Path                     | Description                              |
|--------|--------------------------|-------------------------------------------|
| POST   | `/api/resumes`           | Upload + parse a resume                   |
| GET    | `/api/resumes`           | List all parsed resumes                   |
| POST   | `/api/job-descriptions`  | Save a job description                    |
| GET    | `/api/job-descriptions`  | List all job descriptions                 |
| POST   | `/api/match`             | Score one resume vs one JD                |
| POST   | `/api/match-all`         | Score every resume vs one JD (shortlist)  |
| GET    | `/api/matches/{jd_id}`   | Ranked matches stored for a JD            |
| GET    | `/api/health`            | Health check                              |

## Notes / Limitations

- PDF extraction assumes text-based PDFs (not scanned images without OCR).
- Match scores are LLM-generated and non-deterministic; re-running may
  shift scores slightly — the justification text is what should be read
  alongside the number.
- SQLite is used for simplicity/portability; swapping in Postgres would
  only require changing `database.py`.

## Demo Video

_Add a link here to your 2–3 min demo video walking through: uploading a
resume, saving a job description, running matching, and reading the
ranked shortlist with justifications._
