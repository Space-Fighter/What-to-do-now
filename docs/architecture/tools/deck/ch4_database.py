from kinds import *

chapter(3, "ch-db", "The database", "Where everything is remembered: what a table is, how our sixteen tables connect, what every column means, and why we chose them.")

slide("db-basics", "What is a table?", '<div class="cols">' + f'<div class="col" style="width:1728px">{p("A database is a set of tables. A table looks like a sheet in Excel, but with strict rules. This is a small piece of our **blocks** table:")}<div style="height:10px"></div>'
      + table([("id", 230, "mono"), ("schedule_id", 280, "mono"), ("start_time", 280, "mono"), ("title", 560, ""), ("category", 378, "mono")],
              [["a88d17...", "c21e04...", "09:00", "Two array problems", "leetcode"], ["b1f3c0...", "c21e04...", "11:00", "Fix the login bug", "github_project"]], 1728) + "</div></div>"
      + dia({}, (), [(0, 340, 530, "**A row** is one thing. Here, each row is one task."), (599, 340, 530, "**A column** is one fact about every row, such as its start time."), (1198, 340, 530, "**A type** says what a column may hold. start_time takes a time, so “tomorrow” is refused."),
                     (0, 530, 820, "**A primary key** (id) is a name that no other row has. Titles can repeat, ids can’t."),
                     (908, 530, 820, "**A foreign key** (schedule_id) holds the id of a row in another table. Both tasks above hold c21e04, so both belong to the same day."),
                     (0, 700, 1728, "**SQL** is the language for talking to a database: insert adds rows, select reads them, update changes them. Our database program is called Postgres.")], top=230),
      "One-to-many is the most common link: one day has many tasks, so each task stores the id of its day.")

slide("db-map", "How our sixteen tables connect", picture("db-map", 96, 134, 1728, 850, "The sixteen tables and the arrows between them"),
    "Read each arrow as a sentence: one person has many schedules. The table at the arrow’s tip stores the id of the row it belongs to.",
    "Read an arrow as a sentence: “One person has many schedules.” The table at its tip stores the id of the other one.")
slide("db-links", "The arrows in words", dia({}, (), [
    (0, 20, 820, "**users to schedules:** a person has many days. Each day stores the person’s id."),
    (908, 20, 820, "**schedules to blocks:** a day has many tasks. Each task stores the day’s id."),
    (0, 170, 820, "**blocks to progress_log:** a task can have many presses, such as snooze, snooze, done."),
    (908, 170, 820, "**schedules to plan_changes:** each change of a day leaves a copy of how it looked before."),
    (0, 320, 820, "**messages to plan_changes:** one chat message can make several changes. Undo takes all of them back."),
    (908, 320, 820, "**messages to traces:** each of my messages has one trace, which says what the assistant did."),
    (0, 470, 820, "**documents to chunks:** a long text is cut into many pieces, and each piece stores the id of its text."),
    (908, 470, 820, "**facts and commitments** stand alone. They belong only to a person."),
    (0, 590, 820, "**users to identities and usage:** a customer can sign in with Google and Apple, and has one line of costs for each day."),
    (908, 590, 820, "**sign_ins** points to a customer only at the end. **email_codes** points to nobody, because the address may be new."),
    (0, 730, 1728, "**Why not one big table?** Then every task would repeat my name, my timezone and the date. If one copy changed and another didn’t, we wouldn’t know which is right. Storing each fact once is called **normalisation**.")]),
    "Storing each fact once is the main rule of a good table design.", "The next sixteen slides explain every column of every table.")

for i, t in enumerate(TABLES, 1):
    table_slide(t, i)

slide("t-phone", "The phone has its own three small tables", '<div class="cols">' + f'<div class="col" style="width:1728px">' + table([("Table", 180, "blue"), ("What it is for", 560, ""), ("Its columns", 988, "")], [
    ["blocks", "My copy of the plan. The screens and the alarms read it, so they work without internet.", "`id`, `day`, `start`, `end`, `title`, `category` and `notes` mean the same as on the server. `status` is done, skip or empty, so the screen can show a tick."],
    ["outbox", "Button presses that the server hasn’t confirmed yet. Usually it is empty.", "`id` is the name of the press. `block_id` is the task. `action` is done, snooze or skip. `at` is the moment I pressed."],
    ["days", "One line per past day, so History opens at once.", "`day` is the day. `total` is how many tasks it had. `done` is how many I finished. `percent_done` is `done` divided by `total`, as a percentage."]], 1728)
      + p("The phone is not the owner of the plan. If its tables were lost, one sync would bring the plan and the history back. Only presses still in the outbox would be gone.") + "</div></div>",
      "These tables live inside the app and are kept by a small database called SQLite, which is built into every phone.", "The code: [[A1|A1. The phone’s own copy]]")

