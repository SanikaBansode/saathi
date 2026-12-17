# MindCare – Design Decisions

Each decision below records what was chosen, why, and what it affects. All decisions were made during the build without asking extra questions.

## D1 – Folder and stack layout

**Decision:** All project files live under `mindcare/` with `backend/`, `frontend/`, `scripts/`, `docs/` and root documentation. The backend is FastAPI + SQLAlchemy + SQLite; the frontend is React 18 + Vite + TypeScript + Tailwind + React Router + Chart.js.

**Why:** This matches the requested structure and keeps backend and frontend independent. Vite gives a fast dev server and a typed build. SQLite needs no database server for a hackathon demo.

## D2 – Python 3.12 locally, 3.11 in Docker

**Decision:** The build machine has Python 3.12.7 and no 3.11. All local tests ran on 3.12.7. The Dockerfile uses `python:3.11-slim` as requested.

**Why:** Python 3.11 was not available. The code uses only features present in both 3.11 and 3.12 (`from __future__ import annotations`, `datetime.UTC` via ruff autofix on 3.11+). Docker was not run, so the 3.11 image is unverified.

## D3 – Database URL default

**Decision:** `DATABASE_URL` defaults to an absolute SQLite path next to the repo (`mindcare/mindcare.db`), built from `config.py` paths, not from the current working directory.

**Why:** The seed script, tests and uvicorn can run from different folders. An absolute default prevents accidentally creating a second empty database. `.env` or environment variables can override it (docker-compose uses `/data/mindcare.db`).

## D4 – Secrets management

**Decision:** `JWT_SECRET` and `FERNET_KEY` have no defaults. `scripts/generate_env.py` creates `.env` with random values. The backend checks both at startup and refuses to start with a clear error if they are missing or invalid. `.env.example` has blank secrets with generation commands. Tests set environment variables to fresh random values before importing the app.

**Why:** No hard-coded secrets, and no silent fallback to a weak key. Fernet keys must be valid, so an invalid value fails with an instruction to regenerate.

## D5 – Data model additions

**Decision:** Beyond the basic tables, the schema adds `title_hinglish` and `description_hinglish` on `challenges`; a `gratitude_notes` table (encrypted items); a `mood_checkins` table with one row per user per day; and `created_at` on `user_challenges`.

**Why:** Hinglish challenge variants are required by the product brief, so they need columns. Gratitude is encrypted text, so it gets its own table rather than reusing journal rows. Mood check-ins need their own history for charts. `created_at` helps ordering when several challenge rows share a date.

## D6 – Extra endpoints beyond the required list

**Decision:** Three small additions:

- `PATCH /me` to update `language` and `goals` after onboarding.
- `GET /calm/gratitude` to show today's saved gratitude note.
- `DELETE /me` takes `{ "pin": "..." }` in the body.

**Why:** The brief requires settings for language/goals and a gratitude saved state, and deleting an account should confirm identity with the PIN. Required endpoints keep their specified method and path. The API docs list the extras clearly.

## D7 – Auth response and onboarding flag

**Decision:** Register and login return `{ access_token, token_type, user }` where `user.onboarding_complete` is true when at least one assessment exists. Nicknames are unique case-insensitively. Login failures are generic 401.

**Why:** The frontend needs to know whether to send a student to the quiz or to Home. Case-insensitive uniqueness avoids confusing "Demo" and "demo". Generic login errors do not reveal which nicknames exist.

## D8 – Language behavior

**Decision:** Supported languages are `en`, `hi` and `hinglish`. The UI dictionary exists for English and Hindi; Hinglish uses the English UI strings. Backend content (challenges, roleplay scenarios/replies, affirmations, reframe examples, quiz, safety payloads, mock feedback) follows the user's language, including Hinglish.

**Why:** Translating every menu twice (Hindi and Roman Hindi) adds a lot of duplicate text for little value; the brief says Hinglish applies mainly to AI replies and challenge variants. The UI language selector updates both local UI state and the user's server profile.

## D9 – Challenge engine rules

**Decision:**

