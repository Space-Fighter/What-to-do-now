from core import *

chapter(1, "ch-system", "System design", "System design means choosing the parts of a program, deciding what each part does, and planning what happens when something breaks. This chapter does that for DayGoof.")

slide("sd-questions", "Five questions that design any system", cards([
    ("1. Who uses it?", "Many customers. Each one uses two programs: an AI (to plan) and a phone (to be reminded and to talk). So the server needs two doors, and must keep the customers apart.", "green"),
    ("2. What must it remember?", "Plans, the buttons I press, our chat, and what it knows about me. So we need a database.", "blue"),
    ("3. Where does each thing run?", "Thinking runs in Claude’s models. Rules and storage run on my server. Ringing runs on my phone.", "yellow"),
    ("4. What if a part fails?", "The internet will fail sometimes. So the phone keeps its own copy and can ring without anyone’s help.", "coral"),
    ("5. What if it grows?", "From ten customers to thousands. So the server keeps nothing in its own memory, and we can add more copies of it.", "orange"),
    ("The answer to all five", "Those answers are the design. Every file in this project exists because of one of them.", "teal")]),
    "You can use the same five questions for any project, not only this one.")

slide("client-server", "Client, server, database: like a restaurant", dia({
    "c1": (0, 60, 400, 130, "**Client: Claude**\nasks to save a plan", "yellow"),
    "c2": (0, 300, 400, 130, "**Client: my phone**\nasks for the plan", "blue"),
    "s": (664, 180, 400, 130, "**Server**\nchecks and decides", "teal"),
    "d": (1328, 180, 400, 130, "**Database**\nremembers", "orange")},
    [("c1", "r", "s", "l:0.3", "request", {"at": (450, 90), "w": 160}), ("c2", "r", "s", "l:0.7", "request", {"at": (450, 372), "w": 160}),
     ("s", "r", "d", "l", "SQL", {"head": "both"})],
    [(0, 490, 520, "**A client** is a program that asks. In a restaurant it is the customer. It never walks into the kitchen."),
     (604, 490, 520, "**A server** is a program that waits for requests and answers them. It is the waiter: it checks the order and says no to a bad one."),
     (1208, 490, 520, "**A database** is a program that stores data safely. It is the kitchen store: only the staff may enter."),
     (0, 720, 1728, "**An API is the menu:** the exact list of things a client may ask for. **An endpoint is one line on that menu**, such as GET /v1/sync. Our API has seven addresses for the plan, the chat and the memory, nine for signing in, and one for the AI, /mcp, with 17 tools behind it.")]),
    "Clients never touch the database directly. That way every rule is checked in one place, the server.")


def board(sid, name, title, foot, notes):
    slide(sid, title, picture(name, 96, 140, 1728, 860, title), notes, foot)


board("d-system-overview", "system-overview", "DayGoof: the whole system", "Follow 1 to 7. Dashed arrow: sent in the background and retried. Click a tag to see its code.",
      "I talk to Claude, in its own app or inside DayGoof. The plan lands on my server. My phone copies it, rings, speaks, and reports what I did.")

slide("walk", "The seven steps, one by one", '<div class="cols">' + table([("Step", 100, "yellow"), ("What happens", 830, ""), ("What travels", 798, "")], [
    ["1", "I tell Claude about my day in its own app.", "My words: “college until 1, then LeetCode”"],
    ["2", "Claude works out a plan and calls the set_schedule tool on my server.", "The date and a list of tasks with start and end times"],
    ["3", "My phone asks the server if the plan changed, and copies it. This is called syncing.", "The version number the phone has, then the new tasks"],
    ["4", "At 09:00 the phone wakes up by itself. It rings, then speaks the task.", "Nothing. This works without internet"],
    ["5", "I press Done, Snooze or Skip.", "One button press, saved on the phone first"],
    ["6", "The phone sends the press to the server, which stores it in progress_log.", "The task’s id, which button, and the time"],
    ["7", "Or I talk inside DayGoof. The server asks a Claude model, which uses the same tools.", "My message, then the answer word by word"]], 1728) + "</div>",
    "Compare each row with the same number on the diagram before this slide.", "Compare each row with the same number on the [[d-system-overview|overview diagram]].")

slide("stateless", "Principle 1: a stateless server", dia({
    "u1": (0, 40, 300, 100, "Request A", "blue"), "u2": (0, 200, 300, 100, "Request B", "blue"), "u3": (0, 360, 300, 100, "Request C", "blue"),
    "s1": (640, 40, 380, 100, "**Copy 1** of our server", "teal"), "s2": (640, 200, 380, 100, "**Copy 2** of our server", "teal"), "s3": (640, 360, 380, 100, "**Copy 3** of our server", "teal"),
    "d": (1360, 180, 368, 140, "**Database**\nthe only memory", "orange")},
    [("u1", "r", "s1", "l", ""), ("u2", "r", "s2", "l", ""), ("u3", "r", "s3", "l", ""),
     ("s1", "r", "d", "t", ""), ("s2", "r", "d", "l", ""), ("s3", "r", "d", "b", "")],
    [(0, 520, 820, "**State** is anything a program remembers. A **stateless** server remembers nothing between two requests. It reads what it needs from the database, answers, and forgets."),
     (908, 520, 820, "**Why it matters:** any copy can answer any request. If 1,000 people arrive, we start more copies. If one copy crashes, nothing is lost."),
     (0, 730, 820, "**What would go wrong otherwise:** if copy 1 kept my plan in its own memory, copy 2 would tell my phone that I have no plan."),
     (908, 730, 820, "**In our code:** the plan is always read from the database. Three small things are kept in memory: the [[turn-key|one-message keys]], the [[bucket|request limits]] and good keys for 60 seconds. Several copies would share them in Redis.")]),
    "This is called horizontal scaling: adding more machines instead of buying a bigger one.")

