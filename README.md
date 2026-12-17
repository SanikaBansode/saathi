# Saathi – Confidence Coach for Students (MindCare)

**Saathi** (Hindi for "companion") is the public website name of this project. The folder, code and docs still use the name MindCare.

Saathi is a self-help web app for shy or isolated college students in India. It helps a student take small brave steps each day, keep a private journal, practise difficult conversations with a roleplay coach, balance harsh thoughts, calm the body, and see progress over time.

> **Important:** MindCare is a self-help tool. It is **not** therapy, medical advice or a diagnosis. It does not replace a doctor or counsellor. In an emergency, call **112**. Tele-MANAS helpline: **14416** (free, 24x7) or **1-800-891-4416**.

---

## What is in the app

| Area | What the student can do |
|------|-------------------------|
| Private account | Sign up with an anonymous nickname and a 4–6 digit PIN. No name, email or phone number is asked. |
| Confidence quiz | Answer 5 statements on a 1–5 scale. See a baseline, retake weekly. |
| 30-day challenges | One graded-exposure challenge each day with a fear rating before and after, points, streak, optional easier variant and a skip-ahead option. |
| Private journal | Write entries with a mood tag. The text is encrypted before it is saved. Delete an entry any time. |
| Roleplay coach | Practise four real-life scenes (parents, saying no, introducing yourself, interview) at three difficulty levels. In offline mock mode the coach reads each message: unclear text, greetings, thanks, sorry, yes/ok and questions get a fitting reply, and clear statements move the scene forward. Feedback is saved only if the student chooses to save it. |
| Reframe tool | Three steps: harsh thought, facts, balanced thought. Includes examples and an optional AI suggestion. |
| Calm tools | Affirmation, box breathing (4-4-4-4), a 2-minute relaxation timer and an encrypted three-line gratitude note. |
| Family and home stress | A four-question home stress check with a gentle result and tips, five talk scripts for parents (marks, comparison, quiet study time, extra classes, money), and a short reset after an argument. |
| Daily mood lift | Three small daily actions (walk, sun, food, talk, sleep, tidy, music, breathing, journal), saved per day, plus a gentle note and helpline links when mood check-ins show three low days in a row. |
| Relax games | Five short games with no timer and no losing: pop calm bubbles, paint a calm sky, stack calm stones, colour a calm pattern, and a calm memory match. |
| Progress | Summary cards, an insight line, and charts for confidence, mood, challenge activity and fear before/after. |
| Safety net | Three-level safety check (SAFE / DISTRESS / CRISIS) on journal, roleplay, reframe, gratitude and a standalone check. CRISIS content is blocked and a full-screen help screen shows Tele-MANAS 14416, the alternate number, trusted-person and emergency guidance. |
| Languages | English, Hindi and Hinglish. Menus are English or Hindi; practice content (challenges, roleplay, affirmations, examples, AI replies) also has Hinglish variants. |

## Tech stack

- **Backend:** FastAPI, Pydantic v2, SQLAlchemy 2, SQLite, bcrypt PIN hashing, PyJWT, Fernet encryption (cryptography), httpx for the optional OpenAI-compatible client, pytest, ruff.
- **Frontend:** React 18, Vite 5, TypeScript, Tailwind CSS, React Router 6, Chart.js with react-chartjs-2, Vitest + Testing Library + ESLint. PWA manifest and service worker.
- **Docker:** Python 3.11-slim API image and Nginx image for the frontend build, with `docker-compose.yml`.

## Project structure

