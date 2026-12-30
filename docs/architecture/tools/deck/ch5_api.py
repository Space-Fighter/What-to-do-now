from kinds import *

chapter(4, "ch-api", "The API, endpoint by endpoint", "Every request that my server accepts: who sends it, what is inside, what comes back, and which table it changes.")

slide("http", "What a request and a reply look like", cols(
    col(836, sec("The request (from the phone)", [], "blue", first=True), code([(1, "GET /v1/sync?from=2026-12-28"), (2, "Authorization: Bearer 8sK2..."), (3, 'If-None-Match: "2026-12-28:7"')], 836),
        sec("What the numbers mean", ["**The method and the address.** GET means “give me”, POST means “take this”. After the ? come small details, here the first day.", "**A header** with my secret key. Headers are extra facts about the request.", "**Another header:** “I already have version 7”."], "yellow", numbered=True)),
    col(836, sec("The reply (from the server)", [], "teal", first=True), code([(1, "200 OK"), (2, 'ETag: "2026-12-28:8"'), (3, '{ "days": [ { "day": "2026-12-28", ... } ] }')], 836),
        sec("What the numbers mean", ["**The status code** says how it went. We use 200 (fine), 304 (nothing changed), 400 (bad data), 401 (I don’t know you), 409 (already working on it), 429 (too many) and 500 (my mistake).", "**A header** with the new version.", "**The body:** the data itself, written as JSON. JSON is text with names and values, which every language can read."], "yellow", numbered=True))),
    "HTTP is the name of this format. Your browser uses it for every page you open.")

W = [("Endpoint", 400, "teal"), ("What it does", 750, ""), ("Tables it changes", 578, "")]
slide("api-map", "All endpoints for the phone, and the runner’s own", '<div class="cols">' + table(W, [
    ["GET /v1/sync", "[[e-get-sync|Gives]] the next seven days, if they changed", "None"],
    ["POST /v1/progress", "[[e-post-progress|Stores]] the buttons I pressed", "progress_log, schedules"],
    ["GET /v1/history", "[[e-get-history|Counts]] the finished tasks of past days", "None"],
    ["POST /v1/chat", "[[e-post-chat|Takes]] a message to the assistant and streams the answer", "messages, traces, and what the tools change"],
    ["GET /v1/chat", "[[e-get-chat|Gives]] the newest messages", "None"],
    ["GET /v1/memory", "[[e-get-memory|Shows]] what DayGoof remembers about me", "None"],
    ["DELETE /v1/memory/{id}", "[[e-delete-memory|Forgets]] one of these things", "facts, commitments or documents"],
    ["GET /v1/connect-code", "[[e-get-connect-code|Draws]] the QR code that connects the phone", "None"],
    ["GET /connect", "[[e-get-connect|Shows]] the page with this code. It needs no key", "None"],
    ["POST /run", "[[e-post-run|Runs]] the agent loop. It belongs to the runner, and only our server can reach it", "None"],
    ["GET /health", "Says that the program runs. It needs no key", "None"],
    ["GET /ready", "Says that the program also reaches the database. It needs no key", "None"]], 1728) + "</div>",
    "The app uses all of them: the first three to keep the plan up to date, the chat ones on Talk, and the memory ones in Settings.",
    "Customers also have nine endpoints for [[api-map-customers|signing in and their account]].")
slide("api-map-customers", "All endpoints for signing in and for the account", '<div class="cols">' + table([("Endpoint", 560, "teal"), ("What it does", 700, ""), ("Tables it changes", 468, "")], [
    ["GET /v1/auth/ways", "[[e-get-auth-ways|Says]] which buttons to show", "None"],
    ["GET /v1/auth/{way}/start", "[[e-get-auth-start|Sends]] the browser to Google or Apple", "sign_ins"],
    ["GET /v1/auth/{way}/callback", "[[e-get-auth-callback|Receives]] the customer again, and opens the app", "sign_ins, users, identities"],
    ["POST /v1/auth/finish", "[[e-post-auth-finish|Gives]] the phone its key", "sign_ins, api_tokens"],
    ["POST /v1/auth/email", "[[e-post-auth-email|Sends]] six digits", "email_codes"],
    ["POST /v1/auth/email/check", "[[e-post-auth-email-check|Checks]] the digits and gives the phone its key", "email_codes, users, api_tokens"],
    ["POST /v1/auth/sign-out", "[[e-post-auth-sign-out|Ends]] the key of this phone", "api_tokens"],
    ["GET /v1/account", "[[e-get-account|Shows]] who I am and how much of today is used", "None"],
    ["DELETE /v1/account", "[[e-delete-account|Deletes]] everything about me", "All that belong to a customer"]], 1728) + "</div>",
    "The first six need no key, because the phone has none yet. The last three need the device key.",
    "The first six need no key, because the phone has none yet. The ideas behind them are in [[ch-customers|chapter 8]].")
