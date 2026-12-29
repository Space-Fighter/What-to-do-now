"""What each file is for. One slide per entry."""
FILES = {}


def F(sid, name, title, side, what, tables, works, api, functions, code):
    FILES[sid] = {"file": name, "title": title, "side": side, "for": what, "tables": tables, "with": works, "api": api, "functions": functions, "code": code}


F("f-models", "server/src/models.py", "File: models.py", "server",
  "It describes our six database tables as Python classes. One class is one table. Everything else in the server uses these classes and never writes table names as text.",
  "All six. This file defines them.", "Alembic compares it with the real database and writes the migration. planner.py and auth.py use the classes.", "No. It only describes how data is stored.",
  [["User", "The person: name and timezone."], ["ApiToken", "A scrambled secret key, and whose it is."], ["Schedule", "One day's plan, with its version number. Its `blocks` list gives the visible tasks in order."],
   ["Block", "One task: times, title, category, notes."], ["Block.status", "Looks at the presses and returns the newest Done or Skip, or None when I haven't answered."],
   ["ProgressLog", "One button press."], ["Note", "One thing I told Claude."]], ["S1"])
F("f-migrations", "server/migrations/", "Folder: migrations", "server",
  "It changes the real database when models.py changes. Each file in versions/ is one step, and the database remembers which steps it has done.",
  "It creates all six. It also adds one small table of its own, alembic_version, which holds the number of the last step.", "models.py says what the tables should look like. db.py gives the connection.", "No. You run it by hand with one command.",
  [["alembic.ini", "The settings: where the folder is."], ["env.py", "Alembic starts here. It connects to the database and hands over our classes."],
   ["versions/0001_init.py", "The first step. Alembic wrote it by comparing models.py with an empty database."], ["upgrade()", "Goes one step forward: creates the tables and indexes."],
   ["downgrade()", "Goes one step back: removes them again."]], [])
F("f-schemas", "server/src/schemas.py", "File: schemas.py", "server",
  "It describes what may come in and what goes out. Wrong data is refused here, before it reaches our rules or the database.",
  "None. It never touches the database.", "tools.py and main.py use the classes for their inputs. planner.py uses BlockOut for the answers.", "No, but it decides what every endpoint accepts.",
  [["Time", "Outside it is the text 09:00. Inside our program it is a real time that can be compared."], ["Category", "The seven allowed words, such as leetcode."],
   ["BlockIn", "A task that Claude sends."], ["BlockChanges", "The same fields, but each may be missing. Used to change one task."],
   ["BlockOut", "A task that we send out. It has no deleted_at, because that is nobody else's business."], ["Answer", "One button press from the phone."]], ["S2"])
F("f-auth", "server/src/auth.py", "File: auth.py", "server", "It answers one question: who is calling? Without a good key, nothing else runs.",
  "api_tokens. It looks for the key and writes the time into last_used_at.", "main.py calls it for every request. create_tokens.py uses scramble() too.", "No. It guards the endpoints.",
  [["scramble()", "Turns a secret key into its fingerprint."], ["require_token()", "Finds the key, checks that it is for this door, and returns the id of its owner. Otherwise the caller gets status 401."]], ["S3"])
F("f-db", "server/src/db.py", "File: db.py", "server", "It makes the connection to Postgres and shares it with the whole server.",
  "None directly.", "It reads the secret address from the environment. auth.py, tools.py and main.py open sessions with it.", "No.",
  [["make_engine()", "Prepares the address and creates the engine, which holds the pool of connections."], ["engine", "The one engine of this program."],
   ["Session", "Makes a new session. Each request opens its own."]], ["S4"])
F("f-main", "server/src/main.py", "File: main.py", "server", "It is the front door. It connects addresses to functions, checks the key and sends the answer.",
  "None directly. planner.py does that.", "auth.py checks the key, planner.py does the work, tools.py is behind /mcp.", "Yes: /mcp for Claude, three /v1 endpoints for the phone, and /health for us.",
  [["guard_claude_door()", "Runs before every request. For /mcp it checks Claude's key and remembers whose plan it is."], ["sync()", "GET /v1/sync: gives seven days, or 304 if nothing changed."],
   ["progress()", "POST /v1/progress: stores my button presses."], ["history()", "GET /v1/history: one line per past day."], ["health()", "GET /health: says ok, so we can check that the server is alive."],
   ["refused(), bad_data()", "Turn errors into one clear format for the caller."], ["lifespan()", "Runs once at the start and once at the end of the program."]], ["S5"])
F("f-planner", "server/src/planner.py", "File: planner.py", "server", "It holds all the rules. Both doors use these functions, so Claude and the phone always follow the same rules.",
  "All except the keys: schedules, blocks, progress_log, notes and users.", "tools.py and main.py call it. It uses models.py for the tables.", "No, but each endpoint ends here.",
  [["find_overlap(), check_overlap()", "Find two tasks at the same time and explain it in words."], ["check_free()", "The same, but the time of a done or skipped task counts as free."], ["starts_soon()", "Warns when a new task starts in the next 20 minutes."],
   ["read_schedule()", "One day, the newest notes, and when the phone last synced."], ["save_schedule()", "Replaces a day, but keeps answered tasks."], ["change_block()", "Changes one task."],
   ["hide_block()", "Hides one task."], ["read_progress()", "What I finished between two dates."], ["save_note()", "Stores a note."],
   ["read_sync(), read_history()", "The two answers for the phone."], ["save_answer()", "Stores a press, and ignores copies."]], ["S6", "S7", "S8"])
