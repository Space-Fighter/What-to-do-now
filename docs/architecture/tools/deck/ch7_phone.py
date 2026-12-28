from kinds import *

chapter(6, "ch-phone", "The phone app, file by file", "How the app keeps its own copy, wakes up on time, speaks, and remembers what I pressed. Ideas first, then functions, then code.")

slide("coroutine", "Idea: waiting without freezing", dia({
    "a1": (0, 60, 300, 80, "draw the screen", "blue"), "a2": (320, 60, 760, 80, "frozen: waiting for the server", "coral"), "a3": (1100, 60, 300, 80, "draw the screen", "blue"),
    "b1": (0, 260, 300, 80, "draw the screen", "blue"), "b2": (320, 260, 760, 80, "still drawing, buttons work", "green"), "b3": (1100, 260, 300, 80, "show the answer", "blue"),
    "w": (320, 370, 760, 70, "a coroutine waits for the server", "gray")},
    [("w", "r", "b3", "b", "", {"route": "hv"})],
    [(0, 0, 900, "**Without coroutines**", "coral"), (0, 200, 900, "**With coroutines**", "green"),
     (0, 500, 820, "**The problem:** one thread draws the screen, 60 times a second. If it waits two seconds for the internet, the app looks dead."),
     (908, 500, 820, "**A coroutine** is a piece of work that can pause and continue later. While it is paused, the thread is free to draw."),
     (0, 700, 820, "**Three words to recognise:** `suspend` marks a function that may pause. `launch` starts a coroutine. `delay` pauses for a time."),
     (908, 700, 820, "**In TypeScript** the same idea is written async and await. If you understand one, you understand both.")]),
    "It is like putting rice on the stove and chopping vegetables meanwhile, instead of staring at the pot.")

slide("d-sequence-alarm-fires", "What happens at 09:00", picture("sequence-alarm-fires", 96, 130, 1728, 880, "Sequence diagram: the alarm fires, rings, speaks, I press Done, and the server is told"),
      "Steps 1 to 5 need no internet. The press is saved on the phone in step 5 and sent in step 6.", "Steps 1 to 5 work without internet. Click a tag to see its code.")

file_slide("PlanDatabase.kt")
params("p-room", "The library: Room, a database inside the app", "**The idea:** you write a class and Room makes a table from it. You write a question in SQL, and Room writes the function that asks it.",
       '@Entity(tableName = "blocks")\ndata class BlockEntity(@PrimaryKey val id: String, val day: String, ...)\n\n@Query("SELECT * FROM blocks WHERE day = :day ORDER BY start")\nfun watchDay(day: String): Flow<List<BlockEntity>>',
       [["@Entity(tableName)", "Turns a class into a table. Each field becomes a column.", "The name of the table, as a text."],
        ["@PrimaryKey", "Marks the field that names each row.", "It is written before the field. It takes nothing."],
        ["@Query(sql)", "Connects a function to an SQL question. Room checks the SQL when the app is built, so a typing mistake shows up early.", "An SQL text. :day is filled in from the function’s input."],
        ["Flow<...>", "A live answer: Room sends a new list each time the table changes.", "The type of the answer, here a list of blocks."]])
code_slide("A1")

file_slide("PlannerApi.kt")
params("p-ktor", "The library: Ktor, which sends requests", "**What it does:** builds an HTTP request, sends it without freezing the screen, and turns the JSON reply into Kotlin objects.",
       'val reply = http.get("${settings.serverUrl}/v1/sync") {\n    bearerAuth(settings.token)\n    parameter("from", from)\n    header("If-None-Match", etag)\n}',
       [["url", "The address of the endpoint.", "A text. The first part comes from Settings."],
        ["bearerAuth(token)", "Adds the header that proves who I am.", "My secret device key."],
        ["parameter(name, value)", "Adds a detail after the ? in the address.", "A name and a value, such as from and 2026-12-28."],
        ["header(name, value)", "Adds any other header.", "Here, the version the phone already has."],
        ["reply.body()", "Reads the JSON and builds objects from it.", "Nothing. The type comes from where you use it."]],
       foot="The other side of this request: [[e-get-sync|GET /v1/sync]].")
code_slide("A2")

