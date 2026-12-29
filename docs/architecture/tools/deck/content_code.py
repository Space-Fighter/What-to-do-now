"""Which real lines each code slide shows. The lines are read from the files, so a slide can't show old code.

take:  [(first line contains, last line contains)]     marks: the lines that get a yellow number, in order
flow:  who calls it -> this -> what it calls"""
CODE = {}


def C(tag, file, title, flow, take, marks, concept=(), lib=()):
    CODE[tag] = dict(tag=tag, file=file, title=title, flow=flow, take=take, marks=[m for m, _ in marks],
                     steps=[s for _, s in marks], concept=list(concept), lib=list(lib))


SV, AP = "server/", "app/"
KT = "app/modules/daygoof-alarm/android/src/main/java/app/daygoof/alarm/"
IOS = "app/modules/daygoof-alarm/ios/"
WK = "app/modules/daygoof-wake/android/src/main/java/app/daygoof/wake/"

C("S1", SV + "src/models.py", "A table, written as a class", ("planner.py", "models.py", "Postgres"),
  [("class Block(Base)", "end_after_start"), ("        ExcludeConstraint", 'initially="DEFERRED"'), ("    id: Mapped[RandomId]\n    schedule_id: Mapped[UUID] = mapped_column(ForeignKey(\"schedules.id\"))\n    start:", "notes: Mapped"), ("    presses: Mapped", "presses: Mapped")],
  [("__tablename__", "The class becomes this table."),
   ("CheckConstraint", "The database itself refuses a task that ends before it starts."),
   ("ExcludeConstraint", "No two visible tasks of a day may start at the same time. It also makes an index, which finds the tasks of a day fast."),
   ("deferrable", "This rule is checked at the end of a change, so two tasks can swap places."),
   ("id: Mapped", "The primary key. Python makes a random id."),
   ("schedule_id:", "A foreign key: which day this task belongs to."),
   ("start: Mapped", "In Python we say `start`. In the table the column is called `start_time`."),
   ("notes: Mapped", "`str | None` means that this may be empty."),
   ("presses: Mapped", "Not a column. SQLAlchemy fills this list with the presses of the task.")])

C("S2", SV + "src/schemas.py", "The shape of a task that comes in", ("main.py and tools.py", "schemas.py", "planner.py"),
  [("class BlockIn", "return self")],
  [("class BlockIn", "What a new task must look like when the AI sends it."),
   ("start: Time", "Our own type: it takes the text 09:00 and gives us a real time."),
   ("title:", "Between 1 and 120 letters."),
   ("category:", "One of seven fixed words."),
   ("notes:", "May be left out. Then it is empty."),
   ("pinned:", "The description is for the AI. It reads this text to know when to use the field."),
   ("@model_validator", "Our own check. It runs after each single field is fine."),
   ("raise ValueError", "The AI gets to read these words and can fix the mistake.")],
  [("Same task, two classes", "`Block` in S1 says how it is stored. `BlockIn` says what may come in. See [[models-schemas|the idea]].")])

C("S3", SV + "src/auth.py", "Who is calling?", ("main.py", "auth.py", "api_tokens"),
  [("async def require_token", "raise HTTPException(429"), ("            update(ApiToken)", ".returning(ApiToken.user_id)")],
  [("key = scramble", "Cuts off the word Bearer and scrambles the key. Only scrambled keys are stored."),
   ("checked.get", "Was this key right a moment ago? Then we don't ask the database again."),
   ("look_up", "Otherwise we look for it in the table."),
   ("raise HTTPException(401", "No such key: the caller gets status 401."),
   ("checked[key]", "Remembers the good key for 60 seconds."),
   ("by_key.take", "Too many requests with one key: status 429. See [[S22|S22]]."),
   ("update(ApiToken)", "Finds the key and notes the time, in one step."),
   ("ApiToken.kind == kind", "Claude's key doesn't open the phone's door."),
   ("expires_at", "A key works for one year.")])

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

C("S6", SV + "src/planner.py", "Do two tasks overlap?", ("save_schedule()", "planner.py", "the AI reads the error"),
  [("def find_overlap", 'f"{before.start')],
  [("in_order = ", "Sorts the tasks by start time."),
   ("for before, current", "Walks through neighbours: 1 and 2, then 2 and 3."),
   ("if current.start <", "Starts before the last one ended? Then they clash."),
   ("return None", "No clash found."),
   ("if clash :=", "Asks and stores the answer in one line."),
   ("raise PlanError", "Stops everything. Nothing is saved, and the AI reads this sentence.")],
  [("Speed", "Sorting makes this O(n log n). See [[sweep|the idea]].")])

