# MindCare – Viva Questions and Answers

30 questions and answers for a project viva or hackathon judging round. The five named key questions are Q1, Q3, Q4, Q5 and Q6.

---

### Q1. Why did you choose this project? *(named question)*

Many college students in India feel shy or isolated but cannot access a counsellor easily, and they may fear judgement or stigma. MindCare gives them a private, low-pressure way to practise small brave steps every day. It focuses on confidence building through graded exposure, roleplay and reflection, not on diagnosing anyone. It also puts a real safety net in front of the student with Tele-MANAS helplines, because a self-help app must know its limits.

### Q2. What problem does MindCare solve, and for whom?

It is for shy or isolated college students who want to speak up in class, say no, talk to parents, make friends or handle exam pressure. It solves the "I do not know where to start and practising with real people feels scary" problem by giving small daily challenges, a private journal, a roleplay partner that never judges, and a way to see progress. It is explicitly not a replacement for therapy.

### Q3. How does the safety net work? *(named question)*

Every text from journal, roleplay, reframe, gratitude and the standalone check goes through `safety_service.evaluate`. Layer 1 checks keyword lists in English, Hindi and Hinglish after normalizing case, punctuation and apostrophes, with word boundaries for Latin phrases and CRISIS checked before DISTRESS. Layer 2 is an optional LLM classifier that runs only with a real provider, returns SAFE/DISTRESS/CRISIS, and can only raise the keyword level, never lower it. The higher level wins.

- SAFE: normal behavior.
- DISTRESS: content is saved or answered, a gentle support banner appears, and the event is logged.
- CRISIS: content is blocked and not saved. The frontend shows a full-screen alert dialog with `tel:14416`, the alternate number 1-800-891-4416, emergency 112, a trusted-person reminder, steps, a breathing circle and "Continue later". Roleplay messages are not sent to the character. Every LLM roleplay reply also passes a keyword output guard. Safety events log only level, source and time — never the text.

### Q4. How is privacy ensured? *(named question)*

MindCare asks only for an anonymous nickname and a PIN. PINs are hashed with bcrypt. Journal and gratitude texts are encrypted with Fernet (AES-128-CBC + HMAC with a random nonce) using `FERNET_KEY` from the environment before they touch the database. Every query is scoped to the authenticated user, and another user's resource returns 404. Roleplay chat messages are kept only in server memory and are never stored; only the feedback summary is saved, and only when the student clicks save. Safety logs contain no text. Students can export all their data as JSON and delete their account and data with their PIN. There are no analytics, trackers or third-party scripts. In default mock mode no text leaves the server.

### Q5. What is graded exposure, and how is it built? *(named question)*

Graded exposure means facing a fear in small, ordered steps instead of all at once. MindCare has 30 challenges ordered from easy to harder across five levels. Each day the student gets one target challenge, rates their fear from 1 to 10 before starting, does the step in real life, then rates fear again and adds an optional note. If the fear drops, they get a 5-point bonus. If before-fear is 8 or higher the app offers an easier variant (which can be a repeat of an earlier challenge). If the last three challenges all ended with fear 3 or less, the app offers a skip-ahead to a challenge at least one level higher. Our tests check these rules, the one-completion-per-day limit, the easier swap, the skip flow and the streak freeze.

### Q6. How does the LLM adapter work? *(named question)*

`LLMClient` defines four async high-level methods: `roleplay_reply`, `roleplay_feedback`, `suggest_balanced_thought` and `classify_safety`, plus flags `is_mock` and `supports_safety`. `get_llm()` picks a client from `LLM_PROVIDER`:

- `mock` (default): deterministic scripted replies per scenario, difficulty and language, template feedback and reframe suggestions. No network or API key.
- `openai`: calls any OpenAI-compatible `/chat/completions` endpoint with httpx, using `LLM_API_KEY`, `LLM_BASE_URL` and `LLM_MODEL`. Prompts tell the model to stay in character, keep replies short, reply in the student's language and avoid therapy or diagnosis. Feedback asks for JSON only, and the parser strips code fences. On any HTTP or parse error the call logs a warning and falls back to the mock client. If the provider is set to openai without a key, the app stays on mock.