slide("tool-map", "All 18 tools behind /mcp", '<div class="cols">' + table([("Tool", 400, "teal")] + W[1:], [
    ["get_schedule", "[[e-get_schedule|Reads]] one day with everything that matters", "None"],
    ["ask_me", "[[e-ask_me|Shows]] me question cards", "None"],
    ["set_schedule", "[[e-set_schedule|Plans]] a whole day, and saves it when I agree", "schedules, blocks, plan_changes"],
    ["add_tasks", "[[e-add_tasks|Adds]] tasks to a day", "schedules, blocks, plan_changes"],
    ["update_block, delete_block", "[[e-update_block|Change]] or [[e-delete_block|remove]] one task", "schedules, blocks, plan_changes"],
    ["shift_tasks, swap_tasks", "[[e-shift_tasks|Move]] all open tasks, or [[e-swap_tasks|swap]] two", "schedules, blocks, plan_changes"],
    ["undo_last_change", "[[e-undo_last_change|Takes back]] the last change", "schedules, blocks, plan_changes"],
    ["answer_task", "[[e-answer_task|Marks]] a task as done or skipped", "progress_log, schedules"],
    ["get_progress, get_fixed_times", "[[e-get_progress|List]] what I finished, and [[e-get_fixed_times|what can’t move]]", "None"],
    ["remember_fact, add_fixed_times", "[[e-remember_fact|Save]] an everyday fact, or [[e-add_fixed_times|times]] I can’t move", "facts, commitments"],
    ["add_note, save_document", "[[e-add_note|Save]] something I said, or [[e-save_document|a longer text]]", "documents, chunks"],
    ["search_memory, forget", "[[e-search_memory|Find]] something in my texts, or [[e-forget|forget]] it", "None, or what is forgotten"]], 1728) + "</div>",
    "All tools share one address, /mcp. The AI names the tool it wants.",
    "Claude’s own app and the assistant inside DayGoof use the same tools.")

slide("etag", "Idea: don’t send what I already have", dia({
    "p1": (0, 40, 400, 110, "**Phone**\n“I have version 7”", "blue"), "s1": (1000, 40, 480, 110, "**Server**\nthe newest is 7", "teal"),
    "p2": (0, 330, 400, 110, "**Phone**\n“I have version 7”", "blue"), "s2": (1000, 330, 480, 110, "**Server**\nthe newest is 8", "teal")},
    [("p1", "r:0.3", "s1", "l:0.3", "Anything new?"), ("s1", "l:0.75", "p1", "r:0.75", "304: no. (no data sent)", {"at": (470, 130), "w": 460, "dash": 1}),
     ("p2", "r:0.3", "s2", "l:0.3", "Anything new?"), ("s2", "l:0.75", "p2", "r:0.75", "200: yes, here is version 8", {"at": (470, 420), "w": 460, "dash": 1})],
    [(0, 540, 820, "**This is a conditional request.** The phone sends a short text that describes its copy, called an **ETag**. The server compares it with its own."),
     (908, 540, 820, "**Why it matters:** the phone asks many times a day, but the plan changes only a few times. Most answers are empty."),
     (0, 740, 820, "**You use it daily:** browsers do the same with pictures, so a page opens faster the second time."),
     (908, 740, 820, "**In our code:** read_sync() makes the ETag, and [[S5|src/main.py]] compares it.")]),
    "ETag is short for entity tag.")

slide("outbox", "Idea: the outbox, and why repeating is safe", dia({
    "b": (0, 60, 300, 120, "**I press Done**\nno internet", "blue"), "o": (440, 60, 340, 120, "**outbox**\nid e5b0f2, done", "orange"),
    "s": (1100, 60, 300, 120, "**Server**\nsaves e5b0f2", "teal"), "x": (440, 320, 340, 120, "**Still in the outbox**\nso send it again", "orange"), "s2": (1100, 320, 300, 120, "**Server**\nknows e5b0f2: ignore", "teal")},
    [("b", "r", "o", "l", "save"), ("o", "r", "s", "l", "send"), ("s", "b", "x", "t", "the reply is lost", {"at": (880, 215), "w": 260, "dash": 1, "color": "coral", "route": "elbow"}), ("x", "r", "s2", "l", "send again")],
    [(0, 520, 820, "**The problem:** when a reply is lost, the phone can’t know if the server got the message. If it doesn’t resend, the press may be gone. If it resends, it may count twice."),
     (908, 520, 820, "**The solution has two parts.** The phone keeps the press in an **outbox** until the server confirms it. And each press has its own id, so a copy is easy to recognise."),
     (0, 740, 820, "**Idempotent** is the word for “doing it twice has the same result as doing it once”. A lift button is idempotent: pressing it five times calls one lift."),
     (908, 740, 820, "**In our code:** the outbox is in [[A3|sync.ts]]. On the server, `on_conflict_do_nothing` in save_answer() ignores the copy.")]),
    "Payments work the same way. Without it, a bad connection could charge you twice.")

for n in ENDPOINTS:
    endpoint_slide(n)