C("S7", SV + "src/planner.py", "Saving a whole day", ("the tool set_schedule", "planner.py", "schedules, blocks"),
  [("        insert(Schedule)", ".options(WITH_BLOCKS))"), ("    if plan is None or", "Call get_schedule again"), ('    remember(session, plan, "a new plan', "    memory.check_fixed(new")],
  [("insert(Schedule)", "Adds a row for the day..."),
   ("on_conflict_do_update", "...or, if the day exists, raises its version. This also locks the day."),
   ("where=Schedule.version", "But only if the AI has read the newest version. See [[optimistic|the idea]]."),
   ("raise PlanError", "Otherwise nothing is saved, and the AI must read again."),
   ("remember(", "Keeps a copy of the old day, for undo."),
   ("answered = ", "Tasks I already answered are never changed."),
   ("check_free", "New tasks must not clash. A done or skipped task gives its time back."),
   ("memory.check_fixed", "They must not overlap my classes either.")])

C("S8", SV + "src/planner.py", "What did I finish?", ("the tool get_progress", "planner.py", "schedules, blocks, progress_log"),
  [("async def days_between", ".options(WITH_BLOCKS))).all()"), ("async def read_progress", "for plan in plans for block")],
  [("select(Schedule)", "Asks for the days, as Python objects."),
   ("Schedule.user_id == user_id", "Only my days."),
   ("options(WITH_BLOCKS)", "Fetches the tasks and presses at once. See [[n-plus-one|why]]."),
   ("raise PlanError", "Refuses a period that is too long."),
   ('"status":', "The newest Done or Skip, or “no_answer”."),
   ('"snoozed":', "Counts how often I pressed Snooze."),
   ("for plan in plans", "One line for each task of each day.")])

C("S9", SV + "src/tools.py", "A tool that the AI can use", ("Claude", "tools.py", "planner.py"),
  [("current_user: ContextVar", "current_user: ContextVar"), ("async def shift_tasks", "minutes, starting_from)")],
  [("current_user: ContextVar", "Holds whose plan it is, separately for each request."),
   ("async def shift_tasks", "The function's name is the tool's name. The line `@mcp.tool()` above it adds it to the list of tools."),
   ("minutes: Annotated", "The inputs and their types become the schema that the AI receives. ge and le are the smallest and largest value."),
   ("starting_from", "A default value means that the AI may leave it out."),
   ('"""Move', "The AI reads this text to decide when to use the tool. It is part of the program."),
   ("Session.begin", "One transaction: all or nothing."),
   ("return await planner", "The real work is in planner.py.")])

C("S10", SV + "src/planner.py", "Remember a day, and put it back", ("every function that changes a day", "planner.py", "plan_changes"),
  [("def remember(", "before=[as_json"), ("    changes = [last] if", "    days = [await"), ("    for c in changes:", "        c.undone_at")],
  [("def remember", "Runs just before every change."),
   ("message_id=", "Which chat message asked for it. Empty for Claude's own app."),
   ("before=", "A copy of all tasks, as JSON."),
   ("changes = [last]", "A change from outside the chat is undone alone."),
   ("PlanChange.user_id == user_id", "A chat message may have made several changes. Then we take back all of them."),
   ("oldest = {", "They come from new to old, so the oldest copy of each day stays in the end."),
   ("put_back", "Makes each day look like its copy again."),
   ("undone_at", "Marks them, so the next undo goes one step further back.")])

C("S11", SV + "src/planner.py", "Moving everything by 30 minutes", ("the tool shift_tasks", "planner.py", "blocks"),
  [("    fixed = await memory.fixed_times(session, user_id, day)\n    moving", "There is no open task to move"), ('    remember(session, plan, f"moving', "    result = {")],
  [("moving = [", "Which tasks move? Not those that I answered, and no pinned ones."),
   ("memory.is_same", "Not a class either."),
   ("starting_from is None", "Only from a certain time on, if the AI asked for that."),
   ("is_today and", "Not what is already over."),
   ("raise PlanError", "Nothing left to move: the AI is told so."),
   ("remember(", "A copy for undo."),
   ("places = ", "The sums. `later()` refuses to go past midnight."),
   ("move(plan, places", "Checks the whole day, and only then uses the new times.")])

