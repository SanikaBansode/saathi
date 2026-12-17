# MindCare – Build Plan and Status

This plan lists the work in build order. Each milestone was checked before the next one started.

| # | Milestone | Main outputs | Status |
|---|-----------|--------------|--------|
| M1 | Scaffold, config, DB models, seed data | Repo folders, `config.py`, `db.py`, SQLAlchemy models, JSON data files, `scripts/seed_data.py` | Done |
| M2 | Auth, onboarding, quiz | Register/login with PIN + JWT, language, quiz questions, assessments, profile update | Done |
| M3 | Challenges, fear ratings, streak and points | Graded-exposure engine, adaptive easier variant, skip-ahead, streaks with freeze day, points | Done |
| M4 | Journal, encryption, mood check-in | Fernet encryption at rest, owner-only journal, delete entry, mood check-in | Done |
| M5 | Safety service and safety screen | Three-level safety check, crisis keywords, LLM layer 2, safety events, frontend safety screen | Done |
| M6 | LLM adapter, roleplay, feedback | `LLMClient` interface, mock and OpenAI-compatible clients, scenarios, chat, feedback, save summary | Done |
| M7 | Reframe, calm tools, affirmations, gratitude | 3-step reframe, suggestion, examples, box breathing, relaxation timer, affirmation, gratitude | Done |
| M8 | Progress dashboard and charts | Summary cards, insight, three charts, weekly quiz retake prompt | Done |
| M9 | i18n, accessibility, polish | English/Hindi UI strings, Hinglish content variants, keyboard and ARIA checks, PWA manifest | Done |
| M10 | Tests, Docker, documentation, final verification | pytest, Vitest, ruff, ESLint, Docker files, all documents, seed and build verification | Done (Docker files unrun) |

## Verification log

Full details and outputs are in [docs/test-report.md](docs/test-report.md).

- M1: pass – `seed_data.py` ran twice; challenges seeded (0 on first empty DB because the first design returned the wrong count, fixed to return 30; verified 30 on rerun), demo user rebuilt with 115 total points. Backend imports cleanly.
- M2: pass – `tests/test_auth.py`: 10 passed (register, duplicate, validation, login, token, profile, quiz, assessments, export, delete).
- M3: pass – `tests/test_challenges.py`: 10 passed (daily flow, one completion per day, bonus rule, easier suggestion and swap, skip-ahead, skip withheld at high fear, all done, streak/freeze rules, catalogue seeded).
- M4: pass – `tests/test_crypto.py`: 6 passed (bcrypt, JWT, Fernet round-trip, tamper detection, encrypted journal at rest) and journal CRUD tests in `tests/test_progress_journal.py`.
- M5: pass – `tests/test_safety.py`: 65 passed covering 55 labelled samples (18 crisis, 17 distress, 20 negatives that stay SAFE), normalization, payload numbers, event log without text, blocking in journal/reframe/gratitude/roleplay, and LLM layer behavior.
- M6: pass – `tests/test_roleplay.py`: 11 passed (localized scenarios without replies, mock scripted turns, feedback, save-only persistence, crisis block, distress banner, turn limit, ownership, output guard, language feedback, failing-provider fallback).
- M7: pass – `tests/test_reframe_calm.py`: 5 passed (suggest/create/list, validation, distress banner, encrypted gratitude upsert, affirmations in three languages).
- M8: pass – `tests/test_progress_journal.py`: 6 passed (summary cards, charts, quiz due interval, confidence gain, delete cascade, no clinical words in API copy).
- M9: pass – `tsc -b && vite build` succeeded (65 modules; JS 474.77 kB / 153.09 kB gzip; CSS 32.45 kB / 5.77 kB gzip); ESLint finished with 0 errors and 0 warnings after adjusting the config; typed i18n keys verified by the TypeScript build (missing `chatTitle` key was caught and added).
- M10: pass with notes – pytest 113 passed in 12.73s, line coverage 93%; ruff "All checks passed!"; Vitest 2 files / 5 tests passed; seed script idempotent; live servers: FastAPI `/health` ok, built frontend served HTTP 200 on 127.0.0.1:4173, `/api` proxy ok, demo login/summary/today/scenarios/safety/charts all returned expected data.

## Not verified (see DECISIONS.md D22)

- Docker image build and `docker compose up` (no Docker engine or WSL on the build machine; `docker compose config`, `nginx -t`, API layout simulation and clean frontend build were checked instead — see `docs/test-report.md` section 5b).
- Live call to an OpenAI-compatible provider (no API key). Fallback and parsing paths are unit tested with a forced failure.
- Optional Hugging Face emotion model (not installed, disabled by default).
- Python 3.11 runtime (tested on local Python 3.12.7; code is 3.11-compatible).
