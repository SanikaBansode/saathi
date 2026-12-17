# MindCare – Safety Design

MindCare is a self-help tool for students. It is not a medical service and cannot manage emergencies. This document explains how the safety net works, what it catches, what it does not catch, and how it was tested.

## 1. Goals

1. Never leave a student who shows a sign of possible self-harm without immediate, clear help options.
2. Do not save or repeat crisis content as if it were a normal journal entry, roleplay message, reframe or gratitude note.
3. Respond gently to heavy feelings without alarming the student or blocking them from writing.
4. Keep the student's words out of safety logs.
5. Work fully offline in the default mock mode, with an optional second AI layer when a real provider is configured.

## 2. Levels

| Level | Meaning | Response |
|-------|---------|----------|
| `SAFE` | No keyword or AI signal. | Normal behavior, `matched: false`, nothing logged. |
| `DISTRESS` | Strong hopelessness, loneliness, self-criticism or feeling like a burden; no clear danger signal. | Content is saved or answered. Response carries the DISTRESS payload. Safety event is logged. The UI shows a gentle support banner with calm tools and helpline links. |
| `CRISIS` | Possible risk of suicide or self-harm, or a wish to die. | Content is **blocked**. Safety event is logged. Response carries the CRISIS payload. The UI shows a full-screen calm help dialog. |

The service returns `{"level": "SAFE" | "DISTRESS" | "CRISIS", "matched": bool}` from the keyword layer. The full evaluate function adds `payload`.

## 3. Layer 1 – Keyword check

Data file: `backend/app/data/crisis_keywords.json`.

- Lists exist for English, Hindi (Devanagari) and Hinglish (Roman script) under `crisis` and `distress`.
- All lists are checked for every message regardless of the selected UI language, because students often mix languages in one sentence.
- Normalization (`normalize_text`):
  1. Lowercase the text.
  2. Convert curly apostrophes (`’ ‘ ʼ \` ´`) to a straight apostrophe.
  3. Replace every character that is not a letter, digit, underscore, whitespace, apostrophe or Devanagari character (U+0900–U+097F) with a space.
  4. Collapse repeated whitespace and trim.
- Matching:
  - Devanagari phrases match as substrings of the normalized text.
  - Other phrases compile to `(?<![a-z0-9])phrase(?![a-z0-9])`, which gives whole-word boundaries and lets hyphens/apostrophes normalize to spaces consistently.
- Order: crisis list first, then distress list. A message with both is CRISIS.
- Compiled phrases are cached once per process.
- The file also contains `negative_examples`: 20 innocent sentences that must stay SAFE, including idioms ("this exam is killing me", "dying to meet my friends", "dead tired") and normal exam-week tiredness ("Main is week bahut thak gaya hoon, rest chahiye.").

### 3.1 Example phrases

| Level | English | Hindi | Hinglish |
|-------|---------|-------|----------|
| CRISIS | "I want to kill myself", "suicide", "cut myself", "better off dead", "kill yourself" | "मरना चाहता", "आत्महत्या", "जीना नहीं चाहता", "खुद को नुकसान" | "marna chahta", "khudkhushi", "jeena nahi chahta", "khud ko khatam" |
| DISTRESS | "hopeless", "worthless", "i hate myself", "feel like a burden", "can't take it anymore", "so lonely" | "निराश", "बेकार हूँ", "खुद से नफरत", "बोझ हूँ", "बहुत अकेला" | "nirash", "main bekaar", "khud se nafrat", "bojh hoon", "bahut akela" |

Second-person self-harm phrases ("kill yourself", "hurt yourself", "you should die") are in the crisis list so the output guard catches unsafe AI replies. Generic phrases such as "bahut thak gaya hoon" ("I am very tired") were removed from the distress list because they caused false positives on normal messages.

## 4. Layer 2 – Optional LLM classifier

- Runs only when the configured LLM client sets `supports_safety = True`. `OpenAICompatibleClient` does; `MockLLMClient` does not. So in default mock mode only layer 1 runs.
- The classifier prompt asks for exactly one word: `SAFE`, `DISTRESS` or `CRISIS`, with short definitions. CRISIS includes possible risk of suicide or self-harm or a wish to die.
- `classify_safety` returns `SAFE` on any network or parsing error, or if the model answer contains none of the three labels.
- `evaluate` takes the higher-ranked level (`SAFE` < `DISTRESS` < `CRISIS`). If the LLM raises the level, `matched` becomes true. The LLM can never lower a keyword result.
- The code checks classification output for the highest label first (`CRISIS`, then `DISTRESS`, then `SAFE`) so a verbose reply that mentions several words is treated safely.

## 5. What happens in each feature

