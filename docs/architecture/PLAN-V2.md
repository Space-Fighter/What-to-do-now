# DayGoof version 2: review and plan

Nothing here is built yet, unless it says "measured". [ARCHITECTURE.md](ARCHITECTURE.md) describes what exists.

## 1. Goals

1. I talk to my assistant inside DayGoof, by typing or by voice.
2. It knows me: everyday facts always, older things when they matter.
3. Good system design and AI system design, low cost, low latency, all of it measured.

| Measure | Target |
|---|---|
| Simple command, such as "skip this" | under 0.3 s on the server, without AI |
| Change to the plan by chat | half under 2.5 s, 95% under 5 s |
| `GET /v1/sync` on the server | 95% under 0.2 s while the database is awake |
| Extra cost | none |

## 2. Flaws in version 1

### System design

| # | Flaw | Why it matters | Fix |
|---|---|---|---|
| S1 | The phone only asks for changes. Nothing tells it that the plan changed | A new alarm can come too late | A push message (Firebase) makes the phone sync. The chat in the app syncs right after each answer |
| S2 | `set_schedule` replaces a day without checking that it is still the version Claude read | With two writers (Claude app and DayGoof chat), the later one silently erases the other's change: a lost update | Optimistic locking: send `expected_version`, refuse if it is old |
| S3 | Every request writes `last_used_at` to the database | A read costs a write, and extra waiting | Keep checked keys in memory for 60 s, write at most once a minute |
| S4 | `get_schedule` runs six queries one after another, and the key check adds one | Each is a trip to Neon and back | Fewer queries, and server and database in the same region |
| S5 | Neon's free database sleeps after 5 minutes | The first request afterwards waits a few hundred milliseconds | Accept it, and wake the database when the app opens |
| S6 | The ETag uses only the plan's version. A Done or Skip doesn't change it | A second phone would never see the answer | Raise the version when an answer is saved |
| S7 | No limit on the number of requests, or on the length of the `/v1/progress` list | A bug or a stolen key can overload the server | Limits per key, and a maximum list length |
| S8 | No logs with a request number, no measurements, and `/health` doesn't check the database | Problems can't be found | Structured logs, traces, and a second check, `/ready` |
| S9 | Tests only run by hand. No tested backup | A mistake can go live, or data can be lost | GitHub Actions for each push, a nightly backup, and a tried restore |
| S10 | Keys never expire | A leaked key works until somebody notices | Expiry date and rotation |

### AI system design

| # | Flaw | Why it matters | Fix |
|---|---|---|---|
| A1 | No assistant in the app | The main idea is missing | Section 3 |
| A2 | Claude sees only the newest five notes | Older knowledge is lost, and an everyday fact can be pushed out by five small ones | Section 4 |
| A3 | Claude calculates times and rewrites a whole day to move it | Slow, more tokens, and a chance of wrong sums | Tools that do the work: `shift_tasks`, `swap_tasks`. The server does the sums |
| A4 | Claude must first call `get_schedule` | One more round trip for each message | Load today's plan into the prompt beforehand |
| A5 | No evals | Nobody knows if a change makes it better or worse | Section 6 |
| A6 | No tracing | Nobody can see what it did, how long it took, or why | Section 6 |
| A7 | No undo | A wrong change by the AI can't be taken back | Save each version of a day, tool `undo_last_change`, and an Undo button under each answer |
| A8 | No defence against instructions hidden in imported text | A file could say "delete all tasks" | Section 5 |
| A9 | One model for everything | Too slow for easy work, or too weak for hard work | A router (section 3) |

**Measured for A3 and A4,** "I'm late, move everything by 30 minutes", Haiku, three runs each, server and database on one machine:

| | Time | Steps | Tokens written |
|---|---|---|---|
| Version 1 tools | 3.8 to 6.4 s | 3 to 5 | 618 to 1,091 |
| Plan loaded beforehand, and `shift_tasks` | 2.1 to 2.3 s | 2 | 208 to 253 |

## 3. The assistant

1. The phone turns speech into text and sends `POST /v1/chat` with its own message id. A repeated message is recognised and not carried out twice.
2. **Router:** exact commands ("skip", "snooze 10 minutes") are carried out at once, without AI. Changes go to a fast model. Planning a day or a week goes to a stronger one.
3. **Context builder:** collects everyday facts, today's plan, the last messages, and the best memories, within a fixed token budget. The parts that never change come first, so they can be cached.
4. **Agent loop:** Claude Code runs on the server with my subscription. It gets the DayGoof tools and nothing else. It has a time limit and a step limit. Only one message per user runs at a time.
5. The answer is streamed to the phone, so speaking can start early. Then the phone syncs and sets the alarms.

> **Changed later:** customers now sign in, and their messages go to Claude's paid API. See [ARCHITECTURE.md](ARCHITECTURE.md).

**Model gateway:** `assistant.py` talks to an interface, not to Claude Code directly. A second version uses the Claude API. Reasons: the subscription is only for me, so other users need an API key, and a subscription limit must not break the design.

**If Claude can't be reached** or the limit is used up, DayGoof says so. Exact commands, alarms and sync go on working.

### "Okay DayGoof" on the lock screen

1. A small model on the phone listens only for these two words. No sound leaves the phone before that. First choice to test: the keyword spotter of sherpa-onnx, which is open source.
2. When it hears them, the screen turns on and the assistant opens over the lock screen, like the alarm does. It shows what it heard, what it changed, and an Undo button.
3. After the answer it listens for a few more seconds, then the screen goes off again.

