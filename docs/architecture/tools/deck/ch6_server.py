from kinds import *

chapter(5, "ch-server", "The server, file by file", "First the idea behind each file, then the library function with every parameter, then the file itself, then its important code.")

slide("ts-basics", "Seven words of programming you need first", cols(
    col(900, code([(1, "const title = 'LeetCode';"), (None, ""), (2, "const block = { start: '09:00', end: '10:30' };"), (3, "const blocks = [block, otherBlock];"), (None, ""),
                   (4, "function minutes(block: Block): number {"), (5, "  if (block.end < block.start) {"), (6, "    throw new Error('end is before start');"), (None, "  }"), (None, "  return toNumber(block.end) - toNumber(block.start);"), (None, "}"), (None, ""),
                   (7, "const rows = await sql`select title from blocks`;")], 900)),
    col(772, sec("What the numbers mean", ["**A variable** gives a value a name.", "**An object** groups facts that belong together. block.start is 09:00.", "**A list** (array) holds many values in order.", "**A function** is a recipe with a name. It takes a Block and gives back a number.", "**A condition:** do this only if it is true.", "**An error** stops the function and tells the caller what is wrong.", "**await** means: wait for a slow answer, here from the database, and let other work run meanwhile."], "yellow", first=True, numbered=True),
        sec("What is TypeScript?", "JavaScript with types. `block: Block` says which kind of value is allowed, so many mistakes show up before the program runs.", "blue"))),
    "The server is written in TypeScript. The phone app is written in Kotlin, which has the same seven ideas.")

file_slide("src/schemas.ts")
params("p-zod", "The library: zod, which checks data", "**The idea:** you describe the correct shape once. zod then checks any value against it, and either gives the value back or explains what is wrong.",
       "const Block = z.object({ title: z.string().min(1).max(120) })\n               .refine(b => b.end > b.start, 'end must be after start');\n\nconst plan = SetScheduleInput.parse(whatClaudeSent);",
       [["z.object(shape)", "Describes an object with named fields.", "A list of fields, each with its own rule."],
        [".min(n), .max(n)", "Sets the shortest and longest allowed text. For a list, the fewest and most items.", "A whole number, such as 120."],
        [".optional()", "Says that this field may be missing.", "Nothing."],
        [".refine(test, message)", "Adds your own rule, for things zod doesn’t know, such as “end after start”.", "A function that answers true or false, and the text to show when it is false."],
        [".parse(value)", "Runs the check. Returns the clean value, or throws an error that lists each problem.", "Any value, usually data from outside."]],
       foot="The MCP library calls the check for us, because we give it the schema as inputSchema. See [[p-tool|registerTool]].")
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
file_slide("src/auth.ts")
params("p-digest", "The function: crypto.subtle.digest()", "**What it is:** the hash function that is built into Cloudflare, Node and every browser. We install nothing.",
       "const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(token));",
       [["algorithm", "Chooses which scrambler to use.", "A name. We use 'SHA-256', which gives 256 bits (32 bytes)."],
        ["data", "The thing to scramble.", "Bytes, not text. `new TextEncoder().encode(token)` turns text into bytes."],
        ["what it returns", "The fingerprint, as 32 raw bytes.", "A promise, so we write await. Then we turn the bytes into letters and digits (hex) to store them."]],
       "**Why hex gives 64 letters:** one byte is 8 bits and becomes two hex letters, so 32 bytes become 64 letters.")
code_slide("S3")

