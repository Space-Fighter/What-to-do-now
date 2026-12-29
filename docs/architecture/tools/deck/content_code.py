"""Which real lines each code slide shows. The lines are read from the files, so a slide can't show old code.

take:  [(first line contains, last line contains)]     marks: the lines that get a yellow number, in order
flow:  who calls it -> this -> what it calls"""
CODE = {}


def C(tag, file, title, flow, take, marks, concept=(), lib=()):
    CODE[tag] = dict(tag=tag, file=file, title=title, flow=flow, take=take, marks=[m for m, _ in marks],
                     steps=[s for _, s in marks], concept=list(concept), lib=list(lib))


SV, AP = "server/", "app/"
KT = "app/modules/daypilot-alarm/android/src/main/java/app/daypilot/alarm/"
IOS = "app/modules/daypilot-alarm/ios/"

C("S1", SV + "src/models.py", "A table, written as a class", ("planner.py", "models.py", "Postgres"),
  [("class Block(Base)", "presses: Mapped")],
  [("__tablename__", "The class becomes this table."),
   ("CheckConstraint", "The database itself refuses a task that ends before it starts."),
   ('Index("blocks_by_schedule"', "An index: it finds the tasks of a day fast. `unique` allows one visible task per start time."),
   ("id: Mapped", "The primary key. Python makes a random id."),
   ("schedule_id:", "A foreign key: which day this task belongs to."),
   ("start: Mapped", "In Python we say `start`. In the table the column is called `start_time`."),
   ("notes: Mapped", "`str | None` means that this may be empty."),
   ("presses: Mapped", "Not a column. SQLAlchemy fills this list with the presses of the task.")])

C("S2", SV + "src/schemas.py", "The shape of a task that comes in", ("main.py and tools.py", "schemas.py", "planner.py"),
  [("class BlockIn", "return self")],
  [("class BlockIn", "What a new task must look like when Claude sends it."),
   ("start: Time", "Our own type: it takes the text 09:00 and gives us a real time."),
   ("title:", "Between 1 and 120 letters."),
   ("category:", "One of seven fixed words."),
   ("notes:", "May be left out. Then it is empty."),
   ("@model_validator", "Our own check. It runs after each single field is fine."),
   ("raise ValueError", "Claude gets to read these words and can fix the mistake.")],
  [("Same task, two classes", "`Block` in S1 says how it is stored. `BlockIn` says what may come in. See [[models-schemas|the idea]].")])

C("S3", SV + "src/auth.py", "Who is calling?", ("main.py", "auth.py", "api_tokens"),
  [("def scramble", "return user_id")],
  [("return hashlib", "Scrambles the key. Only scrambled keys are stored."),
   ("token = ", "The header says “Bearer 8sK2...”. We cut off the first word."),
   ("Session.begin", "Opens a session, and saves at the end."),
   ("update(ApiToken)", "Looks for the key and notes the time, in one step."),
   ("ApiToken.kind == kind", "Claude's key doesn't open the phone's door."),
   ("returning(", "Gives back whose key it is."),
   ("raise HTTPException", "No such key: the caller gets status 401.")])

C("S4", SV + "src/db.py", "The connection to Postgres", ("every file that needs data", "db.py", "Neon Postgres"),
  [("def make_engine", "Session = ")],
  [("url = ", "The secret address comes from outside the code."),
   ("encrypted = ", "Neon's address asks for encryption, so we switch it on."),
   ("url.set(", "Says which driver carries the messages: asyncpg."),
   ("pool_size", "Keeps up to five connections open and lends them out."),
   ("pool_pre_ping", "Tests a connection before using it. Neon falls asleep sometimes, and then old connections are dead."),
   ("Session = ", "Makes a new session for each request. `expire_on_commit=False` lets us read the objects after saving.")])

C("S5", SV + "src/main.py", "The phone asks for the plan", ("api.ts on my phone", "main.py", "planner.py"),
  [('@app.get("/v1/sync")', 'headers={"ETag"')],
  [('@app.get("/v1/sync")', "When someone asks for this address, run the function below."),
   ("first:", "The first day, from the address. FastAPI checks that it is a date."),
   ("authorization:", "The header with my secret key."),
   ("if_none_match:", "The header that says which version the phone has."),
   ("require_token", "No good key, no answer."),
   ("read_sync", "Reads seven days."),
   ("status_code=304", "Nothing new: an empty answer."),
   ("JSONResponse({", "Something new: the days, and their new version.")])

