from kinds import *

chapter(10, "ch-phone", "The phone app, file by file", "How the app keeps its own copy, sets the alarms, speaks, listens and draws its glass. Ideas first, then functions, then code.")

slide("ts-basics", "TypeScript for someone who knows Python", '<div class="cols">' + table([("In Python", 620, "mono"), ("In TypeScript", 640, "mono"), ("What it means", 468, "")], [
    ['title = "LeetCode"', "const title = 'LeetCode';", "A name for a value. const: it stays the same"],
    ['block = {"start": "09:00"}', "const block = { start: '09:00' };", "An object. Here block.start works"],
    ["def end(b: Block) -> str:", "function end(b: Block): string {", "A function. Braces instead of indents"],
    ["lambda b: b.title", "b => b.title", "A small function without a name"],
    ["[b.title for b in blocks]", "blocks.map(b => b.title)", "Do the same with every item"],
    ["[b for b in blocks if b.notes]", "blocks.filter(b => b.notes)", "Keep only some items"],
    ['f"It is {time}"', "`It is ${time}`", "Fill a value into a text"],
    ["str | None", "string | null", "Text or nothing"],
    ["await save()", "await save();", "Exactly the same idea"]], 1728) + "</div>",
    "Files that end in .tsx may also contain pieces of the screen, which look like HTML.")

file_slide("f-layout")
file_slide("f-database")
params("p-sqlite", "The library: expo-sqlite, a database inside the app", "**What it is:** SQLite, a small database in one file. It is built into every phone. Here we write SQL ourselves, because there are only three small tables.",
       "const db = SQLite.openDatabaseSync('daygoof.db', { enableChangeListener: true });\nconst blocks = await db.getAllAsync<Block>(\n  'select * from blocks where day = ? order by start', day);",
       [["openDatabaseSync(name, options)", "Opens the file, or creates it the first time.", "A file name. enableChangeListener tells us about each change."],
        ["getAllAsync<Type>(sql, ...values)", "Asks a question and gives back all rows.", "SQL with a ? for each value, then the values in the same order."],
        ["getFirstAsync", "The same, but only the first row, or null.", "As above."],
        ["runAsync(sql, ...values)", "Changes something and gives back no rows.", "As above."],
        ["withExclusiveTransactionAsync(fn)", "All or nothing, as on the server.", "A function that receives tx. Use tx inside it, not db."],
        ["pragma journal_mode = wal", "Lets the screens read while a sync writes. Without it, SQLite says “database is locked”.", "A fixed line, run once when the app starts."]])
code_slide("A1")

file_slide("f-api")
params("p-fetch", "The function: fetch(), which sends a request", "**What it is:** the way to talk to a server that every JavaScript program has. It gives back a promise, because the answer takes time.",
       "const reply = await fetch(url + path, {\n  headers: { Authorization: `Bearer ${key}` },\n  signal: AbortSignal.timeout(20_000),\n});",
       [["url", "The address of the endpoint.", "A text. The first part comes from Settings."],
        ["method", "What to do. Without it, fetch uses GET.", "'GET' or 'POST'."],
        ["headers", "Extra facts: my key, and the version I already have.", "Names with values."],
        ["body", "The data to send with POST.", "A text. JSON.stringify(...) makes it from a list."],
        ["signal", "Gives up after a time. Without it, a bad connection could hang for minutes.", "AbortSignal.timeout with milliseconds. Ours is 20 seconds."],
        ["cache: 'no-store'", "Don’t let the phone answer from its own memory. We compare versions ourselves.", "A fixed word."]],
       foot="The other side of this request: [[e-get-sync|GET /v1/sync]].")
code_slide("A2")

file_slide("f-sync")
slide("sync-order", "Idea: send first, then fetch", dia({
    "a": (0, 60, 380, 130, "**1. Send**\nthe presses in the outbox", "blue"), "b": (520, 60, 380, 130, "**2. Fetch**\nthe newest plan", "teal"), "c": (1040, 60, 380, 130, "**3. Reset**\nthe alarms", "coral")},
    [("a", "r", "b", "l", ""), ("b", "r", "c", "l", "")],
    [(0, 270, 820, "**Why this order?** Suppose I finished LeetCode without internet. If the phone fetched first, the server would still say “LeetCode is open”, and that would replace my tick."),
     (908, 270, 820, "**Sending first** teaches the server what I did. The plan that comes back then already includes it."),
     (0, 500, 820, "**The server owns the plan, the phone owns my presses.** Each fact has exactly one owner. When two copies disagree, the owner is right. This is called having a **single source of truth**."),
     (908, 500, 820, "**If step 1 fails**, the whole sync stops there and is tried again later. Nothing is lost, because the presses are still in the outbox."),
     (0, 750, 1728, "**Two syncs at the same moment** could undo each other’s work: I open the app while the background job is running. So the second one joins the first and waits for the same promise.")]),
    "Most sync bugs come from not deciding who owns which fact.")
