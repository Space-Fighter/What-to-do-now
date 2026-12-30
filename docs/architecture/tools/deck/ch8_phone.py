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
     (0, 750, 1728, "**Two syncs at the same moment** could undo each other’s work, so they take turns. The second doesn’t simply join the first: the first may have fetched the plan before my change. That was a real mistake of ours, and a new task was missing in Today.")]),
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
    [(0, 270, 820, "**The AI only sees text.** The phone turns my voice into text, and the answer back into a voice. Both happen on the phone, so they cost nothing and have no limit."),
     (908, 270, 820, "**I tap the microphone once.** Then DayGoof listens, answers and listens again, until I say “that’s all” or stay silent. conversation.ts leads this."),
     (0, 500, 820, "**Where the time goes:** the phone waits until I have finished, then the AI thinks, then the voice starts. The AI is by far the slowest part."),
     (908, 500, 820, "**So we never wait for the whole answer.** A short “Okay” comes first. The first sentence is spoken while the AI still writes the second."),
     (0, 700, 1728, "**Typing uses the same path**, only without the first and the last box. So there is one conversation, whether I type, tap the microphone, or say “Okay DayGoof”.")]),
    "The phone does the cheap work at both ends, and the AI does only what needs an AI.")
slide("d-voice", "A conversation on one page", picture("voice-talk", 96, 130, 1728, 880, "Microphone, Silero, Parakeet and conversation.ts lead to Claude, and voice.ts, Supertonic and the loudspeaker lead back to me"),
      "Everything except Claude runs on the phone.")
slide("voice-models", "The AI models inside the phone", '<div class="cols">' + table([("Model", 330, "teal"), ("What it does", 560, ""), ("Size", 250, ""), ("Why this one", 588, "")], [
    ["Silero VAD", "Answers one question, 31 times a second: is somebody speaking now?", "0.6 MB, inside the app", "It is tiny, so it may run all the time. It is trained to tell a voice from a fan or a car."],
    ["Parakeet v2", "Turns the sound of my sentence into text.", "482 MB to download", "Best of six models with Indian accents. It can be told which names to expect. For phones with 6 GB of memory or more."],
    ["Moonshine (base)", "The same, on smaller phones.", "111 MB to download", "Quick and good with American voices, but weaker with accents."],
    ["Supertonic 3", "Turns a sentence into a natural voice. We offer six of its voices.", "129 MB to download", "On our test computer it made 3 seconds of voice in about 0.7 seconds."]], 1728) + "</div>",
    "They all run through the library sherpa-onnx, which also finds the words “Okay DayGoof”.", "The library: [[p-kws|sherpa-onnx]], which also hears “Okay DayGoof”.")
slide("voice-choice", "Which other ways did we look at?", '<div class="cols">' + table([("Way", 500, "teal"), ("Good", 560, ""), ("Not so good", 668, "")], [
    ["What every phone has", "Free, and already there. Nothing to download.", "The voice sounds like a robot, and it can’t be interrupted. The recognition is weak with names."],
    ["Our own models on the phone (used)", "Free without limit, private, natural, and it works without internet up to the AI.", "One download of 611 MB, or 240 MB on a small phone. An old phone may be too slow."],
    ["A service that only listens, such as Deepgram", "Understands accents very well.", "Costs money for each minute, and hears my room."],
    ["A service that listens, thinks and speaks", "The most natural talk of all.", "The most expensive way. And it would replace Claude, who plans well with our tools."]], 1728) + "</div>",
    "If a phone is too slow for one of the models, the phone’s own voice or recognition does that part. On iPhone it always does, for now.", "Too slow for a model? Then the phone’s own voice or recognition does that part, as on iPhone for now.")