F("f-tools", "server/src/tools.py", "File: tools.py", "server", "It lists the six actions that Claude may use, with a description of each.",
  "None directly. planner.py does that.", "The MCP library reads this file. Each tool calls one function in planner.py.", "Yes, it is what stands behind /mcp.",
  [["mcp", "The MCP server object that collects our tools."], ["current_user", "Whose plan is it? main.py fills this in for each request."], ["get_schedule", "Read one day."], ["set_schedule", "Save one day."],
   ["update_block, delete_block", "Change or remove one task."], ["get_progress", "What did I finish?"], ["add_note", "Remember something about me."]], ["S9"])
F("f-tokens", "server/scripts/create_tokens.py", "File: create_tokens.py", "server", "I run it once. It adds me as a user and shows my two secret keys: one for Claude, one for my phone.",
  "It adds one row to users and two rows to api_tokens.", "It uses scramble() from auth.py and the session from db.py.", "No. I start it myself in a terminal.",
  [["create_tokens()", "Checks the timezone, makes two long random keys, and stores only their fingerprints. The real keys are printed once and never saved."]], [])

F("f-database", "app/src/database.ts", "File: database.ts", "phone", "It keeps my plan on the phone, so the app works without internet.",
  "The three phone tables: blocks, outbox and days.", "sync.ts writes the plan. The screens and the alarms read it.", "No.",
  [["blocksOf(), blockById()", "The tasks of one day, or one task."], ["upcoming()", "All tasks without an answer. The alarms are made from these."], ["replaceAll()", "Swaps the whole copy for a new one."],
   ["setStatus()", "Marks a task as done or skipped."], ["addToOutbox(), waiting()", "Store a press, and list those that aren't sent yet."], ["removeFromOutbox()", "Forgets presses that the server confirmed."],
   ["useBlocks(), useBlock(), useDays()", "The same questions, but live: the screen updates by itself."]], ["A1"])
F("f-api", "app/src/api.ts", "Files: api.ts and settings.ts", "phone", "api.ts sends requests to my server. settings.ts keeps the server's address and my secret key in the phone's encrypted storage.",
  "None.", "sync.ts calls api.ts. The other side is main.py on the server.", "It calls our three /v1 endpoints.",
  [["fetchPlan()", "Asks for the next seven days, or learns that nothing changed."], ["sendAnswers()", "Sends my presses and returns the ids that were saved."], ["fetchHistory()", "One line for each of the last 90 days."],
   ["ask()", "Adds the key to each request and gives up after 20 seconds."], ["loadSettings(), saveSettings()", "Read and write the encrypted settings."]], ["A2"])
F("f-sync", "app/src/sync.ts", "File: sync.ts", "phone", "It is the heart of the app. It sends my presses, fetches the plan and resets the alarms, always in this order.",
  "It reads and writes all three phone tables, through database.ts.", "api.ts for the internet, database.ts for the copy, alarms.ts for the ringing.", "No, but it decides when we call the API.",
  [["exchange()", "Send, fetch, set alarms."], ["sync()", "Starts an exchange, or joins one that is already running."], ["syncNow()", "Remembers when it worked, and notices when the key was refused."],
   ["answer()", "Stores a press first, then tries to send it."], ["syncHistory()", "Refreshes the past days."]], ["A3"])
F("f-background", "app/src/background.ts", "File: background.ts", "phone", "It asks the phone to run a sync now and then while the app is closed.",
  "None directly.", "It runs sync.ts.", "No.", [["defineTask('sync')", "Says what the job does."], ["startBackgroundSync()", "Asks the phone to run the job, at most every 15 minutes."]], ["A4"])
F("f-alarms", "app/src/alarms.ts", "File: alarms.ts", "phone", "It turns tasks into alarms and hands them to the phone's own code. It is the TypeScript end of the bridge.",
  "None directly.", "sync.ts calls it. It calls our Kotlin module on Android and our Swift module on iPhone.", "No.",
  [["sentenceFor()", "Builds the words: “It's 09:00. LeetCode. Until 10:30.”"], ["resetAlarms()", "Replaces all alarms with those of the tasks ahead."], ["snooze()", "Rings one task again later."],
   ["stopRinging()", "Stops the sound."], ["problems(), fix()", "Find settings that could stop an alarm, and open the right settings page."]], ["A5"])
