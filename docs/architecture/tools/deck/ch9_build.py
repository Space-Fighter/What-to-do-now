from kinds import *

chapter(11, "ch-build", "Running it", "What is finished, how the server gets onto the internet, how the app gets onto your phone, how we test, and what you need to decide.")

slide("order", "What is finished, and what comes next", '<div class="cols">' + table([("Step", 440, "yellow"), ("Where we are", 700, ""), ("What is still missing", 588, "")], [
    ["1. The server", "Written, now for many customers. 106 tests pass, with a real Postgres and a real MCP client. They also run on GitHub after each change. The whole server starts in Docker.", "It hasn’t run on your PC, at Render or on the Oracle machine yet."],
    ["2. The assistant and its memory", "Written. With the real Claude, 82 of 83 test cases gave the right plan. The search finds the right piece in 95 of 100 cases.", "A try from the app on your phone. The speed on the Oracle machine."],
    ["3. The app’s screens and sync", "Written: the welcome with its guides, the glass design, Talk, and “Okay DayGoof”, signing in, the account, the natural voice, the question cards, and the secretary after a Skip. 50 tests pass. It runs in an Android 14 emulator, and the finished app is on GitHub.", "Your phone and your voice. The iPhone version."],
    ["4. The ring on Android (Kotlin)", "It rang in an Android 14 emulator: screen off, app closed, no internet, two alarms close together, and after a restart.", "The voice and the locked screen need a real phone."],
    ["5. The ring on iPhone (Swift)", "Written, but not compiled. That needs Apple’s tools, which Expo has in the cloud.", "An Apple developer account ($99 a year), then a first build."],
    ["6. Everything together", "It works on my computer: a real MCP client saved a plan, the emulator rang, and the press reached the database.", "The same with your own Claude, your phone and the Oracle machine."],
    ["7. Customers", "Written and tested with stand-ins for Google, Apple, the email service and Claude’s API.", "The real accounts at these four, and an address that is always on. See [[customers-setup|the list]]."]], 1728) + "</div>",
    "Written is not the same as working. The next honest test is the one on your phone.")
slide("ways", "Three free places for the server", '<div class="cols">' + table([("Question", 300, "yellow"), ("Render: quick and always online", 476, ""), ("My own PC", 476, ""), ("Oracle: a machine of my own", 476, "")], [
    ["What do I need?", "Accounts at Render and Neon", "Docker, and Tailscale or a domain", "Accounts at Oracle, Neon and DuckDNS"],
    ["The address", "Render gives one: name.onrender.com", "From Tailscale, or [[domain|my own domain]]", "My own name, for example from DuckDNS"],
    ["When does it run?", "Always, as long as our [[sleep|ping]] works", "While the PC is on and awake", "Always"],
    ["How strong is it?", "512 MB of memory, a tenth of a processor", "As strong as my PC", "Several GB of memory"],
    ["How fast is the chat?", "3 to 6 seconds slower for each message", "Fast", "Should be fast. Not measured yet"],
    ["Where is my plan?", "In the database at Neon", "On my PC", "In the database at Neon"],
    ["Good for", "Trying it every day, from anywhere", "Developing, and keeping data at home", "Later, when the account works"]], 1728) + "</div>",
    "The code is the same in all three. Only the packing differs.", "The three guides with moving pictures are in the app, and on GitHub in the folder docs/setup.")
slide("d-ways", "The three places on one page", picture("hosting-ways", 96, 130, 1728, 880, "Render: one container with two programs. My PC: containers and a tunnel. Oracle: containers behind Caddy"),
      "Everywhere the runner has no open door.", "The Oracle version in detail: [[d-hosting|its own drawing]].")
slide("sleep", "Idea: a free server falls asleep", dia({
    "v": (0, 40, 360, 120, "**No visitor**\nfor 15 minutes", "gray"), "s": (560, 40, 360, 120, "**Render stops it**\nto save its machines", "coral"), "w": (1120, 40, 608, 120, "**The next visitor waits**\nup to a minute, until it runs again", "yellow")},
    [("v", "r", "s", "l", ""), ("s", "r", "w", "l", "")],
    [(0, 230, 820, "**This is called a cold start.** Many free and cheap services do it, also at Amazon and Google. The first visitor pays for it with waiting time."),
     (908, 230, 820, "**Alarms don’t care.** The phone rings from its own copy. Only the chat and a sync would have to wait."),
     (0, 430, 820, "**Our workaround:** start.py visits its own public address every 10 minutes. For Render that is a visitor. A free account gets 750 hours a month, and a month has 744 at most."),
     (908, 430, 820, "**The database may sleep on.** The visit goes to /health, which doesn’t ask the database. Neon’s free hours are limited, so it should wake only for real work."),
     (0, 660, 820, "**The honest limit:** Render neither offers nor forbids this. If they change it, the server sleeps again. Then the app says “waking up” and waits up to 90 seconds."),
     (908, 660, 820, "**In a company** you would pay for a server that never sleeps, about $7 a month at Render.")]),
    "Design for the bad case, even if a trick avoids it most of the time.", "The code: [[S26|S26. Two programs in one container]]")