slide("accents", "We tested six models with Indian accents", '<div class="cols">' + table([("Model", 620, "teal"), ("Size", 260, ""), ("Wrong words, of 100", 388, ""), ("Time for a sentence", 460, "")], [
    ["Parakeet v2, told the names (used)", "482 MB", "10 to 11", "0.45 s"],
    ["Parakeet v3", "488 MB", "14", "0.38 s"],
    ["Parakeet v2", "482 MB", "15", "0.37 s"],
    ["Parakeet unified", "501 MB", "16", "0.46 s"],
    ["Moonshine base (for small phones)", "111 MB", "24", "about 0.2 s"],
    ["Parakeet 110M", "104 MB", "24", "0.17 s"],
    ["Whisper small", "636 MB", "not finished", "more than 1 s"]], 1728) + "</div>",
    "12 sentences with 7 made-up voices, trained on recordings of people from India. Real voices still have to be tried.", "12 sentences, 7 computer voices with Indian accents, on our test computer. Real voices may give other numbers.")
slide("ear-names", "Idea: tell the ears which names to expect", dia({
    "s": (0, 60, 330, 120, "**The sound**\n“skip leet code”", "blue"), "a": (560, 0, 420, 80, "skip lead code: 40", "gray"), "b": (560, 100, 420, 80, "skip LeetCode: 35", "gray"), "c": (560, 200, 420, 80, "skip late code: 25", "gray"), "p": (1100, 90, 260, 100, "**My plan**\n+ 2 points", "yellow"), "o": (1448, 80, 280, 120, "**skip LeetCode**", "green")},
    [("s", "r", "a", "l", ""), ("s", "r", "b", "l", ""), ("s", "r", "c", "l", ""), ("b", "r", "p", "l", ""), ("p", "r", "o", "l", "")],
    [(0, 350, 820, "**The problem:** “LeetCode”, “DBMS” or “Striver” aren’t normal English words. A model writes the normal words that sound alike, such as “lead code”."),
     (908, 350, 820, "**Several guesses at once.** Normally the model takes the best piece at each step. Now it follows the four best guesses in parallel. This is called beam search."),
     (0, 580, 820, "**The names in my plan get extra points.** So “LeetCode” wins if it sounds almost as good. If it doesn’t sound like it, the points aren’t enough."),
     (908, 580, 820, "**How strong?** We tried 1.5, 2, 2.5 and 3 points. All gave 10 to 11 wrong words of 100, instead of 15. We take 2, so that it doesn’t hear names that I never said."),
     (0, 790, 1728, "**It costs nothing.** The names are already on the phone. The numbers in the drawing are only an example.")]),
    "Giving a speech model such hints is called contextual biasing.")
slide("turn-end", "Idea: how does it know that I have finished?", dia({
    "s": (0, 60, 640, 90, "**I speak:** “move gym to seven”", "blue"), "q": (660, 60, 340, 90, "silence", "gray"), "e": (1020, 60, 340, 90, "still silence", "gray"), "x": (1380, 60, 348, 90, "**It answers**", "green")},
    [], [(660, 165, 340, "0.32 s: it starts to understand"), (1020, 165, 340, "0.64 s: my turn is over"),
     (0, 280, 820, "**A person hears the end of a sentence.** A program only sees sound. So it counts the silence. If it waits too little, it interrupts me. If it waits too long, it feels slow."),
     (908, 280, 820, "**It works ahead.** After 0.32 seconds of silence, Parakeet already turns the sound into text. If I stay silent, the text is ready at 0.64 seconds. If I go on, it is thrown away."),
     (0, 510, 820, "**Half sentences:** I say “move it to…” and think. The text ends with “to”, so more must come. Then it waits up to 1.3 seconds longer and joins both parts."),
     (908, 510, 820, "**A cough or a click** is shorter than 0.2 seconds, so it doesn’t count as speaking. A lonely “um” isn’t sent to the AI either."),
     (0, 730, 1728, "**No AI decides this.** It is a small class that gets one number for each 32 milliseconds of sound. So we can read it, test it and change it.")]),
    "This is called end-of-turn detection. It decides if a conversation feels natural.")
