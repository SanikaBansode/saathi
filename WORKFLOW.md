# MindCare – Workflow

This document explains how MindCare works end to end: architecture, user flow, challenge engine, safety, roleplay/LLM, data and privacy, verification, plus a feature table and edge cases.

## Part 1 – How to read this workflow

| Part | Question it answers |
|------|---------------------|
| 1 | How do I read this document? |
| 2 | What are the system parts and how do they talk? |
| 3 | What does a student do from first visit to daily use? |
| 4 | How are challenges, points and streaks assigned and scored? |
| 5 | How does the safety net make decisions and block content? |
| 6 | How do roleplay and the LLM adapter work? |
| 7 | Where does data live and how is it protected? |
| 8 | How is the build verified? |

All diagrams use Mermaid and render on GitHub, GitLab and many Markdown viewers.

## Part 2 – System architecture

```mermaid
flowchart LR
    subgraph Client["Student device - browser"]
        UI["React 18 + Vite + TypeScript"]
        TW["Tailwind UI + i18n en/hi/hinglish"]
        CH["Chart.js progress charts"]
        SW["PWA manifest + service worker"]
        LS["localStorage: token + language"]
        UI --> TW
        UI --> CH
        UI --> LS
    end

    subgraph Server["FastAPI backend - app.main"]
        API["Routers: auth, users, quiz, challenges, journal, roleplay, reframe, calm, progress, safety"]
        DEP["deps.py: current user + rate limiter"]
        SVC["Services: challenge, streak, progress, safety, llm, seed, emotion, roleplay store"]
        SEC["security.py: bcrypt, JWT, Fernet"]
        API --> DEP
        API --> SVC
        API --> SEC
        SVC --> SEC
    end

    subgraph Data["Data"]
        DB[("SQLite via SQLAlchemy")]
        JSON["JSON data: 30 challenges, quiz, affirmations, reframe examples, crisis keywords, 4 scenarios"]
        MEM["In-memory roleplay sessions"]
        ENV[".env secrets: JWT_SECRET, FERNET_KEY"]
    end

    LLM["LLM adapter: MockLLMClient default or OpenAI-compatible client"]

    UI -- "/api/* JSON over HTTP" --> API
    SVC --> DB
    SVC --> JSON
    SVC --> MEM
    SEC --> ENV
    SVC --> LLM
    SW -. "static assets only" .-> UI
```

Key points:

- The frontend never calls the database. It only uses `/api/*` JSON endpoints. In development Vite proxies `/api` to `http://127.0.0.1:8000`; in Docker Nginx does the same.
- All user-facing routes need a Bearer token except `/auth/register` and `/auth/login`.
- The challenge catalogue is loaded from JSON into the `challenges` table at startup. Re-running the seed is idempotent.
- Roleplay chat sessions live in process memory. The database gets only session metadata and, if the student saves, the feedback summary.

## Part 3 – Student journey and daily loop

```mermaid
flowchart TD
    A["Open MindCare"] --> B{"Has account?"}
    B -- "No" --> C["Register: nickname, PIN, language, consent"]
    B -- "Yes" --> D["Login: nickname + PIN"]
    C --> E["Confidence quiz: 5 statements, 1-5"]
    D --> F{"Onboarding complete?"}
    F -- "No" --> E
    F -- "Yes" --> H["Home"]
    E --> G["Pick goals"]
    G --> H
    H --> I["Mood check-in"]
    H --> J["Today's challenge"]
    H --> K["Journal / Roleplay / Reframe / Calm"]
    J --> L["Rate fear before 1-10 and start"]
    L --> M{"Fear 8 or more?"}
    M -- "Yes, easier exists" --> N["Offer easier variant"]
    M -- "No" --> O["Do the step in real life"]
    N --> O
    O --> P["Rate fear after and add note"]
    P --> Q["Complete: points, streak, fear drop"]
    Q --> R["Progress charts update"]
    H --> S["Weekly quiz prompt when 7 days pass"]
    S --> T["Retake quiz and compare score"]
    K --> U["Any heavy text goes through safety check"]
    U --> V{"Level"}
    V -- "SAFE" --> W["Save or reply normally"]
    V -- "DISTRESS" --> X["Save/reply + gentle support banner + calm tools link"]
    V -- "CRISIS" --> Y["Block content + full-screen help: Tele-MANAS 14416, alternate, trusted person, 112, breathing, Continue later"]
```