C("S12", SV + "src/planner.py", "The server asks before a big removal", ("save_schedule(), hide_block()", "planner.py", "turn.py"),
  [("def ask_before_removing", "ask me whether")],
  [("current_turn.get()", "The chat message that is being worked on."),
   ("if turn is None", "Claude's own app asks me by itself. And if I just said yes, there is nothing to ask."),
   ("turn.removed +=", "Counts over the whole message. So removing tasks one by one can't get around the rule."),
   ("BIG_REMOVAL", "Three open tasks or more is a lot."),
   ("needs_yes = True", "The phone will show a Yes button."),
   ("raise PlanError", "The tool fails, and the AI reads what it must ask me.")],
  [("Why in code?", "A sentence in the prompt is a wish. This is a rule: the AI can't skip it. See [[confirm|the idea]].")])

C("S13", SV + "src/memory.py", "My fixed times protect themselves", ("planner.py", "memory.py", "commitments"),
  [("def falls_on", "<= (fixed.last_day or day))"), ("def is_same", "return one in other"), ("def check_fixed", 'f"{f.start')],
  [("def falls_on", "Does this weekly time happen on this date?"),
   ("isoweekday", "1 is Monday, 7 is Sunday."),
   ("first_day or day", "No first day means that it counts already."),
   ("def is_same", "A task “DBMS lab” is my class itself, not a clash with it."),
   ("casefold", "Makes capital and small letters equal."),
   ("t.start < f.end and", "The rule for an overlap: each one starts before the other one ends."),
   ("raise PlanError", "Nothing is saved, and the AI reads why.")])

C("S14", SV + "src/memory.py", "Saving a text, and its numbers later", ("the tools add_note and save_document", "memory.py", "documents, chunks"),
  [("    document = Document(", "enumerate(split(body))"), ("            rows = (await session.execute(\n                select(Chunk, Document.title)", "chunk.embedding = n")],
  [("document = Document", "One row with the whole text."),
   ("session.flush()", "Sends it now, because the pieces need its id."),
   ("session.add_all(Chunk", "One row for each piece, still without numbers."),
   ("Chunk.embedding.is_(None)", "The worker looks for pieces without numbers. This is its to-do list."),
   ("skip_locked", "Locks these rows and skips rows that another worker has locked."),
   ("texts = [", "Puts the title in front, so a piece knows where it belongs."),
   ("asyncio.to_thread", "The maths takes a while. In another thread, it doesn't stop the server."),
   ("chunk.embedding = n", "SQLAlchemy writes the numbers at the end.")])

C("S15", SV + "src/memory.py", "Searching by meaning and by words", ("build_prompt(), search_memory", "memory.py", "chunks, documents"),
  [("    if by_meaning:", "    best = sorted(")],
  [("embed, [question]", "Turns my question into 384 numbers."),
   ("cosine_distance", "How far is each piece away? 0 means the same meaning."),
   ("CLOSE_ENOUGH", "Pieces that are too different are left out."),
   (".order_by(distance)", "The first ranking: the nearest 20."),
   ("plainto_tsquery", "Turns my question into search words, and “and” into “or”."),
   ("ts_rank_cd", "The second ranking: the best 20 by words."),
   ("1 / (RRF + place)", "Each piece gets points from each ranking. See [[rrf|the maths]]."),
   ("best = sorted", "The most points win.")])

C("S16", SV + "src/chat.py", "One message, from start to end", ("talk()", "chat.py", "gateway.py, planner.py"),
  [("    async with waiting_for", "    async with waiting_for"), ("        try:\n            async with Session.begin() as session:\n                reply = await shortcut", "turn.needs_yes and turn.changed"), ("                async with Session.begin() as session:\n                    await planner.undo", "turn.changed = False"), ("        async with Session.begin() as session:\n            session.add(Message(id=uuid4(), user_id=turn.user_id, role=\"assistant\"", "            session.add(trace)")],
  [("waiting_for", "One message at a time for each person, in order."),
   ("shortcut(", "First the way without AI."),
   ("except PlanError", "A broken rule is an answer too."),
   ("ask_claude", "Only if that found nothing, the AI works."),
   ("turn.needs_yes and turn.changed", "The server had to ask, but something was already changed."),
   ("undo_change", "Then all of it is taken back until I say yes."),
   ('role="assistant"', "Saves the answer."),
   ("session.add(trace)", "Saves what happened, in the same transaction.")])

