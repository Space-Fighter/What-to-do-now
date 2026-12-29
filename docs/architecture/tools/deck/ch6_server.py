from kinds import *

chapter(5, "ch-server", "The server, file by file", "For each file: the idea behind it, what the file does, the library function with every parameter, and the important code.")

slide("models-schemas", "Idea: one task, two classes", dia({
    "in": (0, 60, 480, 270, "**BlockIn** (schemas.py)\nwhat Claude may send\n\nstart, end, title,\ncategory, notes", "yellow"),
    "db": (624, 60, 480, 270, "**Block** (models.py)\nhow it is stored\n\n+ id, schedule_id,\ndeleted_at", "orange"),
    "out": (1248, 60, 480, 270, "**BlockOut** (schemas.py)\nwhat we send out\n\nid, times, title,\ncategory, notes, status", "teal")},
    [("in", "r", "db", "l", "checked"), ("db", "r", "out", "l", "chosen")],
    [(0, 390, 820, "**A database model** describes storage. It has every column, also those that nobody outside should see."),
     (908, 390, 820, "**An API schema** describes a message. It has only what travels, and rules such as “at most 120 letters”."),
     (0, 580, 820, "**Why not one class for both?** Then a new secret column would be sent to everyone by accident. And Claude could fill in fields that are none of its business, such as deleted_at."),
     (908, 580, 820, "**The cost:** a few lines are written twice. The gain: I can change a table without changing what the phone receives."),
     (0, 800, 1728, "**SQLModel** joins the two into one class. That is shorter, but it hides this difference, and you wanted to learn both.")]),
    "Models are for Postgres, schemas are for people and programs outside.")
file_slide("f-schemas")
params("p-pydantic", "The library: Pydantic, which checks data", "**The idea:** you describe the correct shape once, as a class. Pydantic checks each value against it, and either gives you an object or explains what is wrong.",
       'class BlockIn(BaseModel):\n    title: str = Field(min_length=1, max_length=120)\n    notes: str | None = Field(default=None, max_length=500)',
       [["BaseModel", "Turns a class into a checker. Creating an object runs the check.", "You write it in brackets after the class name."],
        ["min_length, max_length", "The shortest and longest allowed text. For a list: the fewest and most items.", "A whole number, such as 120."],
        ["default", "The value when the field is missing. Without a default, the field must be there.", "Any value, often None."],
        ["pattern", "The text must fit a pattern.", "A regular expression, for example four digits."],
        ["@model_validator(mode='after')", "Your own rule that looks at several fields, such as “end after start”.", "A function that returns self, or raises an error."]],
       foot="FastAPI and the MCP library run these checks for us, before our function starts.")
code_slide("S2")

slide("hashing", "Idea: hashing, a one-way scramble", dia({
    "k": (0, 40, 400, 110, "**Secret key**\n8sK2vQ...", "yellow"), "h": (620, 40, 380, 110, "**SHA-256**\nthe scrambler", "teal"), "o": (1220, 40, 508, 110, "**Hash**\n9b74c98e... (64 letters)", "green"),
    "k2": (0, 260, 400, 110, "**One letter changed**\n8sK2vR...", "coral"), "o2": (1220, 260, 508, 110, "**Completely different**\n41f0a7d2...", "coral")},
    [("k", "r", "h", "l", "easy"), ("h", "r", "o", "l", "easy"), ("k2", "r", "h", "b", "", {"route": "hv"}), ("h", "b:0.8", "o2", "l", "", {"route": "vh"})],
    [(0, 450, 820, "**A hash function** turns any text into a fixed-length fingerprint. The same text always gives the same fingerprint. Going backwards isn’t possible in practice."),
     (908, 450, 820, "**How we use it:** the database stores only the fingerprint. When a key arrives, we make its fingerprint and look for the same one."),
     (0, 660, 820, "**The maths:** SHA-256 has 256 bits, so there are 2²⁵⁶ possible results, a number with 78 digits. Nobody can try them all."),
     (908, 660, 820, "**A fair warning:** this is right for long random keys. For passwords that people choose, use a slow hash such as Argon2, because short words can be guessed quickly.")]),
    "Hashing is not encryption. Encrypted text can be opened with a key; a hash can’t be opened by anyone.", "The letters shown are examples, not real results.")