code_slide("A3")

file_slide("f-background")
params("p-background", "The function: registerTaskAsync()", "**The library:** expo-background-task. It asks the phone to run a job now and then, even if the app is closed.",
       "TaskManager.defineTask('sync', async () => { ... });\nawait BackgroundTask.registerTaskAsync('sync', { minimumInterval: 15 });",
       [["defineTask(name, fn)", "Connects a name with a function. It must be at the top of a file, because the phone may start only this part, without any screen.", "A name, and an async function."],
        ["registerTaskAsync(name, options)", "Asks the phone to run it.", "The same name."],
        ["minimumInterval", "Not more often than this. The phone decides the real moment.", "Minutes. 15 is the smallest."],
        ["Success / Failed", "What our function answers. After Failed the phone may try again.", "One of the two."]],
       "**On iPhone it runs rarely**, often only at night. So a plan that I change during the day arrives when I open the app. A push message could solve that later.")
code_slide("A4")

file_slide("f-alarms")
code_slide("A5")

file_slide("f-clock")
params("p-alarm", "Android: setAlarmClock()", "**What it does:** sets one alarm that rings at the exact moment, even in deep sleep. It also shows the small alarm icon at the top of the screen.",
       "alarms.setAlarmClock(AlarmClockInfo(alarm.ringAt(), openApp), ring(alarm))",
       [["ringAt()", "The moment to ring.", "Milliseconds since 1 January 1970. We make it from 09:00 and the phone’s time zone."],
        ["openApp", "What opens when I tap the alarm icon.", "A PendingIntent."],
        ["ring(alarm)", "What Android does at that moment: wake AlarmReceiver.", "A PendingIntent."],
        ["PendingIntent", "A message in a sealed envelope. Android may open it later, in our name.", "Made with getBroadcast (wake a receiver) or getActivity (open a screen)."],
        ["FLAG_IMMUTABLE", "Nobody may change what is in the envelope.", "A constant."]])
code_slide("A6")
file_slide("f-service")
params("p-player", "Android: MediaPlayer, which makes it a ring", "**What it does:** plays a sound file. Three settings turn a simple sound into an alarm.",
       "player.setAudioAttributes(alarmSound)  // USAGE_ALARM\nplayer.setWakeMode(this, PowerManager.PARTIAL_WAKE_LOCK)\nplayer.isLooping = true",
       [["setAudioAttributes(...)", "Says what kind of sound it is. USAGE_ALARM means: use the alarm volume, and ignore silent mode for calls.", "An AudioAttributes object."],
        ["setWakeMode(...)", "Keeps the processor awake while it plays, although the screen is black.", "The context and the kind of lock."],
        ["isLooping", "Starts again at the end, until someone stops it.", "true or false."],
        ["setVolume(left, right)", "0.15 while the voice speaks, 1 afterwards.", "Two numbers from 0 to 1."],
        ["TextToSpeech.speak(...)", "The voice. It is Android’s own and works offline.", "The text, and what to do if it is already speaking."]])
code_slide("A7")
file_slide("f-swift")
params("p-alarmkit", "iPhone: AlarmManager.schedule()", "**The library:** AlarmKit, new in iOS 26. The iPhone rings by itself, like its Clock app. Our app doesn’t need to run.",
       "try await AlarmManager.shared.schedule(id: id, configuration: .init(\n  schedule: .fixed(date), attributes: look,\n  stopIntent: OpenAlarm(...), secondaryIntent: OpenAlarm(...), sound: .default))",
       [["id", "The name of the alarm, so we can cancel it later.", "A UUID, which is a random id."],
        ["schedule", "When to ring.", ".fixed(date): one exact moment."],
        ["attributes", "What to show: the title, the buttons and a colour.", "An AlarmAttributes object."],
        ["stopIntent, secondaryIntent", "What the two buttons do. Apple allows at most two buttons, so Done, Snooze and Skip are inside the app.", "An intent. Ours opens DayGoof."],
        ["sound", "Which sound to ring with.", ".default is Apple’s alarm sound. .named(...) is one of our own files."]],
       "**Permission:** the first time, the iPhone asks me if DayGoof may set alarms. Without a yes, nothing rings.")