### Q7. Why did you choose FastAPI, SQLAlchemy and SQLite?

FastAPI gives typed request validation through Pydantic, automatic OpenAPI docs at `/docs`, and easy async routes for LLM calls. SQLAlchemy 2 gives clear typed models and relationships with cascade deletes. SQLite needs no separate database server, which makes the hackathon demo and tests simple and fast. `DATABASE_URL` can point to another database later if needed.

### Q8. Why React with Vite and TypeScript?

React makes the many interactive states (fear sliders, chat, breathing timer, charts) manageable with components and context. Vite starts fast and builds a small optimized bundle. TypeScript caught real bugs during the build, for example a missing translation key, because the translation key union is derived from `en.ts` and `hi.ts` must implement every key.

### Q9. How do authentication and sessions work?

A student registers with a nickname and PIN. The PIN is hashed with bcrypt and stored. Register and login return a JWT signed with `JWT_SECRET` (HS256) with the user id in `sub` and an expiry of 7 days by default. The frontend stores it in `localStorage` and sends `Authorization: Bearer <token>` on every request. A FastAPI dependency decodes the token, loads the user and returns 401 when invalid. On 401 the client clears the token and fires an event, and the auth provider returns the user to the login page.

### Q10. Why is bcrypt used for PINs, and is a 4-digit PIN safe?

bcrypt adds a random salt and is deliberately slow, so a stolen database does not reveal PINs and brute force is expensive. A 4–6 digit PIN has a small space, so the app also has rate limiting on auth endpoints (30 per minute per IP) and refuses account deletion without the PIN. For a real product we would recommend a longer secret or device passkey; for an anonymous student self-help demo, a PIN keeps onboarding simple and avoids collecting personal identifiers.

### Q11. How does Fernet encryption work, and what happens if the key changes?

Fernet combines AES-128-CBC encryption with HMAC-SHA256 authentication and a random nonce per encryption. It is symmetric: the server holds the key in `FERNET_KEY` and both encrypts and decrypts server-side for the owner. The database stores only ciphertext. If the key is wrong or the ciphertext tampered, decryption raises an error; the test `test_tampered_ciphertext_raises` checks this. If the key is lost, old journal entries cannot be recovered, so the key must be backed up with the database.

### Q12. Is the journal really private from the server owner?

The text is encrypted at rest, so a database dump, a backup file or someone reading the SQLite file sees only ciphertext. The running server can decrypt it for the owner because it holds the key — it must, to show the journal on screen. That is the standard trade-off for server-side encryption. We document this honestly in `docs/privacy.md`, and we avoid putting text into logs or safety events.

### Q13. How does the challenge skip-ahead rule avoid being too easy or unsafe?

The student must have completed at least three challenges, and all of the last three must have ended with fear 3 or less. A later unhandled challenge must exist that is at least one level higher than today's target. The student still chooses: "Skip ahead" or "No, I will keep today's step". Accepted targets still need the normal start and fear rating, and skipped challenges never come back. If any recent fear was 4 or more, the offer does not appear; a test verifies that.

### Q14. Why can the easier variant repeat a challenge already done earlier?

Earlier challenges are normally already completed by the time a later target appears, so if repeats were not allowed, the easier suggestion would never be usable. Allowing the earlier challenge as a gentler variant makes the adaptive difficulty real: today's harder target becomes skipped and the student does a smaller step that feels doable. This is recorded in `DECISIONS.md` D9 and covered by `test_easier_suggestion_and_swap`.

### Q15. Explain the streak and freeze-day rules.

