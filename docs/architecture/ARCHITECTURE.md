# DayPilot v1: Architecture

Status: draft for approval (2026-12-28). No server or app code exists yet.
Scope: v1 = MCP server + Android app. iPhone follows on the same codebase (§12).

Legend: **Decided** = in the product owner's brief. **Proposed** = Claude's suggestion, confirmed by approving this document.

New to a word? §15 explains every technical term used here. The slide deck, [architecture.pptx](architecture.pptx), goes slower and walks through the key code of each file.

---

## 1. Problem and core idea

A plan made in a chat stays in the chat. It can't ring, it can't talk, and by evening nobody knows what was actually done.

**DayPilot** joins the two halves:

1. **Planning happens in Claude.** I describe my day in normal words. Claude calls my server to save the schedule.
2. **Doing happens on my phone.** The app copies the schedule, rings a real alarm at each block, speaks the task aloud, and asks Done / Snooze / Skip.
3. **The answers go back.** Claude reads them and plans tomorrow better.

Rules that shape everything (Decided):

- No Anthropic API key anywhere. All AI runs in the user's own Claude chat.
- The phone makes no AI calls.
- Once synced, the phone needs no internet to ring, speak, or record an answer.
- v1 stays simple and working rather than full of features.

---

## 2. System overview

![System overview](system-overview.png)

| Part | Technology | Responsibility |
|---|---|---|
| Claude chat | claude.ai custom connector | Understands me, decides the plan, calls the tools |
| Server | TypeScript on Cloudflare Workers | Checks who is calling, enforces the rules, reads and writes the database |
| Database | Postgres on Neon | The single true copy of plans, answers and notes |
| Phone app | Kotlin, Compose Multiplatform | Local copy, alarms, speech, screens |

**Data flow**

1. I tell Claude about my day.
2. Claude calls `set_schedule`. The server checks the blocks and saves them.
3. The phone syncs: it asks the server "anything newer than what I have?" and copies the changes.
4. At each start time Android wakes the app. It rings, then speaks.
5. I tap Done, Snooze or Skip.
6. The answer is saved on the phone, then sent to the server.
7. Claude calls `get_progress` when I ask how the day went.

**Architecture rule (Proposed):** the server has two doors, `/mcp` for AI agents and `/v1` for phones, and both call the same functions in `planner.ts`. A rule such as "blocks can't overlap" is written once. A new AI agent or an iPhone needs no new server logic.

---

## 3. MCP server

![MCP server](mcp-server.png)

### 3.1 Files

| File | Job |
|---|---|
| `src/index.ts` | Front door. Sends `/mcp` and `/v1/*` to the right place |
| `src/auth.ts` | Turns a token into "this is user X, using a phone / an agent" |
| `src/tools.ts` | Describes the six tools to Claude |
| `src/schemas.ts` | The exact shape of valid input |
| `src/planner.ts` | The rules and the SQL. The heart of the server |
| `src/db.ts` | Opens the database connection |
| `migrations/001_init.sql` | Creates the tables |
| `wrangler.jsonc` | Deployment settings |

### 3.2 Tools (for Claude, at `/mcp`)

Names and arguments are Decided; the behaviour column is Proposed.

| Tool | Input | Returns | Behaviour |
|---|---|---|---|
| `get_schedule` | `date` | blocks with ids and status, version, 5 newest notes, when the phone last synced | An empty day is an empty list, not an error |
| `set_schedule` | `date`, `blocks[]` | the saved day, plus any warnings | Replaces the day. Blocks already answered Done or Skip are kept |
| `update_block` | `id`, `fields` | the changed block | Only the fields sent are changed |
| `delete_block` | `id` | confirmation | Hides the block (§6), so its history survives |
| `get_progress` | `from`, `to` | per block: done / skipped / snoozed count / no answer. Per day: completion % | At most 92 days per call |
| `add_note` | `text` | confirmation | Saves "I have a fever today" for later planning |

A block:

```json
{
  "start": "09:00",
  "end": "10:30",
  "title": "LeetCode: two medium array problems",
  "category": "leetcode",
  "notes": "Try sliding window first"
}
```

**Categories (Proposed list):** `github_project`, `leetcode`, `contest`, `striver_dsa`, `college`, `break`, `other`.

**Rules checked before anything is saved**

- Times are `HH:MM`, and `end` is after `start`. A block past midnight is split into two days.
- Blocks on one day don't overlap.
- Titles are 1 to 120 characters, and a day has at most 40 blocks.
- If a block starts within the next 20 minutes, the reply warns Claude that the phone may not have it yet, so Claude can tell me to open the app (§8.1).

When a rule fails, the reply says what is wrong in plain words ("09:30 Striver overlaps 09:00 LeetCode"). Claude can then fix it and try again.

**Why there's no `get_notes`:** the brief lists only `add_note`, and saved notes would be unreadable. Instead of a seventh tool, `get_schedule` returns the newest five.

### 3.3 Phone API (at `/v1`)

| Request | Purpose | Reply |
|---|---|---|
| `GET /v1/sync?from=2026-12-28&days=7` + `If-None-Match` | "Give me the coming week if it changed" | `200` with schedules, or `304` with nothing |
| `POST /v1/progress` | Send one or more saved answers | the ids that were stored |
| `GET /v1/history?days=90` | Per-day counts for streaks | list of days |

Errors always look like `{ "error": { "code": "...", "message": "..." } }`. `401` means a bad token, `400` means bad data, and `5xx` means try again later.

---

## 4. Android app

![Android app](android-app.png)

### 4.1 Files

| File | Job |
|---|---|
| **Shared** (`commonMain`, also used by iPhone later) | |
| `PlanDatabase.kt` | Local tables: `blocks`, `outbox`, `days` |
| `PlannerApi.kt` | Talks to `/v1` |
| `SyncRepository.kt` | The sync logic: send answers, then fetch the plan |
| `TodayScreen.kt`, `HistoryScreen.kt`, `SettingsScreen.kt` | The three screens |
| `ChunkyButton.kt`, `Theme.kt` | The look: colours, font, 3D buttons |
| **Android only** (`androidMain`) | |
| `SyncWorker.kt` | Runs a sync in the background |
| `AlarmScheduler.kt` | Gives each block's time to Android |
| `AlarmReceiver.kt` | Wakes up when a time arrives |
| `AlarmService.kt` | Keeps the app alive while it rings |
| `AlarmActivity.kt` | The full-screen alarm with three buttons |
| `Speaker.kt` | Text to speech |
| `BootReceiver.kt` | Sets the alarms again after a restart |

### 4.2 Screens (Decided)

| Screen | Shows |
|---|---|
| **Today** | Timeline of blocks, the current one highlighted, pull down to refresh, "last synced" time |
| **History** | Current streak, completion % per day |
| **Settings** | Server URL, token, voice, speaking speed, "ring a test alarm" |
| **Setup checklist** | First run only: each permission, why it's needed, and a button to the right Android page |

A day counts toward the **streak** when at least 70% of its blocks (not counting breaks) are Done. *(Proposed.)*

### 4.3 Look and feel

Decided: Duolingo-style, a distinctive font, no purple, blue allowed, simple to move around.

Proposed:

- **Chunky 3D buttons** with a darker bottom edge that press down when tapped, thick rounded cards, large friendly text.
- **Font:** Grandstander for headings (rounded and hand-cut), Lexend for reading text. Both are free and ship inside the app.
- **Colours:** leaf green for Done and the main action, sky blue for information, sun yellow for Snooze and streaks, coral for Skip and alarms, white background, dark slate text.
- **Three tabs** at the bottom and nothing deeper than one tap.

### 4.4 Permissions

