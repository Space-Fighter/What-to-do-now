"""DayPilot architecture diagrams (Excalidraw). Source of truth for all the boards.

Regenerate:  python docs/architecture/diagrams.py
Export PNGs: python docs/architecture/tools/render.py

Boards are 1640 px wide with text of 24 px or more, because each one fills a whole slide.
"""
import json
import os
import sys
import textwrap
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tools"))
from excal import MUTED, Sheet  # noqa: E402

# Colours always mean the same thing: see COLORS in tools/excal.py.
B = 25  # normal box text
F = 24  # words on arrows and in side notes


def board(name, title, w, h, subtitle):
    """One board per file. Returns the sheet and its frame context."""
    s = Sheet()
    return s, s.frame(name, title, w, h, subtitle), os.path.join(HERE, name + ".excalidraw")


# ------------------------------------------------------------------ 1
S, frame, OUT = board("system-overview", "DayPilot: system overview", 1640, 960,
                      "I talk to Claude. Claude writes the plan to my server. My phone copies it, rings, speaks and reports back.")
with frame:
    S.box("me", 30, 285, 170, 130, "Me", "gray", shape="ellipse", size=30)
    S.box("claude", 350, 265, 260, 170, "Claude chat\nall the AI\nis here", "yellow", size=28)

    S.zone("srv", 770, 180, 340, 620, "My server (Oracle)", "cyan")
    S.box("mcp", 795, 210, 290, 130, "/mcp\n6 tools for Claude", "cyan", size=B)
    S.cylinder("pg", 795, 410, 290, 170, "Postgres (Neon)\nplan · presses\nnotes", "orange", size=B)
    S.box("rest", 795, 650, 290, 130, "/v1\nfor the phone", "cyan", size=B)

    S.zone("app", 1270, 180, 340, 620, "My phone", "blue")
    S.box("btn", 1295, 210, 290, 130, "Done · Snooze\n· Skip", "pink", size=B)
    S.box("alarm", 1295, 425, 290, 140, "Rings loudly,\nthen speaks\nthe task", "red", size=B)
    S.box("cache", 1295, 650, 290, 130, "Its own copy\nof the plan", "orange", size=B)

    S.arrow("me", "claude", "1. my day", size=F)
    S.arrow("claude", "mcp", "", via=[(690, 350), (690, 275)])
    S.text(645, 232, "2. plan", F, color=MUTED)
    S.arrow("mcp", "pg", "", both=True)
    S.arrow("pg", "rest", "", both=True)
    S.arrow("rest", "cache", "3. sync", size=F, via=[(1190, 740)])
    S.arrow("cache", "alarm", "4. on time", size=F)
    S.arrow("alarm", "btn", "5. I answer", size=F)
    S.arrow("btn", "rest", "6. send", style="dashed", size=F, via=[(1190, 275), (1190, 690)])
    S.text(30, 510, "7. \"How did today go?\"\n    Claude reads the\n    presses from step 6.", 28)
    S.text(30, 700, "There is no AI on my phone or\non my server. Claude does the\nthinking, my code follows rules.", F, color=MUTED)
    S.text(30, 860, "Dashed arrow = sent in the background, and tried again until it arrives.", F, color=MUTED)
    S.tags("mcp", "S9")
    S.tags("rest", "S5")
    S.tags("pg:top", "S1")
    S.tags("btn", "A10")
    S.tags("alarm", "A7 A8")
    S.tags("cache", "A1")
S.save(OUT)


# ------------------------------------------------------------------ 2
S, frame, OUT = board("mcp-server", "The server", 1640, 960,
                      "One small Python program with two doors: /mcp for Claude, /v1 for the phone. Both use the same rules.")