## Part 4 – Challenge engine and streaks

### 4.1 Challenge state machine

```mermaid
stateDiagram-v2
    [*] --> assigned: GET /challenges/today creates or reuses today's row
    assigned --> active: POST /challenges/{id}/start with fear_before 1-10
    assigned --> skipped: choose easier variant, or accept skip-ahead
    assigned --> skipped: start another allowed challenge today
    active --> completed: POST /challenges/{id}/complete with fear_after 1-10
    active --> skipped: switch to easier variant with use_easier=true
    completed --> [*]
    skipped --> [*]
    note right of completed
        One completion per day.
        Points = base + 5 if fear_after < fear_before.
        Streak activity recorded once.
    end note
    note right of skipped
        Handled challenges never return
        as a future daily target.
    end note
```

### 4.2 Assignment rules

1. `GET /challenges/today` looks for today's row with status `active` or `completed`. If none exists, it takes the latest row for today (`assigned` or `skipped`).
2. If there is no row for today, it assigns the first challenge by day whose id is not handled. Handled means status `completed` or `skipped`.
3. `GET /challenges/today?accept_skip=true` accepts a skip-ahead offer:
   - today's unfinished row and every unhandled challenge before the target become `skipped`;
   - the target becomes `assigned` for today, so the normal start → complete flow still applies.
4. Skip-ahead offer conditions: at least 3 completed challenges exist; the 3 most recent completed challenges all have `fear_after <= 3`; today's target is later than those completed days; and a later unhandled challenge exists with `level >= current.level + 1`.
5. Starting a challenge:
   - today's `assigned` row, or the next unhandled challenge when no row exists, can be started;
   - if today's target has an easier variant (`easier_id`), the student can switch to it: today's target is marked `skipped` and the easier challenge becomes today's row, even if it was completed on an earlier day (a gentler repeat);
   - `use_easier=true` performs that swap in one call;
   - when `fear_before >= 8` and an easier variant exists, the response includes `easier_suggestion`.
6. Completing: today's row must be `active` and match the challenge id. Points = `challenge.points` + 5 when `fear_after < fear_before`. A second completion on the same day returns HTTP 409.
7. Integration order for days: Day 1–6 level 1, day 7–11 level 2, day 12–19 level 3, day 20–25 level 4, day 26–30 level 5. Easier variants connect levels downward (for example day 4 → day 1, day 12 → day 4). Points range from 10 to 40.

### 4.3 Streak rules

| Situation | Result |
|-----------|--------|
| First activity | streak = 1 |
| Same day again | streak unchanged, points still add |
| Gap of 1 day | streak + 1 |
| Gap of 2 days and weekly freeze not used in this ISO week | streak + 1 and `freeze_used_week` set to the week of the new activity |
| Gap of 2 days and freeze already used this week | streak resets to 1 |
| Gap of 3 or more days | streak resets to 1 |

`longest_streak` keeps the maximum ever reached. The streak shown in summaries (`effective_streak`) is 0 when the last activity is older than 2 days, or 2 days old with the current week's freeze already used. One freeze day is available per ISO week.

## Part 5 – Safety workflow

### 5.1 Safety decision flow

