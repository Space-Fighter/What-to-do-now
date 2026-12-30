"""Skip a task: the server argues once with a true reason, then does what I say. No AI until I use my own words."""
import json
import uuid
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from test_chat import claude, me, say  # noqa: F401
from test_server import blocks, new_user, phone, plan, tool

from src import planner

DAY = "2030-01-15"  # a Tuesday
TASKS = [("LeetCode", "14:00", "15:00"), ("Gym", "15:00", "16:00"), ("Read", "18:00", "19:00")]


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    now = {"t": "14:05"}
    monkeypatch.setattr(planner, "clock", lambda zone: datetime.fromisoformat(f"{DAY}T{now['t']}").replace(tzinfo=ZoneInfo(zone)))
    return now


def day_of(http, me, tasks=TASKS, day=DAY, **extra):
    plan(http, me["agent"], day, [{"title": t, "start": a, "end": b, "category": "other"} | extra for t, a, b in tasks])
    return {b["title"]: b for b in blocks(http, me, day).values()}


def skip(http, me, block, message_id=None):
    r = http.post("/v1/chat", headers=phone(me["device"]), json={
        "id": message_id or str(uuid.uuid4()), "text": f"Skip {block['title']}", "skip": block["id"]})
    return json.loads(r.text.strip().split("\n\n")[-1][6:])


now_is = lambda http, me: {b["title"]: (b["start"][:5], b["end"][:5], b["status"]) for b in blocks(http, me, DAY).values()}


def test_skip_counts_at_once_and_it_argues_once(world, claude, me):
    http = world[0]
    task = day_of(http, me)["LeetCode"]
    mine = str(uuid.uuid4())
    reply = skip(http, me, task, mine)
    assert reply["changed"] and reply["text"] == (
        "LeetCode is skipped. But are you sure? It is only 60 minutes. How about just 15 minutes now?")
    assert reply["choices"] == ["15 minutes now", "Skip it anyway", "Something urgent came up", "It’s not important anymore"]
    assert now_is(http, me)["LeetCode"] == ("14:00", "15:00", "skip")
    assert skip(http, me, task, mine) == reply  # sent twice, said once
    assert http.get("/v1/chat", headers=phone(me["device"])).json()[-1]["choices"] == reply["choices"]

    end = say(http, me, "Skip it anyway")[-1]
    assert end["text"] == "You’re the boss. LeetCode stays skipped, and 14:00 to 15:00 is free." and "choices" not in end
    assert claude.jobs == []


@pytest.mark.parametrize("words, end", [("15 minutes now", "14:20"), ("Okay", "14:20"), ("undo", "15:00")])
def test_it_convinced_me(world, claude, me, words, end):
    http = world[0]
    skip(http, me, day_of(http, me)["LeetCode"])
    reply = say(http, me, words)[-1]
    assert reply["changed"] and reply["text"] == f"Good. LeetCode is yours until {end}."
    assert now_is(http, me)["LeetCode"] == ("14:00", end, None) and claude.jobs == []


def test_the_short_version_stops_before_the_next_task(world, claude, me, clock):
    http = world[0]
    task = day_of(http, me)["LeetCode"]
    clock["t"] = "14:40"
    skip(http, me, task)
    clock["t"] = "14:52"
    assert "until 15:00" in say(http, me, "15 minutes now")[-1]["text"]
    skip(http, me, task)
    clock["t"] = "15:00"
    assert "no time left" in say(http, me, "15 minutes now")[-1]["text"]
    assert now_is(http, me)["LeetCode"][2] == "skip"


def test_a_late_yes_begins_now(world, claude, me, clock):
    http = world[0]
    task = day_of(http, me)["Gym"]
    clock["t"] = "15:30"
    skip(http, me, task)
    clock["t"] = "16:10"
    say(http, me, "yes")
    assert now_is(http, me)["Gym"] == ("16:10", "16:25", None)


def test_not_important_takes_it_out_and_undo_brings_it_back(world, claude, me):
    http = world[0]
    skip(http, me, day_of(http, me)["LeetCode"])
    assert "out of your plan" in say(http, me, "It’s not important anymore")[-1]["text"]
    assert "LeetCode" not in now_is(http, me)
    say(http, me, "undo")
    assert now_is(http, me)["LeetCode"] == ("14:00", "15:00", "skip") and claude.jobs == []