code_slide("A8")
code_slide("A9")

file_slide("f-alarm-screen")
params("p-speech", "The function: Speech.speak()", "**The library:** expo-speech. It uses the voices that are already on the phone. No internet and no AI key are needed.",
       "Speech.speak(\"It's 09:00. LeetCode. Until 10:30.\", { voice: best.identifier, rate: 1 });",
       [["text", "The sentence to say.", "A text. sentenceFor() builds it."],
        ["voice", "Which voice.", "The name of a voice from getAvailableVoicesAsync()."],
        ["rate", "How fast. I can change it in Settings.", "A number. 1 is normal, 0.5 is half speed."],
        ["quality (of a voice)", "How natural it sounds. We put “Enhanced” voices first.", "“Default” or “Enhanced”. You can download better voices in the phone’s settings."]])
code_slide("A10")

slide("state", "Idea: the screen is a picture of the data", dia({
    "d": (0, 60, 400, 120, "**The data changes**\nLeetCode: done", "orange"), "f": (620, 60, 420, 120, "**TodayScreen()**\nruns again", "teal"), "s": (1300, 60, 428, 120, "**The new screen**\nwith a tick", "blue"),
    "t": (620, 300, 420, 100, "**I press a button**", "yellow")},
    [("d", "r", "f", "l", "useBlocks"), ("f", "r", "s", "l", "draws"), ("s", "b", "t", "r", "", {"route": "vh"}), ("t", "l", "d", "b", "", {"route": "hv"})],
    [(0, 480, 820, "**The old way:** find the right line on the screen, change its colour, add a tick, update the counter. Forget one, and the screen is wrong."),
     (908, 480, 820, "**The React way:** write one function that draws the screen from the data. When the data changes, it runs again. Screen = function(data)."),
     (0, 680, 820, "**State** is data that can change and is shown on the screen. When state changes, React runs the function again and redraws only what is different."),
     (908, 680, 820, "**Data flows one way:** the data goes down to the screen, and my presses go up to the data. That makes mistakes easy to find.")]),
    "A function that draws a piece of the screen is called a component.")
params("p-react", "The functions: useState() and useEffect()", "**React’s hooks.** They give a component a memory, and let it do things besides drawing. Their names start with use.",
       "const [now, setNow] = useState(new Date());\nuseEffect(() => {\n  const timer = setInterval(() => setNow(new Date()), 10_000);\n  return () => clearInterval(timer);\n}, []);",
       [["useState(first)", "Keeps a value between two drawings. You get the value and a function that changes it.", "The first value."],
        ["setNow(value)", "Changes the value **and redraws**. Changing the variable directly would redraw nothing.", "The new value."],
        ["useEffect(fn, list)", "Runs something after drawing: start a timer, listen to the database.", "A function and a list."],
        ["the list", "When to run it again. Empty: only once, at the start. [day]: each time day changes.", "The values that the function depends on."],
        ["the returned function", "Tidies up when the screen closes. Without it, old timers would run forever.", "A function, or nothing."]],
       "This timer only moves the green “now” frame while I look at the screen. It has nothing to do with the alarm.")
file_slide("f-today")
code_slide("A11")
slide("timer", "Idea: a timer that corrects itself", dia({
    "a": (0, 60, 480, 130, "**The end of the task**\n10:00:00", "orange"), "b": (624, 60, 480, 130, "**The time now**\n09:35:55", "blue"), "c": (1248, 60, 480, 130, "**What I see**\n24:05", "green")},
    [("a", "r", "b", "l", "minus"), ("b", "r", "c", "l", "is")],
    [(0, 270, 820, "**The sum, in seconds since midnight:** 10 × 3600 = 36,000. And 9 × 3600 + 35 × 60 + 55 = 34,555. The difference is 1445 seconds, which is 24 minutes and 5 seconds."),
     (908, 270, 820, "**The tempting way** is to start at 25:00 and take away 1 each second. But JavaScript stops while the app is closed, and each tick can come a little late. Then the timer is wrong."),
     (0, 500, 820, "**Our way:** each second we ask the phone’s clock again and do the whole sum. If the app slept for ten minutes, the next tick is right again."),
     (908, 500, 820, "**If the plan moves,** the end of the task changes in the database. The screen gets the new tasks, so the timer follows without any extra code."),
     (0, 710, 1728, "**The timer never rings.** It is only a picture. The alarm is kept by the phone itself, as the next slide shows.")]),
    "Calculate from the source each time, and don’t count along. Then a mistake can’t grow.")
