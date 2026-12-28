"""DayPilot architecture diagrams (Excalidraw). Source of truth for all seven boards.

Regenerate:  python docs/architecture/diagrams.py
Export PNGs: python docs/architecture/tools/render.py

Boards are about 1600 px wide with text of 18 px or more, so they stay readable on a slide.
"""
import json
import os
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tools"))
from excal import MUTED, Sheet  # noqa: E402

# Colours always mean the same thing: see COLORS in tools/excal.py.
B = 19  # normal box text


def board(name, title, w, h, subtitle):
    """One board per file. Returns the sheet and its frame context."""
    s = Sheet()
    return s, s.frame(name, title, w, h, subtitle), os.path.join(HERE, name + ".excalidraw")


# ------------------------------------------------------------------ 1
S, frame, OUT = board("system-overview", "DayPilot: system overview", 1640, 850,
                      "I talk to Claude. Claude writes the plan to my server. My phone copies it, rings, speaks and reports back.")
with frame:
    S.box("me", 40, 300, 150, 110, "Me", "gray", shape="ellipse", size=22)
    S.box("claude", 320, 290, 230, 130, "Claude chat\n(claude.ai)\nall the AI is here", "yellow", size=B)

    S.zone("srv", 720, 170, 340, 580, "My server (Cloudflare + Neon)", "cyan")
    S.box("mcp", 750, 210, 280, 110, "/mcp\n6 tools for Claude", "cyan", size=B)
    S.box("rest", 750, 610, 280, 110, "/v1\nsync + progress for phone", "cyan", size=B)
    S.cylinder("pg", 770, 390, 240, 150, "Postgres\nplan · progress · notes", "orange", size=B)

    S.zone("app", 1230, 170, 370, 580, "Phone app (Android first)", "blue")
    S.box("cache", 1260, 610, 310, 110, "Local copy of the plan\nworks with no internet", "orange", size=B)
    S.box("alarm", 1260, 390, 310, 130, "Alarm rings,\nthen the phone\nspeaks the task", "blue", size=B)
    S.box("btn", 1260, 210, 310, 110, "Done · Snooze 10 · Skip", "pink", size=20)

    S.arrow("me", "claude", "1. my day", size=18)
    S.arrow("claude", "mcp", "2. set_schedule", size=18, via=[(635, 355), (635, 265)])
    S.arrow("mcp", "pg", "", both=True)
    S.arrow("pg", "rest", "", both=True)
    S.arrow("rest", "cache", "3. sync", size=18, via=[(1145, 695)])
    S.arrow("cache", "alarm", "4. on time", size=18)
    S.arrow("alarm", "btn", "5. I answer", size=18)
    S.arrow("btn", "rest", "6. log", style="dashed", size=18, via=[(1145, 265), (1145, 635)])
    S.text(40, 500, "7. \"How did today go?\"\n    Claude calls get_progress\n    and reads step 6 back.", 20)
    S.text(40, 640, "No AI key on the phone or\non the server. Other AI agents\ncan use the same /mcp address.", 18, color=MUTED)
    S.text(40, 795, "Solid arrow = main path.  Dashed arrow = sent in the background, retried until it arrives.\n"
           "Small tags such as S9 = the slide in architecture.pptx that explains that code.", 18, color=MUTED)
    S.tags("mcp", "S9")
    S.tags("rest", "S5")
    S.tags("pg:top", "S1")
    S.tags("btn", "A8")
    S.tags("alarm", "A7")
    S.tags("cache", "A1")
S.save(OUT)


# ------------------------------------------------------------------ 2
S, frame, OUT = board("mcp-server", "MCP server", 1640, 900,
                      "One small TypeScript program with two doors: /mcp for AI agents, /v1 for the phone. Both use the same functions.")