C("S6", SV + "src/planner.py", "Do two tasks overlap?", ("save_schedule()", "planner.py", "Claude reads the error"),
  [("def find_overlap", 'f"{before.start')],
  [("in_order = ", "Sorts the tasks by start time."),
   ("for before, current", "Walks through neighbours: 1 and 2, then 2 and 3."),
   ("if current.start <", "Starts before the last one ended? Then they clash."),
   ("return None", "No clash found."),
   ("if clash :=", "Asks and stores the answer in one line."),
   ("raise PlanError", "Stops everything. Nothing is saved, and Claude reads this sentence.")],
  [("Speed", "Sorting makes this O(n log n). See [[sweep|the idea]].")])

C("S7", SV + "src/planner.py", "Saving a whole day", ("the tool set_schedule", "planner.py", "schedules, blocks"),
  [("        insert(Schedule)", ".returning(Schedule)"), ("answered = ", "session.add(Block")],
  [("insert(Schedule)", "Adds a row for the day..."),
   ("on_conflict_do_update", "...or, if the day exists, raises its version. This also locks the day."),
   ("answered = ", "Tasks I already answered are never changed."),
   ("check_free", "New tasks must not clash. A done or skipped task gives its time back, so I can use it for something else."),
   ("block.deleted_at", "A task that is gone from the plan is hidden, not erased."),
   ("change(old", "Same start time: change the old row, so it keeps its id."),
   ("session.add", "A new task: a new row.")])

C("S8", SV + "src/planner.py", "What did I finish?", ("the tool get_progress", "planner.py", "schedules, blocks, progress_log"),
  [("async def days_between", ".options(WITH_BLOCKS))).all()"), ("async def read_progress", "for plan in plans for block")],
  [("select(Schedule)", "Asks for the days, as Python objects."),
   ("Schedule.user_id == user_id", "Only my days."),
   ("options(WITH_BLOCKS)", "Fetches the tasks and presses at once. See [[n-plus-one|why]]."),
   ("raise PlanError", "Refuses a period that is too long."),
   ('"status":', "The newest Done or Skip, or “no_answer”."),
   ('"snoozed":', "Counts how often I pressed Snooze."),
   ("for plan in plans", "One line for each task of each day.")])

C("S9", SV + "src/tools.py", "A tool that Claude can use", ("Claude", "tools.py", "planner.py"),
  [("current_user: ContextVar", "current_user: ContextVar"), ("async def set_schedule", "current_user.get(), date, blocks)")],
  [("current_user: ContextVar", "Holds whose plan it is, separately for each request."),
   ("async def set_schedule", "The function's name is the tool's name. The line `@mcp.tool()` above it adds it to Claude's list."),
   ("date: Day", "The inputs and their types become the schema that Claude receives."),
   ("blocks: Annotated", "At most 40 tasks."),
   ('"""Replace', "Claude reads this text to decide when to use the tool. It is part of the program."),
   ("Session.begin", "One transaction: all or nothing."),
   ("return await planner", "The real work is in planner.py.")])

C("A1", AP + "src/database.ts", "The phone's own copy", ("sync.ts and the screens", "database.ts", "SQLite on the phone"),
  [("export async function replaceAll", "^}"), ("function useLive", "addDatabaseChangeListener")],
  [("withExclusiveTransaction", "All or nothing, as on the server."),
   ("execAsync(WAIT)", "If someone else is writing, wait up to 5 seconds. Without this, the sync gave up with “database is locked”."),
   ("delete from blocks", "Throws the old copy away..."),
   ("insert into blocks", "...and writes the new one. Each ? is filled in safely."),
   ("useState", "The answer that the screen shows."),
   ("ask().then", "Asks the question again and stores the answer."),
   ("addDatabaseChangeListener", "Runs `load` each time the database changes, so the screen updates by itself.")])

C("A2", AP + "src/api.ts", "Asking the server for the plan", ("sync.ts", "api.ts", "GET /v1/sync"),
  [("export async function fetchPlan", "^}")],
  [("Promise<Plan>", "Not a plan yet, but a promise of one."),
   ("etag }", "Which version does this phone have?"),
   ("ask(`", "Sends the request. `ask` adds my key and gives up after 20 seconds."),
   ("status === 304", "Nothing new. We are finished."),
   ("reply.json()", "Reads the text and turns it into objects."),
   ("etag: reply", "Remembers the new version for next time."),
   ("days.flatMap", "The server sends days with tasks inside. The phone wants one flat list.")])

