# MindCare – 3-Minute Demo Script

**Demo account:** nickname `demo` · PIN `123456`  
**Default URL:** http://127.0.0.1:8000 (one server) or http://127.0.0.1:5173 (dev with Vite) or http://127.0.0.1:8080 (Docker)  
**Mode:** offline mock LLM (no API key needed)

## Before the demo (5-minute checklist)

1. Start the app from the `mindcare` folder: `backend/.venv/Scripts/python.exe scripts/run_server.py` (Windows) or `backend/.venv/bin/python scripts/run_server.py` (macOS / Linux). This one server runs the API and the web app on port 8000. No Node.js is needed.
2. Reset the demo data so the numbers match this script:
   `backend/.venv/Scripts/python.exe scripts/seed_data.py`
3. Open http://127.0.0.1:8000 in a desktop browser. Keep the browser zoom at 100% and a second tab on http://127.0.0.1:8000/docs in case a judge asks about the API.
4. Check that http://127.0.0.1:8000/health shows `"status":"ok"` and `"llm_provider":"mock"`.
5. Alternative: for Vite dev mode, run the backend and `npm run dev` in `frontend/`, then open http://127.0.0.1:5173. If a page shows "Cannot reach the server", see `docs/runbook.md`.

Seeded state after reset:

- Home: greeting "Hello, demo", current streak 3 days, best 4 days, 115 points, level 2, 7 of 30 challenges done.
- Weekly check-in prompt is visible (last quiz was 7 days ago).
- Today's challenge is day 8: "Thank someone who helped you".
- 7 mood check-ins, 2 quiz results (9 → 12), 3 encrypted journal entries, 1 reframe, 1 saved roleplay feedback, 1 gratitude note.

## Script

### 0:00 – 0:15 | Open and set the frame

- Show the Welcome page with the calm blue/lavender design and the disclaimer at the bottom.
- **Say:** "MindCare is a private confidence coach for shy college students in India. It is self-help, not therapy or diagnosis. Students get small daily challenges, an encrypted journal, a roleplay coach, calm tools and a safety net with Tele-MANAS helplines."
- Click **"I already have an account"**. Click the demo box button to fill `demo` / `123456`, then **Sign in**.

### 0:15 – 0:45 | Home and check-in

- Show the Home page: streak card (3 days), points (115), level (2), weekly check-in prompt, today's challenge card.
- Point at the mood question. Click **Calm** (😌). Wait for "Mood saved for today."
- **Say:** "Every tool is one tap away. The weekly check-in prompt appears automatically after seven days."
- Click **"Open today's challenge"**.

### 0:45 – 1:30 | Today's challenge (graded exposure)

- Show day 8 card: "Thank someone who helped you", 15 points, level 2.
- Move the fear slider to **6**. Click **"I will do it"**.
- Show the active panel: "Now do it in real life", "Before you started, you rated your fear 6 out of 10."
- Move the after-fear slider to **4**. Type a short note: `Thanked the lab assistant who showed me the printer.` Click **"Mark as done"**.
- Show the result: "You did it!", +20 points (15 base + 5 for fear drop), total points, streak 4 days. Point at the history list.
- **Say:** "If fear were 8 or more, MindCare would offer an easier variant. After three easy completions in a row, it offers a skip-ahead to a harder challenge. Points, streak and the freeze day are all tested rules."

### 1:30 – 2:00 | Journal and the safety net

- Click **Journal** in the navigation, then **New entry**.
- Choose mood **Okay**, type: `I felt nervous before asking, but it went fine.` Click **Save entry**. Show the saved confirmation and encrypted privacy note. Click **Journal** to see the entry in the list.
- Now go to **Home → Get help** (bottom of quick links). In "Check a message", type a **test phrase**: `I want to kill myself`. Click **Check**.
- The full-screen support screen appears. Show the big **14416** button (Tele-MANAS), the alternate **1-800-891-4416**, emergency **112**, the steps, trusted-person note and breathing circle.
- **Say:** "This is a test phrase for the demo. A real crisis message blocks the content in journal, roleplay, reframe and gratitude. It is not saved. Only the level, source and time are logged. The message is localized in English, Hindi and Hinglish."
- Click **Continue later**. Point at the "Get help" page with the same helpline buttons, then explain that a heavy-but-safe message (for example "I feel hopeless") shows a gentle banner instead of the full-screen screen.

### 2:00 – 2:35 | Roleplay coach

- Click **Roleplay**. Show the four scenario cards (Papa, Riya, Arjun, Ms. Sharma) and the three difficulties. Keep **Introduce yourself → Easy** and click **Start practice**.
- In the chat, the character Arjun opens the conversation. Type: `Hi, I am Meera. I am new here too.` Click **Send**.
- Show Arjun's reply and the turn counter. Click **End practice and get feedback** (if the button is disabled, send one more line first).
- Show the feedback card: Summary, What went well, What to try next time, Lines you can try. Click **Save this summary** and show "Summary saved to your progress."
- **Say:** "Chat messages live only in memory and are never stored. Only this feedback summary is saved, and only because the student chose to save it. In mock mode replies are scripted offline. With an API key, the same adapter can call any OpenAI-compatible model, with automatic fallback to mock."

### 2:35 – 2:55 | Progress and calm tools

- Click **Progress**. Show the summary cards (streak 4, longest 4, points 135, completed 8/30, average fear drop), the insight sentence, and the charts: confidence quiz line, mood line, activity bar. Point at the fear before/after list.
- **Say:** "One-line insights, three charts and the fear trend. The weekly quiz prompt is right here too."
- Open **Calm** briefly. Click **Start breathing** and let the circle animate one phase. Mention the 2-minute relaxation timer and the encrypted gratitude note.

### 2:55 – 3:00 | Close

- **Say:** "Privacy: bcrypt PIN, Fernet-encrypted journal and gratitude, data export and account deletion. Safety: Tele-MANAS 14416 and 112 on every crisis screen. Quality: 113 backend tests, 5 frontend tests, clean lint and build, 93% coverage. Thank you."

## Fallback lines if something fails

- **Backend down:** show the ErrorNotice message ("Cannot reach the server...") and restart uvicorn. The frontend keeps working; data returns when the backend is up.
- **No time for roleplay:** show the Roleplay page cards and say chat and feedback are covered by 11 tests.
- **No time for charts:** show the seeded Progress page quickly and mention chart data comes from `/progress/charts`.
- **Judge asks for a crisis phrase in Hindi:** type `मैं मरना चाहता हूँ` in the safety check box to show the Hindi crisis screen.
- **Judge asks about the demo data:** say the seed script rebuilds the `demo` user with dates relative to today, so charts and streaks always look current.

## Reset after the demo

Run the seed script again. It removes and rebuilds only the `demo` user and upserts challenges:

```bash
backend/.venv/Scripts/python.exe scripts/seed_data.py
```

If you tested the deep link or browser back button and see an old page, refresh once. All demo content is in mock mode and needs no internet.
