# DayGoof: architecture

This is version 2, with an assistant and a memory. The server side is written. The new app screens are not built yet: see section 8 of [PLAN-V2.md](PLAN-V2.md).

This is the short written version. The slides explain the same things slowly, with every column, function and parameter.

## 1. The idea

A plan made in a chat can't ring, and nobody knows in the evening what was really done. DayGoof joins the two halves:

1. I describe my day to Claude, in its own app or inside DayGoof. The plan is saved on my server.
2. My phone copies the plan, rings at each task like an alarm clock, and says what to do.
3. I press Done, Snooze or Skip. Claude reads the answers and plans tomorrow better.

Rules that shape everything:

- DayGoof is for many customers. Their messages go to Claude's paid API, with a limit for each customer and for each month. My own subscription is only for my own messages, because Anthropic's rules demand that.
- After a sync, the phone needs no internet to ring, speak or save an answer.
- The alarm **rings** until I answer. A notification alone isn't enough.

![The whole system](system-overview.png)

## 2. The parts

| Part | Built with | Its job |
|---|---|---|
| Server | Python, FastAPI, MCP SDK, Pydantic | Checks who is calling, applies the rules |
| Runner | Claude Code in a container of its own | Runs the agent loop for the assistant, signed in with my subscription |
| Database | Postgres at Neon with pgvector, SQLAlchemy, Alembic | The true copy of plans, answers, memory and chat |
| Search | ONNX Runtime, all-MiniLM-L6-v2 | Turns texts into 384 numbers, on our own machine |
| App | TypeScript, React Native, Expo | One app for iPhone and Android: screens, its own copy of the plan, sync |
| Ringing | Kotlin on Android, Swift on iPhone | Rings while the app is closed |
| Hosting | Docker, on Render, on my PC or on Oracle's free machine | Keeps the server running, with HTTPS |

## 3. The server

![Inside the server](mcp-server.png)

It has two doors: `/mcp` for the AI and `/v1` for the phone. Both use the same functions in `planner.py`, so each rule is written once.

| Tools behind `/mcp` (17) | What they do |
|---|---|
| `get_schedule`, `set_schedule`, `add_tasks` | Read a day, save a whole day, or add tasks to it |
| `update_block`, `delete_block`, `shift_tasks`, `swap_tasks` | Change, remove, move or swap tasks |
| `undo_last_change` | Takes back the last change. After a chat message, it takes back everything that message did |
| `answer_task`, `get_progress` | Mark a task as done or skipped, and list what I finished |
| `remember_fact`, `add_fixed_times`, `get_fixed_times` | Everyday facts, and times I can't move |
| `add_note`, `save_document`, `search_memory`, `forget` | Longer texts: save, find and forget them |

| Endpoint for the phone | What it does |
|---|---|
| `GET /v1/sync` | The next seven days, or status 304 if nothing changed |
| `POST /v1/progress` | Stores my button presses. A repeated press is ignored |
| `GET /v1/history` | One line per past day |
| `POST /v1/chat` | Takes a message to the assistant and streams the answer |
| `GET /v1/chat` | The newest messages |
| `GET /v1/memory`, `DELETE /v1/memory/{id}` | Show what DayGoof remembers, and forget one thing |

Rules checked before saving: the end is after the start, tasks don't overlap each other or a fixed time, a title has 1 to 120 characters, and a day has at most 40 tasks. If a rule is broken, the AI gets a clear sentence and can correct the plan. If somebody else changed the day in the meantime, nothing is saved and the AI reads it again (optimistic locking).

**Models and schemas are separate.** `models.py` describes how a row is stored. `schemas.py` describes what may come in and go out.

### The assistant

![The assistant](assistant.png)

One message takes the cheapest way that works:

1. **Shortcuts:** "undo", "skip" or "move everything by 30 minutes" need no AI and take about 0.02 seconds.
2. **Router:** ordinary code sends short messages to Haiku, and planning to Sonnet.
3. **Prompt:** the fixed rules come first, so they can be cached. Then come the time, the plan, my facts and the texts that fit.
4. **Gateway:** `gateway.py` is the only file that knows how the model is reached. For customers it uses `claude.py`: our own agent loop with the paid API. For only me it uses the runner.
5. **Runner:** Claude Code runs the agent loop with my subscription. It has no built-in tools, only ours, and a key that works for this one message.

![One message, step by step](sequence-chat.png)

The phone gives each message an id, so a message that is sent twice is carried out once. Every message leaves a trace: way, model, tools, tokens and times.

### Customers

![Many customers](customers.png)