slide("pooling", "Idea: connection pooling", dia({
    "r1": (0, 20, 300, 90, "Request 1", "blue"), "r2": (0, 150, 300, 90, "Request 2", "blue"), "r3": (0, 280, 300, 90, "Request 3", "blue"),
    "h": (660, 90, 440, 210, "**Hyperdrive**\nkeeps connections open\nand lends them out", "green"), "d": (1428, 130, 300, 130, "**Postgres**\nin another city", "orange")},
    [("r1", "r", "h", "l:0.2", "", {"route": "elbow"}), ("r2", "r", "h", "l", ""), ("r3", "r", "h", "l:0.8", "", {"route": "elbow"}), ("h", "r:0.3", "d", "l:0.25", "", {"route": "straight", "head": "none"}), ("h", "r:0.6", "d", "l:0.7", "", {"route": "straight", "head": "none"})],
    [(0, 450, 820, "**Opening a connection is slow.** The two computers greet each other, agree on encryption and check the password. That takes several trips across the network before the first question."),
     (908, 450, 820, "**A pool** keeps a few connections open and lends one to each request, like taxis waiting at a station."),
     (0, 680, 820, "**Why we need it:** our server is stateless, so it can’t keep a connection for the next request. Hyperdrive, a Cloudflare service, keeps them for us."),
     (908, 680, 820, "**One setting to know:** Hyperdrive also remembers answers for up to 60 seconds. We switch that off, or Claude could save a plan and then read the old one.")]),
    "Pooling makes the database faster to reach. It doesn’t make the question itself faster; an index does that.")
file_slide("src/db.ts + wrangler.jsonc")
params("p-postgres", "The function: postgres()", "**The library:** Postgres.js. You give it an address and get back a function, which we name sql. Values inside ${ } are sent separately from the command.",
       "const sql = postgres(env.HYPERDRIVE.connectionString, { max: 5, fetch_types: false });\nconst rows = await sql`select title from blocks where schedule_id = ${dayId}`;",
       [["connectionString", "Says where the database is and how to log in.", "A text that starts with postgres://. Hyperdrive gives it to us, so it is never in our code."],
        ["max", "The most connections this copy may use at once.", "A number. We use 5, because Cloudflare limits how many a request may open."],
        ["fetch_types", "Whether to ask the database for its list of special types first.", "true or false. We use false, because we don’t need them and it saves one trip."],
        ["${dayId}", "A value for the question.", "Any value. It can never run as a command, which prevents **SQL injection**, a classic attack."]])
code_slide("S4")

file_slide("src/index.ts")
params("p-hono", "The library: Hono, which connects addresses to functions", "**The idea is called routing.** A table in the program says: for this method and this address, run that function.",
       "app.get('/v1/sync', async (c) => {\n  return c.json({ days }, 200, { ETag: etag });\n});",
       [["path", "The address to listen on.", "A text such as '/v1/sync'."],
        ["handler", "The function to run when a request arrives.", "A function with one input, c, called the context."],
        ["c.req.query(name)", "Reads a detail after the ? in the address.", "The name, such as 'from'. Gives back a text, or nothing."],
        ["c.req.header(name)", "Reads a header of the request.", "The name, such as 'If-None-Match'."],
        ["c.json(data, status, headers)", "Sends the reply.", "The data, a status code such as 200, and extra headers."]])
code_slide("S5")

file_slide("src/planner.ts")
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
     (0, 700, 820, "**Two agents at once:** the first one to change the day’s row locks it, and the second waits. They take turns and never mix."),
     (908, 700, 820, "**The usual example** is a bank transfer: taking money from one account and adding it to another must never happen only halfway.")]),
    "Databases promise four things, known as ACID: atomic, consistent, isolated and durable. This slide shows the first and the third.")
params("p-begin", "The function: sql.begin()", "**What it does:** starts a transaction, runs your function inside it, then commits. If your function throws an error, it rolls back.",
       "const saved = await sql.begin(async (tx) => {\n  const [day] = await tx`insert into schedules ... returning id, version`;\n  await tx`insert into blocks ${tx(rows)}`;\n  return day;\n});",
       [["the function", "Holds all the steps that belong together.", "An async function. What it returns becomes the result of sql.begin()."],
        ["tx", "Works like sql, but inside this transaction. If you use sql by mistake, that step is **not** protected.", "Postgres.js gives it to your function."],
        ["tx(rows)", "Writes a list of objects as many rows in one command.", "A list of objects whose names match the column names."],
        ["returning", "A part of SQL: gives back columns of the row that was just written.", "Column names. Here the id and the new version."]])