with frame:
    S.box("claude", 40, 220, 230, 110, "Claude\n(later: other agents)", "yellow", size=B)
    S.box("phone", 40, 600, 230, 110, "Phone app", "blue", size=B)

    S.zone("w", 400, 170, 840, 620, "Cloudflare Worker (free plan, never sleeps)", "cyan")
    S.box("auth", 430, 380, 200, 180, "requireToken\nwho is calling?\nagent or device?\n\nno match: 401", "red", size=18)
    S.box("tools", 730, 210, 480, 190,
          "/mcp  createMcpHandler\nget_schedule · set_schedule\nupdate_block · delete_block\nget_progress · add_note",
          "cyan", size=20)
    S.box("rest", 730, 590, 480, 150, "/v1  Hono routes\nGET /v1/sync · POST /v1/progress\nGET /v1/history", "cyan", size=20)
    S.box("core", 730, 455, 480, 80, "planner.ts: the rules (zod checks + SQL)", "green", size=20)

    S.box("hd", 1360, 230, 240, 120, "Hyperdrive\nkeeps database\nconnections open", "cyan", size=18)
    S.cylinder("pg", 1360, 450, 240, 170, "Neon Postgres\n6 tables", "orange", size=20)

    S.arrow("claude", "auth", "agent token", size=18, via=[(330, 275), (330, 440)])
    S.arrow("phone", "auth", "device token", size=18, via=[(330, 655), (330, 500)])
    S.arrow("auth", "tools", "", via=[(680, 470), (680, 305)])
    S.arrow("auth", "rest", "", via=[(680, 470), (680, 665)])
    S.arrow("tools", "core", "")
    S.arrow("rest", "core", "")
    S.arrow("core", "hd", "", via=[(1295, 495), (1295, 290)])
    S.arrow("hd", "pg", "")
    S.text(40, 820, "Deploy: npx wrangler deploy   →   https://daypilot.<your-name>.workers.dev/mcp", 20)
    S.text(40, 855, "The Worker remembers nothing between requests, so Cloudflare can run as many copies as needed.", 18, color=MUTED)
    S.tags("auth", "S3")
    S.tags("tools", "S9")
    S.tags("rest", "S5")
    S.tags("core", "S2 S6 S7 S8")
    S.tags("hd", "S4")
    S.tags("pg:top", "S1")
S.save(OUT)


# ------------------------------------------------------------------ 3
S, frame, OUT = board("android-app", "Android app", 1640, 960,
                      "Screens only read the local database. Alarms are handed to Android itself, so they ring with the app closed.")
with frame:
    S.zone("ui", 40, 170, 330, 640, "Screens (Compose)", "blue")
    S.box("today", 70, 210, 270, 100, "Today\ntimeline of blocks", "blue", size=B)
    S.box("hist", 70, 370, 270, 100, "History\nstreak · completion %", "blue", size=B)
    S.box("set", 70, 530, 270, 120, "Settings\nserver URL · token\nvoice · speed", "blue", size=B)
    S.box("perm", 70, 690, 270, 90, "Setup checklist\npermissions", "pink", size=B)

    S.zone("data", 490, 170, 480, 640, "Sync and local copy", "orange")
    S.cylinder("room", 580, 220, 300, 150, "Room database\nblocks · progress outbox", "orange", size=B)
    S.box("sync", 540, 450, 380, 130, "SyncWorker (WorkManager)\napp opened · pull to refresh\nabout every 15 min", "green", size=B)
    S.box("srv", 580, 680, 300, 90, "Server /v1", "cyan", size=B)

    S.zone("al", 1090, 170, 510, 640, "Alarm (works offline)", "red")
    S.box("sch", 1120, 210, 450, 90, "AlarmScheduler\nsetAlarmClock for each block", "blue", size=B)
    S.box("rec", 1120, 360, 450, 90, "AlarmReceiver → AlarmService\nkeeps running while it rings", "red", size=B)
    S.box("full", 1120, 510, 450, 90, "Full-screen alarm + ringtone\nthen TextToSpeech speaks", "red", size=B)
    S.box("ans", 1120, 680, 450, 90, "Done · Snooze 10 min · Skip", "pink", size=20)

    S.arrow("today", "room", "", via=[(430, 260)])
    S.arrow("hist", "room", "", via=[(430, 420), (430, 325)])
    S.arrow("room", "sync", "", both=True)
    S.arrow("sync", "srv", "", both=True)
    S.arrow("room", "sch", "", via=[(1030, 260)])
    S.arrow("sch", "rec", "")
    S.arrow("rec", "full", "")
    S.arrow("full", "ans", "")
    S.arrow("ans", "room", "", style="dashed", via=[(1030, 725), (1030, 325)])
    S.text(40, 850, "Dashed: the answer is saved on the phone first, then SyncWorker sends it.", 18)
    S.text(40, 885, "BootReceiver sets every alarm again after a restart, an app update, or a clock or time-zone change.", 18, color=MUTED)
    S.tags("today", "A10")
    S.tags("hist", "A11")
    S.tags("set", "A11 A12")
    S.tags("room:top", "A1")
    S.tags("sync", "A3 A4")
    S.tags("srv", "A2")
    S.tags("sch", "A5")
    S.tags("rec", "A6 A7")
    S.tags("full", "A8 A9")
    S.tags("ans", "A8")
