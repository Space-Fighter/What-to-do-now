from kinds import *

chapter(7, "ch-memory", "Memory and search", "How DayPilot remembers me: a few facts that are always there, and a searchable store for everything else. With the maths of embeddings, and how two searches are joined.")

slide("d-memory", "The memory on one page", picture("memory", 96, 134, 1728, 860, "Facts and fixed times are always loaded, longer texts are cut, turned into numbers and searched"),
      "Few things are always in the prompt. Everything else waits in the database until a search finds it.",
      "RAG means retrieval-augmented generation: first find the right texts, then let the AI answer.")
slide("memory-kinds", "Four kinds of memory, and why they differ", cards([
    ("Facts: always loaded", "“I can’t focus after lunch” matters for every plan. So it is in every prompt, without any search. That is why there may be only 20.\nTable: [[t-facts|facts]]", "green"),
    ("Fixed times: exact rules", "“DBMS lab, Thursday 14:00 to 16:00” must never be missed. A search could miss it. So it is stored as real times, and ordinary code checks each plan against it.\nTable: [[t-commitments|commitments]]", "teal"),
    ("Texts: found by a search", "A syllabus is too long for every prompt, and most of it doesn’t matter today. So we cut it up and fetch only the pieces that fit.\nTables: [[t-documents|documents]], [[t-chunks|chunks]]", "blue"),
    ("The chat: the last few", "“The other one” only makes sense with the messages before it. The last eight messages of the last six hours are enough for that.\nTable: [[t-messages|messages]]", "yellow"),
    ("Why not search for everything?", "A search is right most of the time. That is good for a syllabus, but not for a lab that I would miss.", "coral"),
    ("Why not load everything?", "A long prompt is slower, uses more of my plan, and hides what matters. The model may overlook a line in the middle.", "orange")]),
    "Ask for each kind: must it always be right, and how big can it get?")

slide("chunking", "Idea: cutting a text into pieces", dia({
    "t": (0, 60, 430, 330, "**Syllabus**\n\nUnit 1 ...\nUnit 2 ...\nUnit 3 ...\nExam dates ...", "gray"),
    "a": (700, 60, 1028, 90, "piece 0: Unit 1 ... **last line of unit 1**", "blue"), "b": (700, 180, 1028, 90, "piece 1: **last line of unit 1**, Unit 2 ...", "blue"), "c": (700, 300, 1028, 90, "piece 2: Unit 3 ... Exam dates ...", "blue")},
    [("t", "r:0.136", "a", "l", ""), ("t", "r:0.5", "b", "l", ""), ("t", "r:0.864", "c", "l", "")],
    [(0, 460, 820, "**Why cut at all?** One list of numbers can only stand for one main meaning. A whole syllabus has many. And the prompt should get the paragraph that matters, not ten pages."),
     (908, 460, 820, "**Why about 120 words?** Our model reads at most 256 tokens, which is often about 190 English words. What comes after that is ignored. With 120 words we stay on the safe side, even for a table full of codes."),
     (0, 700, 820, "**Why repeat the last line?** A sentence such as “It takes place in room 204” means nothing without the line before. The repeated line is called an **overlap**."),
     (908, 700, 820, "**Why cut between lines?** A timetable or a list has one fact in each line. Cutting inside a line would separate the subject from its time.")]),
    "Pieces that are too small lose their meaning. Pieces that are too large mix several.")
code_slide("S23")

slide("embeddings", "Idea: an embedding turns meaning into numbers", dia({
    "x": (0, 60, 720, 470, "", "gray"),
    "p1": (90, 130, 250, 60, "“I have a fever”", "coral"), "p2": (130, 215, 250, 60, "“I feel ill”", "coral"), "p3": (430, 420, 260, 60, "“contest at 8 PM”", "blue"), "p4": (380, 335, 280, 60, "“LeetCode tonight”", "blue")},
    [], [(0, 0, 720, "**Similar meaning, nearby points**", "yellow"),
     (790, 0, 938, "**An embedding** is a list of numbers that stands for the meaning of a text. A small neural network makes it. Texts with a similar meaning get similar numbers, even if they share no word."),
     (790, 200, 938, "**Each number is one dimension.** This picture has 2, so we can draw it. Our model gives 384. We can’t draw that, but the maths is the same."),
     (790, 380, 938, "**The model** is all-MiniLM-L6-v2. It learned from more than a billion pairs of sentences that belong together. It is small, about 90 MB, so it runs on our own machine."),
     (0, 600, 820, "**The dimension must match everywhere.** The model gives 384 numbers, so the column in the database is `Vector(384)`. A list of another length is refused. A new model would mean making all numbers again."),
     (908, 600, 820, "**What it can’t do:** it doesn’t know that “CS-501” is my database course. Names and codes have no meaning for it. That is why we also [[words|search by words]].")]),
    "The picture is a drawing of the idea, not real positions.")
