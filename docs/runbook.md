# MindCare – Runbook (start, check, fix)

One page for running MindCare on your own computer.

## What runs

MindCare has two parts in one server:

- **Backend:** FastAPI on `http://127.0.0.1:8000`. It stores data in SQLite (`mindcare/mindcare.db`).
- **Web app:** the React build in `frontend/dist`. The same FastAPI server sends these files to the browser.

The browser calls `/api/...`. The backend accepts both `/api/auth/login` and `/auth/login`. No proxy is needed in one-server mode.

```
Browser ──▶ http://127.0.0.1:8000
              ├── /            React app (frontend/dist)
              ├── /api/...     FastAPI routes (the /api prefix is removed)
              ├── /docs        Interactive API documentation
              └── /health      Health check
```

## Start (one server, no Node.js needed)

Run these commands from the `mindcare` folder.

Windows (Git Bash or PowerShell):

```bash
backend/.venv/Scripts/python.exe scripts/run_server.py
```

macOS / Linux:

```bash
backend/.venv/bin/python scripts/run_server.py
```

Then open http://127.0.0.1:8000.

The script does these steps:

1. Creates `mindcare/.env` with a random `JWT_SECRET` and `FERNET_KEY` when the file is missing.
2. Creates the database tables and the 30 challenges.
3. Creates the demo user (`demo` / `123456`) when it is missing.
4. Starts uvicorn on `127.0.0.1:8000`.

Keep the terminal open. The server stops when you close the terminal or press `Ctrl+C`.

First-time setup, when `backend/.venv` does not exist:

```bash
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt    # Windows
backend/.venv/bin/python -m pip install -r backend/requirements.txt            # macOS / Linux
```

Options:

```bash
backend/.venv/Scripts/python.exe scripts/run_server.py --port 8001
```

If the app shows "Frontend build not found", `frontend/dist` is missing. Build it once with Node.js:

```bash
cd frontend
npm install
npm run build
cd ..
```

## Turn on a real AI provider (optional)

The app uses the offline coach by default (`LLM_PROVIDER=mock`). It needs no key and no internet. To use a real AI model, follow these steps.

1. Get an API key from a provider that has an OpenAI-compatible chat API. For OpenAI, sign in at https://platform.openai.com and create a key.
2. Open `mindcare/.env` in a text editor. If it is missing, run `scripts/run_server.py` once or run `scripts/generate_env.py` to create it.
3. Find the LLM lines and change them to:

```dotenv
LLM_PROVIDER=openai
LLM_API_KEY=your-real-key-here
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

   For another compatible provider, set `LLM_BASE_URL` and `LLM_MODEL` to that provider's values. Paste your key only into `mindcare/.env`. Never put a key in `.env.example`, in code, in a commit or in a chat message. `.env` is ignored by git.
4. Stop the server (`Ctrl+C`) and start it again with `scripts/run_server.py`. The app reads `.env` only at startup.
5. Open http://127.0.0.1:8000/health. `"llm_provider"` must show `"openai"`. If it shows `"mock"`, the key is empty or has only spaces, or the provider name is wrong. Check the server log for a warning.
6. Open the roleplay chat and send a message. The reply now comes from the real model. The extra AI safety check also turns on.

**When there is no key, the app stays on the offline coach:**

| Situation | What the app does |
|-----------|-------------------|
| `LLM_PROVIDER=openai` and `LLM_API_KEY=` (empty) or only spaces | Logs a warning and uses the offline mock coach. No network call. `/health` shows `"llm_provider":"mock"`. |
| `LLM_PROVIDER` is an unknown value | Logs a warning and uses the offline mock coach. |
| A provider call fails at run time (network error, timeout, bad key, empty reply, bad JSON) | Logs a warning and returns the offline mock reply for that call. The student can keep using the app. |

To turn the real provider off again: set `LLM_PROVIDER=mock` and clear `LLM_API_KEY=`, then restart the server.

## Check that it works

| Check | Command or URL | Good result |
|-------|----------------|-------------|
| Backend is up | http://127.0.0.1:8000/health | JSON with `"status":"ok"` |
| Web app is served | http://127.0.0.1:8000/ | The Welcome page of MindCare |
| API through `/api` | http://127.0.0.1:8000/api/health | Same health JSON |
| API docs | http://127.0.0.1:8000/docs | Swagger page with all endpoints |
| Login | Welcome → "I already have an account" → "Try the demo account" | Home page shows "Hello, demo" |

Command line check:

```bash
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/api/auth/login -H "Content-Type: application/json" -d '{"nickname":"demo","pin":"123456"}'
```

## Fix: "Cannot reach the server. Check that the backend is running and try again."

This message means the web page is open, but its request to the backend failed.

| Step | What to do |
|------|------------|
| 1 | Open http://127.0.0.1:8000/health. If it does not open, the backend is stopped. Start it with `scripts/run_server.py`. |
| 2 | If you opened http://127.0.0.1:5173 (Vite dev) or http://127.0.0.1:4173 (Vite preview), the backend on port 8000 must run as well. Vite sends `/api` calls to port 8000. |
| 3 | Open http://127.0.0.1:8000 instead. In one-server mode the app and the API run on the same port, so there is no proxy to fail. |
| 4 | If the port is in use, start on another port: `run_server.py --port 8001`, then open http://127.0.0.1:8001. |
| 5 | Reload the page or click the retry button after the backend is up. |

## Other common problems

| Message or symptom | Cause | Fix |
|--------------------|-------|-----|
| `npm` not found, or `Cannot find module 'node-gyp/bin/node-gyp.js'` | Node.js or npm is missing or broken. | Use `scripts/run_server.py` (no Node.js needed). Install Node.js 20+ only to change frontend files. |
| `JWT_SECRET is missing or too short` | `.env` is missing or incomplete. | Run `scripts/generate_env.py` (add `--force` to replace an existing file). |
| `FERNET_KEY is not set` or `is not a valid Fernet key` | `.env` has no valid key. | Run `scripts/generate_env.py --force`. Old encrypted journal text can then no longer be read. |
| `Frontend build not found` | `frontend/dist` is missing. | Run `npm run build` in `frontend/`, or use the Vite dev server. |
| `address already in use` | Another process uses port 8000. | Stop the old server, or use `--port 8001`. |
| Login fails for `demo` | Demo data was not seeded, or the password was changed. | Run `scripts/seed_data.py` from the `mindcare` folder. |
| Page shows old content after a frontend change | The build in `frontend/dist` is old. | Run `npm run build` in `frontend/`, then reload the page. |
| `/health` shows `"llm_provider":"mock"` after setting `LLM_PROVIDER=openai` | The key is empty, or the server was not restarted. | Put the key in `LLM_API_KEY=` in `mindcare/.env`, check for extra spaces, then restart the server. |
| AI replies stop and the log says "using mock fallback" | The provider call failed (network, timeout, quota or bad key). | The app keeps working with offline replies. Check the key, internet connection and `LLM_BASE_URL`, then try again. |

## Dev mode (hot reload)

Use this only when you change frontend code. It needs Node.js and npm.

Terminal 1, from `mindcare/backend`:

```bash
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Terminal 2, from `mindcare/frontend`:

```bash
npm run dev
```

Open http://127.0.0.1:5173. Vite forwards `/api` to `http://127.0.0.1:8000`.

To use another backend port: `VITE_API_TARGET=http://127.0.0.1:8001 npm run dev`.

One command for both (needs `npm` on PATH):

```bash
bash scripts/run_dev.sh
```

## Reset the demo data

```bash
backend/.venv/Scripts/python.exe scripts/seed_data.py
```

This keeps other accounts. It removes and rebuilds the `demo` account with dates relative to today.

## Run the checks

```bash
cd backend
.venv/Scripts/python.exe -m pytest                 # 131 tests
.venv/Scripts/ruff.exe check app tests ../scripts  # lint
```

```bash
cd frontend
npm test        # 5 smoke tests
npm run lint
npm run build
```

## Docker

Docker runs the API in one container and Nginx with the web app in another. Use `docker compose up --build` from `mindcare` with `JWT_SECRET` and `FERNET_KEY` in `.env`, then open http://localhost:8080. Docker was not available on the build machine, so this path is not verified. See the README Docker section.