with frame:
    S.box("claude", 30, 230, 220, 120, "Claude", "yellow", size=28)
    S.box("phone", 30, 690, 220, 120, "My phone", "blue", size=28)
    S.zone("w", 440, 180, 820, 680, "FastAPI program, run by Uvicorn", "cyan")
    S.box("auth", 470, 410, 210, 220, "auth.py\nwho is\ncalling?\nno key: 401", "red", size=B)
    S.box("tools", 790, 215, 440, 160, "/mcp   tools.py\nsix tools for Claude", "cyan", size=B)
    S.box("core", 790, 445, 440, 150, "planner.py\nthe rules", "green", size=B)
    S.box("rest", 790, 670, 440, 160, "/v1   main.py\nsync · progress · history", "cyan", size=B)
    S.box("orm", 1350, 230, 260, 180, "SQLAlchemy\nturns rows into\nPython objects", "orange", size=B)
    S.cylinder("pg", 1350, 530, 260, 200, "Postgres\n6 tables", "orange", size=28)
    S.arrow("claude", "auth", "agent key", size=F, via=[(345, 290), (345, 470)])
    S.arrow("phone", "auth", "device key", size=F, via=[(345, 750), (345, 570)])
    S.arrow("auth", "tools", "", via=[(735, 470), (735, 295)])
    S.arrow("auth", "rest", "", via=[(735, 570), (735, 750)])
    S.arrow("tools", "core", "")
    S.arrow("rest", "core", "")
    S.arrow("core", "orm", "", via=[(1305, 520), (1305, 320)])
    S.arrow("orm", "pg", "", both=True)
    S.text(30, 885, "schemas.py checks everything that comes in. The program remembers nothing between two requests.", F, color=MUTED)
    S.tags("auth", "S3")
    S.tags("tools", "S9")
    S.tags("rest", "S5 S2")
    S.tags("core", "S6 S7 S8")
    S.tags("orm", "S4")
    S.tags("pg:top", "S1")
S.save(OUT)


# ------------------------------------------------------------------ 3
S, frame, OUT = board("phone-app", "The phone app", 1640, 960,
                      "One app for iPhone and Android. Almost everything is TypeScript. Only the ringing is written twice, once per phone.")
with frame:
    S.zone("ui", 30, 180, 390, 670, "What I see", "blue")
    S.box("today", 60, 215, 330, 120, "Today\nthe tasks of the day", "blue", size=B)
    S.box("hist", 60, 375, 330, 120, "History\nmy streak", "blue", size=B)
    S.box("set", 60, 535, 330, 120, "Settings\nkey · voice", "blue", size=B)
    S.box("al", 60, 695, 330, 130, "Alarm screen\nDone · Snooze · Skip", "pink", size=B)
    S.zone("data", 560, 180, 400, 670, "The plan", "orange")
    S.cylinder("db", 590, 215, 340, 190, "database.ts\nits own copy\nof the plan", "orange", size=B)
    S.box("sync", 590, 490, 340, 130, "sync.ts\nkeeps it up to date", "green", size=B)
    S.box("api", 590, 710, 340, 110, "api.ts\ntalks to my server", "cyan", size=B)
    S.zone("nat", 1100, 180, 510, 670, "The ringing", "red")
    S.box("js", 1130, 215, 450, 120, "alarms.ts\n\"ring at 09:00, say this\"", "blue", size=B)
    S.box("mod", 1130, 400, 450, 100, "the bridge (native module)", "gray", size=B)
    S.box("kt", 1130, 580, 210, 240, "Android\nKotlin", "red", size=28)
    S.box("sw", 1370, 580, 210, 240, "iPhone\nSwift", "red", size=28)
    S.arrow("today", "db", "", via=[(490, 275)])
    S.arrow("hist", "db", "", via=[(490, 435), (490, 330)])
    S.arrow("al", "sync", "press", size=F, via=[(490, 760), (490, 555)])
    S.arrow("db", "sync", "", both=True)
    S.arrow("sync", "api", "", both=True)
    S.arrow("sync", "js", "", via=[(1030, 555), (1030, 275)])
    S.arrow("js", "mod", "")
    S.arrow("mod", "kt", "", via=[(1235, 540)])
    S.arrow("mod", "sw", "", via=[(1475, 540)])
    S.text(30, 885, "The next drawings open the two red boxes and show how each phone rings.", F, color=MUTED)
    S.tags("today", "A11")
    S.tags("hist", "A12")
    S.tags("set", "A12")
    S.tags("al", "A10")
    S.tags("db:top", "A1")
    S.tags("sync", "A3 A4")
    S.tags("api", "A2")
    S.tags("js", "A5")
    S.tags("kt", "A6 A7")
    S.tags("sw", "A8 A9")
S.save(OUT)


# ------------------------------------------------------------------ 4
S, frame, OUT = board("async-js", "Waiting without freezing", 1640, 960,
                      "JavaScript has one worker. Synchronous: it stands still while it waits. Asynchronous: it does other work meanwhile.")
