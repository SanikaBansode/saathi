# MindCare – API Reference

Base URL (direct): `http://127.0.0.1:8000`  
One-server mode (app + API on one port): `http://127.0.0.1:8000/api`  
Through the Vite dev proxy: `http://127.0.0.1:5173/api` (dev) or `http://127.0.0.1:8080/api` (Docker)

Every endpoint below works with and without the `/api` prefix on the FastAPI server itself. For example, `/api/health` and `/health` return the same JSON, and `/api/auth/login` and `/auth/login` are the same endpoint. Unknown `/api/...` paths return HTTP 404 JSON (`{"detail": "Not Found"}`), not the web page.

Interactive docs: `http://127.0.0.1:8000/docs`

## Conventions

- JSON request and response bodies (`Content-Type: application/json`).
- Protected endpoints need `Authorization: Bearer <access_token>`.
- Errors return `{"detail": "Message"}` with a 4xx/5xx status. Validation errors return HTTP 422 with `detail` as a list of `{loc, msg, type}`.
- Auth endpoints are rate limited to 30 requests/minute per IP; roleplay endpoints to 60 requests/minute per user. Over the limit returns **429** with `Retry-After: 60`.
- All timestamps are ISO 8601 UTC from the server. Dates are `YYYY-MM-DD`.

## Safety response shape

Used by journal, roleplay, reframe, gratitude and `/safety/check`:

```json
{
  "level": "SAFE | DISTRESS | CRISIS",
  "matched": true,
  "payload": {
    "level": "CRISIS",
    "title": "...",
    "message": "...",
    "steps": ["..."],
    "trusted": "...",
    "helpline_note": "...",
    "helplines": [
      {"name": "Tele-MANAS (24x7, free, Govt. of India)", "number": "14416", "tel": "tel:14416"},
      {"name": "Tele-MANAS alternate", "number": "1-800-891-4416", "tel": "tel:18008914416"}
    ],
    "emergency_number": "112",
    "emergency": "...",
    "continue_label": "..."
  }
}
```

`payload` is `null` for SAFE. Text is localized in `en`, `hi` or `hinglish` using the user's language. `continue_label` is present for CRISIS.

---

## Health

### `GET /health` (public)

```json
{"status": "ok", "app": "MindCare", "version": "1.0.0", "llm_provider": "mock", "time": "2026-12-15T07:38:07.723246+00:00"}
```

---

## Auth

### `POST /auth/register` (public)

Request:

```json
{"nickname": "Asha_1", "pin": "4821", "language": "en", "goals": ["speaking", "social"]}
```

- `nickname`: 3–20 characters, letters, digits or underscore; unique case-insensitively.
- `pin`: 4–6 digits.
- `language`: `en` (default), `hi`, `hinglish`.
- `goals`: optional list, max 8; cleaned, blanks dropped.

Response **201**:

```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "user": {"id": 1, "nickname": "Asha_1", "language": "en", "goals": ["speaking", "social"], "created_at": "...", "onboarding_complete": false}
}
```

Errors: 409 nickname taken; 422 validation; 429 rate limit.

### `POST /auth/login` (public)

Request: `{"nickname": "demo", "pin": "123456"}`  
Response **200**: same `AuthOut` as register.  
Errors: 401 "Nickname or PIN is not correct."; 422; 429.

---

## Profile, export and account

All require the Bearer token.

### `GET /me`

Response **200**:

```json
{"id": 1, "nickname": "demo", "language": "en", "goals": ["speaking", "social", "saying_no"], "created_at": "...", "onboarding_complete": true}
```

`onboarding_complete` is true when at least one assessment exists.

### `PATCH /me` (extra endpoint)

Request (both fields optional): `{"language": "hi", "goals": ["speaking"]}`  
Response **200**: updated `UserOut`. Errors: 401, 422.

### `GET /me/export`

Response **200** with `Content-Disposition: attachment; filename="mindcare-export.json"`. Body:

```json
{
  "exported_at": "...",
  "format_version": 1,
  "user": {"id": 1, "nickname": "demo", "language": "en", "goals": ["..."], "created_at": "..."},
  "assessments": [{"id": 1, "date": "2026-11-24", "speaking": 2, "family": 2, "social": 1, "saying_no": 2, "exam_pressure": 2, "total": 9}],
  "challenges": [{"id": ..., "challenge_id": ..., "challenge": {"id": ..., "title": "...", "...": "..."}, "assigned_date": "...", "status": "completed", "fear_before": 6, "fear_after": 4, "note": "...", "completed_at": "..."}],
  "journal_entries": [{"id": 1, "created_at": "...", "mood": "neutral", "text": "decrypted text"}],
  "reframes": [{"id": 1, "created_at": "...", "negative_thought": "...", "evidence": "...", "balanced": "..."}],
  "roleplay_sessions": [{"id": 1, "scenario_id": "introduce_yourself", "difficulty": "easy", "started_at": "...", "saved": true, "feedback": {...}}],
  "gratitude_notes": [{"id": 1, "date": "...", "items": ["..."]}],
  "mood_checkins": [{"date": "...", "mood": "calm"}],
  "streak": {"current": 3, "longest": 4, "total_points": 115, "last_active_date": "...", "freeze_available": true},
  "safety_events": [{"created_at": "...", "level": "DISTRESS", "source": "journal"}]
}
```

Only saved roleplay sessions are included. Ciphertext and password hashes never appear.

### `DELETE /me`

Request body: `{"pin": "123456"}`  
Response **204** (no body). Deletes the user, cascades all user data, and drops in-memory roleplay sessions for the user.  
Errors: 401; 403 "PIN is not correct."; 422.

---

## Quiz and assessments

### `GET /quiz/questions?lang=en`

`lang` is optional (`en`, `hi`, `hinglish`); defaults to the user's language.  
Response **200**:

```json
[
  {"id": "speaking", "category": "speaking", "text": "I feel confident speaking in class."},
  {"id": "family", "category": "family", "text": "..."},
  {"id": "social", "category": "social", "text": "..."},
  {"id": "saying_no", "category": "saying_no", "text": "..."},
  {"id": "exam_pressure", "category": "exam_pressure", "text": "..."}
]
```

### `POST /assessments`

Request: `{"answers": {"speaking": 2, "family": 3, "social": 1, "saying_no": 4, "exam_pressure": 2}}`  
Exactly those five keys, each an integer 1–5.  
Response **201**:

```json
{"id": 1, "date": "2026-12-15", "speaking": 2, "family": 3, "social": 1, "saying_no": 4, "exam_pressure": 2, "total": 12}
```

Errors: 422 (missing key, extra key, non-integer, boolean, out of range).

### `GET /assessments`

Response **200**: list of assessment objects in date order.

---

## Challenges

A challenge object (`ChallengeOut`) is localized to the user's language:

```json
{"id": 4, "day": 4, "level": 1, "category": "social", "title": "Ask a classmate for a pen", "description": "...", "points": 15, "easier_id": 1}
```

A user challenge (`UserChallengeOut`) embeds it:

```json
{
  "id": 10, "challenge_id": 4, "challenge": {"...": "..."},
  "assigned_date": "2026-12-15", "status": "assigned | active | completed | skipped",
  "fear_before": null, "fear_after": null, "note": null, "completed_at": null
}
```

### `GET /challenges/today?accept_skip=false`

Response **200** (`TodayOut`):

```json
{
  "challenge": {"...UserChallengeOut...": ""} ,
  "easier_suggestion": null,
  "skip_offer": false,
  "skip_suggestion": null,
  "message": null
}
```

- On first call of the day, the next unhandled challenge is assigned (`status: "assigned"`).
- When all challenges are handled: `challenge: null`, `message: "all_done"`.
- When skip conditions are met: `skip_offer: true` and `skip_suggestion` holds the harder challenge.
- With `accept_skip=true` and a valid offer: today's target and earlier unhandled challenges become `skipped`, the suggested challenge becomes today's `assigned` row, `message: "skip_accepted"`.

### `GET /challenges/history`

Response **200**: list of all the user's challenge rows, newest `assigned_date` first, then newest id first. Includes completed, skipped, active and assigned rows.

### `POST /challenges/{challenge_id}/start`

Request: `{"fear_before": 6, "use_easier": false}` — `fear_before` integer 1–10; `use_easier` optional.  
Rules:

