"""What each file is for. One slide per entry."""
FILES = {}


def F(sid, name, title, side, what, tables, works, api, functions, code):
    FILES[sid] = {"file": name, "title": title, "side": side, "for": what, "tables": tables, "with": works, "api": api, "functions": functions, "code": code}


F("f-models", "server/src/models.py", "File: models.py", "server",
  "It describes our twelve database tables as Python classes. One class is one table. Everything else in the server uses these classes and never writes table names as text.",
  "All twelve. This file defines them.", "Alembic compares it with the real database and writes the migration. planner.py, memory.py, chat.py and auth.py use the classes.", "No. It only describes how data is stored.",
  [["User, ApiToken", "The person, and the scrambled secret keys that belong to them."], ["Schedule", "One day's plan, with its version number. Its `blocks` list gives the visible tasks in order."],
   ["Block", "One task: times, title, category, notes, and whether it is pinned."], ["Block.status", "Looks at the presses and returns the newest Done or Skip, or None when I haven't answered."],
   ["ProgressLog", "One button press."], ["PlanChange", "How a day looked before a change, so the change can be undone."], ["Fact, Commitment", "An everyday fact about me, and a time of the week that I can't move."],
   ["Document, Chunk", "A longer text, and one piece of it that search can find."], ["Message, Trace", "One message of the chat, and what the assistant did for it."]], ["S1"])
F("f-migrations", "server/migrations/", "Folder: migrations", "server",
  "It changes the real database when models.py changes. Each file in versions/ is one step, and the database remembers which steps it has done.",
  "It creates all twelve. It also adds one small table of its own, alembic_version, which holds the number of the last step.", "models.py says what the tables should look like. db.py gives the connection.", "No. You run it by hand with one command.",
  [["alembic.ini, env.py", "The settings, and the start: it connects to the database and hands over our classes."],
   ["versions/0001_init.py", "The first six tables."], ["versions/0002_key_expiry.py", "Adds expires_at, so a key stops working after a year."], ["versions/0003_undo.py", "Adds plan_changes for undo."],
   ["versions/0004_memory.py", "Adds the memory tables. It moves my old notes into documents and then removes the old notes table, so nothing is lost."], ["versions/0005_chat.py", "Adds messages and traces."],
   ["upgrade()", "Goes one step forward."], ["downgrade()", "Goes one step back."]], [])
F("f-schemas", "server/src/schemas.py", "File: schemas.py", "server",
  "It describes what may come in and what goes out. Wrong data is refused here, before it reaches our rules or the database.",
  "None. It never touches the database.", "tools.py and main.py use the classes for their inputs. planner.py uses BlockOut for the answers.", "No, but it decides what every endpoint accepts.",
  [["PlanError", "Our own error for a broken rule. The AI may read its words."], ["Time", "Outside it is the text 09:00. Inside our program it is a real time that can be compared."], ["Category", "The seven allowed words, such as leetcode."],
   ["BlockIn", "A task that the AI sends."], ["BlockChanges", "The same fields, but each may be missing. Used to change one task."],
   ["BlockOut", "A task that we send out. It has no deleted_at, because that is nobody else's business."], ["CommitmentIn", "A time of each week, such as a class."], ["ChatIn", "One message to the assistant, with the id that the phone made."], ["Answer", "One button press from the phone."]], ["S2"])
F("f-auth", "server/src/auth.py", "File: auth.py", "server", "It answers one question: who is calling? Without a good key, nothing else runs.",
  "api_tokens. It looks for the key and writes the time into last_used_at, at most once a minute for each key.", "main.py calls it for every request. create_tokens.py uses scramble() too. limits.py counts the requests.", "No. It guards the endpoints.",
  [["scramble()", "Turns a secret key into its fingerprint."], ["require_token()", "Returns the id of the key's owner. A key that was right a moment ago isn't looked up again. A wrong key gets status 401, too many requests get 429."],
   ["look_up()", "Finds the key in the table. It must be for this door, not switched off and not expired."], ["checked", "The keys that were right in the last 60 seconds. The price: a key that I switch off still works for up to a minute."]], ["S3"])