slide("d-timer", "The timer and the alarm are two clocks", picture("timer", 96, 130, 1728, 880, "The plan in the database feeds the timer on the screen and, separately, the alarm clock of the phone"),
      "Top: only while I look. Bottom: always, also with the app closed.", "More about the lower part: [[handover|who keeps the time while the app is closed]].")
code_slide("A21")
file_slide("f-tabs")
code_slide("A12")

# ---------------------------------------------------------------- talking
slide("voice-path", "Idea: from my voice to an answer I can hear", dia({
    "a": (0, 60, 300, 130, "**I speak**\n“I’m late, move everything”", "gray"), "b": (357, 60, 300, 130, "**ears.ts**\nmakes a text", "blue"), "c": (714, 60, 300, 130, "**My server**\nand the AI", "yellow"),
    "d": (1071, 60, 300, 130, "**assistant.ts**\ncollects the pieces", "teal"), "e": (1428, 60, 300, 130, "**voice.ts**\nspeaks", "green")},
    [("a", "r", "b", "l", ""), ("b", "r", "c", "l", ""), ("c", "r", "d", "l", ""), ("d", "r", "e", "l", "")],
    [(0, 270, 820, "**The AI only sees text.** The phone turns my voice into text, and the answer back into a voice. Both are built into every phone, so they cost nothing."),
     (908, 270, 820, "**The other way** would be an AI that listens and speaks by itself. It sounds more natural, but it needs a paid key and sends the sound of my room to a company."),
     (0, 500, 820, "**Where the time goes:** the phone waits for me to finish, then the AI thinks, then the voice starts. The AI is by far the slowest part."),
     (908, 500, 820, "**So we never wait for the whole answer.** The first sentence is spoken while the AI still writes the second."),
     (0, 700, 1728, "**Typing uses the same path**, only without the first and the last box. So there is one conversation, whether I type, tap the microphone, or say “Okay DayGoof”.")]),
    "The phone does the cheap work at both ends, and the AI does only what needs an AI.")
file_slide("f-voice")
params("p-ears", "The function: Ears.start(), which turns speech into text", "**The library:** expo-speech-recognition. It uses the speech recognition of the phone itself: Google’s on Android, Apple’s on iPhone.",
       "Ears.start({ lang: 'en-IN', interimResults: true, continuous: false });\nuseSpeechRecognitionEvent('result', e => setHeard(e.results[0].transcript));",
       [["lang", "Which language and accent to expect. The right accent gives fewer mistakes.", "A code. We take it from the phone’s settings, such as en-IN."],
        ["interimResults", "Sends guesses while I am still speaking, so I see my words at once.", "true or false."],
        ["continuous", "Goes on after a pause. We say no: a short silence means that I have finished.", "true or false."],
        ["'result' event", "Arrives with each new guess. The last one is the best.", "A function that receives e.results."],
        ["'end' event", "Arrives once, when the phone has stopped listening.", "A function."],
        ["'error' event", "Nothing was heard, there is no internet, or the microphone isn’t allowed.", "A function that receives e.error."]],
       "**Good to know:** many phones send the sound to Google or Apple to understand it, so this step may need internet.")
code_slide("A13")