- **Signing in:** with Google, Apple, or six digits by email. No passwords. `signin.py` checks the provider's signed note, and PKCE makes sure that only the phone that began can finish. Each phone gets a key of its own.
- **Kept apart:** the customer's id always comes from the key, never from the request. The AI's tools have no field for it. Tests let two customers try to see each other's data.
- **Costs:** `usage.py` writes down each call in millionths of a dollar. A customer may use 15 cents a day, and all together 20 dollars a month. Both numbers are settings.
- **Leaving:** "Delete my account" clears every table that has a `user_id`, in one transaction.

![Signing in, step by step](sequence-sign-in.png)

![The limits](cost-guard.png)

What the owner has to set up: [docs/setup/customers.md](../setup/customers.md).

### The memory

![The memory](memory.png)

Few things are always in the prompt: at most 20 facts, and the fixed times of that day. Longer texts are cut into pieces of about 120 words. A search by meaning and a search by words are joined with Reciprocal Rank Fusion, and the best 3 to 6 pieces go into the prompt.

## 4. The database

![The tables for the plan](data-model.png)

![The tables for memory and chat](data-model-memory.png)

Twelve tables: `users`, `api_tokens`, `schedules`, `blocks`, `progress_log`, `plan_changes`, `facts`, `commitments`, `documents`, `chunks`, `messages` and `traces`. The phone has three small ones of its own: `blocks`, `outbox` and `days`.

![Why the columns are there](data-model-why.png)

## 5. The app

![Inside the app](phone-app.png)

- **Local first:** the screens and the alarms read only the phone's own copy.
- **Sync:** send my presses, fetch the plan, reset the alarms, always in this order. It runs when I open the app, when I pull down, after a press, and now and then in the background.
- **The background job may be late**, on iPhone often until the night. That is fine for a copy of the plan. The alarm never depends on it.

- **Talk:** I type or speak. The phone turns my speech into text, sends the text to `/v1/chat`, and reads the answer aloud sentence by sentence while it is still being written. A message that didn't arrive keeps its id, so trying again never does a thing twice.
- **"Okay DayGoof" (Android):** a small speech model on the phone (sherpa-onnx, 5 MB) listens for these two words. The sound never leaves the phone. Then the assistant opens over the lock screen. It is off until I switch it on. iPhones don't allow it.
- **Liquid glass:** a shader (a small program for the graphics chip) bends the photo behind each card. Red, green and blue bend by different amounts, which gives the rainbow edges. The blurred photo is made once and kept, so scrolling stays cheap. The colours and strengths are in `app/frontend-controls.json`.
- **Sample day:** without a server, the app can fill in a day of its own, to try the screens and the alarm.

![Changing the plan](sequence-plan-update.png)

![Waiting without freezing](async-js.png)

## 6. The ring

![Ringing on time](alarm-on-time.png)

The app hands each alarm to the phone's own system beforehand. JavaScript isn't running when the alarm is due.

![Android](alarm-android.png)

