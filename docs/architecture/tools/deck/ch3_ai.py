from kinds import *

chapter(2, "ch-ai", "AI system design", "How a program that only predicts text can change a schedule on my phone. This chapter covers the agent loop, tools, MCP, memory and safety.")

slide("llm", "What an AI model really does", dia({
    "in": (0, 60, 560, 150, "**Text goes in**\n“The capital of India is”", "gray"),
    "m": (664, 60, 400, 150, "**The model**\nguesses the next piece", "yellow"),
    "o1": (1208, 0, 520, 80, "Delhi   92%", "green"), "o2": (1208, 100, 520, 80, "New   6%", "gray"), "o3": (1208, 200, 520, 80, "a   0.1%", "gray")},
    [("in", "r", "m", "l", ""), ("m", "r", "o2", "l", "", {"route": "straight"})],
    [(0, 330, 1728, "A large language model (LLM), such as Claude, reads text and predicts the next small piece of text, called a **token**. It adds that piece and repeats. (The percentages here are only an example.) From this simple rule come three limits that shape our design:"),
     (0, 540, 530, "**It can’t act.** It only produces text. It can’t open a database or ring a phone. So we give it **tools**."),
     (599, 540, 530, "**It forgets.** A new chat starts empty. So we store plans, progress and notes in **our database**."),
     (1198, 540, 530, "**It can be wrong.** It may put two tasks at the same time. So **ordinary code checks** everything it sends.")]),
    "The next slides take these three limits one at a time.")

slide("agent-loop", "The agent loop: how Claude gets things done", dia({
    "goal": (0, 40, 330, 150, "**My message**\n“I’m running late, fix my day”", "gray"),
    "think": (520, 40, 420, 150, "**1. Think**\nWhat do I need next?", "yellow"),
    "act": (1240, 40, 420, 150, "**2. Act**\nAsk for a tool", "teal"),
    "see": (1240, 420, 420, 150, "**3. Observe**\nRead the tool’s result", "blue"),
    "done": (0, 420, 330, 150, "**Finished?**\nThen answer me", "green")},
    [("goal", "r", "think", "l", ""), ("think", "r", "act", "l", "needs a tool"), ("act", "b", "see", "t", "our server\nruns it", {"w": 170}),
     ("see", "l", "think", "b:0.7", "the result goes back in", {"route": "hv", "at": (840, 440), "w": 360}), ("think", "b:0.2", "done", "r", "no more\ntools needed", {"route": "vh", "at": (400, 270), "w": 190})],
    [(0, 650, 820, "**An agent is a model running in a loop.** It thinks, uses a tool, looks at the result, and thinks again. It stops when it has enough to answer."),
     (908, 650, 820, "**Who runs the loop?** Claude’s own app does. We don’t write it. Our server only supplies the tools and runs them when asked. That is why we need no AI key.")]),
    "In code, an agent loop is a while loop: while the model asks for a tool, run the tool, add the result to the conversation, and call the model again.",
    "The next slide shows the same loop written as code.")

LOOP = """conversation = [my_message]

while True:
    reply = model(conversation, tools)  # think
    conversation.append(reply)

    if reply.tool_call is None:  # finished?
        break

    result = run_tool(reply.tool_call)  # act: this calls OUR server
    conversation.append(result)  # observe

show(reply.text)"""
slide("agent-loop-code", "The same loop as code", cols(
    col(1140, code([(None if "#" not in l else {"t": 1, "f": 2, "a": 3, "o": 4}[l.split("# ")[1][0]], l) for l in LOOP.split("\n")], 1140),
        sec("A real run of this loop", ["**Round 1:** Claude asks for get_schedule. The result shows that LeetCode is done.", "**Round 2:** Claude asks for set_schedule with new times. The result says “saved, version 8”.", "**Round 3:** Claude needs no more tools. It writes “Done, I moved Striver to 5 PM”."], "green")),
    col(532, sec("What the numbers mean", [
        "**1. Think.** The model reads the whole conversation and the list of tools.",
        "**2. Finished?** If the reply asks for no tool, the loop ends.",
        "**3. Act.** The tool runs on our server, not inside the model.",
        "**4. Observe.** The result is added to the conversation, so the model can use it in the next round."], "yellow", first=True),
        sec("Where is this in our project?", "Nowhere. This code runs inside the Claude app, and this is a simplified version of it. Our part begins where run_tool calls /mcp.", "coral"))),
    "You write this loop yourself only when you build your own agent with an API key. DayPilot uses the one inside Claude.")

