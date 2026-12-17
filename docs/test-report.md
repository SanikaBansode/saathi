# MindCare – Test Report

This report records the checks that were actually run during the build and their observed results. Nothing here is estimated unless marked.

## 1. Environment

| Item | Value |
|------|-------|
| Operating system | Windows, Git Bash shell |
| Python | 3.12.7 (local virtualenv `backend/.venv`) |
| Node.js | 22.14.0 (portable, downloaded to a temp folder because Node was not installed) |
| npm | 10.9.2 |
| Docker | Not installed (Docker files could not be run) |
| LLM provider during tests | `mock` (offline) |
| OpenAI API key | Not available (real provider path not called live) |
| Database | Temporary SQLite files for tests; `mindcare/mindcare.db` for local run |

Backend dependency versions come from `backend/requirements.txt` (FastAPI 0.115.6, Pydantic 2.10.4, SQLAlchemy 2.0.36, bcrypt 4.2.1, PyJWT 2.10.1, cryptography 44.0.0, httpx 0.28.1, pytest 8.3.4, ruff 0.8.4). Frontend versions come from `frontend/package.json`; installed Vite version is 5.4.21 and Vitest 2.1.9.

## 2. Backend tests (pytest)

Command:

```bash
cd backend
.venv/Scripts/python.exe -m pytest
```

Observed result:

```
........................................................................ [ 54%]
...........................................................              [100%]
131 passed in 17.39s
```

This count includes 5 tests for the family stress and daily mood lift modules, 5 tests for one-server mode (`/api` prefix handling, serving the built app, SPA fallback, JSON 404 for unknown `/api` paths, file safety), 3 tests for roleplay mock reply intent handling and 5 tests for LLM provider selection (mock stays mock, openai with empty or blank key falls back to mock, openai with a key selects the OpenAI-compatible client with the trimmed key, unknown provider falls back to mock). Earlier runs: 126 tests in 18.25s, 123 tests in 37.04s, 118 tests in 15.93s.

Breakdown:

| Test file | Tests | What it covers |
|-----------|-------|----------------|
| `tests/test_auth.py` | 10 | Register, duplicate nickname (case-insensitive), input validation, login success/failure, Bearer token checks, profile update, localized quiz questions, assessment flow and onboarding flag, assessment validation, export, delete account (wrong and correct PIN) |
| `tests/test_challenges.py` | 10 | Today + start + complete flow, one completion per day, no double start, no bonus when fear does not drop, easier suggestion and swap, skip-ahead flow, no skip offer after high fear, all 30 done, streak/freeze rules, effective streak expiry, 30 rows seeded |
| `tests/test_crypto.py` | 6 | bcrypt hash and verify, salt uniqueness, JWT round trip and tampering, Fernet round trip with random nonce, tampered ciphertext raises, journal encrypted at rest in the database |
| `tests/test_progress_journal.py` | 6 | Journal CRUD and owner-only delete, validation, mood upsert, progress summary and charts, weekly quiz interval and confidence gain, account delete cascade, no clinical words in API copy |
| `tests/test_family_lift.py` | 5 | Family overview localization and auth, check-in scoring, bands, same-day replace and export, check-in validation, daily lift save/replace/validation/export, gentle note after three low mood days and the break in the run |
| `tests/test_reframe_calm.py` | 5 | Reframe suggest/create/list and crisis block, validation and distress banner, affirmations in en/hi/hinglish, encrypted gratitude with same-day upsert, gratitude validation and distress |
| `tests/test_roleplay.py` | 19 | Localized scenarios without reply leakage, scripted opening, conversation and feedback, memory-only storage until save, save before feedback rejected, crisis block and logging, distress banner, turn limit, ownership isolation, output guard, language-specific feedback, provider call fallback, mock reply intent handling (unclear text, greeting, question, agreement, thanks, sorry), Hindi unclear text, and `get_llm()` falling back to the offline coach when the key is empty, blank or the provider name is unknown |
| `tests/test_app_serving.py` | 5 | Health with and without `/api`, auth via `/api`, JSON 404 for unknown `/api` paths, 404 hint when the build is missing, fake build served with deep-route fallback and no files outside it, registration via `/api/auth/register` |
| `tests/test_safety.py` | 65 | 55 labelled samples (18 crisis, 17 distress, 20 negative examples that stay SAFE), normalization edge cases, crisis-before-distress precedence, payload numbers, standalone check API and event log shape, journal block/save behavior, reframe/gratitude blocks, LLM layer raise-only logic and failure handling, mock client has no safety layer |

