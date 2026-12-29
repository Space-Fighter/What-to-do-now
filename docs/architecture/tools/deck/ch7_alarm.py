from kinds import *

chapter(8, "ch-alarm", "Ringing at the right time", "Synchronous and asynchronous code, who keeps the time while the app is closed, and why a ring is not the same as a notification.")

slide("sync-async", "Synchronous or asynchronous?", dia({
    "s1": (0, 60, 520, 90, "Put the rice on the stove", "blue"), "s2": (600, 60, 520, 90, "Stare at the pot", "coral"), "s3": (1200, 60, 528, 90, "Cut the vegetables", "blue"),
    "a1": (0, 270, 520, 90, "Put the rice on the stove", "blue"), "a2": (600, 270, 520, 90, "Cut the vegetables", "green"), "a3": (1200, 270, 528, 90, "The rice is ready: eat", "blue")},
    [("s1", "r", "s2", "l", ""), ("s2", "r", "s3", "l", ""), ("a1", "r", "a2", "l", ""), ("a2", "r", "a3", "l", "")],
    [(0, 0, 1200, "**Synchronous:** wait for each step to finish before you start the next", "coral"), (0, 210, 1200, "**Asynchronous:** start something slow, do other work, come back when it is ready", "green"),
     (0, 420, 820, "**Slow things in our app:** asking the server, reading the database, speaking a sentence. Each takes from a few milliseconds to several seconds."),
     (908, 420, 820, "**Why it matters on a phone:** the screen is drawn 60 times a second. If the code stands still for two seconds, I press buttons and nothing happens."),
     (0, 640, 820, "**Careful, the word “sync” has two meanings.** Synchronous describes how code waits. “To sync the plan” means to make two copies equal. Our function sync() does the second, in an asynchronous way."),
     (908, 640, 820, "**JavaScript and TypeScript** are the same here. TypeScript is JavaScript with types. When the app runs, it is JavaScript.")]),
    "Asynchronous doesn’t mean faster. It means that nothing else has to wait.")
slide("d-async-js", "How JavaScript waits without freezing", picture("async-js", 96, 130, 1728, 880, "The JavaScript worker, synchronous and asynchronous, with the queue and the event loop"),
      "Top: the frozen way. Middle: our way. The phone waits for the server, and the worker stays free.", "The code for this is on the next slide.")
slide("promise", "Promise, async and await in our code", cols(
    col(940, code([(1, "async function refresh() {"), (None, "  setRefreshing(true);"), (2, "  try { await sync(); }"), (3, "  catch { /* the saved plan stays */ }"), (4, "  setRefreshing(false);"), (None, "}"), (None, ""), (5, "sync().catch(() => {});"), (None, ""), (6, "await Promise.all([taskA(), taskB()]);")], 940),
        sec("What is a promise?", "An object that says “the answer isn’t here yet, but it will be”. Like a number at a counter: you hold the number, not yet the food. It ends in one of two ways: it is **kept** (you get the value) or **broken** (you get an error).", "teal"),
        sec("The mistake everyone makes once", "Forgetting await. Then you hold the number and try to eat it. The code goes on before the answer is there. TypeScript often warns you, because a promise has a different type.", "coral")),
    col(732, sec("What the numbers mean", ["**async** says: this function may pause, and it gives back a promise.", "**await** pauses here until the sync is finished. Meanwhile I can scroll.", "A broken promise becomes an error, and catch deals with it.", "This line runs only after the sync has ended.", "**Without await:** start it and go on at once. I pressed Done, and the screen shouldn’t wait for the internet. The catch says: a failure is fine, the outbox still has it.",
        "**Several at once:** start all, and go on when the last one is ready."], "yellow", first=True, numbered=True))),
    "Lines 1 to 4 are from the Today screen, line 5 is from sync.ts.", "See them in place: [[A11|A11]] and [[A3|A3]].")