slide("local-first", "Principle 2: local first", dia({
    "sc": (0, 90, 380, 130, "**Screens**\nToday, History", "blue"), "al": (0, 330, 380, 130, "**Alarms**\nring on time", "coral"),
    "db": (640, 210, 400, 130, "**Database on the phone**\nmy own copy", "orange"),
    "sv": (1348, 210, 380, 130, "**Server**\nthe true copy", "teal")},
    [("sc", "r", "db", "t", "reads"), ("al", "r", "db", "b", ""), ("db", "r", "sv", "l", "sync, when there is\ninternet", {"dash": 1, "head": "both"})],
    [(0, 540, 820, "**The idea:** the app never waits for the internet. Everything I see and hear comes from a copy inside the phone."),
     (908, 540, 820, "**Why:** reading from the phone takes a few milliseconds. Asking a server takes far longer, and in a basement it never finishes."),
     (0, 730, 820, "**The cost:** two copies can disagree for a while. If Claude changes the plan, my phone shows the old one until the next sync."),
     (908, 730, 820, "**In our code:** [[A1|database.ts]] is the copy, and [[A3|sync.ts]] keeps it up to date.")]),
    "Two copies that disagree for a short time and then match again is called eventual consistency.")

board("d-mcp-server", "mcp-server", "Inside the server", "Every request is checked first (red box). Both doors then use the same rules (green boxes).",
      "Two doors, one set of rules. The left side shows who calls, the middle is our code, the right side is storage and the AI.")
board("d-phone-app", "phone-app", "Inside the phone app", "Left: what I see. Middle: the copy of my plan. Right: the ringing, and the listening for “Okay DayGoof”.",
      "The groups only meet in the middle. That keeps the alarm independent of the screens and of the internet.")

slide("failures", "What if something breaks?", '<div class="cols">' + table([("What breaks", 470, "coral"), ("What I notice", 560, ""), ("How it recovers", 698, "")], [
    ["No internet", "“Last synced 2 hours ago”. Alarms ring as normal.", "The phone tries again by itself, waiting longer each time."],
    ["The server sends an error", "The same as no internet.", "My button presses stay on the phone until the server confirms them."],
    ["The AI can’t be reached, or today’s room is used up", "The assistant says so. Alarms ring as normal.", "Short commands such as “skip” still work, because they need no AI."],
    ["The AI sends a bad plan", "Nothing. The old plan is untouched.", "The server says what is wrong, and the AI corrects it."],
    ["The phone restarts", "Nothing.", "Android: BootReceiver sets every alarm again. iPhone: the system keeps them."],
    ["The voice fails", "The ringtone keeps playing, and the task is on the screen.", "The alarm never depends on the voice."],
    ["I force-stop the app on Android", "**No alarms ring.** Android cancels them, and no app can prevent it.", "Opening the app sets them again."],
    ["Oracle stops my free machine", "“Last synced yesterday”. Alarms that are already set still ring.", "I start the machine again. The plan is safe at Neon."]], 1728) + "</div>",
    "A good design decides these answers before they happen.")

slide("growth", "What changes when it grows", '<div class="cols">' + table([("Users", 260, "yellow"), ("What becomes a problem", 640, ""), ("What we change", 828, "")], [
    ["1 to 100", "Nothing. One small server and one database can do this. Each customer signs in, and each has [[d-cost-guard|a limit]] for the AI.", "Nothing."],
    ["Hundreds", "The free server is too small. If it stops, everybody waits. And phones learn about a changed plan too late.", "A paid server that never sleeps, two copies of it, and a push message that tells the phone to sync now."],
    ["Thousands", "One database answers every question, and progress_log becomes very long. One server program holds the one-message keys.", "Extra read-only copies of the database, progress_log split by month, and the keys in Redis, so several servers can share them."]], 1728) + "</div>"
    + f'<div class="cols" style="top:700px"><div class="panel" style="width:1728px">{p("**What doesn’t change:** the files, the tools and the tables. The plan lives only in the database, each table that needs an owner stores user_id, and the phone only downloads changes. Those three choices cost little now and save a rewrite later.")}</div></div>',
    "Designing for thousands on day one would be a waste. Knowing what would change is enough.")

slide("choices", "What we chose, and what it costs", '<div class="cols">' + table([("We chose", 400, "green"), ("Instead of", 360, ""), ("Because", 500, ""), ("The cost", 468, "")], [
    ["React Native + Expo", "Two separate apps", "One app works on iPhone and Android.", "The ringing still has to be written twice"],
    ["Python + FastAPI", "TypeScript", "It is the language you know best.", "Two languages in one project"],
    ["SQLAlchemy", "Writing SQL by hand", "It is common in companies, and rows become Python objects.", "One more library to learn"],
    ["Oracle’s free machine", "Render’s free server", "It is always on. Render’s free server falls asleep.", "You look after the machine yourself"],
    ["Neon Postgres", "A database on the same machine", "The plan survives if Oracle stops the machine.", "The first question after a pause is slow, because Neon wakes up"],
    ["Google, Apple and email codes", "Passwords", "I store no secrets of my customers.", "We depend on Google, Apple and the email service"],
    ["Claude’s paid API for customers", "My own subscription", "Anthropic’s rules demand it. My subscription is only for me.", "Each message costs a little, so there are limits"],
    ["pgvector in our Postgres", "A separate vector database", "One place for all data. Deleting a text can’t be forgotten in the other one.", "Slower with millions of pieces"],
    ["The phone’s own voice", "A paid voice service", "It is free, private, and works offline.", "It sounds as good as the voices installed"]], 1728) + "</div>",
    "Every choice has a cost. If someone can’t name the cost of a choice, they haven’t finished thinking about it.")