slide("read-pieces", "Idea: the pieces are cut in the wrong places", dia({
    "a": (0, 60, 820, 80, '`data: {"type":"text","text":"Do`', "blue"), "b": (0, 160, 820, 80, '`ne."}` (empty line) `data: {"ty`', "blue"), "c": (0, 260, 820, 80, '`pe":"done", ...}` (empty line)', "blue"),
    "k": (1008, 60, 720, 80, "**Keep it:** no empty line yet", "yellow"), "l": (1008, 160, 720, 80, "**One event is complete.** Keep the rest", "green"), "m": (1008, 260, 720, 80, "**The next event is complete**", "green")},
    [("a", "r", "k", "l", ""), ("b", "r", "l", "l", ""), ("c", "r", "m", "l", "")],
    [(0, 10, 820, "What arrives from the network"), (1008, 10, 720, "What we do with it"),
     (0, 400, 820, "**The network knows nothing about our events.** It cuts the text wherever it likes, sometimes in the middle of a word. One piece can also hold several events."),
     (908, 400, 820, "**So we keep a small store of leftovers**, called a buffer. Each new piece is added to it. Complete events are taken out, and the unfinished rest waits."),
     (0, 630, 820, "**Why this matters:** without the buffer it works on my desk and fails now and then on a train. Such mistakes are very hard to find later."),
     (908, 630, 820, "**A test plays the network:** it cuts an event into two pieces on purpose, and checks that it is read exactly once.")]),
    "This is true for every stream, not only for a chat.", "The other side of this stream: [[sse|the server sends the events]].")
params("p-reader", "The functions: getReader() and TextDecoder", "**What they are:** parts of JavaScript itself. A reader takes bytes out of a stream, and a decoder turns the bytes into letters.",
       "const reader = reply.body.getReader();\nconst decoder = new TextDecoder();\nconst { done, value } = await reader.read();\nconst text = decoder.decode(value, { stream: true });",
       [["fetch from expo/fetch", "Hands over the reply bit by bit. React Native’s own fetch waits for the end.", "The same inputs as the normal fetch()."],
        ["reply.body", "The stream. It is filled while we read it.", "Nothing."],
        ["reader.read()", "Waits for the next piece.", "Nothing. It gives back done and value."],
        ["done", "Whether the stream has ended.", "true or false."],
        ["value", "The piece itself, as bytes.", "A list of numbers from 0 to 255."],
        ["{ stream: true }", "More will come. A letter such as “é” has two bytes, and a piece can end between them.", "true or false."]])
code_slide("A14")

slide("speak-early", "Idea: speak while the answer is still being written", dia({
    "w1": (260, 60, 420, 80, "“Done. LeetCode moves”", "blue"), "w2": (700, 60, 460, 80, "“ to 14:30. Gym”", "blue"), "w3": (1180, 60, 548, 80, "“ starts at 18:00.”", "blue"),
    "v1": (420, 200, 220, 80, "“Done.”", "green"), "v2": (900, 200, 460, 80, "“LeetCode moves to 14:30.”", "green"), "v3": (1400, 200, 328, 80, "“Gym starts at 18:00.”", "green")},
    [], [(0, 78, 240, "**The AI writes**"), (0, 218, 380, "**The phone speaks**"),
         (0, 350, 820, "**Why not word by word?** A voice needs the whole sentence to put the stress in the right place. Single words sound like a robot from the seventies."),
         (908, 350, 820, "**Why not wait for the end?** Then I would hear nothing for several seconds, although the first sentence was ready long ago."),
         (0, 550, 820, "**So we cut at the end of each sentence.** That is after a full stop, a question mark or an exclamation mark, if a space follows. So “14.30” isn’t cut."),
         (908, 550, 820, "**Sentences wait in a line.** The phone’s voice speaks one after the other, and tells us each time one is finished."),
         (0, 750, 1728, "**When the last sentence has been spoken**, the phone can listen to me again. If it listened earlier, it would hear its own voice.")]),
    "This is the cheapest way to make the assistant feel fast: no better model, only a better order of work.")
code_slide("A15")
file_slide("f-assistant")
code_slide("A16")
file_slide("f-talk")

