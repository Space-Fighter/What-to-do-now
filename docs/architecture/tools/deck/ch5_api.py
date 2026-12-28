from kinds import *

chapter(4, "ch-api", "The API, endpoint by endpoint", "Every request that my server accepts: who sends it, what is inside, what comes back, and which table it changes.")

slide("http", "What a request and a reply look like", cols(
    col(836, sec("The request (from the phone)", [], "blue", first=True), code([(1, "GET /v1/sync?from=2026-12-28"), (2, "Authorization: Bearer 8sK2..."), (3, 'If-None-Match: "2026-12-28:7"')], 836),
        sec("What the numbers mean", ["**The method and the address.** GET means “give me”, POST means “take this”. After the ? come small details, here the first day.", "**A header** with my secret key. Headers are extra facts about the request.", "**Another header:** “I already have version 7”."], "yellow", numbered=True)),
    col(836, sec("The reply (from the server)", [], "teal", first=True), code([(1, "200 OK"), (2, 'ETag: "2026-12-28:8"'), (3, '{ "days": [ { "day": "2026-12-28", ... } ] }')], 836),
        sec("What the numbers mean", ["**The status code** says how it went. We use 200 (fine), 304 (nothing changed), 400 (bad data), 401 (I don’t know you) and 500 (my mistake).", "**A header** with the new version.", "**The body:** the data itself, written as JSON. JSON is text with names and values, which every language can read."], "yellow", numbered=True))),
    "HTTP is the name of this format. Your browser uses it for every page you open.")

slide("api-map", "All endpoints on one page", '<div class="cols">' + table([("Endpoint", 370, "teal"), ("Who uses it", 210, ""), ("What it does", 620, ""), ("Tables it changes", 528, "")], [
    ["GET /v1/sync", "Phone", "[[e-get-sync|Gives]] the next seven days, if they changed", "None"],
    ["POST /v1/progress", "Phone", "[[e-post-progress|Stores]] the buttons I pressed", "progress_log"],
    ["GET /v1/history", "Phone", "[[e-get-history|Counts]] the finished tasks of past days", "None"],
    ["/mcp  get_schedule", "Claude", "[[e-get_schedule|Reads]] one day and my notes", "None"],
    ["/mcp  set_schedule", "Claude", "[[e-set_schedule|Saves]] a whole day", "schedules, blocks"],
    ["/mcp  update_block", "Claude", "[[e-update_block|Changes]] one task", "blocks, schedules"],
    ["/mcp  delete_block", "Claude", "[[e-delete_block|Takes]] one task out of the plan", "blocks, schedules"],
    ["/mcp  get_progress", "Claude", "[[e-get_progress|Lists]] what I finished", "None"],
    ["/mcp  add_note", "Claude", "[[e-add_note|Stores]] something I said", "notes"]], 1728) + "</div>",
    "Every request also updates last_used_at in api_tokens, because the key check does that.", "Every request also updates last_used_at in api_tokens, during the key check.")

slide("etag", "Idea: don’t send what I already have", dia({
    "p1": (0, 40, 400, 110, "**Phone**\n“I have version 7”", "blue"), "s1": (1000, 40, 480, 110, "**Server**\nthe newest is 7", "teal"),
    "p2": (0, 330, 400, 110, "**Phone**\n“I have version 7”", "blue"), "s2": (1000, 330, 480, 110, "**Server**\nthe newest is 8", "teal")},
    [("p1", "r:0.3", "s1", "l:0.3", "Anything new?"), ("s1", "l:0.75", "p1", "r:0.75", "304: no. (no data sent)", {"at": (470, 130), "w": 460, "dash": 1}),
     ("p2", "r:0.3", "s2", "l:0.3", "Anything new?"), ("s2", "l:0.75", "p2", "r:0.75", "200: yes, here is version 8", {"at": (470, 420), "w": 460, "dash": 1})],
    [(0, 540, 820, "**This is a conditional request.** The phone sends a short text that describes its copy, called an **ETag**. The server compares it with its own."),
     (908, 540, 820, "**Why it matters:** the phone asks about 96 times a day (every 15 minutes), but the plan changes only a few times. Almost every answer is empty."),
     (0, 740, 820, "**You use it daily:** browsers do the same with pictures, so a page opens faster the second time."),
     (908, 740, 820, "**In our code:** getSync() makes the ETag, and [[S5|src/index.ts]] compares it.")]),
    "96 = 24 hours × 4 per hour. Android may run it less often while the phone sleeps.")

slide("outbox", "Idea: the outbox, and why repeating is safe", dia({
    "b": (0, 60, 300, 120, "**I press Done**\nno internet", "blue"), "o": (440, 60, 340, 120, "**outbox**\nid e5b0f2, done", "orange"),
    "s": (1100, 60, 300, 120, "**Server**\nsaves e5b0f2", "teal"), "x": (440, 320, 340, 120, "**Still in the outbox**\nso send it again", "orange"), "s2": (1100, 320, 300, 120, "**Server**\nknows e5b0f2: ignore", "teal")},
    [("b", "r", "o", "l", "save"), ("o", "r", "s", "l", "send"), ("s", "b", "x", "t", "the reply is lost", {"at": (880, 215), "w": 260, "dash": 1, "color": "coral", "route": "elbow"}), ("x", "r", "s2", "l", "send again")],
    [(0, 520, 820, "**The problem:** when a reply is lost, the phone can’t know if the server got the message. If it doesn’t resend, the press may be gone. If it resends, it may count twice."),
     (908, 520, 820, "**The solution has two parts.** The phone keeps the press in an **outbox** until the server confirms it. And each press has its own id, so a copy is easy to recognise."),
     (0, 740, 820, "**Idempotent** is the word for “doing it twice has the same result as doing it once”. A lift button is idempotent: pressing it five times calls one lift."),
     (908, 740, 820, "**In our code:** the outbox is in [[A3|SyncRepository.kt]]. The line `on conflict (id) do nothing` in [[S8|saveAnswer()]] ignores the copy.")]),
    "Payments work the same way. Without it, a bad connection could charge you twice.")

for n in ENDPOINTS:
    endpoint_slide(n)