```
mindcare/
├── README.md, WORKFLOW.md, EXPLANATION.md, DECISIONS.md, PLAN.md
├── docs/                     architecture, api, safety, privacy, test-report, viva-qa, demo-script
├── scripts/                  run_server.py, seed_data.py, run_dev.sh, generate_env.py
├── Dockerfile                backend API image (python:3.11-slim)
├── Dockerfile.frontend       frontend build + Nginx image
├── docker-compose.yml        api + web services, named data volume
├── .env.example              all settings and empty secrets
├── backend/
│   ├── requirements.txt, pyproject.toml, pytest.ini
│   ├── app/
│   │   ├── main.py, config.py, db.py, deps.py, security.py
│   │   ├── models/           SQLAlchemy models (11 tables)
│   │   ├── schemas/          Pydantic request/response models
│   │   ├── routers/          auth, users, quiz, challenges, journal, roleplay, reframe, calm, progress, safety
│   │   ├── services/         safety, llm, challenge, streak, progress, seed, emotion, roleplay store
│   │   └── data/             30 challenges, quiz, affirmations, reframe examples, crisis keywords, scenarios
│   └── tests/                pytest suite (131 tests)
└── frontend/
    ├── package.json, vite.config.ts, tsconfig*.json, tailwind.config.js, postcss.config.js, eslint.config.js, nginx.conf
    ├── public/               manifest.webmanifest, sw.js, icons
    └── src/
        ├── api/              types.ts, client.ts
        ├── components/       Layout, CrisisScreen, SafetyBanner, FormControls, Feedback, PublicOrProtected
        ├── hooks/            useAuth.tsx
        ├── i18n/             en.ts, hi.ts, index.tsx
        ├── pages/            Welcome, Register, Login, Quiz, Goals, Home, Challenge, Journal, JournalNew, Roleplay, RoleplayChat, Reframe, Calm, Progress, Safety, Settings
        └── test/             setup.ts, CrisisScreen.test.tsx, ChallengeFlow.test.tsx
```

## Quick start (local)

Requirements: Python 3.11 or newer (this build was verified on Python 3.12.7). Node.js 18 or newer with npm is needed only for frontend development and for rebuilding `frontend/dist`. No internet is needed at runtime in mock mode.

### Option A – One server (easiest)

The FastAPI server also serves the built React app from `frontend/dist`. The whole app then runs on one port, with no Node.js and no proxy.

**First time only (Windows, Git Bash / PowerShell):**

```bash
cd mindcare
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
```

**First time only (macOS / Linux):**

```bash
cd mindcare
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
```

**Every time (Windows):**

```bash
cd mindcare
backend/.venv/Scripts/python.exe scripts/run_server.py
```

**Every time (macOS / Linux):**

```bash
cd mindcare
backend/.venv/bin/python scripts/run_server.py
```

Open http://127.0.0.1:8000. The script creates `.env` with fresh secrets when it is missing, creates the tables and the 30 challenges, creates the demo user when it is missing, and starts the server. Use `--port 8001` to change the port.

The backend refuses to start when `JWT_SECRET` (at least 16 characters) or a valid `FERNET_KEY` is missing. `scripts/run_server.py` and `scripts/generate_env.py` create both for you. The `.env` file is ignored by git.

- App: http://127.0.0.1:8000
- Interactive API docs: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health
- API calls work with and without the `/api` prefix, for example `/api/health` and `/health`.

### Start Saathi automatically on Windows (Wi-Fi only)

This makes the server start by itself each time you log in to Windows, so a phone on the same Wi-Fi can open it without any command.

Run this once in PowerShell from the `mindcare` folder:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\windows\install_autostart.ps1
```

It adds a shortcut named **Saathi Server** to your Startup folder and a **Start Saathi Server** shortcut to your Desktop (double-click it to start the server by hand). The server runs hidden on port 8000 with all network interfaces. If it is already running, it does nothing. Logs go to `logs/saathi_server.out.log` and `logs/saathi_server.err.log`.

Limits: this starts the server at login only. If Windows sleeps, the server pauses until the computer wakes. Set **Sleep: Never** in Windows power settings when you need the phone link to stay up. Your Wi-Fi address can change when you join a different network; check it with `ipconfig`.

### Put Saathi online (free, with Render)

The app needs a small server, so it cannot run on a static-only host. The included `Dockerfile` and `render.yaml` deploy the whole app (web pages and API) as one free Render web service.

1. Put this `mindcare` folder in a GitHub repository (public or private). `frontend/dist` must be included, so build it first if you changed the frontend: `cd frontend && npm run build`.
2. Sign in at https://render.com and choose **New → Blueprint**. Connect the GitHub repository. Render reads `render.yaml`.
3. Render asks for the value of `FERNET_KEY` (the secret that encrypts journals). Make one on your computer and paste it into the Render field:
   ```bash
   backend/.venv/Scripts/python.exe -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```
   Do not put this key in the repository or in chat. `JWT_SECRET` is generated by Render.
4. Click **Apply**. Render builds the Docker image and starts the server. Open the `https://<service-name>.onrender.com` URL that Render shows. The demo login `demo` / `123456` works there.
5. To use your own name instead of `saathi`, change `name:` in `render.yaml` to a unique value before you apply.

