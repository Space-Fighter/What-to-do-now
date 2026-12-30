"""Small models are bad at sums, and they make up what I didn't say. Before the commands of the phone's model
are carried out, this checks them against my own words. Plain code: free, fast, and the same every time."""
import re

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
NUMBERS = {w: n for n, w in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)} | {"noon": 12, "midday": 12, "midnight": 0}
HOUR = rf"(\d{{1,2}})(?:[:.](\d\d))?|\b({'|'.join(NUMBERS)})\b"
AS_BEFORE = re.compile(r"\b(after|before|until|then|when|instead|same|back|between|following)\b", re.I)  # a time that follows from another one
ANYWHERE = re.compile(r"\b(wherever|anywhere|any ?time|whenever|(where|when) it fits|free (place|slot|time|moment)|find (a|some) (time|place|slot))\b", re.I)
WEEKLY = re.compile(rf"\b(every|each) ({'|'.join(DAYS)}|week)|\b({'|'.join(DAYS)})s\b|\bweekly\b|\btimetable\b", re.I)
LASTING = re.compile(r"\b(never|always|usually|generally|from now on|every day|best time)\b", re.I)
UNCLEAR = re.compile(r"(please )?(move|swap|change|shift|shorten) (it|them|that|this|those)( please)?[.!]?", re.I)
ABOUT_ME = re.compile(r"(btw |by the way )?i (can |do )?(never|always|usually)\b(?!.*\b(today|tomorrow)\b)", re.I)
MUST = re.compile(r"i (?:need|have|want|must|should|also| )+(?:to )?(\w.{2,60}?)[.!]?", re.I)
BUT = re.compile(r"\b(except|but|without|not|leave|keep|stays?|only|other than)\b", re.I)
LESSON = re.compile(rf"\s*({'|'.join(d[:3] for d in DAYS)})\w*[ ,:]+(\d?\d[:.]\d\d) ?(?:-|–|to) ?(\d?\d[:.]\d\d)[ ,:]+(\S.*?)\s*", re.I)
PLAN = re.compile(r"\s*(please |can you |could you )?(plan|make (me )?a plan)\b", re.I)
SPAN = re.compile(rf"\b(?:from|between) (?:{HOUR}) (?:to|till|until|and) (?:{HOUR})", re.I)


def hours(text: str) -> list[int]:
    return [NUMBERS[w.lower()] if w else int(h) for h, _, w in re.findall(HOUR, text, re.I)]


def was_said(at: str, text: str) -> bool:
    """"08:00" is said by "8", "eight" and "at 20:00", and "18:45" also by "quarter to seven"."""
    hour, before = int(at[:2]), re.search(r"\b(to|before)\b", text, re.I) and at[3:] >= "30"
    return any(n <= 24 and ((hour - n) % 12 == 0 or before and (hour + 1 - n) % 12 == 0) for n in hours(text))


def minutes_between(text: str) -> int | None:
    if not (m := SPAN.search(text)):
        return None
    a, am, aw, b, bm, bw = m.groups()
    begin, end = ((NUMBERS[w.lower()] if w else int(h)) * 60 + int(x or 0) for h, x, w in ((a, am, aw), (b, bm, bw)))
    return (end - begin) % 720 or None


def timetable(text: str) -> list[dict]:
    """Lines such as "Mon 09:00-10:00 Physics" have only one meaning, so no AI has to copy them."""
    found = [m for line in text.splitlines() if (m := LESSON.fullmatch(line))]
    at = lambda t: t.replace(".", ":").zfill(5)
    return [{"cmd": "weekly", "title": title, "weekday": next(d for d in DAYS if d.startswith(day.lower())), "at": at(a), "until": at(b)}
            for day, a, b, title in (m.groups() for m in found)] if len(found) > 1 else []


def mend(commands: list[dict], text: str, seen: str = "", open_tasks: list[str] = ()) -> list[dict]:
    """text: what I say now. seen: what I said just before, and my files, which can also tell a time."""
    if lessons := timetable(text):
        return lessons[:14]
    if ABOUT_ME.match(text):
        return [{"cmd": "fact", "text": text}]
    commands = [dict(c) for i, c in enumerate(commands) if c not in commands[:i]]  # it sometimes says the same thing twice
    first = {c["minutes"]: c for c in reversed(commands) if c.get("cmd") == "shift"}
    commands = [c for c in commands if c.get("cmd") != "shift" or c is first[c["minutes"]]]
    known = f"{text}\n{seen}"
    invented = lambda at: at not in ("", "any", "now") and not was_said(at, known) and not AS_BEFORE.search(text)
    adds = [c for c in commands if c.get("cmd") == "add"]
    if len(adds) == 1 and (span := minutes_between(text)):
        adds[0]["minutes"] = span
        if re.fullmatch(r"1[2-9]:\d\d|2\d:\d\d", at := adds[0]["at"]) and int(at[:2]) * 60 + span >= 24 * 60:
            adds[0]["at"] = f"{int(at[:2]) - 12:02}{at[2:]}"  # "from 10 to 1" begins in the morning
    if len(adds) == 1 and (nth := re.search(r"\b(\d{1,2})(st|nd|rd|th)\b", text)):
        adds[0]["day"] = str(int(nth[1]))
    if adds and WEEKLY.search(text):
        for c in adds:
            if c["day"] in DAYS and c["minutes"] > 0 and re.fullmatch(r"\d\d:\d\d", c["at"]):
                until = int(c["at"][:2]) * 60 + int(c["at"][3:]) + c["minutes"]
                if until < 24 * 60:
                    new = {"cmd": "weekly", "title": c["title"], "weekday": c["day"], "at": c["at"], "until": f"{until // 60:02}:{until % 60:02}"}
                    c.clear()
                    c.update(new)
    adds = [c for c in adds if c["cmd"] == "add"]
    if adds and len(adds) == len(commands) and PLAN.match(text):
        commands = [{"cmd": "plan", "day": day, "tasks": [{k: c[k] for k in ("title", "at", "minutes")} for c in adds if c["day"] == day]}
                    for day in dict.fromkeys(c["day"] for c in adds)]
    for c in commands:
        kind = c.get("cmd")
        if kind == "add":
            if ANYWHERE.search(text):
                c["at"] = "any"
            elif invented(c["at"]):
                c["at"] = ""
            if c["minutes"] <= 0 and re.search(r"\bremind", text, re.I):
                c["minutes"] = 15
        elif kind == "move" and invented(c["at"]):
            c["at"] = ""
        elif kind == "plan":
            end = -1
            for t in c["tasks"]:  # a time that I didn't say, or that is inside of the task before, is found by the code
                if t["at"] not in ("", "any", "now"):
                    begin = int(t["at"][:2]) * 60 + int(t["at"][3:])
                    if begin < end or not was_said(t["at"], known):
                        t["at"] = ""
                    else:
                        end = begin + max(t["minutes"], 0)
        elif kind == "shift":
            if (m := re.search(rf"\b(\d{{1,2}}|{'|'.join(NUMBERS)}) hours?\b", text, re.I)):
                n = NUMBERS.get(m[1].lower()) or int(m[1]) if not m[1].isdigit() else int(m[1])
                if abs(c["minutes"]) == n:
                    c["minutes"] *= 60
            if not BUT.search(text) or not set(open_tasks) - set(c.get("except", [])):
                c["except"] = []  # I named no exception, or it named all of them
        elif kind == "note" and LASTING.search(text):
            c["cmd"] = "fact"
    return commands
