from core import *

SECTIONS.append(("s0", "What DayGoof is, and how to use this deck", "cover"))
raw("cover", "DayGoof", '<h1>DayGoof</h1><p class="sub">How it works and how to build it, explained from zero.</p>'
    + dia({"me": (1010, 60, 560, 130, "**I tell Claude about my day**\nin normal words", "gray"),
           "cl": (1010, 270, 560, 130, "**Claude makes the plan**\nand saves it on my server", "yellow"),
           "ph": (1010, 480, 560, 130, "**My phone rings and speaks**\neven without internet", "blue"),
           "an": (1010, 690, 560, 130, "**I press Done, Snooze or Skip**\nand Claude learns from it", "green")},
          [("me", "b", "cl", "t", ""), ("cl", "b", "ph", "t", ""), ("ph", "b", "an", "t", "")]),
    "cover", "DayGoof in four steps. The rest of the deck explains how each step works, down to the code.")


def contents():
    rows = [(k, d, sid) for k, d, sid in SECTIONS if k != "s0"]
    items = "".join(f'<li>{link(sid, next(s["title"] for s in SLIDES if s["id"] == sid))}. {rich(d)}</li>' for k, d, sid in rows)
    s = next(s for s in SLIDES if s["id"] == "contents")
    s["body"] = f'<h2>Contents</h2><div class="cols"><div class="col" style="width:1728px"><p class="t">Click a chapter to jump to it. Every slide has a link back to this page at the bottom right.</p><ol class="toc">{items}</ol></div></div>'


slide("contents", "Contents", "", "The chapters build on each other, so read them in order the first time.")
slide("how-to-read", "How to read this deck", cards([
    ("First the idea", "Before any code that depends on a hard idea, there are slides that explain that idea with a diagram. You need no coding knowledge for those.", "green"),
    ("Then the file", "A file card says what the file is for, which tables it uses, which files it works with, and what each function does.", "yellow"),
    ("Then the function", "Next comes the library function that the file depends on. Every parameter is explained: what it does, and what it takes.", "blue"),
    ("Then the code", "The important lines, with yellow numbers. Each number is explained beside the code.", "orange"),
    ("Code slides have numbers", "**S1 to S26** are the server, **A1 to A23** are the app. You can say “let’s talk about S7” and I know what you mean. The same tags are on the drawings, and you can click them.", "teal"),
    ("The code is real", "The lines on the code slides are copied from the project’s files by a program. The server is tested. The ringing hasn’t been tried on a real phone yet.", "coral")]),
    "Read the first three chapters in order. After that you can jump around using the tags.")
slide("problem", "The problem: a plan in a chat can’t wake me up", dia({
    "a": (0, 60, 480, 190, "**08:00**\nI make a good plan with Claude", "yellow"),
    "b": (624, 60, 480, 190, "**09:00**\nThe plan stays in the chat.\nNothing rings", "gray"),
    "c": (1248, 60, 480, 190, "**21:00**\nNobody knows what I finished", "coral")},
    [("a", "r", "b", "l", ""), ("b", "r", "c", "l", "")],
    [(0, 340, 1728, "Two halves are missing from each other:"),
     (0, 420, 820, "**Claude is good at planning.** It can move LeetCode, a contest and college around in seconds. But it can’t act when the chat is closed."),
     (908, 420, 820, "**My phone is good at interrupting me.** It can ring at 09:00 even when it is locked. But it doesn’t know my plan."),
     (0, 640, 1728, "**DayGoof joins them.** Claude writes the plan to a small server. The phone copies the plan from there. What I finish goes back the same way.")]),
    "The server in the middle is the only place where the two halves meet.")


slide("stack", "The languages and libraries, before anything else", '<div class="cols">' + table([("Part", 300, "teal"), ("Language", 330, "yellow"), ("Libraries and services", 560, ""), ("Why this one", 538, "")], [
    ["Server", "Python", "FastAPI, Uvicorn, Pydantic, MCP SDK", "You are most comfortable in Python."],
    ["Database", "Python (SQL underneath)", "SQLAlchemy, Alembic, and Postgres at Neon", "Many companies use SQLAlchemy, and it teaches you to keep tables and API shapes apart."],
    ["Assistant in the app", "Python", "Claude’s paid API with the SDK anthropic. For only me: Claude Code", "Customers need the paid API. My own subscription is only for my own messages."],
    ["Signing in", "Python", "PyJWT, Google, Apple, and Resend for the emails", "Customers need no password, and I store none."],
    ["Search in my notes", "Python", "pgvector, ONNX Runtime, the model all-MiniLM-L6-v2", "It runs on our own machine, so it is free and private."],
    ["App", "TypeScript", "React Native, Expo, and Skia for the glass", "One app for iPhone and Android."],
    ["Ringing on Android", "Kotlin (a little)", "Android’s own AlarmManager", "Only the phone’s own code can ring while the app is closed."],
    ["Ringing on iPhone", "Swift (a little)", "Apple’s own AlarmKit", "The same reason."],
    ["“Okay DayGoof”", "Kotlin (a little)", "sherpa-onnx with a 5 MB model", "It listens on the phone itself, so it is free and private."],
    ["Hosting", "Small settings files", "Docker, on Render, on your PC, or on Oracle’s free machine", "All three cost nothing. [[ways|You choose]]."]], 1728) + "</div>" + dia({}, (), [(0, 800, 1728, "You don’t need to know any of these yet. Each one is explained before it is used.")]),
    "If a library ever changes, this slide changes too.", "All libraries with what they solve: [[libraries|the list in the last chapter]].")