slide("cosine", "The maths: comparing two meanings by hand", cols(
    col(836, sec("Three texts, two numbers each", "The first number means “about health”, the second “about coding”. I made these numbers up; the real model gives 384, and nobody can name what each one means.", "yellow", first=True),
        table([("Text", 436, ""), ("Its numbers", 400, "mono")], [["a = “I have a fever”", "[0.9, 0.1]"], ["b = “I feel ill”", "[0.8, 0.2]"], ["c = “LeetCode tonight”", "[0.1, 0.9]"]], 836),
        sec("The rule: cosine similarity", "Multiply the numbers in pairs and add them up. Then divide by the two lengths. The length of a list is √(first² + second²).", "teal"),
        sec("Why divide by the length?", "So that only the direction counts. A long text must not look more similar just because its numbers are bigger.", "green")),
    col(836, sec("a and b: fever and ill", ["Pairs: 0.9 × 0.8 + 0.1 × 0.2 = 0.74", "Lengths: √0.82 = 0.906 and √0.68 = 0.825", "Result: 0.74 ÷ (0.906 × 0.825) = **0.99**, so almost the same meaning"], "coral", first=True, numbered=True),
        sec("a and c: fever and LeetCode", ["Pairs: 0.9 × 0.1 + 0.1 × 0.9 = 0.18", "Lengths: √0.82 = 0.906 and √0.82 = 0.906", "Result: 0.18 ÷ (0.906 × 0.906) = **0.22**, so a different topic"], "blue", numbered=True),
        sec("With 384 dimensions", "Nothing changes. There are 384 pairs to multiply instead of 2. Postgres does it for us, and calls 1 minus this number the cosine distance.", "yellow"))),
    "1 means the same direction, 0 means unrelated.", "Our search leaves out everything under 0.25. That number is CLOSE_ENOUGH in memory.py.")
slide("pooling-maths", "The maths: from words to one list", dia({
    "t": (0, 60, 360, 110, "**Text**\n“Fever today”", "gray"), "k": (456, 60, 360, 110, "**Tokens**\nfever, today, filling", "yellow"), "n": (912, 60, 360, 110, "**Network**\none list for each token", "teal"), "a": (1368, 60, 360, 110, "**Average**\none list for the text", "green")},
    [("t", "r", "k", "l", ""), ("k", "r", "n", "l", ""), ("n", "r", "a", "l", "")]) +
    '<div class="cols" style="top:390px">' + col(836, table([("Token", 300, ""), ("Its numbers", 300, "mono"), ("Counts?", 236, "")], [["fever", "[0.8, 0.4]", "1, yes"], ["today", "[0.4, 0.2]", "1, yes"], ["(filling)", "[0.9, 0.9]", "0, no"]], 836),
        sec("Why is there filling?", "Several texts go through the network together, and they must have the same number of tokens. Short ones are filled up. The filling has no meaning, so it must not count.", "yellow")) +
    col(836, sec("Step 1: the average", "Only the real tokens: ((0.8 + 0.4) ÷ 2, (0.4 + 0.2) ÷ 2) = [0.6, 0.3]. This is called **mean pooling**.", "green", first=True),
        sec("Step 2: the length", "√(0.6² + 0.3²) = √0.45 = 0.671", "green"),
        sec("Step 3: divide by it", "[0.6 ÷ 0.671, 0.3 ÷ 0.671] = [0.894, 0.447]. Now the length is exactly 1. This is called **normalising**.", "green"),
        sec("What is it good for?", "If all lengths are 1, the division in the cosine rule is already done. Then comparing two texts is only multiplying and adding.", "blue")) + '</div>',
    "The last three lines of embed() do exactly these steps.", "The last lines of [[S21|embed()]] do exactly these steps.")