```mermaid
flowchart TD
    START["Text arrives from journal, roleplay message, reframe, gratitude, or /safety/check"] --> N["Normalize: lowercase, unify apostrophes, strip punctuation except Devanagari, collapse spaces"]
    N --> C{"Crisis keyword matched?"}
    C -- "Yes" --> CRISIS["Level = CRISIS, matched = true"]
    C -- "No" --> D{"Distress keyword matched?"}
    D -- "Yes" --> DIST["Level = DISTRESS, matched = true"]
    D -- "No" --> SAFE["Level = SAFE, matched = false"]
    CRISIS --> L{"LLM layer available? Real provider with safety support"}
    DIST --> L
    SAFE --> L
    L -- "Yes" --> LLM["classify_safety returns SAFE, DISTRESS or CRISIS; failures count as SAFE"]
    L -- "No" --> KEEP["Keep keyword level"]
    LLM --> HIGH["Take the higher level only"]
    HIGH --> LOG
    KEEP --> LOG
    LOG["If level is not SAFE: insert safety_events row with level, source, time only"]
    LOG --> PAYLOAD["Build localized payload for DISTRESS or CRISIS"]
    PAYLOAD --> RESPOND{"Caller behavior"}
    RESPOND -- "Journal / Reframe / Gratitude + CRISIS" --> BLOCK["Return blocked=true, save nothing, show full-screen CrisisScreen"]
    RESPOND -- "Roleplay + CRISIS" --> RBLOCK["Do not send message to character, do not store it, show CrisisScreen; practice pauses"]
    RESPOND -- "DISTRESS" --> BANNER["Save/reply as normal + gentle support banner + calm link"]
    RESPOND -- "SAFE" --> NORMAL["Normal behavior"]
```

### 5.2 Keywords and normalization

- Lists live in `backend/app/data/crisis_keywords.json` with English, Hindi (Devanagari) and Hinglish entries under `crisis` and `distress`.
- Every list is checked for every message, because students mix languages in one sentence.
- Text is lowercased, curly apostrophes are converted to straight ones, punctuation is removed, and spaces are collapsed. Devanagari characters and vowel marks are kept.
- Latin phrases use word boundaries, so "suicide" does not match inside a longer unrelated word. Devanagari phrases use substring matching.
- CRISIS is always checked before DISTRESS. A message with both is CRISIS.
- The JSON file also has 20 `negative_examples` (idioms such as "this exam is killing me") that must stay SAFE. These are part of the test suite.

### 5.3 LLM layer

- Only clients with `supports_safety = True` run layer 2. The real OpenAI-compatible client does. The mock client does not, so mock mode stays deterministic and offline.
- The LLM returns SAFE, DISTRESS or CRISIS. A failure, timeout or unexpected answer counts as SAFE, so the keyword result stays.
- The final level is the higher of the two layers. The LLM can raise the level but never lower a keyword result.

### 5.4 Actions per level

| Level | Journal / Reframe / Gratitude | Roleplay | What the student sees |
|-------|-------------------------------|----------|-----------------------|
| SAFE | Saved normally | Reply continues | Normal UI |
| DISTRESS | Saved, safety event logged | Reply continues, safety event logged | Gentle support banner with calm tools and helpline link |
| CRISIS | Blocked and not saved, safety event logged | Message not sent, not stored, practice paused, safety event logged | Full-screen `CrisisScreen` (alert dialog): Tele-MANAS 14416 with `tel:14416`, alternate 1-800-891-4416 with `tel:18008914416`, emergency 112, steps, trusted person, breathing circle, "Continue later" |

### 5.5 Output guard

Every roleplay reply from the LLM is also checked with the keyword layer. If the reply contains a crisis or distress keyword, it is replaced with a calm localized line ("Let us pause for a moment. Take a slow breath..."). Students are never shown an unsafe model reply.

### 5.6 Crisis payload safety numbers

| Line | Number | Link |
|------|--------|------|
| Tele-MANAS (24x7, free, Govt. of India) | 14416 | `tel:14416` |
| Tele-MANAS alternate | 1-800-891-4416 | `tel:18008914416` |
| Emergency services | 112 | `tel:112` |

Payloads exist in English, Hindi and Hinglish and follow the user's language at the time of the request.

## Part 6 – Roleplay and LLM workflow

### 6.1 Roleplay sequence