F("f-db", "server/src/db.py", "File: db.py", "server", "It makes the connection to Postgres and shares it with the whole server.",
  "None directly.", "It reads the secret address from the environment. auth.py, tools.py, memory.py, chat.py and main.py open sessions with it.", "No.",
  [["make_engine()", "Prepares the address and creates the engine, which holds the pool of connections."], ["engine", "The one engine of this program."],
   ["Session", "Makes a new session. Each request opens its own."]], ["S4"])
F("f-main", "server/src/main.py", "File: main.py", "server", "It is the front door. It connects addresses to functions, checks the key and sends the answer.",
  "None directly. planner.py, memory.py and chat.py do that.", "auth.py checks the key, limits.py counts, logs.py writes down what happened, tools.py is behind /mcp.", "Yes: /mcp for the AI, seven /v1 endpoints for the phone, and /health and /ready for us.",
  [["watch()", "Runs around every request. It gives it a number, limits it, measures it and writes one line about it."], ["guard_claude_door()", "For /mcp only. It accepts Claude's key, or a key for one chat message."],
   ["sync(), progress(), history()", "The plan for the phone, my button presses, and the past days."], ["talk()", "POST /v1/chat: passes the assistant's answer on, bit by bit."], ["old_messages()", "GET /v1/chat: the chat so far."],
   ["everything_remembered(), forget()", "Show the memory, and remove something from it."], ["health(), ready()", "Does the program run? Does it also reach the database?"],
   ["refused(), bad_data()", "Turn errors into one clear format for the caller."], ["lifespan()", "Starts the memory worker with the program, and stops it at the end."]], ["S5"])
F("f-limits", "server/src/limits.py and logs.py", "Files: limits.py and logs.py", "server", "limits.py stops a caller who sends too many requests. logs.py writes one line for each event, so we can find out later what happened.",
  "None. The buckets are kept in memory, the lines go to Docker's log.", "main.py uses both. auth.py limits each key.", "No.",
  [["Limit.take()", "Uses up one request. It returns False when the caller has none left."], ["Limit.forget_full()", "Throws away what we don't need to remember."],
   ["request_id", "The number of the current request. It is in every line, and the caller gets it too."], ["AsJson", "Writes a line as JSON, so a program can search it."], ["note()", "Writes one line. Keys, titles and messages never go in here, because logs are read by more people than databases."]], ["S22"])
F("f-planner", "server/src/planner.py", "File: planner.py", "server", "It holds all the rules of the plan. Both doors use these functions, so the AI and the phone always follow the same rules.",
  "schedules, blocks, progress_log and plan_changes. It also reads users, api_tokens and documents.", "tools.py, chat.py and main.py call it. It asks memory.py for my fixed times.", "No, but each endpoint for the plan ends here.",
  [["find_overlap(), check_overlap(), check_free()", "Find two tasks at the same time. The time of an answered task counts as free."], ["clock(), local_now()", "The time where I live. Tests can stop this clock."],
   ["read_schedule()", "One day, with everything that matters for planning it."], ["save_schedule(), add_blocks()", "Replace a day, or add tasks to it."], ["change_block(), hide_block()", "Change or hide one task."],
   ["shift_blocks(), swap_blocks(), move()", "Work out new times and check the whole day."], ["remember(), undo_change(), put_back()", "Keep a copy of a day, and put it back."], ["ask_before_removing()", "Makes the AI ask me before a big removal."],
   ["taken_times(), read_progress()", "What can't move, and what I finished."], ["read_sync(), read_history()", "The two answers for the phone."], ["save_answer()", "Stores a press, and ignores copies."]], ["S6", "S7", "S8"])