- One daily target. `GET /challenges/today` assigns the first unhandled challenge (ordered by day) on first call, or reuses today's row.
- Handled = `completed` or `skipped`.
- `POST /challenges/{id}/start` accepts only today's target, the next unhandled challenge when no row exists, or today's target's easier variant.
- The easier variant can repeat an earlier challenge. Choosing it marks today's target skipped.
- An easier suggestion appears when `fear_before >= 8` and `easier_id` exists.
- Points = base points + 5 when `fear_after < fear_before`.
- One completion per day; a repeat returns 409.
- Skip-ahead offer: last 3 completed challenges all had `fear_after <= 3`, plus a later unhandled challenge at least one level higher than today's target. Accepting marks today's unfinished row and all unhandled challenges before the target as skipped, and assigns the target for today (still needing start/fear rating).
- Completing all 30 returns `challenge: null` with `message: "all_done"`.

**Why:** This keeps the daily flow simple and safe: the student always rates fear before starting. Allowing the easier variant to repeat is what makes the adaptive feature reachable, because earlier challenges are normally already handled by the time a later target appears. Skipping to a later level still requires the normal start/complete steps so the data stays consistent.

## D10 – Streak and freeze-day rules

**Decision:** Activity is recorded only on the day a challenge is completed. Same-day repeat activity does not change the streak. Gap 1 increments. Gap 2 increments and uses the weekly freeze if `freeze_used_week` differs from the new activity's ISO week. Any other gap resets to 1. `effective_streak` returns 0 when the displayed day is more than 2 days after the last activity, or 2 days after with that week's freeze already used. `longest_streak` is the maximum reached.

**Why:** This implements the requested "one freeze day per week" behavior in a deterministic, testable way using ISO week keys. Recording activity only on challenge completion keeps points and streak linked to visible progress.

## D11 – Roleplay storage and session behavior

**Decision:**

- `roleplay_sessions` rows are created at start with metadata only (`scenario_id`, `difficulty`, `started_at`, `saved=false`, `feedback_json=null`).
- Chat messages and pending feedback live in an in-memory store keyed by session id and user id.
- Messages and feedback are written to the database only when `POST /roleplay/{session_id}/save` is called, and only the feedback summary is saved.
- `max_turns = 10` including the character's opening line (at most 9 student messages). When reached, the session ends and further messages return 409.
- Mock replies are selected by the number of assistant messages already in the chat, so the opening line is index 0.
- On CRISIS the student's message is not added to history and not sent to the character.
- On DISTRESS the message continues with a support banner.
- All LLM replies pass a keyword output guard; unsafe replies are replaced.
- Provider errors fall back to the mock client per call.

**Why:** This matches the privacy promise that roleplay transcripts are not stored. Keeping sessions in memory is simple for one server and fits a demo. Falling back to mock keeps the feature usable when a provider is down. The output guard prevents the model from showing unsafe language.

## D12 – LLM adapter design

**Decision:** One abstract interface with async high-level methods (`roleplay_reply`, `roleplay_feedback`, `suggest_balanced_thought`, `classify_safety`) and flags `is_mock` and `supports_safety`. `MockLLMClient` is selected by default. `OpenAICompatibleClient` uses httpx to call `{LLM_BASE_URL}/chat/completions`, expects JSON feedback, and strips Markdown code fences. If `LLM_PROVIDER=openai` but no key is set, the app logs a warning and stays on mock.

**Why:** High-level methods keep prompts inside the adapter and make the mock a true drop-in replacement. Mock safety returns SAFE and sets `supports_safety=False`, so the keyword layer is the only layer in offline mode. Real API behavior was not tested live because no key was available; fallback behavior is tested with a forced failure.

## D13 – Safety service rules

**Decision:**

- Keyword lists live in JSON and include English, Hindi and Hinglish. Every list is checked for every message.
- Normalization: lowercase, unify apostrophe variants, keep letters/digits/Devanagari, replace other punctuation with spaces, collapse spaces. Latin phrases match with word-boundary lookarounds; Devanagari phrases match as substrings.
- CRISIS is checked before DISTRESS.
- Optional LLM layer runs only when `supports_safety` is true; exceptions or unknown answers count as SAFE; the final level is the higher of the layers; the LLM can raise `matched` to true but not lower the level.
- Blocking responses for journal/reframe/gratitude return HTTP 200/201 with `blocked: true`, the blocked content as `null`, and the `safety` payload. Roleplay returns `blocked: true` with `reply: null` and unchanged messages.
- DISTRESS content is saved/answered with a banner.
- Only non-SAFE events are logged, with level, source, user id and time. No text column exists.
- Output guard uses the keyword-only `check()` so it works in every mode.
- Crisis phrases include second-person self-harm instructions ("kill yourself", "you should die") so the output guard catches harmful model replies. Distress phrases exclude ordinary tiredness ("bahut thak gaya hoon") to avoid false positives on normal exam-week messages.