# ---------------------------------------------------------------- okay daygoof
slide("wake-word", "Idea: a small ear that is always awake", dia({
    "s": (0, 60, 820, 150, "**The small model**\n5 MB, on the phone. It knows one phrase.\nIt runs all the time", "green"), "b": (908, 60, 820, 150, "**The big AI**\non the internet. It understands everything.\nIt runs only when I need it", "yellow")},
    [("s", "r", "b", "l", "")],
    [(0, 280, 820, "**Why two?** The big AI could listen all day. But then all the sounds of my room would go to the internet, the battery would be empty by noon, and it would cost a fortune."),
     (908, 280, 820, "**“Okay Google” works the same way.** A tiny model waits for one phrase. Only then does the large system wake up. The phrase is called a **wake word**."),
     (0, 510, 820, "**It can be wrong in two ways.** It can miss me, or it can wake up when nobody called. If we make it more sensitive, it misses less but wakes up more often by mistake."),
     (908, 510, 820, "**How good is ours?** I tested it with 60 computer voices. It heard 110 of 120 calls in a quiet room, but only 68 of 120 with noise. It woke up by mistake 8 times in 180 tries, 7 of them for “Okay, they goofed it up”."),
     (0, 740, 1728, "**Not tested yet:** your own voice and a real microphone. **On iPhone** Apple doesn’t let apps listen all the time, so there I open Talk by hand.")]),
    "Use the cheapest thing that can do the job, and wake the expensive one only when it is needed. That is a rule of good AI system design.")
slide("d-okay-daygoof", "“Okay DayGoof” on one page", picture("okay-daygoof", 96, 130, 1728, 880, "The small model listens on the phone. After the two words the screen opens, listens, asks the server and speaks the answer"),
      "Top: always running, only on the phone. Bottom: the conversation.", "Click a tag to see its code.")
slide("one-mic", "Idea: one microphone, shared by two", dia({
    "a": (0, 60, 420, 130, "**The small model**\nhas the microphone", "green"), "b": (654, 60, 420, 130, "**Nobody**\nhas it, for a moment", "gray"), "c": (1308, 60, 420, 130, "**The assistant**\nhas the microphone", "blue")},
    [("a", "r", "b", "l", "let go"), ("b", "r", "c", "l", "take it")],
    [(0, 270, 820, "**Two parts of the app need it:** the small model, and the speech recognition that understands my sentence. Android gives it to only one of them at a time."),
     (908, 270, 820, "**So they take turns.** The model stops, waits until the microphone is really free, and only then opens the screen. The screen waits another quarter of a second."),
     (0, 480, 820, "**And back again:** when the conversation is over, the screen says so, and the model starts to listen again."),
     (908, 480, 820, "**What if the app crashes in between?** Then nobody would give the microphone back, and “Okay DayGoof” would be dead without a word."),
     (0, 670, 1728, "**So there is a time limit.** If nobody has given it back after 90 seconds, the model takes it. Borrowing something only for a limited time is called a **lease**, and large systems use it everywhere.")]),
    "Whoever borrows something in a system may crash before giving it back. So plan for that.")
file_slide("f-wake")
params("p-kws", "The library: sherpa-onnx, which finds a phrase in sound", "**What it is:** a free library that runs small speech models on a phone. Its KeywordSpotter looks for a few phrases only.",
       "val model = KeywordSpotter(context.assets, KeywordSpotterConfig(\n  featConfig, modelConfig, keywordsFile = \"wake/keywords.txt\",\n  keywordsScore = 3.5f, keywordsThreshold = 0.05f))",
       [["featConfig", "What the sound looks like: 16,000 numbers a second, seen as 80 tones from low to high.", "sampleRate and featureDim."],
        ["modelConfig", "The model’s three files, and its list of sounds.", "File names. numThreads = 1 saves battery."],
        ["keywordsFile", "The phrases to look for, written as pieces of words. Ours also has spellings that the model often hears instead.", "A text file with one phrase per line."],
        ["keywordsScore", "A bonus for sounds that fit our phrase. Higher: it wakes up more easily.", "A number. Ours is 3.5."],
        ["keywordsThreshold", "How sure it must be. Lower: it wakes up more easily, also by mistake.", "0 to 1. Ours is 0.05."]],
       "Both numbers come from the test with 60 voices, not from a guess.")
code_slide("A17")
code_slide("A18")
file_slide("f-wake-screen")
code_slide("A19")
slide("wake-screens", "What I see on the locked phone", photo("wake-screens", 96, 140, 1728, 800, "The ringing alarm, and the assistant while it listens, thinks and answers"),
      "The answer in the picture is made up. Your own voice on a real phone is still to be tested.", "The real app code, drawn in a browser with a made-up answer.")