with frame:
    S.text(30, 150, "Synchronous: one thing after another", 30, color="#c92a2a")
    S.box("s1", 30, 205, 260, 90, "draw screen", "blue", size=B)
    S.box("s2", 305, 205, 850, 90, "stands still, waiting for the server: the app is frozen", "red", size=B)
    S.box("s3", 1170, 205, 440, 90, "show the plan", "blue", size=B)

    S.text(30, 350, "Asynchronous: the worker is free while it waits", 30, color="#2f9e44")
    S.box("a1", 30, 405, 260, 90, "draw screen", "blue", size=B)
    S.box("a2", 305, 405, 410, 90, "I scroll: it reacts", "green", size=B)
    S.box("a3", 730, 405, 425, 90, "I press Done: it reacts", "green", size=B)
    S.box("a4", 1170, 405, 440, 90, "show the plan", "blue", size=B)
    S.box("net", 305, 555, 850, 80, "meanwhile, the phone itself waits for the server", "gray", size=B)
    S.arrow("a1", "net", "await", size=F, via=[(160, 595)])
    S.arrow("net", "a4", "the answer is here", size=F, via=[(1390, 595)])

    S.note("n1", 30, 700, 500, 210, "The queue\n\nFinished work waits in a line.\nWhen the worker is free, it\ntakes the next one.", "yellow", size=F)
    S.note("n2", 570, 700, 500, 210, "The event loop\n\nThat is the name of this habit:\ntake one, finish it, take the\nnext one, forever.", "yellow", size=F)
    S.note("n3", 1110, 700, 500, 210, "Why it can't be the alarm\n\nWhen the app is closed there is\nno worker at all. So the phone\nitself must keep the time.", "pink", size=F)
S.save(OUT)


# ------------------------------------------------------------------ 5
S, frame, OUT = board("alarm-on-time", "How it rings at exactly 09:00", 1640, 960,
                      "Read from left to right. DayPilot isn't running between 08:05 and 09:00. The phone keeps the time for it.")
with frame:
    S.box("t1", 30, 170, 360, 80, "08:05  sync", "blue", size=28)
    S.box("t2", 430, 170, 780, 80, "08:05 to 09:00  screen black, app closed", "gray", size=28)
    S.box("t3", 1250, 170, 360, 80, "09:00  ring!", "red", size=28)

    S.box("js", 30, 330, 360, 170, "DayPilot\ngives the phone a time\nand a sentence", "blue", size=B)
    S.box("os", 430, 330, 380, 170, "The phone's system\nwrites down 09:00\nand never sleeps", "green", size=B)
    S.box("chip", 850, 330, 360, 170, "The clock chip\ncounts, using almost\nno battery", "gray", size=B)
    S.box("wake", 1250, 330, 360, 170, "The chip wakes\nthe phone, and the\nsystem starts the ring", "red", size=B)
    S.arrow("js", "os", "")
    S.arrow("os", "chip", "")
    S.arrow("chip", "wake", "")

    S.box("x1", 30, 590, 500, 130, "A JavaScript timer\nstops when the app sleeps", "gray", size=B, style="dashed")
    S.box("x2", 570, 590, 500, 130, "A normal background job\nmay start many minutes late", "gray", size=B, style="dashed")
    S.box("x3", 1110, 590, 500, 130, "An exact alarm\nrings on the minute", "green", size=B)
    S.text(230, 735, "not good enough", F, color="#c92a2a")
    S.text(770, 735, "not good enough", F, color="#c92a2a")
    S.text(1295, 735, "we use this", F, color="#2f9e44")
    S.text(30, 810, "It works with the screen black and the phone locked. No app can ring when the phone is\nturned off completely.", F, color=MUTED)
    S.tags("js", "A5")
    S.tags("os", "A6 A8")
    S.tags("wake", "A7")
S.save(OUT)


# ------------------------------------------------------------------ 6
S, frame, OUT = board("alarm-android", "The ring on Android", 1640, 960,
                      "Android starts our own code at 09:00. That code rings without a break until I answer.")