slide("index", "Idea: an index finds a row without reading them all", dia({
    "q": (0, 20, 420, 90, "Find the tasks of day c21e04", "gray"),
    "r": (840, 20, 300, 90, "before or after **m**?", "blue"),
    "a": (620, 180, 300, 90, "before or after **f**?", "blue"), "b": (1060, 180, 300, 90, "before or after **t**?", "gray"),
    "l1": (480, 340, 250, 90, "**a to e**\nc21e04 is here", "green"), "l2": (810, 340, 250, 90, "f to l", "gray")},
    [("q", "r", "r", "l", "start"), ("r", "b", "a", "t", "", {"color": "green"}), ("r", "b", "b", "t", ""), ("a", "b", "l1", "t", "", {"color": "green"}), ("a", "b", "l2", "t", "")],
    [(0, 490, 820, "**Without an index** the database reads every row to be sure it missed none. With 1,000,000 tasks, that is 1,000,000 checks."),
     (908, 490, 820, "**With an index** it keeps a sorted tree. Each step throws away a large part of what is left, exactly like binary search."),
     (0, 680, 820, "**The maths:** halving 1,000,000 again and again reaches 1 after about 20 steps, because 2²⁰ ≈ 1,000,000. We write this as O(log n), against O(n)."),
     (908, 680, 820, "**The cost:** the index takes space, and every insert must also update it. So we only index columns that we search by.")]),
    "Postgres uses a B-tree: the same idea, but each step splits into hundreds of parts instead of two, so it needs even fewer steps.",
    "The index for tasks is called blocks_by_schedule. [[S1|See it in the code]].")

for n, title, rows in [
    (1, "Why these columns? Part 1: plans", ["**In the code:** save_schedule() raises version, and read_sync() compares it. See [[S7|S7]] and [[S5|S5]].", "**In the code:** the phone turns 09:00 into an exact moment when it sets the alarm. See [[A6|A6]].", "**In the code:** save_schedule() fills in deleted_at instead of erasing. See [[S7|S7]]."]),
    (2, "Why these columns? Part 2: progress", ["**In the code:** answer() makes the id, and save_answer() ignores copies. See [[A3|A3]] and [[S8|S8]].", "**In the code:** the property Block.status picks the newest Done or Skip from all presses. See [[S8|S8]].", "**In the code:** streak() counts it from the list of days each time. See [[A12|A12]]."]),
    (3, "Why these columns? Part 3: safety and growth", ["**In the code:** require_token() scrambles the key before it looks it up. See [[S3|S3]].", "**In the code:** Category in src/schemas.py is the fixed list. See [[S2|S2]].", "**In the code:** the queries that read my plan also check user_id. See [[S8|S8]]."]),
    (4, "Why these columns? Part 4: the assistant", ["**In the code:** remember() copies the day, and undo_change() puts it back. See [[S10|S10]].", "**In the code:** talk() looks for an answer that is already there. See [[S17|S17]].", "**In the code:** search() compares the numbers and checks user_id in one question. See [[S15|S15]]."])]:
    slide(f"why-{n}", title, picture(f"why-{n}", 96, 134, 1728, 520, title) + "".join(
        f'<p class="t" style="position:absolute; left:{96+x}px; top:690px; width:500px">{rich(r)}</p>' for x, r in zip((20, 600, 1180), rows)),
        "Each card says what we chose, why, and what would go wrong without it.")

slide("py-basics", "Eight things in Python that you will see everywhere", cols(
    col(860, code([(1, 'title: str = "LeetCode"'), (2, "notes: str | None = None"), (3, "starts = [b.start for b in blocks]"), (None, ""),
                   (4, "class Block:"), (None, "    title: str"), (None, ""), (5, "@app.get('/health')"), (None, "def health():"), (None, "    return {'ok': True}"), (None, ""),
                   (6, "if clash := find_overlap(blocks):"), (7, '    raise PlanError(f"{clash} overlaps")'), (None, ""), (8, "async with Session.begin() as session:"), (None, "    ...")], 860)),
    col(812, sec("What the numbers mean", ["**A type hint.** It says that title is a text. Pydantic and SQLAlchemy read these hints and act on them.", "**Text or nothing.** None is Python's word for “no value”.",
        "**A list in one line:** take the start of every b in blocks.", "**A class** is a plan for objects. Each task is one object of the class Block.", "**A decorator** (@) adds something to the function below it. Here: “run this for the address /health”.",
        "**Store and ask** in one line. If there is no clash, the if is skipped.", "**An error** stops the function. The f before the text fills in values.", "**with** opens something and always closes it, even after an error. `async` is explained [[py-async|later]]."], "yellow", first=True, numbered=True))),
    "If you know these eight, you can read every file of the server.")