slide("render", "Putting the server on Render", cols(
    col(1000, sec("Five steps", ["Run `claude setup-token` on your PC and copy the key.", "At Neon, make a free project and copy its connection string.", "Open the **deploy link** and sign in to Render. Paste both and press **Deploy**.", "In Render, open **Environment** and copy DEVICE_KEY. Open your server’s address and paste it there.", "Scan the code with the phone, and press **Connect**."], "yellow", first=True, numbered=True),
        sec("What Render reads", "The file render.yaml. It says: build this Dockerfile, use the free plan, put it in Singapore, ask for two secrets and make up two others. After each push that changes the server, Render builds it again.", "blue"),
        sec("What we measured", "In a container with the same limits, it starts in 36 seconds and needs 306 MB of the 512 MB during a chat.", "green")),
    col(684, sec("Infrastructure as code", "Clicking settings together works once. In a file, the setup can be read, checked and repeated. This is the idea behind render.yaml, and also behind compose.yaml.", "teal", first=True),
        sec("Why one container for two programs?", "The free 750 hours a month are enough for one container that always runs, not for two. The rule “one program per container” is good, but here it would cost money. So we keep the more important rule: two users, and separate secrets.", "coral"),
        sec("Not tested yet", "It ran in Docker with Render’s limits, not at Render itself.", "coral"))),
    "The guide with moving pictures: docs/setup/online.md on GitHub, or Settings, Server in the app.")
file_slide("f-render")
code_slide("S26")
slide("pc", "Trying the server on your own PC first", cols(
    col(1000, code([(1, "git clone <your repository>"), (None, "cd What-to-do-now/server"), (2, 'python setup_pc.py "Sam" Asia/Kolkata'), (None, ""), (3, "docker compose logs server"), (4, "docker compose down"), (5, "tailscale serve reset")], 1000),
        sec("Before you start", "Install Docker Desktop on the PC. Install Tailscale on the PC and on the phone, and sign in with the same account on both.", "coral"),
        sec("What is different from Oracle", "The database runs on the PC too, in a container of its own. Tailscale takes the place of Caddy and DuckDNS.", "blue")),
    col(684, sec("What the numbers mean", ["Copies the project to the PC.", "Does everything: passwords, containers, tables, my two keys, and the address for the app.", "Shows what the server did.", "Stops it. My plan stays.", "Closes the address."], "yellow", first=True, numbered=True),
        sec("What is Tailscale?", "A private network between my own devices. It gives the PC an address with HTTPS, and nobody else can open it. Android needs HTTPS.", "teal"),
        sec("The limit", "The chat works only while the PC is on and awake. Alarms ring anyway, from the phone’s own copy.", "coral"))),
    "The whole setup ran in Docker on a test machine, with a pretend Tailscale.")
slide("domain", "Idea: a tunnel, so my own domain leads to my PC", dia({
    "p": (0, 60, 340, 120, "**My phone**\nopens daygoof.com", "blue"), "c": (620, 60, 440, 120, "**Cloudflare**\nHTTPS, and keeps attackers away", "orange"), "t": (1328, 60, 400, 120, "**cloudflared**\na small program on my PC", "green"),
    "s": (1328, 330, 400, 110, "**Our server**\nserver:8000", "teal")},
    [("p", "r", "c", "l", "asks"), ("t", "l", "c", "r", "calls first"), ("t", "b", "s", "t", "")],
    [(0, 270, 1200, "**The problem:** my router lets nobody in from outside. That is good. Opening it would show my home address to everyone."),
     (0, 500, 820, "**The trick:** the PC calls Cloudflare, and the line stays open. Requests come in through this line. So no door at home is open. It is called a **reverse tunnel**."),
     (908, 500, 820, "**The two halves:** at Cloudflare I say that daygoof.com leads to http://server:8000. On the PC the program needs only the tunnel’s key."),
     (0, 720, 820, "**The difference to Tailscale:** there only my own devices get in. With a domain everybody can knock. Our keys and limits must hold, and /connect shows nothing without a key."),
     (908, 720, 820, "**What it costs:** the tunnel is free. The domain costs a few dollars a year. While the PC is off, the address doesn’t answer.")]),
    "Tools that show a half-finished website to a customer work the same way.", 'The command: `python setup_pc.py "Sam" Asia/Kolkata daygoof.com`')