C("S17", SV + "src/chat.py", "A message is carried out once", ("POST /v1/chat", "chat.py", "messages"),
  [("                insert(Message)", "on_conflict"), ("            old = await", "            old = await"), ("    async def work():", "events.put_nowait)"), ("            events.put_nowait(None)", "    task = asyncio"), ("    while (event :=", "        yield event")],
  [("insert(Message)", "The phone made the id of the message."),
   ("on_conflict_do_nothing", "The same id again: no second row."),
   ("old = await", "Is there an answer already? Then the phone gets that one, and nothing is done twice."),
   ("async def work", "The work is a task of its own."),
   ("events.put_nowait)", "Every step goes into a queue."),
   ("put_nowait(None)", "None means: finished."),
   ("create_task", "Starts it. If the phone loses the connection, it runs on."),
   ("yield event", "Passes each event to the phone as soon as it is there.")])

C("S18", SV + "src/chat.py", "Which model, and what does it see?", ("ask_claude()", "chat.py", "planner.py, memory.py"),
  [("def choose", 'return "quick"'), ("    today = await planner.read_schedule", "limit=6 if"), ("    context = {", '    return f"<context>')],
  [("def choose", "The router. Long texts and planning words need the better model."),
   ("read_schedule", "Loads today's plan before the AI starts. That saves a whole round of the loop."),
   ("memory.search", "Finds the texts that fit my message."),
   ('"facts":', "Everyday facts, always."),
   ('"memories":', "The pieces that the search found."),
   ('"conversation":', "The last eight messages, each cut to 500 letters."),
   ("u003c", "Hides the sign <, so no note can close the box early."),
   ('return f"<context>', "First the data, then my words.")])

C("S19", SV + "src/gateway.py", "The way to the model", ("chat.py", "gateway.py", "the runner"),
  [("        async with httpx.AsyncClient", "        raise ModelDown(f\"runner not reached"), ("    match event:", '            yield "text"')],
  [("AsyncClient", "Opens a connection. It gives up after 3 seconds if the runner is gone."),
   ("http.stream", "Sends the job, and reads the reply bit by bit."),
   ("status_code != 200", "The runner refused."),
   ("aiter_lines", "Each line is one JSON object."),
   ("raise ModelDown", "Any network problem becomes one error of our own."),
   ("match event", "Compares the shape of the object with each case."),
   ('yield "restart"', "The AI uses a tool, so the words so far weren't the answer."),
   ('yield "text"', "A few letters of the answer.")])

C("S20", "runner/app.py", "Starting Claude Code", ("gateway.py", "runner/app.py", "Claude Code, then /mcp"),
  [("    env = {", "                    claude.stdin.close()")],
  [("env = ", "The one-message key goes into the environment. Other programs could read a command line."),
   ("at_once", "At most two at the same time, because each needs memory."),
   ("empty:", "It works in an empty folder."),
   ("--print", "One question, one answer, no window."),
   ('"--tools", ""', "Takes away all built-in tools: no files, no commands, no web."),
   ("--allowedTools", "Only our own tools, and with --max-turns the loop can't run forever."),
   ("stream-json", "Every step is written as a line of JSON."),
   ("asyncio.timeout", "Too slow: it is stopped.")])

C("S21", SV + "src/embed.py", "From a text to 384 numbers", ("memory.py", "embed.py", "the model file"),
  [("def embed(", "    return average")],
  [("model()", "Loads the model once, at the first use."),
   ("encode_batch", "Cuts the texts into tokens."),
   ("ids = ", "Each token has a number."),
   ("real = ", "1 for a real token, 0 for filling."),
   ("network.run", "Runs the neural network. It gives 384 numbers for each token."),
   ("weights = ", "The filling must not count."),
   ("average = ", "The average over the real tokens stands for the whole text."),
   ("np.linalg.norm", "Makes every list 1 long. Then only the direction counts.")],
  [("The maths", "It is worked out by hand on [[pooling-maths|this slide]].")])

C("S22", SV + "src/limits.py", "Not too many requests", ("main.py and auth.py", "limits.py", "nothing"),
  [("    def take", "        return allowed")],
  [("def take", "Asks for one request. False means: too many."),
   ("time.monotonic()", "A clock that never jumps, not even when summer time begins."),
   ("forget_full", "Cleans up when there are very many callers."),
   ("self.buckets.get", "How many are left, and since when? A new caller starts with a full bucket."),
   ("left = min", "Adds what has dripped in since then, but never more than the bucket holds."),
   ("allowed = ", "Is there at least one?"),
   ("left - 1", "Takes it out.")],
  [("Token bucket", "See [[bucket|the idea with numbers]].")])