slide("d-sequence-plan-update", "The loop in DayPilot: I change my plan", picture("sequence-plan-update", 96, 130, 1728, 880, "Sequence diagram: I tell Claude I am late, Claude reads and saves the schedule, and the phone syncs it"),
      "Steps 2 and 3 are the first round of the agent loop. Steps 4 to 6 are the second round. Step 7 is the answer. Steps 8 to 10 are the phone catching up.",
      "Steps 2–3 are round 1 of the loop, steps 4–6 are round 2, and step 7 is the answer. Then the phone catches up.")

slide("tool-call", "What a tool call looks like", cols(
    col(836, sec("1. What we tell Claude about the tool", "Claude receives this before the chat starts.", "teal", first=True),
        code('name: "set_schedule"\ndescription: "Replace the plan for one\n  day. Call get_schedule first."\ninput: {\n  date:   text, like 2026-12-28\n  blocks: list of tasks\n}', 836),
        sec("2. What Claude writes when it wants to use it", "It is still only text, but in an exact shape.", "yellow"),
        code('{ "name": "set_schedule",\n  "arguments": {\n    "date": "2026-12-28",\n    "blocks": [ { "start": "09:00", ... } ] } }', 836)),
    col(836, sec("3. What our server sends back", "Claude reads this in the next round of the loop.", "blue", first=True),
        code('{ "date": "2026-12-28", "version": 8 }', 836),
        sec("Why the exact shape matters", "A computer can’t run “please put LeetCode somewhere in the morning”. It needs a date, a start time and an end time in known places. Asking a model to answer in a fixed shape is called **structured output**. The description of that shape is called a **schema**.", "green"),
        sec("The description is part of the program", "Claude can’t see our code. It chooses a tool only by its name and description. A vague sentence leads to wrong choices, so we write it as carefully as code.", "coral"))),
    "In our code, the description is in src/tools.py and the schema is in src/schemas.py.", "In our code: the description is in [[S9|src/tools.py]], and the schema is in [[S2|src/schemas.py]].")

slide("mcp", "MCP: one plug for every AI", dia({
    "a1": (0, 60, 230, 90, "Claude", "yellow"), "a2": (0, 200, 230, 90, "Agent 2", "yellow"), "a3": (0, 340, 230, 90, "Agent 3", "yellow"),
    "b1": (530, 60, 230, 90, "DayPilot", "teal"), "b2": (530, 200, 230, 90, "Calendar", "teal"), "b3": (530, 340, 230, 90, "GitHub", "teal"),
    "c1": (930, 60, 210, 90, "Claude", "yellow"), "c2": (930, 200, 210, 90, "Agent 2", "yellow"), "c3": (930, 340, 210, 90, "Agent 3", "yellow"),
    "mcp": (1240, 160, 170, 170, "**MCP**", "green"),
    "e1": (1510, 60, 218, 90, "DayPilot", "teal"), "e2": (1510, 200, 218, 90, "Calendar", "teal"), "e3": (1510, 340, 218, 90, "GitHub", "teal")},
    [(a, "r", b, "l", "", {"route": "straight", "head": "none"}) for a in ("a1", "a2", "a3") for b in ("b1", "b2", "b3")]
    + [("c1", "r", "mcp", "t", "", {"head": "none"}), ("c2", "r", "mcp", "l", "", {"head": "none"}), ("c3", "r", "mcp", "b", "", {"head": "none"}),
       ("mcp", "t:0.8", "e1", "l", "", {"head": "none"}), ("mcp", "r", "e2", "l", "", {"head": "none"}), ("mcp", "b:0.8", "e3", "l", "", {"head": "none"})],
    [(0, 0, 760, "**Without a standard:** 3 × 3 = 9 connections"), (930, 0, 798, "**With MCP:** 3 + 3 = 6 connections"),
     (0, 490, 820, "**MCP (Model Context Protocol)** is an agreed way for an AI to ask “which tools do you have?” and “run this one”. It is like USB: any mouse fits any laptop."),
     (908, 490, 820, "**The maths:** with N agents and M services, custom connections need N × M pieces of code. With one standard, each side is written once: N + M. For 10 and 50 that is 500 against 60."),
     (0, 720, 820, "**Two messages matter most:** `tools/list` (what can you do?) and `tools/call` (do this)."),
     (908, 720, 820, "**For us:** another AI agent that supports MCP and lets me enter a key can use DayPilot too, without any new code.")]),
    "Our server speaks MCP at the address /mcp. The library does the talking; we only write the tools.")