slide("barge-in", "Idea: I can interrupt, but it must not hear itself", dia({
    "v": (0, 60, 400, 120, "**The loudspeaker**\nDayGoof’s voice", "green"), "i": (0, 220, 400, 120, "**Me**\n“wait, not today”", "blue"), "m": (660, 140, 400, 120, "**The microphone**\nhears both", "orange"), "o": (1328, 140, 400, 120, "**Only my words**", "teal")},
    [("v", "r", "m", "l", ""), ("i", "r", "m", "l", ""), ("m", "r", "o", "l", "3 filters")],
    [(0, 390, 820, "**The problem:** if the microphone stays open while DayGoof speaks, it hears its own voice. It would answer itself for ever. If it is closed, I can’t interrupt."),
     (908, 390, 820, "**Filter 1: the phone.** We use the phone’s call mode. In a call, Android knows what the loudspeaker plays and takes it out of what the microphone hears."),
     (0, 600, 820, "**Filter 2: more proof.** While DayGoof speaks, it needs a clearer and longer voice than usual before it believes that it is me. Then it first gets quieter."),
     (908, 600, 820, "**Filter 3: the words.** If at least 7 of 10 words that it heard are words that it just said, then it was the echo. Otherwise it stops speaking and listens to me."),
     (0, 810, 1728, "**The old answer is dropped, but the work isn’t.** Each message has a number. A sentence that belongs to an older number is never spoken.")]),
    "Interrupting is called barge-in.")
file_slide("f-conversation")
code_slide("A26")
file_slide("f-voice")
params("p-ears", "The function: Phone.start(), the phone’s own speech recognition", "**The library:** expo-speech-recognition. It uses the recognition of the phone itself: Google’s on Android, Apple’s on iPhone. We use it when our own model isn’t there.",
       "Phone.start({ lang: 'en-IN', interimResults: true, continuous: false, contextualStrings: titles });\nPhone.addListener('result', e => ...);",
       [["lang", "Which language and accent to expect. The right accent gives fewer mistakes.", "A code. We take it from the phone’s settings, such as en-IN."],
        ["interimResults", "Sends guesses while I am still speaking, so I see my words at once.", "true or false."],
        ["continuous", "Goes on after a pause. We say no: a short silence means that I have finished.", "true or false."],
        ["contextualStrings", "Words that I probably say. We give it the names of my tasks, so it writes LeetCode and not “leaked code”.", "A list of texts."],
        ["'result' event", "Arrives with each new guess. The last one is the best.", "A function that receives e.results."],
        ["'end' event", "Arrives once, when the phone has stopped listening.", "A function."]],
       "**Good to know:** many phones send the sound to Google or Apple to understand it. Our own model never does.")
code_slide("A13")
file_slide("f-native-voice")
params("p-mic", "Android: AudioRecord, the microphone in a call", "**What it does:** gives us the sound of the microphone as numbers. One setting turns on the filters that phones have for calls.",
       "AudioRecord(MediaRecorder.AudioSource.VOICE_COMMUNICATION, 16_000,\n  AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, size)",
       [["audioSource", "Which kind of microphone. VOICE_COMMUNICATION means a call: the echo of the loudspeaker and some noise are taken out.", "A constant of Android."],
        ["sampleRateInHz", "How many numbers for each second. Speech models want 16,000. Music uses 44,100.", "A number."],
        ["channelConfig", "One microphone or two. Mono is one.", "A constant."],
        ["audioFormat", "How exact each number is: 16 bits, from -32,768 to 32,767.", "A constant."],
        ["bufferSizeInBytes", "How much sound may wait until we read it. Too small, and sound gets lost.", "A number, at least what getMinBufferSize() says."],
        ["read(piece, from, count)", "Waits for new sound and puts it into the piece.", "Our list of 512 numbers, which is 32 milliseconds."]])
code_slide("A27")
params("p-recognizer", "The function: OfflineRecognizer(), which turns sound into text", "**The library:** sherpa-onnx. “Offline” means here: it gets a whole sentence at once, and not piece by piece.",
       "OfflineRecognizer(null, OfflineRecognizerConfig(decodingMethod = \"modified_beam_search\",\n  hotwordsScore = 2f, modelConfig = OfflineModelConfig(transducer = ..., ...)))\nmodel.createStream(\"LeetCode/gym/DBMS\")",
       [["transducer", "The three files of Parakeet. The encoder understands the sound, the decoder knows what is already written, and the joiner decides on the next piece of a word.", "Three paths."],
        ["decodingMethod", "greedy_search takes the best piece at each step. modified_beam_search follows several guesses.", "A name."],
        ["hotwordsScore", "How many extra points a name from my plan gets.", "A number. 2 for us."],
        ["modelingUnit, bpeVocab", "The model writes pieces of words, not letters. With this list, our names are cut into the same pieces.", "“bpe” and a path."],
        ["numThreads", "How many cores of the processor work on it.", "A number. Half of the cores, 2 to 4."],
        ["createStream(names)", "Begins a new sentence, with the names to expect.", "A text with / between the names."]])