file_slide("f-auth")
params("p-hashlib", "The function: hashlib.sha256()", "**What it is:** the hash function that comes with Python. We install nothing.",
       "hashlib.sha256(token.encode()).hexdigest()",
       [["token.encode()", "Turns the text into bytes, because the function works with bytes.", "Nothing. It uses the UTF-8 alphabet."],
        ["sha256(bytes)", "Makes the fingerprint: 256 bits, which is 32 bytes.", "The bytes to scramble."],
        ["hexdigest()", "Writes the fingerprint as letters and digits, so we can store it as text.", "Nothing. It gives back 64 characters."]],
       "**Why 64 characters?** One byte is 8 bits and becomes two characters, so 32 bytes become 64.")
code_slide("S3")
slide("key-cache", "Idea: a cache, so we don’t ask twice", dia({
    "r": (0, 60, 340, 120, "**Request**\nwith my key", "blue"), "c": (560, 60, 440, 120, "**checked**\nright in the last 60 seconds?", "green"), "a": (1300, 0, 428, 100, "**yes:** go on at once", "teal"), "d": (1300, 160, 428, 100, "**no:** ask api_tokens", "orange")},
    [("r", "r", "c", "l", ""), ("c", "r:0.3", "a", "l", "", {"route": "elbow"}), ("c", "r:0.7", "d", "l", "", {"route": "elbow"})],
    [(0, 340, 820, "**A cache** keeps an answer for a short time, because the same question will come again soon. Here the question is: whose key is this?"),
     (908, 340, 820, "**What it saves:** one trip to the database for almost every request. One chat message makes several requests, so this adds up."),
     (0, 560, 820, "**What it costs:** the answer may be old. If I switch a key off, it still works for up to 60 seconds."),
     (908, 560, 820, "**How to choose the time:** ask how bad an old answer is. For a lost phone, one minute is acceptable. For a bank, it might not be."),
     (0, 780, 1728, "**The hard part of every cache** is to know when an answer is out of date. We chose the simplest rule: it expires by itself.")]),
    "Caches are everywhere: in the browser, in the processor, and in the AI’s prompt cache.")
slide("bucket", "Idea: a token bucket limits requests", dia({
    "drip": (0, 40, 420, 110, "**Refill**\n10 new ones each minute", "blue"), "b": (640, 40, 440, 110, "**The bucket**\nholds at most 10", "green"), "ok": (1300, 0, 428, 90, "one left: **allowed**", "teal"), "no": (1300, 120, 428, 90, "empty: **status 429**", "coral")},
    [("drip", "r", "b", "l", ""), ("b", "r:0.3", "ok", "l", "", {"route": "elbow"}), ("b", "r:0.7", "no", "l", "", {"route": "elbow"})],
    [(0, 280, 820, "**The danger:** a mistake in the app could send a thousand messages in a minute and use up my whole Claude plan. Or a stranger could try out keys."),
     (908, 280, 820, "**The idea:** every caller has a bucket with some requests in it. Each request takes one out. New ones drip in steadily, until the bucket is full."),
     (0, 490, 820, "**The maths for the chat:** the bucket holds 10 and gets 10 each minute, so one every 6 seconds. I send 10 messages at once: fine. The 11th is refused. After 6 seconds, one more is allowed."),
     (908, 490, 820, "**Why not simply “10 per minute”?** Then somebody could send 10 at 08:59:59 and 10 more at 09:00:00. The bucket has no such edge."),
     (0, 740, 1728, "**Our three limits:** 300 a minute for each internet address, 120 a minute for each key, and 10 chat messages a minute for each person.")]),
    "We don’t need a timer for the refill. We work out how much has dripped in when the next request comes.")
file_slide("f-limits")
code_slide("S22")

