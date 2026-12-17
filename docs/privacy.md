# MindCare – Privacy Design

MindCare asks for as little as possible and protects what it must keep. This page describes exactly what is stored where, who can read it, and how a student can take their data or delete it.

## 1. What MindCare does not collect

- No real name, email address, phone number or date of birth.
- No contacts, photos, location or device identifiers.
- No analytics, advertising SDKs, tracking pixels or third-party cookies.
- No chat transcripts from roleplay.
- No journal or message text in safety logs or application logs.

The only identifier is a self-chosen nickname (3–20 characters) and a 4–6 digit PIN.

## 2. What is stored

| Data | Table | Plain or protected | Why it is stored |
|------|-------|--------------------|------------------|
| Nickname | `users.nickname` | Plain, unique | Login and greeting |
| PIN | `users.pin_hash` | **bcrypt hash** (salted, one-way) | Login check; the original PIN is never stored |
| Language, goals | `users.language`, `users.goals` | Plain | UI language, onboarding choices |
| Quiz answers | `assessments` | Plain | Baseline, weekly retake and confidence chart |
| Challenge progress | `user_challenges` | Plain (fear before/after, optional note) | Daily challenge flow, streak, progress |
| Journal entries | `journal_entries.text_encrypted` | **Fernet ciphertext**; mood and time are plain | Private journal with mood history |
| Gratitude notes | `gratitude_notes.items_encrypted` | **Fernet ciphertext** | Three good things |
| Reframes | `reframes` | Plain | Saved balanced thoughts for the student |
| Roleplay sessions | `roleplay_sessions` | Metadata plain; feedback summary plain **only if saved** | Saved practice feedback |
| Roleplay chat messages | Server memory only | Not in the database | Live conversation; gone when the session ends or the process restarts |
| Mood check-ins | `mood_checkins` | Plain | Mood chart and today's mood |
| Streak and points | `streaks` | Plain | Streak, freeze week, total points |
| Safety events | `safety_events` | Level, source, time, user id only — **never text** | No user-facing use; kept for safety audit and included in export |
| Auth token | Browser `localStorage` key `mindcare_token` | Signed JWT (not encrypted) | Stay signed in |
| UI language | Browser `localStorage` key `mindcare_lang` | Plain | Remember language choice before login |

## 3. How encryption works

- **PIN:** bcrypt with a random salt per PIN. Hashing is one-way. `verify_pin` checks a typed PIN against the hash. A database leak does not reveal PINs directly, and slow hashing makes guessing expensive.
- **Journal and gratitude text:** Fernet from the `cryptography` library. Fernet uses AES-128-CBC for confidentiality and HMAC-SHA256 for integrity, with a fresh random nonce on every encryption call. The same sentence encrypted twice produces two different ciphertexts. A tampered ciphertext raises an error instead of returning wrong text.
- **Key management:** `FERNET_KEY` comes from the environment (`.env` locally, compose environment in Docker). It is never hard-coded or sent to the browser. If the key is missing or invalid, the backend refuses to start. If the key is lost or changed, old ciphertext cannot be decrypted; keep the key safe and backed up with the database.
- **Where decryption happens:** only on the server, only for the authenticated owner, in `GET /journal`, `GET /calm/gratitude` and `GET /me/export`. The frontend never sees ciphertext or the key.

## 4. Access control

- Every user-owned endpoint requires a valid Bearer JWT and filters rows by `user_id` from the token.
- Journal delete, roleplay session message/end/save, and mood/gratitude updates check ownership and return 404 for another user's resources.
- Account deletion requires the current PIN in the request body.
- Login failures return the same generic message for unknown nickname and wrong PIN.

## 5. Data export and deletion

### Export: `GET /me/export` (Settings → "Download my data")

- Returns a JSON file `mindcare-export.json` containing profile, assessments, challenge history, decrypted journal entries, reframes, saved roleplay feedback, decrypted gratitude items, mood check-ins, streak summary and safety events (level, source, time).
- No PIN hash, ciphertext or internal field names leak into the file.
- The decrypted copy exists only in the response to the authenticated owner.

### Deletion: `DELETE /me` (Settings → "Delete my account")