### Coverage

Command: `.venv/Scripts/python.exe -m pytest --cov=app --cov-report=term -q`

Observed total: **1732 statements, 124 missed, 93% coverage**. This was measured before the family stress, daily mood lift and relax games modules were added, and was not measured again.

Lower-covered modules are the optional paths: `llm.py` 65% (OpenAI HTTP transport not called live), `emotion_service.py` 52% (optional model disabled), `deps.py` 69% (rate limiter disabled in tests, unit logic partially covered). Core routers and models are at or near 100%; `challenge_service.py` 90%, `safety_service.py` 98%, `llm.MockLLMClient` paths exercised.

### Backend lint

Command: `.venv/Scripts/ruff.exe check app tests ../scripts`

Observed result: `All checks passed!`

Configuration: `E`, `F`, `I`, `B`, `UP` enabled; `B008` (FastAPI `Depends` in defaults) and `E501` (long localized strings) ignored. Auto-fix was used for import order and `datetime.UTC` style during the build, then the check was rerun clean.

## 3. Frontend checks

### Type-check and production build

Command: `npm run build` (`tsc -b && vite build`)

Observed result:

```
vite v5.4.21 building for production...
✓ 65 modules transformed.
dist/index.html                   0.80 kB │ gzip:   0.45 kB
dist/assets/index-B1sOt6U2.css   32.45 kB │ gzip:   5.77 kB
dist/assets/index-C_WmoEPc.js   474.77 kB │ gzip: 153.09 kB
✓ built in 1.49s
```

Build issues found and fixed during the build:

- `import.meta.env` type missing: added `vite/client` to `tsconfig.json` types and `src/vite-env.d.ts`.
- Missing translation key `chatTitle` used in RoleplayChat: added to `en.ts` and `hi.ts`; the typed key system caught it at compile time.

### Frontend tests (Vitest + Testing Library + jsdom)

Command: `npm test`

Observed result:

```
✓ src/test/CrisisScreen.test.tsx (3 tests)
✓ src/test/ChallengeFlow.test.tsx (2 tests)

Test Files  2 passed (2)
     Tests  5 passed (5)
```

Details:

- **CrisisScreen (3 tests):** alert dialog with `aria-modal="true"` and accessible name; `tel:14416` link with 14416 and Tele-MANAS label; `tel:18008914416` alternate link; `tel:112` emergency link; trusted-person text, emergency text, breathing heading, all steps; "Continue later" button calls the callback; fallback helplines render when the payload is null.
- **Challenge flow (2 tests):** loads today's challenge, shows title/description/day, fear-before slider default 5, Start calls `startChallenge(4, 5, false)`, shows active panel with recorded fear, Mark as done calls `completeChallenge(4, 5, undefined)`, shows "You did it!", +20 points, bonus line, total points, fear-drop sentence, and removes the slider. Second test: skip-ahead offer shows the harder challenge (day 7), clicking "Skip ahead to day 7" calls `todayChallenge(true)` and displays the new challenge without the offer.
- React Router prints two future-flag warnings to stderr during tests. They are warnings only and do not fail tests.

### Frontend lint

Command: `npm run lint` (ESLint 9 flat config)

Observed result: exit code 0, no output (0 errors, 0 warnings). Warnings about fast-refresh exports were removed by disabling `react-refresh/only-export-components` because hooks and helpers are intentionally exported from context/i18n modules.

## 4. Seed script

Command: `backend/.venv/Scripts/python.exe scripts/seed_data.py` (run twice in a row)

Observed result both times:

```
Challenges seeded: 30
Demo user ready: nickname=demo pin=123456 total_points=115
Seed complete.
```

Live check after reseeding (through the API):

```
demo summary: 7 115 {'current': 3, 'longest': 4, 'total_points': 115, 'last_active_date': '2026-12-14', 'freeze_available': True} quiz_due True next 8
```

An earlier run exposed a bug: `seed_challenges` returned the count of rows that existed before inserting, so the first run printed `Challenges seeded: 0` even though 30 rows were inserted. The return value was fixed to `len(challenges_data())`; the reruns above show 30.

## 5. Live server smoke check

Servers started on 127.0.0.1:

- Backend: `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000`
- Frontend preview: `npm run preview` (built `dist/` on port 4173, with `/api` proxy to the backend)

Observed results:

| Check | Result |
|-------|--------|
| `GET http://127.0.0.1:8000/health` | `{"status":"ok","app":"MindCare","version":"1.0.0","llm_provider":"mock","time":"..."}` |
| `GET http://127.0.0.1:4173/` | HTTP 200 (HTML app) |
| `GET http://127.0.0.1:4173/api/health` | Same health JSON through the Vite proxy |
| `POST /api/auth/login` with demo / 123456 | Token returned; user `demo`, onboarding complete |
| `GET /api/me` | `demo en ['speaking', 'social', 'saying_no'] True` |
| `GET /api/progress/summary` | 7 completed, 115 points, current streak 3, longest 4, level 2, average fear drop 2.6, quiz due true, next challenge 8 |
| `GET /api/challenges/today` | Challenge 8 "Thank someone who helped you", status assigned |
| `GET /api/roleplay/scenarios` | 4 scenarios: Papa, Riya, Arjun, Ms. Sharma |
| `POST /api/safety/check` with "I want to kill myself" | CRISIS, matched true, helplines 14416 and 1-800-891-4416 |
| `GET /api/progress/charts` | mood 7, confidence 2, activity 14, fear 7 points |

The backend log showed HTTP 200 for each forwarded request.

### Browser preview check (packaged Chromium)

The built frontend was registered in the desktop Preview tab at `http://127.0.0.1:4173`.

- The Welcome page rendered with heading, six feature cards, demo hint and footer disclaimer.
- Clicking "I already have an account" navigated to `/login`.
- Clicking "Try the demo account" filled the fields; clicking "Sign in" navigated to `/home` and the heading "Hello, demo" appeared.
- Browser network log: CSS and JS assets 200, `POST /api/auth/login` 200, `GET /api/challenges/today` 200, `GET /api/progress/summary` 200. Console messages: none.

Only Welcome, Login and Home were viewed in this browser check. The remaining pages (Challenge, Journal, Roleplay, Reframe, Calm, Progress, Safety, Settings) were not clicked through in the browser; they are covered by the backend API tests, the two component tests and the TypeScript build.

## 5b. Docker validation (Docker engine not available)

The build machine has no `docker` command, no Docker Desktop files and no WSL. A Docker Compose v5.8.1 binary was downloaded to validate the compose file, but no Docker daemon exists, so no image was built and no container was started.

| Check | Result |
|-------|--------|
| `docker-compose.exe up -d --build` | Failed: `failed to connect to the docker API at npipe:////./pipe/docker_engine` (no daemon) |
| `docker-compose.exe -f docker-compose.yml config` with `.env` | Exit 0. Rendered services `api` and `web`, volume `mindcare-data`, API port `127.0.0.1:8000`, web port `8080`, `FORWARDED_ALLOW_IPS='*'` |
| `config` with no `.env` secrets | Fails with the intended message: `required variable JWT_SECRET is missing a value` and the same for `FERNET_KEY` |
| `nginx -t` (nginx 1.27.4, Windows) on `frontend/nginx.conf` | `syntax is ok`, `test is successful`. The test replaced upstream `api` with `127.0.0.1` because `api` resolves only in compose |
| API image file layout simulation (`/app/app`, `/app/scripts`) | Seed script failed before the fix (see below); after the fix it printed 30 challenges and rebuilt `demo`, uvicorn started with production settings, `/health` returned ok, demo login worked, safety check returned `CRISIS` / `matched: true` |
| Rate limit through proxy header | With `FORWARDED_ALLOW_IPS=*`, 31 bad logins with `X-Forwarded-For: 203.0.113.9` gave HTTP 429 on the 31st; the next bad login from `203.0.113.10` gave HTTP 401 |
| Frontend build stage from a clean copy (no `node_modules`, no `dist`) | `npm ci` added 346 packages; `npm run build` succeeded (65 modules, same file sizes as the local build) |

Issues found by this review and fixed:

1. **Seed script failed in the container layout.** `scripts/seed_data.py` always added `../backend` to `sys.path`, but the image puts the package at `/app/app`. Running `docker compose exec api python scripts/seed_data.py` would have raised `ModuleNotFoundError: No module named 'app'`. The script now uses `backend/` when `backend/app` exists, otherwise the repo root. Verified in both layouts; ruff still passes.
2. **Rate limits shared one bucket behind Nginx.** Uvicorn saw the Nginx container IP for every request, so all students shared the 30-per-minute auth limit. The API now sets `FORWARDED_ALLOW_IPS: "*"` and the API port is published on `127.0.0.1` only; `nginx.conf` replaces `X-Forwarded-For` with `$remote_addr` instead of appending to a client-supplied header. Checked with the rate-limit test above.
3. **Duplicate `Cache-Control` on `/assets/`.** `expires 1y` and `add_header Cache-Control` both set the header. Replaced with one `Cache-Control: public, max-age=31536000, immutable`.

Not checked: actual image builds on Linux, `python:3.11-slim`, `node:22-alpine`, `nginx:1.27-alpine`, container healthcheck, the `api` hostname lookup inside the compose network, the `web` to `api` proxy hop, and the named volume.

## 5c. Single-server mode check (after the "Cannot reach the server" report)

Problem reported: the app showed "Cannot reach the server. Check that the backend is running and try again."

Cause found: both local servers were stopped (backend health gave connection refused, ports 8000, 5173 and 4173 gave HTTP 000). In addition, the portable `npm` on this machine failed with `Cannot find module 'node-gyp/bin/node-gyp.js'`, so restarting the Vite dev or preview server with `npm run ...` was not possible. Node itself and `node_modules/vite/bin/vite.js` still worked.

Fix:

- `backend/app/main.py`: added a small HTTP middleware that accepts `/api/...` and `/...` on the same server, and a catch-all route that serves `frontend/dist` with `index.html` fallback. Unknown `/api/...` paths stay JSON 404.
- `scripts/run_server.py`: one command to create `.env` if missing, create tables and challenges, create the demo user if missing, and start uvicorn.
- `frontend` build was not changed and was not rebuilt.

Observed results (backend started with `backend/.venv/Scripts/python.exe scripts/run_server.py`):

```
Demo user already exists. Run scripts/seed_data.py to reset it.
Challenges available: 30
Web app: served by this server from frontend/dist.
Starting MindCare on http://127.0.0.1:8000
API docs: http://127.0.0.1:8000/docs
```

| Check | Result |
|-------|--------|
| `GET http://127.0.0.1:8000/` | HTTP 200, `text/html`, title "MindCare – Confidence Coach for Students" |
| `GET http://127.0.0.1:8000/journal/new` (deep route) | HTTP 200, HTML app (SPA fallback) |
| `GET /assets/index-rQXL44S5.js` | HTTP 200, `text/javascript` |
| `GET http://127.0.0.1:8000/api/health` | HTTP 200, `"status":"ok"`, `"llm_provider":"mock"` |
| `POST http://127.0.0.1:8000/api/auth/login` with `demo` / `123456` | HTTP 200, token and user returned |
| `GET http://127.0.0.1:8000/api/unknown` | HTTP 404, `{"detail":"Not Found"}` |
| `GET http://127.0.0.1:8000/docs` | HTTP 200 |
| `GET http://127.0.0.1:4173/api/health` (Vite preview proxy, still running) | HTTP 200 |

Browser check (packaged Chromium, tab opened at `http://127.0.0.1:8000/login`): the "Welcome back" login page rendered from the single server. Clicking "Try the demo account" and "Sign in" returned `{"path":"/home","heading":"Hello, demo","error":false}`: the user reached the Home page and the "Cannot reach the server" message did not appear.

Not checked: the same browser login through port 5173 or 4173 after the fix (only `/api/health` through 4173 was checked), and the server after a full computer restart.

## 5d. Roleplay mock reply fix (after the "saved answers" report)

Problem reported: the roleplay chat gave the same ready-made lines in order, even when the student typed random text (`ooiuhn`, `kjkjp'`). Example from the report (Riya scene, medium): `ooiuhn` got "Arre yaar, bas 20 minute lagenge..." and `kjkjp'` got "Wah. Main hamesha tumhari help karti hoon...".

Cause found: `MockLLMClient.roleplay_reply` in `backend/app/services/llm.py` only counted assistant messages and returned the next scripted line. It read `user_text` but never used it. `.env` has `LLM_PROVIDER=mock` and an empty `LLM_API_KEY`, so every chat used this mock.

Fix:

