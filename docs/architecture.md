# MindCare – Architecture

## 1. Overview

MindCare is a two-tier web application:

- **Backend:** FastAPI (Python) exposing JSON endpoints under the root path, for example `/auth/login`, `/challenges/today`. The frontend reaches these through `/api/...`. A small HTTP middleware removes the `/api` prefix, so both paths work on the same server.
- **Frontend:** React single-page app built with Vite and TypeScript, styled with Tailwind CSS, using React Router and Chart.js. Served by Vite in development, by the FastAPI server from `frontend/dist` in one-server mode, and by Nginx in Docker.

SQLite stores all persistent data. The 30-challenge catalogue and other static content come from JSON files under `backend/app/data/`. The LLM adapter defaults to an offline mock client.

## 2. Component map

```
mindcare/
├── backend/app/
│   ├── main.py              FastAPI app, CORS, /api prefix middleware, lifespan (validate secrets, init DB,
│   │                        seed challenges), /health, static app from frontend/dist with SPA fallback
│   ├── config.py            Pydantic settings from environment + mindcare/.env + backend/.env
│   ├── db.py                Engine, SessionLocal, Base, get_db, init_db, SQLite foreign_keys pragma
│   ├── deps.py              Bearer token -> User, sliding-window RateLimiter, rate limit dependency factory
│   ├── security.py          bcrypt PIN hash/verify, JWT create/decode, Fernet encrypt/decrypt, startup validation
│   ├── models/              User, Assessment, Challenge, UserChallenge, JournalEntry, RoleplaySession, Reframe,
│   │                        Streak, MoodCheckin, SafetyEvent, GratitudeNote
│   ├── schemas/models.py    All Pydantic request/response models and validators
│   ├── routers/             auth, users, quiz, challenges, journal, roleplay, reframe, calm, progress, safety
│   ├── services/
│   │   ├── data_loader.py   Cached JSON loading and localization helpers
│   │   ├── safety_service.py Keyword check, normalization, payload builder, evaluate (keyword + LLM), event log
│   │   ├── llm.py           LLMClient interface, MockLLMClient, OpenAICompatibleClient, get_llm()
│   │   ├── challenge_service.py Daily assignment, start/complete, easier variant, skip-ahead, history
│   │   ├── streak_service.py Streak, freeze week, points, effective streak
│   │   ├── progress_service.py Summary and chart series
│   │   ├── roleplay_store.py In-memory ActiveSession store
│   │   ├── emotion_service.py Optional Hugging Face emotion hint (disabled by default)
│   │   ├── seed_service.py  Idempotent challenge upsert
│   │   └── user_service.py  user_out with onboarding flag; full export with decryption
│   └── data/                challenges_30day.json, quiz_questions.json, affirmations.json,
│                            reframe_examples.json, crisis_keywords.json, scenarios.json,
│                            roleplay_intents.json, family_checkin.json, family_scripts.json, lift_actions.json
├── backend/tests/           conftest.py + 9 test modules (131 tests)
├── frontend/src/
│   ├── api/                 types.ts (all API shapes), client.ts (fetch wrapper + endpoints)
│   ├── hooks/useAuth.tsx    Auth context: token in localStorage, user, login/register/logout/update
│   ├── i18n/                en.ts (source of keys), hi.ts (typed Record of all keys), index.tsx (context + t)
│   ├── components/          Layout (nav, language select, bottom nav, disclaimer), CrisisScreen, SafetyBanner,
│   │                        FormControls (MoodPicker, FearSlider), Feedback (loading/error/heading), PublicOrProtected
│   ├── pages/               16 route pages
│   └── test/                setup.ts + CrisisScreen.test.tsx + ChallengeFlow.test.tsx
├── scripts/                 run_server.py (API + app on one port), generate_env.py, seed_data.py, run_dev.sh
├── Dockerfile               API image (python:3.11-slim)
├── Dockerfile.frontend      Node 22 build -> Nginx 1.27
└── docker-compose.yml       api + web services, named volume
```

## 3. Request flow

1. The browser calls `fetch('/api/...')` with an optional `Authorization: Bearer <token>` and JSON body.
2. **One-server mode:** FastAPI receives `/api/...` directly, the middleware removes the `/api` prefix, and the same server returns the built app from `frontend/dist` for all other paths (with `index.html` as the fallback for client-side routes). **Development:** Vite proxies `/api` to `http://127.0.0.1:8000` and removes `/api`. **Production (Docker):** Nginx location `/api/` proxies to `http://api:8000/`.
3. FastAPI matches the route. For protected routes, `Depends(get_current_user)` decodes the JWT, loads the user row, and raises 401 when invalid.
4. Pydantic validates the body and query parameters; validation failures return 422 with a list of messages.
5. The router calls a service. Async routes (journal, roleplay, reframe, calm, safety) may await the LLM adapter.
6. Errors use `HTTPException` and return `{"detail": "message"}`. Configuration errors (`RuntimeError`) return HTTP 500 `{"detail": "..."}`.
7. The frontend client throws `ApiError(status, message)`. On 401 it clears the token and fires `mindcare:unauthorized`, which signs the user out. When `fetch` itself fails (backend down), it throws status 0 with "Cannot reach the server...". See [runbook.md](runbook.md).

### Route map (backend)

| Prefix | Router | Auth |
|--------|--------|------|
| `/auth` | `routers/auth.py` | Public (rate limited by IP) |
| `/me` | `routers/users.py` | Bearer |
| `/quiz/questions`, `/assessments` | `routers/quiz.py` | Bearer |
| `/challenges` | `routers/challenges.py` | Bearer |
| `/journal`, `/mood` | `routers/journal.py` | Bearer |
| `/roleplay` | `routers/roleplay.py` | Bearer (rate limited per user) |
| `/reframes` | `routers/reframe.py` | Bearer |
| `/calm` | `routers/calm.py` | Bearer |
| `/progress` | `routers/progress.py` | Bearer |
| `/safety/check` | `routers/safety.py` | Bearer |
| `/health` | `main.py` | Public |

