"""Drawing helpers for the DayPilot Claude deck. The words are in the chapter files."""
import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
DOCS = os.path.dirname(TOOLS)
URL = "https://claude.ai/artifact/FyaEFEiDGT3XJu2rwMRS2n"
COLORS = {"green": "#6bd66b", "blue": "#5cb8ff", "yellow": "#ffd84d", "coral": "#ff8a7a", "orange": "#ffa94d", "teal": "#4dd4c6", "gray": "#b4bcc7"}
OX, OY = 96, 156          # where the area under the title starts

SLIDES, SECTIONS, WARN = [], [], []
_chapter = [0, ""]
SIZES = {}                # slide id -> text size found by check.py
if os.path.exists(os.path.join(HERE, "sizes.json")):
    SIZES = json.load(open(os.path.join(HERE, "sizes.json"), encoding="utf-8"))
VOICE = json.load(open(os.path.join(HERE, "voice.json"), encoding="utf-8")) if os.path.exists(os.path.join(HERE, "voice.json")) else {}
ASSETS = {}
if os.path.exists(os.path.join(HERE, "assets.json")):
    ASSETS = json.load(open(os.path.join(HERE, "assets.json"), encoding="utf-8"))


def data(name):
    return json.load(open(os.path.join(TOOLS, name), encoding="utf-8"))


# ------------------------------------------------------------ text
CODEISH = re.compile(
    r"(`[^`]+`|(?:src|scripts|migrations|versions)/[\w.()/-]*\w|\b\w+\.(?:py|tsx?|kt|swift|sql|ini|yaml)\b|\b\w+(?:\.\w+)?\(\)|"
    r"\b(?:GET|POST|DELETE) /v1/\w+(?:/\{\w+\})?|\bPOST /run\b|(?<!\w)/mcp\b|(?<!\w)/v1\b|\b[a-z]+_[a-z_]+\b|\*\*[^*]+\*\*|\[\[[^\]]+\]\])")


def smart(s):
    s = re.sub(r'(^|[\s(\[])"', r"\1“", s).replace('"', "”")
    return re.sub(r"(^|[\s(\[“])'", r"\1‘", s).replace("'", "’")


def rich(s):
    """Plain words to HTML. `code`, **bold**, [[slide-id|words]] links; file and function names get a colour."""
    out = []
    for part in CODEISH.split(str(s)):
        if not part:
            continue
        if part.startswith("**"):
            out.append(f"<b>{esc(smart(part[2:-2]))}</b>")
        elif part.startswith("[["):
            sid, _, words = part[2:-2].partition("|")
            out.append(link(sid, words))
        elif CODEISH.fullmatch(part):
            out.append(f'<span class="m">{esc(part.strip("`"))}</span>')
        else:
            out.append(esc(part))
    text = "".join(out)
    # curly quotes on the words between the tags
    return "".join(p if p.startswith("<") else p for p in re.split(r"(<[^>]+>)", quotes(text))).replace("\n", "<br>")


def quotes(text):
    """Curly quotes across tags, so a quote mark beside coloured words still turns the right way."""
    res, prev, intag = [], " ", False
    for ch in text:
        if ch == "<":
            intag = True
        if intag:
            res.append(ch)
            if ch == ">":
                intag = False
            continue
        if ch == '"':
            ch = "“" if prev in " (\n[" else "”"
        elif ch == "'":
            ch = "‘" if prev in " (\n[“" else "’"
        res.append(ch)
        prev = ch
    return "".join(res)


def esc(s):
    return html.escape(s, quote=False)


def link(sid, words):
    return f'<a href="@@to:{sid}@@">{esc(words)}</a>'


# ------------------------------------------------------------ pieces
def p(text, cls="t", style=""):
    return f'<p class="{cls}"{f" style={chr(34)}{style}{chr(34)}" if style else ""}>{rich(text)}</p>'


def sec(head, body, color="yellow", first=False, numbered=False, bullets=False):
    """A small heading with a paragraph, or with a list, under it."""
    out = f'<h3 class="k {color}{" first" if first else ""}">{rich_plain(head)}</h3>'
    if isinstance(body, str):
        return out + p(body)
    if numbered or bullets:
        tag = "ol" if numbered else "ul"
        return out + f"<{tag}>" + "".join(f"<li>{rich(b)}</li>" for b in body) + f"</{tag}>"
    return out + "".join(p(b) for b in body)


def rich_plain(s):
    return quotes(esc(s))


def col(width, *parts):
    return f'<div class="col" style="width:{width}px">{"".join(parts)}</div>'


