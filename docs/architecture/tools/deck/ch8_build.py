from kinds import *

chapter(7, "ch-build", "Building it, step by step", "The order in which we build, how we check that it works, how you connect Claude, and what you need to decide.")

slide("order", "The order we build in", dia({
    "a": (0, 40, 380, 150, "**1. Server**\ntables, rules, six tools", "teal"), "b": (449, 40, 380, 150, "**2. App: plan**\nsync and three screens", "blue"), "c": (898, 40, 380, 150, "**3. App: alarm**\nring, speak, answer", "coral"), "d": (1348, 40, 380, 150, "**4. iPhone**\nneeds a Mac to build", "gray")},
    [("a", "r", "b", "l", ""), ("b", "r", "c", "l", ""), ("c", "r", "d", "l", "")],
    [(0, 230, 380, "**Done when:** Claude saves a plan and reads it back."), (449, 230, 380, "**Done when:** a plan made in Claude shows on my phone."), (898, 230, 380, "**Done when:** it rings and speaks with the phone locked and offline, and Claude sees my answer."), (1348, 230, 380, "**Later,** because it needs a Mac and an Apple account."),
     (0, 530, 820, "**Why the server first?** The app is useless without a plan to copy. And we can test the server alone, by talking to Claude."),
     (908, 530, 820, "**Why sync before the alarm?** If an alarm doesn’t ring, we want to be sure that the plan had arrived. One new thing at a time makes errors easy to find.")]),
    "Each step ends with something that works and can be shown.")

slide("deploy", "Putting the server on the internet", cols(
    col(1000, code([(1, "npx wrangler login"), (None, ""), (2, "npx wrangler hyperdrive create daypilot \\"), (None, '    --connection-string="postgres://..." \\'), (None, "    --caching-disabled"), (None, ""), (3, 'psql "postgres://..." -f migrations/001_init.sql'), (4, "npx tsx scripts/create-tokens.ts"), (None, ""), (5, "npx wrangler deploy"), (None, ""), (None, "# prints https://daypilot.<your-name>.workers.dev")], 1000),
        sec("Before you start", "You need two free accounts: Neon (the database) and Cloudflare (the server). Neon shows the text that starts with postgres://. Treat it like a password.", "coral")),
    col(684, sec("What the numbers mean", ["Connects your computer to your Cloudflare account.", "Creates the pool of connections, with the 60-second memory switched off.", "Creates the six tables.", "Makes my two secret keys and shows them once.", "Uploads the server and prints its address."], "yellow", first=True, numbered=True),
        sec("What you type yourself", "You log in and paste the secrets yourself. I never enter your passwords or keys.", "teal"),
        sec("Not tested yet", "These are the planned commands. The README will hold the final ones, after we have run them.", "coral"))),
    "wrangler is Cloudflare’s command-line tool. npx downloads and runs a tool without installing it.")

slide("connect", "Connecting Claude to the server", cols(
    col(1000, sec("Six clicks", ["Open Claude in the browser, then **Settings**, then **Connectors**.", "Press **Add**, then **Add custom connector**.", "Paste the address, with /mcp at the end: `https://daypilot.<your-name>.workers.dev/mcp`", "Choose **API key** and paste the agent key.", "Save. Claude now asks the server which tools it has.", "Test it: “Plan my evening: LeetCode at 7, Striver’s sheet at 8.”"], "yellow", first=True, numbered=True)),
    col(684, sec("What happens behind step 5", "Claude sends `tools/list` to /mcp. The server answers with six names, descriptions and schemas. From then on, Claude can use them in the agent loop.", "teal", first=True),
        sec("If the key must change", "Claude doesn’t let you edit the key of a saved connector. Remove it and add it again.", "coral"),
        sec("The free plan", "Claude’s free plan allows one custom connector. DayPilot needs exactly one.", "green"))),
    "Claude changes its menus from time to time, so a name may differ slightly. The direct page is claude.ai/customize/connectors.")