slide("py-async", "Idea: one server, many visitors at once", dia({
    "a1": (0, 60, 260, 80, "A: check key", "blue"), "a2": (640, 60, 260, 80, "A: answer", "blue"), "b1": (280, 60, 340, 80, "B: check key", "teal"), "b2": (920, 60, 340, 80, "B: answer", "teal"),
    "w1": (280, 200, 340, 70, "database: A", "gray"), "w2": (640, 200, 260, 70, "database: B", "gray")},
    [],
    [(0, 0, 900, "**One Python program, two requests (A and B)**", "yellow"),
     (0, 340, 820, "**Asking the database takes a few milliseconds.** For a computer that is a very long time. A program that just stands there wastes almost all of it."),
     (908, 340, 820, "**async def** marks a function that may pause. **await** is the place where it pauses: “wake me when the answer is here”. Meanwhile the program serves someone else."),
     (0, 550, 820, "**Like a waiter:** they don't stand in the kitchen until your food is ready. They take the next table's order."),
     (908, 550, 820, "**The rule:** never do slow work without await in such a function, because then everyone waits. That is why we use the async version of SQLAlchemy."),
     (0, 750, 1728, "**The app uses the same two words**, async and await, for the same reason. [[ch-alarm|Chapter 8]] looks at it closely.")]),
    "This is called concurrency: many things are in progress, although only one runs at any moment.")

slide("pooling", "Idea: a pool of open connections", dia({
    "r1": (0, 20, 300, 90, "Request 1", "blue"), "r2": (0, 150, 300, 90, "Request 2", "blue"), "r3": (0, 280, 300, 90, "Request 3", "blue"),
    "h": (660, 90, 440, 210, "**The pool**\n(part of SQLAlchemy)\nkeeps 5 connections open\nand lends them out", "green"), "d": (1428, 130, 300, 130, "**Postgres**\nat Neon", "orange")},
    [("r1", "r", "h", "l:0.2", "", {"route": "elbow"}), ("r2", "r", "h", "l", ""), ("r3", "r", "h", "l:0.8", "", {"route": "elbow"}), ("h", "r:0.3", "d", "l:0.25", "", {"route": "straight", "head": "none"}), ("h", "r:0.6", "d", "l:0.7", "", {"route": "straight", "head": "none"})],
    [(0, 450, 820, "**Opening a connection is slow.** The two computers greet each other, agree on encryption and check the password. That takes several trips across the network before the first question."),
     (908, 450, 820, "**A pool** keeps a few connections open and lends one to each request, like taxis waiting at a station."),
     (0, 680, 820, "**What if all five are busy?** The sixth request waits until one comes back. Too many connections would slow the database down for everyone."),
     (908, 680, 820, "**Isn’t our server stateless?** Yes. Connections are only a tool. Nothing about my plan is kept in them.")]),
    "Pooling makes the database faster to reach. It doesn’t make the question itself faster; an index does that.")
slide("session", "Idea: a session is a shopping basket", dia({
    "o": (0, 60, 360, 120, "**Open**\nan empty basket", "gray"), "c": (456, 60, 360, 120, "**Read and change**\nobjects in the basket", "teal"), "f": (912, 60, 360, 120, "**Flush**\nsend the changes", "yellow"), "e": (1368, 60, 360, 120, "**Commit**\npay: it is now real", "green")},
    [("o", "r", "c", "l", ""), ("c", "r", "f", "l", ""), ("f", "r", "e", "l", "")],
    [(0, 240, 820, "**A session** holds the objects of one piece of work. It knows which ones I changed: `block.title = “Graphs”` is enough, and SQLAlchemy writes the update by itself."),
     (908, 240, 820, "**session.add(...)** puts a new object into the basket. Nothing is stored yet."),
     (0, 470, 820, "**Flush** happens by itself, before the next question or at the end. The database knows the changes then, but other visitors can't see them yet."),
     (908, 470, 820, "**Commit** makes them final. If an error happens before that, everything in the basket is put back."),
     (0, 700, 1728, "**One request, one session.** `async with Session.begin() as session:` opens the basket, commits at the end, and puts everything back after an error. You will see this line in every tool.")]),
    "Never share one session between two requests: their changes would mix.")
file_slide("f-db")
params("p-engine", "The function: create_async_engine()", "**What it does:** prepares the way to the database, with a pool of connections. We create one engine when the program starts.",
       'create_async_engine(url, pool_size=5, pool_pre_ping=True, connect_args={"ssl": True})',
       [["url", "Where the database is, how to log in, and which driver to use.", "postgresql+asyncpg://user:password@address/name"],
        ["pool_size", "How many connections stay open.", "A whole number. 5 is plenty for one person."],
        ["pool_pre_ping", "Sends a tiny test before using a connection. Neon falls asleep when nobody uses it, and old connections die.", "True or False."],
        ["connect_args", "Extra settings for the driver.", "Named values. `ssl` switches encryption on."],
        ["expire_on_commit (Session)", "Whether objects must be read again after saving. We say no, because we still want to answer with them.", "True or False."]],
       "**asyncpg** is the driver: it carries the messages to Postgres. You never call it yourself.")