with frame:
    S.box("sys", 30, 180, 400, 150, "Android, at 09:00\n(screen black, locked)", "gray", size=B)
    S.box("rec", 620, 180, 400, 150, "AlarmReceiver\nis woken up", "red", size=B)
    S.box("svc", 1210, 180, 400, 150, "AlarmService\nkeeps running until\nI answer", "red", size=B)
    S.arrow("sys", "rec", "wakes", size=F)
    S.arrow("rec", "svc", "starts", size=F)

    S.box("p1", 30, 470, 370, 170, "The ring\nmy alarm tone, again\nand again", "red", size=B)
    S.box("p2", 433, 470, 370, 170, "The voice\nafter 6 seconds, then\nevery minute", "blue", size=B)
    S.box("p3", 836, 470, 370, 170, "The vibration\nalso without a break", "red", size=B)
    S.box("p4", 1240, 470, 370, 170, "The alarm screen\nopens over the lock\nscreen", "pink", size=B)
    for k, x in (("p1", 215), ("p2", 618), ("p3", 1021), ("p4", 1425)):
        S.arrow("svc", k, "", via=[(1410, 400), (x, 400)] if x != 1425 else [(1425, 400)])

    S.box("ans", 836, 740, 774, 100, "I press Done, Snooze or Skip: everything stops", "green", size=B)
    S.arrow("p4", "ans", "")
    S.text(30, 725, "The alarm has its own volume. Silent\nmode for calls doesn't mute it.", F, color=MUTED)
    S.text(30, 870, "After a restart, BootReceiver gives all the alarms to Android again.", F, color=MUTED)
    S.tags("rec", "A6")
    S.tags("svc", "A7")
    S.tags("p4", "A10")
S.save(OUT)


# ------------------------------------------------------------------ 7
S, frame, OUT = board("alarm-iphone", "The ring on iPhone", 1640, 960,
                      "Apple decides what an app may do. From iOS 26 on there are real alarms. Before that, there are only sounds in a row.")
with frame:
    S.zone("new", 30, 190, 770, 610, "iOS 26 or newer: AlarmKit", "green")
    S.box("n1", 60, 225, 710, 110, "DayPilot gives Apple's AlarmKit the time", "blue", size=B)
    S.box("n2", 60, 395, 710, 130, "iPhone rings by itself, like the Clock app,\nalso in silent mode, until I press a button", "red", size=B)
    S.box("n3", 60, 585, 710, 130, "The button opens DayPilot,\nwhich speaks and shows Done, Snooze, Skip", "pink", size=B)
    S.arrow("n1", "n2", "")
    S.arrow("n2", "n3", "")
    S.zone("old", 840, 190, 770, 610, "Older than iOS 26: sounds in a row", "yellow")
    S.box("o1", 870, 225, 710, 90, "DayPilot plans five sounds for each task", "blue", size=B)
    for i, (t, words, c) in enumerate([("0 s", "ring", "red"), ("9 s", "voice", "blue"), ("20 s", "ring", "red"), ("50 s", "voice", "blue"), ("61 s", "ring", "red")]):
        S.box(f"q{i}", 870 + i * 144, 405, 134, 120, f"{t}\n{words}", c, size=B)
    S.arrow("o1", "q2", "")
    S.box("o3", 870, 585, 710, 130, "About 90 seconds, then it stops.\nThe silent switch mutes it.", "yellow", size=B)
    S.arrow("q2", "o3", "")
    S.text(60, 738, "Works like the alarm clock", 28, color="#2f9e44")
    S.text(870, 738, "The best that Apple allows here", 28, color="#e67700")
    S.text(30, 850, "The same app does both. It asks the iPhone for its version and picks the better way.", F, color=MUTED)
    S.tags("n1", "A8")
    S.tags("n3", "A10")
    S.tags("o1", "A9")
S.save(OUT)


# ------------------------------------------------------------------ 8
S, frame, OUT = board("sequence-plan-update", "Sequence: I change my plan", 1640, 960,
                      "Read from top to bottom. Solid = a request, dashed = the reply.")