file_slide("f-pc")
slide("d-hosting", "The Oracle machine from inside", picture("hosting", 96, 130, 1728, 880, "Oracle machine with Docker, Caddy, our server and the runner, and the database at Neon"),
      "Claude and my phone only ever talk to Caddy.", "The next slide explains each word.")
slide("hosting-words", "Oracle, Docker, Caddy, HTTPS: what each one does", cards([
    ("The Oracle machine", "A small Linux computer in a data centre. It is always on, and in Oracle’s free offer. You reach it from your own terminal.", "gray"),
    ("Docker", "Packs our program together with the right Python and the right libraries into one **image**. A running image is a **container**. It behaves the same on every machine.", "teal"),
    ("Docker Compose", "One file, compose.yaml, lists our three containers: the server, the runner and Caddy. One command starts all, and they start again after a crash.", "blue"),
    ("HTTPS", "The locked version of HTTP. Nobody between my phone and the server can read my key. Claude accepts only addresses with HTTPS.", "coral"),
    ("Caddy", "Stands in front of our server. It gets the certificate for HTTPS by itself and passes each request on. This is called a **reverse proxy**.", "green"),
    ("A name", "A certificate needs a name, not only a number. DuckDNS gives you one for free, such as your-name.duckdns.org.", "yellow")]),
    "Only Caddy can be reached from outside. The server and the runner are hidden behind it.")
slide("deploy", "Putting the server on the Oracle machine", cols(
    col(1080, code([(1, "git clone <your repository>"), (None, "cd What-to-do-now/server"), (2, "cp .env.example .env"), (None, "nano .env"), (None, ""), (3, "docker compose up -d --build"), (4, "docker compose exec server alembic upgrade head"), (5, "docker compose exec server \\"), (None, '  python -m scripts.create_tokens "Sam" Asia/Kolkata'), (None, ""), (6, "curl https://your-name.duckdns.org/ready")], 1080),
        sec("Before you start", "You need free accounts at Oracle, Neon and DuckDNS, and Docker on the Oracle machine. Ports 80 and 443 must be open, in Oracle’s settings and on the machine itself.", "coral")),
    col(604, sec("What the numbers mean", ["Copies the project to the machine.", "Makes your secret settings file. You fill in Neon’s address, your web name, and two keys for the assistant.", "Builds the images and starts all three containers.", "Creates the sixteen tables.", "Shows your two secret keys, once.", "Should answer {\"ok\":true}."], "yellow", first=True, numbered=True),
        sec("The key for the assistant", "Run `claude setup-token` on your own computer. It signs in with your Claude plan and prints a key. Never set ANTHROPIC_API_KEY, or every message costs extra.", "teal"),
        sec("Not tested yet", "These steps are the plan. We go through them together. Never paste keys into our chat.", "coral"))),
    "Oracle may stop a free machine that is almost idle. It sends an email first. You can start it again, and the plan is safe at Neon.")
slide("connect", "Connecting Claude to the server", cols(
    col(1000, sec("Six steps", ["Open Claude in the browser, then **Settings**, then **Connectors**.", "Press **Add**, then **Add custom connector**.", "Paste the address, with /mcp at the end: `https://your-name.duckdns.org/mcp`", "Choose **API key** and paste the agent key.", "Save. Claude now asks the server which tools it has.", "Test it: “Plan my evening: LeetCode at 7, Striver’s sheet at 8.”"], "yellow", first=True, numbered=True)),
    col(684, sec("What happens behind step 5", "Claude sends `tools/list` to /mcp. The server answers with 17 names, descriptions and schemas. From then on, Claude can use them in the agent loop.", "teal", first=True),
        sec("If the key must change", "Claude doesn’t let you edit the key of a saved connector. Remove it and add it again.", "coral"),
        sec("The free plan", "Claude’s free plan allows one custom connector. DayGoof needs exactly one.", "green"))),
    "Claude changes its menus from time to time, so a name may differ slightly. The direct page is claude.ai/customize/connectors.")