F("f-tools", "server/src/tools.py", "File: tools.py", "server", "It lists the seventeen actions that an AI may use, with a description of each.",
  "None directly. planner.py and memory.py do that.", "The MCP library reads this file. Each tool calls one function in planner.py or memory.py.", "Yes, it is what stands behind /mcp.",
  [["mcp", "The MCP server object that collects our tools."], ["current_user", "Whose plan is it? main.py fills this in for each request."], ["get_schedule, get_progress, get_fixed_times", "Read the plan, what I finished, and what can't move."],
   ["set_schedule, add_tasks, update_block, delete_block", "Build a day, or change single tasks."], ["shift_tasks, swap_tasks", "Move tasks. The server does the sums."], ["answer_task", "Marks a task as done or skipped."], ["undo_last_change", "Takes back the last change."],
   ["remember_fact, add_note, add_fixed_times, save_document", "Save something into the four kinds of memory."], ["search_memory, forget", "Find something in the memory, or remove it."]], ["S9"])
F("f-tokens", "server/scripts/", "Files: create_tokens.py and replace_key.py", "server", "I run the first one once. It adds me as a user and shows my two secret keys: one for Claude, one for my phone. The second one makes a new key when an old one is lost.",
  "The first adds one row to users and two rows to api_tokens. The second adds a new key and switches the old one off.", "It uses scramble() from auth.py and the session from db.py.", "No. I start it myself in a terminal.",
  [["create_tokens()", "Checks the timezone, makes two long random keys, and stores only their fingerprints. The real keys are printed once and never saved."], ["replace_key.py", "Makes a new key for Claude or for the phone, and fills in revoked_at for the old one. The old key stops working within a minute."]], [])

F("f-chat", "server/src/chat.py", "File: chat.py", "server", "It is the assistant inside the app. It takes my message, finds the cheapest way to carry it out, and streams the answer.",
  "It writes messages and traces, and reads plan_changes. planner.py and memory.py read the rest.", "main.py calls it. It uses planner.py, memory.py, turn.py for the one-message key, and gateway.py for the AI.", "It stands behind POST /v1/chat and GET /v1/chat.",
  [["SYSTEM", "The rules for the AI. They never change, so they can be cached."], ["plain()", "Makes a sentence simple: small letters, no commas, no “please”."], ["shortcut()", "Carries out commands with only one meaning, such as “undo”, without any AI."], ["open_today()", "The tasks of today that are still open."],
   ["choose()", "Picks the model: quick or planning."], ["build_prompt()", "Collects what the AI must know for this message."], ["answer()", "One message from start to end."], ["ask_claude()", "Runs the agent loop and passes its events on."],
   ["talk()", "Makes sure that a message is carried out once, and streams what happens."], ["read_chat()", "The newest messages for the screen."]], ["S16", "S17", "S18"])
F("f-turn", "server/src/turn.py", "File: turn.py", "server", "A “turn” is one message of the chat while it is being worked on. This file knows whose message it is, and makes a key that only works for this message.",
  "None. It lives in memory for a few seconds.", "chat.py makes the turn and the key. main.py checks the key at /mcp. planner.py asks the turn whether I said yes.", "No.",
  [["Turn", "The facts of one message: whose it is, whether I confirmed something, whether the plan changed, and which tasks were removed."], ["current_turn", "The turn of this request. None means that Claude's own app is calling."],
   ["issue_pass()", "Makes a random key that starts with turn_ and works for a short time."], ["turn_of()", "Finds the turn that belongs to a key, if the time isn't over."], ["end_pass()", "Destroys the key as soon as the answer is there."]], ["S12"])
