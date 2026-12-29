from kinds import *

chapter(9, "ch-phone", "The phone app, file by file", "How the app keeps its own copy, sets the alarms, speaks, and remembers what I pressed. Ideas first, then functions, then code.")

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
       "const db = SQLite.openDatabaseSync('daypilot.db', { enableChangeListener: true });\nconst blocks = await db.getAllAsync<Block>(\n  'select * from blocks where day = ? order by start', day);",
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
        ["stopIntent, secondaryIntent", "What the two buttons do. Apple allows at most two buttons, so Done, Snooze and Skip are inside the app.", "An intent. Ours opens DayPilot."],
        ["sound", "Which sound to ring with.", ".default is Apple’s alarm sound."]],
       "**Permission:** the first time, the iPhone asks me if DayPilot may set alarms. Without a yes, nothing rings.")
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
       "const [now, setNow] = useState(new Date());\nuseEffect(() => {\n  const timer = setInterval(() => setNow(new Date()), 20_000);\n  return () => clearInterval(timer);\n}, []);",
       [["useState(first)", "Keeps a value between two drawings. You get the value and a function that changes it.", "The first value."],
        ["setNow(value)", "Changes the value **and redraws**. Changing the variable directly would redraw nothing.", "The new value."],
        ["useEffect(fn, list)", "Runs something after drawing: start a timer, listen to the database.", "A function and a list."],
        ["the list", "When to run it again. Empty: only once, at the start. [day]: each time day changes.", "The values that the function depends on."],
        ["the returned function", "Tidies up when the screen closes. Without it, old timers would run forever.", "A function, or nothing."]],
       "This timer only moves the blue “now” frame while I look at the screen. It has nothing to do with the alarm.")
file_slide("f-today")
code_slide("A11")
file_slide("f-tabs")
code_slide("A12")

BTN = [("Done", "#4cb944", "#36882f", "#0c1a0a"), ("Snooze", "#ffc42e", "#d69b00", "#211900"), ("Skip", "#ff6b57", "#cf4433", "#210b08")]
slide("look", "How the app looks", "".join(
    f'<div style="position:absolute; left:{96+i*340}px; top:180px; width:300px; height:110px; box-sizing:border-box; border-radius:26px; background:{edge}"><p style="position:absolute; left:0px; top:0px; width:300px; height:98px; border-radius:26px; background:{face}; color:{ink}; font-size:40px; font-weight:700; line-height:1; text-align:center; align-content:center">{t}</p></div>' for i, (t, face, edge, ink) in enumerate(BTN))
    + dia({}, (), [(1080, 30, 648, "The darker bottom edge makes the button look thick. When I press it, the face sinks onto the edge."),
                   (0, 210, 820, "**Colours:** leaf green for Done, sun yellow for Snooze, coral for Skip, sky blue for information. No purple anywhere."),
                   (908, 210, 820, "**Fonts in the app:** Grandstander for headings and Lexend for reading. Both are round and friendly."),
                   (0, 410, 820, "**Three tabs, nothing deeper:** Today, History and Settings. Every action is one tap away from a tab."),
                   (908, 410, 820, "**Colour is never alone:** each button also has its word, so it works for people who can’t tell green from red."),
                   (0, 610, 1728, "**Today** shows the tasks, with a blue frame around the current one. **History** shows my streak and one bar per day. **Settings** holds the server address, the key, the voice and the speed, with a button that rings a test alarm.")]),
    "The style is inspired by Duolingo: thick shapes, bright flat colours and friendly round letters.")
slide("look-screens", "The four screens", photo("app-screens", 96, 140, 1728, 800, "Today, History, Settings and the alarm screen of the app"),
      "The tasks are made up. The app hasn’t run on a real phone yet, so small things may look different there.", "Drawn from the real app code in a browser, with made-up tasks.")
file_slide("f-button")
code_slide("A13")