code_slide("S4")

file_slide("f-main")
params("p-fastapi", "The library: FastAPI, which connects addresses to functions", "**The idea is called routing:** for this method and this address, run that function. FastAPI fills in its inputs and checks them.",
       '@app.get("/v1/history")\nasync def history(days: Annotated[int, Query(ge=1, le=366)] = 90,\n                  authorization: Annotated[str | None, Header()] = None):',
       [["@app.get(path)", "Runs the function below for GET requests to this address. @app.post does the same for POST.", "The address as a text."],
        ["Query(...)", "This input comes from the part after the ? in the address.", "Rules such as ge=1 (at least 1) and le=366 (at most 366). alias gives another name."],
        ["Header()", "This input comes from a header.", "Nothing. The name of the input is the name of the header."],
        ["answers: list[Answer]", "A Pydantic class as a type: this input is the body of the request, and it is checked.", "Any schema."],
        ["return", "Whatever we return is turned into JSON.", "A dict, a list, or a ready Response."]],
       "**Annotated[type, details]** is Python’s way to attach extra facts to a type.", foot="**Uvicorn** is the program that listens to the network and hands each request to FastAPI.")
code_slide("S5")

file_slide("f-planner")
slide("sweep", "Idea: finding overlaps by sorting", dia({
    "l1": (180, 60, 600, 70, "LeetCode  09:00 to 10:30", "blue"), "l2": (580, 160, 400, 70, "Striver  10:00 to 11:00", "coral"), "l3": (980, 260, 400, 70, "GitHub  11:00 to 12:00", "green")},
    [], [(0, 78, 170, "1st", "gray"), (0, 178, 170, "2nd", "gray"), (0, 278, 170, "3rd", "gray"),
         (1010, 170, 700, "10:00 is before 10:30: **they overlap**", "coral"), (1410, 270, 318, "starts at 11:00: fine", "green"),
         (0, 400, 820, "**Step 1:** sort the tasks by start time.\n**Step 2:** compare each task with the one before it. If it starts before the other ends, they clash."),
         (908, 400, 820, "**Why neighbours are enough:** after sorting, if task 3 started before task 1 ended, then task 2 did too. So a neighbour always shows the first clash."),
         (0, 640, 820, "**The maths:** comparing every pair of 40 tasks takes 40 × 39 ÷ 2 = 780 checks. After sorting, 39 checks are enough. In general O(n²) becomes O(n log n)."),
         (908, 640, 820, "**You know this one:** it is LeetCode 252, Meeting Rooms. The same solution runs in our server.")]),
    "This is a good example of an algorithm from practice doing real work in a product.")
code_slide("S6")
slide("transaction", "Idea: a transaction, all or nothing", dia({
    "b": (0, 60, 250, 120, "**begin**", "gray"), "a1": (350, 60, 300, 120, "version 7 to 8", "orange"), "a2": (750, 60, 300, 120, "hide the old tasks", "orange"), "a3": (1150, 60, 300, 120, "add the new tasks", "orange"), "c": (1548, 60, 180, 120, "**commit**", "green"),
    "r": (750, 320, 700, 100, "**rollback:** everything is as it was before", "coral")},
    [("b", "r", "a1", "l", ""), ("a1", "r", "a2", "l", ""), ("a2", "r", "a3", "l", ""), ("a3", "r", "c", "l", ""), ("a3", "b", "r", "t:0.786", "if anything fails")],
    [(0, 490, 820, "**The danger:** suppose the server stops after hiding the old tasks but before adding the new ones. My day would be empty."),
     (908, 490, 820, "**A transaction** groups the steps. The database shows the result to others only after **commit**. If any step fails, it undoes all of them."),
     (0, 700, 820, "**Two agents at once:** the first one to change the day’s row locks it, and the second waits. They take turns and never mix. A test of ours checks this."),
     (908, 700, 820, "**The usual example** is a bank transfer: taking money from one account and adding it to another must never happen only halfway.")]),
    "Databases promise four things, known as ACID: atomic, consistent, isolated and durable. This slide shows the first and the third.")