def cols(*columns, top=OY):
    return f'<div class="cols" style="top:{top}px">{"".join(columns)}</div>'


def table(columns, rows, width):
    """columns: [(heading, width px, kind)], kind: '', 'mono' or a colour name."""
    head = "".join(f'<th style="width:{w}px; color:{COLORS["yellow"]}">{rich_plain(h)}</th>' for h, w, _ in columns)
    body = ""
    for r in rows:
        cells = ""
        for (h, w, kind), v in zip(columns, r):
            if kind in COLORS:
                cells += f'<td style="color:{COLORS[kind]}; font-weight:600">{esc(str(v))}</td>'
            elif kind == "mono":
                cells += f'<td style="color:#b4bcc7">{esc(str(v))}</td>'
            else:
                cells += f"<td>{rich(v)}</td>"
        body += f"<tr>{cells}</tr>"
    return f'<table class="tb" style="width:{width}px"><tr class="hd">{head}</tr>{body}</table>'


KEYWORDS = set(("const let var val fun func struct static class interface export default import from return if elif else for while new async await suspend override private when is in as by with try catch except finally raise throw extends function type "
                "def lambda yield None True False true false null nil self and or not guard some case select insert into values update set where").split())
TOKEN = re.compile(r"""((?<!:)//.*$|--\s.*$|#\s.*$)|("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')|(@\w+)|([A-Za-z_]\w*)|(\d[\d_.]*f?)|(\s+)|(.)""")


def highlight(line):
    out = []
    for m in TOKEN.finditer(line):
        t, cls = m.group(0), ""
        if m.group(1): cls = "cc"
        elif m.group(2): cls = "cs"
        elif m.group(3): cls = "ct"
        elif m.group(4): cls = "ck" if t in KEYWORDS else "ct" if t[0].isupper() else ""
        elif m.group(5): cls = "cn"
        if out and out[-1][0] == cls:
            out[-1][1] += t
        else:
            out.append([cls, t])
    return "".join(f'<span class="{c}">{esc(t)}</span>' if c else esc(t) for c, t in out)


def code(source, width=None, marks=False):
    """source: text, or [(mark or None, line)]. Marked lines get a yellow number in the margin."""
    rows = source if isinstance(source, list) else [(None, l) for l in source.split("\n")]
    marks = marks or any(m for m, _ in rows)
    longest = max(len(l) for _, l in rows) + (3 if marks else 0)
    if width and longest * 14.4 + 48 > width:
        WARN.append(f"code line too long ({longest} characters for {width}px): {rows[0][1][:40]}")
    lines = [(f'<span class="cm">{m}</span>  ' if m else "   ") + highlight(l) if marks else highlight(l) for m, l in rows]
    return f'<div class="panel"{f" style={chr(34)}width:{width}px{chr(34)}" if width else ""}><pre class="code">' + "\n".join(lines) + "</pre></div>"


def cards(items, n=3, top=OY):
    """items: (heading, text, colour)"""
    inner = "".join(f'<div class="card"><h3 class="ch {c}">{rich_plain(h)}</h3>{"".join(p(x) for x in t.split(chr(10)))}</div>' for h, t, c in items)
    return f'<div class="cols" style="top:{top}px"><div class="grid g{n}">{inner}</div></div>'


# ------------------------------------------------------------ diagrams made of boxes and lines
def side(b, s):
    x, y, w, h = b
    where, _, frac = s.partition(":")
    f = float(frac) if frac else 0.5
    return {"r": (x + w, y + h * f), "l": (x, y + h * f), "t": (x + w * f, y), "b": (x + w * f, y + h)}[where]