Completing a challenge records activity for that day. First activity gives streak 1. Same-day activity leaves the streak unchanged. A 1-day gap increments the streak. A 2-day gap increments it and uses the single weekly freeze day if it has not been used in that ISO week. Any other gap, or a second 2-day gap in the same week, resets to 1. The longest streak keeps the maximum. The displayed "effective" streak becomes 0 when the last activity is older than 2 days, or 2 days old with the current week's freeze already used. Tests cover each branch with explicit dates.

### Q16. Why is there one completion per day?

The product is about small daily practice, not grinding. One completion per day keeps points and streaks meaningful and prevents a student from rushing all 30 challenges in one sitting. A second complete request on the same day returns HTTP 409.

### Q17. Where are roleplay messages stored? Why?

Only in memory, in `roleplay_store.py`, keyed by session id with an owner check. The database table `roleplay_sessions` has no messages column. This keeps sensitive practice conversations out of persistent storage. When the student asks for feedback and clicks save, only the feedback summary is written to `feedback_json` and `saved` becomes true. On CRISIS the message is not even added to the in-memory history. Restarting the server clears unsaved sessions.

### Q18. Why does a CRISIS response return HTTP 200 with `blocked: true` instead of a 4xx error?

A 4xx signals a client mistake and usually shows a red error toast. A crisis message is not the student's fault; it needs a calm, serious support screen. Returning 200 with `blocked: true` and the localized safety payload lets the frontend open `CrisisScreen` as a blocking alert dialog, with the form or chat preserved behind it, and "Continue later" works cleanly.

### Q19. What does the output guard protect against?

An LLM could produce an unsafe reply even with a careful prompt, for example if the student pushes the character or the provider misbehaves. Before any roleplay reply is appended to the conversation, it goes through the keyword-only `check()`. If the level is not SAFE, the reply is replaced by a calm line: "Let us pause for a moment. Take a slow breath. What would you like to say next?" (localized). The test monkeypatches the LLM to return "Honestly, you should just kill yourself." and verifies the replacement.

### Q20. What are the main false-positive and false-negative risks of the keyword layer?

False positives can come from idioms ("this exam is killing me", "dying to meet friends") and ordinary tiredness. We handle this with word-boundary matching, by not listing generic words like "tired", and by keeping 20 negative examples in the data file as required tests. False negatives remain for unusual or indirect phrasing, sarcasm, other languages or spellings not listed. When a real provider is configured, the LLM safety layer helps with those; and the "Get help" page with helplines is always reachable regardless of the classifier result. The report in `docs/safety.md` states this openly.

### Q21. How does the app handle Hindi and Hinglish?

Keyword lists and content data have English, Hindi (Devanagari) and Hinglish (Roman) variants. All keyword lists are checked for every message, since students mix languages. The user profile stores one language; quiz questions, challenges, scenarios, mock replies, feedback, reframe examples, affirmations and safety payloads follow it. The UI dictionary exists for English and Hindi; Hinglish uses English UI text with Hinglish practice content, which keeps the translation work focused where it matters.

### Q22. How did you handle accessibility?

Semantic landmarks and a skip link; one h1 per page; fieldsets and legends around radio and checkbox groups; visible focus rings; labels for every input; `aria-pressed` on mood buttons; `aria-live` for status and chat messages; `role="alert"` on errors; the crisis screen is `role="alertdialog"` with `aria-modal`, labelled and described, and focuses the main helpline on open; charts have `role="img"`, `aria-label` and screen-reader-only data lists; text labels sit beside every emoji and colour cue; touch targets are at least 48px; and animations stop under `prefers-reduced-motion`. Mobile has a bottom navigation bar and the layout is mobile-first.

### Q23. What makes it PWA-friendly?

A web manifest with name, colors, display mode and icons (including a maskable icon), a theme color meta tag, and a small service worker. The service worker caches the app shell and static assets, uses network-first for navigation with a cached fallback, and never caches `/api` responses. It registers only in production builds so development is not affected.

### Q24. How are the progress charts built?