slide("ring-vs-notification", "A ring is not a notification", '<div class="cols">' + table([("", 330, "yellow"), ("A notification", 640, ""), ("A ring (what we build)", 758, "")], [
    ["How long?", "One short sound", "Again and again, until I answer"],
    ["Silent mode?", "Muted", "Still rings, because it uses the alarm volume (Android) or AlarmKit (iPhone)"],
    ["Black, locked screen?", "A line of text appears", "The alarm takes over the screen"],
    ["Who plays the sound?", "The phone plays it once", "Android: our own service, in a loop. iPhone: Apple’s alarm system"],
    ["What is it good for?", "“You have mail”", "“Get up now”"]], 1728) + "</div>" + dia({}, (), [(0, 470, 820, "**We use both.** The ring wakes me up. A notification is shown together with it, because the phone wants to show which app is making the noise, and I can tap it to answer."),
     (908, 470, 820, "**Then the voice** tells me what to do: “It’s 09:00. LeetCode. Until 10:30.”"),
     (0, 660, 1728, "**The one exception:** iPhones older than iOS 26 don’t let any app ring like the Clock app. There we play long sounds one after another. The slide [[d-alarm-iphone|The ring on iPhone]] shows it.")]),
    "This table is the requirement. Everything in this chapter exists to meet it.")
slide("handover", "Idea: who keeps the time while the app is closed?", dia({
    "app": (0, 60, 400, 130, "**DayPilot**\n“wake me at 09:00”", "blue"), "os": (680, 60, 400, 130, "**The phone’s system**\nalways running", "green"), "app2": (1328, 60, 400, 130, "**The ring**\nstarts", "coral")},
    [("app", "r", "os", "l", "hand over"), ("os", "r", "app2", "l", "at 09:00")],
    [(420, 210, 900, "Between these two moments, our app may be completely closed.", "gray"),
     (0, 330, 820, "**The wrong way:** keep the app open and look at the clock every second. In JavaScript that is `setInterval`. It drains the battery, and the phone stops such apps within minutes."),
     (908, 330, 820, "**The right way:** give the system a time and a note. At 09:00 it opens the note and does what it says."),
     (0, 560, 820, "**This is inversion of control:** normally my code calls the system. Here the system calls my code."),
     (908, 560, 820, "**What does “real time” mean here?** That the ring comes at the promised moment, and not “soon”. The system can promise it, because it controls the clock chip and the sleep mode."),
     (0, 780, 1728, "**The order matters:** the alarm is set when the plan arrives, often hours before. So at 09:00 neither the internet nor the server nor the app has to work.")]),
    "Your phone’s own alarm app works in the same way.")
slide("d-alarm-on-time", "How it rings at exactly 09:00", picture("alarm-on-time", 96, 130, 1728, 880, "From the sync at 08:05 to the ring at 09:00"),
      "The chip in the drawing is called the real-time clock. It runs all the time, on almost no power.", "Click a tag to see its code.")
slide("exact", "Idea: exact alarms and deep sleep", dia({
    "a": (0, 60, 380, 90, "phone in use", "blue"), "b": (400, 60, 940, 90, "deep sleep: most work is collected and done later", "gray"), "c": (1360, 60, 368, 90, "09:00: ring", "coral")},
    [], [(0, 0, 900, "**One hour on a phone that lies on the table**", "yellow"),
         (0, 210, 820, "**Why phones sleep:** a phone that never slept would be empty by noon. So Android and iOS switch almost everything off and wake up briefly, for many jobs together."),
         (908, 210, 820, "**That makes normal jobs late.** Our background sync may run 20 minutes later than planned. For a sync that is fine."),
         (0, 420, 820, "**An exact alarm is the exception.** A person expects it to ring on the minute. On Android the function is setAlarmClock(). On iPhone it is AlarmKit."),
         (908, 420, 820, "**It needs permission.** Android gives it to alarm and calendar apps. The iPhone asks me the first time. If something is missing, the Today screen shows a red card with a button."),
         (0, 640, 820, "**Black screen, locked phone:** it rings. **Silent mode:** it rings (iPhone: from iOS 26 on). **Flight mode:** it rings."),
         (908, 640, 820, "**Turned off completely:** it can’t ring. Android phones restart our alarms when I turn the phone on again.")]),
    "In Android this deep sleep is called Doze.")