F("f-gateway", "server/src/gateway.py", "File: gateway.py", "server", "It is the only file that knows how to reach an AI model. If I use another model one day, I change this file and nothing else.",
  "None.", "chat.py calls it. It talks to the runner over the network.", "No, but it calls the runner's POST /run.",
  [["Job", "What we order: model, rules, prompt, key, and the limits for rounds and seconds."], ["Result", "The answer, the number of rounds and the tokens used."], ["ModelDown, LimitReached", "Two errors of our own: the AI can't be reached, or my subscription has no room left for now."],
   ["run()", "Sends the job and gives back events while the AI works."], ["read()", "Translates one line of Claude Code into one of our events, and ignores everything else."]], ["S19"])
F("f-runner", "runner/app.py", "File: runner/app.py", "server", "It is a small program of its own. It holds my Claude sign-in and runs Claude Code, which does the agent loop.",
  "None. It doesn't even know the address of the database.", "Only gateway.py calls it. Claude Code inside it calls our tools at /mcp.", "Yes: POST /run and GET /health, but only our server can reach them.",
  [["MCP", "Tells Claude Code where our tools are, and which key to use."], ["Job", "Checks the order: a known form of model name, at most 30 rounds and 300 seconds."], ["run()", "Checks the runner key and answers with a stream."],
   ["lines()", "Starts Claude Code, gives it the prompt, passes its lines on, and stops it in the end."], ["wanted()", "Keeps only two kinds of lines: a small step, and the result."], ["error()", "Writes our own line if something went wrong."]], ["S20"])
F("f-memory", "server/src/memory.py", "File: memory.py", "server", "It holds what DayPilot knows about me: facts, fixed times, and texts that can be searched.",
  "facts, commitments, documents and chunks.", "tools.py, chat.py and planner.py call it. It uses embed.py to turn texts into numbers.", "No, but GET and DELETE /v1/memory and nine tools use it.",
  [["read_facts(), save_fact()", "The everyday facts, at most 20."], ["fixed_times_between(), falls_on(), check_fixed()", "Find the fixed times of a day, and refuse tasks that overlap them."], ["split()", "Cuts a text into pieces of about 120 words."],
   ["save_text()", "Saves a text and its pieces."], ["fill_embeddings()", "Adds the numbers to pieces that have none."], ["Worker", "Runs that in the background. It sleeps until wake() is called."], ["search()", "Finds the best pieces, by meaning and by words."],
   ["read_all(), forget()", "Show everything, and remove something."]], ["S13", "S23", "S14", "S15"])
F("f-embed", "server/src/embed.py", "File: embed.py", "server", "It turns a text into 384 numbers that stand for its meaning. The model runs on our own machine, so it costs nothing and my notes stay private.",
  "None.", "memory.py calls it. It reads the model file all-MiniLM-L6-v2, which is about 90 MB and is packed into our Docker image.", "No.",
  [["SIZE = 384", "How many numbers this model gives. The column in the database has the same size."], ["MOST_TOKENS = 256", "The model reads only so much. That is why our pieces have about 120 words."], ["model()", "Loads the model once. `@cache` remembers it for the next time."],
   ["embed()", "Takes several texts and returns one list of 384 numbers for each."]], ["S21"])
F("f-evals", "server/evals/", "Folder: evals", "server", "It measures how good the assistant and the search are. Without it, I would only have a feeling.",
  "All of them, but in a database of their own that is emptied before each run.", "It starts our real server and the real runner, and sends real sentences.", "No. I start it by hand after I change the prompt, a tool or the model.",
  [["cases.py", "63 cases: what I say, and a small check of how the plan must look afterwards."], ["run.py", "Asks the real AI all of them, and prints how many plans are right and how long it took."], ["prepare()", "Makes the same person with the same day for each case."], ["ask()", "Sends the sentences and checks the plan."],
   ["standing_clock()", "Stops the time at a Tuesday, 12:00, so “tomorrow” always means the same day."], ["search_cases.py", "40 questions about 20 notes and 5 texts, each with the right piece."], ["search.py", "Measures the search. It needs no AI, so it also runs in GitHub's tests."], ["RESULTS.md", "The numbers of every important run."]], ["S24"])