S.save(OUT)


# ------------------------------------------------------------------ 4
S, frame, OUT = board("sequence-plan-update", "Sequence: I change my plan", 1640, 960,
                      "Read from top to bottom. Solid = a request, dashed = the reply.")
with frame:
    x = {}
    for key, left, label, color in [("me", 40, "Me", "gray"), ("cl", 350, "Claude", "yellow"),
                                    ("sv", 670, "Server", "cyan"), ("db", 990, "Postgres", "orange"),
                                    ("ph", 1330, "Phone app", "blue")]:
        x[key] = S.lifeline(key, left, 130, 230, 630, label, color)
    F = 18
    S.message(x["me"], x["cl"], 260, "1. \"I'm running late\"", size=F)
    S.message(x["cl"], x["sv"], 315, "2. get_schedule(today)", size=F)
    S.message(x["sv"], x["cl"], 370, "3. blocks + notes", style="dashed", size=F)
    S.message(x["cl"], x["sv"], 425, "4. set_schedule(...)", size=F)
    S.message(x["sv"], x["db"], 480, "5. save, version 7 → 8", size=F)
    S.message(x["sv"], x["cl"], 535, "6. saved", style="dashed", size=F)
    S.message(x["cl"], x["me"], 590, "7. \"Done, moved\"", style="dashed", size=F)
    S.message(x["ph"], x["sv"], 645, "8. GET /v1/sync (\"I have version 7\")", size=F)
    S.message(x["sv"], x["ph"], 700, "9. version 8 + blocks", style="dashed", size=F)
    S.box("re", 1300, 735, 290, 60, "10. reset alarms", "green", size=20)
    S.note("n", 40, 850, 1560, 85,
           "Steps 8 to 10 run when I open the app, when I pull to refresh, and about every 15 minutes in the background.\n"
           "Nothing changed? The server answers \"304, same as before\" with no data.", "yellow", size=18)
    S.tag("S9", 775, 322)
    S.tag("S7", 910, 487)
    S.tag("A2", 1390, 652)
    S.tag("S5", 890, 707)
    S.tag("A5", 1582, 722)
S.save(OUT)


# ------------------------------------------------------------------ 5
S, frame, OUT = board("sequence-alarm-fires", "Sequence: an alarm fires", 1640, 960,
                      "Steps 1 to 5 need no internet. The answer waits on the phone until the server confirms it.")