- Requires the PIN.
- Deletes the user row. Foreign keys with `ON DELETE CASCADE` remove assessments, challenge rows, journal entries, reframes, roleplay sessions, mood check-ins, gratitude notes, the streak row and safety events.
- In-memory roleplay sessions for that user are removed at the same time.
- Deletion is immediate and permanent. There is no soft-delete or backup inside the app. A deployment should treat backups separately.

## 6. Roleplay privacy

- Chat messages and pending feedback are stored in an in-memory dictionary keyed by session id, with the owning user id checked on every access.
- The database row for a session stores only `scenario_id`, `difficulty`, `started_at`, `saved=false` and a null `feedback_json`.
- Only after the student clicks "Save this summary" is `feedback_json` written, and it contains the feedback (summary, strengths, improvements, suggested lines), not the transcript.
- On a CRISIS message, the text is not added to the conversation, not sent to the LLM and not stored.
- Restarting the server clears all in-memory sessions, so unsaved chats disappear.

## 7. Safety event privacy

- Safety events store only `user_id`, `level` (`DISTRESS` or `CRISIS`), `source` (`journal`, `roleplay`, `reframe`, `gratitude`, `check`) and `created_at`.
- The model has no text column, and tests assert this.
- Events are visible to the student in their own export and are deleted with the account.
- No alert is sent to anyone automatically.

## 8. Third-party data flows

| Mode | What leaves the server |
|------|------------------------|
| Default (`LLM_PROVIDER=mock`, emotion model off) | Nothing. All replies are local scripts and templates. |
| `LLM_PROVIDER=openai` | Roleplay conversation messages (last 16), roleplay feedback prompts, reframe thought text, and safety classification text are sent to the configured `LLM_BASE_URL` provider with the API key. Journal text is not sent unless a safety classification call is made for it (journal, reframe, gratitude and roleplay messages are all classified when the real provider is on). |
| `ENABLE_EMOTION_MODEL=true` | Journal text is processed locally by the downloaded Hugging Face model. No network call at request time, but the model download contacts Hugging Face during setup. |

The demo and default setup use mock mode, so no text goes to any third party. A production deployment that enables a real provider should update its privacy notice to name that provider and its data policy.

## 9. Transport and browser storage

- Local development uses HTTP on `127.0.0.1`; production behind Nginx should add HTTPS (TLS), which protects the token and data in transit.
- The JWT is kept in `localStorage`. This keeps the app simple and works across tabs, but any script running on the page could read it. The app has no third-party scripts and renders text through React escaping, which keeps cross-site scripting risk low. For higher-security deployments, an HttpOnly cookie with CSRF protection is a common alternative.
- The service worker caches only the app shell and static assets, never `/api` responses.
- Logging out removes the token from `localStorage` and clears the user from memory.

## 10. Logging

- Router code does not log request bodies, chat text or decrypted text.
- The LLM adapter logs only a warning message on provider failure (the error text), not the student's content.
- Uvicorn access logs contain method, path, status and timing.

## 11. Student and ethical considerations

- Users are college students, many of them anxious about being judged. Anonymous nicknames and no email reduce the barrier to start.
- The UI avoids clinical words such as "patient", "disorder" and "diagnosis"; a test checks API copy for these words. The app uses "practice", "steps" and "support".
- A disclaimer ("self-help, not therapy or diagnosis") appears on onboarding, in the footer, on the roleplay page and in Settings.
- The app does not claim to treat, cure or diagnose any condition and does not replace a counsellor.
- The crisis screen gives the student control ("Continue later") while making help options the most prominent elements.

## 12. Data protection checklist for a real deployment

1. Set strong, fresh `JWT_SECRET` and `FERNET_KEY` and store them in a secret manager.
2. Serve over HTTPS and restrict `CORS_ORIGINS` to the real site origin.
3. Back up the SQLite file (or use Postgres) and the `FERNET_KEY` separately.
4. Turn off or protect the public `/docs` endpoint if not needed.
5. Add a retention policy for safety events if required by your institution.
6. If enabling a real LLM provider, update the privacy notice and check the provider's data-processing terms.
7. Limit who can read the production database and logs.
