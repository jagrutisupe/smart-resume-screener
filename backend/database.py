"""
Very small SQLite wrapper. No ORM, kept native/minimal on purpose
so we don't pull in extra dependencies (see submission guidelines).
"""
import sqlite3
import json
from pathlib import Path

DB_PATH = Path(__file__).parent / "resume_screener.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            filename TEXT,
            raw_text TEXT,
            skills TEXT,
            experience TEXT,
            education TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS job_descriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            raw_text TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER,
            jd_id INTEGER,
            score REAL,
            justification TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(candidate_id) REFERENCES candidates(id),
            FOREIGN KEY(jd_id) REFERENCES job_descriptions(id)
        )
        """
    )
    conn.commit()
    conn.close()


def insert_candidate(name, filename, raw_text, parsed):
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO candidates (name, filename, raw_text, skills, experience, education) VALUES (?, ?, ?, ?, ?, ?)",
        (
            name,
            filename,
            raw_text,
            json.dumps(parsed.get("skills", [])),
            json.dumps(parsed.get("experience", [])),
            json.dumps(parsed.get("education", [])),
        ),
    )
    conn.commit()
    candidate_id = cur.lastrowid
    conn.close()
    return candidate_id


def insert_jd(title, raw_text):
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO job_descriptions (title, raw_text) VALUES (?, ?)",
        (title, raw_text),
    )
    conn.commit()
    jd_id = cur.lastrowid
    conn.close()
    return jd_id


def insert_match(candidate_id, jd_id, score, justification):
    conn = get_connection()
    conn.execute(
        "INSERT INTO matches (candidate_id, jd_id, score, justification) VALUES (?, ?, ?, ?)",
        (candidate_id, jd_id, score, justification),
    )
    conn.commit()
    conn.close()


def get_candidate(candidate_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_jd(jd_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM job_descriptions WHERE id = ?", (jd_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def list_matches_for_jd(jd_id):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT m.*, c.name, c.filename
        FROM matches m JOIN candidates c ON m.candidate_id = c.id
        WHERE m.jd_id = ?
        ORDER BY m.score DESC
        """,
        (jd_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
