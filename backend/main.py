
import os
import re
import sqlite3
import httpx
import psycopg

from pathlib import Path
from contextlib import contextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL = os.getenv("AI_MODEL", "claude-sonnet-5-5")
ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

app = FastAPI(title="BrainQuest AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"]
)

SYSTEM = (
    "You are BrainQuest Tutor, a friendly, accurate tutor for students. "
    "Explain at the level of the given class or year, in simple words, "
    "with one short example. Keep answers under 150 words. "
    "Only discuss educational topics. If unsure, say so. "
    "Never ask for personal information."
)

def get_connection():
    if DATABASE_URL:
        url = DATABASE_URL
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)
        return psycopg.connect(url)

    db_path = Path(__file__).resolve().parent / "brainquest.db"
    return sqlite3.connect(str(db_path))

@contextmanager
def db_connection():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    with db_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS board (
                nick TEXT PRIMARY KEY,
                grade TEXT,
                xp INTEGER
            )
        """)

@app.on_event("startup")
def startup():
    init_db()

class Ask(BaseModel):
    subject: str = Field(max_length=40)
    question: str = Field(max_length=500)
    level: str = Field(max_length=20)

class Score(BaseModel):
    nick: str = Field(min_length=2, max_length=20)
    grade: str = Field(max_length=20)
    xp: int = Field(ge=0, le=1000000)

@app.get("/api/health")
def health():
    return {
        "ok": True,
        "ai": bool(KEY),
        "database": "postgresql" if DATABASE_URL else "sqlite"
    }

@app.post("/api/tutor")
async def tutor(a: Ask):
    if not KEY:
        return {
            "answer": "Demo mode: no AI key is set on the server yet."
        }

    body = {
        "model": MODEL,
        "max_tokens": 400,
        "system": SYSTEM,
        "messages": [{
            "role": "user",
            "content": (
                f"Level: {a.level}. Subject: {a.subject}. "
                f"Question: {a.question}"
            )
        }]
    }

    headers = {
        "x-api-key": KEY,
        "anthropic-version": "2023-06-01"
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                json=body,
                headers=headers
            )
            response.raise_for_status()
            answer = "".join(
                item.get("text", "")
                for item in response.json()["content"]
            )
        return {"answer": answer}
    except Exception:
        return {
            "answer": "The tutor is busy right now. Please try again."
        }

@app.post("/api/leaderboard")
def post_score(s: Score):
    nick = re.sub(
        r"[^A-Za-z0-9_ ]", "", s.nick
    ).strip() or "Explorer"

    with db_connection() as conn:
        if DATABASE_URL:
            conn.execute("""
                INSERT INTO board (nick, grade, xp)
                VALUES (%s, %s, %s)
                ON CONFLICT (nick) DO UPDATE
                SET xp = GREATEST(board.xp, EXCLUDED.xp),
                    grade = EXCLUDED.grade
            """, (nick, s.grade, s.xp))
        else:
            conn.execute("""
                INSERT INTO board (nick, grade, xp)
                VALUES (?, ?, ?)
                ON CONFLICT(nick) DO UPDATE
                SET xp = MAX(board.xp, excluded.xp),
                    grade = excluded.grade
            """, (nick, s.grade, s.xp))

    return {"ok": True}

@app.get("/api/leaderboard")
def top():
    with db_connection() as conn:
        rows = conn.execute("""
            SELECT nick, grade, xp
            FROM board
            ORDER BY xp DESC
            LIMIT 10
        """).fetchall()

    return [
        {"nick": n, "grade": g, "xp": x}
        for n, g, x in rows
    ]

class Interview(BaseModel):
    track: str = Field(max_length=20)
    level: str = Field(max_length=20)
    question: str = Field(max_length=300)
    answer: str = Field(max_length=2000)

INTERVIEW_SYSTEM = (
    "You are a friendly, fair interviewer for students preparing "
    "for campus placements. Score the answer from 0 to 10, then "
    "give two short sentences of feedback and one tip. "
    'Reply ONLY with JSON: {"score": <number>, "feedback": "<text>"}.'
)

@app.post("/api/interview")
async def interview(a: Interview):
    import json

    if not KEY:
        return {
            "score": 5,
            "feedback": "Demo mode: no AI key is set on the server."
        }

    body = {
        "model": MODEL,
        "max_tokens": 300,
        "system": INTERVIEW_SYSTEM,
        "messages": [{
            "role": "user",
            "content": (
                f"Track: {a.track}. Level: {a.level}.\n"
                f"Question: {a.question}\n"
                f"Student answer: {a.answer}"
            )
        }]
    }

    headers = {
        "x-api-key": KEY,
        "anthropic-version": "2023-06-01"
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                json=body,
                headers=headers
            )
            response.raise_for_status()
            text = "".join(
                item.get("text", "")
                for item in response.json()["content"]
            )

        data = json.loads(
            text[text.index("{"):text.rindex("}") + 1]
        )

        return {
            "score": max(0, min(10, float(data["score"]))),
            "feedback": str(data["feedback"])[:600]
        }

    except Exception:
        return {
            "score": 5,
            "feedback": "The interviewer could not score this answer right now."
        }

# Serve frontend - keep this at the end
_FRONT = Path(__file__).resolve().parent.parent / "frontend"

if _FRONT.exists():
    app.mount(
        "/",
        StaticFiles(directory=str(_FRONT), html=True),
        name="frontend"
    )