## 4. Data model

Eleven tables: `users`, `assessments`, `challenges`, `user_challenges`, `journal_entries`, `roleplay_sessions`, `reframes`, `streaks`, `mood_checkins`, `safety_events`, `gratitude_notes`. Every user-owned table has `user_id` with `ON DELETE CASCADE`, and SQLite enables foreign keys on each connection. The ER diagram is in [WORKFLOW.md](../WORKFLOW.md) Part 7.

Notable fields:

- `users.nickname` unique; `users.pin_hash` bcrypt; `users.goals` JSON list.
- `challenges` stores localized English, Hindi and Hinglish titles/descriptions and a self-referencing `easier_id`.
- `user_challenges.status` is one of `assigned`, `active`, `completed`, `skipped`. A user can have several rows with the same `assigned_date` when they swap targets or skip ahead.
- `journal_entries.text_encrypted` and `gratitude_notes.items_encrypted` hold Fernet ciphertext.
- `roleplay_sessions.feedback_json` stays null until the student saves; `saved` is false until then.
- `streaks` is one row per user keyed by `user_id`; `freeze_used_week` stores an ISO week key such as `2026-W03`.
- `safety_events` has only id, user_id, created_at, level, source.

## 5. Security architecture

| Concern | Mechanism |
|---------|-----------|
| PIN storage | bcrypt with per-PIN salt; never returned by any endpoint or export. |
| Session | JWT HS256, `sub` = user id, `exp` from `JWT_EXPIRE_MINUTES`; `decode_access_token` returns `None` on any error. |
| Authorization | Every user-owned query filters by `user_id` from the token. Another user's resource returns 404. |
| Secrets | `JWT_SECRET` (>=16 chars) and `FERNET_KEY` validated at startup; `.env` ignored by git. |
| Encrypted text | Fernet (AES-128-CBC + HMAC) in `security.py`; random nonce per encryption; tampered ciphertext raises `RuntimeError`. |
| Input limits | Pydantic max lengths on all text fields (journal 5000, roleplay message 2000, reframe fields 1000, gratitude item 200, note 500). |
| Rate limits | In-memory sliding window: auth 30/min/IP, roleplay 60/min/user; HTTP 429 with `Retry-After`. |
| CORS | Explicit origin list from `CORS_ORIGINS`. |
| Output safety | Keyword check on every LLM roleplay reply; crisis payloads force a blocking screen. |
| SQL injection | SQLAlchemy ORM queries with bound parameters only. |

## 6. Configuration and startup

`Settings` reads environment variables, then `mindcare/.env`, then `mindcare/backend/.env`. The lifespan runs once on startup:

1. `validate_security_settings()` – raises a clear `RuntimeError` if `JWT_SECRET` is missing/short or `FERNET_KEY` is missing/invalid.
2. `init_db()` – creates all tables (no migrations are needed for the demo; Alembic is listed as a dev dependency).
3. `seed_challenges(db)` – upserts the 30 challenge rows in two passes so `easier_id` foreign keys always resolve.

## 7. Frontend architecture

- **State:** two contexts. `I18nProvider` holds the UI language (`localStorage` key `mindcare_lang`) and `t()`. `AuthProvider` holds the user, calls `/me` on load when a token exists, and syncs the UI language with the server profile.
- **Routes:** public `/`, `/register`, `/login` use `PublicShell`; all other routes are children of `ProtectedRoute`, which shows a loading card, redirects to `/login` when signed out, and wraps pages in `Layout`.
- **Navigation:** desktop header shows all sections; mobile shows a fixed bottom bar with Home, Challenges, Journal, Roleplay and Calm, with the remaining tools available as Home quick links and on the desktop header. Safety ("Get help") is always one tap away on Home and in the footer link on banners.
- **API errors:** `ApiError.message` is shown in `ErrorNotice` with an optional retry button. Validation errors are joined into a readable line.
- **Charts:** Chart.js components registered once in `Progress.tsx`; responsive, fixed-height containers, `prefers-reduced-motion` respected by global CSS.
- **PWA:** `public/manifest.webmanifest`, `public/icons/icon.svg` and `icon-maskable.svg`, `public/sw.js` (cache-first for static assets, network-first for navigation, never caches `/api`). Registered only when `import.meta.env.PROD`.

## 8. Deployment view

### Local one-server mode

```
Browser ──▶ Uvicorn / FastAPI (127.0.0.1:8000)
              ├── /api/...     -> API routes (prefix removed by middleware)
              ├── /docs, /health
              └── everything else -> frontend/dist files, else index.html
                                    SQLite file mindcare/mindcare.db
```

Started with `scripts/run_server.py`. No Node.js and no proxy are needed at run time.

### Docker

```
Browser ──▶ Nginx (web:80 -> host 8080)
              ├── /            -> /usr/share/nginx/html (React build, SPA fallback)
              └── /api/        -> http://api:8000/
                                    FastAPI + Uvicorn
                                    └── SQLite file on volume /data/mindcare.db
```

Notes for a real deployment:

- Rate limits and roleplay sessions are in process memory; run one API worker or move them to a shared store (Redis/database) before scaling.
- Put TLS in front of Nginx and set `APP_ENV=production`.
- Generate fresh `JWT_SECRET` and `FERNET_KEY`; keep `FERNET_KEY` stable or stored secrets cannot be decrypted.
- Back up the SQLite volume file, or switch `DATABASE_URL` to Postgres with an appropriate driver.
