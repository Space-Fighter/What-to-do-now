"""DayGoof architecture diagrams (Excalidraw). Source of truth for all the boards.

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
S, frame, OUT = board("system-overview", "DayGoof: system overview", 1640, 960,
                      "I talk to Claude, in its own app or inside DayGoof. The plan lands on my server. My phone copies it and rings.")
with frame:
    S.box("me", 30, 250, 170, 130, "Me", "gray", shape="ellipse", size=30)
    S.box("claude", 300, 225, 280, 180, "Claude's own app\nor claude.ai", "yellow", size=B)
    S.box("runner", 300, 610, 280, 180, "The AI\nClaude's paid API, or\nmy own subscription", "yellow", size=B)

    S.zone("srv", 770, 180, 340, 640, "My server (Oracle)", "cyan")
    S.box("mcp", 795, 210, 290, 130, "/mcp\n18 tools for the AI", "cyan", size=B)
    S.cylinder("pg", 795, 410, 290, 190, "Postgres (Neon)\nplan · presses\nmemory · chat", "orange", size=B)
    S.box("rest", 795, 665, 290, 130, "/v1\nfor the phone", "cyan", size=B)

    S.zone("app", 1270, 180, 340, 640, "My phone", "blue")
    S.box("btn", 1295, 210, 290, 130, "Done · Snooze\n· Skip · Talk", "pink", size=B)
    S.box("alarm", 1295, 430, 290, 140, "Rings loudly,\nthen speaks\nthe task", "red", size=B)
    S.box("cache", 1295, 665, 290, 130, "Its own copy\nof the plan", "orange", size=B)

    S.arrow("me", "claude", "1", size=F)
    S.arrow("claude", "mcp", "", via=[(690, 315), (690, 275)])
    S.text(600, 232, "2. plan", F, color=MUTED)
    S.arrow("mcp", "pg", "", both=True)
    S.arrow("pg", "rest", "", both=True)
    S.arrow("rest", "cache", "3. sync", size=F, via=[(1190, 755)])
    S.arrow("cache", "alarm", "4. on time", size=F)
    S.arrow("alarm", "btn", "5. I answer", size=F)
    S.arrow("btn", "rest", "6. send", style="dashed", size=F, via=[(1190, 275), (1190, 700)])
    S.arrow("rest", "runner", "7. chat", size=F, via=[(690, 755)])
    S.arrow("runner", "mcp", "", via=[(690, 650), (690, 300)])
    S.text(550, 500, "uses the\nsame tools", F, color=MUTED)
    S.text(30, 455, "Two ways to talk:\nboth change the\nsame plan.", 28)
    S.text(30, 850, "The AI only suggests. The rules on my server decide. The alarm needs neither the AI nor the internet.\n"
           "Dashed arrow = sent in the background, and tried again until it arrives.", F, color=MUTED)
    S.tags("mcp", "S9")
    S.tags("rest", "S5 S17")
    S.tags("pg:top", "S1")
    S.tags("runner", "S31 S20")
    S.tags("btn", "A10")
    S.tags("alarm", "A7 A8")
    S.tags("cache", "A1")
S.save(OUT)


# ------------------------------------------------------------------ 2
S, frame, OUT = board("mcp-server", "The server", 1640, 960,
                      "One small Python program with two doors: /mcp for the AI, /v1 for the phone. Both use the same rules.")
with frame:
    S.box("claude", 30, 230, 220, 120, "Claude", "yellow", size=28)
    S.box("phone", 30, 690, 220, 120, "My phone", "blue", size=28)
    S.zone("w", 400, 180, 870, 680, "FastAPI program, run by Uvicorn", "cyan")
    S.box("auth", 430, 410, 210, 220, "auth.py\nwho is\ncalling?\nno key: 401", "red", size=B)
    S.box("tools", 730, 215, 510, 130, "/mcp   tools.py\nseventeen tools for the AI", "cyan", size=B)
    S.box("core", 730, 415, 240, 150, "planner.py\nrules of\nthe plan", "green", size=B)
    S.box("mem", 1000, 415, 240, 150, "memory.py\nwhat it knows\nabout me", "green", size=B)
    S.box("rest", 730, 640, 240, 190, "/v1   main.py\nsync, presses,\nhistory", "cyan", size=B)
    S.box("chat", 1000, 640, 240, 190, "chat.py\nthe assistant\nin the app", "yellow", size=B)
    S.box("orm", 1350, 230, 260, 160, "SQLAlchemy\nturns rows into\nPython objects", "orange", size=B)
    S.cylinder("pg", 1350, 480, 260, 170, "Postgres\n12 tables", "orange", size=28)
    S.box("run", 1350, 715, 260, 130, "Runner\nClaude Code", "yellow", size=B)
    S.arrow("claude", "auth", "agent key", size=F, via=[(330, 290), (330, 470)])
    S.arrow("phone", "auth", "device key", size=F, via=[(330, 750), (330, 570)])
    S.arrow("auth", "tools", "", via=[(685, 470), (685, 280)])
    S.arrow("auth", "rest", "", via=[(685, 570), (685, 735)])
    S.arrow("tools", "core", "", via=[(850, 380)])
    S.arrow("tools", "mem", "", via=[(1120, 380)])
    S.arrow("rest", "core", "")
    S.arrow("rest", "chat", "")
    S.arrow("chat", "mem", "")
    S.arrow("chat", "run", "")
    S.arrow("mem", "orm", "", via=[(1310, 490), (1310, 310)])
    S.arrow("orm", "pg", "", both=True)
    S.text(30, 880, "schemas.py checks everything that comes in. chat.py uses planner.py too. The runner comes back in through /mcp.", F, color=MUTED)
    S.tags("auth", "S3")
    S.tags("tools", "S9")
    S.tags("rest", "S5 S2")
    S.tags("chat", "S16")
    S.tags("run", "S20")
    S.tags("core", "S6 S7")
    S.tags("mem", "S13 S15")
    S.tags("orm", "S4")
    S.tags("pg:top", "S1")
S.save(OUT)


# ------------------------------------------------------------------ 3
S, frame, OUT = board("phone-app", "The phone app", 1640, 990,
                      "One app for iPhone and Android. Almost everything is TypeScript. Only ringing and listening need the phone's own language.")
with frame:
    S.zone("ui", 30, 180, 390, 655, "What I see", "blue")
    S.box("today", 60, 205, 330, 105, "Today\nthe tasks of the day", "blue", size=B)
    S.box("hist", 60, 330, 330, 105, "History, Settings\nstreak, sounds, voice", "blue", size=B)
    S.box("al", 60, 455, 330, 105, "Alarm screen\nDone, Snooze, Skip", "pink", size=B)
    S.box("talk", 60, 580, 330, 105, "Talk\nthe chat", "blue", size=B)
    S.box("wake", 60, 705, 330, 105, "\"Okay DayGoof\"\nover the lock screen", "pink", size=B)
    S.zone("data", 560, 180, 400, 655, "The plan", "orange")
    S.cylinder("db", 590, 205, 340, 170, "database.ts\nits own copy\nof the plan", "orange", size=B)
    S.box("sync", 590, 435, 340, 105, "sync.ts\nkeeps it up to date", "green", size=B)
    S.box("ask", 590, 595, 240, 95, "assistant.ts\nthe conversation", "yellow", size=B)
    S.box("api", 590, 740, 340, 80, "api.ts\ntalks to my server", "cyan", size=B)
    S.zone("nat", 1100, 180, 510, 425, "The ringing", "red")
    S.box("js", 1130, 205, 450, 95, "alarms.ts\n\"ring at 09:00, say this\"", "blue", size=B)
    S.box("mod", 1130, 345, 450, 75, "the bridge (native module)", "gray", size=B)
    S.box("kt", 1130, 475, 210, 105, "Android\nKotlin", "red", size=B)
    S.box("sw", 1370, 475, 210, 105, "iPhone\nSwift", "red", size=B)
    S.zone("lis", 1100, 680, 510, 155, "The listening (Android)", "green")
    S.box("ws", 1130, 705, 450, 105, "WakeService.kt\nhears \"Okay DayGoof\"", "green", size=B)
    S.arrow("today", "db", "", via=[(490, 257)])
    S.arrow("hist", "db", "", via=[(490, 382), (490, 320)])
    S.arrow("al", "sync", "", via=[(490, 507)])
    S.arrow("talk", "ask", "", via=[(490, 632)])
    S.arrow("wake", "ask", "", via=[(520, 757), (520, 665)])
    S.arrow("db", "sync", "", both=True)
    S.arrow("ask", "sync", "", via=[(710, 565)])
    S.arrow("ask", "api", "", via=[(790, 715)])
    S.arrow("sync", "api", "", both=True, via=[(890, 640)])
    S.arrow("sync", "js", "", via=[(1030, 487), (1030, 252)])
    S.arrow("js", "mod", "")
    S.arrow("mod", "kt", "", via=[(1235, 450)])
    S.arrow("mod", "sw", "", via=[(1475, 450)])
    S.arrow("ws", "wake", "opens the screen", size=F, via=[(1355, 890), (225, 890)])
    S.text(30, 925, "The groups meet only in the middle, so an alarm rings even without a screen and without internet.", F, color=MUTED)
    S.tags("today", "A11")
    S.tags("hist", "A12")
    S.tags("al", "A10")
    S.tags("wake", "A19")
    S.tags("db:top", "A1")
    S.tags("sync", "A3 A4")
    S.tags("ask", "A16")
    S.tag("A2", 648, 719)
    S.tag("A14", 710, 719)
    S.tags("js", "A5")
    S.tags("kt", "A6 A7")
    S.tags("sw", "A8 A9")
    S.tags("ws", "A17 A18")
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
                      "Read from left to right. DayGoof isn't running between 08:05 and 09:00. The phone keeps the time for it.")
with frame:
    S.box("t1", 30, 170, 360, 80, "08:05  sync", "blue", size=28)
    S.box("t2", 430, 170, 780, 80, "08:05 to 09:00  screen black, app closed", "gray", size=28)
    S.box("t3", 1250, 170, 360, 80, "09:00  ring!", "red", size=28)

    S.box("js", 30, 330, 360, 170, "DayGoof\ngives the phone a time\nand a sentence", "blue", size=B)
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
    S.box("n1", 60, 225, 710, 110, "DayGoof gives Apple's AlarmKit the time", "blue", size=B)
    S.box("n2", 60, 395, 710, 130, "iPhone rings by itself, like the Clock app,\nalso in silent mode, until I press a button", "red", size=B)
    S.box("n3", 60, 585, 710, 130, "The button opens DayGoof,\nwhich speaks and shows Done, Snooze, Skip", "pink", size=B)
    S.arrow("n1", "n2", "")
    S.arrow("n2", "n3", "")
    S.zone("old", 840, 190, 770, 610, "Older than iOS 26: sounds in a row", "yellow")
    S.box("o1", 870, 225, 710, 90, "DayGoof plans five sounds for each task", "blue", size=B)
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
    for key, left, label, color in [("an", 30, "The phone", "gray"), ("ap", 370, "DayGoof", "blue"),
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
                      "A computer at Oracle that is always on. Docker keeps three programs running on it. The database lives at Neon.")
with frame:
    S.box("cl", 30, 260, 250, 120, "Claude", "yellow", size=28)
    S.box("ph", 30, 510, 250, 120, "My phone", "blue", size=28)
    S.zone("o", 470, 180, 760, 650, "Oracle machine (Linux)", "gray")
    S.zone("d", 500, 235, 700, 570, "Docker", "cyan")
    S.box("ca", 530, 340, 270, 200, "Caddy\nopens the locked\ndoor (HTTPS)", "green", size=B)
    S.box("ap", 900, 340, 270, 200, "DayGoof\nour Python\nserver", "cyan", size=B)
    S.box("ru", 900, 620, 270, 160, "Runner\nholds my Claude\nsign-in", "yellow", size=B)
    S.cylinder("pg", 1370, 330, 240, 220, "Neon\nPostgres", "orange", size=28)
    S.box("an", 1370, 635, 240, 130, "Claude models\nat Anthropic", "yellow", size=B)
    S.arrow("cl", "ca", "HTTPS", size=F, via=[(385, 320), (385, 400)])
    S.arrow("ph", "ca", "HTTPS", size=F, via=[(385, 570), (385, 480)])
    S.arrow("ca", "ap", "")
    S.arrow("ap", "pg", "", both=True)
    S.arrow("ap", "ru", "", both=True)
    S.arrow("ru", "an", "", both=True)
    S.text(530, 640, "The runner has no open\ndoor to the internet, no\ndatabase address, and\nfiles that can't change.", F, color=MUTED)
    S.text(30, 850, "Why the database is somewhere else: Oracle may stop a free machine that does almost nothing.\n"
           "My plan must survive that. The machine can be built again in minutes, the plan can't.", F, color=MUTED)
    S.tags("ap", "S5")
    S.tags("ru", "S20")
S.save(OUT)


# ------------------------------------------------------------------ 20
S, frame, OUT = board("hosting-ways", "Three places for the server", 1640, 960,
                      "The same code in three packings. Render gets both programs in one container. In each one, the runner has no open door to the internet.")
with frame:
    for x, title in ((30, "Render"), (570, "My own PC"), (1110, "Oracle: later")):
        S.box(f"ph{x}", x + 125, 170, 250, 75, "My phone", "blue", size=B)
        S.zone(f"z{x}", x, 400, 500, 420, title, "gray")
    S.zone("one", 55, 455, 450, 345, "512 MB", "cyan")
    S.box("rs", 80, 520, 400, 105, "Server (user 1001)", "cyan", size=B)
    S.box("rr", 80, 670, 400, 105, "Runner (user 1000)", "yellow", size=B)
    S.box("tu", 595, 455, 450, 80, "Tailscale, or a tunnel for my domain", "green", size=F)
    S.box("ps", 595, 580, 210, 95, "Server", "cyan", size=B)
    S.box("pr", 835, 580, 210, 95, "Runner", "yellow", size=B)
    S.cylinder("pd", 595, 710, 450, 95, "Postgres on the PC", "orange", size=B)
    S.box("ca", 1135, 455, 450, 80, "Caddy", "green", size=B)
    S.box("os", 1135, 630, 210, 110, "Server", "cyan", size=B)
    S.box("or", 1375, 630, 210, 110, "Runner", "yellow", size=B)
    S.arrow("ph30", "rs", "")
    S.arrow("ph570", "tu", "")
    S.arrow("ph1110", "ca", "")
    S.arrow("rs", "rr", "", both=True)
    S.arrow("tu", "ps", "")
    S.arrow("ps", "pr", "", both=True)
    S.arrow("ps", "pd", "", both=True)
    S.arrow("ca", "os", "")
    S.arrow("os", "or", "", both=True)
    S.text(30, 262, "name.onrender.com", F, color=MUTED)
    S.text(570, 262, "my-pc.ts.net\nor daygoof.com", F, color=MUTED)
    S.text(1110, 262, "your-name\n.duckdns.org", F, color=MUTED)
    S.text(30, 850, "Render and Oracle keep my plan in the database at Neon. On the PC, it has a container of its own.\n"
           "The runner alone talks to the Claude models. It knows no database address, and the server doesn't know my Claude key.", F, color=MUTED)
    S.tags("rs", "S26")
S.save(OUT)


# ------------------------------------------------------------------ 21
S, frame, OUT = board("connect-phone", "Connecting the phone", 1640, 960,
                      "I paste the key once on my PC. After that, the camera carries it to the phone.")
with frame:
    S.zone("z1", 30, 180, 1580, 270, "On my PC, in the browser", "cyan")
    S.box("page", 60, 225, 330, 180, "The page /connect\nasks for the\ndevice key", "cyan", size=B)
    S.box("srv", 640, 225, 330, 180, "My server\nchecks the key and\ndraws the code", "cyan", size=B)
    S.box("qr", 1220, 225, 360, 180, "QR code\naddress # key", "yellow", size=28)
    S.arrow("page", "srv", "key", size=F)
    S.arrow("srv", "qr", "picture", size=F)
    S.zone("z2", 30, 560, 1580, 270, "On my phone", "blue")
    S.box("cam", 1220, 605, 360, 180, "The camera opens\nthe page. The key\nstays behind the #", "gray", size=B)
    S.box("ask", 640, 605, 330, 180, "DayGoof asks:\nconnect to this\nserver?", "pink", size=B)
    S.box("ok", 60, 605, 330, 180, "Saved, encrypted.\nThe first sync\nbrings the plan", "green", size=B)
    S.arrow("qr", "cam", "scan", size=F)
    S.arrow("cam", "ask", "daygoof://", size=F)
    S.arrow("ask", "ok", "yes", size=F)
    S.text(30, 860, "The page itself holds no secret, so everybody may open it. Only somebody with the key gets the code.", F, color=MUTED)
    S.tags("srv", "S25")
    S.tags("ask", "A22")
    S.tags("ok", "A22")
S.save(OUT)


# ------------------------------------------------------------------ 11
# The words for every table live in tools/db-tables.json, which the deck reads too.
TABLES = json.loads((Path(__file__).parent / "tools" / "db-tables.json").read_text(encoding="utf-8"))
S, frame, OUT = board("data-model", "Database: how the tables connect, and the plan", 1640, 4135,
                      "First how all tables connect, then every column of the six tables for the plan, with an example value.")
with frame:
    cells = [("users", "a person", "gray", 40, 170), ("schedules", "a day's plan", "orange", 480, 170), ("blocks", "a task", "orange", 920, 170),
             ("progress_log", "a press", "orange", 1350, 170), ("api_tokens", "a secret key", "red", 40, 390), ("plan_changes", "a copy for undo", "orange", 480, 390),
             ("messages", "a chat message", "orange", 920, 390), ("traces", "what the AI did", "orange", 1350, 390), ("facts", "an everyday fact", "orange", 40, 660),
             ("identities", "Google's number", "red", 40, 900), ("sign_ins", "an open sign-in", "red", 480, 900), ("email_codes", "six digits", "red", 920, 900), ("usage", "the cost of a day", "orange", 1350, 900),
             ("commitments", "a fixed time", "orange", 480, 660), ("documents", "a longer text", "orange", 920, 660), ("chunks", "a piece of it", "orange", 1350, 660)]
    for name, words, color, x, y in cells:
        S.box("m-" + name, x, y, 250, 110, f"{name}\n{words}", color, size=B)
    S.zone("mz", 30, 610, 1580, 185, "What DayGoof remembers about me", "green")
    S.zone("cz", 30, 850, 1580, 185, "Customers: signing in, and what they cost", "pink")
    for one, many, words in [("users", "schedules", "has many"), ("schedules", "blocks", "has many"), ("blocks", "progress_log", "has many"), ("users", "api_tokens", "has many"),
                             ("schedules", "plan_changes", "has many"), ("messages", "plan_changes", "makes"), ("messages", "traces", "has one"), ("documents", "chunks", "has many")]:
        S.arrow("m-" + one, "m-" + many, words, size=F)
    S.text(40, 525, "Each of these tables also belongs to a person: directly with user_id, or through its day (blocks).", F, color=MUTED)
    y = 1110
    for t in TABLES[:6]:
        y = S.explained_table(t["name"], 40, y, 1560, t["name"], t["about"], t["columns"], t["color"]) + 60
S.save(OUT)

S, frame, OUT = board("data-model-memory", "Database: memory and chat", 1640, 3591,
                      "Every column of the six tables for what DayGoof remembers and what we say to each other.")
with frame:
    y = 150
    for t in TABLES[6:12]:
        y = S.explained_table(t["name"], 40, y, 1560, t["name"], t["about"], t["columns"], t["color"]) + 60
S.save(OUT)


S, frame, OUT = board("data-model-customers", "Database: customers", 1640, 1859,
                      "Every column of the four tables for signing in and for what the AI costs.")
with frame:
    y = 150
    for t in TABLES[12:]:
        y = S.explained_table(t["name"], 40, y, 1560, t["name"], t["about"], t["columns"], t["color"]) + 60
    print("data-model-customers ends at", y)
S.save(OUT)


# ------------------------------------------------------------------ 12
S, frame, OUT = board("data-model-why", "Why the database looks like this", 1640, 2075,
                      "Twelve choices behind the columns. Each card says what we chose, why, and what would go wrong without it.")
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
         "Every plan says whose it is, and every\nquestion asks for that person too.\n\n"
         "Without it, one customer could see the\nplan of another. It was there from the\nstart, so adding customers changed no\nold table.", "green"),
        ("10. A copy is kept before each change",
         "Before a day changes, all its tasks are\ncopied into one row of plan_changes.\n\n"
         "Without it, a wrong change by the AI would\nbe final. We would have to guess what\nthe day looked like.", "orange"),
        ("11. The phone names each chat message",
         "The phone may send \"move everything by 30\nminutes\" twice when the internet is bad.\nThe id shows that it is the same message.\n\n"
         "Without it, my day would move by an hour.", "orange"),
        ("12. The numbers sit beside the text",
         "Postgres can compare them itself, with the\nextension pgvector. So one question finds\npieces that fit and are mine.\n\n"
         "With a second database, the two could\ndisagree about what I deleted.", "orange"),
    ]
    for i, (title, body, color) in enumerate(cards):
        body = "\n\n".join(textwrap.fill(p.replace("\n", " "), 34) for p in body.split("\n\n"))
        S.note(f"c{i}", 30 + i % 3 * 535, 150 + i // 3 * 475, 515, 445, f"{title}\n\n{body}", color, size=24)
S.save(OUT)


# ------------------------------------------------------------------ 13
S, frame, OUT = board("assistant", "The assistant inside the app", 1640, 960,
                      "One message takes the cheapest way that works. Only what really needs an AI reaches the AI.")
with frame:
    S.box("ph", 30, 215, 210, 120, "My phone\nPOST /v1/chat", "blue", size=B)
    S.zone("sv", 330, 180, 790, 670, "My server", "cyan")
    S.box("sc", 360, 215, 330, 120, "Shortcut?\n\"undo\", \"skip\": no AI", "green", size=B)
    S.box("ro", 360, 395, 330, 120, "Router\nsmall or larger model", "green", size=B)
    S.box("pr", 360, 575, 330, 150, "Prompt\nplan, facts, memories,\nlast messages", "green", size=B)
    S.box("co", 780, 215, 310, 120, "planner.py, memory.py\nthe rules", "green", size=B)
    S.box("mc", 780, 395, 310, 120, "/mcp\n18 tools", "cyan", size=B)
    S.box("gw", 780, 575, 310, 150, "gateway.py\nthe only way\nto the AI", "cyan", size=B)
    S.zone("rz", 1230, 180, 380, 670, "The agent loop", "yellow")
    S.box("th", 1265, 215, 310, 120, "Think\nwith Haiku or Sonnet", "yellow", size=B)
    S.box("ac", 1265, 395, 310, 120, "Act\nuse a tool", "yellow", size=B)
    S.box("cc", 1265, 575, 310, 150, "claude.py for customers,\nClaude Code in the\nrunner for me", "yellow", size=B)
    S.arrow("ph", "sc", "1", size=F)
    S.arrow("sc", "ro", "2. not a shortcut", size=F)
    S.arrow("ro", "pr", "3", size=F)
    S.arrow("pr", "gw", "4", size=F)
    S.arrow("gw", "cc", "5", size=F, both=True)
    S.arrow("cc", "ac", "")
    S.arrow("ac", "th", "", both=True)
    S.arrow("ac", "mc", "6", size=F, both=True)
    S.arrow("mc", "co", "", both=True)
    S.text(360, 757, "7. The words come back through the gateway,\nand go to the phone at once.", F, color=MUTED)
    S.text(1265, 757, "Customers: the paid API.\nMe: my own subscription.", F, color=MUTED)
    S.text(30, 380, "\"Move\neverything\nby 30 minutes\"\n\ntakes 0.02 s,\nbecause it needs\nno AI.", F, color=MUTED)
    S.text(30, 880, "The key for step 6 works only for this one message. When the answer is there, the key is destroyed.", F, color=MUTED)
    S.tags("sc", "S16")
    S.tags("ro", "S18")
    S.tags("pr", "S18")
    S.tags("gw", "S19")
    S.tags("cc", "S31 S20")
    S.tags("mc", "S9")
    S.tags("co", "S11 S12")
S.save(OUT)


# ------------------------------------------------------------------ 14
S, frame, OUT = board("sequence-chat", "Sequence: I ask the assistant", 1640, 960,
                      "\"Swap LeetCode and gym.\" Read from top to bottom. Solid = a request, dashed = the reply.")
with frame:
    x = {}
    for key, left, label, color in [("ph", 30, "My phone", "blue"), ("sv", 470, "Server", "cyan"), ("ru", 950, "Runner", "yellow"), ("db", 1390, "Postgres", "orange")]:
        x[key] = S.lifeline(key, left, 130, 220, 640, label, color)
    S.message(x["ph"], x["sv"], 255, "1. message with its own id", size=F)
    S.message(x["sv"], x["db"], 315, "2. save it, then load plan, facts and memories", size=F)
    S.message(x["sv"], x["ru"], 375, "3. prompt, key for this message", size=F)
    S.message(x["ru"], x["sv"], 435, "4. swap_tasks, through /mcp", size=F)
    S.message(x["sv"], x["db"], 495, "5. check the rules, save", size=F)
    S.message(x["sv"], x["ru"], 555, "6. the new times", style="dashed", size=F)
    S.message(x["ru"], x["sv"], 615, "7. \"Done. Gym...\"", style="dashed", size=F)
    S.message(x["sv"], x["ph"], 675, "8. each word, at once", style="dashed", size=F)
    S.message(x["sv"], x["db"], 735, "9. save the answer and the trace", size=F)
    S.message(x["sv"], x["ph"], 795, "10. done, plan changed", style="dashed", size=F)
    S.text(30, 868, "Steps 4 to 6 are one round of the agent loop. After step 10 the phone syncs, so the alarms move too.\n"
           "If the phone loses the connection after step 1, the server still finishes the work.", F, color=MUTED)
S.save(OUT)


# ------------------------------------------------------------------ 15
S, frame, OUT = board("memory", "What DayGoof remembers, and how it finds it", 1640, 960,
                      "Few things are always in the prompt. Everything else waits in the database until a search finds it (RAG).")
with frame:
    S.zone("z1", 30, 180, 1580, 170, "Always loaded: no search needed", "green")
    S.box("fa", 60, 205, 480, 120, "facts, at most 20\n\"I can't focus after lunch\"", "orange", size=B)
    S.box("fi", 580, 205, 480, 120, "commitments of that day\n\"DBMS lab, 14:00 to 16:00\"", "orange", size=B)
    S.box("pr", 1330, 205, 250, 120, "The prompt", "yellow", size=28)
    S.arrow("fi", "pr", "")
    S.arrow("fa", "pr", "", via=[(300, 337), (1455, 337)])

    S.zone("z2", 30, 400, 1580, 190, "Saving a longer text", "cyan")
    S.box("t1", 60, 430, 260, 130, "My syllabus", "gray", size=B)
    S.box("t2", 420, 430, 300, 130, "split()\npieces of about\n120 words", "green", size=B)
    S.box("t3", 820, 430, 330, 130, "embed(), a moment later\n384 numbers\nfor each piece", "green", size=B)
    S.cylinder("t4", 1310, 420, 270, 145, "chunks", "orange", size=28)
    S.arrow("t1", "t2", "")
    S.arrow("t2", "t3", "")
    S.arrow("t3", "t4", "")

    S.zone("z3", 30, 640, 1580, 220, "Asking: which pieces fit my message?", "blue")
    S.box("q1", 60, 690, 260, 120, "My message", "gray", size=B)
    S.box("q2", 420, 660, 300, 80, "by meaning", "green", size=B)
    S.box("q3", 420, 765, 300, 80, "by words", "green", size=B)
    S.box("q4", 820, 690, 330, 120, "join both rankings\n(RRF)", "green", size=B)
    S.box("q5", 1310, 690, 270, 120, "the best 3 to 6\npieces", "yellow", size=B)
    S.arrow("q1", "q2", "", via=[(370, 750), (370, 700)])
    S.arrow("q1", "q3", "", via=[(370, 750), (370, 805)])
    S.arrow("q2", "q4", "", via=[(770, 700), (770, 750)])
    S.arrow("q3", "q4", "", via=[(770, 805), (770, 750)])
    S.arrow("q4", "q5", "")
    S.text(30, 885, "The pieces that were found go into the prompt too. The AI then answers with my own syllabus in front of it.", F, color=MUTED)
    S.tags("fi", "S13")
    S.tags("t2", "S23")
    S.tags("t3", "S14 S21")
    S.tags("q4", "S15")
    S.tags("pr", "S18")
S.save(OUT)


# ------------------------------------------------------------------ 13
S, frame, OUT = board("okay-daygoof", "Okay DayGoof", 1640, 960,
                      "The upper part always runs, but only inside the phone. The lower part starts after the two words.")
with frame:
    S.zone("z1", 30, 180, 1580, 270, "Always listening. Nothing is stored, nothing is sent", "green")
    S.box("mic", 60, 215, 290, 135, "Microphone\n16,000 numbers\na second", "gray", size=B)
    S.box("piece", 440, 215, 290, 135, "One piece\na fifth of a second", "green", size=B)
    S.box("model", 820, 215, 290, 135, "Small model, 5 MB\nwhich sounds\nwere that?", "yellow", size=B)
    S.box("q", 1200, 215, 380, 135, "Was it\n\"Okay DayGoof\"?", "green", size=B)
    S.arrow("mic", "piece", "")
    S.arrow("piece", "model", "")
    S.arrow("model", "q", "")
    S.arrow("q", "mic", "no: forget it, take the next piece", size=F, via=[(1290, 405), (205, 405)])

    S.zone("z2", 30, 580, 1580, 270, "After the two words", "pink")
    S.box("open", 60, 610, 290, 135, "The screen lights up\nand DayGoof opens", "pink", size=B)
    S.box("ears", 440, 610, 290, 135, "The phone turns\nmy words into text", "blue", size=B)
    S.box("srv", 820, 610, 290, 135, "My server and the\nAI change the plan", "cyan", size=B)
    S.box("say", 1200, 610, 380, 135, "The phone speaks\nthe answer", "pink", size=B)
    S.arrow("q", "open", "yes: let go of the microphone", size=F, via=[(1480, 500), (330, 500)])
    S.arrow("open", "ears", "")
    S.arrow("ears", "srv", "")
    S.arrow("srv", "say", "")
    S.arrow("say", "ears", "anything else?", size=F, via=[(1390, 805), (585, 805)])
    S.text(30, 885, "If I say nothing more, the screen closes and the upper part starts again.", F, color=MUTED)
    S.tags("piece", "A18")
    S.tags("model", "A18")
    S.tags("q", "A17")
    S.tag("A17", 132, 591)
    S.tag("A19", 196, 591)
    S.tags("ears", "A13")
    S.tags("srv", "A14 A16")
    S.tags("say", "A15")
S.save(OUT)

# ------------------------------------------------------------------ 14
S, frame, OUT = board("timer", "The timer and the alarm", 1640, 960,
                      "Both start from the same plan, but they are two different clocks.")
with frame:
    S.box("db", 60, 440, 290, 150, "database.ts\nLeetCode\n09:00 to 10:00", "orange", size=B)

    S.zone("z1", 440, 180, 1170, 270, "The timer: only while I look at the screen", "blue")
    S.box("tick", 480, 235, 300, 135, "setInterval()\nevery second:\nwhat time is it?", "blue", size=B)
    S.box("sum", 870, 235, 300, 135, "countdown()\n10:00 minus\nthe time now", "yellow", size=B)
    S.box("show", 1260, 235, 310, 135, "Hero() draws it\n24:05", "blue", size=B)
    S.arrow("tick", "sum", "")
    S.arrow("sum", "show", "")
    S.arrow("db", "tick", "", via=[(205, 302)])

    S.zone("z2", 440, 570, 1170, 270, "The alarm: always, also with the app closed", "pink")
    S.box("set", 480, 625, 300, 135, "alarms.ts\n\"ring at 09:00\"", "blue", size=B)
    S.box("phone", 870, 625, 300, 135, "The phone's own\nalarm clock waits", "gray", size=B)
    S.box("ring", 1260, 625, 310, 135, "It rings\nuntil I answer", "pink", size=B)
    S.arrow("set", "phone", "")
    S.arrow("phone", "ring", "")
    S.arrow("db", "set", "", via=[(205, 692)])
    S.text(30, 885, "If the timer stops, the alarm still rings. If the plan changes, both follow the new times.", F, color=MUTED)
    S.tags("db", "A1")
    S.tags("show", "A21")
    S.tags("set", "A5")
    S.tags("phone", "A6 A8")
    S.tags("ring", "A7")
S.save(OUT)

# ------------------------------------------------------------------ 15
S, frame, OUT = board("glass", "The glass with its rainbow", 1640, 960,
                      "The slow part happens once. The quick part happens again while I scroll.")
with frame:
    S.zone("z1", 30, 180, 1580, 230, "Once for each photo", "green")
    S.box("photo", 60, 225, 380, 135, "The photo\nfills the screen", "gray", size=B)
    S.box("blur", 630, 225, 380, 135, "blurOnce()\nmakes it soft: slow", "green", size=B)
    S.box("keep", 1200, 225, 380, 135, "The soft photo\nis kept", "green", size=B)
    S.arrow("photo", "blur", "")
    S.arrow("blur", "keep", "")

    S.zone("z2", 30, 530, 1580, 310, "For each dot of a card, on the graphics chip", "yellow")
    S.box("dot", 60, 618, 300, 135, "Where is this dot?\nmiddle: look straight\nedge: look aside", "yellow", size=B)
    S.box("red", 560, 565, 420, 70, "Red looks far aside", "red", size=B)
    S.box("green", 560, 651, 420, 70, "Green looks less far", "green", size=B)
    S.box("blue", 560, 737, 420, 70, "Blue looks least far", "blue", size=B)
    S.box("mix", 1200, 618, 380, 135, "The three together\nare the dot's colour", "pink", size=B)
    S.arrow("dot", "red", "")
    S.arrow("dot", "green", "")
    S.arrow("dot", "blue", "")
    S.arrow("red", "mix", "")
    S.arrow("green", "mix", "")
    S.arrow("blue", "mix", "")
    S.arrow("keep", "red", "all three look at this photo", size=F, via=[(1390, 470), (770, 470)])
    S.text(30, 885, "In the middle all three look at the same place, so there is no rainbow and the photo stays clear.", F, color=MUTED)
    S.tags("mix", "A20")
S.save(OUT)

# ------------------------------------------------------------------ 16
S, frame, OUT = board("customers", "One server for many customers", 1640, 960,
                      "Every phone uses the same server. Each request says whose it is, and each customer has a limit.")
with frame:
    S.box("p1", 30, 215, 270, 110, "Ana's phone\nkey A", "blue", size=B)
    S.box("p2", 30, 415, 270, 110, "Ben's phone\nkey B", "blue", size=B)
    S.box("p3", 30, 615, 270, 110, "Ana's tablet\nkey C", "blue", size=B)

    S.zone("srv", 470, 180, 720, 660, "The one server", "cyan")
    S.box("au", 500, 390, 290, 160, "auth.py\nkey A is Ana,\nkey B is Ben", "red", size=B)
    S.box("si", 500, 215, 290, 110, "signin.py\ngives out the keys", "red", size=B)
    S.box("pl", 870, 390, 290, 160, "planner.py, memory.py\nonly rows of\nthis customer", "green", size=B)
    S.box("us", 500, 640, 290, 160, "usage.py\nroom left today?\nroom this month?", "yellow", size=B)
    S.box("cl", 870, 640, 290, 160, "claude.py\nthe agent loop", "yellow", size=B)

    S.box("go", 1340, 215, 270, 110, "Google, Apple,\nemail service", "gray", size=B)
    S.cylinder("pg", 1340, 380, 270, 180, "Postgres\nuser_id in\nevery table", "orange", size=B)
    S.box("an", 1340, 640, 270, 160, "Claude's API\npaid by me,\nfor each token", "yellow", size=B)

    S.arrow("p1", "au", "", via=[(385, 270), (385, 440)])
    S.arrow("p2", "au", "")
    S.arrow("p3", "au", "", via=[(385, 670), (385, 500)])
    S.arrow("au", "pl", "")
    S.arrow("si", "go", "who is this?", size=F, both=True)
    S.arrow("pl", "pg", "", both=True)
    S.arrow("au", "us", "a chat message", size=F)
    S.arrow("us", "cl", "")
    S.arrow("cl", "an", "", both=True)
    S.arrow("cl", "pl", "tools", size=F, both=True)
    S.text(30, 870, "Ana has two keys, one for each device, but only one account: both show the same plan.\n"
           "The customers never see an address, a QR code or a key. They only see \"Continue with Google\".", F, color=MUTED)
    S.tags("au", "S3")
    S.tags("si", "S27 S29")
    S.tags("us", "S33")
    S.tags("cl", "S31")
S.save(OUT)

# ------------------------------------------------------------------ 17
S, frame, OUT = board("sequence-sign-in", "Sequence: I sign in with Google", 1640, 960,
                      "Read from top to bottom. Solid = a request, dashed = the reply. Apple works the same way.")
with frame:
    x = {}
    for key, left, label, color in [("ap", 30, "The app", "blue"), ("br", 490, "Phone's browser", "gray"), ("sv", 950, "Our server", "cyan"), ("go", 1390, "Google", "yellow")]:
        x[key] = S.lifeline(key, left, 130, 220, 640, label, color)
    S.message(x["ap"], x["br"], 245, "1. secret stays here", size=F)
    S.message(x["br"], x["sv"], 295, "2. /start + fingerprint", size=F)
    S.message(x["sv"], x["br"], 345, "3. go to Google", style="dashed", size=F)
    S.message(x["br"], x["go"], 395, "4. I choose my account on Google's own page", size=F)
    S.message(x["go"], x["br"], 445, "5. back, with Google's code", style="dashed", size=F)
    S.message(x["br"], x["sv"], 495, "6. /callback + code", size=F)
    S.message(x["sv"], x["go"], 545, "7. the code", size=F)
    S.message(x["go"], x["sv"], 595, "8. signed note", style="dashed", size=F)
    S.message(x["sv"], x["br"], 645, "9. our own code", style="dashed", size=F)
    S.message(x["br"], x["ap"], 695, "10. opens the app", style="dashed", size=F)
    S.message(x["ap"], x["sv"], 745, "11. /finish: our code + the secret", size=F)
    S.message(x["sv"], x["ap"], 795, "12. this phone's key", style="dashed", size=F)
    S.text(30, 868, "My Google password is typed only on Google's page (4). Neither the app nor our server ever sees it.\n"
           "Whoever steals the code in step 10 gets nothing, because step 11 also needs the secret from step 1.", F, color=MUTED)
S.save(OUT)

# ------------------------------------------------------------------ 18
S, frame, OUT = board("cost-guard", "The limits that protect my money", 1640, 960,
                      "Each message must pass three questions before it may cost anything, and one more after each round.")
with frame:
    S.box("m", 30, 225, 250, 130, "A message\narrives", "blue", size=B)
    S.box("q1", 370, 225, 320, 130, "Does it need AI?\nshortcut()", "green", size=B)
    S.box("q2", 780, 225, 360, 130, "This month, everybody:\nunder 20 dollars?", "yellow", size=B)
    S.box("q3", 1230, 225, 330, 130, "Today, this customer:\nunder 15 cents?", "yellow", size=B)
    S.box("a1", 370, 490, 320, 130, "Done, for free\n\"undo\", \"skip\"", "green", size=B)
    S.box("a2", 780, 490, 360, 130, "\"I'm taking a break\nuntil next month\"", "red", size=B)
    S.box("a3", 1230, 490, 330, 130, "\"You've used up\ntoday's thinking\"", "red", size=B)
    S.arrow("m", "q1", "")
    S.arrow("q1", "q2", "yes", size=F)
    S.arrow("q2", "q3", "yes", size=F)
    S.arrow("q1", "a1", "no", size=F)
    S.arrow("q2", "a2", "no", size=F)
    S.arrow("q3", "a3", "no", size=F)
    S.zone("lz", 30, 690, 1580, 165, "The agent loop", "cyan")
    S.box("l1", 60, 725, 320, 95, "One call to Claude", "yellow", size=B)
    S.box("l2", 530, 725, 420, 95, "Write down its cost", "orange", size=B)
    S.box("l3", 1100, 725, 480, 95, "Room left? Then one more round", "yellow", size=B)
    S.arrow("l1", "l2", "")
    S.arrow("l2", "l3", "")
    S.arrow("q3", "l1", "yes", size=F, via=[(1602, 290), (1602, 655), (275, 655)])
    S.text(30, 882, "The alarms and the buttons never ask any of this. They work for a customer without any room left, too.", F, color=MUTED)
    S.tags("q1", "S16")
    S.tags("q2", "S33")
    S.tags("q3", "S33")
    S.tags("l1", "S31")
    S.tags("l2", "S34")
S.save(OUT)

# ------------------------------------------------------------------ 19
S, frame, OUT = board("secretary", "The secretary: what happens after Skip", 1640, 960,
                      "It argues once, with a true reason. Then I decide. Green needs no AI, yellow is Claude.")
with frame:
    S.box("al", 30, 215, 280, 130, "The alarm rings\nI press Skip", "red", size=B)
    S.box("sk", 410, 215, 320, 130, "Skipped at once\nmy word counts", "orange", size=B)
    S.box("pb", 830, 215, 350, 130, "push_back()\none true reason", "green", size=B)
    S.box("me", 1290, 215, 320, 130, "I answer\ntap or speak", "blue", size=B)
    S.arrow("al", "sk", "1", size=F)
    S.arrow("sk", "pb", "2", size=F)
    S.arrow("pb", "me", "3", size=F)
    S.zone("az", 30, 430, 1580, 425, "4. Four answers with one clear meaning, or my own words", "gray")
    for i, (words, what, color) in enumerate([
            ("\"15 minutes\nnow\"", "Open again,\nends in 15\nminutes", "green"), ("\"Skip it\nanyway\"", "Stays skipped,\nno more\nquestions", "green"),
            ("\"It's not\nimportant\"", "Taken out,\nundo brings\nit back", "green"), ("\"Something\nurgent\"", "\"What is it?\nHow long?\"", "green"),
            ("My own\nwords", "Claude adds,\nmoves and\nremoves tasks", "yellow")]):
        x = 55 + i * 312
        S.box(f"w{i}", x, 475, 282, 120, words, "pink", size=B)
        S.box(f"d{i}", x, 675, 282, 150, what, color, size=B)
        S.arrow(f"w{i}", f"d{i}", "")
    S.arrow("me", "az", "")
    S.arrow("d3", "d4", "")
    S.text(30, 880, "No internet, or no answer from me? The task stays skipped. It never argues about a break, an appointment or a task that is over.", F, color=MUTED)
    S.tags("pb", "S37")
    S.tags("d0", "S38")
    S.tags("d4", "S18")
S.save(OUT)


# ------------------------------------------------------------------ talking
S, frame, OUT = board("voice-talk", "A conversation, and who does what", 1640, 960,
                      "Everything blue and green runs on my phone, without internet and without cost. Only the middle needs Claude.")
with frame:
    S.zone("in", 30, 190, 1160, 230, "Listening: the microphone stays open", "blue")
    S.box("mic", 55, 250, 230, 140, "Microphone\nin call mode", "blue", size=B)
    S.box("vad", 345, 250, 240, 140, "Silero, Turn.kt\nwho speaks,\nand until when?", "blue", size=B)
    S.box("moon", 645, 250, 220, 140, "Moonshine\nsound to text", "blue", size=B)
    S.box("conv", 925, 250, 240, 140, "conversation.ts\nfinished? echo?\nonly \"um\"?", "blue", size=B)
    S.box("ai", 1340, 440, 270, 170, "My server\nand Claude", "yellow", size=B)
    S.zone("out", 30, 630, 1160, 230, "Speaking", "green")
    S.box("spk", 55, 690, 230, 140, "Loudspeaker", "green", size=B)
    S.box("tts", 465, 690, 270, 140, "Supertonic\ntext to sound", "green", size=B)
    S.box("cut", 895, 690, 270, 140, "voice.ts\ncuts the answer\ninto sentences", "green", size=B)
    S.arrow("mic", "vad", "")
    S.arrow("vad", "moon", "")
    S.arrow("moon", "conv", "")
    S.arrow("conv", "ai", "my sentence", size=F, via=[(1475, 320)])
    S.arrow("ai", "cut", "the answer", size=F, via=[(1475, 760)])
    S.arrow("cut", "tts", "")
    S.arrow("tts", "spk", "")
    S.arrow("spk", "mic", "", style="dashed")
    S.text(190, 455, "Echo: the microphone hears\nDayGoof, too. The call mode and\nour own check filter it out.", F, color=MUTED)
    S.arrow("conv", "cut", "", style="dashed")
    S.text(640, 455, "I interrupt: the voice stops,\nand the rest of the old\nanswer is never spoken.", F, color=MUTED)
    S.text(30, 885, "It starts to understand after 0.32 seconds of silence, and answers after 0.64. While Claude thinks, it says \"Okay\".", F, color=MUTED)
    S.tags("vad", "A27")
    S.tags("conv", "A26")
    S.tags("cut", "A15")
    S.tags("tts", "A28")
S.save(OUT)


# ------------------------------------------------------------------ cards
S, frame, OUT = board("cards", "Asking and showing before doing", 1640, 960,
                      "Two ways in which the assistant lets me decide. Yellow is Claude, green needs no AI.")
with frame:
    S.zone("q", 30, 190, 1580, 300, "1. Something is missing: question cards", "gray")
    S.box("a1", 55, 270, 270, 150, "\"Add gym\"\nHow long?\nWhen?", "pink", size=B)
    S.box("a2", 445, 270, 270, 150, "ask_me\nall questions\nin one call", "yellow", size=B)
    S.box("a3", 835, 270, 270, 150, "The phone shows\none card after\nthe other", "green", size=B)
    S.box("a4", 1290, 270, 295, 150, "Claude gets all\nanswers in\none message", "yellow", size=B)
    S.arrow("a1", "a2", "")
    S.arrow("a2", "a3", "")
    S.arrow("a3", "a4", "I tap", size=F)
    S.zone("p", 30, 540, 1580, 300, "2. A whole new day: first the plan, then the change", "gray")
    S.box("b1", 55, 620, 270, 150, "\"Plan my\nevening\"", "pink", size=B)
    S.box("b2", 445, 620, 270, 150, "set_schedule\nClaude sends\nthe new day", "yellow", size=B)
    S.box("b3", 835, 620, 270, 150, "Trial: save it\nwith all rules,\nthen take it back", "green", size=B)
    S.box("b4", 1290, 620, 295, 150, "\"Use this plan\"\nreally saves it,\nwithout Claude", "green", size=B)
    S.arrow("b1", "b2", "")
    S.arrow("b2", "b3", "")
    S.arrow("b3", "b4", "I see it", size=F)
    S.text(30, 870, "The loop of the AI ends as soon as the cards are shown, so nothing is paid for a text that nobody needs.\n"
           "If my day changes before I accept, the version differs, and Claude plans again.", F, color=MUTED)
    S.tags("a2", "S39")
    S.tags("a3", "A29")
    S.tags("b3", "S40")
S.save(OUT)
