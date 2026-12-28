from core import *

SECTIONS.append(("s0", "What DayPilot is, and how to use this deck", "cover"))
raw("cover", "DayPilot", '<h1>DayPilot</h1><p class="sub">How it works and how to build it, explained from zero.</p>'
    + dia({"me": (1010, 60, 560, 130, "**I tell Claude about my day**\nin normal words", "gray"),
           "cl": (1010, 270, 560, 130, "**Claude makes the plan**\nand saves it on my server", "yellow"),
           "ph": (1010, 480, 560, 130, "**My phone rings and speaks**\neven without internet", "blue"),
           "an": (1010, 690, 560, 130, "**I press Done, Snooze or Skip**\nand Claude learns from it", "green")},
          [("me", "b", "cl", "t", ""), ("cl", "b", "ph", "t", ""), ("ph", "b", "an", "t", "")]),
    "cover", "DayPilot in four steps. The rest of the deck explains how each step works, down to the code.")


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
    ("The diagrams are linked", "Tags such as **S9** (server) and **A5** (app) are on the diagrams. Click a tag to see its code. The small picture on a code slide shows where you are.", "teal"),
    ("The code is a plan", "Nothing is built yet. After the build, these slides will be updated to match the real files.", "coral")]),
    "Read the first three chapters in order. After that you can jump around using the tags.")
slide("problem", "The problem: a plan in a chat can’t wake me up", dia({
    "a": (0, 60, 480, 190, "**08:00**\nI make a good plan with Claude", "yellow"),
    "b": (624, 60, 480, 190, "**09:00**\nThe plan stays in the chat.\nNothing rings", "gray"),
    "c": (1248, 60, 480, 190, "**21:00**\nNobody knows what I finished", "coral")},
    [("a", "r", "b", "l", ""), ("b", "r", "c", "l", "")],
    [(0, 340, 1728, "Two halves are missing from each other:"),
     (0, 420, 820, "**Claude is good at planning.** It can move LeetCode, a contest and college around in seconds. But it can’t act when the chat is closed."),
     (908, 420, 820, "**My phone is good at interrupting me.** It can ring at 09:00 even when it is locked. But it doesn’t know my plan."),
     (0, 640, 1728, "**DayPilot joins them.** Claude writes the plan to a small server. The phone copies the plan from there. What I finish goes back the same way.")]),
    "The server in the middle is the only place where the two halves meet.")