Notes:
- The free plan sleeps after 15 minutes without visits. The first visit after sleep can take about one minute to load.
- The free plan has no permanent disk. Accounts and journals reset when the service redeploys or restarts. The demo user and the 30 challenges are created again on each start. For permanent student data, add a paid Render disk at `/data` and remove `plan: free`.
- The Docker build was not run on the build machine because Docker is not installed there. The same single-server start command is covered by tests.

### Option B – Dev mode with Vite hot reload

Use this when you edit frontend files. Start the backend in one terminal:

```bash
cd mindcare/backend
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000   # Windows
# .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000         # macOS / Linux
```

Start the frontend in a second terminal:

```bash
cd mindcare/frontend
npm install     # first time only
npm run dev
```

Open http://127.0.0.1:5173. Vite sends `/api/*` requests to the backend at http://127.0.0.1:8000 and removes the `/api` prefix. After frontend changes, run `npm run build` so Option A serves the new version too.

### Turn on a real AI provider (optional)

The app works fully offline with the default `LLM_PROVIDER=mock`. The mock coach uses rules and scripts. To use a real AI model for roleplay chat, roleplay feedback, reframe suggestions and the extra safety check, follow these steps.

1. Get an API key from a provider that has an OpenAI-compatible chat API. For OpenAI, sign in at https://platform.openai.com and create a key. Any other compatible provider works too if you set `LLM_BASE_URL` and `LLM_MODEL`.
2. Open `mindcare/.env` in a text editor. If the file does not exist, run the app once or run `scripts/generate_env.py` to create it. Do not edit `.env.example` and do not put a key in any file that git tracks.
3. Set these values in `mindcare/.env`:

```dotenv
LLM_PROVIDER=openai
LLM_API_KEY=your-real-key-here
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

   For another provider, change `LLM_BASE_URL` and `LLM_MODEL` to that provider's values. `LLM_API_KEY` is the only secret. Keep `mindcare/.env` private. It is listed in `.gitignore`.
4. Stop the server (`Ctrl+C`) and start it again with `scripts/run_server.py`. Settings are read at startup, so a running server does not see the new key.
5. Check http://127.0.0.1:8000/health. `"llm_provider"` must now show `"openai"`. If it shows `"mock"`, the key is empty or the provider name is wrong. Read the server log for the warning.
6. Open the roleplay chat and send a message. The reply now comes from the real model. In the API docs, `POST /roleplay/start` still works the same way. The real provider also adds a second safety check (see [docs/safety.md](docs/safety.md)).

**Fallback to the offline coach:**

- If `LLM_PROVIDER=openai` but `LLM_API_KEY` is empty or only spaces, the app logs a warning and uses the offline mock coach. It does not crash and does not call the network.
- If `LLM_PROVIDER` has an unknown value, the app logs a warning and uses the offline mock coach.
- If a provider call fails at run time (network error, timeout, bad key, empty reply or bad JSON), the app logs a warning and returns the offline mock reply for that call. The student is never stuck.
- To turn the real provider off again, set `LLM_PROVIDER=mock` and clear `LLM_API_KEY=` in `mindcare/.env`, then restart the server.

### Demo account

`scripts/run_server.py` and `scripts/seed_data.py` create this account:

- **Nickname:** `demo`
- **PIN:** `123456`
- **Email:** none (accounts use nickname + PIN only)

The demo student has 7 completed challenges, a 3-day current streak, 2 quiz results, 7 mood check-ins, 3 encrypted journal entries, 1 reframe, 1 saved roleplay summary, 1 gratitude note and today's challenge (day 8) ready to start. Running `scripts/seed_data.py` again rebuilds the demo user with fresh dates relative to today.

### One-command dev script (backend + Vite)

```bash
bash scripts/run_dev.sh
```

This creates `.env` if needed, installs frontend packages if missing, runs the seed script, and starts both servers on ports 8000 and 5173. It uses `backend/.venv` when present and needs `npm` on PATH.

### Troubleshooting

**"Cannot reach the server. Check that the backend is running and try again."**

This message comes from the frontend when its API request fails. The frontend is open, but the backend is not answering. Check these in order:

1. Check the backend health: open http://127.0.0.1:8000/health. It must show `"status":"ok"`.
2. If it does not open, start the backend again with `backend/.venv/Scripts/python.exe scripts/run_server.py` (Windows) or `backend/.venv/bin/python scripts/run_server.py` (macOS / Linux). Keep that terminal open.
3. If you used the Vite dev server (http://127.0.0.1:5173) or preview (http://127.0.0.1:4173), the backend on port 8000 must be running too, because Vite forwards `/api` to port 8000.
4. The page at http://127.0.0.1:8000 works with only the backend, because the same server serves the app and the API. Use it when port 5173 or Node.js is not available.
5. If port 8000 is already in use, start with another port: `run_server.py --port 8001`, then open http://127.0.0.1:8001. In dev mode, point Vite to it with `VITE_API_TARGET=http://127.0.0.1:8001 npm run dev`.
6. Click the retry button on the page, or reload the page, after the backend is up.