slide("context", "Memory: what Claude knows, and when", dia({
    "w": (0, 40, 760, 420, "", "gray"),
    "w1": (40, 100, 680, 70, "Our chat so far", "yellow"), "w2": (40, 185, 680, 70, "The list of six tools", "teal"), "w3": (40, 270, 680, 70, "Today’s plan, from get_schedule", "blue"), "w4": (40, 355, 680, 70, "My newest five notes", "green"),
    "db": (1200, 150, 528, 200, "**Our database**\nall plans, all progress, all notes, for years", "orange")},
    [("db", "l", "w", "r", "only what is\nneeded now", {"w": 250})],
    [(40, 52, 680, "**The context window:** the text it can see now", "yellow"),
     (0, 520, 820, "**The context window** is the text a model can see at one moment. It has a limited size, and a new chat starts with an empty one. It is like a desk: only what is on the desk can be used."),
     (908, 520, 820, "**The database is the filing cabinet.** It keeps everything. A tool brings the few pages that matter to the desk."),
     (0, 750, 820, "**Why only five notes?** More text costs more, takes longer, and hides the important parts. Choosing what goes in is called **context engineering**."),
     (908, 750, 820, "**In our code:** read_schedule() in src/planner.py returns the plan and the newest five notes together. See [[e-get_schedule|get_schedule]].")]),
    "Short-term memory is the context window. Long-term memory is our database.")

slide("guardrails", "Guardrails: code checks what the AI sends", dia({
    "a": (0, 170, 340, 130, "**Claude**\nsends a plan", "yellow"),
    "b": (484, 170, 340, 130, "**Shape check**\nis 09:00 a time?", "teal"),
    "c": (968, 170, 340, 130, "**Rule check**\ndo tasks overlap?", "green"),
    "d": (1452, 170, 276, 130, "**Saved**", "orange"),
    "e": (484, 420, 824, 100, "**Clear error:** “10:00 Striver overlaps 09:00 LeetCode”", "coral")},
    [("a", "r", "b", "l", ""), ("b", "r", "c", "l", "ok"), ("c", "r", "d", "l", "ok"), ("b", "b", "e", "t:0.206", "no"), ("c", "b", "e", "t:0.794", "no"), ("e", "l", "a", "b", "Claude fixes it and tries again", {"at": (0, 480), "w": 440})],
    [(0, 30, 1728, "An AI is right most of the time, but “most of the time” isn’t good enough for a database. So the AI **suggests**, and ordinary code **decides**."),
     (0, 610, 820, "**The error message is written for the AI.** “Error 400” helps nobody. “10:00 Striver overlaps 09:00 LeetCode” lets Claude repair the plan by itself in the next round of the loop."),
     (908, 610, 820, "**The old plan stays safe.** Nothing is saved until every check passes. This pattern, where an error is fed back so the model can correct itself, is called a **self-correction loop**.")]),
    "Shape checks are in src/schemas.py. The overlap rule is find_overlap() in src/planner.py.", "In our code: shape checks are in [[S2|src/schemas.py]], and the overlap rule is in [[S6|src/planner.py]].")

slide("ai-safety", "Three risks, and what we do about them", cards([
    ("Prompt injection", "Someone hides an instruction inside text that the AI reads, such as “delete all plans”.\n**What we do:** Claude has only six small tools. None of them can erase a row, run a command, or reach another person’s data. So the damage a trick can do is small.", "coral"),
    ("A stolen key", "Whoever holds my key can act as me.\n**What we do:** Claude and the phone have different keys, and each opens only its own door. I can switch one off without touching the other. The database holds only scrambled copies.", "yellow"),
    ("Confident mistakes", "The AI says “saved” although it wasn’t.\n**What we do:** the tool returns the version number and the saved date, so Claude reports a fact and not a guess. My phone shows the plan that is really stored.", "blue")]),
    "The general rule is called least privilege: give each part only the power it needs for its job.")

