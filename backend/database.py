"""
database.py
Lightweight SQLite persistence layer for the Smart Resume Screener.

Tables
------
resumes            : one row per uploaded resume (raw text + LLM-extracted structured data)
job_descriptions    : one row per job description
matches             : one row per (resume, job_description) match, holding the LLM's score + justification
"""

import sqlite3
import json
import os
from contextlib import contextmanager
from datetime import datetime

DB_PATH = os.getenv("DATABASE_PATH", "resume_screener.db")


def init_db():
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS resumes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                candidate_name TEXT,
                raw_text TEXT NOT NULL,
                skills TEXT,        -- JSON array
                experience TEXT,    -- JSON array
                education TEXT,     -- JSON array
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS job_descriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                raw_text TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS matches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                resume_id INTEGER NOT NULL,
                jd_id INTEGER NOT NULL,
                score INTEGER NOT NULL,
                justification TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (resume_id) REFERENCES resumes (id),
                FOREIGN KEY (jd_id) REFERENCES job_descriptions (id)
            );
            """
        )


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def insert_resume(filename, candidate_name, raw_text, skills, experience, education):
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO resumes (filename, candidate_name, raw_text, skills, experience, education, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                filename,
                candidate_name,
                raw_text,
                json.dumps(skills),
                json.dumps(experience),
                json.dumps(education),
                datetime.utcnow().isoformat(),
            ),
        )
        return cur.lastrowid


def insert_jd(title, raw_text):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO job_descriptions (title, raw_text, created_at) VALUES (?, ?, ?)",
            (title, raw_text, datetime.utcnow().isoformat()),
        )
        return cur.lastrowid


def insert_match(resume_id, jd_id, score, justification):
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO matches (resume_id, jd_id, score, justification, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (resume_id, jd_id, score, justification, datetime.utcnow().isoformat()),
        )
        return cur.lastrowid


def get_resume(resume_id):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,)).fetchone()
        return dict(row) if row else None


def get_jd(jd_id):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM job_descriptions WHERE id = ?", (jd_id,)).fetchone()
        return dict(row) if row else None


def list_resumes():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM resumes ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


def list_jds():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM job_descriptions ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


def list_matches_for_jd(jd_id):
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT m.*, r.filename, r.candidate_name
               FROM matches m JOIN resumes r ON m.resume_id = r.id
               WHERE m.jd_id = ?
               ORDER BY m.score DESC""",
            (jd_id,),
        ).fetchall()
        return [dict(r) for r in rows]