**`npm` is not found or fails**

Node.js is missing or broken. Use Option A, which does not need Node.js. Install Node.js 20 or newer only when you want to change frontend files.

**The page loads, but shows "Frontend build not found"**

`frontend/dist` is missing. Run `npm run build` in `mindcare/frontend/`, or use Option B.

**The backend stops with "JWT_SECRET is missing" or "FERNET_KEY is not set"**

Run `backend/.venv/Scripts/python.exe scripts/generate_env.py` (Windows) or `backend/.venv/bin/python scripts/generate_env.py` (macOS / Linux). This writes `mindcare/.env`.

## Environment variables

Copy `.env.example` to `.env` or run `scripts/generate_env.py` to fill the two secrets automatically.

| Variable | Default | Notes |
|----------|---------|-------|
| `JWT_SECRET` | empty (required) | At least 16 characters. Generated by `scripts/generate_env.py`. |
| `FERNET_KEY` | empty (required) | Base64 32-byte key for Fernet encryption. Generated by the same script. |
| `DATABASE_URL` | `sqlite:///<repo>/mindcare.db` | Absolute SQLite path by default. |
| `JWT_EXPIRE_MINUTES` | `10080` | Token lifetime (7 days). |
| `CORS_ORIGINS` | local dev origins | Comma-separated allowed origins. |
| `LLM_PROVIDER` | `mock` | `mock` (offline coach, deterministic) or `openai` (any OpenAI-compatible chat completions API). An unknown value falls back to `mock`. |
| `LLM_API_KEY` | empty | Needed only for `LLM_PROVIDER=openai`. When empty or only spaces, the app stays on the offline mock coach. Never commit a real key. |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | Change for other compatible providers. |
| `LLM_MODEL` | `gpt-4o-mini` | Model name for the provider. |
| `ENABLE_EMOTION_MODEL` | `false` | Optional Hugging Face emotion hint for journal entries. Needs `pip install transformers torch` and a model download. |
| `RATE_LIMIT_ENABLED` | `true` | In-memory sliding window limits for auth and roleplay. |

Never commit `.env`. `.env.example` contains no real secrets.

## Tests and checks

```bash
# Backend (from mindcare/backend)
.venv/Scripts/python.exe -m pytest                 # 131 tests
.venv/Scripts/python.exe -m pytest --cov=app       # 93% line coverage
.venv/Scripts/ruff.exe check app tests ../scripts  # lint

# Frontend (from mindcare/frontend)
npm test        # Vitest: 5 smoke tests
npm run build   # tsc -b && vite build
npm run lint    # ESLint
```

Actual results are in [docs/test-report.md](docs/test-report.md).

## Docker

The Docker stack was **not built or started** on the build machine because no Docker engine and no WSL are installed. `docker compose up -d --build` stops at the missing Docker daemon. These parts were checked without Docker:

- `docker compose config` with Docker Compose v5.8.1 succeeds with `.env`, and fails with the intended message when `JWT_SECRET` or `FERNET_KEY` is missing.
- `frontend/nginx.conf` passes `nginx -t` with nginx 1.27.4. The test changed the upstream name `api` to `127.0.0.1` because the compose network does not exist on the host.
- The API image layout (`/app/app`, `/app/scripts`) was copied to a temp folder: the seed script, uvicorn startup, demo login, safety check and per-IP rate limit through `X-Forwarded-For` all worked.
- The frontend build steps (`npm ci`, then `npm run build`) worked from a clean copy without `node_modules`, using Node 22 on Windows.

```bash
# from mindcare/, with JWT_SECRET and FERNET_KEY set in .env (scripts/generate_env.py)
docker compose up --build
# open http://localhost:8080
```

- `api`: FastAPI on port 8000 (published on `127.0.0.1:8000` only; docs at http://localhost:8000/docs), SQLite at `/data/mindcare.db` in the `mindcare-data` volume.
- `web`: Nginx serving the built React app on port 8080 and proxying `/api/` to `api:8000`.
- The API trusts `X-Forwarded-For` from the Nginx container (`FORWARDED_ALLOW_IPS=*`), and Nginx sets that header to the real client address. Rate limits therefore count per student IP, not per Nginx container.
- After the first start, seed the demo user inside the container if you want it: `docker compose exec api python scripts/seed_data.py`. Challenges seed automatically at startup in every mode.

## Privacy and safety in one minute

- PINs are hashed with bcrypt. Sessions use signed JWT tokens.
- Journal text and gratitude text are encrypted with Fernet before they are stored.
- Roleplay chat messages stay in server memory. Nothing is saved to the database until the student clicks "Save this summary", and only the feedback summary is stored.
- Safety events store only the level, the source and the time. They never store the message text.
- Students can download all their data (`GET /me/export`) and delete their account and data (`DELETE /me` with PIN).
- CRISIS content is blocked in journal, roleplay, reframe and gratitude, and a full-screen help screen shows Tele-MANAS 14416, the alternate number, a trusted person, emergency 112, a breathing circle and "Continue later".
- DISTRESS content is still saved, with a gentle support banner and a link to calm tools.

See [docs/privacy.md](docs/privacy.md) and [docs/safety.md](docs/safety.md).

## Documentation map

| File | Contents |
|------|----------|
| [PLAN.md](PLAN.md) | Milestones M1–M10, status and verification log. |
| [WORKFLOW.md](WORKFLOW.md) | 8-part workflow with 6 Mermaid diagrams, feature table and edge cases. |
| [EXPLANATION.md](EXPLANATION.md) | Plain-language walkthrough for a non-technical reader. |
| [DECISIONS.md](DECISIONS.md) | Design choices and trade-offs. |
| [docs/architecture.md](docs/architecture.md) | Components, data model, request flow, deployment. |
| [docs/api.md](docs/api.md) | Every endpoint with requests, responses and errors. |
| [docs/safety.md](docs/safety.md) | Safety levels, keyword lists, LLM layer, limits. |
| [docs/privacy.md](docs/privacy.md) | What data is stored, how it is protected, export and deletion. |
| [docs/test-report.md](docs/test-report.md) | Real results from tests, lint, builds and live smoke checks. |
| [docs/runbook.md](docs/runbook.md) | Start, check, restart and fix the local app (one page, commands included). |
| [docs/viva-qa.md](docs/viva-qa.md) | 30 questions and answers, including 5 named key questions. |
| [docs/demo-script.md](docs/demo-script.md) | 3-minute demo script with seeded credentials. |

## Known limits

- The default mock LLM is rule-based, not a real language model. In roleplay it detects unclear text, greetings, thanks, sorry, yes/ok and questions, and it plays the scripted scene for clear statements. It can still give a general reply to unusual off-topic text. A real OpenAI-compatible provider was not called during verification (no API key was available); the client and its fallback are covered by unit tests with a failing transport.
- The optional emotion model (`ENABLE_EMOTION_MODEL=true`) is not installed or verified here.
- Docker images were written but not built or run on the build machine.
- SQLite and in-memory rate limits and roleplay sessions fit a single-server demo. A multi-server deployment needs a shared database store for rate limits and roleplay sessions, and a production WSGI/ASGI setup with HTTPS.
- The safety keyword layer can miss unusual phrasing. It is a support tool, not a medical or emergency service, and the helpline information is always available on the "Get help" page.