slide("install", "Getting the app onto your phone", cols(
    col(842, sec("Android: ready to install", ["On the phone, open our repository on GitHub, branch **main-qs4tsk**, folder **downloads**, and download **DayGoof.apk** (39 MB).", "Open the file. The phone asks you to allow it, because it doesn’t come from the Play Store.", "Open DayGoof. The [[onboarding|welcome]] leads you through the sound and the permissions.", "Sign in, or take the sample day first."], "green", first=True, numbered=True),
        sec("Two apps", "**DayGoof.apk** is for customers. **DayGoof-testing.apk** is only for us: it also has the test ring and “I run my own server”, where I scan the code of a server. One line decides it: **testing** in frontend-controls.json.", "yellow")),
    col(842, sec("Building it yourself, for example for iPhone", [], "blue", first=True),
        code([(1, "cd app && npm install"), (2, "npx eas-cli login"), (3, "npx eas-cli build --profile phone \\"), (None, "  --platform ios")], 842),
        sec("What the numbers mean", ["Downloads the libraries.", "Your free Expo account.", "Builds the app in Expo’s cloud. With android instead of ios, it builds the Android app."], "yellow", numbered=True),
        sec("iPhone", "Apple wants $99 a year before an app may stay on your phone. You don’t need a Mac. This version hasn’t been built yet.", "coral"))),
    "EAS is Expo’s build service. Its free offer has a monthly limit, which is enough for us.")
slide("customers-setup", "Opening DayGoof for customers: what only you can do", '<div class="cols">' + table([("Account", 330, "yellow"), ("What you do there", 760, ""), ("What the server needs", 398, "mono"), ("Cost", 240, "")], [
    ["1. A server and a name", "Start the server with the [[render|deploy link]]. Its address, such as daygoof.onrender.com, goes into frontend-controls.json as `server`.", "DATABASE_URL", "Free to begin with"],
    ["2. Claude’s API", "At platform.claude.com: add some money, set a monthly spending limit, and make a key.", "ANTHROPIC_API_KEY", "By use"],
    ["3. Google", "At console.cloud.google.com: make a project, fill in the consent screen, then create an OAuth client of the kind “Web application”. Its redirect address is the server’s address with /v1/auth/google/callback.", "GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET", "Free"],
    ["4. Email", "At resend.com: add your own domain and create a key. Without a domain it sends only to yourself.", "RESEND_API_KEY, EMAIL_FROM", "Free for a small number, plus the domain"],
    ["5. Apple", "Needed for the App Store: an app with Google sign-in must also offer a private one, such as Apple’s.", "APPLE_CLIENT_ID and three more", "$99 a year"]], 1728) + "</div>",
    "Numbers 1 to 3 are enough to let the first customers in. The app shows only the buttons that are set up.", "1 to 3 are enough to begin. The exact clicks are in docs/setup/customers.md.")
slide("testing", "How we know that it works", cards([
    ("The rules", "83 server tests run in about 35 seconds: overlaps, wrong keys, the same press twice, two agents at once, a chat message sent twice.", "green"),
    ("The assistant", "Here a normal test isn’t enough, because an AI doesn’t say the same thing twice. So we have [[evals|evals]]: 71 sentences for the real AI, and a check of the plan.", "orange"),
    ("The sync", "The app’s tests use a pretend server that can be “offline”. A press must wait in the outbox and be sent later.", "blue"),
    ("All parts together", "A test program played Claude and saved a plan. The emulator fetched it, rang and sent my press back. Then I looked into the tables. Still to try: your own Claude.", "yellow"),
    ("The ring", "In an Android emulator it rang with the screen off and the app closed, until I pressed Done. The screen also lit up by itself. Still to try on a phone: locked screen, silent mode, voice.", "coral"),
    ("The bad days", "I switched the server off and pressed Done. The press waited on the phone and arrived when the server came back. The alarm also rang after a restart.", "teal")]),
    "The ring still needs a real phone.")
slide("libraries", "Every library on the server", '<div class="cols">' + table([("Library", 330, "teal"), ("The problem it solves", 760, ""), ("Where to see it", 300, ""), ("Runs on", 338, "")], [
    ["FastAPI + Uvicorn", "Connects an address to a function, and listens to the network", "[[p-fastapi|@app.get()]]", "Server"],
    ["Pydantic", "Refuses data with the wrong shape", "[[p-pydantic|BaseModel]]", "Server"],
    ["MCP SDK", "Speaks Claude’s tool language for us", "[[p-tool|@mcp.tool()]]", "Server"],
    ["SQLAlchemy", "Turns rows into Python objects", "[[orm|the idea]]", "Server"],
    ["Alembic", "Changes tables that are already in use", "[[migrations|the idea]]", "Server"],
    ["pgvector", "Stores and compares lists of numbers in Postgres", "[[p-pgvector|cosine_distance()]]", "Server"],
    ["ONNX Runtime, tokenizers", "Run the small model that turns texts into numbers", "[[p-onnx|run()]]", "Server"],
    ["httpx", "Sends a request and reads the reply bit by bit", "[[p-httpx|stream()]]", "Server"],
    ["Claude Code", "Runs the agent loop with my subscription", "[[p-claude|claude --print]]", "Runner"],
    ["anthropic", "Talks to Claude’s paid API", "[[p-messages|messages.stream()]]", "Server"],
    ["PyJWT", "Checks the signed notes of Google and Apple", "[[p-jwt|jwt.decode()]]", "Server"]], 1728) + "</div>",
    "The libraries of the app are on the next slide.")