```mermaid
sequenceDiagram
    actor Student
    participant UI as React RoleplayChat
    participant API as FastAPI roleplay router
    participant Safety as safety_service
    participant LLM as LLM adapter
    participant Mem as In-memory session store
    participant DB as SQLite

    Student->>UI: Pick scenario + difficulty, click Start
    UI->>API: POST /roleplay/start
    API->>DB: INSERT roleplay_sessions (metadata only, saved=false)
    API->>Mem: store opening line + bot_turns=1
    API-->>UI: session_id, scenario, opening_message, max_turns=10
    Student->>UI: Type message, click Send
    UI->>API: POST /roleplay/message
    API->>Safety: evaluate text (keyword + optional LLM safety)
    alt CRISIS
        Safety-->>API: CRISIS payload, event logged
        API-->>UI: blocked=true, reply=null, messages unchanged
        UI-->>Student: Full-screen CrisisScreen, practice pauses
    else SAFE or DISTRESS
        Safety-->>API: level + payload
        API->>Mem: append user message
        API->>LLM: roleplay_reply(scenario, difficulty, messages, lang)
        LLM-->>API: reply (mock script or provider; provider failure falls back to mock)
        API->>Safety: keyword check on reply (output guard)
        API->>Mem: append reply if safe, bot_turns + 1
        API-->>UI: reply, ended, safety, messages
        UI-->>Student: Bubbles, banner if DISTRESS, turn counter
    end
    Student->>UI: End practice and get feedback
    UI->>API: POST /roleplay/end
    API->>LLM: roleplay_feedback(...)
    LLM-->>API: summary, strengths, improvements, try_saying
    API->>Mem: keep pending feedback only
    API-->>UI: feedback, saved=false
    Student->>UI: Save this summary
    UI->>API: POST /roleplay/{id}/save
    API->>DB: UPDATE roleplay_sessions SET feedback_json, saved=true
    API-->>UI: saved summary
```

### 6.2 LLM adapter interface

Both clients implement the same async methods:

| Method | Purpose |
|--------|---------|
| `roleplay_reply(scenario, difficulty, messages, user_text, lang)` | One in-character reply, 1–2 short sentences. |
| `roleplay_feedback(scenario, difficulty, messages, lang)` | Structured feedback: summary, strengths, improvements, try_saying. |
| `suggest_balanced_thought(thought, evidence, lang)` | One fair, balanced thought for the reframe tool. |
| `classify_safety(text)` | SAFE / DISTRESS / CRISIS (only called when `supports_safety` is true). |

Client selection by `LLM_PROVIDER`:

- `mock` (default): `MockLLMClient`. Deterministic scripted replies from `scenarios.json` (10 lines per difficulty in English, Hindi and Hinglish; opening line is index 0), template feedback that reacts to turn count, details, "I" statements and questions, and template reframe suggestions. No network, no key.
- `openai`: `OpenAICompatibleClient`. Calls `{LLM_BASE_URL}/chat/completions` with `LLM_API_KEY` and `LLM_MODEL` through httpx. The system prompts say: stay in character, no therapy or diagnosis, short replies, reply in the student's language. Any HTTP or parsing error logs a warning and falls back to the mock client for that call. With `LLM_PROVIDER=openai` and an empty key, the app stays on mock mode and logs a warning.

Turns and limits: `max_turns` is 10 including the opening line, so a student sends at most 9 messages. When the limit is reached the session is marked ended; another message returns HTTP 409 and the UI offers "Get my feedback". Each session belongs to one user; other users get HTTP 404.

## Part 7 – Data model, privacy and encryption