C("A3", AP + "src/sync.ts", "Send, fetch, set the alarms", ("app opened, button, background", "sync.ts", "api, database, alarms"),
  [("async function exchange", "^}"), ("let running", "let running"), ("export function sync", "^}")],
  [("await waiting()", "The presses that the server doesn't know yet."),
   ("sendAnswers", "Sends them first."),
   ("removeFromOutbox", "Removes only those that the server confirmed."),
   ("fetchPlan", "Then asks for the plan."),
   ("showAnswer", "A press made during this sync must not disappear."),
   ("resetAlarms", "Gives the phone the new alarm times."),
   ("running ??=", "If a sync is already running, join it and don't start another.")])

C("A4", AP + "src/background.ts", "Syncing while the app is closed", ("the phone's system", "background.ts", "sync.ts"),
  [("TaskManager.defineTask", "^}"), ("export async function startBackground", "^}")],
  [("defineTask", "Gives a job a name, before anything else runs."),
   ("await sync()", "The same sync as always."),
   ("return Failed", "Tells the phone that it should try again later."),
   ("registerTaskAsync", "Asks the phone to run the job now and then."),
   ("minimumInterval", "Not more often than every 15 minutes. The phone chooses the moment.")],
  [("Not for the alarm", "This job may run late, and on iPhone sometimes only at night. That's fine for copying a plan, but not for ringing.")])

C("A5", AP + "src/alarms.ts", "From task to alarm", ("sync.ts", "alarms.ts", "Kotlin or Swift"),
  [("const Native = ", "}>('DayPilotAlarm');"), ("export async function resetAlarms", "^}")],
  [("requireNativeModule", "Finds our Kotlin or Swift code. This is the bridge."),
   ("setAll(", "Replaces all planned alarms."),
   ("snooze(", "Rings one alarm again later."),
   ("stopRinging", "Silence."),
   ("takeOpened", "Is an alarm waiting for my answer? Then the app opens on the alarm screen."),
   ("problems()", "What could stop an alarm? The Today screen shows it in red."),
   ("filter(isAhead)", "Only tasks that haven't started yet."),
   ("Native.setAll", "From here on, the phone keeps the time.")])

C("A6", KT + "AlarmClock.kt", "Android: set the alarm, wake up", ("alarms.ts", "AlarmClock.kt", "Android's AlarmManager"),
  [("private fun set(alarm", "^  }"), ("private fun ring(alarm", "FLAG_UPDATE_CURRENT or")],
  [("val openApp", "What opens when I tap the little alarm icon."),
   ("setAlarmClock", "The strongest alarm that Android has: exact, and also in deep sleep."),
   ("SecurityException", "I switched exact alarms off in the settings."),
   ("setAndAllowWhileIdle", "Then a slightly late alarm is better than none."),
   ("getBroadcast", "A sealed note for later: “wake AlarmReceiver”."),
   ("setData", "Each task gets its own address, so two alarms don't replace each other.")],
  [("Then, at 09:00", "Android wakes AlarmReceiver, even if the app is closed. Its only job is to start AlarmService, which is on the next slides.")])

C("A7", KT + "AlarmService.kt", "Android: ring without a break", ("AlarmReceiver", "AlarmService.kt", "sound, vibration, voice, screen"),
  [("    quiet()  // if", "return START_REDELIVER_INTENT"), ("private fun play", "player.start()")],
  [("quiet()", "Two alarms never ring over each other."),
   ("ringing = alarm.id", "Remembers which alarm it is, so that answering an old one can't silence this one."),
   ("raiseVolumeIfMuted", "If the alarm volume is at zero, it turns it up."),
   ("player = ring()", "Starts the sound."),
   ("prepareVoice", "The voice speaks after 6 seconds, and then every minute."),
   ("START_REDELIVER", "If Android stops us, it starts us again with the same alarm."),
   ("setAudioAttributes", "Uses the alarm volume. Silent mode for calls doesn't matter."),
   ("setWakeMode", "Keeps the processor awake while the screen is black."),
   ("isLooping", "Again and again, until I answer. This makes it a ring and not a notification sound.")])