slide("libraries-phone", "Every library in the app", '<div class="cols">' + table([("Library", 330, "teal"), ("The problem it solves", 760, ""), ("Where to see it", 300, ""), ("Runs on", 338, "")], [
    ["expo-web-browser", "Opens Google’s page and comes back", "[[p-browser|openAuthSessionAsync()]]", "Phone"],
    ["React Native + Expo", "One app for both phones", "[[p-react|useState()]]", "Phone"],
    ["expo-sqlite", "A small database inside the app", "[[p-sqlite|getAllAsync()]]", "Phone"],
    ["expo-background-task", "Syncs while the app is closed", "[[p-background|registerTaskAsync()]]", "Phone"],
    ["expo-speech, expo-speech-recognition", "The phone’s own voice and ears, when ours aren’t there", "[[p-speech|speak()]], [[p-ears|start()]]", "Phone"],
    ["sherpa-onnx", "Runs all speech models on the phone, without internet", "[[p-kws|KeywordSpotter]], [[p-recognizer|ears]], [[p-tts|voice]]", "Phone"],
    ["React Native Skia", "Bends the photo behind the glass", "[[p-shader|RuntimeEffect]]", "Phone"],
    ["AlarmManager, AlarmKit", "Ring at the exact time", "[[p-alarm|Android]], [[p-alarmkit|iPhone]]", "Part of the phone"]], 1728) + "</div>",
    "Smaller ones: expo-image-picker opens my photos, expo-file-system saves the one I pick, expo-secure-store keeps my key encrypted, expo-router connects the screens, expo-notifications opens the alarm on older iPhones.")
slide("quiz", "Can you answer these?", cards([
    ("1. The loop", "Who runs the agent loop for a customer, and why not my own subscription?\n[[who-pays|Look it up]]", "yellow"),
    ("2. The lost reply", "The server saved my press, but the reply got lost. Why isn’t it counted twice?\n[[outbox|Look it up]]", "blue"),
    ("3. The two searches", "Why do we search by meaning and by words, and how do we join the two?\n[[rrf|Look it up]]", "orange"),
    ("4. The closed app", "My app is closed at 09:00. Who makes the phone ring?\n[[handover|Look it up]]", "green"),
    ("5. The dangerous yes", "Why does the server ask before a big removal, and not only the prompt?\n[[confirm|Look it up]]", "coral"),
    ("6. The half-saved day", "The server stops in the middle of saving. What does my phone see?\n[[transaction|Look it up]]", "teal")]),
    "If you can explain these six to a friend, you understand this project.", "If you can explain these six to a friend, you understand this project.")
slide("decide", "What you need to decide", '<div class="cols">' + table([("Question", 500, "yellow"), ("What I did unless you say otherwise", 600, ""), ("Why it matters", 628, "")], [
    ["Which iPhone, and which iOS version?", "Both ways are in the app", "Only iOS 26 and newer can ring like the Clock app. It runs on the iPhone 11 and newer."],
    ["Do you want the iPhone app now?", "Android first, to test the ring for free", "Apple’s account costs $99 a year."],
    ["Which timezone?", "Asia/Kolkata", "It decides when “today” begins on the server."],
    ["What counts for a streak?", "70% of the tasks done, not counting breaks", "100% would break the streak on every bad day."],
    ["Should breaks ring too?", "Yes, like every task", "Otherwise I might not notice that a break has started."],
    ["How long is a snooze?", "10 minutes", "It is one number in alarm.tsx."]], 1728) + "</div>"
    + '<div class="cols" style="top:790px"><div class="panel" style="width:1728px">' + p("**One limit for now:** my phone learns about a changed plan when I open the app, and otherwise only now and then. If Claude adds a task that starts soon, it tells me to open the app. A push message can remove this limit later.") + "</div></div>",
    "Say OK to these answers, or change any of them.")
