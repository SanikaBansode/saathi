# MindCare – Plain-Language Explanation

This page explains MindCare without technical words. Read this if you want to understand what the app does and why it is built this way.

## What is MindCare?

MindCare is a small, private web app for college students who feel shy, left out or nervous in everyday situations. It is like a friendly coach in your pocket. It helps you practise small brave things every day, such as asking a classmate for a pen or saying no to a friend.

MindCare is **not** a doctor, a therapist or a counsellor. It does not give medical advice and it does not label anyone. It is a self-help practice tool. If a student is in danger or feels very low, MindCare shows real helpline numbers, including **Tele-MANAS 14416**, and asks them to reach a real person.

## Who is it for?

- A student who stays quiet in class even when they know the answer.
- A student who finds it hard to say no to friends.
- A student who feels scared to talk to parents about their choices.
- A student who feels nervous before exams or interviews.
- A student who wants a private place to write their thoughts.

## What happens when a student opens MindCare?

1. **Create a private account.** Pick a nickname and a 4–6 digit PIN. No real name, email or phone number is needed.
2. **Answer five short questions.** For example, "I feel confident speaking in class." Rate each from 1 (not at all) to 5 (very true). There are no right or wrong answers. This gives a starting point.
3. **Pick goals.** For example, speak up in class, make friends, or stay calm near exams.
4. **Use Home every day.** Home shows the current streak, points, today's challenge, a mood question, and shortcuts to all tools.
5. **Watch progress grow.** Simple charts show how confidence, mood, challenge activity and fear change over time.

## The tools in simple words

### Daily small challenges

These are 30 activities, one per day, that slowly become more daring. They start easy, like writing three lines about how you feel, and grow to bigger steps like speaking in front of a group. Each challenge is built on **graded exposure**: facing a small fear in steps, not all at once.

Before starting, the student rates their fear from 1 to 10. After doing the step in real life, they rate it again and can write a short note. If the fear went down, they get 5 extra points. If the fear was very high (8 or more), the app offers an easier version of the challenge. If three challenges in a row felt easy (fear after 3 or less), the app offers to skip ahead to a harder level. If the student already did an easier challenge before, they can repeat it as a gentler version.

Points add up. A streak counts days in a row. Each week there is one "rest day" built in: if a student misses one day, the streak can survive once per week.

### Private journal

The student writes how they feel and picks a mood. The words are scrambled with a secret key (encrypted) before they are saved in the database. Only the student can read them back. Entries can be deleted.

### Roleplay coach

The student practises a conversation with a made-up character, such as "Papa" (about choosing a course), "Riya" (saying no to a friend), "Arjun" (introducing yourself) or "Ms. Sharma" (an interview). There are three difficulty levels. The coach gives feedback at the end: what went well, what to try next, and lines to practise.

Chat messages are kept only in the server's memory while practising. They are not written to the database. Only if the student clicks "Save this summary" is the short feedback summary stored.

### Reframe tool

Students often have harsh thoughts like "Everyone will laugh at me." The reframe tool asks three questions: What is the harsh thought? What are the facts for and against it? What is a fair, balanced thought? The app can suggest a balanced thought to start from, and shows examples.

### Calm tools

- **Affirmation:** a short encouraging line in English, Hindi or Hinglish.
- **Box breathing:** follow a circle as it grows and shrinks: breathe in for 4, hold for 4, out for 4, rest for 4.
- **Relaxation timer:** a 2-minute timer to sit back and rest.
- **Gratitude:** write up to three small good things from today. These are encrypted too.

### Progress page

Shows streak, longest streak, points, challenges done, current level, average fear drop, today's mood, an insight sentence, and charts for confidence quiz scores, mood over 30 days, and challenges completed in the last 14 days. It also lists fear before and after each challenge.

### Get help page

A page that is always easy to find. It shows Tele-MANAS **14416** (free, 24x7) and the alternate number **1-800-891-4416** as tap-to-call buttons, emergency number **112**, how to reach a trusted person, simple steps for a heavy moment, and a box to check a message.

## How the safety net works

Every time a student writes something in the journal, roleplay chat, reframe tool or gratitude box, MindCare reads the words and decides one of three levels:

| Level | Meaning | What happens |
|-------|---------|--------------|
| **SAFE** | Nothing worrying found | The text is saved or answered normally. |
| **DISTRESS** | Very heavy feelings, like hopelessness or loneliness, with no clear signal of danger | The text is saved or answered, and a gentle support banner appears with a link to calm tools and helplines. |
| **CRISIS** | A signal of possible self-harm or a wish to die | The text is **blocked** and not saved. A full-screen calm screen covers the page. It shows big tap-to-call buttons for Tele-MANAS 14416 and the alternate number, emergency 112, a reminder to reach a trusted person, simple steps, a breathing circle, and a "Continue later" button. |

How does it decide? First it checks a long list of warning phrases in English, Hindi and Hinglish. It ignores capital letters, extra spaces and punctuation, and it looks for whole words so everyday phrases like "this exam is killing me" do not trigger it. If a real AI provider is connected, a second layer asks the AI for a level and takes the higher of the two answers. In the default offline mode, only the word list is used.

For roleplay, MindCare also checks the character's reply before showing it. If a reply ever contains a warning phrase, it is replaced with a calm safe line.

The app logs only the level, where it came from, and the time. It never writes the student's words into that log.

## How privacy is protected

- The PIN is scrambled with a one-way method (bcrypt). Even the app cannot read the original PIN.
- Journal and gratitude text are scrambled with a secret key (Fernet encryption) before saving. Without the key, the stored text looks like random letters.
- The secret key lives in a `.env` file that is not shared or committed to git.
- A student can download all their data as a file (`GET /me/export`) or delete their account and all data with their PIN (`DELETE /me`).
- There are no ads, no trackers and no third-party analytics.
- If a real AI provider is turned on, the text sent for roleplay or safety classification goes to that provider. In the default mode, no text leaves the server.

## The "brain": mock mode and real AI mode

MindCare has a plug-in AI adapter with two choices:

- **Mock mode (default):** no internet and no API key needed. Roleplay replies come from a scripted list written for each character, difficulty and language. Feedback and reframe suggestions use friendly templates. Everything works offline.
- **OpenAI-compatible mode:** set `LLM_PROVIDER=openai` and add an API key. The app sends short instructions and the conversation to the provider's chat API. If the provider fails, MindCare falls back to the mock replies so the student is never stuck.

The default mode is used for the hackathon demo because it is fast, free and predictable.

## Languages

The app can show menus in English or Hindi. Hinglish uses English menus and Hinglish practice content. Challenges, roleplay lines, affirmations, reframe examples and help messages all have English, Hindi and Hinglish versions. The help screen follows the student's chosen language.

## What MindCare cannot do

- It cannot replace a doctor, therapist or counsellor.
- It cannot handle emergencies. It shows helplines instead.
- It cannot promise to catch every risky message. The word list is good at common phrases but may miss unusual wording. The helpline page is always available.
- In default mode it does not understand free text like a human. It follows scripts and templates.

## Try it in one minute

1. Start the app (see [README.md](README.md)).
2. Open http://127.0.0.1:5173.
3. Sign in with the demo account: nickname **demo**, PIN **123456**.
4. Look at Home, open today's challenge, and try the Calm breathing circle.
5. Open **Get help** to see the Tele-MANAS buttons.

For a full walkthrough, read [docs/demo-script.md](docs/demo-script.md).