def dia(nodes, links=(), labels=(), zones=(), top=OY):
    """nodes: {id: (x, y, w, h, text, colour)}. links: (from, side, to, side, words, options).
    Coordinates start at the left margin, under the title. A side is l r t b, or r:0.3 for 30% along."""
    out = []
    for x, y, w, h, words in zones:
        out.append(f'<div class="zone" style="left:{OX+x}px; top:{top+y}px; width:{w}px; height:{h}px"></div>')
        out.append(f'<p class="zt" style="left:{OX+x+24}px; top:{top+y+12}px; width:{w-48}px">{rich(words)}</p>')
    for x, y, w, h, text, color in nodes.values():
        if x + w > 1728 or top + y + h > 1012:
            WARN.append(f"box outside the slide: {text[:30]}")
        out.append(f'<p class="node n-{color}" style="left:{OX+x}px; top:{top+y}px; width:{w}px; height:{h}px">{rich(text)}</p>')
    words_out = []
    for l in links:
        a, sa, b, sb, words, *opt = l
        o = opt[0] if opt else {}
        (x1, y1), (x2, y2) = side(nodes[a][:4], sa), side(nodes[b][:4], sb)
        route = o.get("route") or ("straight" if abs(x1 - x2) < 2 or abs(y1 - y2) < 2 else {("r", "t"): "hv", ("r", "b"): "hv", ("l", "t"): "hv", ("l", "b"): "hv", ("t", "l"): "vh", ("t", "r"): "vh", ("b", "l"): "vh", ("b", "r"): "vh"}.get((sa[0], sb[0]), "elbow"))
        turn = ' turn="v 50"' if route == "elbow" and sa[0] in "tb" else ' turn="h 50"' if route == "elbow" else ""
        color = COLORS.get(o.get("color", "gray"))
        dash = " border-style:dashed;" if o.get("dash") else ""
        out.append(f'<x-connector x1="{OX+x1:.0f}" y1="{top+y1:.0f}" x2="{OX+x2:.0f}" y2="{top+y2:.0f}" route="{route}"{turn} head="{o.get("head", "end")}" style="color:{color}; border-width:4px;{dash}"></x-connector>')
        if words:
            w = o.get("w", max(len(t) for t in words.split("\n")) * 15 + 10)
            n = words.count("\n") + 1
            if "at" in o:
                lx, ly = o["at"]
            elif abs(y1 - y2) < 2:
                lx, ly = (x1 + x2) / 2 - w / 2, y1 - 30 * n - 14
            else:
                lx, ly = max(x1, x2) + 16, (y1 + y2) / 2 - 15 * n
            words_out.append(f'<p class="lb" style="left:{OX+lx:.0f}px; top:{top+ly:.0f}px; width:{w:.0f}px{"" if abs(y1-y2) < 2 or "at" in o else "; text-align:left"}">{rich(words)}</p>')
    out += words_out
    for x, y, w, text, *cls in labels:
        out.append(f'<p class="t {cls[0] if cls else ""}" style="position:absolute; left:{OX+x}px; top:{top+y}px; width:{w}px">{rich(text)}</p>')
    return "".join(out)


# ------------------------------------------------------------ Excalidraw boards as pictures
def board_tags(name):
    els = [e for e in json.load(open(os.path.join(DOCS, name + ".excalidraw"), encoding="utf-8"))["elements"] if not e.get("isDeleted") and e["type"] != "frame"]
    x0 = min(e["x"] + min(q[0] for q in e.get("points") or [[0, 0]]) for e in els)
    y0 = min(e["y"] + min(q[1] for q in e.get("points") or [[0, 0]]) for e in els)
    return [(e["customData"]["tag"], e["x"] - x0 + 30, e["y"] - y0 + 30, e["width"], e["height"]) for e in els if (e.get("customData") or {}).get("tag") and e["type"] != "text"]


# picture name -> (board, first y, height or None for the rest), in board units
CROPS = {**{n: (n, 112, None) for n in ("system-overview", "mcp-server", "phone-app", "async-js", "alarm-on-time", "alarm-android", "alarm-iphone", "hosting", "okay-daypilot", "timer", "glass")},
         "sequence-plan-update": ("sequence-plan-update", 112, None), "sequence-alarm-fires": ("sequence-alarm-fires", 112, None),
         **{n: (n, 112, None) for n in ("assistant", "sequence-chat", "memory")},
         "db-map": ("data-model", 140, 690), "why-4": ("data-model-why", 1560, 475), "why-1": ("data-model-why", 135, 475), "why-2": ("data-model-why", 610, 475), "why-3": ("data-model-why", 1085, 475)}


def crop_pictures(out):
    from PIL import Image
    info = {}
    os.makedirs(out, exist_ok=True)
    for name, (b, y, h) in CROPS.items():
        im = Image.open(os.path.join(DOCS, b + "-dark.png")).convert("RGB")
        h = h or im.height // 2 - y
        im = im.crop((0, y * 2, im.width, (y + h) * 2))
        im.thumbnail((2600, 2600))
        im.save(os.path.join(out, name + ".png"), optimize=True)
        info[name] = [im.width, im.height]
    return info


def photo(name, x, y, w, h, alt):
    """A plain picture, without tags."""
    return f'<img src="{ASSETS.get(name, "")}" data-name="{name}" alt="{esc(alt)}" style="position:absolute; left:{x}px; top:{y}px; width:{w}px; height:{h}px; object-fit:contain">'