file_slide("SyncRepository.kt")
slide("sync-order", "Idea: send first, then fetch", dia({
    "a": (0, 60, 380, 130, "**1. Send**\nthe presses in the outbox", "blue"), "b": (520, 60, 380, 130, "**2. Fetch**\nthe newest plan", "teal"), "c": (1040, 60, 380, 130, "**3. Reset**\nthe alarms", "coral")},
    [("a", "r", "b", "l", ""), ("b", "r", "c", "l", "")],
    [(0, 270, 820, "**Why this order?** Suppose I finished LeetCode without internet. If the phone fetched first, the server would still say “LeetCode is open”, and that would replace my tick."),
     (908, 270, 820, "**Sending first** teaches the server what I did. The plan that comes back then already includes it."),
     (0, 500, 820, "**The server owns the plan, the phone owns my presses.** Each fact has exactly one owner. When two copies disagree, the owner is right. This is called having a **single source of truth**."),
     (908, 500, 820, "**If step 1 fails**, the whole sync stops there and is tried again later. Nothing is lost, because the presses are still in the outbox.")]),
    "Most sync bugs come from not deciding who owns which fact.")
code_slide("A3")

file_slide("SyncWorker.kt")
params("p-work", "The library: WorkManager, for jobs that must happen", "**What it does:** Android runs your job even if the app is closed or the phone restarted. You say what must be true first. Android chooses the exact moment, to save battery.",
       'val request = PeriodicWorkRequestBuilder<SyncWorker>(15, TimeUnit.MINUTES)\n    .setConstraints(Constraints(requiredNetworkType = NetworkType.CONNECTED)).build()\nWorkManager.getInstance(context)\n    .enqueueUniquePeriodicWork("sync", ExistingPeriodicWorkPolicy.KEEP, request)',
       [["repeatInterval, unit", "How often the job repeats.", "A number and a unit. 15 minutes is the shortest that Android allows."],
        ["setConstraints(...)", "What must be true before the job may run.", "A Constraints object. Ours says: only with internet."],
        ["uniqueWorkName", "A name for the job, so it can’t be added twice.", "Any text. We use “sync”."],
        ["existingPeriodicWorkPolicy", "What to do if a job with this name exists.", "KEEP leaves the old one. UPDATE changes it."],
        ["Result.retry()", "Our answer when the internet failed. Android waits, then tries again, and waits longer each time (**backoff**).", "Nothing."]],
       "**Why not use this for the alarm?** Because Android may run it some minutes late. A sync can wait, an alarm can’t.")
code_slide("A4")

slide("handover", "Idea: let the system keep the time", dia({
    "app": (0, 60, 400, 130, "**DayPilot**\n“wake me at 09:00”", "blue"), "os": (680, 60, 400, 130, "**Android**\nalways running", "green"), "app2": (1328, 60, 400, 130, "**DayPilot**\nrings", "coral")},
    [("app", "r", "os", "l", "PendingIntent"), ("os", "r", "app2", "l", "at 09:00")],
    [(420, 210, 900, "Between these two moments, our app may be completely closed.", "gray"),
     (0, 330, 820, "**The wrong way:** keep the app open and check the clock every second. It drains the battery, and Android closes such apps."),
     (908, 330, 820, "**The right way:** give Android the time and a sealed note. At 09:00 Android opens the note and does what it says."),
     (0, 560, 820, "**An Intent** is a message such as “start AlarmReceiver for task a88d17”. **A PendingIntent** is that message in a sealed envelope, which Android may open later in our name."),
     (908, 560, 820, "**Low-power mode (Doze):** when the phone lies still, Android delays most work. setAlarmClock() is the exception, because a person expects an alarm to be exact.")]),
    "This is called inversion of control: you don’t call the system, the system calls you.")