# ---------------------------------------------------------------- the look
slide("look", "How the app looks", cards([
    ("Liquid glass", "A photo fills the screen. The cards are pieces of glass, and the photo bends at their edges. It is the look of your Gymodoros website.", "teal"),
    ("Chroma", "Red, green and blue bend by different amounts. That gives the rainbow at the edges, like in a real prism.", "orange"),
    ("Light and dark", "Each has its own photo and colours. The app follows the phone, or I choose. Alarms are always dark, because they often ring at night.", "blue"),
    ("Settings without searching", "Cards open and close. All sounds and voices are in one list, each with a play button. I can listen, compare and go back.", "green"),
    ("One place for all numbers", "Every colour, size and strength is in frontend-controls.json. Change a number there and build the app again.", "yellow"),
    ("Readable on every photo", "Text has a soft shadow, the photo has a thin veil, and each colour comes with a word. So “Done” is also clear without seeing green.", "coral")]),
    "Four tabs: Today, Talk, History and Settings. Every action is one tap away from a tab.")
slide("look-screens", "The four tabs", photo("app-screens", 96, 140, 1728, 800, "Today, Talk, History and Settings of the app"),
      "The tasks are made up. On a real phone small things may look different.", "The real app code, drawn in a browser with made-up tasks.")
slide("chroma", "Idea: how glass bends light, and why there is a rainbow", dia({
    "w": (0, 60, 300, 120, "**White light**\n= red + green + blue", "gray"), "g": (440, 60, 300, 120, "**The edge of the glass**\nbends it", "teal"),
    "r": (1000, 0, 728, 70, "**Red** looks up to 54 points aside", "coral"), "gr": (1000, 85, 728, 70, "**Green** looks up to 40 points aside", "green"), "bl": (1000, 170, 728, 70, "**Blue** looks up to 26 points aside", "blue")},
    [("w", "r", "g", "l", ""), ("g", "r:0.3", "r", "l", "", {"route": "elbow", "color": "coral"}), ("g", "r", "gr", "l", "", {"color": "green"}), ("g", "r:0.7", "bl", "l", "", {"route": "elbow", "color": "blue"})],
    [(0, 310, 820, "**In real glass** light changes its direction where the glass is curved, which is at the edges. Each colour bends a little differently, so they separate."),
     (908, 310, 820, "**On the screen** we do the same with sums. For each dot of a card we ask: which place of the photo would I see here, if this were glass?"),
     (0, 510, 820, "**We ask three times,** once for each colour, and look at three slightly different places. In the middle of the card all three are the same, so the photo stays clear there."),
     (908, 510, 820, "**A shader** is a small program that runs on the graphics chip. The chip runs it for thousands of dots at the same time. The normal processor would need far too long."),
     (0, 710, 820, "**Why not like the website?** It uses an SVG filter of the browser. An app has no browser, so the sums are the same but written again for the chip."),
     (908, 710, 820, "**What is slow?** Blurring. So each photo is blurred once and kept, and while I scroll only the quick bending is done again.")]),
    "Do the expensive part once and keep the result. This is the same idea as a cache on a server.")
slide("d-glass", "The glass on one page", picture("glass", 96, 130, 1728, 880, "The photo is blurred once and kept. For each dot of a card, red, green and blue look at different places of it"),
      "Top: once. Bottom: again and again, on the graphics chip.", "Click the tag to see the code.")
params("p-shader", "The function: Skia.RuntimeEffect.Make()", "**The library:** React Native Skia. Skia is the drawing engine that Chrome and Android use too.",
       "const BEND = Skia.RuntimeEffect.Make(`half4 main(float2 at) { ... }`);\n<Shader source={BEND} uniforms={{ box, round_, scale, chroma, soften }}>\n  <ImageShader image={photo} tx=\"clamp\" ty=\"clamp\" />\n</Shader>",
       [["the text in Make(...)", "The program. main() gets the place of one dot and gives back its colour.", "Code in Skia’s own small language, which looks like C."],
        ["uniforms", "Numbers that are the same for all dots. They can change with each picture, for example while I scroll.", "An object with the names from the program."],
        ["scale", "How strongly the edges bend.", "-60 is gentle, -180 is dramatic. Our cards use -108."],
        ["chroma", "How far the three colours drift apart. 0 means no rainbow.", "Our cards use 28."],
        ["soften", "How wide the bent edge is. In the JSON file it is called mapBlur.", "Our cards use 13."],
        ["tx, ty", "What to show beyond the edge of the photo.", "“clamp” repeats the last dot."]],
       foot="You can change these numbers in `app/frontend-controls.json`.")
