"""Slide kinds that repeat: code, file card, endpoint, table, and "each parameter explained"."""
from core import *
from content_code import CODE
from content_files import FILES


REPO = os.path.dirname(os.path.dirname(DOCS))


def real_lines(file, takes):
    """The lines of a file between two texts. An end of "^}" means: up to the first line that starts with }."""
    lines = open(os.path.join(REPO, file), encoding="utf-8").read().split("\n")
    out, at = [], 0
    for n, (first, last) in enumerate(takes):
        a = next((i for i in range(at, len(lines)) if first in "\n".join(lines[i:i + first.count("\n") + 1])), None)
        assert a is not None, (file, first)
        last = last.rstrip("\n")
        b = next((i for i in range(a, len(lines)) if (lines[i].startswith(last[1:]) if last[0] == "^" else last in lines[i])), None)
        assert b is not None, (file, last)
        piece = lines[a:b + 1]
        drop = min(len(l) - len(l.lstrip()) for l in piece if l.strip())
        out += ([""] if n else []) + [l[drop:].rstrip() for l in piece]
        at = b + 1
    return [l for i, l in enumerate(out) if l or out[i - 1]]


def load_code():
    for k in CODE.values():
        rows, at = [[None, l] for l in real_lines(k["file"], k["take"])], 0
        for n, mark in enumerate(k["marks"], 1):
            at = next((i for i in range(at, len(rows)) if mark in rows[i][1] and rows[i][0] is None), None)
            assert at is not None, (k["tag"], mark)
            rows[at][0] = n
        k["code"] = rows
    return CODE


KEY = load_code()
ENDPOINTS = {e["name"]: e for e in data("endpoints.json")}
TABLES = data("db-tables.json")


def eid(name):
    return "e-" + name.replace("GET /v1/", "get-").replace("POST /v1/", "post-")


def code_slide(tag):
    k = KEY[tag]
    longest = max(len(l) for _, l in k["code"]) + 3
    w = max(860, round(longest * 14.4 + 50))
    a, here, b = k["flow"]
    strip = f'<div class="strip"><p>{rich_plain(a)}</p><p class="to">→</p><p class="here">{rich_plain(here)}</p><p class="to">→</p><p>{rich_plain(b)}</p></div>'
    body = strip + cols(col(w, code(k["code"], w, marks=True)),
                        col(1728 - w - 44, sec("What the numbers mean", k["steps"], "yellow", first=True, numbered=True),
                            *[sec("Idea: " + n, t, "green") for n, t in k["concept"]],
                            sec("Library functions", [f"`{f}`: {t}" for f, t in k["lib"]], "blue") if k["lib"] else ""), top=222)
    slide(tag, f"{tag}. {k['title']}", body, f"File: {k['file']}. These lines are copied from the real file.", f"These lines are from the real file `{os.path.basename(k['file'])}`")


def file_slide(sid):
    f = FILES[sid]
    color = "blue" if f["side"] == "phone" else "teal"
    left = col(600, sec("What is it for?", f["for"], color, first=True), sec("Which tables does it use?", f["tables"], color),
               sec("Which files does it work with?", f["with"], color), sec("Is it an API?", f["api"], color))
    right = table([("Function or part", 400, color), ("What it does", 672, "")], f["functions"], 1072)
    foot = "The code, line by line: " + "   ".join(f"[[{c}|{c}. {KEY[c]['title']}]]" for c in f["code"]) if f["code"] else f"The file: `{f['file']}`"
    slide(sid, f["title"], cols(left, f'<div class="col" style="width:1072px">{right}</div>'), f["for"], foot)


def endpoint_slide(name):
    e = ENDPOINTS[name]
    color = "blue" if e["door"] == "phone" else "yellow"
    left = col(640, sec("What does it do?", e["does"], color, first=True), sec("Who calls it, and when?", e["caller"], color),
               sec("Which tables does it use?", e["tables"], color), sec("The path through our files", e["path"], color, numbered=True))
    right = col(1036, sec("What is sent", [], color, first=True), code(e["send"], 1036), sec("What comes back", [], color), code(e["back"], 1036),
                sec("The important code", [], color), code("\n".join(real_lines("server/" + e["src"], [e["take"]])), 1036), p(e["says"]))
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