C("A8", IOS + "AppleAlarmClock.swift", "iPhone with iOS 26: a real alarm", ("alarms.ts", "AppleAlarmClock.swift", "Apple's AlarmKit"),
  [("let alert = ", "secondaryButtonBehavior"), ("// Both buttons", "sound: .default))"), ("struct OpenAlarm", "openAppWhenRun"), ("func perform", "return .result()")],
  [("let alert", "What the iPhone shows while it rings: a title and two buttons."),
   ("AlarmManager.shared.schedule", "Gives the alarm to the iPhone."),
   ("schedule: .fixed", "The exact moment."),
   ("stopIntent", "What a button does: open DayPilot at this task."),
   ("sound: .default", "Apple's own alarm sound. It rings until I press a button."),
   ("openAppWhenRun", "Brings DayPilot to the front."),
   ("UserDefaults", "Leaves a note: which task rang. `takeOpened()` reads it.")])

C("A9", IOS + "RepeatingRing.swift", "Older iPhones: sounds in a row", ("alarms.ts", "RepeatingRing.swift", "iPhone notifications"),
  [("let words = await", "content.interruptionLevel"), ("trigger: UNCal", "trigger: UNCal")],
  [("let words", "Records the sentence into a sound file, before the alarm is due."),
   ("[(0, shortRing)", "Ring, voice, long ring, voice, long ring. Apple allows at most 30 seconds for each sound."),
   ("for (n, sound)", "Plans each sound as its own notification."),
   ("content.sound", "Plays our ring, or our recorded voice."),
   ("interruptionLevel", "Marks it as urgent, so it can pass a Focus mode if I allow it."),
   ("trigger:", "The iPhone plays it at this second, even if the app is closed.")],
  [("The honest limit", "The silent switch still mutes these sounds, and they end after about 90 seconds.")])

C("A10", AP + "src/app/alarm.tsx", "The alarm screen", ("the alarm opens it", "alarm.tsx", "alarms.ts and sync.ts"),
  [("export default function", "}, [block?.id]);"), ("async function finishWith", "^  }"), ("<ChunkyButton text=\"Done\"", "text=\"Done\"")],
  [("useLocalSearchParams", "Which task rang? The id is in the address of this screen."),
   ("useBlock", "Reads the task from the phone's own copy. The test alarm isn't in it, so it has a task of its own."),
   ("useKeepAwake", "Keeps the screen bright."),
   ("say(sentenceFor", "iPhone: speaks now. On Android the service already speaks."),
   ("stopRinging", "First of all: silence."),
   ("await snooze", "Snooze: rings again in 10 minutes. This comes before the sync, so it can't get lost."),
   ("await answer", "Saves the press on the phone, then sends it."),
   ('text="Done"', "One of three buttons. All three use the same function.")])

C("A11", AP + "src/app/(tabs)/index.tsx", "The Today screen", ("I open the app", "index.tsx", "database.ts, sync.ts"),
  [("export default function", "const [refreshing"), ("async function refresh", "^  }"), ("<FlatList", "onRefresh")],
  [("const [now", "State: the time now. It decides which task is “now”."),
   ("useBlocks", "Today's tasks, live. When the database changes, the screen changes."),
   ("async function refresh", "Runs when I pull the list down."),
   ("await sync()", "If there is no internet, the saved plan stays."),
   ("<FlatList", "A list that draws only the cards I can see."),
   ("keyExtractor", "The task's id tells the cards apart."),
   ("renderItem", "How one task becomes one card.")])

C("A12", AP + "src/streak.ts", "Counting my streak", ("history.tsx", "streak.ts", "nothing: it only counts"),
  [("export function streak", "^}")],
  [("export function", "Takes the list of days, newest first."),
   ("const finished", "Leaves today out until it is good enough. So a new day never breaks the streak in the morning."),
   ("const firstMiss", "Finds the first day under 70%."),
   ("return firstMiss", "Everything before that day is the streak. No bad day at all (-1): every day counts.")],
  [("Why it has its own file", "It needs no phone and no internet, so a test can check it in a moment. See [[testing|how we test]].")])

C("A13", AP + "src/ChunkyButton.tsx", "The Duolingo-style button", ("every screen", "ChunkyButton.tsx", "theme.ts"),
  [("type Props", "translateY")],
  [("type Props", "What the button needs: a text, a colour, and what to do."),
   ("<Pressable", "A piece of the screen that notices touches."),
   ("pressed })", "Tells us if a finger is on it right now."),
   ("color.edge", "The dark layer behind."),
   ("color.face", "The bright layer in front."),
   ("translateY", "The face sits 5 points higher. When pressed it moves down, and it looks like a real key.")])