code_slide("S7")
slide("joins", "Idea: a join puts two tables side by side", '<div class="cols">'
      + f'<div class="col" style="width:520px">{sec("blocks", [], "orange", first=True)}{table([("id", 180, "mono"), ("title", 340, "")], [["a88d", "Two array problems"], ["b1f3", "Fix the login bug"]], 520)}</div>'
      + f'<div class="col" style="width:460px">{sec("progress_log", [], "orange", first=True)}{table([("block_id", 230, "mono"), ("action", 230, "mono")], [["a88d", "snooze"], ["a88d", "done"]], 460)}</div>'
      + f'<div class="col" style="width:636px">{sec("The result", [], "green", first=True)}{table([("title", 380, ""), ("status", 256, "mono")], [["Two array problems", "done"], ["Fix the login bug", "no_answer"]], 636)}</div></div>'
      + dia({}, (), [(0, 340, 820, "**join** matches rows by an id: every press with block_id a88d belongs to the task with id a88d."),
                     (908, 340, 820, "**left join** keeps a task even if no press matches. Without the word left, “Fix the login bug” would vanish from the list."),
                     (0, 540, 820, "**lateral** means: run this small search once for each task. Ours finds the newest Done or Skip, so “snooze, done” becomes done."),
                     (908, 540, 820, "**An empty match** gives NULL, which means “no value”. Our code then writes no_answer in its place.")]),
      "Most questions you will ever ask a database are a join plus a filter.", "Next: [[S8|the query in the code]].")
code_slide("S8")

file_slide("src/tools.ts")
params("p-tool", "The function: registerTool()", "**The library:** the official MCP SDK. registerTool() adds one action to the list that Claude sees. This is our side of the [[agent-loop|agent loop]].",
       "server.registerTool('set_schedule',\n  { description: 'Replace the plan for one day. ...', inputSchema: SetScheduleInput },\n  async ({ date, blocks }) => ({ content: [{ type: 'text', text: '...' }] }));",
       [["name", "The name Claude writes when it wants this tool.", "A short text without spaces: 'set_schedule'."],
        ["description", "Tells Claude what the tool does and when to use it. Claude decides from this text.", "One or two clear sentences."],
        ["inputSchema", "Says which inputs the tool needs. The library sends it to Claude, and later checks what Claude sends.", "A zod object, such as SetScheduleInput."],
        ["handler", "The function that does the work.", "An async function. It receives the checked input."],
        ["content (returned)", "What Claude reads as the result, in the observe step.", "A list of pieces, each with a type and a text."]],
       foot="The numbers on the [[tool-call|tool call]] slide show the same three messages from Claude’s side.")
params("p-handler", "The function: createMcpHandler()", "**What it does:** speaks the MCP language, so we don’t have to. It reads the request, finds the tool, checks the input, runs our function and writes the reply.",
       "const handler = createMcpHandler(() => buildServer(sql, userId));\nreturn handler.fetch(c.req.raw);",
       [["factory", "Builds the server with its tools. It is a function, not a finished server, so each request can get a fresh one. That is what keeps us **stateless**.", "A function that returns an McpServer."],
        ["handler.fetch(request)", "Handles one request and gives back one reply.", "The raw request. In Hono that is c.req.raw."],
        ["userId (ours)", "We pass it into buildServer(), so every tool already knows whose plan it works on. Claude can’t choose another person.", "The id that requireToken() returned."]],
       "**Streamable HTTP** is the name of the way MCP messages travel here: normal web requests to one address, with an answer that can arrive in pieces.")
code_slide("S9")
file_slide("scripts/create-tokens.ts")