slide("optimistic", "Idea: optimistic locking", dia({
    "a": (0, 40, 400, 110, "**Claude’s app**\nreads version 7", "yellow"), "b": (0, 330, 400, 110, "**Chat in DayPilot**\nreads version 7 too", "blue"),
    "a2": (664, 40, 440, 110, "saves, “I read 7”", "green"), "b2": (664, 330, 440, 110, "saves, “I read 7”", "coral"),
    "d1": (1328, 40, 400, 110, "**7 is right**\nnow it is version 8", "teal"), "d2": (1328, 330, 400, 110, "**It is 8 already**\nnothing is saved", "coral")},
    [("a", "r", "a2", "l", ""), ("a2", "r", "d1", "l", ""), ("b", "r", "b2", "l", ""), ("b2", "r", "d2", "l", "a moment later")],
    [(0, 500, 820, "**The danger is called a lost update.** Two programs read the same day, and both write it back. The second one would erase what the first one changed, and nobody would notice."),
     (908, 500, 820, "**The solution:** whoever saves must say which version they read. If it isn’t the newest one any more, nothing is saved, and they have to read again."),
     (0, 730, 820, "**Why “optimistic”?** We don’t lock the day while the AI is thinking, because that could take a minute. We hope that nobody else changes it, and check at the end."),
     (908, 730, 820, "**In our code:** this is `expected_version` in the set_schedule tool. The database checks it in the same step in which it saves. See [[S7|S7]].")]),
    "The other way is pessimistic locking: lock first, and let everybody else wait.")
params("p-upsert", "The function: insert().on_conflict_do_update()", "**What it does:** “add this row; if it already exists, change it instead”. People call this an **upsert**: update + insert.",
       'insert(Schedule).values(user_id=user_id, day=day)\n    .on_conflict_do_update(index_elements=["user_id", "day"],\n                           set_={"version": Schedule.version + 1},\n                           where=Schedule.version == expected_version)\n    .returning(Schedule)',
       [["values(...)", "The new row.", "Column names with their values."],
        ["index_elements", "Which columns decide that a row “already exists”. The table must have a unique rule for them.", "A list of column names. Here: one plan per person and day."],
        ["set_", "What to change if it exists.", "Column names with new values. `Schedule.version + 1` is worked out inside the database."],
        ["where", "Change it only if this is true. Here: only if the AI has read the newest version.", "A comparison."],
        ["returning(...)", "Gives back the row that was written, so we don’t have to ask again.", "A class or some columns."],
        ["on_conflict_do_nothing", "The other version: if it exists, leave it alone. We use it for button presses.", "index_elements, as above."]])
code_slide("S7")
slide("n-plus-one", "Idea: the N+1 problem", dia({
    "q1": (0, 60, 330, 80, "get the days", "blue"), "q2": (350, 60, 150, 80, "day 1", "coral"), "q3": (515, 60, 150, 80, "day 2", "coral"), "q4": (680, 60, 150, 80, "day 3", "coral"), "q5": (845, 60, 150, 80, "...", "coral"),
    "s1": (0, 260, 330, 80, "get the days", "blue"), "s2": (350, 260, 645, 80, "all their tasks and presses at once", "green")},
    [], [(0, 0, 1200, "**Careless:** one question for the list, then one more for each day", "coral"), (0, 200, 1200, "**selectinload:** always two questions, for 7 days or for 90", "green"),
         (0, 400, 820, "**What happens:** you load 90 days, and then a loop looks at `day.blocks`. SQLAlchemy would have to fetch the tasks of each day separately. That is 1 + 90 questions."),
         (908, 400, 820, "**Why it is bad:** each question travels to Neon and back. If a trip takes 20 ms, 91 trips take almost 2 seconds. Two trips take 0.04 seconds."),
         (0, 640, 820, "**The fix:** say in advance what you will need. `selectinload(Schedule.blocks)` fetches the tasks of all days in one question, and `joinedload(Block.presses)` brings their presses along."),
         (908, 640, 820, "**A helpful detail:** in async code SQLAlchemy refuses to fetch secretly. It raises an error instead, so we notice the mistake at once."),
         (0, 820, 1728, "It is a very common speed problem in programs that use an ORM.")]),
    "The 20 ms is an example, to show the size of the difference.")