C("S23", SV + "src/memory.py", "Cutting a text into pieces", ("save_text()", "memory.py", "chunks"),
  [("    lines = []\n    for line in filter", "    return pieces")],
  [("text.splitlines()", "Goes through the lines and leaves out empty ones."),
   ("range(0,", "A very long line is cut every 120 words."),
   ("pieces, now", "The finished pieces, and the one we are filling."),
   ("> WORDS_PER_CHUNK", "Would this line make the piece too long?"),
   ("pieces.append", "Then the piece is finished."),
   ("now = [last]", "The next piece starts with the last line of this one, if there is room."),
   ("now.append(line)", "Adds the line."),
   ("return pieces", "The last piece is added too.")],
  [("Why?", "See [[chunking|the idea]].")])

C("S24", SV + "evals/run.py", "Asking the real AI, and checking the plan", ("I start it by hand", "evals/run.py", "chat.py, the database"),
  [("async def ask(case", "    return case, right")],
  [("async with places", "Only a few cases at the same time."),
   ("prepare(case)", "Makes a new person with the same day, facts and notes each time."),
   ("chat.talk(", "Sends the sentence the same way the phone does."),
   ("look(user_id", "Reads the database afterwards."),
   ("select(Trace)", "Reads how long it took."),
   ("case.check(after)", "Is the plan right? This checks the stored tasks, not the words of the answer."),
   ("speakable = ", "Can the answer be read aloud? No symbols, and at most 80 words.")],
  [("Why?", "See [[evals|the idea]].")])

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
  [("const Native = ", "}>('DayGoofAlarm');"), ("export async function resetAlarms", "^}")],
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
   ("player = ring(", "Starts the sound that I chose in Settings."),
   ("prepareVoice", "The voice speaks after 6 seconds, and then every minute."),
   ("START_REDELIVER", "If Android stops us, it starts us again with the same alarm."),
   ("setAudioAttributes", "Uses the alarm volume. Silent mode for calls doesn't matter."),
   ("setWakeMode", "Keeps the processor awake while the screen is black."),
   ("isLooping", "Again and again, until I answer. This makes it a ring and not a notification sound.")])