**Why:** Returning 200 with `blocked` lets the frontend show a calm full-screen support dialog instead of a red error. Word boundaries avoid idioms like "this exam is killing me". Excluding generic tiredness and including negative examples reduces false alarms, which matter for trust in a student app.

## D14 – Reframe, calm and progress details

**Decision:**

- `GET /reframes` returns `{ items, examples }` with examples localized to the user's language.
- `POST /reframes/suggest` blocks on CRISIS and returns `blocked: true`.
- Affirmations are chosen at random from 15 items; language comes from the query parameter or user profile.
- Gratitude accepts 1–3 items of up to 200 characters. Saving again on the same day replaces today's note. Items are stored as encrypted JSON.
- `POST /mood` upserts today's mood.
- Progress charts return: `mood` (last 30 days, value 1–5), `confidence` (all assessments with category scores), `activity` (last 14 days, completed count per day) and `fear` (before/after for completed challenges). The dashboard draws three charts (confidence line, mood line, activity bar) and shows fear before/after as a text list for accessibility.
- `quiz_due` is true when there is no assessment or the latest is 7 or more days old.

**Why:** Three charts were requested; a fourth visual would add clutter, so fear is shown as text values beside the numbers. Upserting mood and gratitude for the day keeps daily data clean and idempotent.

## D15 – Frontend architecture

**Decision:**

- Plain `fetch` wrapper in `src/api/client.ts` with `ApiError`, token in `localStorage` under `mindcare_token`, `/api` base path, and a `mindcare:unauthorized` window event on 401. No extra HTTP library.
- Vite dev and preview proxy `/api` → `http://127.0.0.1:8000` and strip the prefix. Nginx does the same in Docker.
- React context for auth and i18n. Typed translation keys (`TranslationKey` from `en.ts`; `hi.ts` is typed as `Record<TranslationKey, string>`) so a missing translation fails the TypeScript build.
- Routes: `/` Welcome, `/register`, `/login`, `/quiz`, `/goals`, `/home`, `/challenge`, `/journal`, `/journal/new`, `/roleplay`, `/roleplay/chat/:sessionId`, `/reframe`, `/calm`, `/progress`, `/safety`, `/settings`. `/roleplay/feedback` is shown inside the chat page after ending, because the pending feedback lives in the chat session.
- CrisisScreen is a fixed full-screen `role="alertdialog"` with `aria-modal`, auto-focus on the main helpline, big tap targets, `tel:` links, non-colour labels and `prefers-reduced-motion` support. The "Continue later" action navigates away or clears the blocked form.
- No external UI component library; Tailwind classes give the calm blue/green/lavender palette, large 48px+ targets, rounded cards and gentle fade/breathe animations.
- PWA: web manifest, SVG icons (`any` and `maskable`), and a small service worker caching the app shell and static files only. API requests are never cached. The service worker registers only in production builds.

**Why:** These choices keep the bundle small, keep types honest across languages, and make the safety screen easy to test and audit.

## D16 – Accessibility choices

**Decision:** Semantic landmarks (`header`, `nav`, `main`, `footer`), skip link, one `h1` per page, fieldsets and legends for radio/checkbox groups, visible `focus-visible` rings, labels on all inputs, `aria-pressed` on mood buttons, `aria-live` for async messages, chart canvases with `role="img"` and `aria-label` plus screen-reader-only data lists, and text labels next to every icon, emoji or colour. Validation messages are shown in `role="alert"` blocks.

**Why:** Students using keyboards, screen readers or low-contrast displays should be able to use every tool, especially the crisis screen.

## D17 – Testing strategy

**Decision:**