```mermaid
erDiagram
    USERS ||--o{ ASSESSMENTS : takes
    USERS ||--o{ USER_CHALLENGES : assigned
    CHALLENGES ||--o{ USER_CHALLENGES : "catalogue item"
    CHALLENGES ||--o| CHALLENGES : "easier variant"
    USERS ||--o{ JOURNAL_ENTRIES : writes
    USERS ||--o{ ROLEPLAY_SESSIONS : practises
    USERS ||--o{ REFRAMES : saves
    USERS ||--o{ MOOD_CHECKINS : logs
    USERS ||--o{ SAFETY_EVENTS : triggers
    USERS ||--o{ GRATITUDE_NOTES : writes
    USERS ||--|| STREAKS : has

    USERS {
        int id PK
        string nickname UK "anonymous, 3-20 chars"
        string pin_hash "bcrypt"
        string language "en, hi, hinglish"
        json goals
        datetime created_at
    }
    CHALLENGES {
        int id PK
        int day UK
        int level
        string category
        string title
        string title_hi
        string title_hinglish
        text description
        text description_hi
        text description_hinglish
        int points
        int easier_id FK
    }
    USER_CHALLENGES {
        int id PK
        int user_id FK
        int challenge_id FK
        date assigned_date
        string status "assigned, active, completed, skipped"
        int fear_before
        int fear_after
        text note
        datetime completed_at
    }
    ASSESSMENTS {
        int id PK
        int user_id FK
        date date
        int speaking
        int family
        int social
        int saying_no
        int exam_pressure
        int total
    }
    JOURNAL_ENTRIES {
        int id PK
        int user_id FK
        datetime created_at
        string mood
        text text_encrypted "Fernet ciphertext"
    }
    ROLEPLAY_SESSIONS {
        int id PK
        int user_id FK
        string scenario_id
        string difficulty
        datetime started_at
        json feedback_json "only after save"
        bool saved
    }
    REFRAMES {
        int id PK
        int user_id FK
        datetime created_at
        text negative_thought
        text evidence
        text balanced
    }
    MOOD_CHECKINS {
        int id PK
        int user_id FK
        date date "unique per user"
        string mood
    }
    STREAKS {
        int user_id PK
        int current_streak
        int longest_streak
        int total_points
        date last_active_date
        string freeze_used_week
    }
    SAFETY_EVENTS {
        int id PK
        int user_id FK
        datetime created_at
        string level "DISTRESS or CRISIS"
        string source "check, journal, roleplay, reframe, gratitude"
    }
    GRATITUDE_NOTES {
        int id PK
        int user_id FK
        date date
        text items_encrypted "Fernet ciphertext of JSON list"
    }
```

### 7.1 Encryption and secrets

- **PIN:** bcrypt hash with a random salt. The plain PIN is never stored. `verify_pin` compares safely.
- **Session:** JWT signed with `JWT_SECRET` (HS256), 7-day default lifetime. The browser keeps it in `localStorage` under `mindcare_token`.
- **Journal and gratitude:** text is encrypted with Fernet (AES-128-CBC with HMAC authentication, random nonce per call) using `FERNET_KEY` from the environment. The database stores ciphertext only. Decryption happens for the owner on `GET /journal`, `GET /calm/gratitude`, and `GET /me/export`.
- **Reframes, challenge notes, roleplay feedback summary:** stored as plain text by design so progress and feedback can be shown; roleplay chat transcripts are not stored.
- **Safety events:** only `level`, `source`, `created_at` and `user_id`. The message text is never written there.
- **Logs:** the app does not log request bodies or message text. Uvicorn access logs show method, path and status only.
- **Export and deletion:** `GET /me/export` returns all user data as a downloadable JSON file. `DELETE /me` requires the PIN and deletes the user; database rows are removed by cascade and in-memory roleplay sessions for the user are removed.

### 7.2 Request lifecycle

1. Browser sends `Authorization: Bearer <token>` to `/api/...`.
2. Vite or Nginx forwards to the backend and strips `/api`.
3. `deps.get_current_user` decodes the JWT, loads the user, and rejects invalid or missing tokens with 401.
4. Optional rate limiter checks the sliding window (auth by IP, roleplay by user).
5. The router validates input with Pydantic, runs the service, and returns JSON.
6. On 401 the frontend removes the token, fires an event, and the auth provider sends the student to the login page.

