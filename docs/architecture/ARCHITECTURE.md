# DayPilot: architecture

Version 2, with the assistant inside the app, is planned in [PLAN-V2.md](PLAN-V2.md).

This is the short written version. The slides explain the same things slowly, with every column, function and parameter.

## 1. The idea

A plan made in a chat can't ring, and nobody knows in the evening what was really done. DayPilot joins the two halves:

1. I describe my day to Claude. Claude saves a plan on my server.
2. My phone copies the plan, rings at each task like an alarm clock, and says what to do.
3. I press Done, Snooze or Skip. Claude reads the answers and plans tomorrow better.

Rules that shape everything:

- All AI runs in my own Claude chat. The server and the phone need no AI key.
- After a sync, the phone needs no internet to ring, speak or save an answer.
- The alarm **rings** until I answer. A notification alone isn't enough.

![The whole system](system-overview.png)

## 2. The parts

| Part | Built with | Its job |
|---|---|---|
| Server | Python, FastAPI, MCP SDK, Pydantic | Checks who is calling, applies the rules |
| Database | Postgres at Neon, SQLAlchemy, Alembic | The true copy of plans, answers and notes |
| App | TypeScript, React Native, Expo | One app for iPhone and Android: screens, its own copy of the plan, sync |
| Ringing | Kotlin on Android, Swift on iPhone | Rings while the app is closed |
| Hosting | Oracle's free machine, Docker, Caddy | Keeps the server running, with HTTPS |

## 3. The server

![Inside the server](mcp-server.png)

It has two doors: `/mcp` for Claude and `/v1` for the phone. Both use the same functions in `planner.py`, so each rule is written once.

| Tool for Claude | What it does |
|---|---|
| `get_schedule` | Reads one day, the newest five notes, and when the phone last synced |
| `set_schedule` | Replaces a day. Tasks that I already did or skipped are kept, and their time is free again |
| `update_block` | Changes one task |
| `delete_block` | Hides one task. The row stays, so its history survives |
| `get_progress` | Lists what I finished, skipped or snoozed, for at most 92 days |
| `add_note` | Remembers something I said |

| Endpoint for the phone | What it does |
|---|---|
| `GET /v1/sync` | The next seven days, or status 304 if nothing changed |
| `POST /v1/progress` | Stores my button presses. A repeated press is ignored |
| `GET /v1/history` | One line per past day |

Rules checked before saving: the end is after the start, tasks don't overlap, a title has 1 to 120 characters, and a day has at most 40 tasks. If a rule is broken, Claude gets a clear sentence and can correct the plan.

**Models and schemas are separate.** `models.py` describes how a row is stored. `schemas.py` describes what may come in and go out.

## 4. The database

![The tables](data-model.png)

Six tables: `users`, `api_tokens`, `schedules`, `blocks`, `progress_log` and `notes`. The phone has three small ones of its own: `blocks`, `outbox` and `days`.

![Why the columns are there](data-model-why.png)

## 5. The app

![Inside the app](phone-app.png)

- **Local first:** the screens and the alarms read only the phone's own copy.
- **Sync:** send my presses, fetch the plan, reset the alarms, always in this order. It runs when I open the app, when I pull down, after a press, and now and then in the background.
- **The background job may be late**, on iPhone often until the night. That is fine for a copy of the plan. The alarm never depends on it.

![Changing the plan](sequence-plan-update.png)

![Waiting without freezing](async-js.png)

## 6. The ring

![Ringing on time](alarm-on-time.png)

The app hands each alarm to the phone's own system beforehand. JavaScript isn't running when the alarm is due.

![Android](alarm-android.png)

**Android:** `setAlarmClock` wakes `AlarmReceiver`, which starts `AlarmService`. The service loops my alarm tone on the alarm volume, vibrates, speaks after 6 seconds and then every minute, and opens the alarm screen over the lock screen. It stops when I answer.

![iPhone](alarm-iphone.png)

**iPhone, iOS 26 and newer:** AlarmKit rings like the Clock app, also in silent mode. Its button opens DayPilot, which then speaks.

**Older iPhones:** Apple doesn't let other apps ring like that. DayPilot plays five sounds in a row, ring and voice, for about 90 seconds. The silent switch mutes them.

![09:00, step by step](sequence-alarm-fires.png)

Limits that no app can remove: a phone that is turned off doesn't ring, and "Force stop" on Android cancels the alarms until the app is opened again. Some Android makers also stop apps to save battery. The Today screen shows a red card for each setting that could stop an alarm.

## 7. Security

- Every request needs a secret key. Claude and the phone have different keys, and each opens only its own door.
- The database stores only a SHA-256 hash of each key. The phone keeps its key in encrypted storage.
- Every query is limited to the owner of the key.
- Claude has six small tools. None can run a command or erase a row.

## 8. Hosting

![Hosting](hosting.png)

Caddy is the only part that can be reached from outside. It handles HTTPS and passes requests to the server. The database is at Neon, because Oracle may stop a free machine that does almost nothing. The steps are in [server/README.md](../../server/README.md).

## 9. When something breaks

| What breaks | What happens |
|---|---|
| No internet, or the server is down | Alarms ring as normal. Presses wait in the outbox |
| Claude sends a bad plan | Nothing is saved, and the old plan stays |
| The phone restarts | Android: `BootReceiver` sets the alarms again. iPhone: the system keeps them |
| The voice fails | The ring goes on, and the task is on the screen |
| Oracle stops the machine | Start it again. The plan is safe at Neon |

## 10. What has been tested

| Part | Status |
|---|---|
| Server | 15 tests pass on a real Postgres, also tried with a real MCP client |
| App logic and sync | 9 tests pass, types are correct, the JavaScript builds for both phones |
| Android ringing (Kotlin) | The app builds. In an Android 14 emulator it rang on time with the screen off, with the app closed, without internet, with two alarms close together and after a restart, and stopped on Done. A press made without a server arrived later. The voice and the lock screen need a real phone |
| iPhone ringing (Swift) | Not compiled yet: this needs Apple's tools |
| Real phones, Docker, Caddy, Oracle | Not tried yet |

## 11. Left out of version 1

A login page, push messages, several users, and an AI inside the app. Without push, the phone learns about a changed plan at the next sync. If a new task starts within 20 minutes, Claude tells me to open the app.