file_slide("f-embed")
params("p-onnx", "The libraries: tokenizers and ONNX Runtime", "**What they do:** tokenizers cuts a text into tokens. ONNX Runtime runs a finished neural network. ONNX is a file format for such networks. We need no graphics card and no big AI library.",
       'tokenizer = Tokenizer.from_file("tokenizer.json")\ntokenizer.truncation = Truncation(256)\nnetwork = onnxruntime.InferenceSession("model.onnx", options, providers=["CPUExecutionProvider"])\nper_token = network.run(None, {"input_ids": ids, "attention_mask": real, ...})[0]',
       [["from_file(path)", "Loads the list of tokens that the model knows.", "The path of the file."],
        ["Truncation(256)", "Cuts off what is longer.", "The largest number of tokens that the model can read."],
        ["options", "Settings. We allow two threads, so the server keeps some power for itself.", "A SessionOptions object."],
        ["providers", "What does the calculation: the processor or a graphics card.", "A list. CPUExecutionProvider is the normal processor."],
        ["run(which, inputs)", "Runs the network. None means: give me all results.", "The names of the inputs with their tables of numbers."],
        ["attention_mask", "Says which tokens are real (1) and which are filling (0).", "A table of 0 and 1."]])
code_slide("S21")

slide("vector-db", "Idea: where to keep and compare the numbers", dia({
    "q": (0, 130, 330, 110, "**Question**\n384 numbers", "blue"), "a": (560, 0, 500, 110, "**Exact:** compare with all", "green"), "b": (560, 260, 500, 110, "**Approximate:** follow a map\nto the near ones", "yellow"),
    "x": (1300, 0, 428, 110, "always the nearest", "teal"), "y": (1300, 260, 428, 110, "faster, but may miss one", "coral")},
    [("q", "r:0.3", "a", "l", "", {"route": "elbow"}), ("q", "r:0.7", "b", "l", "", {"route": "elbow"}), ("a", "r", "x", "l", ""), ("b", "r", "y", "l", "")],
    [(0, 410, 820, "**We use pgvector**, an extension for Postgres. It adds a column type for lists of numbers and can compare them. So texts, numbers and owners stay in one database."),
     (908, 410, 820, "**We compare with all of my pieces.** 1,000 pieces with 384 numbers of 4 bytes are about 1.5 MB. A computer goes through that in a few milliseconds."),
     (0, 610, 820, "**For millions of pieces** there are maps such as HNSW: each piece knows some neighbours, and the search walks from one to the next. pgvector can do this too, with one line in a migration."),
     (908, 610, 820, "**Why not now?** Such a map must be kept up to date, needs memory, and may miss the best piece. With a few hundred pieces it would only cost something."),
     (0, 810, 1728, "**Rule:** measure first. Add a faster and more complicated part only when the simple one is too slow.")]),
    "Knowing when not to add something is part of system design.")
params("p-pgvector", "The type and the function: Vector and cosine_distance()", "**The library:** pgvector, with its part for SQLAlchemy.",
       'embedding: Mapped[list[float] | None] = mapped_column(Vector(384))\n\ndistance = Chunk.embedding.cosine_distance(numbers)\nselect(Chunk.id).where(distance < 0.75).order_by(distance).limit(20)',
       [["Vector(384)", "A column that holds a list of numbers.", "The dimension: how many numbers each list has. It must be the same as what the model gives."],
        ["cosine_distance(numbers)", "1 minus the cosine similarity. 0 means the same meaning, 1 means unrelated.", "A list with 384 numbers."],
        ["where(distance < 0.75)", "Leaves out what is too different. It is the same as a similarity above 0.25.", "A comparison."],
        ["order_by(distance)", "The nearest first.", "A column or a calculation."],
        ["limit(20)", "At most 20 results.", "A whole number."]],
       "**In SQL,** the sign for this distance is `<=>`.")
