# BrainQuest AI

Learn. Play. Challenge. Grow. A gamified learning app for school students (Classes 6 to 12) and college students.

## What is in this zip

```
brainquest-ai/
  frontend/index.html          The whole app (one file, no build step)
  backend/main.py              FastAPI server: AI tutor, AI interview scoring, leaderboard
  backend/requirements.txt
  backend/.env.example         Copy to .env and add your key
  docs/database_schema.sql     PLANNED PostgreSQL schema (not connected yet)
  Dockerfile                   For Render, Railway, Fly.io and similar hosts
```

## Quick start (front end only)

Open `frontend/index.html` in Chrome. Everything works except real AI answers and the shared leaderboard.
Accounts and progress are saved in your browser only.

## Run with the backend (AI tutor, AI interview, leaderboard)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then edit .env and set ANTHROPIC_API_KEY
export $(grep -v '^#' .env | xargs)   # Windows: set the variables by hand
uvicorn main:app --reload
```

Open http://localhost:8000. The server also serves the app.
In the app go to **Profile > AI server** and paste `http://localhost:8000`, then Save.
The AI Tutor, AI Mock Interview and the Home leaderboard now use the server.

The API key stays on the server. It is never in the front-end code.
Without a key the server answers in demo mode.

## Deploy (free tier friendly)

1. Push this folder to GitHub.
2. Create a Web Service on Render (or Railway or Fly.io) from the repo. It will use the `Dockerfile`.
3. Add the environment variable `ANTHROPIC_API_KEY` (and optionally `AI_MODEL`, `ALLOWED_ORIGINS`).
4. Open the service URL, then paste the same URL into **Profile > AI server**.

Free tiers sleep when idle and SQLite data is lost on redeploy. Use PostgreSQL for anything permanent.

## Android

Open the deployed site in Chrome on Android and choose **Add to Home screen**.
For a Play Store build, wrap `frontend/` with Capacitor (not set up here).

## What works today

- Login and sign-up, welcome set-up, School and College paths
- Missions, story missions, quizzes with fresh questions, Boss Battles, Mistake Review
- Code Lab: Python, Java, C, C++, JavaScript, SQL at three levels, interview prep
- AI Mock Interview with voice, timer and voice coach
- JEE and EAMCET style practice (original questions, not copies of official papers)
- Career Lab: study plan, 19 projects, hackathon simulator, portfolio
- XP, levels, streaks and shields, badges, daily challenge, chest, quests, check-in calendar, Pip pet, Knowledge Garden
- Progress, weekly parent or teacher summary, certificate

## Honest limits (read before real students use it)

- **Accounts are local.** Login is stored in the browser on one device. It is not secure enough for real
  student data and it does not sync. Real login needs the backend (registration, hashed passwords, sessions).
  `docs/database_schema.sql` is the starting plan.
- **Hosting over plain http.** Password hashing needs `crypto.subtle`, which browsers only provide on
  https or localhost. Use https when you deploy.
- **Content is a demo set.** Questions have not been checked by a teacher. Review them before use.
  Generated maths and code questions compute their own answers and were run through Python, Node, C and C++.
  The Java versions were not run.
- **No code execution.** Students read code and predict output. A safe sandbox is future work.
- **Voice** depends on the browser. Speaking answers works best in Chrome and needs microphone permission.
- **Admin dashboard, class challenges, content reporting review and PostgreSQL** are not built yet.
- **Interview scoring** without the AI server is keyword based and only a rough guide.

## Next steps

1. Backend accounts and PostgreSQL (use `docs/database_schema.sql`)
2. Teacher review tool and admin dashboard
3. Bigger question bank
4. Class challenges and a real leaderboard
5. Sandboxed code runner