C("A8", IOS + "AppleAlarmClock.swift", "iPhone with iOS 26: a real alarm", ("alarms.ts", "AppleAlarmClock.swift", "Apple's AlarmKit"),
  [("let alert = ", "secondaryButtonBehavior"), ("// Both buttons", "alarm.sound).wav"), ("struct OpenAlarm", "openAppWhenRun"), ("func perform", "forKey: openedKey")],
  [("let alert", "What the iPhone shows while it rings: a title and two buttons."),
   ("AlarmManager.shared.schedule", "Gives the alarm to the iPhone."),
   ("schedule: .fixed", "The exact moment."),
   ("stopIntent", "What a button does: open DayGoof at this task."),
   ("sound: alarm.sound", "Apple's own alarm sound, or one of ours. It rings until I press a button."),
   ("openAppWhenRun", "Brings DayGoof to the front."),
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
  [("const { id } = useLocal", "const block"), ("if (block && Platform.OS", "say("), ("async function finishWith", "^  }"), ("async function tell", "listen: '1'")],
  [("useLocalSearchParams", "Which task rang? The id is in the address of this screen."),
   ("useBlock", "Reads the task from the phone's own copy."),
   ("isTest ?", "The test alarm isn't in the plan, so it has a task of its own."),
   ("say(sentenceFor", "iPhone: speaks now. On Android the service already speaks."),
   ("stopRinging", "First of all: silence."),
   ("await snooze", "Snooze: rings again in 10 minutes. This comes before the sync, so it can't get lost."),
   ("await answer", "Saves the press on the phone, then sends it."),
   ("leaveIfLocked", "If the phone was locked, the lock screen comes back."),
   ("listen: '1'", "“Tell me instead”: opens Talk, which starts to listen at once.")])

C("A11", AP + "src/app/(tabs)/index.tsx", "The Today screen", ("I open the app", "index.tsx", "database.ts, sync.ts"),
  [("const isNow", "const isNow"), ("export default function", "const loaded"), ("const timer = setInterval(() => setNow(new Date()), 10_000)", "const timer"), ("async function refresh", "^  }"), ("<Screen title", "blocks.map")],
  [("const isNow", "A task is “now” if it has started, hasn't ended, and has no answer yet."),
   ("const [now", "State: the time now. When it changes, the screen is drawn again."),
   ("useBlocks", "Today's tasks, live. When the database changes, the screen changes."),
   ("setInterval", "Looks at the clock every 10 seconds."),
   ("async function refresh", "Runs when I pull the page down."),
   ("await sync()", "If there is no internet, a short message appears and the saved plan stays."),
   ("<Screen", "The frame that all tabs share: the photo, the title and the scrolling."),
   ("<Hero", "The large timer. It is a part of its own, so only the timer is drawn again each second, not the whole list."),
   ("blocks.map", "One glass card for each task. `key` tells the cards apart.")])

C("A12", AP + "src/streak.ts", "Counting my streak", ("history.tsx", "streak.ts", "nothing: it only counts"),
  [("export function streak", "^}")],
  [("export function", "Takes the list of days, newest first."),
   ("const finished", "Leaves today out until it is good enough. So a new day never breaks the streak in the morning."),
   ("const firstMiss", "Finds the first day under 70%."),
   ("return firstMiss", "Everything before that day is the streak. No bad day at all (-1): every day counts.")],
  [("Why it has its own file", "It needs no phone and no internet, so a test can check it in a moment. See [[testing|how we test]].")])

C("A13", AP + "src/ears.ts", "From my voice to a text", ("Talk and the lock screen", "ears.ts", "the phone's speech recognition"),
  [("useSpeechRecognitionEvent('result'", "^  });"), ("useSpeechRecognitionEvent('end'", "^  });"), ("async function listen", "return Ears.stop()"), ("requestPermissionsAsync", "onProblem"), ("setHearing(true)", "Ears.start")],
  [("'result'", "Comes many times while I speak, each time with a better guess."),
   ("!mine.current", "Two screens can listen for these events. Only the one that started reacts."),
   ("setHeard", "Shows the words on the screen while I speak."),
   ("'end'", "I was silent for a moment, so the phone thinks I have finished."),
   ("onText(", "Hands over the final text. From here on it is the same as typing."),
   ("return Ears.stop()", "A second tap means: I have finished."),
   ("requestPermissions", "Asks for the microphone, but only when I first use it."),
   ("Ears.start", "Starts to listen.")])

C("A14", AP + "src/api.ts", "Reading the answer in pieces", ("assistant.ts", "api.ts", "POST /v1/chat"),
  [("export function readEvents", "^}"), ("const reply = await streamingFetch", "body:"), ("const reader", "forEach(onEvent)")],
  [("split('\\n\\n')", "An empty line ends each event, so we cut there."),
   ("parts.pop()", "The last part may be only half an event. We keep it for the next round."),
   ("JSON.parse", "Takes away “data: ” and turns the text into an object."),
   ("streamingFetch", "Expo's own fetch. The normal one waits until everything is there."),
   ("{ id, text }", "The id makes sure that the message is carried out only once."),
   ("getReader", "Opens the reply as something to read from, bit by bit."),
   ("reader.read()", "Waits for the next piece. `done` means: that was all."),
   ("decoder.decode", "Turns bytes into letters, and waits if a letter was cut in half."),
   ("forEach(onEvent)", "Hands each event to assistant.ts at once.")])

C("A15", AP + "src/voice.ts", "Speaking before the answer is complete", ("assistant.ts", "voice.ts", "expo-speech"),
  [("export function sentences", "return [parts"), ("  add(piece", "^  }"), ("  end(whole", "^  }"), ("  private speak", "say(sentence")],
  [("text.split", "Cuts after a full stop, a question mark or an exclamation mark."),
   ("parts.pop()", "The last part isn't finished yet, so it waits."),
   ("add(piece", "A new piece of the answer has arrived."),
   ("forEach(s =>", "Speaks each sentence as soon as it is complete."),
   ("!this.spoke", "Nothing was spoken yet? Then speak the whole answer now."),
   ("this.ended = true", "No more text will come."),
   ("this.open++", "Counts the sentences that wait to be spoken or are being spoken."),
   ("this.open--", "One is finished. When none is left, the phone can listen to me again.")])

C("A16", AP + "src/assistant.ts", "One message and its answer", ("Talk and the lock screen", "assistant.ts", "api.ts, voice.ts, sync.ts"),
  [("const id = again", "const id = again"), ("await chat(id, text", "const done"), ("speaker?.end(last.text)", "moves(before")],
  [("again ?? randomUUID", "A new id for a new message. If I tap “try again”, the old id is used."),
   ("await chat(", "Sends it. The function inside runs once for each event."),
   ("'working'", "Shows what the assistant is doing: “Changing your plan…”."),
   ("written += e.text", "Adds the new words to the answer on the screen."),
   ("speaker?.add", "Speaks them too, if I asked with my voice."),
   ("'restart'", "Those words weren't the answer, so throw them away."),
   ("const done", "The end: the whole answer, and if the plan changed."),
   ("await sync()", "A changed plan also needs new alarms, so sync at once."),
   ("moves(before", "Compares the day before and after: “LeetCode 14:00 to 14:30”.")])

C("A17", WK + "WakeService.kt", "Who has the microphone?", ("Settings switches it on", "WakeService.kt", "the model, then the screen"),
  [("val should", "ears?.stop()"), ("  private fun heard()", "^  }"), ("  private fun makeRoom()", "^  }"), ("  private fun talkIsOver()", "talkIsOver()"), ("    talking = false", "    woken = false")],
  [("val should", "Listen only if nobody is talking to the assistant, and only while charging if I chose that."),
   ("ears = Ears(", "Starts the listener on a thread of its own."),
   ("ears?.stop()", "Stops it and waits until the microphone is free."),
   ("private fun heard", "The model heard “Okay DayGoof”."),
   ("woken = true", "A note for the app. `takeWoken()` reads it once."),
   ("showAssistant()", "Lights the screen and opens DayGoof."),
   ("talking = true", "From now on the assistant has the microphone."),
   ("postDelayed", "If the app crashes and never reports back, it listens again after 90 seconds."),
   ("private fun talkIsOver", "The app says that the conversation is over.")])

C("A18", WK + "WakeService.kt", "The small model that listens", ("WakeService", "Ears, in WakeService.kt", "sherpa-onnx"),
  [("val piece = ShortArray", "^      }"), ("keywordsFile =", "keywordsThreshold")],
  [("ShortArray(RATE / 5)", "Room for 3,200 numbers, which is a fifth of a second of sound."),
   ("while (on", "Runs until it hears the words, or until someone stops it."),
   ("mic.read", "Waits for sound and fills the piece. While it waits, the processor has nothing to do."),
   ("acceptWaveform", "Gives the sound to the model, as numbers from -1 to 1. The next round overwrites the piece."),
   ("model.isReady", "Is there enough new sound for one step?"),
   ("model.decode", "One step: which sounds were that?"),
   ("isNotBlank", "Not empty means: it was our phrase."),
   ("keywordsFile", "The phrase, in several spellings."),
   ("keywordsScore", "These two numbers decide how easily it wakes up.")])

C("A19", AP + "src/app/wake.tsx", "The conversation on the lock screen", ("“Okay DayGoof” opens it", "wake.tsx", "ears.ts, assistant.ts"),
  [("const ears = useEars", "return close()"), ("const start = setTimeout", "const start"), ("listenAgain()", "listenAgain()"), ("async function talk", "setCanUndo")],
  [("useEars(talk", "When my sentence is complete, `talk` runs."),
   ("return close()", "I said nothing more, so the screen closes."),
   ("setTimeout(ears.listen", "Starts to listen after a quarter of a second. The other listener needs a moment to let go of the microphone."),
   ("listenAgain()", "However this screen closes, the phone listens for “Okay DayGoof” again."),
   ("setPhase('thinking')", "Shows “One moment”."),
   ("await ask(", "The same function as in Talk, but the answer is spoken."),
   ("ears.listen()", "The answer has been spoken. Now it listens for my next sentence."),
   ("setMoved", "Shows at most four tasks that moved."),
   ("setCanUndo", "If the plan changed, there is a button that undoes it.")])

C("A20", AP + "src/Glass.tsx", "The glass, calculated on the graphics chip", ("every screen", "Glass.tsx", "Skia"),
  [("half4 main(float2 at)", "^}`)"), ("<Shader source", "</Shader>")],
  [("half4 main", "Runs once for each dot of the card. `at` is the place of the dot."),
   ("float inside", "Outside of the round corners there is no glass."),
   ("float calm", "In the middle almost 1: the light goes straight on. At the edge 0: it bends."),
   ("float2 bend", "The direction in which this dot looks aside."),
   ("scale).r", "Red: looks at the photo a bit further inside, up to 54 points."),
   ("chroma)).g", "Green: looks up to 40 points aside."),
   ("chroma)).b", "Blue: up to 26. The three colours drift apart, and that is the rainbow."),
   ("<Shader", "Gives the program its numbers: where the card is, and how strongly it bends."),
   ("<ImageShader", "The photo that the program looks at. It was blurred before, only once.")])

C("A21", AP + "src/app/(tabs)/index.tsx", "The large timer", ("index.tsx", "Hero()", "countdown() in time.ts"),
  [("function Hero(", "if (!shown) return null"), ("{countdown(now", "{countdown(now"), ("<Text style={[{ fontFamily: font.strong, fontSize: 22", "left, until")],
  [("function Hero", "Gets today's tasks. When the plan changes, it gets the new ones and the timer jumps to the right time."),
   ("const [now", "State: the time now. It belongs to Hero alone, so a change draws only the timer again."),
   ("setInterval", "Every 1000 milliseconds: ask the phone's clock and draw again."),
   ("clearInterval", "Stops the ticking when the timer leaves the screen."),
   ("const current", "The task that is running now, if there is one."),
   ("const next", "Otherwise the next one that has no answer yet."),
   ("return null", "Nothing left today: draw no timer."),
   ("{countdown", "Until the end of this task, or until the start of the next one."),
   ("left, until", "Says which of the two it is.")])

C("S25", SV + "src/main.py", "The code that connects a phone", ("the page /connect", "main.py", "connect_link() in auth.py"),
  [('@app.get("/v1/connect-code")', "return Response(picture")],
  [('@app.get("/v1/connect-code")', "Only the page /connect asks for this address."),
   ("require_token", "No device key, no picture."),
   ("key = ", "The key without the word Bearer."),
   ("picture = ", "A file that exists only in memory."),
   ("segno.make", "The library segno draws the QR code. connect_link() builds the text in it: the address, then #, then the key."),
   ("return Response", "Sends the picture. `no-store` means: don't keep a copy.")])

C("S26", "render/start.py", "Two programs in one container", ("Render", "start.py", "the server and the runner"),
  [("    prepare()\n    uvicorn", "src.main:app"), ("        subprocess.Popen([*uvicorn, RUNNER_PORT", "extra_groups=[]),"), ("    signal.signal", "    signal.signal"), ("    while all(", "sys.exit(max(codes")],
  [("prepare()", "First the tables and my keys. Until then, nobody gets in."),
   ("**as_server(*uvicorn", "Starts the server as user 1001, open to the outside."),
   ('"--host", "127.0.0.1"', "Starts the runner as user 1000. 127.0.0.1 means: only this container can reach it."),
   ("signal.signal", "Render says “stop”: let both finish properly."),
   ("while all(", "Looks once a second: do both still run?"),
   ("ping()", "Every 10 minutes one visit, so the server stays awake."),
   ("sys.exit(", "One stopped, so everything stops. Render sees that and starts it again.")])

C("A22", AP + "src/sync.ts", "Connecting to a new server", ("connect.tsx", "connectTo()", "/ready, then sync()"),
  [("export async function connectTo", "const { url: oldUrl"), ("  const until", "if (reply.ok) break"), ("  if (running) await", "    await saveSettings({ url: oldUrl")],
  [("const url = ", "Refuses unsafe addresses."),
   ("const { url: oldUrl", "Remembers the old server, in case the new one doesn't work."),
   ("const until", "A sleeping server gets 90 seconds."),
   ("/ready", "Are the server and its database awake? Try again every 3 seconds."),
   ("if (running)", "Waits for a sync with the old server."),
   ("etag: ''", "Empty means: I have no plan from you yet."),
   ("await sync()", "The real test: does the key work, and does the plan arrive?"),
   ("url: oldUrl", "If not, everything is as before.")])

C("A23", AP + "src/Problems.tsx", "What the phone still has to allow", ("welcome.tsx, index.tsx", "useProblems()", "alarms.ts, Android"),
  [("  const [list, setList] = useState<", "return () => state.remove()"), ("  const repair", "  }, [check]);")],
  [("const [list", "null means “not checked yet”. An empty list means “everything is fine”."),
   ("const check", "Asks our Kotlin code what is missing."),
   ("AppState.addEventListener", "I leave the app to change a setting. When I come back, check again, so the page moves on by itself."),
   ("PermissionsAndroid.request", "Shows Android's own question."),
   ("Linking.openSettings", "After two times No, Android doesn't ask again. Then only the settings page helps."),
   ("await fix(problem)", "Opens the right settings page for the other three.")])