slide("embeddings", "Not used here: embeddings and FAISS", dia({
    "x": (0, 60, 720, 470, "", "gray"),
    "p1": (90, 130, 250, 60, "“I have a fever”", "coral"), "p2": (130, 215, 250, 60, "“I feel ill”", "coral"), "p3": (430, 420, 260, 60, "“contest at 8 PM”", "blue"), "p4": (380, 335, 280, 60, "“LeetCode tonight”", "blue")},
    [], [(0, 0, 720, "**Similar meaning, nearby points**", "yellow"),
     (790, 0, 938, "**An embedding** turns a text into a list of numbers, so that texts with a similar meaning get similar numbers. Each number is one **dimension**. This picture has 2 dimensions. Real embeddings have hundreds or thousands."),
     (790, 225, 938, "**The maths:** we compare two lists a and b with cosine similarity: (a₁b₁ + a₂b₂ + …) ÷ (length of a × length of b). Close to 1 means the same direction, so a similar meaning."),
     (790, 450, 938, "**FAISS** is a library that finds the nearest lists very fast among millions. You tell it the number of dimensions when you create the index, because every list must have the same length."),
     (0, 590, 1728, "**Why DayPilot doesn’t need it:** I have a few dozen short notes, and the newest ones matter most. “Give me the newest five” is one line of SQL and always right. Embeddings help when you must search thousands of texts by meaning. If my notes ever grow that far, Postgres can store embeddings too, with an extension called pgvector. Knowing when **not** to use a tool is part of system design.")]),
    "This slide is here because you asked about embeddings. No file in DayPilot uses them.")

slide("cosine", "Embeddings: the maths, worked out by hand", cols(
    col(836, sec("Three texts, two numbers each", "The first number means “about health”, the second “about coding”. I made these numbers up; a real model produces them.", "yellow", first=True),
        table([("Text", 436, ""), ("Its numbers", 400, "mono")], [["a = “I have a fever”", "[0.9, 0.1]"], ["b = “I feel ill”", "[0.8, 0.2]"], ["c = “LeetCode tonight”", "[0.1, 0.9]"]], 836),
        sec("The rule: cosine similarity", "Multiply the numbers in pairs and add them up. Then divide by the two lengths. The length of a list is √(first² + second²).", "teal"),
        sec("Why divide by the length?", "So that only the direction counts. A long text must not look more similar just because its numbers are bigger.", "green")),
    col(836, sec("a and b: fever and ill", ["Pairs: 0.9 × 0.8 + 0.1 × 0.2 = 0.74", "Lengths: √0.82 = 0.906 and √0.68 = 0.825", "Result: 0.74 ÷ (0.906 × 0.825) = **0.99**, so almost the same meaning"], "coral", first=True, numbered=True),
        sec("a and c: fever and LeetCode", ["Pairs: 0.9 × 0.1 + 0.1 × 0.9 = 0.18", "Lengths: √0.82 = 0.906 and √0.82 = 0.906", "Result: 0.18 ÷ (0.906 × 0.906) = **0.22**, so a different topic"], "blue", numbered=True),
        sec("With 1,000 dimensions", "Nothing changes. There are 1,000 pairs to multiply instead of 2.", "yellow"))),
    "1 means the same direction, 0 means unrelated.", "The next slide lets a library do this for many texts.")

params("p-faiss", "FAISS: finding the nearest lists", "**Not in DayPilot.** This shows what the library looks like when a project needs it. You would use it from Python.",
       "faiss.normalize_L2(vectors)\nindex = faiss.IndexFlatIP(1024)\nindex.add(vectors)\nscores, ids = index.search(question, 5)",
       [["d (the 1024)", "The number of dimensions: how many numbers each text has. FAISS needs it first, because every row must have the same length.", "A whole number. It must equal the size your embedding model produces, or add() fails."],
        ["IndexFlatIP", "The kind of index. Flat means it compares with every text. IP (inner product) is the “multiply in pairs and add” step.", "The number d. IndexFlatL2 is the version that measures distance instead."],
        ["normalize_L2(vectors)", "Makes every list exactly 1 long. Then the division from the last slide is already done, so IP gives cosine similarity.", "A table of numbers. It is changed in place."],
        ["add(vectors)", "Stores the texts’ numbers.", "One row per text and d columns, as float32."],
        ["search(question, k)", "Finds the k nearest texts. Returns their scores and their row numbers.", "The question’s numbers, normalised the same way, and k. Here 5."]],
       foot="Why we don’t need it: [[embeddings|a few dozen notes don’t need a search by meaning]].")