params("p-select", "The function: select()", "**What it does:** builds a question. Nothing is sent until the session runs it.",
       "plans = await session.scalars(\n    select(Schedule).where(Schedule.user_id == user_id)\n    .order_by(Schedule.day).options(selectinload(Schedule.blocks)))",
       [["select(what)", "What I want back.", "A class (whole objects) or columns (single values)."],
        ["where(...)", "Which rows. Several conditions must all be true.", "Comparisons, such as Schedule.user_id == user_id."],
        ["order_by(...)", "In which order.", "Columns. `.desc()` turns the order around."],
        ["options(...)", "What else to load at the same time.", "selectinload(...) with a relationship."],
        ["session.scalars / scalar", "Sends the question. scalars gives many results, scalar gives one, or None.", "The question."]])
code_slide("S8")
slide("undo", "Idea: undo with a copy of the day", dia({
    "a": (0, 60, 400, 130, "**Before**\nLeetCode 13:00\nGym 17:00", "orange"), "c": (0, 330, 400, 110, "**plan_changes**\na copy of all tasks", "green"), "b": (900, 60, 400, 130, "**After**\nLeetCode 13:30\nGym 17:30", "orange"), "u": (900, 330, 400, 110, "“undo”", "blue")},
    [("a", "r", "b", "l", "move everything by 30 minutes"), ("a", "b", "c", "t", "copy first"), ("u", "l", "c", "r", "put the copy back")],
    [(0, 500, 820, "**An AI will sometimes misunderstand me.** That is only bad if it can’t be repaired. So before each change, the server writes down how the day looked."),
     (908, 500, 820, "**Why a copy, and not the opposite change?** The opposite of “move by 30” is easy. The opposite of “plan my day new” isn’t. A copy works for every change."),
     (0, 700, 820, "**One message, several changes:** the copies carry the id of my message. So one “undo” takes back everything that this message did."),
     (908, 700, 820, "**What stays:** a Done that I pressed in the meantime. Undo changes the plan, not what really happened.")]),
    "A day has at most a few dozen tasks, so a copy is small.")
code_slide("S10")
code_slide("S11")

file_slide("f-tools")
params("p-tool", "The decorator: @mcp.tool()", "**The library:** the official MCP SDK. It turns a normal Python function into a tool for an AI. This is our side of the [[agent-loop|agent loop]].",
       '@mcp.tool()\nasync def add_note(text: Annotated[str, Field(max_length=1000)]) -> dict:\n    """Remember something about me that may matter for later plans."""',
       [["the function’s name", "The name Claude writes when it wants this tool.", "Short and clear: add_note."],
        ["the inputs", "Become the schema that Claude receives. What Claude sends is checked against it.", "Names with types, and rules in Field(...)."],
        ["the text in “\"\"\"”", "Tells Claude what the tool does and when to use it. Claude decides from this text.", "One to three clear sentences."],
        ["the return value", "What Claude reads as the result, in the observe step.", "A dict or a list. The library turns it into JSON."],
        ["ToolError", "An error whose words Claude may read. The library hides the text of all other errors, to protect secrets.", "Our PlanError is a ToolError."]],
       foot="The [[tool-call|tool call]] slide shows the same messages from Claude’s side.")
params("p-http", "The function: streamable_http_app()", "**What it does:** speaks the MCP language over normal web requests, so we don’t have to. We attach it to our FastAPI program at /mcp.",
       'claude_door = mcp.streamable_http_app(\n    stateless_http=True, json_response=True, host="0.0.0.0")\napp.mount("/", claude_door)',
       [["stateless_http", "Forget everything after each request. That fits our [[stateless|stateless server]].", "True or False."],
        ["json_response", "Answer with one piece of JSON instead of a stream of pieces. Our answers are short.", "True or False."],
        ["host", "Which addresses may reach it. The library is strict by default and only accepts the own computer.", "“0.0.0.0” means: from everywhere. Caddy and our key guard the door."],
        ["app.mount(path, app)", "Puts one program inside another.", "“/”: everything that FastAPI doesn’t answer goes to the MCP part."]],
       "**Whose plan is it?** The AI never says who I am. The key says it. main.py finds the user and stores the id in current_user, and the tools read it from there.")
code_slide("S9")
file_slide("f-tokens")