slide("orm", "Idea: an ORM turns rows into objects", dia({
    "r": (0, 60, 520, 130, "**A row in Postgres**\na88d17 | 09:00 | LeetCode", "orange"), "o": (604, 60, 520, 130, "**SQLAlchemy**\ntranslates both ways", "green"), "p": (1208, 60, 520, 130, "**A Python object**\nblock.title is “LeetCode”", "teal")},
    [("r", "r", "o", "l", "", {"head": "both"}), ("o", "r", "p", "l", "", {"head": "both"})],
    [(0, 240, 820, "**The problem:** a database speaks SQL and gives back rows. Python wants objects. Without help, you copy each value by hand, in both directions."),
     (908, 240, 820, "**An ORM** (object-relational mapper) does the copying. One class describes one table, and one object is one row. SQLAlchemy is the best-known ORM for Python.")]) +
    '<div class="cols" style="top:600px">' + col(836, sec("In Python we write", [], "teal", first=True), code('select(Fact.body)\n    .where(Fact.user_id == user_id)\n    .order_by(Fact.created_at.desc())\n    .limit(5)', 836)) +
    col(836, sec("SQLAlchemy sends", [], "orange", first=True), code('select body from facts\nwhere user_id = $1\norder by created_at desc\nlimit 5', 836)) + '</div>' + dia({}, (), [(0, 690, 1728, "The two look alike on purpose. **You still need to understand SQL**, because it is what really runs.")]),
    "$1 is a place for a value. It is sent separately, so a value can never run as a command. That prevents SQL injection.")
file_slide("f-models")
params("p-column", "The functions: Mapped and mapped_column()", "**What they do:** `Mapped[...]` says what kind of value a column holds. `mapped_column(...)` adds details, when there are any.",
       'id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)\nschedule_id: Mapped[UUID] = mapped_column(ForeignKey("schedules.id"))\nnotes: Mapped[str | None]',
       [["Mapped[type]", "The type of the column. With `| None` the column may be empty.", "A Python type: str, int, date, time, UUID."],
        ["primary_key", "Marks the column that names each row.", "True or False."],
        ["default", "Fills in a value when we give none.", "A value, or a function such as uuid4, which makes a random id."],
        ["ForeignKey(...)", "Says that this value must exist in another table.", "The table and column as a text: “schedules.id”."],
        ["server_default", "Like default, but the database itself fills it in. We use it for the time of a note.", "A database function, such as func.now()."]])
code_slide("S1")

slide("migrations", "Idea: a migration changes a table that is already in use", dia({
    "m": (0, 40, 400, 130, "**models.py**\nwhat I want", "teal"), "a": (560, 40, 400, 130, "**Alembic**\nfinds the difference", "green"), "f": (1120, 40, 608, 130, "**versions/0001_init.py**\nthe steps to get there", "yellow"), "d": (1120, 300, 608, 110, "**The real database**\nremembers: step 0001 is done", "orange")},
    [("m", "r", "a", "l", ""), ("a", "r", "f", "l", ""), ("f", "b", "d", "t", "upgrade"), ("d", "l", "a", "b", "what exists now", {"at": (770, 250), "w": 230})],
    [(0, 460, 820, "**The problem:** changing a Python class doesn't change the database. And the table is already full of my plans, so we can't delete it and start again."),
     (908, 460, 820, "**A migration** is one small, numbered step, such as “add the column colour”. Each database does the steps it hasn't done yet, in order."),
     (0, 680, 820, "**Two commands:**\n`alembic revision --autogenerate -m “add colour”` writes the step.\n`alembic upgrade head` does all open steps."),
     (908, 680, 820, "**Read each generated file before you run it.** Alembic can't know everything: if you rename a column, it may delete the old one and add a new empty one. A test of ours fails if someone forgets the step.")]),
    "It is like git for your tables: small steps, in order, kept in the project.")
file_slide("f-migrations")