| Permission | Why | If it's missing |
|---|---|---|
| `USE_EXACT_ALARM` | Ring at the exact minute. Granted automatically on Android 13+ to alarm and calendar apps | §9 |
| `SCHEDULE_EXACT_ALARM` | The same, for Android 12 | Checklist opens the setting |
| `POST_NOTIFICATIONS` | Show the alarm at all | Red banner on Today |
| `USE_FULL_SCREEN_INTENT` | Open over the lock screen | Alarm appears as a normal notification with the same buttons |
| `FOREGROUND_SERVICE_SYSTEM_EXEMPTED` | Keep ringing. Android allows this type for apps with an exact-alarm permission | none, granted at install |
| `RECEIVE_BOOT_COMPLETED` | Restore the alarms after a restart | none, granted at install |
| Battery optimisation off | Keeps some phone makers from killing the background sync | Alarms still ring; sync is late |

---

## 5. Sequences

### 5.1 I change my plan

![Plan update sequence](sequence-plan-update.png)

- **Step 2 before step 4:** Claude reads the day first, so it knows what is already done.
- **Step 5 is one transaction:** hiding old blocks, adding new ones and raising the version all succeed together or not at all. The phone never sees half a plan.
- **Steps 8 and 9 use the version number.** Same version: the server answers `304` with no data. That is the usual case, and it is what keeps sync fast.
- **Step 10 is safe to repeat.** The app compares the new plan with the alarms it has set, cancels what is gone and sets what is new.

### 5.2 An alarm fires

![Alarm sequence](sequence-alarm-fires.png)

- **Steps 1 to 5 need no internet.**
- **Ring, then speak:** the ringtone plays for 6 seconds, drops in volume, and the voice says: *"It's 9 AM. LeetCode: two medium array problems. Until 10:30."* The sentence is a fixed template, not AI. The ringtone then continues quietly until I answer.
- **Snooze** logs the snooze and sets the same alarm 10 minutes later. It can be repeated.
- **No answer for 3 minutes:** the sound stops and a notification stays, still with its buttons. If I never answer, Claude sees "no answer".
- **Phone in use:** Android shows a banner at the top instead of taking over the screen. The sound and voice are the same.

---

## 6. Data model

![Data model](data-model.png)

| Table | One row is | Notes |
|---|---|---|
| `users` | a person | One row in v1. It exists so a second user needs no redesign |
| `api_tokens` | a key to the server | Stores a hash, never the token. `kind` limits what it can do |
| `schedules` | one day for one user | `version` goes up on every change |
| `blocks` | one task with a start and end | `deleted_at` hides it without erasing history |
| `progress_log` | one tap: Done, Snooze or Skip | Only ever added to, never edited |
| `notes` | one thing I told Claude | |

Decisions behind the tables, and what would go wrong otherwise:

1. **Local wall-clock times** (`date` + `09:00`), not exact instants. 9 AM must mean 9 AM where I am. The phone does the conversion.
2. **The phone creates the id of each answer.** If the network drops after the server saved it, the phone sends it again and `ON CONFLICT DO NOTHING` ignores the copy. Without this, one tap could count twice.
3. **Answers are a log, not a column on `blocks`.** Two snoozes and then Done is useful information. A single `status` column would keep only the last tap. The newest Done or Skip decides the status.
4. **Blocks are hidden, not deleted.** The phone may answer a block offline that Claude removed a minute ago. That answer still needs a row to point to.
5. **One version number per day.** The phone compares one number instead of every block.
6. **Every query filters by `user_id`.** One user can never read another's plan.

Indexes: `schedules (user_id, day)`, `blocks (schedule_id)`, `progress_log (block_id, at)`, `notes (user_id, created_at)`.

---

## 7. Auth