## Part 8 – Verification workflow

1. Backend unit and API tests run with `pytest` against a temporary SQLite database with test secrets generated at runtime. State is cleaned between tests.
2. Ruff checks backend code, tests and scripts.
3. Frontend type-checks and builds with `npm run build`.
4. Vitest smoke tests check the safety screen and the challenge flow with a mocked API module.
5. ESLint checks the frontend.
6. The seed script runs twice to prove it is safe to repeat.
7. The real servers start on `127.0.0.1`: FastAPI on port 8000, built frontend preview on port 4173 with `/api` proxy. Smoke requests check health, demo login, summary, today, scenarios, safety and charts.
8. Results are recorded in [docs/test-report.md](docs/test-report.md).

## Feature table

| Feature | Backend | Frontend | Safety check | Tests |
|---------|---------|----------|--------------|-------|
| Nickname + PIN auth | `POST /auth/register`, `POST /auth/login`, JWT | Welcome, Register, Login, Settings logout | – | test_auth (10) |
| Profile, export, delete | `GET/PATCH /me`, `GET /me/export`, `DELETE /me` | Settings, Goals | PIN required to delete | test_auth, test_progress_journal |
| Confidence quiz | `GET /quiz/questions`, `POST/GET /assessments` | Quiz (first time + weekly retake) | – | test_auth |
| 30-day challenges | `/challenges/today`, `/start`, `/complete`, `/history` | Home card, Challenge page, history | – | test_challenges (10) |
| Streak, freeze, points | `streak_service.py` | Home, Progress cards | – | test_challenges, test_progress_journal |
| Encrypted journal | `POST/GET /journal`, `DELETE /journal/{id}` | Journal, JournalNew | Yes: blocks CRISIS, banner on DISTRESS | test_crypto, test_safety, test_progress_journal |
| Mood check-in | `POST /mood` | Home MoodPicker | – | test_progress_journal |
| Roleplay coach | `/roleplay/scenarios`, `/start`, `/message`, `/end`, `/{id}/save` | Roleplay, RoleplayChat | Yes: blocks CRISIS, banner on DISTRESS, output guard | test_roleplay (11) |
| Reframe | `/reframes`, `/reframes/suggest` | Reframe | Yes: blocks CRISIS, banner on DISTRESS | test_safety, test_reframe_calm |
| Affirmations | `GET /calm/affirmation` | Calm | – | test_reframe_calm |
| Gratitude | `GET/POST /calm/gratitude` | Calm | Yes: blocks CRISIS, banner on DISTRESS | test_safety, test_reframe_calm |
| Calm exercises | – (client-side) | Box breathing, 2-minute timer | – | Manual / build check |
| Progress dashboard | `GET /progress/summary`, `/progress/charts` | Progress with Chart.js | – | test_progress_journal |
| Standalone safety check | `POST /safety/check` | Safety page | Yes: full payload and event log | test_safety (65) |
| Languages | Localized DB/JSON/AI responses | i18n en/hi, Hinglish content | Payloads localized in 3 languages | test_auth, test_reframe_calm, test_safety |
| PWA | – | manifest, icons, service worker | – | Build check |
| Health | `GET /health` | – | – | Live smoke |

## Edge cases