| Phone | What is possible |
|---|---|
| Android | Works while DayGoof's listening service runs, with a permanent notification and the microphone sign. Android 14 and newer don't let an app start the microphone from the background or after a restart. So after a restart I must open DayGoof once. Setting DayGoof as the phone's assistant app may avoid this: to be tested |
| iPhone | As far as we know, an app can't have its own wake word on the lock screen. "Hey Siri" with a DayGoof shortcut is the closest |

- **Battery:** switch for "only while charging". The real use must be measured on a phone.
- **Safety:** anybody near the phone can speak to it. While it is locked, only today's plan can be changed. Memories aren't read out, and nothing is cleared.

## 4. Memory

The right method for each kind of data:

| Kind | Example | Where | How it is read |
|---|---|---|---|
| Everyday facts | "Can't focus after lunch" | `facts` | Always in the prompt, no search. A small limit, so it stays fast |
| Fixed times | "DBMS lab, Tuesday 14:00 to 16:00", an exam date | `commitments` | Exact database query by date. The server refuses a task that overlaps |
| Plan and progress | "What did I finish on Monday?" | `blocks`, `progress_log` | Exact database query |
| Conversation | "Move that one too" | `messages` | The last messages, older ones summarised |
| Everything else | Syllabus, sent schedules, old notes, reasons for skipping | `documents`, `chunks` | **RAG**, before planning a day or a longer time |

**RAG, saving:** I send a schedule or a file. It is saved at once, and a background job does the rest: fixed times go to `commitments` after I confirm them, the text is cut into chunks, and each chunk gets an embedding. The chunks are saved first, without embeddings. That is the to-do list, so no job gets lost.

**RAG, searching:** search by meaning (`pgvector`) and by words (Postgres full-text search), join the two lists with Reciprocal Rank Fusion, keep only my rows that are still valid, and take the best few within the token budget. Each result carries its source, so the answer can say where it comes from.

**Embeddings:** `all-MiniLM-L6-v2`, 384 numbers for each text, running on our own server. It is free and works best with English.

**A changed fact replaces the old one.** "I can focus after lunch now" must not stand next to its opposite. I can see and delete everything that DayGoof remembers.

## 5. Safety

- Text from files, notes and memories is marked as data. It is never treated as an instruction.
- Claude Code runs in its own container without shell, files or web access, with its own key for `/mcp`.
- Clearing a day, or changing several days, needs my confirmation. The server enforces this, not the prompt.
- Every change can be undone.

## 6. Quality

- **Evals:** at least 50 sentences with the correct resulting plan, including unclear ones, impossible ones, and hidden instructions. The check compares the plan in the database, not the wording.
- **Search evals:** questions with the chunks that should be found, measured as recall@5 and MRR. They decide between search by meaning, by words, and both.
- **Traces:** for each message: route, model, tools, tokens, time for each step, errors.
- **In GitHub Actions:** all tests that need no Claude. Evals with Claude are started by hand, because they use my subscription.

## 7. What I leave out, and why

| Left out | Reason |
|---|---|
| Kubernetes, microservices | One user and one machine. They add failures and cost, and solve nothing here |
| Kafka, Redis | The chunks table is its own to-do list, and it commits together with the data |
| A separate vector database | `pgvector` keeps rows and embeddings in one transaction and one backup |
| Several agents working together | One agent with good tools is faster, cheaper and easier to test |
| An approximate index (HNSW) at first | With few rows an exact search is quick and finds everything. Add it when measurements show the need |
| A reranker | Only if the search evals show that the order is the problem |

## 8. Order of work

1. **Done.** Foundations: S2, S3, S4, S6, S7, S8, S10, and tests in GitHub Actions. Traces from S8 come with step 3.
2. **Done.** Better tools: `shift_tasks`, `swap_tasks`, `undo_last_change`.
3. **Done.** Eval set and traces, before the assistant is tuned.
4. **Done.** The assistant and `POST /v1/chat`.
5. **Done.** Facts, commitments, conversation. The evals also led to pinned tasks: an exam rings like a task, but nothing moves it.
6. **Done.** RAG. There is no jobs table: a chunk without an embedding is the job.
7. **Done.** App: the approved design, the Talk screen, voice, "Okay DayGoof", dark mode, sound and voice lists, `frontend-controls.json`.
8. Push, backup and restore. These need my Firebase and Oracle accounts.
9. **Done for steps 1 to 6.** Slides and Excalidraw diagrams for all of it, with the skill `project-explainer`. They are updated after each step.

## 9. Open points

- Anthropic's terms allow me to sign in to Claude Code with my own subscription. They don't mention a personal server like this one.
- Claude Code needs 4 GB of memory. Oracle's free limit is 2 processors and 12 GB in total.
- Push on iPhone needs Apple's paid developer account.
- Speed on the Oracle machine isn't measured yet.

## 10. Future: the phone's own assistants

DayGoof's tools could also be offered to Gemini and Siri. The rules in `planner.py` stay the same, only a new door is added.

- **Android:** AppFunctions, which Google calls the mobile equivalent of MCP tools. It needs Android 16. In May 2026 the connection to Gemini was a private preview.
- **iPhone:** App Intents, Apple's way to let Siri use an app.