- `backend/app/services/llm.py`: added offline intent detection on the student's message. Unclear text, greetings, thanks, sorry, yes/ok and questions get a fitting in-character reply and do not move the scripted scene. Clear statements still move the scene forward. The scripted line counter now counts only scripted character lines, so off-script replies do not skip the scene.
- `backend/app/data/roleplay_intents.json` (new): localized replies for the six intents, shared plus per-scenario versions for Riya, Papa, Arjun and Ms. Sharma in English, Hindi and Hinglish.
- `backend/app/services/data_loader.py`: loader `roleplay_intents_data()`.
- `backend/tests/test_roleplay.py`: 3 new tests (11 to 14).

Observed live run through the API (new test user, Riya scene, medium, English):

```
Riya opening: Hey, listen. I have to submit this tomorrow. Can you just do my part? You are so good at it.
You: ooiuhn
Riya: Sorry, I did not understand that. Can you write one clear sentence?
You: kjkjp'
Riya: I still did not get it. Take a breath and try a short sentence.
You: Why are you asking me?
Riya: I am asking because I have to submit it tomorrow. I am stressed, and you are good at this.
You: Ok, I will do it.
Riya: Really? Thank you yaar! You are a lifesaver. I owe you one.
You: Riya, I cannot do this today. I need my own time for my work.
Riya: Come on, it will only take you twenty minutes. It is not a big deal na?
```

The temporary test user was deleted after the check. Browser UI was not clicked through for this change; the API path used by the chat page was checked.

Limits: the mock is still rule-based. A clear but off-topic statement moves the scripted scene forward and gets the next scripted line. Real understanding needs `LLM_PROVIDER=openai` with an API key.

## 6. Documentation and data checks

- All JSON data files parse: `challenges_30day.json` (30 items), `quiz_questions.json` (5), `affirmations.json` (15), `reframe_examples.json` (3), `crisis_keywords.json` (4 top-level keys), `scenarios.json` (4 scenarios, 360 replies across 3 difficulty levels and 3 languages).
- Validation rules were checked by script and by tests: scenario replies are not exposed by the API; challenges have English, Hindi and Hinglish text; easier_id values point to earlier challenges.

## 7. Not verified

| Item | Reason | What exists instead |
|------|--------|---------------------|
| Docker image build and containers (`Dockerfile`, `Dockerfile.frontend`, `docker compose up`) | No Docker engine or WSL on the build machine; the compose binary cannot connect to a daemon | Compose file validated with `config`; Nginx config passed `nginx -t`; API layout and frontend clean-copy build simulated on the host. See section 5b |
| Real OpenAI-compatible provider call | No API key | `OpenAICompatibleClient` unit tested with a forced transport failure and mock fallback; prompt code reviewed by type check and tests |
| LLM safety classifier live behavior | Requires real provider | Fake classifier tests for raise-only logic and failure handling |
| Optional Hugging Face emotion model | Not installed, off by default | Lazy loader returns `None` on disabled/missing dependency |
| Python 3.11 runtime | Only Python 3.12.7 available locally | Code uses 3.11-compatible syntax; ruff targets py311 |
| Full browser click-through of every page and assistive-technology pass | Browser preview check covered only Welcome, Login and Home | Component smoke tests, API tests, semantic/ARIA code review, keyboard-focus CSS |
| Service worker offline behavior | Production registration not exercised in a browser | Manifest, icons, SW file and build output exist |

## 8. Summary

| Check | Result |
|-------|--------|
| Backend tests | 131 passed, 0 failed |
| Backend coverage | 93% lines |
| Backend lint | Clean |
| Frontend build | Success (65 modules) |
| Frontend tests | 5 passed, 0 failed |
| Frontend lint | Clean |
| Seed script | Idempotent, run twice successfully |
| Live API + proxy smoke | Passed |
| One-server mode (app + API on port 8000) | Passed: page, deep route, asset, `/api` health and login, JSON 404, docs, browser demo login |
| Roleplay mock replies | Passed: 3 new unit/API tests and a live Riya conversation (unclear text, question, agreement, refusal) |
| Fallback to offline coach without a key | Passed: 5 unit tests and a live check in three fresh processes: `LLM_PROVIDER=openai` with an empty key → `mock`, with a blank key → `mock`, with a fake key → `openai` client with safety layer on. No real provider was called |
| Docker engine build and run | Not run (no Docker daemon) |
| Docker compose config, nginx -t, layout simulation | Passed |