slide("testing", "How we know that it works", cards([
    ("Test the rules", "Small programs call findOverlap() and streak() with known inputs and compare the answers. They run in a second, after every change.", "green"),
    ("Test the server", "We call every endpoint with good data, bad data and a wrong key. Each must answer exactly as its slide says.", "teal"),
    ("Test with Claude", "We ask for a plan, change it, and ask how the day went. Then we look into the tables to see the truth.", "yellow"),
    ("Test the alarm", "Screen locked, flight mode on, silent mode on. It must still ring and speak at the right minute.", "coral"),
    ("Test the bad days", "We cut the internet while a press is being sent, and restart the phone before an alarm.", "orange"),
    ("Measure", "The free plan allows 10 ms of computing per request. We measure our real number at the first upload.", "blue")]),
    "A test is a promise that is checked automatically, every time.")

slide("libraries", "Every library on one page", '<div class="cols">' + table([("Library", 290, "teal"), ("The problem it solves", 760, ""), ("Where to see it", 230, ""), ("Runs on", 448, "")], [
    ["MCP SDK", "Speaks Claude’s tool language for us", "[[p-tool|registerTool()]]", "Server"],
    ["zod", "Refuses data with the wrong shape", "[[p-zod|z.object()]]", "Server"],
    ["Hono", "Connects an address to a function", "[[p-hono|app.get()]]", "Server"],
    ["Postgres.js", "Sends SQL to the database safely", "[[p-postgres|postgres()]]", "Server"],
    ["Room", "Keeps a small database inside the app", "[[p-room|Room]]", "Phone"],
    ["Ktor", "Sends requests without freezing the screen", "[[p-ktor|Ktor]]", "Phone"],
    ["WorkManager", "Runs a job even if the app is closed", "[[p-work|WorkManager]]", "Phone"],
    ["Jetpack Compose", "Draws the screens from the data", "[[p-compose|Compose]]", "Phone"],
    ["AlarmManager", "Rings at an exact time", "[[p-alarm|setAlarmClock()]]", "Phone (part of Android)"],
    ["TextToSpeech", "Turns text into a voice", "[[p-tts|speak()]]", "Phone (part of Android)"]], 1728) + "</div>",
    "Two more services: Cloudflare runs the server, and Neon runs the database.")

slide("quiz", "Can you answer these?", cards([
    ("1. The loop", "Who runs the agent loop, and why does DayPilot need no AI key?\n[[agent-loop|Look it up]]", "yellow"),
    ("2. The lost reply", "The server saved my press, but the reply got lost. Why isn’t it counted twice?\n[[outbox|Look it up]]", "blue"),
    ("3. The bad plan", "Claude sends two tasks at the same time. What happens, step by step?\n[[guardrails|Look it up]]", "coral"),
    ("4. The closed app", "My app is closed at 09:00. Who makes the phone ring?\n[[handover|Look it up]]", "green"),
    ("5. The copies", "Why may Cloudflare start ten copies of our server without any problem?\n[[stateless|Look it up]]", "teal"),
    ("6. The half-saved day", "The server stops in the middle of saving. What does my phone see?\n[[transaction|Look it up]]", "orange")]),
    "If you can explain these six to a friend, you understand this project.", "If you can explain these six to a friend, you understand this project.")

slide("decide", "What you need to decide", '<div class="cols">' + table([("Question", 470, "yellow"), ("What I will do unless you say otherwise", 660, ""), ("Why it matters", 598, "")], [
    ["Which timezone?", "Asia/Kolkata", "It decides when “today” begins."],
    ["How old is your Android phone?", "Support Android 10 and newer", "Older versions need extra code."],
    ["When do we do the iPhone app?", "After Android works", "It needs a Mac to build, and $99 a year for an app that keeps working longer than 7 days."],
    ["What counts for a streak?", "70% of the tasks done, not counting breaks", "100% would break the streak on every bad day."],
    ["Should breaks ring too?", "Yes, with the same alarm", "Otherwise I might not notice that a break has started."]], 1728) + "</div>"
    + '<div class="cols" style="top:760px"><div class="panel" style="width:1728px">' + p("**One limit of version 1:** the phone looks for changes about every 15 minutes. If Claude adds a task that starts in 5 minutes, open the app once so that the alarm is set. Later, a push message can remove this limit.") + "</div></div>",
    "Say OK to these answers, or change any of them. Then the building starts with the server.")