F("f-database", "app/src/database.ts", "File: database.ts", "phone", "It keeps my plan on the phone, so the app works without internet.",
  "The three phone tables: blocks, outbox and days.", "sync.ts writes the plan. The screens and the alarms read it.", "No.",
  [["blocksOf(), blockById()", "The tasks of one day, or one task."], ["upcoming()", "All tasks without an answer. The alarms are made from these."], ["replaceAll()", "Swaps the whole copy for a new one."],
   ["setStatus()", "Marks a task as done or skipped."], ["addToOutbox(), waiting()", "Store a press, and list those that aren't sent yet."], ["removeFromOutbox()", "Forgets presses that the server confirmed."],
   ["useBlocks(), useBlock(), useDays()", "The same questions, but live: the screen updates by itself. useBlocks() gives null while it is still loading."]], ["A1"])
F("f-api", "app/src/api.ts", "Files: api.ts and settings.ts", "phone", "api.ts sends requests to my server. settings.ts keeps the server's address and my secret key in the phone's encrypted storage.",
  "None.", "sync.ts and assistant.ts call api.ts. The other side is main.py on the server.", "It isn't one, but it calls all seven of our /v1 endpoints.",
  [["fetchPlan()", "Asks for the next seven days, or learns that nothing changed."], ["sendAnswers()", "Sends my presses and returns the ids that were saved."], ["fetchHistory()", "One line for each of the last 90 days."],
   ["ask()", "Adds the key to each request and gives up after 20 seconds."], ["chat()", "Sends one message and reports each piece of the answer."], ["readEvents()", "Cuts the stream of text into events."], ["fetchChat()", "The last 60 messages of the chat."],
   ["fetchMemory(), forget()", "What DayPilot remembers about me, and delete one of these things."], ["loadSettings(), useSettings()", "Read the encrypted settings: once, or live for a screen."]], ["A2", "A14"])
F("f-sync", "app/src/sync.ts", "File: sync.ts", "phone", "It is the heart of the app. It sends my presses, fetches the plan and resets the alarms, always in this order.",
  "It reads and writes all three phone tables, through database.ts.", "api.ts for the internet, database.ts for the copy, alarms.ts for the ringing.", "No, but it decides when we call the API.",
  [["exchange()", "Send, fetch, set alarms."], ["sync()", "Starts an exchange, or joins one that is already running."], ["syncNow()", "Remembers when it worked, and notices when the key was refused."],
   ["answer()", "Stores a press first, then tries to send it."], ["syncHistory()", "Refreshes the past days."]], ["A3"])
F("f-background", "app/src/background.ts", "File: background.ts", "phone", "It asks the phone to run a sync now and then while the app is closed.",
  "None directly.", "It runs sync.ts.", "No.", [["defineTask('sync')", "Says what the job does."], ["startBackgroundSync()", "Asks the phone to run the job, at most every 15 minutes."]], ["A4"])
F("f-alarms", "app/src/alarms.ts", "File: alarms.ts", "phone", "It turns tasks into alarms and hands them to the phone's own code. It is the TypeScript end of the bridge.",
  "None directly.", "sync.ts calls it. It calls our Kotlin module on Android and our Swift module on iPhone.", "No.",
  [["sentenceFor()", "Builds the words: “It's 09:00. LeetCode. Until 10:30.”"], ["resetAlarms()", "Replaces all alarms with those of the tasks ahead."], ["snooze()", "Rings one task again later."],
   ["stopRinging()", "Stops the sound."], ["problems(), fix()", "Find settings that could stop an alarm, and open the right settings page."], ["playSound(), stopSound()", "Play an alarm sound once, for the play buttons in Settings."], ["leaveIfLocked()", "Goes back to the lock screen after my answer."]], ["A5"])