code_slide("A31")
params("p-tts", "The function: generateWithConfig(), which makes the voice", "**The library:** sherpa-onnx, with the model Supertonic 3. It gets a sentence and gives back sound as a long list of numbers.",
       "mouth().generateWithConfig(text, GenerationConfig(\n  sid = voice, speed = 1.05f * speed, numSteps = 5, extra = mapOf(\"lang\" to \"en\")))",
       [["text", "One sentence. voice.ts has already turned 14:30 into 2:30 PM, because nobody says “fourteen colon thirty”.", "A text."],
        ["sid", "Which speaker. The model knows several, and all come from the same file.", "A number, such as 0 for voice 1."],
        ["speed", "How fast it speaks. I can change it in Settings.", "A number. 1 is normal."],
        ["numSteps", "The model begins with noise and makes it clearer in several rounds. More rounds sound better but take longer. With 3, words went wrong in our test. 5 is good.", "A number."],
        ["lang", "Which language to pronounce.", "A code, such as en."]],
       "**Then we cut the silence.** The model puts almost a second of silence around each sentence, which would sound choppy.")
code_slide("A28")
file_slide("f-engine")
slide("voice-download", "Idea: a large download that can break off", cards([
    ("Not inside the app", "Both models are 611 MB. Inside the app, everybody would have to download them again with every update. So the app is small, and the voice comes once.", "teal"),
    ("I decide", "The app asks before it downloads, and says how large it is. In Settings I can remove the voice again. Until then, the phone’s own voice speaks.", "blue"),
    ("Go on, don’t start again", "If the internet breaks off, the part that is there stays. The next request asks only for the rest: “Range: bytes=50000000-”.", "green"),
    ("Is it really the right file?", "We know the fingerprint (SHA-256) of the right file. If one single letter differs, the fingerprint is another one, and the file is thrown away.", "orange"),
    ("Never half finished", "The files are unpacked into a folder with another name. Only at the very end it gets its real name. So a half folder is never used.", "yellow"),
    ("Measure, don’t guess", "At the end the phone speaks one sentence, listens to it and measures the time. Too slow? Then it loads the smaller model.", "coral")]),
    "The same ideas work for every large file that an app has to fetch.")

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
file_slide("f-cards")
code_slide("A29")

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
    ("Liquid glass", "A picture or a colour fills the screen. The cards are pieces of glass, and the photo bends at their edges. It is the look of your Gymodoros website.", "teal"),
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
slide("backgrounds", "Backgrounds: pictures, colours and my own photo", cards([
    ("13 pictures", "Five photos, and eight pictures that a Python program of ours draws: mountains, northern lights, dunes and more. So nobody else has rights to these eight.", "teal"),
    ("12 colours", "Six dark ones and six light ones. One colour is simply a picture of 2 × 2 dots, so the glass works on it without any new code.", "blue"),
    ("My own photo", "The phone shows its own window for choosing a photo. DayGoof only receives the one that I pick, and can’t look at the others.", "green"),
    ("A smaller copy", "A camera photo has about 12 million dots, too many to blur. So we keep a copy whose longer side is 1800 dots. It stays inside the app.", "orange"),
    ("One for light, one for dark", "Each mode has its own background. If the phone changes to dark in the evening, the picture changes, too.", "yellow"),
    ("One word says it all", "The setting is a short text: “alps”, “solid:#123a4a” or “own:” with a file name. If a picture is gone, the usual one is shown.", "coral")]),
    "The drawing program is docs/setup/scenes/make.py.", "The program that draws the pictures: `docs/setup/scenes/make.py`")
code_slide("A30")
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