with frame:
    x = {}
    for key, left, label, color in [("me", 30, "Me", "gray"), ("cl", 370, "Claude", "yellow"),
                                    ("sv", 710, "Server", "cyan"), ("db", 1050, "Postgres", "orange"),
                                    ("ph", 1390, "Phone app", "blue")]:
        x[key] = S.lifeline(key, left, 130, 220, 655, label, color)
    S.message(x["me"], x["cl"], 262, "1. \"I'm late\"", size=F)
    S.message(x["cl"], x["sv"], 322, "2. get_schedule", size=F)
    S.message(x["sv"], x["cl"], 382, "3. today's tasks", style="dashed", size=F)
    S.message(x["cl"], x["sv"], 442, "4. set_schedule", size=F)
    S.message(x["sv"], x["db"], 502, "5. save version 8", size=F)
    S.message(x["sv"], x["cl"], 562, "6. saved", style="dashed", size=F)
    S.message(x["cl"], x["me"], 622, "7. \"Done, moved\"", style="dashed", size=F)
    S.message(x["ph"], x["sv"], 692, "8. \"I have version 7. Anything new?\"", size=F)
    S.message(x["sv"], x["ph"], 752, "9. version 8 and its tasks", style="dashed", size=F)
    S.box("re", 1350, 790, 280, 64, "10. set alarms", "green", size=B)
    S.text(30, 885, "Steps 8 to 10 run when I open the app, when I pull down, and now and then in the background.", F, color=MUTED)
S.save(OUT)


# ------------------------------------------------------------------ 9
S, frame, OUT = board("sequence-alarm-fires", "Sequence: an alarm rings", 1640, 960,
                      "Steps 1 to 5 need no internet. The answer waits on the phone until the server confirms it.")
with frame:
    x = {}
    for key, left, label, color in [("an", 30, "The phone", "gray"), ("ap", 370, "DayPilot", "blue"),
                                    ("me", 710, "Me", "pink"), ("sv", 1050, "Server", "cyan"),
                                    ("cl", 1390, "Claude", "yellow")]:
        x[key] = S.lifeline(key, left, 130, 220, 655, label, color)
    S.message(x["an"], x["ap"], 270, "1. it is 09:00", size=F)
    S.message(x["ap"], x["me"], 335, "2. rings", size=F)
    S.message(x["ap"], x["me"], 400, "3. speaks the task", size=F)
    S.message(x["me"], x["ap"], 465, "4. I press Done", size=F)
    S.box("save", 340, 490, 280, 64, "5. save on phone", "green", size=B)
    S.message(x["ap"], x["sv"], 615, "6. send it (tried again until it works)", size=F)
    S.message(x["sv"], x["ap"], 680, "7. saved", style="dashed", size=F)
    S.message(x["cl"], x["sv"], 745, "8. get_progress", size=F)
    S.message(x["sv"], x["cl"], 805, "9. done, skipped...", style="dashed", size=F)
    S.text(30, 885, "On an iPhone with iOS 26, the voice starts when I open the alarm. On Android it speaks by itself.", F, color=MUTED)
S.save(OUT)


# ------------------------------------------------------------------ 10
S, frame, OUT = board("hosting", "Where the server runs", 1640, 960,
                      "A computer at Oracle that is always on. Docker keeps two programs running on it. The database lives at Neon.")
with frame:
    S.box("cl", 30, 250, 250, 120, "Claude", "yellow", size=28)
    S.box("ph", 30, 560, 250, 120, "My phone", "blue", size=28)
    S.zone("o", 470, 180, 740, 600, "Oracle machine (Linux)", "gray")
    S.zone("d", 500, 250, 680, 500, "Docker", "cyan")
    S.box("ca", 530, 370, 270, 200, "Caddy\nopens the locked\ndoor (HTTPS)", "green", size=B)
    S.box("ap", 890, 370, 260, 200, "DayPilot\nour Python\nserver", "cyan", size=B)
    S.cylinder("pg", 1370, 360, 240, 220, "Neon\nPostgres", "orange", size=28)
    S.arrow("cl", "ca", "HTTPS", size=F, via=[(385, 310), (385, 430)])
    S.arrow("ph", "ca", "HTTPS", size=F, via=[(385, 620), (385, 510)])
    S.arrow("ca", "ap", "")
    S.arrow("ap", "pg", "", both=True)
    S.text(530, 620, "If a program crashes, Docker starts it again.", F, color=MUTED)
    S.text(30, 830, "Why the database is somewhere else: Oracle may stop a free machine that does almost nothing.\n"
           "My plan must survive that. The machine can be built again in minutes, the plan can't.", F, color=MUTED)
S.save(OUT)