params("p-faiss", "FAISS: the other well-known way", "**Not in DayPilot.** FAISS is a library from Meta that finds the nearest lists very fast. This shows what the same search looks like there, so you can compare it with pgvector.",
       "faiss.normalize_L2(vectors)\nindex = faiss.IndexFlatIP(384)\nindex.add(vectors)\nscores, ids = index.search(question, 5)",
       [["d (the 384)", "The number of dimensions: how many numbers each text has. FAISS needs it first, because every row must have the same length.", "A whole number. It must equal the size your embedding model produces, or add() fails."],
        ["IndexFlatIP", "The kind of index. Flat means it compares with every text. IP (inner product) is the “multiply in pairs and add” step.", "The number d. IndexFlatL2 is the version that measures distance instead."],
        ["normalize_L2(vectors)", "Makes every list exactly 1 long. Then IP gives the cosine similarity.", "A table of numbers. It is changed in place."],
        ["add(vectors)", "Stores the texts’ numbers.", "One row per text and d columns, as float32."],
        ["search(question, k)", "Finds the k nearest texts. Returns their scores and their row numbers.", "The question’s numbers, normalised the same way, and k. Here 5."]],
       "**Why pgvector for us?** FAISS keeps only numbers, in the memory of one program. The texts, their owners and what was deleted would be somewhere else, and we would have to keep both the same.")

slide("words", "Idea: searching by words", dia({
    "a": (0, 60, 500, 110, "“functional dependencies”", "gray"), "b": (614, 60, 500, 110, "**to_tsvector()**\nbasic forms", "teal"), "c": (1228, 60, 500, 110, "depend, function", "orange")},
    [("a", "r", "b", "l", ""), ("b", "r", "c", "l", "")],
    [(0, 240, 820, "**Full-text search** looks for words, but not letter by letter. Postgres turns each word into its basic form, so “dependency” also finds “dependencies”. Words such as “the” are left out."),
     (908, 240, 820, "**The index is turned around.** Like the index of a book, it says for each word in which pieces it appears. It is called GIN, and it makes the search fast."),
     (0, 460, 820, "**Any word is enough.** Postgres normally wants all words of the question. But “when is my CS-501 exam” has words that my notes don’t have. So we turn “and” into “or”, and the ranking puts better matches first."),
     (908, 460, 820, "**What it is good at:** names, codes, room numbers. **What it is bad at:** “tired after lunch” doesn’t find “slow in the early afternoon”, because no word is the same."),
     (0, 700, 1728, "**So each search is strong where the other one is weak.** That is why we use both.")]),
    "Postgres can do this without any extra library.")
params("p-fts", "The functions of Postgres’ full-text search", "**What they do:** turn texts and questions into search words and compare them. SQLAlchemy calls them through `func`.",
       "to_tsvector('english', body)                    -- saved in the column words\nplainto_tsquery('english', 'exam CS-501')       -- the question\nwords @@ query                                  -- does it match?\nts_rank_cd(words, query)                        -- how well?",
       [["'english'", "Which language’s rules to use for the basic forms.", "The name of a language that Postgres knows."],
        ["to_tsvector(language, text)", "The basic forms with their positions. The column words does this by itself for every new piece (`Computed`).", "A language and a text."],
        ["plainto_tsquery(language, text)", "Makes a query from normal words, joined by “and”. We replace “and” by “or”.", "A language and a text."],
        ["@@", "True if the text fits the query.", "Search words and a query."],
        ["ts_rank_cd(words, query)", "A number for how well it fits. It is higher if the words stand close together.", "Search words and a query."]])

slide("rrf", "The maths: joining two rankings", cols(
    col(836, sec("The problem", "The search by meaning gives a distance such as 0.31. The search by words gives a rank such as 0.08. These two numbers measure different things, so we can’t add them.", "coral", first=True),
        sec("The idea: use only the places", "Reciprocal Rank Fusion (RRF) forgets the numbers and looks at the place in each list. A piece gets 1 ÷ (60 + its place) from each list. The highest sums win.", "green"),
        sec("Why 60?", "Without it, first place would get 1 and second place only a half. Then one list alone could decide. With 60, the places are close together, and being in both lists matters more. 60 is the usual value.", "yellow"),
        sec("In our code", "It is one line in [[S15|search()]]: `1 / (RRF + place)`.", "blue")),
    col(836, table([("Piece", 200, ""), ("By meaning", 200, ""), ("By words", 200, ""), ("Points", 236, "mono")], [
        ["A: exam dates", "1st", "3rd", "0.0323"], ["B: unit 3", "2nd", "not found", "0.0161"], ["C: CS-501 room", "5th", "1st", "0.0318"]], 836),
        sec("Worked out by hand", ["A: 1 ÷ 61 + 1 ÷ 63 = 0.0164 + 0.0159 = **0.0323**", "B: 1 ÷ 62 = **0.0161**", "C: 1 ÷ 65 + 1 ÷ 61 = 0.0154 + 0.0164 = **0.0318**"], "teal", numbered=True),
        sec("The result", "A wins, C is second, B is last. B was second by meaning, but only one of the two searches found it.", "green"))),
    "RRF needs no training and no tuning, which makes it a good first choice.")