- pytest uses a temporary SQLite file, random test secrets, `RATE_LIMIT_ENABLED=false`, and cleans every table except `challenges` after each test. `TestClient` runs the real FastAPI app and lifespan.
- Multi-day challenge and streak logic is tested directly through services with explicit dates, so tests never depend on the real calendar or sleep.
- Safety has 55 labelled samples (18 crisis, 17 distress, 20 negative examples that must stay SAFE) plus API, event-log and LLM-layer tests.
- A fake LLM class tests layer 2; a forced failing transport tests the OpenAI-compatible client fallback.
- Frontend uses Vitest + Testing Library + jsdom with a mocked `api` module for the challenge flow and component tests for CrisisScreen.
- Tests were run with the portable Node 22.14.0 downloaded to the temp folder because Node was not installed on the build machine.

**Why:** The suite must be fast, deterministic and meaningful for hackathon judging, and must not depend on external services.

## D18 – Seed data and demo user

**Decision:** `scripts/seed_data.py` upserts 30 challenges and rebuilds the user `demo` (PIN `123456`) with dates relative to today: 7 completed challenges in weeks before, 3-day current streak (longest 4), 2 assessments (21 and 7 days ago), 7 mood check-ins, 3 encrypted journal entries, 1 reframe, 1 saved roleplay summary, 1 gratitude note. Running it again removes and recreates the demo user. Challenges are seeded automatically at app startup as well.

**Why:** A demo needs visible charts, a streak and content in every section. Relative dates keep the demo fresh whenever it is seeded. Rebuilding only the demo user keeps the script safe to rerun without touching other accounts.

## D19 – Lint and formatting rules

**Decision:** ruff selects `E`, `F`, `I`, `B`, `UP` with `B008` and `E501` ignored. ESLint 9 flat config uses the recommended JS and TypeScript rules plus React Hooks rules; the React Refresh export rule is disabled because hooks, i18n helpers and constants are intentionally exported beside components.

**Why:** Long localized strings and FastAPI `Depends` defaults are normal in this code base and should not fail lint. All other lint rules pass cleanly.

## D20 – Docker files kept simple and marked unverified

**Decision:** Two images: root `Dockerfile` for the API and `Dockerfile.frontend` for the Nginx-served React build. `docker-compose.yml` runs `api` and `web`, maps 8000 and 8080, uses a named volume for SQLite, has a healthcheck on `/health`, and requires `JWT_SECRET` and `FERNET_KEY` from the environment.

**Why:** Docker is not installed on the build machine, so the files follow standard patterns and are clearly marked as not run. Compose fails with a helpful message when secrets are missing instead of starting an insecure server.

## D21 – Rate limiting

**Decision:** A small in-memory sliding-window limiter: auth endpoints 30 requests per minute per client IP, roleplay endpoints 60 per minute per user. It can be disabled with `RATE_LIMIT_ENABLED=false` (tests do this) and has a reset helper.

**Why:** It adds basic abuse protection without a Redis dependency. For production behind multiple workers, a shared store is needed.

## D22 – Unverified parts

**Decision:** The final report clearly states what was not run: Docker build/compose (no Docker binary), live OpenAI-compatible provider calls (no API key), the optional Hugging Face emotion model (not installed), and Python 3.11 runtime (local Python is 3.12.7). These paths have fallback code or unit tests, but were not exercised against real external systems.

**Why:** Only tested behavior should be claimed as verified.

## D23 – Docker review fixes and trust of proxy headers

**Decision:** Keep two images and the two-service compose file. Set `FORWARDED_ALLOW_IPS=*` on the API and publish its port on `127.0.0.1:8000` only, while Nginx sets `X-Forwarded-For` to `$remote_addr`. Seed script picks `backend/` or the repo root whichever contains `app/`.

**Why:** Uvicorn otherwise sees the Nginx container IP as the client, so every student shares one auth rate-limit bucket. Binding the API to loopback keeps the trusted-header setting from being reachable from the network. The seed script must run both from the repo and from `/app` inside the image. Docker engine build and run are still unverified because no Docker daemon or WSL exists on the build machine; compose `config`, `nginx -t`, the API layout and the frontend clean build were checked instead (see `docs/test-report.md` section 5b).