F("f-clock", "AlarmClock.kt and AlarmReceiver.kt", "Files: AlarmClock.kt and AlarmReceiver.kt", "phone", "AlarmClock gives our alarms to Android. AlarmReceiver is what Android wakes up at 09:00.",
  "None. It keeps a small list of its own, so alarms can be set again after a restart.", "alarms.ts calls it over the bridge. AlarmReceiver starts AlarmService.", "No.",
  [["setAll()", "Cancels the old alarms and sets the new ones. A snoozed alarm stays, and so does one that is ringing."], ["snooze(), forget()", "Set one alarm for later, or remove it."], ["restore()", "Sets everything again. An alarm missed by less than 15 minutes rings at once."],
   ["AlarmReceiver", "Woken by Android at the right minute. It starts the ringing."], ["BootReceiver", "Woken after a restart, an update, or a change of time or time zone. It calls restore()."]], ["A6"])
F("f-service", "AlarmService.kt", "File: AlarmService.kt", "phone", "It rings, vibrates and speaks on Android, and doesn't stop until I answer.",
  "None.", "AlarmReceiver starts it. alarm.tsx stops it when I press a button.", "No.",
  [["onStartCommand()", "Starts everything: notification, sound, vibration, voice."], ["ring(), play()", "Play the sound that I chose, in a loop. If that fails, a ring that is built into the app. Sounds.kt knows where each sound is."],
   ["raiseVolumeIfMuted()", "Turns the alarm volume up if it is at zero."], ["speak(), loudAgain()", "Make the ring quiet, say the task, make the ring loud again, and repeat every minute. If the voice breaks, the ring gets loud again by itself."],
   ["notification()", "Shows the alarm and opens the alarm screen over the lock screen."], ["showIfAppIsOpen()", "If I am using DayPilot, it goes to the alarm screen at once."], ["quiet()", "Stops all of it."]], ["A7"])
F("f-swift", "The Swift files", "Files: the iPhone alarm in Swift", "phone", "They do on iPhone what the Kotlin files do on Android. Apple allows less, so there are two ways to ring.",
  "None. AppleAlarmClock keeps a small list of alarm ids.", "alarms.ts calls them over the bridge.", "No.",
  [["DayPilotAlarmModule", "The bridge. It checks the iOS version and picks one of the two ways."], ["AppleAlarmClock", "iOS 26 and newer: gives alarms to Apple's AlarmKit."], ["OpenAlarm", "What the buttons on Apple's alarm do: open DayPilot at the right task."],
   ["RepeatingRing", "Older iPhones: plans five sounds in a row for each task."], ["spoken()", "Records my sentence into a sound file, so that a closed app can still “speak”."]], ["A8", "A9"])
F("f-alarm-screen", "app/src/app/alarm.tsx", "File: alarm.tsx", "phone", "It is the screen I see when it rings. It also opens over the lock screen.",
  "It reads the task from blocks, and stores my press in outbox, through database.ts and sync.ts.", "alarms.ts stops the ring. sync.ts sends the press. voice.ts speaks on iPhone.", "No.",
  [["AlarmScreen()", "Draws the time, the task and four buttons: Done, Snooze, Skip and “Tell me instead”."], ["finishWith()", "Silence first, then snooze if I asked for it, then save my answer."], ["tell()", "Stops the ring and opens Talk, so I can say what I want instead."],
   ["hardwareBackPress", "The back button does nothing here. Otherwise I could hide an alarm that still rings."]], ["A10"])
F("f-today", "app/src/app/(tabs)/index.tsx", "Files: index.tsx and Problems.tsx", "phone", "index.tsx is the Today screen. Problems.tsx adds a red card when a setting could stop an alarm.",
  "It reads blocks through useBlocks().", "sync.ts when I pull down. alarms.ts for the red cards. sample.ts for the sample day.", "No.",
  [["TodayScreen()", "Puts the page together: the red cards, the timer and the tasks."], ["Hero()", "The large timer. It counts down to the end of this task, or to the start of the next one."], ["Task()", "One task as a glass card: Done, Skipped or Now."], ["isNow()", "Is this task running right now? Then its border is green."],
   ["refresh()", "Syncs when I pull the page down."], ["startSampleDay()", "Makes a day to try the app without a server. It stays on the phone."], ["Problems()", "Shows what is wrong, with a button that fixes it."]], ["A11", "A21"])