def picture(name, x, y, w, h, alt):
    """A board picture that fills a box. Its tags become links."""
    b, cy, ch = CROPS[name]
    from PIL import Image
    full = Image.open(os.path.join(DOCS, b + "-dark.png")).size
    bw, bh = full[0] / 2, ch or full[1] / 2 - cy
    s = min(w / bw, h / bh)
    dw, dh = bw * s, bh * s
    x += (w - dw) / 2
    out = f'<img src="{ASSETS.get(name, "")}" data-name="{name}" alt="{esc(alt)}" style="position:absolute; left:{x:.0f}px; top:{y:.0f}px; width:{dw:.0f}px; height:{dh:.0f}px; object-fit:contain">'
    for t, tx, ty, tw, th in board_tags(b):
        if cy <= ty < cy + bh:
            cx, cyy = x + (tx + tw / 2) * s, y + (ty - cy + th / 2) * s
            out += f'<p class="tag" style="left:{cx-33:.0f}px; top:{cyy-19:.0f}px; width:66px; height:38px">{link(t, t)}</p>'
    return out


# ------------------------------------------------------------ slides
def chapter(n, sid, title, about):
    _chapter[:] = [n, title]
    SECTIONS.append((f"s{n}", about, sid))
    color = list(COLORS.values())[(n - 1) % 6]
    raw(sid, title, f'<p class="big" style="background:{color}">{n}</p><h2>{rich_plain(title)}</h2><p class="sub">{rich(about)}</p>', "chap", f"Chapter {n}: {title}. {about}")


def raw(sid, title, body, cls="", notes=""):
    assert not any(s["id"] == sid for s in SLIDES), sid
    SLIDES.append({"id": sid, "title": title, "body": body, "cls": cls, "notes": notes, "chapter": list(_chapter)})


def slide(sid, title, body, notes="", foot="", cls=""):
    body = f"<h2>{rich_plain(title)}</h2>{body}" + (f'<p class="foot">{rich(foot)}</p>' if foot else "")
    raw(sid, title, body, cls + " plain", notes or title)


def speaker(sid):
    """The button at the top right that speaks this slide's explanation. The words are in voice/, the clips in voice.json."""
    clip = VOICE.get(sid)
    if not clip:
        return ""
    return (f'<img class="voice" src="{ASSETS["voice"]}" data-video="{clip["url"]}" data-video-sound="on" data-video-loop="off" '
            f'alt="Play the spoken explanation of this slide">')


def write(out):
    """Write project/ files for the deck and return the slide ids in order."""
    os.makedirs(os.path.join(out, "project", "slides"), exist_ok=True)
    number = {s["id"]: i + 1 for i, s in enumerate(SLIDES)}
    changed = []

    def save(rel, text):
        path = os.path.join(out, *rel.split("/"))
        if not os.path.exists(path) or open(path, encoding="utf-8").read() != text:
            open(path, "w", encoding="utf-8", newline="\n").write(text)
            changed.append(rel)

    def url(m):
        if m.group(1) not in number:
            WARN.append("link to a missing slide: " + m.group(1))
            return URL
        return f"{URL}#slide-{number[m.group(1)]}"
    for i, s in enumerate(SLIDES):
        size = SIZES.get(s["id"], 28)
        num = "" if i == 0 else f'<p class="num">{link("contents", "Contents")} &#160; {i+1}</p>'
        num += speaker(s["id"])
        text = f'<section id="{s["id"]}" class="s{size} {s["cls"].strip()}">{s["body"]}{num}<aside>{esc(quotes(s["notes"]))}</aside></section>'
        save(f"project/slides/{s['id']}.html", re.sub(r"@@to:([^@]+)@@", url, text) + "\n")
    g = "https://fonts.googleapis.com/css2?family="
    index = {"v": 5, "createdOnFiles": {"v": 1, "at": "2026-12-28T17:37:06Z"}, "lists": "css", "format": {"v": 1, "shared": ["project/deck.css"]},
             "title": "DayPilot: how it works and how to build it", "cover": SLIDES[0]["id"], "order": [s["id"] for s in SLIDES],
             "sections": {k: {"description": d, "start": sid} for k, d, sid in SECTIONS},
             "faces": {"ibm-plex-sans": {"family": "IBM Plex Sans", "href": g + "IBM+Plex+Sans:wght@400;600;700&display=swap"},
                       "jetbrains-mono": {"family": "JetBrains Mono", "href": g + "JetBrains+Mono:wght@400;600;700&display=swap"}},
             "designSystems": []}
    save("project/deck.json", json.dumps(index, ensure_ascii=False, indent=1))
    save("project/deck.css", open(os.path.join(HERE, "deck.css"), encoding="utf-8").read())
    return changed