file_slide("f-glass")
code_slide("A20")
file_slide("f-parts")

slide("onboarding", "Idea: the first minutes decide", cards([
    ("Onboarding", "The first minutes with an app. Many people delete an app on the first day, because it asks for much before it gives anything.", "gray"),
    ("Show the use early", "Duolingo starts with a small lesson, and asks for an account later. DayGoof lets me hear a real ring, and has a sample day, before I sign in.", "green"),
    ("One thing per screen", "One question, one picture, one big button. A bar at the top shows how much is left.", "yellow"),
    ("Ask when it makes sense", "Android advises to ask for a permission at the moment it is needed, and to say why. So the reason comes first, then the phone’s own question.", "blue"),
    ("Never a dead end", "Every step has “Not now” or “Later”. What I left out waits on Today as a red card.", "coral"),
    ("Don’t explain everything", "Studies show that people skip long tutorials. So the welcome is short, and help appears where I need it.", "teal")]),
    "A good welcome is a part of the design, not decoration.", "Sources: Android’s guide to permissions, and the Nielsen Norman Group on onboarding.")
slide("welcome-screens", "The welcome of DayGoof", photo("welcome-screens", 96, 140, 1728, 800, "Six pages of the welcome: hello, sound, permission, test ring, signing in, ready"),
      "Hello, sound, permission, test ring, signing in, ready.", "The real app code, drawn in a browser.")
file_slide("f-welcome")
code_slide("A23")
file_slide("f-guides")
params("p-gif", "The tool: ffmpeg, which makes the GIFs", "**What it is:** a program that turns pictures into films and back. make.js takes 10 pictures a second in a browser, and ffmpeg joins them into one GIF.",
       "ffmpeg -framerate 10 -i %04d.png\n  -vf \"split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=none\"\n  -loop 2 neon.gif",
       [["-framerate 10", "How many pictures one second has. More looks smoother but makes the file bigger.", "A number. Films use 24."],
        ["-i %04d.png", "The pictures: 0000.png, 0001.png, and so on.", "A pattern. %04d means four digits."],
        ["palettegen", "A GIF can show only 256 colours. This finds the best ones for our pictures.", "max_colors: we use 128, for smaller files."],
        ["paletteuse", "Draws the film with these colours.", "dither=none: no dots between colours. Our flat drawings stay clean and small."],
        ["-loop 2", "Plays it two more times and then stops, so nothing moves while I read.", "0 would mean: forever."]],
       "**All 16 GIFs together are less than 1 MB.** They are drawings, not screenshots, so they show only what matters.")
slide("deep-link", "Idea: a link that opens an app (for my own server)", dia({
    "q": (0, 40, 400, 120, "**The QR code**\nholds a web address", "yellow"), "w": (660, 40, 400, 120, "**The page /connect**\nin the phone’s browser", "teal"), "a": (1328, 40, 400, 120, "**DayGoof**\nasks: connect?", "blue")},
    [("q", "r", "w", "l", "camera"), ("w", "r", "a", "l", "button")],
    [(0, 230, 820, "**The problem:** a key has 43 random letters. Nobody wants to type that on a phone."),
     (908, 230, 820, "**A deep link** is a link that opens an app instead of a page. Ours starts with **daygoof://**. The app tells the phone that these links belong to it."),
     (0, 420, 820, "**Why the page in between?** A camera opens web addresses, but not every camera opens daygoof:// links. The page also helps if the app isn’t installed yet."),
     (908, 420, 820, "**The key stands behind a #.** Browsers never send that part to a server. So the key isn’t in any log on the way."),
     (0, 610, 820, "**On Android the link names our app exactly.** Otherwise another app could say “daygoof:// belongs to me” and catch the key."),
     (908, 610, 820, "**The app asks before it connects.** Any web page could contain such a link. Without the question, a bad page could swap my server for its own."),
     (0, 800, 1728, "**The general rule:** a link is a message from a stranger. An app may read it, but a person decides.")]),
    "Payment and sign-in links work the same way.")
slide("d-connect", "Connecting the phone on one page", picture("connect-phone", 96, 130, 1728, 880, "From the key on my PC over the QR code to the connected phone"),
      "The key goes from screen to camera, and never through a log.", "Click a tag to see the code.")
code_slide("S25")
file_slide("f-connect")
code_slide("A22")