F("f-tabs", "history.tsx and settings.tsx", "Files: history.tsx, streak.ts, settings.tsx", "phone", "Two more tabs. History shows my streak. Settings holds the sounds, the voices, the look, the memory and the server.",
  "History reads days. Settings uses the encrypted storage.", "sync.ts, streak.ts, settings.ts, voice.ts, alarms.ts and wake.ts.", "No.",
  [["HistoryScreen()", "The streak, the last seven days as bars, and one line per day."], ["streak(), lastWeek()", "Count the good days in a row, and collect the last seven days."], ["SettingsScreen()", "Cards that open and close, so all choices of one kind are visible at once."], ["hearSound(), hearVoice()", "The play buttons: hear a sound or a voice without choosing it."],
   ["setWake()", "Switches “Okay DayPilot” on or off, and asks for the microphone."], ["connect()", "Saves the address and the key, then does a full sync."], ["testAlarm()", "Rings in one minute, so I can lock the phone and check it."], ["MemoryCard()", "Shows what DayPilot remembers about me. I can delete each thing."]], ["A12"])
F("f-voice", "app/src/ears.ts", "Files: ears.ts and voice.ts", "phone", "ears.ts turns my voice into text. voice.ts turns text into a voice. Both use what the phone already has, so they cost nothing.",
  "None.", "Talk, the lock screen and the alarm screen use them.", "No.",
  [["useEars()", "Gives a screen everything it needs to listen: is it listening, what has it heard, start and cancel."], ["listen(), cancel()", "Start to listen, or stop and forget what was heard."], ["say(), hush()", "Speak one sentence with my chosen voice, or be silent at once."],
   ["sentences()", "Cuts a text into complete sentences and an unfinished rest."], ["Speaker", "Speaks an answer while it is still being written."], ["nameVoices(), useVoices()", "List the phone's English voices with names a person can read, such as “Indian 2”."]], ["A13", "A15"])
F("f-assistant", "app/src/assistant.ts", "File: assistant.ts", "phone", "It holds the conversation. Talk and the lock screen share it, so what I say on the lock screen is also in the chat.",
  "It reads blocks before and after a message, to see what moved. The messages themselves are on the server, in the table messages.", "api.ts sends the message, voice.ts speaks the answer, sync.ts brings the new plan.", "No, but it uses POST /v1/chat and GET /v1/chat.",
  [["ask()", "Sends one message and follows the answer until its end."], ["useLines()", "The lines of the chat, live."], ["loadLines()", "Fetches the old messages when I open Talk."], ["moves()", "Compares two plans and lists what moved."], ["WORKING", "What to show while a tool runs, such as “Looking in my memory”."]], ["A16"])
F("f-talk", "app/src/app/(tabs)/talk.tsx", "File: talk.tsx", "phone", "It is the chat window. I can type, or tap the microphone and speak.",
  "None directly.", "assistant.ts for the conversation, ears.ts for the microphone, wake.ts to share the microphone.", "No.",
  [["TalkScreen()", "The list of messages, the quick buttons and the text field."], ["Bubble()", "One message. If it couldn't be sent, a tap sends it again."], ["send()", "Sends what I typed. The answer is only written, not spoken."], ["listen()", "Asks “Okay DayPilot” to let go of the microphone, then listens. This answer is also spoken."],
   ["quick", "The buttons that fit now: Yes and No after a question, Undo after a change, otherwise ideas."]], [])