slide("bridge", "Idea: a native module, the bridge to the phone", dia({
    "ts": (0, 80, 420, 140, "**TypeScript**\nNative.setAll(alarms)", "blue"), "br": (640, 80, 420, 140, "**The bridge**\nExpo’s module system", "gray"), "kt": (1300, 10, 428, 120, "**Kotlin** on Android", "coral"), "sw": (1300, 170, 428, 120, "**Swift** on iPhone", "coral")},
    [("ts", "r", "br", "l", "same call"), ("br", "r", "kt", "l", ""), ("br", "r", "sw", "l", "")],
    [(0, 360, 820, "**React Native** draws real buttons and lists on both phones from one TypeScript program. That covers most of the app."),
     (908, 360, 820, "**But ringing is special.** When the app is closed, no JavaScript runs. So the ringing part must be written in the phone’s own language."),
     (0, 570, 820, "**A native module** is a small library that we write ourselves: one list of functions in TypeScript, and the same list in Kotlin and in Swift."),
     (908, 570, 820, "**Each call gives back a promise**, because the answer comes from the other side a little later. So we write await here as well."),
     (0, 780, 1728, "**A consequence:** the ready-made test app “Expo Go” doesn’t contain our Kotlin and Swift. We build our own app instead, and Expo can do that in the cloud, so you don’t need a Mac.")]),
    "Kotlin and Swift are about a third of the code. The rest works on both phones, or runs on the server.")
slide("d-alarm-android", "The ring on Android", picture("alarm-android", 96, 130, 1728, 880, "Android wakes the receiver, the service rings, speaks, vibrates and opens the alarm screen"),
      "Everything in red is our own Kotlin code. It rings until I answer.", "Click a tag to see its code.")
slide("service", "Idea: a foreground service, work that may not be stopped", dia({
    "h": (0, 60, 520, 120, "**Hidden work**\nmay be stopped at any time", "gray"), "v": (604, 60, 520, 120, "**Work that I can see**\nAndroid leaves it alone", "green"), "n": (1208, 60, 520, 120, "**The price**\na notification must be shown", "yellow")},
    [("h", "r", "v", "l", ""), ("v", "r", "n", "l", "")],
    [(0, 240, 820, "**The problem:** to ring for minutes, some code must keep running for minutes. Android stops hidden code quickly to save battery."),
     (908, 240, 820, "**A foreground service** tells Android: “the user knows about this work, please keep it going”. Music players and navigation do the same."),
     (0, 450, 820, "**Ring first, then speak.** The sound wakes me up. If the voice came first, I would miss the first words. After 6 seconds the ring gets quiet and the voice speaks. Then the ring is loud again."),
     (908, 450, 820, "**The alarm volume** is separate from the volume of calls and of music. That’s why silent mode doesn’t mute it. If it is at zero, our service turns it up."),
     (0, 700, 1728, "**The strictest mode, “total silence”,** mutes alarms on some Android phones. No app can change that, and the normal alarm clock has the same problem.")]),
    "Numbers such as the 6 seconds are at the top of AlarmService.kt and easy to change.")
slide("d-alarm-iphone", "The ring on iPhone", picture("alarm-iphone", 96, 130, 1728, 880, "AlarmKit on iOS 26 and newer, five sounds in a row on older iPhones"),
      "Left: a real alarm. Right: the best that older versions allow.", "iOS 26 runs on the iPhone 11 and newer, so most iPhones can use the left side after an update.")
slide("d-sequence-alarm-fires", "What happens at 09:00, step by step", picture("sequence-alarm-fires", 96, 130, 1728, 880, "Sequence diagram: the alarm rings, speaks, I press Done, and the server is told"),
      "Steps 1 to 5 need no internet. The press is saved on the phone in step 5 and sent in step 6.", "Steps 1 to 5 work without internet.")
