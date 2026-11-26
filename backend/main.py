"""BrainQuest AI backend starter.

Run:  pip install -r requirements.txt
      cp .env.example .env   (then add your key)
      uvicorn main:app --reload
The API key stays on the server and is never sent to the app.
"""
import os, re, sqlite3
import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL = os.getenv("AI_MODEL", "claude-sonnet-5-5")  # configurable provider/model
ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app = FastAPI(title="BrainQuest AI")
app.add_middleware(CORSMiddleware, allow_origins=ORIGINS, allow_methods=["*"], allow_headers=["*"])

db = sqlite3.connect("brainquest.db", check_same_thread=False)
db.execute("CREATE TABLE IF NOT EXISTS board(nick TEXT PRIMARY KEY, grade TEXT, xp INTEGER)")

SYSTEM = (
    "You are BrainQuest Tutor, a friendly, accurate tutor for students. "
    "Explain at the level of the given class or year, in simple words, with one short example. "
    "Keep answers under 150 words. Only discuss educational topics. "
    "If unsure, say so. Never ask for personal information."
)


class Ask(BaseModel):
    subject: str = Field(max_length=40)
    question: str = Field(max_length=500)
    level: str = Field(max_length=20)


class Score(BaseModel):
    nick: str = Field(min_length=2, max_length=20)
    grade: str = Field(max_length=20)
    xp: int = Field(ge=0, le=1_000_000)


@app.get("/api/health")
def health():
    return {"ok": True, "ai": bool(KEY)}


@app.post("/api/tutor")
async def tutor(a: Ask):
    if not KEY:
        return {"answer": "Demo mode: no AI key is set on the server yet."}
    body = {
        "model": MODEL,
        "max_tokens": 400,
        "system": SYSTEM,
        "messages": [{"role": "user", "content": f"Level: {a.level}. Subject: {a.subject}. Question: {a.question}"}],
    }
    headers = {"x-api-key": KEY, "anthropic-version": "2023-06-01"}
    try:
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post("https://api.anthropic.com/v1/messages", json=body, headers=headers)
            r.raise_for_status()
            text = "".join(b.get("text", "") for b in r.json()["content"])
        return {"answer": text}
    except Exception:
        return {"answer": "The tutor is busy right now. Please try again."}


@app.post("/api/leaderboard")
def post_score(s: Score):
    nick = re.sub(r"[^A-Za-z0-9_ ]", "", s.nick).strip() or "Explorer"  # nickname only
    db.execute("INSERT INTO board VALUES(?,?,?) ON CONFLICT(nick) DO UPDATE SET xp=MAX(xp,excluded.xp), grade=excluded.grade",
               (nick, s.grade, s.xp))
    db.commit()
    return {"ok": True}


@app.get("/api/leaderboard")
def top():
    rows = db.execute("SELECT nick, grade, xp FROM board ORDER BY xp DESC LIMIT 10").fetchall()
    return [{"nick": n, "grade": g, "xp": x} for n, g, x in rows]


class Interview(BaseModel):
    track: str = Field(max_length=20)
    level: str = Field(max_length=20)
    question: str = Field(max_length=300)
    answer: str = Field(max_length=2000)


INTERVIEW_SYSTEM = (
    "You are a friendly, fair interviewer for students preparing for campus placements. "
    "Score the answer from 0 to 10, then give two short sentences of feedback and one tip. "
    'Reply ONLY with JSON: {"score": <number>, "feedback": "<text>"}.'
)


@app.post("/api/interview")
async def interview(a: Interview):
    import json
    if not KEY:
        return {"score": 5, "feedback": "Demo mode: no AI key is set on the server."}
    body = {
        "model": MODEL,
        "max_tokens": 300,
        "system": INTERVIEW_SYSTEM,
        "messages": [{"role": "user", "content": f"Track: {a.track}. Level: {a.level}.\nQuestion: {a.question}\nStudent answer: {a.answer}"}],
    }
    headers = {"x-api-key": KEY, "anthropic-version": "2023-06-01"}
    try:
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post("https://api.anthropic.com/v1/messages", json=body, headers=headers)
            r.raise_for_status()
            text = "".join(b.get("text", "") for b in r.json()["content"])
        data = json.loads(text[text.index("{"): text.rindex("}") + 1])
        return {"score": max(0, min(10, float(data["score"]))), "feedback": str(data["feedback"])[:600]}
    except Exception:
        return {"score": 5, "feedback": "The interviewer could not score this answer right now. Please try again."}


# ---- Serve the front end from the same server (keep this at the very end) ----
from pathlib import Path
from fastapi.staticfiles import StaticFiles

_FRONT = Path(__file__).resolve().parent.parent / "frontend"
if _FRONT.exists():
    app.mount("/", StaticFiles(directory=str(_FRONT), html=True), name="frontend")