Claude's connector dialog accepts two kinds of sign-in, documented in [Anthropic's guide](https://claude.com/docs/connectors/custom/remote-mcp).

| | Secret token (chosen for v1) | OAuth |
|---|---|---|
| What I do | Paste a long random string once | Click Connect and sign in on a page |
| What must be built | One check, about 30 lines | Sign-in page, client registration, token issue and refresh |
| If it leaks | Revoke that one token, make another | Tokens expire by themselves |
| Many users | Clumsy: each person needs a token made for them | Natural |
| Other AI agents | Those that let you set a header | Nearly all of them |

**Chosen (Proposed): secret token.** I'm the only user, and less code means fewer security mistakes. Claude lets you add an API key on every plan, including Free. OAuth becomes necessary when other people use DayPilot; it would change only `auth.ts`.

**How it works**

- Two tokens: an **agent** token that opens only `/mcp`, and a **device** token that opens only `/v1`. Losing the phone doesn't expose the connector.
- Each token is 32 random bytes. The server stores only its SHA-256 hash, so a database leak doesn't reveal it.
- Claude sends it as `Authorization: Bearer <token>`. It is never put in the URL, where it would end up in logs.
- On the phone it's encrypted with a key held in the Android Keystore.
- To change a token, revoke it, then remove the connector and add it again. Claude doesn't allow editing a saved one.

---

## 8. Offline behaviour and sync

**The phone's own database is what the screens show.** The network only updates that database.

| Situation | What happens |
|---|---|
| No internet, plan already synced | Everything works for the next 7 days of plan |
| I tap Done offline | Saved in the `outbox` table and sent when internet returns |
| Claude changed the plan while I was offline | The new plan arrives on reconnect and alarms are reset |
| I answered a block Claude had just removed | The answer is still stored (§6, decision 4) |
| Two agents write the same day at once | A database lock makes them take turns. The later one wins, and `version` shows two changes |

Order of every sync: **send answers first, then fetch the plan.** Otherwise the fetched plan would show a block as open that I had just finished.

### 8.1 The honest limit of v1

Background sync runs **about every 15 minutes**, which is the shortest Android allows. It can take longer while the phone sleeps. If I ask Claude at 14:00 to add a 14:10 block and don't open the app, the phone may miss it.

- v1 answer: the app also syncs whenever it opens, whenever an alarm fires, and on pull to refresh. The tool's reply warns Claude about blocks starting soon.
- Later answer (Proposed, §12): the server sends a silent push message (Firebase) and the phone syncs within seconds. It's free, but adds a Google project to set up, so it isn't in v1.

---

## 9. Failure cases

| Failure | What the user sees | How it recovers |
|---|---|---|
| Server or internet down | Today shows "last synced 2 h ago". Alarms ring as normal | WorkManager retries, waiting longer each time |
| Token wrong or revoked | "Token not accepted" with a link to Settings | Paste a new one. Saved answers aren't lost |
| Exact alarm permission denied (Android 12) | Red banner: "Alarms may be late" + Fix button | Falls back to `setAndAllowWhileIdle`, usually minutes late, until fixed |
| Notifications denied | Red banner: "Alarms can't show" + Fix button | Nothing can replace this one, so setup insists on it |
| Full-screen permission denied | A normal notification with the same three buttons, plus sound | Fix button in the checklist |
| Battery optimisation on | Sync may be hours late. Alarms still ring: `setAlarmClock` leaves low-power mode | Checklist explains it, with steps for Xiaomi, Realme, Oppo, Vivo, OnePlus and Samsung |
| App force-stopped in Android settings | **No alarms.** Android cancels them, and no app can avoid it | Opening the app sets them again |
| Phone restarted | Nothing | `BootReceiver` sets every alarm again |
| Phone off at alarm time | A "missed" notification at startup, if the block hasn't ended | Answer it from there |
| No natural voice installed | The best voice available speaks | Settings links to the voice download page |
| Voice fails completely | Ringtone keeps playing, text on screen | Speech is an extra; the alarm never depends on it |
| Claude sends a bad plan | Claude gets a clear reason and tries again | The old plan is untouched |
| Database asleep | First request after a quiet spell is a little slower | Neon wakes by itself |

---

## 10. Speed and scaling

The design uses six standard system-design principles.

| Principle | Where it's used | What it buys |
|---|---|---|
| **Stateless server** | The Worker remembers nothing between requests | Cloudflare can run any number of copies. More users need no code change |
| **Local-first reads** | Screens read the phone's own database | They open instantly, even with no signal |
| **Send only changes** | Version numbers and `304` | Most syncs carry almost no data |
| **Connection pooling** | Hyperdrive keeps database connections open | No slow connection handshake on each request |
| **Indexes** | On every column we search by | Lookups stay fast with millions of rows |
| **Idempotency** (safe to repeat) | Phone-made ids, repeatable alarm reset | Retries can never create duplicates |

**Hyperdrive's query cache is switched off** (`--caching-disabled`). It is on by default and may return answers up to 60 seconds old, so Claude could save a plan and then read back the old one.

**Free-tier limits compared with one user**

| Limit | Allowed | One user needs (estimate) |
|---|---|---|
| Worker requests | 100,000 a day | about 150 a day |
| Hyperdrive queries | 100,000 a day | about 500 a day |
| Neon storage | 1 GB | a few MB a year |
| Neon compute | 100 CU-hours a month | about 60 (see below) |
| Worker CPU | 10 ms per request | **to be measured** |

Two limits to watch:

- **Neon compute.** The database sleeps after 5 quiet minutes, and each sync wakes it. A sync every 15 minutes keeps the smallest size (0.25 CU) awake about a third of the time, which is roughly 60 CU-hours. If it gets close, sync every 30 minutes at night.
- **Worker CPU.** Waiting for the database doesn't count, and our own work is small, but the MCP library's share is unknown until it runs. I'll measure it in the first deploy. If it goes over, the Workers paid plan removes the limit.

**What changes as it grows**

| Users | Change |
|---|---|
| 1 | v1 as described |
| About 10 | OAuth sign-in, push instead of polling, a paid database that stays awake |
| Thousands | Paid Worker plan, split `progress_log` by month, read replicas. The code structure stays the same |

---

## 11. Tradeoffs: what was chosen and why

| Choice | Instead of | Why | Cost |
|---|---|---|---|
| **Cloudflare Workers** | Render, Railway, Fly.io | Never sleeps. Render's free server stops after 15 quiet minutes and takes about a minute to wake, during which Claude's tool call could fail | 10 ms CPU limit; not a full Node server |
| **Neon Postgres** | Render Postgres, Cloudflare D1 | Real Postgres, free with no expiry. Render's free database expires 30 days after creation. D1 isn't Postgres | Sleeps when idle |
| **MCP SDK v2** (`@modelcontextprotocol/server`) | v1 (`@modelcontextprotocol/sdk`) | v2 is the current stable line, and one handler serves both the new and the older protocol. v1 now only gets fixes | Fewer tutorials online |
| **Hono + Postgres.js** | Express + an ORM | Both are small and made for this kind of server. Plain SQL is one less thing to learn | We write the SQL ourselves |
| **Secret token** | OAuth | §7 | Awkward for many users |
| **Kotlin + Compose Multiplatform** | Android-only Kotlin; React Native; Flutter | Screens, sync and database are written once for Android and iPhone, while alarm code uses each phone's real API | More build setup at the start |
| **`setAlarmClock`** | `setExactAndAllowWhileIdle`; a push at alarm time | Android treats it as a user's alarm and never delays it. A push needs internet | Shows an alarm icon in the status bar |
| **On-device speech** | A cloud voice service | Free, offline, private | Quality depends on the installed voices |
| **15-minute sync** | Push messages | Nothing extra to set up | §8.1 |

---

## 12. iPhone

Decided: iPhone support is wanted. Proposed: build it **after** Android works, for three reasons to know now.

1. **An iPhone app can only be built on a Mac.** This computer runs Windows. A rented cloud Mac (GitHub Actions) can do the build.
2. **Installing it needs Apple signing.** A free Apple account's apps stop working after 7 days. The Apple Developer Program costs $99 a year.
3. **The alarm works differently.** Apple's [AlarmKit](https://developer.apple.com/documentation/alarmkit) (iOS 26 and later) provides real alarms, but Apple draws the alarm screen: a stop button plus one more, not three. An app also can't start speaking by itself while the phone is locked. The likely flow is: alarm rings → tap "Open" → DayPilot speaks and shows Done / Snooze / Skip.

About sync, screens, database and design, nothing changes. Only `AlarmScheduler`, `AlarmActivity` and `Speaker` get an iPhone version.

---

## 13. Phases

| Phase | Result | Done when |
|---|---|---|
| **0. Design** | This folder | You approve it |
| **1. Server** | Six tools live at a public URL | Claude saves a plan and reads it back |
| **2. App: sync + screens** | Today, History, Settings | A plan made in Claude shows on the phone |
| **3. App: alarms + voice** | Debug APK and README | A block rings and speaks with the phone locked and offline, and Claude sees my answer |
| **4. iPhone** | Same app through AlarmKit | Needs an Apple account decision first |
| Later | Push sync, OAuth, college timetable import, home-screen widget | |

**Deploying the server, in outline.** The README will have exact, tested commands:

1. Create a free Neon project and copy its connection string.
2. `npx wrangler login`
3. `npx wrangler hyperdrive create daypilot --connection-string="..." --caching-disabled`
4. Run the migration and the script that creates the two tokens.
5. `npx wrangler deploy`, which prints the address.
6. In Claude: [Connectors](https://claude.ai/customize/connectors) → **Add** → **Add custom connector** → `https://daypilot.<your-name>.workers.dev/mcp`, choose **API key** and paste the agent token.

---

## 14. Open questions

Each has a default, so approving the document is enough unless a default is wrong.

1. **Timezone.** Default: `Asia/Kolkata`. Claude uses it to know what "today" means.
2. **Android version of the phone.** Default: support Android 10 and newer.
3. **iPhone timing.** Default: after Android (§12).
4. **Streak rule.** Default: 70% of non-break blocks Done.
5. **Should breaks ring?** Default: yes, with the same alarm.

---

## 15. Words used here

| Word | Meaning |
|---|---|
| **MCP** | A standard way for an AI to use outside tools, like a USB port for AI |
| **Connector** | Claude's name for a connected MCP server |
| **Tool** | One action the AI may call, such as `set_schedule` |
| **API** | The list of requests a program accepts from other programs |
| **Server** | A program on the internet that waits for requests and answers them |
| **Stateless** | Remembers nothing between requests; everything is in the database |
| **Token** | A long secret string that proves who is calling |
| **Hash** | A one-way fingerprint. You can check a match but not get the original back |
| **Transaction** | A group of database changes that all happen or none do |
| **Index** | A sorted lookup list that lets the database find rows without reading them all |
| **Sync** | Making the phone's copy match the server's |
| **Outbox** | Answers waiting on the phone to be sent |
| **Idempotent** | Doing it twice has the same result as doing it once |
| **Foreground service** | An Android task allowed to keep running because the user can see it |
| **Migration** | A numbered SQL file that changes the database structure |

---

## 16. Sources

Checked on 2026-12-28.

- Claude connectors: [Add a connector that isn't in the directory](https://claude.com/docs/connectors/custom/remote-mcp)
- MCP: [TypeScript SDK](https://github.com/modelcontextprotocol/typescript-sdk)
- Cloudflare: [Workers limits](https://developers.cloudflare.com/workers/platform/limits/), [Hyperdrive pricing](https://developers.cloudflare.com/hyperdrive/platform/pricing/), [query caching](https://developers.cloudflare.com/hyperdrive/concepts/query-caching/)
- Databases and hosting: [Neon plans](https://neon.com/docs/introduction/plans), [Render free tier](https://render.com/docs/free)
- Android: [alarms](https://developer.android.com/training/scheduling/alarms), [full-screen intents](https://source.android.com/docs/core/permissions/fsi-limits), [foreground service types](https://developer.android.com/develop/background-work/services/fgs/service-types), [Android 17 background audio](https://developer.android.com/about/versions/17/changes/bg-audio)
- iPhone: [AlarmKit](https://developer.apple.com/documentation/alarmkit), [free and paid Apple accounts](https://expo.dev/blog/apple-developer-program-explained-free-vs-paid)
