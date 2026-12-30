import pytest

from src.mend import mend, minutes_between, was_said

add = lambda **c: {"cmd": "add", "title": "Tea", "day": "today", "at": "", "minutes": 30} | c


@pytest.mark.parametrize("at,text,yes", [
    ("20:00", "at 8 in the evening", True), ("20:00", "at eight", True), ("18:45", "quarter to seven", True), ("12:00", "at noon", True),
    ("19:15", "quarter past seven", True), ("19:00", "45 minutes of reading", False), ("14:00", "one hour of reading", False), ("21:00", "at 25 o'clock", False)])
def test_a_time_that_i_said(at, text, yes):
    assert was_said(at, text) is yes


def test_sums():
    assert minutes_between("exam from 10 to 1") == 180
    assert minutes_between("from 2:30 to four") == 90
    assert mend([{"cmd": "shift", "minutes": 14, "from": "", "except": []}], "all 14 hours later")[0]["minutes"] == 840
    assert mend([{"cmd": "shift", "minutes": -2, "from": "", "except": []}], "two hours earlier")[0]["minutes"] == -120
    assert mend([{"cmd": "shift", "minutes": 30, "from": "", "except": ["A", "B"]}], "all later", "", ["A", "B"])[0]["except"] == []


def test_a_new_task_only_has_what_i_said():
    one = lambda text, **c: mend([add(**c)], text)[0]
    assert one("add tea", at="19:00")["at"] == ""
    assert one("tea wherever it fits", at="19:00")["at"] == "any"
    assert one("tea after the gym", at="18:00")["at"] == "18:00"
    assert one("tea at 5", at="17:00")["at"] == "17:00"
    assert one("remind me of tea at 5", at="17:00", minutes=0)["minutes"] == 15
    assert one("exam on the 24th from 10 to 1", at="10:00", day="20") == add(at="10:00", day="24", minutes=180)


def test_every_week_and_plans():
    assert mend([add(day="thursday", at="14:00", minutes=120)], "lab every thursday from 2 to 4") == [
        {"cmd": "weekly", "title": "Tea", "weekday": "thursday", "at": "14:00", "until": "16:00"}]
    assert mend([add(day="thursday", at="14:00")], "tea on thursday at 2")[0]["cmd"] == "add"
    plan = mend([add(day="tomorrow", at="08:00", minutes=120), add(day="tomorrow", at="09:00", minutes=60)], "plan tomorrow: two hours of tea from 8, then one hour of tea")
    assert [(c["cmd"], [t["at"] for t in c["tasks"]]) for c in plan] == [("plan", ["08:00", ""])]


def test_lasting_things_are_facts():
    assert mend([{"cmd": "note", "text": "x"}], "I never sleep before one")[0]["cmd"] == "fact"
    assert mend([{"cmd": "note", "text": "x"}], "I slept badly")[0]["cmd"] == "note"


def test_what_needs_no_model():
    lessons = mend([{"cmd": "done", "task": "Tea"}], "my timetable\nMon 9:00-10:00 Maths\nThursday 14:00 - 16:00 DBMS lab")
    assert [(c["title"], c["weekday"], c["at"], c["until"]) for c in lessons] == [
        ("Maths", "monday", "09:00", "10:00"), ("DBMS lab", "thursday", "14:00", "16:00")]
    assert mend([add()], "I can never focus after lunch") == [{"cmd": "fact", "text": "I can never focus after lunch"}]


def test_nothing_happens_twice():
    shift = {"cmd": "shift", "minutes": 30, "from": "", "except": ["Gym"]}
    assert mend([shift, shift, shift | {"from": "14:00"}], "all half an hour later", "", ["Gym", "Tea"]) == [shift | {"except": []}]
    assert mend([shift], "all half an hour later but not the gym", "", ["Gym", "Tea"])[0]["except"] == ["Gym"]
    assert mend([add(at="22:00")], "exam from 10 to 1")[0] == add(at="10:00", minutes=180)