- `challenge_id` must be today's challenge, the next unhandled challenge when no row exists today, or today's challenge's easier variant.
- Starting a challenge that is already completed today returns **409**.
- Sending `use_easier=true` (or sending the easier variant's id) marks today's target `skipped` and activates the easier variant. The easier variant may be a repeat of an earlier challenge.

Response **200** (`StartOut`):

```json
{
  "challenge": {"...UserChallengeOut with status active and fear_before set...": ""},
  "easier_suggestion": {"...ChallengeOut or null...": ""},
  "message": null
}
```

`easier_suggestion` is present when `fear_before >= 8` and the challenge has an `easier_id`.  
Errors: 400 not today's challenge / no challenges left; 404 unknown challenge; 409 already completed today; 422 bad fear value.

### `POST /challenges/{challenge_id}/complete`

Request: `{"fear_after": 3, "note": "It went okay."}` — `fear_after` integer 1–10; `note` optional, max 500 characters.  
Response **200** (`CompleteOut`):

```json
{
  "challenge": {"...status completed...": ""},
  "points_awarded": 20,
  "total_points": 115,
  "streak": {"current": 4, "longest": 4, "total_points": 115, "last_active_date": "2026-12-15", "freeze_available": true},
  "message": null
}
```

`points_awarded = challenge.points + 5` when `fear_after < fear_before`, else `challenge.points`.  
Errors: 400 not today's challenge, or not started; 404 unknown challenge; 409 already completed today; 422 validation.

---

## Journal and mood

### `POST /journal`

Request: `{"text": "Today I asked a question.", "mood": "calm"}` — text 1–5000 characters; mood one of `happy`, `calm`, `neutral`, `low`, `stressed`.  
Safety check runs first with source `journal`.

Response **201** (`JournalCreateOut`):

```json
{
  "entry": {"id": 3, "created_at": "...", "mood": "calm", "text": "Today I asked a question."},
  "blocked": false,
  "safety": {"level": "SAFE", "matched": false, "payload": null},
  "emotion_hint": null
}
```

- **CRISIS:** nothing is saved. `entry: null`, `blocked: true`, `safety.level: "CRISIS"`, event logged.
- **DISTRESS:** entry is saved; `safety.level: "DISTRESS"` with payload; event logged.
- `emotion_hint` is always `null` unless the optional emotion model is enabled and available.

### `GET /journal`

Response **200**: list of entries, newest first, with decrypted `text`:

```json
[{"id": 3, "created_at": "...", "mood": "calm", "text": "Today I asked a question."}]
```

### `DELETE /journal/{entry_id}`

Response **204**. Errors: 404 (missing or belongs to another user).

### `POST /mood`

Request: `{"mood": "calm"}`  
Response **200**: `{"date": "2026-12-15", "mood": "calm"}`. One mood per user per day; posting again updates it. Errors: 422 invalid mood.

---

## Roleplay

### `GET /roleplay/scenarios`

Response **200**: four scenarios, localized, without scripted replies:

```json
[
  {
    "id": "introduce_yourself",
    "title": "Introduce yourself to a new classmate",
    "category": "social",
    "character": "Arjun",
    "character_description": "...",
    "goal": "...",
    "sample_sentence": "...",
    "difficulties": {
      "easy": {"behaviour": "..."},
      "medium": {"behaviour": "..."},
      "hard": {"behaviour": "..."}
    }
  }
]
```

Scenario ids: `parents_course_choice` (Papa), `say_no_to_friend` (Riya), `introduce_yourself` (Arjun), `interview_practice` (Ms. Sharma).

### `POST /roleplay/start`

Request: `{"scenario_id": "introduce_yourself", "difficulty": "easy"}` (`easy`, `medium`, `hard`).  
Response **201**:

```json
{
  "session_id": 12,
  "scenario": {"...RoleplayScenarioOut...": ""},
  "difficulty": "easy",
  "opening_message": "Oh, hi. Yes, this seat is free. You can sit here.",
  "max_turns": 10
}
```

Creates a `roleplay_sessions` row with metadata only. Errors: 404 unknown scenario; 422 bad difficulty.

### `POST /roleplay/message`

Request: `{"session_id": 12, "message": "Hi, I am Meera."}` — message 1–2000 characters.  
Response **200**:

```json
{
  "blocked": false,
  "reply": "Nice to meet you! I am Arjun. I just joined this week.",
  "ended": false,
  "safety": {"level": "SAFE", "matched": false, "payload": null},
  "messages": [
    {"role": "assistant", "content": "Oh, hi. Yes, this seat is free. You can sit here."},
    {"role": "user", "content": "Hi, I am Meera."},
    {"role": "assistant", "content": "Nice to meet you! I am Arjun. I just joined this week."}
  ]
}
```

- **CRISIS:** `blocked: true`, `reply: null`, `messages` unchanged, event logged with source `roleplay`.
- **DISTRESS:** message continues normally, `safety.level: "DISTRESS"` with payload.
- **Ended:** when the 10th bot turn happens, `ended: true`.
- LLM reply is keyword-guarded; unsafe text is replaced by a calm localized line.
- **Mock mode reply rules** (`LLM_PROVIDER=mock`): the reply depends on the student's message, not only on the turn number. Unclear text (for example `ooiuhn`, `kjkjp'`, `asdf`), a greeting, thanks, sorry, yes/ok, or a question gets a fitting reply in character from `app/data/roleplay_intents.json`, and the scripted scene does not move forward. Clear statements move the scripted scene to its next line. For example, in the Riya scene: `ooiuhn` gets "Sorry, I did not understand that. Can you write one clear sentence?", `Why are you asking me?` gets "I am asking because I have to submit it tomorrow...", and `Riya, I cannot do this today...` gets the next scene line.

Errors: 400 missing feedback rules; 404 session missing/expired/other user; 409 session already ended; 422 validation.

### `POST /roleplay/end`

Request: `{"session_id": 12}`  
Response **200**:

```json
{
  "session_id": 12,
  "feedback": {
    "summary": "...",
    "strengths": ["...", "..."],
    "improvements": ["...", "..."],
    "try_saying": ["...", "..."]
  },
  "saved": false
}
```

Pending feedback stays in memory. Calling again returns the cached feedback. Errors: 404 session missing/expired/other user.

### `POST /roleplay/{session_id}/save`

No body. Saves the pending feedback summary to `roleplay_sessions.feedback_json` and sets `saved: true`.  
Response **200**:

```json
{"id": 12, "scenario_id": "introduce_yourself", "difficulty": "easy", "started_at": "...", "feedback": {"...": "..."}}
```

Errors: 400 "Finish the practice and get feedback before saving."; 404 session not found or owned by another user. Saving an already-saved session again returns the stored summary.

---

## Reframe

### `POST /reframes/suggest`

Request: `{"negative_thought": "I am boring"}` (1–1000 characters).  
Response **200**:

```json
{"suggested_thought": "\"I am boring\" is one thought, not a fact...", "blocked": false, "safety": {"level": "SAFE", "matched": false, "payload": null}}
```

On CRISIS: `suggested_thought: ""`, `blocked: true`, `safety.level: "CRISIS"`; event logged with source `reframe`.

### `POST /reframes`

Request: `{"negative_thought": "...", "evidence": "...", "balanced": "..."}` — each 1–1000 characters.  
Response **201** (`ReframeCreateOut`):

```json
{"reframe": {"id": 1, "created_at": "...", "negative_thought": "...", "evidence": "...", "balanced": "..."}, "blocked": false, "safety": {"level": "SAFE", "matched": false, "payload": null}}
```

Safety source `reframe` checks the three fields together. CRISIS → `reframe: null`, `blocked: true`. DISTRESS → saved with payload. Errors: 422.

### `GET /reframes`

Response **200**:

```json
{
  "items": [{"id": 1, "created_at": "...", "negative_thought": "...", "evidence": "...", "balanced": "..."}],
  "examples": [{"id": 1, "negative_thought": "...", "evidence": "...", "balanced": "..."}]
}
```

`items` are the user's saved reframes, newest first. `examples` are the three static examples in the user's language.

---

## Calm tools

### `GET /calm/affirmation?lang=hi`

`lang` optional; defaults to the user's language.  
Response **200**: `{"affirmation": "...", "lang": "hi"}` — random choice from 15 affirmations.

### `GET /calm/gratitude` (extra endpoint)

Response **200**: `{"note": {"date": "2026-12-15", "items": ["...", "..."]}}` or `{"note": null}` when there is no note for today.

### `POST /calm/gratitude`

Request: `{"items": ["My lab partner helped me.", "Chai and samosa."]}` — 1 to 3 non-empty items, each up to 200 characters after trimming.  
Response **201** (`GratitudeCreateOut`):

```json
{"note": {"date": "2026-12-15", "items": ["My lab partner helped me.", "Chai and samosa."]}, "blocked": false, "safety": {"level": "SAFE", "matched": false, "payload": null}}
```

Safety source `gratitude` checks the joined items. CRISIS → `note: null`, `blocked: true`, nothing saved. Saving again on the same day replaces today's note. Errors: 422.

---

## Progress

### `GET /progress/summary`

Response **200**:

```json
{
  "nickname": "demo",
  "language": "en",
  "streak": {"current": 3, "longest": 4, "total_points": 115, "last_active_date": "2026-12-14", "freeze_available": true},
  "total_points": 115,
  "challenges_completed": 7,
  "total_challenges": 30,
  "current_level": 2,
  "mood_today": null,
  "average_fear_drop": 2.6,
  "latest_assessment": {"id": 2, "date": "...", "total": 12, "speaking": 3, "family": 3, "social": 2, "saying_no": 2, "exam_pressure": 2},
  "baseline_assessment": {"id": 1, "date": "...", "total": 9, "speaking": 2, "family": 2, "social": 1, "saying_no": 2, "exam_pressure": 2},
  "confidence_gain": 3,
  "quiz_due": false,
  "next_challenge": {"id": 8, "day": 8, "level": 2, "category": "...", "title": "...", "description": "...", "points": 15, "easier_id": 4}
}
```

- `streak.current` is the effective streak (see streak rules).
- `average_fear_drop` is the mean of `fear_before - fear_after` over completed challenges, rounded to 1 decimal, or `null`.
- `confidence_gain` is `latest.total - baseline.total` when at least two assessments exist, else `null`.
- `quiz_due` is true when there is no assessment or the latest is 7 or more days old.
- `next_challenge` is `null` when all 30 are handled.

### `GET /progress/charts`

Response **200**:

```json
{
  "mood": [{"date": "2026-12-09", "mood": "low", "value": 2}],
  "confidence": [{"date": "2026-11-24", "total": 9, "speaking": 2, "family": 2, "social": 1, "saying_no": 2, "exam_pressure": 2}],
  "activity": [{"date": "2026-12-02", "completed": 0}, "... 14 days ending today ..."],
  "fear": [{"date": "2026-12-02", "title": "Write three lines about how you feel", "before": 6, "after": 4}],
  "completed_total": 7
}
```

Mood values: happy 5, calm 4, neutral 3, low 2, stressed 1.

---

## Safety check

### `POST /safety/check`

Request: `{"text": "I feel hopeless", "source": "check"}` — text 1–5000 characters; `source` one of `check` (default), `journal`, `roleplay`, `reframe`, `gratitude`.  
Response **200** (`SafetyOut`):

```json
{
  "level": "DISTRESS",
  "matched": true,
  "payload": {"level": "DISTRESS", "title": "...", "message": "...", "steps": ["..."], "trusted": "...", "helpline_note": "...", "helplines": ["..."], "emergency_number": "112", "emergency": "..."}
}
```

For SAFE: `{"level": "SAFE", "matched": false, "payload": null}`. For CRISIS the full payload includes `continue_label`. Non-SAFE checks insert a `safety_events` row with the user id, level, source and time. Errors: 401, 422.

---

## Family and home stress

### `GET /family/overview`

Response **200**: four statements, five talk scripts, today's check-in (or `null`) and the last seven check-ins, all in the user's language.

```json
{
  "statements": [{"id": "marks", "text": "Someone at home checks my marks or attendance often."}],
  "scripts": [{"id": "marks", "title": "...", "situation": "...", "opening": "...", "say": "...", "ask": "...", "avoid": "..."}],
  "today": {"date": "2026-12-15", "score": 14, "band": "medium", "band_title": "Some pressure at home", "top_area": "compare"},
  "history": []
}
```

### `POST /family/checkin`

Request: `{"answers": {"marks": 4, "compare": 5, "argue": 2, "money": 3}}` — all four keys, each 1–5.  
Response **201**: the saved check-in and three tips. Score 4–8 is `low`, 9–14 is `medium`, 15–20 is `high`. `top_area` is the statement with the highest score. One row per user per day; a second save replaces it. Errors: 401, 422.

## Daily mood lift

### `GET /lift/today`

Response **200**:

```json
{
  "date": "2026-12-15",
  "suggested": [{"id": "talk", "icon": "💬", "title": "Message one person", "text": "..."}],
  "all_actions": ["...nine actions..."],
  "done": ["walk", "music"],
  "low_mood_days": 0,
  "gentle_note": false
}
```

`suggested` holds three actions that rotate by date. `low_mood_days` counts low or stressed mood check-ins in a row ending today or yesterday; `gentle_note` is true from three days.

### `POST /lift/today`

Request: `{"action_ids": ["walk", "music"]}`.  
Response **200**: `{"date": "2026-12-15", "done": ["walk", "music"]}`. Duplicates are removed and the list replaces today's saved actions. Errors: 401, 422 unknown id.

---

## Example session with curl

```bash
# Login as the seeded demo user
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"nickname":"demo","pin":"123456"}' | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# Today's challenge
curl -s http://127.0.0.1:8000/challenges/today -H "Authorization: Bearer $TOKEN"

# Start it with fear 6, then complete it with fear 4
curl -s -X POST http://127.0.0.1:8000/challenges/8/start -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"fear_before":6}'
curl -s -X POST http://127.0.0.1:8000/challenges/8/complete -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"fear_after":4,"note":"Said thank you to the lab assistant."}'

# Start a roleplay session
curl -s -X POST http://127.0.0.1:8000/roleplay/start -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"scenario_id":"introduce_yourself","difficulty":"easy"}'

# Safety check
curl -s -X POST http://127.0.0.1:8000/safety/check -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"text":"I am nervous about my presentation."}'
```