file_slide("AlarmScheduler.kt")
params("p-alarm", "The function: setAlarmClock()", "**What it does:** sets one alarm that Android rings at the exact moment, even in low-power mode. It also shows the small alarm icon at the top of the screen.",
       "alarms.setAlarmClock(AlarmClockInfo(triggerTime, showIntent), operation)\nval operation = PendingIntent.getBroadcast(context, 0, intent, FLAG_UPDATE_CURRENT or FLAG_IMMUTABLE)",
       [["triggerTime", "The moment to ring.", "Milliseconds since 1 January 1970. startMillis() makes it from 09:00."],
        ["showIntent", "What opens when I tap the alarm icon.", "A PendingIntent. Ours opens the app."],
        ["operation", "What happens when it rings.", "A PendingIntent. Ours wakes AlarmReceiver."],
        ["requestCode (the 0)", "A number that tells two PendingIntents apart. We leave it at 0, because each task has its own address in setData().", "Any whole number."],
        ["flags", "UPDATE_CURRENT replaces an older note for the same task. IMMUTABLE means nobody can change the note.", "Constants, joined with the word or."]])
code_slide("A5")

file_slide("AlarmReceiver.kt + BootReceiver.kt")
code_slide("A6")

slide("ring-speak", "Idea: ring, then speak, then wait", dia({
    "r": (0, 90, 330, 100, "**Ringtone**\nloud", "coral"), "q": (330, 90, 1070, 100, "**Ringtone, quiet**\nunder the voice, until I answer", "gray"), "v": (330, 210, 460, 100, "**Voice:** “It’s 09:00. Two array problems...”", "blue"),
    "e": (1450, 90, 278, 100, "**Stops**\na notification stays", "yellow")},
    [("q", "r", "e", "l", "")],
    [(0, 40, 300, "0 seconds", "gray"), (330, 40, 300, "6 seconds", "gray"), (1450, 40, 278, "about 3 minutes", "gray"),
     (0, 380, 820, "**Why ring first?** The sound wakes me up. If the voice came first, I would miss the first words."),
     (908, 380, 820, "**Why keep it quiet, and not silent?** If I don’t answer, I should still notice it. After 3 minutes it stops, so it doesn’t annoy others."),
     (0, 570, 820, "**A foreground service** is work that I can see, through a notification. Android may close hidden work at any time, but it leaves visible work alone."),
     (908, 570, 820, "**Why not only a notification?** It can make a short sound, but it can’t ring for minutes and speak a sentence. The service can.")]),
    "The times are our choice and are easy to change in AlarmService.kt.")
file_slide("AlarmService.kt")
params("p-fgs", "The function: startForeground()", "**What it does:** tells Android “the user can see this work, please keep it running”. Android asks for a notification in return.",
       "startForeground(NOTIFICATION_ID, alarmNotification(), FOREGROUND_SERVICE_TYPE_SYSTEM_EXEMPTED)",
       [["id", "The number of the notification, so we can change or remove it later.", "Any whole number except 0."],
        ["notification", "What I see while the service runs. Ours also carries the full-screen alarm.", "A Notification, built with NotificationCompat.Builder."],
        ["foregroundServiceType", "Says why the service runs. Android checks that we are allowed to use this reason.", "A constant. SYSTEM_EXEMPTED is open to apps that may set exact alarms."],
        ["setFullScreenIntent(intent, high)", "Used on the notification. Opens our alarm over the lock screen.", "A PendingIntent, and true for “this is urgent”."]],
       "If I am already using the phone, Android shows a banner at the top instead of the full screen. The sound and the voice are the same.")
code_slide("A7")
file_slide("AlarmActivity.kt")
code_slide("A8")

file_slide("Speaker.kt")
params("p-tts", "The function: speak()", "**The library:** Android’s TextToSpeech. It turns text into sound with a voice stored on the phone. No internet and no AI key are needed.",
       'tts.setSpeechRate(1.0f)\ntts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "block")',
       [["text", "The sentence to say.", "A text. We build it from the time and the title."],
        ["queueMode", "What to do if it is already speaking.", "QUEUE_FLUSH stops the old sentence. QUEUE_ADD waits for it."],
        ["params", "Extra settings, such as volume.", "A Bundle, or null for none."],
        ["utteranceId", "A name for this sentence, so Android can tell us when it is finished.", "Any text."],
        ["setSpeechRate(rate)", "How fast it speaks. I can change it in Settings.", "A decimal number. 1.0 is normal, 0.5 is half speed."],
        ["voice.quality", "How natural a voice sounds. bestVoice() picks the highest.", "Android gives a number from 100 (very low) to 500 (very high)."]])
code_slide("A9")

