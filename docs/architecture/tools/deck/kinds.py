"""Slide kinds that repeat: code, file card, endpoint, table, and "each parameter explained"."""
from core import *


def load_code():
    out, cur, part = {}, None, "code"
    for raw_line in open(os.path.join(TOOLS, "key-code.txt"), encoding="utf-8").read().split("\n"):
        if raw_line.startswith("=== "):
            tag, file, title, where = [t.strip() for t in raw_line[4:].split(" | ")]
            cur = out[tag] = {"tag": tag, "file": file, "title": title, "where": where, "code": [], "steps": [], "concept": [], "lib": []}
            part = "code"
        elif cur is None:
            continue
        elif re.fullmatch(r"--- (steps|concept|lib)", raw_line):
            part = raw_line[4:]
        elif part == "code":
            m = re.match(r"@(\d) (.*)$", raw_line)
            cur["code"].append((int(m[1]), m[2]) if m else (None, raw_line[3:]))
        elif raw_line.strip():
            cur[part].append(raw_line if part == "steps" else raw_line.split(" :: "))
    for k in out.values():
        while not k["code"][-1][1].strip():
            k["code"].pop()
        # two blank lines in a row waste room
        k["code"] = [l for i, l in enumerate(k["code"]) if l[1].strip() or k["code"][i - 1][1].strip()]
        assert sum(1 for m, _ in k["code"] if m) == len(k["steps"]), k["tag"]
    return out


KEY = load_code()
FILES = {f["file"]: f for f in data("files.json")}
ENDPOINTS = {e["name"]: e for e in data("endpoints.json")}
TABLES = data("db-tables.json")


def eid(name):
    return "e-" + name.replace("GET /v1/", "get-").replace("POST /v1/", "post-")


def code_slide(tag):
    k = KEY[tag]
    longest = max(len(l) for _, l in k["code"]) + 3
    w = max(860, round(longest * 14.4 + 50))
    where = "db-map" if k["where"] == "data-model" else k["where"]
    board = "db-map" if where == "db-map" else "d-" + where
    r = 1728 - w - 44
    body = picture(where, 1430, 22, 394, 118, f"Where {k['file']} is on the diagram", ring=tag)
    body += cols(col(w, code(k["code"], w, marks=True)),
                 col(r, sec("What the numbers mean", k["steps"], "yellow", first=True, numbered=True),
                     *[sec("Idea: " + n, t, "green") for n, t in k["concept"]],
                     sec("Library functions", [f"`{f}`: {t}" for f, t in k["lib"]], "blue")))
    slide(tag, f"{tag}. {k['title']}", body, f"File: {k['file']}. Read the numbered lines first. This is the planned code; it will be updated to match the real file after the build.",
          f"File: `{k['file']}`.  [[{board}|See it on the diagram]]", "short")


def file_slide(name, sid=None):
    f = FILES[name]
    color = "blue" if f["side"] == "phone" else "teal"
    left = col(600, sec("What is it for?", f["for"], color, first=True), sec("Which tables does it use?", f["tables"], color),
               sec("Which files does it work with?", f["with"], color), sec("Is it an API?", f["api"], color))
    nw = min(420, max(230, max(len(q[0]) if len(q[0]) < 26 else 26 for q in f["functions"]) * 15 + 34))
    right = table([("Function or part", nw, color), ("What it does", 1072 - nw, "")], f["functions"], 1072)
    if "snippet" in f:
        right += '<div style="height:20px"></div>' + code(f["snippet"]["code"], 1072) + p(f["snippet"]["says"])
    foot = "The code, line by line: " + "   ".join(f"[[{c}|{c}. {KEY[c]['title']}]]" for c in f["code"]) if f["code"] else ""
    slide(sid or "f-" + re.sub(r"\W+", "-", name).strip("-"), "File: " + name, cols(left, f'<div class="col" style="width:1072px">{right}</div>'), f["for"], foot)


def endpoint_slide(name):
    e = ENDPOINTS[name]
    color = "blue" if e["door"] == "phone" else "yellow"
    left = col(640, sec("What does it do?", e["does"], color, first=True), sec("Who calls it, and when?", e["caller"], color),
               sec("Which tables does it use?", e["tables"], color), sec("The path through our files", e["path"], color, numbered=True))
    right = col(1036, sec("What is sent", [], color, first=True), code(e["send"], 1036), sec("What comes back", [], color), code(e["back"], 1036),
                sec("The important code", [], color), code(e["code"], 1036), p(e["says"]))
    who = "Endpoint for the phone: " if e["door"] == "phone" else "Tool for Claude: "
    slide(eid(name), who + name, cols(left, right), e["does"], f"See the code: [[{e['tag']}|{e['tag']}. {KEY[e['tag']]['title']}]]")


def table_slide(t, i):
    color = {"gray": "gray", "red": "coral", "orange": "orange"}[t["color"]]
    left = col(620, sec("What is it for?", t["purpose"], color, first=True), sec("What is it linked with, and why?", [f"**{n}:** {w}" for n, w in t["links"]], color),
               sec("How does data get in and out?", t["points"], color, bullets=True))
    right = table([("Column", 210, color), ("What it holds, and what it is for", 610, ""), ("Example", 236, "mono")], [[c[0], c[2], c[3]] for c in t["columns"]], 1056)
    slide("t-" + t["name"], f"Table {i}: {t['name']}", cols(left, f'<div class="col" style="width:1056px">{right}</div>'), t["about"],
          "See the code: " + "  ".join(f"[[{g}|{g}. {KEY[g]['title']}]]" for g in t["tags"]) + "   or   [[db-map|all tables on one diagram]]")


def params(sid, title, intro, source, rows, after="", foot="", notes=""):
    """The function that does it, with every parameter explained."""
    body = cols(col(1728, p(intro), code(source, 1728), '<div style="height:8px"></div>',
                    table([("Parameter", 330, "teal"), ("What it does", 780, ""), ("What it takes", 618, "")], rows, 1728), p(after) if after else ""))
    slide(sid, title, body, notes or intro, foot)