file_slide("f-memory")
code_slide("S15")

slide("worker", "Idea: do the slow part later", dia({
    "u": (0, 60, 360, 120, "**“Save my syllabus”**", "gray"), "s": (520, 60, 420, 120, "**Save the pieces**\nwithout numbers", "teal"), "a": (1120, 60, 360, 120, "**“Saved.”**", "green"),
    "w": (520, 330, 420, 120, "**Worker**\nmakes the numbers", "yellow"), "d": (1120, 330, 360, 120, "**chunks**\nnow complete", "orange")},
    [("u", "r", "s", "l", ""), ("s", "r", "a", "l", "at once"), ("s", "b", "w", "t", "wake()"), ("w", "r", "d", "l", "later")],
    [(0, 520, 820, "**The numbers for a long text take a while.** I don’t have to wait for that. So we save first and answer, and a **background worker** does the rest."),
     (908, 520, 820, "**The to-do list is the table itself.** A piece without numbers is still to do. If the server crashes, nothing is forgotten: the worker looks again when it starts."),
     (0, 720, 820, "**Why wait for wake(), and not look every few seconds?** Neon’s free database falls asleep when nobody asks. A question every few seconds would keep it awake all day and use up the free hours."),
     (908, 720, 820, "**Two workers at once?** Each one locks the pieces it takes, and skips pieces that are locked. So no piece is done twice. See SKIP LOCKED on the next slide.")]),
    "Big systems use a separate queue for this, such as Kafka or SQS. For one table, the table is enough.")
params("p-skip", "The functions: with_for_update() and to_thread()", "**What they do:** the first one lets several workers share a to-do list. The second one keeps heavy maths from stopping the server.",
       'select(Chunk).where(Chunk.embedding.is_(None)).limit(32)\n    .with_for_update(of=Chunk, skip_locked=True)\n\nnumbers = await asyncio.to_thread(embed, texts)',
       [["with_for_update()", "Locks the rows that were found, until the transaction ends.", "Options, as below."],
        ["of", "Which table to lock, if the question reads several.", "A class. We lock the pieces, not the documents."],
        ["skip_locked", "Ignore rows that somebody else has locked, instead of waiting for them.", "True or False."],
        ["limit(32)", "Take at most 32 pieces, so each round is short.", "A whole number."],
        ["to_thread(function, inputs)", "Runs a normal function in another thread and waits for it with await. Meanwhile the server answers others.", "The function, then its inputs."]],
       "**Why a thread here?** Waiting for a database is waiting. This is real work for the processor, and it has no await inside.")
code_slide("S14")
code_slide("S13")

slide("search-results", "Is the search good? We measured it", '<div class="cols">' + col(1728, table([("Search", 420, "yellow"), ("Right piece among the first five", 460, ""), ("How far up (MRR)", 448, ""), ("Time", 400, "")], [
    ["By meaning only", "80 of 100", "0.74", "7 ms"], ["By words only", "60 of 100", "0.55", "3 ms"], ["Both, joined with RRF", "95 of 100", "0.83", "9 ms"]], 1728),
    sec("Recall@5: is it there at all?", "We ask 40 questions about 20 notes and 5 texts, and know the right piece for each. Recall@5 is the share of questions where it is among the first five.", "green"),
    sec("MRR: how far up is it?", "First place gives 1 point, second place 1/2, third place 1/3, not found 0. MRR is the average. Example: places 1, 2, not found and 1 give (1 + 0.5 + 0 + 1) ÷ 4 = 0.625.", "blue"),
    sec("What it means", "Together they find much more than each one alone, for two thousandths of a second more. That is a good trade. But I wrote the questions myself, so real ones may be harder.", "yellow")) + "</div>",
    "The numbers come from evals/search.py. This check needs no AI, so it runs in the tests on GitHub too.")