**Android:** `setAlarmClock` wakes `AlarmReceiver`, which starts `AlarmService`. The service loops the sound I chose (or the phone's own alarm tone) on the alarm volume, vibrates, speaks after 6 seconds and then every minute, and opens the alarm screen over the lock screen. It stops when I answer.

![iPhone](alarm-iphone.png)

**iPhone, iOS 26 and newer:** AlarmKit rings like the Clock app, also in silent mode. Its button opens DayGoof, which then speaks.

**Older iPhones:** Apple doesn't let other apps ring like that. DayGoof plays five sounds in a row, ring and voice, for about 90 seconds. The silent switch mutes them.

![09:00, step by step](sequence-alarm-fires.png)

Limits that no app can remove: a phone that is turned off doesn't ring, and "Force stop" on Android cancels the alarms until the app is opened again. Some Android makers also stop apps to save battery. The Today screen shows a red card for each setting that could stop an alarm.

## 7. Security

- Every request needs a secret key. Claude and the phone have different keys, and each opens only its own door.
- The database stores only a SHA-256 hash of each key. The phone keeps its key in encrypted storage.
- Every query is limited to the owner of the key.
- The AI has 18 small tools. None can run a command or reach another person's data.
- Removing three open tasks or more needs my yes. The server enforces this, not the prompt. Every change of the plan can be undone.
- Saved texts are marked as data in the prompt, so an order hidden in a text is not followed. One eval checks this.
- My Claude sign-in is only in the runner, and the database address only in the server.
- There are limits: 300 requests a minute for each internet address, 120 for each key, 10 chat messages for each person.

## 8. Hosting

![Three places for the server](hosting-ways.png)

| Place | What is special | Guide |
|---|---|---|
| Render, free | Always online, for trying it every day. Server and runner share one container, but run as two users with separate secrets. It has 512 MB; a chat needs 306 MB. Render stops a free server after 15 minutes without a visitor, so `render/start.py` visits its own `/health` every 10 minutes. That page doesn't wake the database | [online.md](../setup/online.md) |
| My PC | Free and private, while the PC is on. Tailscale lets only my own devices in | [pc.md](../setup/pc.md) |
| My PC with my own domain | A Cloudflare Tunnel calls out from the PC, so the router needs no open port | [domain.md](../setup/domain.md) |
| Oracle | A machine of my own, later | [server/README.md](../../server/README.md) |

### Connecting the phone

![Connecting the phone](connect-phone.png)

The server shows a QR code with its address and the device key. The key stands behind a `#`, which browsers never send, so it is in no log. The app always asks before it connects, because any web page could contain such a link.

### On the Oracle machine

![Hosting on Oracle](hosting.png)

Caddy is the only part that can be reached from outside. It handles HTTPS and passes requests to the server. The runner is a third container without an open port. The database is at Neon, because Oracle may stop a free machine that does almost nothing. The steps are in [server/README.md](../../server/README.md).

## 9. When something breaks

| What breaks | What happens |
|---|---|
| No internet, or the server is down | Alarms ring as normal. Presses wait in the outbox |
| The AI can't be reached, or my plan is used up | The assistant says so. Shortcuts and alarms still work |
| The AI sends a bad plan | Nothing is saved, and the old plan stays |
| The phone restarts | Android: `BootReceiver` sets the alarms again. iPhone: the system keeps them |
| The voice fails | The ring goes on, and the task is on the screen |
| Oracle stops the machine | Start it again. The plan is safe at Neon |

## 10. What has been tested

| Part | Status |
|---|---|
| Server and runner | 106 and 3 tests pass, with a real Postgres and a real MCP client. They run on GitHub after each change |
| Assistant | 82 of 83 evals give the right plan with the real Claude (the run before: 79). Half of the quick answers take under 2.7 seconds, 95 of 100 under 4.9 seconds, on a cloud computer |
| Search | The right piece is among the first five for 95 of 100 questions |
| App logic, sync, chat and conversation | 50 tests pass, types are correct |
| "Okay DayGoof" | Tested with 60 computer voices: it heard 110 of 120 calls in a quiet room and 68 of 120 with noise. Similar sentences woke it 8 times in 180 tries, 7 of them "Okay, they goofed it up". In the emulator the listener starts and runs, but the emulator is too slow to follow speech. Not tried with real voices or on a real phone |
| New screens | Looked at in an Android 14 emulator, dark and light: sample day, alarm, sounds, Talk with the keyboard, Settings |
| Android ringing (Kotlin) | The app builds. In an Android 14 emulator it rang on time with the screen off, with the app closed, without internet, with two alarms close together and after a restart, and stopped on Done. A press made without a server arrived later. The voice and the lock screen need a real phone |
| iPhone ringing (Swift) | Not compiled yet: this needs Apple's tools |
| Real phones, all containers together, Oracle, Neon | Not tried yet |

## 11. Talking, cards and preview

![A conversation](voice-talk.png)

Listening and speaking run on the phone, so they are free, without limit and private. Silero notices who speaks and when I have finished, Parakeet writes it down, Supertonic speaks. Parakeet gets the names in my plan, so it writes “LeetCode” and not “lead code”. With seven made-up Indian voices it had 10 to 11 wrong words of 100, and Moonshine 24. A phone with less than 6 GB of memory uses Moonshine. Only Claude's thinking needs the server. The two large models (611 MB, or 240 MB on a small phone) are loaded once, checked by their SHA-256, and measured on the phone. On a phone that is too slow, and on iPhone for now, the phone's own voice and recognition do the work.

![Cards and preview](cards.png)

- **Question cards:** `ask_me` ends the loop of the AI, which saves one call. The phone goes through the cards by itself and sends all answers in one message.
- **Preview:** `set_schedule` runs the real save in a transaction and takes it back. The plan waits in `messages.plan`. "Use this plan" saves it without the AI, if the version of the day is still the same.

## 12. Left out for now

Push messages, a second copy of the server, and Postgres's own row level security. The limits against too many requests are kept in memory, so they assume one server process. "Okay DayGoof" doesn't check whose voice it is, so anybody near the phone can speak to it while it is on. Without push, the phone learns about a changed plan at the next sync. If a new task starts within 20 minutes, Claude tells me to open the app.