slide("state", "Idea: the screen is a picture of the data", dia({
    "d": (0, 60, 400, 120, "**The data changes**\nLeetCode: done", "orange"), "f": (620, 60, 420, 120, "**TodayScreen()**\nruns again", "teal"), "s": (1300, 60, 428, 120, "**The new screen**\nwith a tick", "blue"),
    "t": (620, 300, 420, 100, "**I press a button**", "yellow")},
    [("d", "r", "f", "l", "Flow"), ("f", "r", "s", "l", "draws"), ("s", "b", "t", "r", "", {"route": "vh"}), ("t", "l", "d", "b", "", {"route": "hv"})],
    [(0, 480, 820, "**The old way:** find the right line on the screen, change its colour, add a tick, update the counter. Forget one, and the screen is wrong."),
     (908, 480, 820, "**The new way:** write one function that draws the screen from the data. When the data changes, it runs again. Screen = function(data)."),
     (0, 680, 820, "**State** is data that can change and is shown on the screen. **Recomposition** is the word for running the drawing function again. Compose redraws only the parts that changed."),
     (908, 680, 820, "**Data flows one way:** the data goes down to the screen, and my presses go up to the data. React, the web library, works the same way.")]),
    "The arrows make a circle, but data never jumps backwards. That makes mistakes easy to find.")
file_slide("TodayScreen.kt")
params("p-compose", "The library: Jetpack Compose, which draws the screens", "**The idea:** a function marked @Composable describes a piece of the screen. Compose calls it again when the state it reads has changed.",
       "val blocks by dao.watchDay(today()).collectAsState(initial = emptyList())\nvar refreshing by remember { mutableStateOf(false) }\nLazyColumn { items(blocks, key = { it.id }) { block -> BlockCard(block) } }",
       [["collectAsState(initial)", "Turns the live Flow into state that the screen can show.", "What to show before the first data arrives. Here: an empty list."],
        ["remember { }", "Keeps a value while the function runs again. Without it, the value would start from zero each time.", "A block of code that makes the first value."],
        ["mutableStateOf(value)", "Makes a value that Compose watches. Changing it redraws the screen.", "The first value, here false."],
        ["items(list, key)", "Makes one card for each item, only for those that are visible.", "The list, and a function that names each item."],
        ["key", "Lets Compose follow a card when the list changes, so it moves instead of being drawn again.", "Something unique. We use the task’s id."]])
code_slide("A10")
file_slide("HistoryScreen.kt + SettingsScreen.kt")
code_slide("A11")

BTN = [("Done", "#4cb944", "#36882f", "#0c1a0a"), ("Snooze", "#ffc42e", "#d69b00", "#211900"), ("Skip", "#ff6b57", "#cf4433", "#210b08")]
slide("look", "How the app will look", "".join(
    f'<div style="position:absolute; left:{96+i*340}px; top:180px; width:300px; height:110px; box-sizing:border-box; border-radius:26px; background:{edge}"><p style="position:absolute; left:0px; top:0px; width:300px; height:98px; border-radius:26px; background:{face}; color:{ink}; font-family:\'Grandstander\', \'Trebuchet MS\', sans-serif; font-size:40px; font-weight:800; line-height:1; text-align:center; align-content:center">{t}</p></div>' for i, (t, face, edge, ink) in enumerate(BTN))
    + dia({}, (), [(1080, 30, 648, "The darker bottom edge makes the button look thick. When I press it, the face sinks onto the edge."),
                   (0, 210, 820, "**Colours:** leaf green for Done, sun yellow for Snooze, coral for Skip, sky blue for information. No purple anywhere."),
                   (908, 210, 820, "**Fonts:** Grandstander for headings and Lexend for reading. These slides use the same two fonts, so you can judge them here."),
                   (0, 410, 820, "**Three tabs, nothing deeper:** Today, History and Settings. Every action is one tap away from a tab."),
                   (908, 410, 820, "**Colour is never alone:** each button also has its word, so it works for people who can’t tell green from red."),
                   (0, 610, 1728, "**Today** shows the timeline with the current task highlighted. **History** shows my streak and one bar per day. **Settings** holds the server address, the key, the voice and the speed, with a button to test the alarm.")]),
    "The style is inspired by Duolingo: thick shapes, bright flat colours and friendly round letters.")
file_slide("ChunkyButton.kt + Theme.kt")
code_slide("A12")