with frame:
    x = {}
    for key, left, label, color in [("an", 40, "Android", "gray"), ("ap", 350, "DayPilot app", "blue"),
                                    ("me", 670, "Me", "pink"), ("sv", 990, "Server", "cyan"),
                                    ("cl", 1330, "Claude", "yellow")]:
        x[key] = S.lifeline(key, left, 130, 230, 630, label, color)
    S.message(x["an"], x["ap"], 260, "1. it is 09:00", size=F)
    S.message(x["ap"], x["me"], 315, "2. full screen + ringtone", size=F)
    S.message(x["ap"], x["me"], 370, "3. speaks the task", size=F)
    S.message(x["me"], x["ap"], 425, "4. taps Done", size=F)
    S.box("save", 325, 450, 280, 56, "5. save on phone", "green", size=20)
    S.message(x["ap"], x["sv"], 565, "6. POST /v1/progress (retried until it works)", size=F)
    S.message(x["sv"], x["ap"], 620, "7. saved", style="dashed", size=F)
    S.message(x["cl"], x["sv"], 690, "8. get_progress", size=F)
    S.message(x["sv"], x["cl"], 745, "9. done / skipped / %", style="dashed", size=F)
    S.note("n", 40, 850, 1560, 85,
           "Snooze: logged, and the same alarm rings again 10 minutes later.   Skip: logged, the alarm stops.\n"
           "No answer for 3 minutes: the sound stops, a notification stays, and Claude sees \"no answer\".", "yellow", size=18)
    S.tag("A6", 455, 267)
    S.tag("A8", 518, 322)
    S.tag("A9", 518, 377)
    S.tag("A3", 597, 437)
    S.tag("A2", 560, 572)
    S.tag("S8", 1095, 627)
    S.tag("S9", 1430, 697)
    S.tag("S8", 1200, 752)
S.save(OUT)


# ------------------------------------------------------------------ 6
# The words for every table live in tools/db-tables.json, which the deck reads too.
TABLES = json.loads((Path(__file__).parent / "tools" / "db-tables.json").read_text(encoding="utf-8"))
S, frame, OUT = board("data-model", "Database: every table and every column", 1640, 2960,
                      "First how the tables connect, then what each column holds, with an example value.")
with frame:
    S.box("m1", 40, 170, 230, 90, "users\na person", "gray", size=20)
    S.box("m2", 460, 170, 250, 90, "schedules\na day's plan", "orange", size=20)
    S.box("m3", 900, 170, 250, 90, "blocks\na task", "orange", size=20)
    S.box("m4", 1340, 170, 260, 90, "progress_log\na button press", "orange", size=20)
    S.box("m5", 40, 360, 230, 90, "api_tokens\na secret key", "red", size=20)
    S.box("m6", 460, 360, 250, 90, "notes\nwhat I told Claude", "orange", size=20)
    S.arrow("m1", "m2", "has many", size=18)
    S.arrow("m2", "m3", "has many", size=18)
    S.arrow("m3", "m4", "has many", size=18)
    S.arrow("m1", "m5", "has many", size=18)
    S.arrow("m1", "m6", "", via=[(296, 215), (296, 405)])
    S.text(900, 350, "Read an arrow as a sentence:\n\"One person has many schedules.\n One schedule has many blocks.\"\nThe table at the arrow's tip stores the id\nof the row it belongs to.", 19, color=MUTED)
    y = 530
    for t in TABLES:
        y = S.explained_table(t["name"], 40, y, 1560, t["name"], t["about"], t["columns"], t["color"]) + 60
    S.tags("m2", "S1 S7")
    S.tags("m3", "S1 S7")
    S.tags("m4", "S8")
    S.tags("m5", "S3")
    S.tags("m6", "S9")
S.save(OUT)


# ------------------------------------------------------------------ 7
S, frame, OUT = board("data-model-why", "Why the database looks like this", 1640, 1230,
                      "Nine choices behind the columns. Each card says what we chose, why, and what would go wrong without it.")
with frame:
    cards = [
        ("1. Each day has a version number",
         "The phone asks \"is there anything newer\nthan version 7?\" Usually the answer is no,\nand nothing needs to be downloaded.\n\n"
         "Without it, the phone would download the\nwhole week every 15 minutes.", "orange"),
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
        S.note(f"c{i}", 40 + i % 3 * 530, 150 + i // 3 * 350, 500, 320, f"{title}\n\n{body}", color, size=20)
S.save(OUT)