def test_something_urgent_goes_to_claude_with_the_skipped_task(world, claude, me):
    http = world[0]
    ids = day_of(http, me)
    skip(http, me, ids["LeetCode"])
    assert "What is it" in say(http, me, "Something urgent came up")[-1]["text"] and claude.jobs == []
    claude.steps = [("shift_tasks", {"minutes": 30}),
                    ("add_tasks", {"date": DAY, "tasks": [{"title": "Call the bank", "start": "14:10", "end": "14:40", "category": "other"}]}),
                    "The bank comes first, and the gym moved to 15:30."]
    say(http, me, "the bank called, half an hour")
    job = claude.jobs[0]
    assert '"just_skipped"' in job.prompt and ids["LeetCode"]["id"] in job.prompt
    after = now_is(http, me)
    assert after["Call the bank"][:2] == ("14:10", "14:40") and after["Gym"][0] == "15:30"
    say(http, me, "how is my day?")
    assert '"just_skipped"' not in claude.jobs[1].prompt  # that talk is over


def test_other_commands_in_between_end_the_talk(world, claude, me):
    http = world[0]
    skip(http, me, day_of(http, me)["LeetCode"])
    say(http, me, "what's next?")
    say(http, me, "move everything by 10 minutes")
    say(http, me, "undo")
    after = now_is(http, me)
    assert after["LeetCode"][2] == "skip" and after["Gym"][0] == "15:00"


@pytest.mark.parametrize("answers, expected", [
    ({1: "skip"}, "You skipped it yesterday too."), ({3: "skip"}, "You skipped it on Saturday too."),
    ({1: "skip", 2: "done", 4: "skip"}, "already skipped it 2 times in the last week"),
    ({1: "done", 2: "done", 3: "done", 4: None}, "You did it the last 3 times. Don’t stop now.")])
def test_the_reason_is_true(world, claude, me, answers, expected):
    http = world[0]
    for ago, action in answers.items():
        day = (date.fromisoformat(DAY) - timedelta(days=ago)).isoformat()
        block = day_of(http, me, [("leetcode", "10:00", "11:00")], day)["leetcode"]
        if action:
            tool(http, me["agent"], "answer_task", id=block["id"], answer=action)
    assert expected in skip(http, me, day_of(http, me)["LeetCode"])["text"]


def test_a_full_day_is_a_reason(world, claude, me):
    http = world[0]
    task = day_of(http, me, [("LeetCode", "14:00", "15:00"), ("Work", "15:10", "21:30")])["LeetCode"]
    assert "You have no other 60 free minutes today." in skip(http, me, task)["text"]


def test_it_never_argues_about_a_break_an_appointment_or_the_past(world, claude, me, clock):
    http = world[0]
    for extra in ({"category": "break"}, {"pinned": True}):
        someone = new_user()
        reply = skip(http, someone, day_of(http, someone, **extra)["LeetCode"])
        assert reply["text"] == "LeetCode is skipped. Its time is free again." and "choices" not in reply
    task = day_of(http, me)["LeetCode"]
    clock["t"] = "15:30"
    assert "choices" not in skip(http, me, task)


def test_the_task_of_someone_else_stays_untouched(world, claude, me):
    http, other = world[0], new_user()
    task = day_of(http, other)["LeetCode"]
    assert "isn’t in your plan" in skip(http, me, task)["text"]
    assert now_is(http, other)["LeetCode"][2] is None


def test_claude_can_open_a_task_again(world, me):
    http = world[0]
    task = day_of(http, me)["LeetCode"]
    tool(http, me["agent"], "answer_task", id=task["id"], answer="skip")
    tool(http, me["agent"], "answer_task", id=task["id"], answer="reopen")
    assert now_is(http, me)["LeetCode"] == ("14:00", "15:00", None)


def test_skipping_most_of_the_day_needs_a_yes(world, claude, me):
    http = world[0]
    ids = day_of(http, me)
    claude.steps = [("delete_block", {"id": ids["Read"]["id"]}),
                    *(("answer_task", {"id": ids[t]["id"], "answer": "skip"}) for t in ("LeetCode", "Gym")), "Are you sure?"]
    reply = say(http, me, "I'm done with this whole day")[-1]
    assert reply["needs_yes"] and not reply["changed"]
    assert [b[2] for b in now_is(http, me).values()] == [None, None, None]  # the first two are back as well
    say(http, me, "yes")
    assert [b[2] for b in now_is(http, me).values()] == ["skip", "skip"]