# ------------------------------------------------------------------ 11
# The words for every table live in tools/db-tables.json, which the deck reads too.
TABLES = json.loads((Path(__file__).parent / "tools" / "db-tables.json").read_text(encoding="utf-8"))
S, frame, OUT = board("data-model", "Database: every table and every column", 1640, 3010,
                      "First how the tables connect, then what each column holds, with an example value.")
with frame:
    S.box("m1", 40, 170, 250, 110, "users\na person", "gray", size=B)
    S.box("m2", 480, 170, 250, 110, "schedules\na day's plan", "orange", size=B)
    S.box("m3", 920, 170, 250, 110, "blocks\na task", "orange", size=B)
    S.box("m4", 1350, 170, 250, 110, "progress_log\na press", "orange", size=B)
    S.box("m5", 40, 390, 250, 110, "api_tokens\na secret key", "red", size=B)
    S.box("m6", 480, 390, 250, 110, "notes\nwhat I said", "orange", size=B)
    S.arrow("m1", "m2", "has many", size=F)
    S.arrow("m2", "m3", "has many", size=F)
    S.arrow("m3", "m4", "has many", size=F)
    S.arrow("m1", "m5", "has many", size=F)
    S.arrow("m1", "m6", "", via=[(312, 225), (312, 445)])
    S.text(920, 380, "Read an arrow as a sentence:\n\"One person has many schedules.\"\nThe table at the arrow's tip stores the id\nof the row it belongs to.", F, color=MUTED)
    y = 580
    for t in TABLES:
        y = S.explained_table(t["name"], 40, y, 1560, t["name"], t["about"], t["columns"], t["color"]) + 60
S.save(OUT)


# ------------------------------------------------------------------ 12
S, frame, OUT = board("data-model-why", "Why the database looks like this", 1640, 1600,
                      "Nine choices behind the columns. Each card says what we chose, why, and what would go wrong without it.")
with frame:
    cards = [
        ("1. Each day has a version number",
         "The phone asks \"is there anything newer\nthan version 7?\" Usually the answer is no,\nand nothing needs to be downloaded.\n\n"
         "Without it, the phone would download\nthe whole week each time.", "orange"),
        ("2. A task starts at \"09:00\"",
         "We save the time on the clock, not one\nexact moment for the whole world. So 9 AM\nmeans 9 AM wherever I am.\n\n"
         "Without it, the alarm would ring at the\nwrong hour after I travel.", "orange"),
        ("3. Removed tasks are hidden, not erased",
         "Claude may remove a task while my phone is\noffline, and I may press Done on it. That\npress still needs a task to belong to.\n\n"
         "Without it, the press would be lost.", "orange"),
        ("4. The phone names each button press",
         "If the internet drops, the phone sends the\npress again with the same id. The server\nsees the same id and keeps only one.\n\n"
         "Without it, one press of Done could be\ncounted twice.", "yellow"),
        ("5. Every button press is kept",
         "\"Snoozed twice, then done\" tells Claude\nthat the task was at a bad time.\n\n"
         "If a task only had one status box, the new\nanswer would overwrite the old one, and\nthe two snoozes would be forgotten.", "yellow"),
        ("6. My streak is counted, never saved",
         "The streak is worked out from the button\npresses each time I look at it.\n\n"
         "If we saved the number, it could disagree\nwith the presses, and we wouldn't know\nwhich one is right.", "yellow"),
        ("7. Secret keys are saved scrambled",
         "The server scrambles the key it receives\nand compares it with the saved scramble.\nThe real key is never written down.\n\n"
         "Without it, anyone who saw the database\ncould pretend to be me.", "green"),
        ("8. Categories come from a fixed list",
         "Claude must pick one of seven words, such\nas leetcode or college.\n\n"
         "Without it, we could end up with\n\"LeetCode\", \"leetcode\" and \"LC\" counted as\nthree different types of work.", "green"),
        ("9. Rows know which person they belong to",
         "Only I use DayPilot now, but every plan\nalready says whose it is.\n\n"
         "Without it, adding a second person would\nmean changing every table and every\nquestion we ask the database.", "green"),
    ]
    for i, (title, body, color) in enumerate(cards):
        body = "\n\n".join(textwrap.fill(p.replace("\n", " "), 34) for p in body.split("\n\n"))
        S.note(f"c{i}", 30 + i % 3 * 535, 150 + i // 3 * 475, 515, 445, f"{title}\n\n{body}", color, size=24)
S.save(OUT)