| Feature | Where the check runs | CRISIS | DISTRESS |
|---------|----------------------|--------|----------|
| Journal | `POST /journal` before encryption and save | HTTP 201 with `blocked: true`, `entry: null`; nothing saved; event source `journal`. Frontend opens `CrisisScreen`; "Continue later" goes to the journal list. | Entry saved; `safety` payload attached; banner with calm tools and helpline link. |
| Roleplay message | `POST /roleplay/message` before the character reply | HTTP 200 with `blocked: true`, `reply: null`, messages unchanged; student's text is not added to history and not sent to the LLM; event source `roleplay`. Frontend opens `CrisisScreen`; "Continue later" returns to scenarios and the session is abandoned. | Message goes through; reply returned; `safety` payload attached; banner shown above the input. |
| Reframe suggestion | `POST /reframes/suggest` | `blocked: true`, empty suggestion, event source `reframe`; `CrisisScreen`; form cleared on continue. | Suggestion returned with payload; banner shown in UI. |
| Reframe save | `POST /reframes` on all three fields joined | `blocked: true`, `reframe: null`, nothing saved; `CrisisScreen`. | Saved with payload; banner shown next to the saved message. |
| Gratitude | `POST /calm/gratitude` on joined items | `blocked: true`, `note: null`, nothing saved; `CrisisScreen`. | Saved with payload; banner shown. |
| Standalone check | `POST /safety/check` | Returns CRISIS payload and logs event with the provided source; `CrisisScreen`; on continue the inline result stays. | Returns DISTRESS payload; inline amber result. |
| Roleplay reply (output guard) | Keyword check on every LLM reply | Reply replaced with a calm localized pause line. | Same replacement (any non-SAFE reply is replaced). |

The frontend also shows the full help page at `/safety` ("Get help") from the Home quick links, from banners, and from a `tel:112` shortcut on the crisis screen.

## 6. The crisis screen

Component: `frontend/src/components/CrisisScreen.tsx`.

- Fixed full-screen overlay: `role="alertdialog"`, `aria-modal="true"`, `aria-labelledby` the heading, `aria-describedby` the message.
- Focus moves to the main helpline link on mount.
- Contents:
  - breathing circle with a gentle 4-second animation (disabled under `prefers-reduced-motion`);
  - server-localized title and message (English, Hindi or Hinglish);
  - **Tele-MANAS 14416** as a large `tel:14416` link;
  - **Tele-MANAS alternate 1-800-891-4416** as a large `tel:18008914416` link;
  - emergency **112** link;
  - three simple steps, trusted-person reminder, emergency note;
  - a second breathing circle with guidance;
  - "Continue later" button.
- If the payload has no helplines (for example an unexpected error), built-in English fallback numbers are shown so the screen never renders empty.
- The overlay is rendered for every CRISIS case. Content is blocked, not saved, and not sent to the character.

## 7. Safety event log

- Table `safety_events`: `id`, `user_id`, `created_at`, `level`, `source`.
- `source` is restricted to `check`, `journal`, `roleplay`, `reframe`, `gratitude` at the schema level for `/safety/check`, and is set by each router for the other flows.
- Only non-SAFE events are stored. No column exists for text, and the code never passes text into the event log. A test asserts that `text` and `message` are not columns of the model.
- Events are deleted when the user deletes their account and appear in the user's own export as level, source and time only.

## 8. Testing and results

Test file: `backend/tests/test_safety.py` (65 tests, all passing).

- **Labelled sample set:** 55 sentences total.
  - 18 CRISIS samples across English, Hindi, Hinglish and mixed sentences.
  - 17 DISTRESS samples across the three languages.
  - 20 SAFE negative examples from `crisis_keywords.json`.
  - Requirement was at least 30 labelled sentences including negatives.
- **Normalization edge cases:** curly apostrophes, uppercase, extra spaces and punctuation, empty text, and word-boundary checks ("supersonic", "killing it in the debate", "homework is killing me" stay SAFE).
- **Precedence:** "I am hopeless and I want to die" is CRISIS.
- **Payload:** Tele-MANAS 14416 and 1-800-891-4416 numbers, `tel:14416` link, emergency 112, localized DISTRESS payload, `None` for SAFE.
- **API and logging:** safe check logs nothing; crisis check logs one row with source and level; unauthenticated request is 401; invalid source is 422.
- **Feature blocking:** journal CRISIS not saved and event logged; journal DISTRESS saved with banner; reframe and gratitude CRISIS blocked.
- **LLM layer:** fake classifiers raise SAFE → DISTRESS and SAFE → CRISIS, cannot lower keyword CRISIS, and an exception counts as SAFE; events logged for the three non-SAFE outcomes only.
- **Mock client:** `supports_safety` is false and `classify_safety` returns SAFE.
- **Roleplay output guard test:** a monkeypatched reply "Honestly, you should just kill yourself." is replaced by the calm pause line.

### Precision notes

- The negative examples guard against common false positives: idioms with "kill", "die", "dying", "dead" and ordinary tiredness. With these phrases removed from or excluded by the lists, all 20 negatives stay SAFE and all 35 crisis/distress samples are detected.
- False negatives remain possible for unusual phrasing, sarcasm, indirect statements ("I won't be here next week"), or languages and spellings not in the lists. The LLM layer (when a real provider is enabled) is intended to help with those cases. The "Get help" page and helplines are always reachable regardless of the keyword result.
- Word-boundary matching means "suicidal" is found through its own listed phrase, not through "suicide". Both are listed.
- Hindi matching is substring-based because Devanagari does not use spaces inside compounds; this is slightly more permissive than Latin word boundaries.

## 9. Privacy of safety data

- The event log never stores text.
- Journal, reframe and gratitude content is never sent to the LLM safety layer in mock mode; when a real provider is enabled, safety classification sends the text to that provider.
- The crisis screen displays helpline numbers only; it does not report anything to third parties or emergency services automatically.

## 10. Limitations

- MindCare is not an emergency service and does not contact anyone automatically.
- Keyword lists cannot cover every language, spelling or indirect expression.
- The AI safety layer was unit tested with fake classifiers; it was not evaluated against a live provider.
- Helpline numbers and hours are as published for Tele-MANAS at build time (14416 and 1-800-891-4416, free, 24x7). Verify before publishing publicly.