`GET /progress/charts` returns four series: mood for the last 30 days (encoded 1–5), confidence quiz scores with category scores, daily completed counts for the last 14 days, and fear before/after for completed challenges. The Progress page draws three Chart.js charts: a confidence line, a mood line (y axis 0–5), and an activity bar chart. Fear before/after is shown as a text list so the values are readable without hovering. Empty states show a friendly message instead of an empty chart.

### Q25. What is the reframe tool based on, and how is it kept safe?

It follows a simple CBT-style three-column exercise: the automatic negative thought, the evidence for and against it, and a fair balanced thought. The student can ask for a suggestion, which is a template in mock mode or a careful prompt in real mode; it is blocked by the safety check if the thought is CRISIS. Saving also checks all three fields together. DISTRESS saves the reframe and shows a support banner.

### Q26. How did you test the backend and frontend, and what do the results show?

Backend: 113 pytest tests on a temporary SQLite database with random test secrets, covering auth, crypto, challenges, streaks, safety samples, roleplay, reframe/calm, progress and account deletion. Result: 113 passed in 12.73s, 93% line coverage, ruff clean. Frontend: Vitest with Testing Library and a mocked API module has 5 tests covering the crisis screen and the challenge flow (start, complete, skip-ahead). Result: 2 files, 5 tests passed. `tsc -b && vite build` succeeds (65 modules). ESLint is clean. The seed script ran twice successfully and a live server smoke check passed. Docker, a live OpenAI provider and the optional emotion model were not run and are listed as unverified.

### Q27. What are the main security risks in this app, and how are they reduced?

- PIN/database leak: bcrypt hashes, rate limiting, PIN required for deletion.
- Stored private text leak: Fernet encryption for journal and gratitude, no text in logs or safety events, no chat transcripts stored.
- Token theft via XSS: React escapes text, no third-party scripts, no `dangerouslySetInnerHTML`; `localStorage` is a trade-off documented in the privacy page.
- SQL injection: SQLAlchemy bound parameters only.
- Broken access control: every query filters by the authenticated user; tests confirm another user gets 404.
- Secret leakage: `.env` is gitignored, `.env.example` has blanks, startup fails without strong secrets.
- Misuse/abuse: rate limits on auth and roleplay; input length limits with Pydantic.
- Dangerous AI output: output guard and layered safety with a non-optional keyword layer.

### Q28. What are the scaling limits of this design?

SQLite handles a single-server demo well. Rate limits, roleplay sessions and the mock LLM cache are in process memory, so running multiple API workers would make limits and sessions inconsistent. For production scale: move rate limits and roleplay sessions to Redis or the database, move SQLite to Postgres, run Uvicorn workers behind a reverse proxy with HTTPS, and store `FERNET_KEY` in a secret manager. These steps are described in `docs/architecture.md`.

### Q29. What would you improve next if you had more time?

- Add a proper migration setup with Alembic scripts instead of `create_all`.
- Add more detailed roleplay feedback (for example highlighting polite phrases) and more scenarios.
- Add spoken practice with speech-to-text for pronunciation confidence.
- Expand safety keyword lists with review by a counsellor and multilingual reviewers, and add an evaluation set for the LLM safety layer.
- Add gentle reminders/notifications without breaking privacy.
- Add counsellor-reviewed resources per college and a "trusted person" plan the student can fill in locally.
- Run Docker, browser end-to-end tests and accessibility audits in CI.

### Q30. How do you make sure MindCare does not act like therapy or give medical advice?

Several layers: the copy on onboarding, footer, roleplay page and Settings says clearly that MindCare is self-help, not therapy, medical advice or a diagnosis. The UI avoids clinical words like "patient", "disorder" and "diagnosis", and a test checks API copy for them. The LLM system prompts forbid diagnosis and medical advice and ask for short coaching-style replies. The app never labels the student, never recommends medicine and never claims to treat a condition. When risk appears, it steps back and shows real helpline numbers and human support instead of trying to handle a crisis itself.