F("f-wake", "WakeService.kt", "Files: WakeService.kt and wake.ts", "phone", "WakeService.kt listens for “Okay DayPilot” on Android, also when the phone is locked. wake.ts is the TypeScript end of the bridge.",
  "None. It stores no sound at all.", "settings.tsx switches it on. It opens wake.tsx. The model's files are in the folder assets/wake.", "No.",
  [["onStartCommand()", "Starts the service and shows the small sign that Android demands while an app listens."], ["update()", "Decides if it should listen now."], ["heard()", "The phrase was heard: free the microphone and open the app."], ["makeRoom(), talkIsOver()", "Give the microphone to the assistant, and take it back."],
   ["showAssistant()", "Lights the screen and opens DayPilot over the lock screen."], ["Ears.listen()", "Reads the microphone and asks the model, again and again."], ["applyWake()", "wake.ts: starts or stops the service, as Settings says."], ["pauseWake(), listenAgain()", "wake.ts: borrow the microphone, and give it back."]], ["A17", "A18"])
F("f-wake-screen", "app/src/app/wake.tsx", "File: wake.tsx", "phone", "It is the screen that opens after “Okay DayPilot”, also over the lock screen. I can have a whole conversation without touching the phone.",
  "None directly.", "ears.ts, assistant.ts and wake.ts.", "No.",
  [["WakeScreen()", "Draws the time, my words, the answer and what moved."], ["phase", "Where we are: listening, thinking, answered, or waiting for one more sentence."], ["talk()", "Sends my sentence, shows and speaks the answer, then listens again."], ["close()", "Closes the screen and goes back to the lock screen."]], ["A19"])
F("f-glass", "app/src/Glass.tsx", "Files: Glass.tsx and look.ts", "phone", "Glass.tsx draws the photo and bends it behind each card. look.ts decides the colours, the photo, and light or dark.",
  "None.", "Every screen uses them. The numbers come from frontend-controls.json.", "No.",
  [["BEND", "The small program for the graphics chip."], ["Scene()", "A whole screen: the photo, and the glass on top."], ["Glass()", "One piece of glass. It tells Scene where it is."], ["blurOnce()", "Blurs the photo once and keeps the result, because blurring costs the most time."], ["BentPhoto()", "Draws one bent piece, and follows it while I scroll."],
   ["SolidGlass()", "The bar at the bottom, which covers what scrolls beneath it."], ["useLook()", "Light or dark, which colours and which photo."], ["halo()", "A soft shadow that keeps text readable on a photo."]], ["A20"])
F("f-parts", "app/src/parts.tsx", "Files: parts.tsx and frontend-controls.json", "phone", "parts.tsx holds the pieces that every screen is built from. frontend-controls.json holds all the numbers and colours of the look, so I can change them without touching code.",
  "None.", "All screens use the parts. look.ts and Glass.tsx read the JSON file.", "No.",
  [["Card(), Fold()", "A glass card, and a card that opens when I tap it."], ["PlayRow()", "One sound or voice: a circle to choose it and a button to hear it."], ["Choices(), Toggle()", "A row of buttons of which one is chosen, and a switch."], ["toast()", "A short message that disappears by itself."],
   ["liquidGlass", "JSON: how strongly the glass bends, and how strong the rainbow is."], ["dark, light", "JSON: the colours and the photo of each mode."], ["shape, speeds", "JSON: round corners, sizes, and the speeds of the voice."]], [])
F("f-layout", "app/src/app/_layout.tsx", "File: _layout.tsx, where the app starts", "phone", "It runs first. It loads the fonts, starts a sync, and opens the alarm screen if an alarm opened the app.",
  "None directly.", "background.ts, sync.ts, alarms.ts and wake.ts.", "No.",
  [["App()", "The frame around all screens."], ["wakeUp()", "Each time the app comes to the front: sync, and check if an alarm or “Okay DayPilot” opened it."], ["openFrom()", "Older iPhones: opens the alarm screen when I tap the ring."]], [])