| Edge case | Behavior |
|-----------|----------|
| Register nickname that differs only by case | HTTP 409; uniqueness is checked with `lower()`. |
| PIN with letters or fewer than 4 digits | HTTP 422 from Pydantic validation; the form also blocks it. |
| Wrong PIN on login | Generic HTTP 401 "Nickname or PIN is not correct" (does not reveal whether the nickname exists). |
| Missing or weak secrets | App refuses to start with a clear message; `scripts/generate_env.py` creates them. |
| Empty or whitespace-only safety text | Keyword layer returns SAFE without throwing; API validates non-empty. |
| Mixed-language message (English + Hindi + Hinglish) | All keyword lists are checked, so the risk phrase is found in any language. |
| Curly apostrophe or extra spaces ("don’t   want to live") | Normalized to "don't want to live" before matching. |
| Idiom that sounds extreme ("this exam is killing me") | In the negative examples; stays SAFE because phrases use word boundaries and specific wording. |
| Heavy text plus a crisis phrase | CRISIS wins over DISTRESS. |
| LLM safety layer fails or returns junk or tries to lower a keyword CRISIS | Treated as SAFE for the layer; keyword level remains; final level is the higher one. |
| LLM returns an unsafe roleplay reply | Output guard replaces it with a calm safe line. |
| LLM provider down or wrong key | Warning logged; that call falls back to the mock client. |
| LLM returns feedback that is not valid JSON | Parse error is caught; falls back to mock feedback. |
| Roleplay page refreshed or opened without state | Page explains the session is not available and links back to scenarios. |
| Roleplay CRISIS message | Not added to chat history, not passed to the character, not saved; event logged with source roleplay; "Continue later" returns to scenarios. |
| Roleplay saved before feedback exists | HTTP 400 "Finish the practice and get feedback before saving." |
| Roleplay session accessed by another user | HTTP 404 for message, end and save. |
| Roleplay reaches 10th turn | Response has `ended=true`; further messages return HTTP 409; UI offers feedback. |
| Start challenge without today's row | Assigns the next unhandled challenge; rejects unrelated challenge ids with HTTP 400. |
| Start a challenge already completed today | HTTP 409. |
| Complete before starting | HTTP 400 "Start the challenge before completing it." |
| Complete the same challenge twice in one day | HTTP 409. |
| Complete with equal or higher fear | Base points only, no +5 bonus. |
| Start with fear 8–10 | Response includes easier suggestion when one exists; `use_easier=true` or choosing the easier id swaps today's target (old target becomes skipped). |
| Easier variant was completed in the past | It can be repeated as a gentler variant for today; today's harder target becomes skipped. |
| Fewer than 3 completions, or any of the last 3 had `fear_after > 3` | No skip-ahead offer. |
| All 30 challenges handled | `/challenges/today` returns `challenge: null` with message `all_done`. |
| Activity after a 2-day gap in a new ISO week | Weekly freeze covers one missed day; streak increments and freeze is marked used. |
| Second 2-day gap in the same ISO week | Streak resets to 1. |
| Streak viewed after missing 3+ days | `effective_streak` shows 0 even before the next activity. |
| Journal delete by another user or missing id | HTTP 404; the query filters by both entry id and user id. |
| Journal or gratitude CRISIS | Entry not saved; response has `blocked=true`, `entry` or `note` null, safety payload present. |
| Empty gratitude items, more than 3 items, item over 200 characters | HTTP 422. |
| Gratitude saved twice on the same day | Today's latest note is replaced; one note per day is kept. |
| Journal mood not in the five allowed values | HTTP 422. |
| Journal entry text over 5000 characters | HTTP 422. |
| Quiz answers missing a category, a boolean, or value outside 1–5 | HTTP 422 with a clear message. |
| Weekly quiz interval | `quiz_due` becomes true when the latest assessment is 7 or more days old. |
| Export with encrypted data | Journal and gratitude are decrypted for the export only; no password hash or ciphertext is included. |
| Account delete with wrong PIN | HTTP 403 "PIN is not correct." |
| Rate limit exceeded (auth 30/min per IP, roleplay 60/min per user) | HTTP 429 with `Retry-After: 60`. |
| Two browser tabs, same account | Both use the same token; last write wins for mood and gratitude for that day. |
| Storage blocked (private browsing) | Token and language are kept in memory for the session; the app still works. |
| Offline after first visit (production build) | Service worker serves cached app shell; API calls need the server. |
| Chart with no data | Friendly empty message instead of an empty chart. |
| Screen reader / keyboard use | Semantic headings, fieldsets and legends, visible focus rings, skip link, ARIA labels, `aria-live` for messages, non-colour labels and text values beside every colour cue. |
