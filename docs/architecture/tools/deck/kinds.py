"""Slide kinds that repeat: code, file card, endpoint, table, and "each parameter explained"."""
import re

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
        out += ([""] if n else []) + piece
        at = b + 1
    drop = min(len(l) - len(l.lstrip()) for l in out if l.strip())  # the same for all pieces, so the indentation stays true
    out = [l[drop:].rstrip() for l in out]
    return [l for i, l in enumerate(out) if l or out[i - 1]]


def shorter(lines, most):
    """Breaks lines that are too long for a slide, at a space or after a bracket outside of quotes if there is one."""
    out = []
    for line in lines:
        pad = " " * (len(line) - len(line.lstrip()))
        pad += "# " if line.lstrip().startswith("#") else "    "
        if line.lstrip().startswith("//"):
            pad = pad[:-4] + "// "
        while len(line) > most:
            quote, good, spare = None, 0, 0
            for i, ch in enumerate(line[:most]):
                if quote:
                    quote = None if ch == quote and line[i - 1] != "\\" else quote
                elif ch in "\"'":
                    quote = ch
                if i > len(pad) and ch == " ":
                    spare = i + 1
                    if not quote:
                        good = i + 1
                elif i > len(pad) and ch in "([{" and not quote:
                    good = max(good, i + 1) if good < most * 0.6 else good
            cut = good if good > most * 0.45 else spare or most
            out.append(line[:cut].rstrip())
            if " // " in out[-1] and "// " not in pad:  # a comment at the end of a line stays a comment
                pad += "// "
            line = pad + line[cut:]
        out.append(line)
    return out


def load_code():
    for k in CODE.values():
        rows, at = [[None, l] for l in shorter(real_lines(k["file"], k["take"]), 84 if k["file"].endswith("alarm.tsx") else 78)], 0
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
    name = name.replace("/{way}", "")
    if "/v1/a" in name:  # the endpoints for accounts have longer addresses
        return "e-" + name.replace(" /v1/", "-").replace("/", "-").lower()
    return "e-" + re.sub(r"/\{.*", "", name).replace("/v1/", "/").replace(" /", "-").replace("GET", "get").replace("POST", "post").replace("DELETE", "delete")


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
    names = [f"[[{c}|{c}. {KEY[c]['title']}]]" for c in f["code"]]
    if sum(len(KEY[c]["title"]) + 8 for c in f["code"]) > 95:  # too long for one line
        names = [f"[[{c}|{c}]]" for c in f["code"]]
    foot = "The code, line by line: " + "   ".join(names) if f["code"] else f"The file: `{f['file']}`"
    slide(sid, f["title"], cols(left, f'<div class="col" style="width:1072px">{right}</div>'), f["for"], foot)


def endpoint_slide(name):
    e = ENDPOINTS[name]
    color = {"phone": "blue", "claude": "yellow", "runner": "teal"}[e["door"]]
    left = col(640, sec("What does it do?", e["does"], color, first=True), sec("Who calls it, and when?", e["caller"], color),
               sec("Which tables does it use?", e["tables"], color), sec("The path through our files", e["path"], color, numbered=True))
    right = col(1036, sec("What is sent", [], color, first=True), code(e["send"], 1036), sec("What comes back", [], color), code(e["back"], 1036),
                sec("The important code", [], color), code("\n".join(shorter(real_lines("server/" + e["src"], [e["take"]]), 67)), 1036), p(e["says"]))
    who = {"phone": "Endpoint for the phone: ", "claude": "Tool for Claude: ", "runner": "Endpoint of the runner: "}[e["door"]]
    slide(eid(name), who + name, cols(left, right), e["does"], f"See the code: [[{e['tag']}|{e['tag']}. {KEY[e['tag']]['title']}]]")


def table_slide(t, i):
    color = {"gray": "gray", "red": "coral", "orange": "orange"}[t["color"]]
    left = col(620, sec("What is it for?", t["purpose"], color, first=True), sec("What is it linked with, and why?", [f"**{n}:** {w}" for n, w in t["links"]], color),
               sec("How does data get in and out?", t["points"], color, bullets=True))
    right = table([("Column", 210, color), ("What it holds, and what it is for", 610, ""), ("Example", 236, "mono")], [[c[0], c[2], c[3]] for c in t["columns"]], 1056)
    slide("t-" + t["name"], f"Table {i}: {t['name']}", cols(left, f'<div class="col" style="width:1056px">{right}</div>'), t["about"],
          "See the code: " + "  ".join(f"[[{g}|{g}. {KEY[g]['title']}]]" for g in t["tags"]) + "   or   [[db-map|all tables]]")


def params(sid, title, intro, source, rows, after="", foot="", notes=""):
    """The function that does it, with every parameter explained."""
    body = cols(col(1728, p(intro), code(source, 1728), '<div style="height:8px"></div>',
                    table([("Parameter", 330, "teal"), ("What it does", 780, ""), ("What it takes", 618, "")], rows, 1728), p(after) if after else ""))
    slide(sid, title, body, notes or intro, foot)