F("f-clock", "AlarmClock.kt and AlarmReceiver.kt", "Files: AlarmClock.kt and AlarmReceiver.kt", "phone", "AlarmClock gives our alarms to Android. AlarmReceiver is what Android wakes up at 09:00.",
  "None. It keeps a small list of its own, so alarms can be set again after a restart.", "alarms.ts calls it over the bridge. AlarmReceiver starts AlarmService.", "No.",
  [["setAll()", "Cancels the old alarms and sets the new ones. A snoozed alarm stays, and so does one that is ringing."], ["snooze(), forget()", "Set one alarm for later, or remove it."], ["restore()", "Sets everything again. An alarm missed by less than 15 minutes rings at once."],
   ["AlarmReceiver", "Woken by Android at the right minute. It starts the ringing."], ["BootReceiver", "Woken after a restart, an update, or a change of time or time zone. It calls restore()."]], ["A6"])
F("f-service", "AlarmService.kt", "File: AlarmService.kt", "phone", "It rings, vibrates and speaks on Android, and doesn't stop until I answer.",
  "None.", "AlarmReceiver starts it. alarm.tsx stops it when I press a button.", "No.",
  [["onStartCommand()", "Starts everything: notification, sound, vibration, voice."], ["ring(), play()", "Play my own alarm tone in a loop. If that fails, a ring that is built into the app."],
   ["raiseVolumeIfMuted()", "Turns the alarm volume up if it is at zero."], ["speak(), loudAgain()", "Make the ring quiet, say the task, make the ring loud again, and repeat every minute. If the voice breaks, the ring gets loud again by itself."],
   ["notification()", "Shows the alarm and opens the alarm screen over the lock screen."], ["quiet()", "Stops all of it."]], ["A7"])
F("f-swift", "The Swift files", "Files: the iPhone alarm in Swift", "phone", "They do on iPhone what the Kotlin files do on Android. Apple allows less, so there are two ways to ring.",
  "None. AppleAlarmClock keeps a small list of alarm ids.", "alarms.ts calls them over the bridge.", "No.",
  [["DayPilotAlarmModule", "The bridge. It checks the iOS version and picks one of the two ways."], ["AppleAlarmClock", "iOS 26 and newer: gives alarms to Apple's AlarmKit."], ["OpenAlarm", "What the buttons on Apple's alarm do: open DayPilot at the right task."],
   ["RepeatingRing", "Older iPhones: plans five sounds in a row for each task."], ["spoken()", "Records my sentence into a sound file, so that a closed app can still “speak”."]], ["A8", "A9"])
F("f-alarm-screen", "app/src/app/alarm.tsx", "Files: alarm.tsx and voice.ts", "phone", "alarm.tsx is the screen I see when it rings. voice.ts speaks when the app itself is open.",
  "It reads the task and stores my press, through database.ts and sync.ts.", "alarms.ts stops the ring. sync.ts sends the press.", "No.",
  [["AlarmScreen()", "Draws the time, the task and three buttons."], ["finishWith()", "Silence first, then snooze if I asked for it, then save my answer."], ["say()", "Speaks a sentence with my chosen voice."], ["englishVoices()", "Lists the phone's English voices, the best first."]], ["A10"])
F("f-today", "app/src/app/(tabs)/index.tsx", "Files: index.tsx and Problems.tsx", "phone", "index.tsx is the Today screen. Problems.tsx adds a red card when a setting could stop an alarm.",
  "It reads blocks through useBlocks().", "sync.ts when I pull down. alarms.ts for the red cards.", "No.",
  [["TodayScreen()", "The list of today's tasks, and when the last sync was."], ["BlockCard()", "One task as a card, with a tick when it is done."], ["isHappeningNow()", "Is this task running right now? Then its border is blue."], ["Problems()", "Shows what is wrong, with a button that fixes it."]], ["A11"])
F("f-tabs", "history.tsx and settings.tsx", "Files: history.tsx, streak.ts, settings.tsx", "phone", "The other two tabs. History shows my streak. Settings holds the server address, the key and the voice.",
  "History reads days. Settings uses the encrypted storage.", "sync.ts, streak.ts, settings.ts and voice.ts.", "No.",
  [["HistoryScreen()", "The streak and one bar per day."], ["streak()", "Counts the good days in a row."], ["SettingsScreen()", "The address, the key, the voice and the speed."], ["connect()", "Forgets the old version and does a full sync."], ["testAlarm()", "Rings in one minute, so I can lock the phone and check it."]], ["A12"])
F("f-layout", "app/src/app/_layout.tsx", "File: _layout.tsx, where the app starts", "phone", "It runs first. It loads the fonts, starts a sync, and opens the alarm screen if an alarm opened the app.",
  "None directly.", "background.ts, sync.ts and alarms.ts.", "No.",
  [["App()", "The frame around all screens."], ["wakeUp()", "Each time the app comes to the front: sync, and check if an alarm opened it."], ["openFrom()", "Older iPhones: opens the alarm screen when I tap the ring."]], [])
F("f-button", "ChunkyButton.tsx and theme.ts", "Files: ChunkyButton.tsx and theme.ts", "phone", "They give the app its look. Change a colour here, and it changes everywhere.",
  "None.", "Every screen uses them.", "No.", [["ChunkyButton()", "The thick button that sinks when I press it."], ["leaf, sun, coral, sky", "Four colours. Each has a face, a darker edge and a text colour."], ["heading, body, strong", "The names of the three fonts."]], ["A13"])
