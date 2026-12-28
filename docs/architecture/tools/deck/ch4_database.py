from kinds import *

chapter(3, "ch-db", "The database", "Where everything is remembered: what a table is, how our six tables connect, what every column means, and why we chose them.")

slide("db-basics", "What is a table?", '<div class="cols">' + f'<div class="col" style="width:1728px">{p("A database is a set of tables. A table looks like a sheet in Excel, but with strict rules. This is a small piece of our **blocks** table:")}<div style="height:10px"></div>'
      + table([("id", 230, "mono"), ("schedule_id", 280, "mono"), ("start_time", 280, "mono"), ("title", 560, ""), ("category", 378, "mono")],
              [["a88d17...", "c21e04...", "09:00", "Two array problems", "leetcode"], ["b1f3c0...", "c21e04...", "11:00", "Fix the login bug", "github_project"]], 1728) + "</div></div>"
      + dia({}, (), [(0, 340, 530, "**A row** is one thing. Here, each row is one task."), (599, 340, 530, "**A column** is one fact about every row, such as its start time."), (1198, 340, 530, "**A type** says what a column may hold. start_time takes a time, so “tomorrow” is refused."),
                     (0, 530, 820, "**A primary key** (id) is a name that no other row has. Titles can repeat, ids can’t."),
                     (908, 530, 820, "**A foreign key** (schedule_id) holds the id of a row in another table. Both tasks above hold c21e04, so both belong to the same day."),
                     (0, 700, 1728, "**SQL** is the language for talking to a database: insert adds rows, select reads them, update changes them. Our database program is called Postgres.")], top=230),
      "One-to-many is the most common link: one day has many tasks, so each task stores the id of its day.")

slide("db-map", "How our six tables connect", picture("db-map", 96, 150, 1728, 380, "The six tables and the arrows between them") + dia({}, (), [
    (0, 420, 820, "**users to schedules:** a person has many days. Each day stores the person’s id."),
    (908, 420, 820, "**schedules to blocks:** a day has many tasks. Each task stores the day’s id."),
    (0, 560, 820, "**blocks to progress_log:** a task can have many presses, such as snooze, snooze, done."),
    (908, 560, 820, "**users to api_tokens and notes:** a person has several keys and many notes."),
    (0, 700, 1728, "**Why not one big table?** Then every task would repeat my name, my timezone and the date. If one copy changed and another didn’t, we wouldn’t know which is right. Storing each fact once is called **normalisation**.")]),
    "Read each arrow as a sentence: one of the left has many of the right.", "The next six slides explain every column of every table.")

for i, t in enumerate(TABLES, 1):
    table_slide(t, i)

slide("t-phone", "The phone has its own three small tables", '<div class="cols">' + f'<div class="col" style="width:1728px">' + table([("Table", 180, "blue"), ("What it is for", 560, ""), ("Its columns", 988, "")], [
    ["blocks", "My copy of the plan. The screens and the alarms read it, so they work without internet.", "`id`, `day`, `start`, `end`, `title`, `category` and `notes` mean the same as on the server. `status` is done, skip or empty, so the screen can show a tick."],
    ["outbox", "Button presses that the server hasn’t confirmed yet. Usually it is empty.", "`id` is the name of the press. `blockId` is the task. `action` is done, snooze or skip. `at` is the moment I pressed."],
    ["days", "One line per past day, so History opens at once.", "`date` is the day. `total` is how many tasks it had. `done` is how many I finished. `percentDone` is `done` divided by `total`, as a percentage."]], 1728)
      + p("The phone is not the owner of the plan. If its tables were lost, one sync would bring the plan and the history back. Only presses still in the outbox would be gone.") + "</div></div>",
      "These tables live inside the app and are managed by a library called Room.", "The code: [[A1|A1. The phone’s own copy]]")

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
    "Our line is `create index blocks_by_schedule on blocks (schedule_id)`. Next: [[S1|see it in the code]].")

for n, title, rows in [
    (1, "Why these columns? Part 1: plans", ["**In the code:** setSchedule() raises version, and getSync() compares it. See [[S7|S7]] and [[S5|S5]].", "**In the code:** startMillis() on the phone turns 09:00 into an exact moment. See [[A5|A5]].", "**In the code:** setSchedule() fills in deleted_at instead of erasing. See [[S7|S7]]."]),
    (2, "Why these columns? Part 2: progress", ["**In the code:** answer() makes the id, and saveAnswer() ignores copies. See [[A3|A3]] and [[S8|S8]].", "**In the code:** getProgress() picks the newest Done or Skip from all presses. See [[S8|S8]].", "**In the code:** streak() counts it from the list of days each time. See [[A11|A11]]."]),
    (3, "Why these columns? Part 3: safety and growth", ["**In the code:** requireToken() scrambles the key before it looks it up. See [[S3|S3]].", "**In the code:** Category in src/schemas.ts is the fixed list. See [[S2|S2]].", "**In the code:** the queries that read my plan also check user_id. See [[S8|S8]]."])]:
    slide(f"why-{n}", title, picture(f"why-{n}", 96, 170, 1728, 420, title) + "".join(
        f'<p class="t" style="position:absolute; left:{96+x}px; top:620px; width:510px">{rich(r)}</p>' for x, r in zip((36, 600, 1164), rows)),
        "Each card says what we chose, why, and what would go wrong without it.")

file_slide("migrations/001_init.sql")
code_slide("S1")
