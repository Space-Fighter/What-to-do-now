"""Runs the whole server against a real, empty Postgres.

TEST_DATABASE_URL must name a throwaway database: every table in it is dropped.
"""
import asyncio
import io
import json
import os
import subprocess
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event

URL = os.environ.get("TEST_DATABASE_URL")
if not URL:
    pytest.skip("set TEST_DATABASE_URL to a throwaway database", allow_module_level=True)
os.environ["DATABASE_URL"] = URL

from scripts.create_tokens import create_tokens  # noqa: E402
from src import auth, limits, logs, main, planner  # noqa: E402
from src.db import engine  # noqa: E402
from src.schemas import BlockIn  # noqa: E402

DAY = "2030-01-15"
LEET = {"start": "09:00", "end": "10:30", "title": "LeetCode", "category": "leetcode"}
STRIVER = {"start": "11:00", "end": "12:00", "title": "Striver", "category": "striver_dsa"}
REST = {"start": "12:00", "end": "12:30", "title": "Lunch", "category": "break"}


@pytest.fixture(scope="module")
def world():
    def psql(*args):
        subprocess.run(["psql", URL, "-qv", "ON_ERROR_STOP=1", *args], check=True, capture_output=True)
    psql("-c", "drop schema public cascade; create schema public")
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True, cwd=Path(__file__).parents[1])
    me = asyncio.run(create_tokens("Sam", "Asia/Kolkata"))
    other = asyncio.run(create_tokens("Someone else", "Europe/Paris"))
    # The real address, because the MCP library may refuse hosts it doesn't know.
    with TestClient(main.app, base_url="https://daypilot.example.org") as http:
        yield http, me, other


@pytest.fixture(autouse=True)
def full_buckets():
    """The tests are faster than any person, so each one starts with full buckets."""
    auth.by_key.buckets.clear()
    main.by_address.buckets.clear()


def rpc(http, key, method, params=None):
    return http.post("/mcp", headers={"Authorization": f"Bearer {key}", "Accept": "application/json, text/event-stream",
                                      "MCP-Protocol-Version": "2025-06-18"},
                     json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})


def tool(http, key, name, **arguments):
    reply = rpc(http, key, "tools/call", {"name": name, "arguments": arguments})
    assert reply.status_code == 200, reply.text
    result = reply.json()["result"]
    text = "".join(c["text"] for c in result["content"])
    if result.get("isError"):
        return text
    if "structuredContent" in result and result["structuredContent"] is not None:
        data = result["structuredContent"]
        return data["result"] if set(data) == {"result"} else data
    return json.loads(text)


def plan(http, key, day, tasks):
    """Reads the day and then replaces it, as Claude does."""
    version = tool(http, key, "get_schedule", date=day)["version"]
    return tool(http, key, "set_schedule", date=day, blocks=tasks, expected_version=version)


def phone(key):
    return {"Authorization": f"Bearer {key}"}


def press(http, key, block_id, action, press_id=None, at="2030-01-15T10:00:00+05:30"):
    press_id = press_id or str(uuid.uuid4())
    r = http.post("/v1/progress", headers=phone(key), json=[{"id": press_id, "block_id": block_id, "action": action, "at": at}])
    assert r.json() == [press_id], r.text
    return press_id


def blocks(http, me, day=DAY):
    return {b["title"]: b for b in tool(http, me["agent"], "get_schedule", date=day)["blocks"]}


def test_health_needs_no_key(world):
    assert world[0].get("/health").json() == {"ok": True}


def test_each_key_opens_only_its_own_door(world):
    http, me, _ = world
    assert rpc(http, "wrong", "tools/list").status_code == 401
    assert rpc(http, me["device"], "tools/list").status_code == 401
    r = http.get("/v1/sync", params={"from": DAY}, headers=phone(me["agent"]))
    assert (r.status_code, r.json()["error"]["message"]) == (401, "Token not accepted")
    assert http.get("/v1/history").status_code == 401
    assert http.post("/mcp/", json={}).status_code in (401, 404)


def test_claude_sees_nine_tools(world):
    http, me, _ = world
    tools = {t["name"]: t for t in rpc(http, me["agent"], "tools/list").json()["result"]["tools"]}
    assert set(tools) == {"get_schedule", "set_schedule", "update_block", "delete_block", "get_progress", "add_note",
                          "shift_tasks", "swap_tasks", "undo_last_change"}
    assert set(tools["get_progress"]["inputSchema"]["properties"]) == {"from", "to"}


def test_plan_reaches_the_phone_once(world):
    http, me, _ = world
    assert plan(http, me["agent"], DAY, [STRIVER, LEET, REST]) == {"date": DAY, "version": 1}
    r = http.get("/v1/sync", params={"from": DAY}, headers=phone(me["device"]))
    assert r.headers["etag"] == f'"{DAY}:1"'
    assert [b["start"] for b in r.json()["days"][0]["blocks"]] == ["09:00", "11:00", "12:00"]
    again = http.get("/v1/sync", params={"from": DAY}, headers={**phone(me["device"]), "If-None-Match": r.headers["etag"]})
    assert (again.status_code, again.content) == (304, b"")


def test_bad_plans_are_explained_and_change_nothing(world):
    http, me, _ = world
    before = tool(http, me["agent"], "get_schedule", date=DAY)["version"]
    clash = {**STRIVER, "start": "10:00"}
    assert "10:00 Striver overlaps 09:00 LeetCode" in plan(http, me["agent"], DAY, [LEET, clash])
    assert "end must be after start" in plan(http, me["agent"], DAY, [{**LEET, "end": "08:00"}])
    for wrong in [{**LEET, "start": "9am"}, {**LEET, "start": "25:00"}, {**LEET, "category": "chess"}, {**LEET, "title": ""}]:
        assert isinstance(tool(http, me["agent"], "set_schedule", date=DAY, blocks=[wrong]), str)
    assert isinstance(tool(http, me["agent"], "set_schedule", date="2030-02-30", blocks=[], expected_version=0), str)
    assert tool(http, me["agent"], "get_schedule", date=DAY)["version"] == before


def test_same_press_twice_counts_once_and_finished_work_is_kept(world):
    http, me, _ = world
    leet = blocks(http, me)["LeetCode"]["id"]
    snooze = press(http, me["device"], leet, "snooze")
    press(http, me["device"], leet, "snooze", snooze)
    press(http, me["device"], leet, "done", at="2030-01-15T10:20:00+05:30")

    # A new plan without LeetCode: it was done, so it stays. Striver moves, so it gets a new row.
    plan(http, me["agent"], DAY, [{**STRIVER, "start": "11:30"}, REST])
    now = blocks(http, me)
    assert now["LeetCode"]["id"] == leet and now["LeetCode"]["status"] == "done"

    # Its time is free again, so a new task may use it. Only the same start time is refused.
    assert "already answered" in plan(http, me["agent"], DAY, [{**STRIVER, "start": "09:00"}])
    assert "version" in plan(http, me["agent"], DAY, [{**STRIVER, "start": "09:40"}, REST])
    now = blocks(http, me)
    assert now["LeetCode"]["status"] == "done" and now["Striver"]["start"] == "09:40"
    moved = tool(http, me["agent"], "update_block", id=now["Striver"]["id"], fields={"start": "09:20"})
    assert moved["start"] == "09:20"
    assert "already answered" in tool(http, me["agent"], "update_block", id=moved["id"], fields={"start": "09:00"})

    rows = tool(http, me["agent"], "get_progress", **{"from": DAY, "to": DAY})
    assert [(r["title"], r["status"], r["snoozed"]) for r in rows] == [
        ("LeetCode", "done", 1), ("Striver", "no_answer", 0), ("Lunch", "no_answer", 0)]


def test_unchanged_task_keeps_its_id(world):
    http, me, _ = world
    before = blocks(http, me)["Lunch"]["id"]
    plan(http, me["agent"], DAY, [STRIVER, {**REST, "end": "12:45"}])
    after = blocks(http, me)["Lunch"]
    assert (after["id"], after["end"]) == (before, "12:45")


def test_update_and_delete_one_block(world):
    http, me, _ = world
    striver = blocks(http, me)["Striver"]["id"]
    version = tool(http, me["agent"], "get_schedule", date=DAY)["version"]
    changed = tool(http, me["agent"], "update_block", id=striver, fields={"start": "14:00", "end": "15:00"})
    assert (changed["title"], changed["start"]) == ("Striver", "14:00")
    assert "overlaps" in tool(http, me["agent"], "update_block", id=striver, fields={"start": "12:15", "end": "15:00"})
    assert "end must be after start" in tool(http, me["agent"], "update_block", id=striver, fields={"end": "13:00"})
    assert tool(http, me["agent"], "delete_block", id=striver) == {"deleted": striver}
    assert "no such block" in tool(http, me["agent"], "delete_block", id=striver)
    assert "Striver" not in blocks(http, me)
    assert tool(http, me["agent"], "get_schedule", date=DAY)["version"] == version + 2
    press(http, me["device"], striver, "done")  # answered offline, before the phone heard of it


def test_nobody_reaches_another_persons_plan(world):
    http, me, other = world
    lunch = blocks(http, me)["Lunch"]["id"]
    assert tool(http, other["agent"], "get_schedule", date=DAY)["blocks"] == []
    assert "no such block" in tool(http, other["agent"], "update_block", id=lunch, fields={"title": "Hacked"})
    assert "no such block" in tool(http, other["agent"], "delete_block", id=lunch)
    press(http, other["device"], lunch, "skip")
    assert blocks(http, me)["Lunch"]["status"] is None


def test_newest_five_notes(world):
    http, me, other = world
    for i in range(6):
        tool(http, me["agent"], "add_note", text=f"note {i}'); drop table notes; --")
    notes = tool(http, me["agent"], "get_schedule")["notes"]
    assert [n[:6] for n in notes] == [f"note {i}" for i in (5, 4, 3, 2, 1)]
    assert tool(http, other["agent"], "get_schedule")["notes"] == []


def test_history_leaves_out_breaks(world):
    http, me, _ = world
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
    plan(http, me["agent"], today, [LEET, STRIVER, REST])
    press(http, me["device"], blocks(http, me, today)["LeetCode"]["id"], "done")
    assert http.get("/v1/history", headers=phone(me["device"])).json() == [
        {"day": today, "total": 2, "done": 1, "percent_done": 50}]


def test_progress_limits_and_bad_requests(world):
    http, me, _ = world
    assert "92 days" in tool(http, me["agent"], "get_progress", **{"from": "2030-01-01", "to": "2031-01-01"})
    r = http.post("/v1/progress", headers=phone(me["device"]), json=[{"id": "x"}])
    assert (r.status_code, r.json()["error"]["code"]) == (400, "bad_data")
    assert http.get("/v1/sync", params={"from": "soon"}, headers=phone(me["device"])).status_code == 400


def test_warns_when_a_task_is_about_to_start():
    today = date(2030, 1, 15)
    now = datetime(2030, 1, 15, 14, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
    soon = BlockIn(start="14:10", end="15:00", title="Call", category="other")
    assert "14:10 Call starts very soon" in planner.starts_soon(now, today, [soon])
    assert planner.starts_soon(now, date(2030, 1, 16), [soon]) is None
    assert planner.starts_soon(now - timedelta(hours=1), today, [soon]) is None


def test_the_second_of_two_agents_must_read_again(world):
    """Both read version 0. Only one may save, or it would erase the other's plan unseen."""
    http, me, _ = world
    day = "2030-03-01"
    with ThreadPoolExecutor(2) as pool:
        replies = list(pool.map(lambda b: tool(http, me["agent"], "set_schedule", date=day, blocks=[b],
                                               expected_version=0), [LEET, STRIVER]))
    refused = [r for r in replies if isinstance(r, str)]
    assert len(refused) == 1 and "Call get_schedule again" in refused[0]
    saved = tool(http, me["agent"], "get_schedule", date=day)
    assert saved["version"] == 1 and len(saved["blocks"]) == 1
    assert "changed after you read it" in tool(http, me["agent"], "set_schedule", date="2030-03-02",
                                               blocks=[LEET], expected_version=3)
    assert tool(http, me["agent"], "get_schedule", date="2030-03-02")["version"] == 0


def times(http, me, day):
    return {t: (b["start"], b["end"]) for t, b in blocks(http, me, day).items()}


def test_shift_moves_only_open_tasks(world):
    http, me, _ = world
    day = "2030-04-01"
    use = lambda name, **a: tool(http, me["agent"], name, **a)
    plan(http, me["agent"], day, [LEET, {**STRIVER, "start": "10:30", "end": "12:00"}, REST])
    press(http, me["device"], blocks(http, me, day)["LeetCode"]["id"], "done")
    ids = {t: b["id"] for t, b in blocks(http, me, day).items()}

    # Striver moves onto the old place of Lunch, while Lunch moves on.
    moved = use("shift_tasks", date=day, minutes=90)["moved"]
    assert moved == [{"title": "Striver", "was": "10:30", "start": "12:00", "end": "13:30"},
                     {"title": "Lunch", "was": "12:00", "start": "13:30", "end": "14:00"}]
    assert times(http, me, day)["LeetCode"] == ("09:00", "10:30")
    assert {t: b["id"] for t, b in blocks(http, me, day).items()} == ids  # the alarms stay the same ones

    use("shift_tasks", date=day, minutes=15, starting_from="13:00")
    assert times(http, me, day)["Striver"] == ("12:00", "13:30") and times(http, me, day)["Lunch"][0] == "13:45"
    assert "overlaps" in use("shift_tasks", date=day, minutes=-30, starting_from="13:00")
    assert "leave the day" in use("shift_tasks", date=day, minutes=700)
    assert "no open task" in use("shift_tasks", date="2030-04-02", minutes=5)
    assert times(http, me, day)["Lunch"][0] == "13:45"


def test_swap_keeps_each_length(world):
    http, me, _ = world
    day = "2030-04-03"
    plan(http, me["agent"], day, [LEET, STRIVER, REST])
    ids = {t: b["id"] for t, b in blocks(http, me, day).items()}
    tool(http, me["agent"], "swap_tasks", one=ids["Striver"], other=ids["LeetCode"])
    assert times(http, me, day) == {"Striver": ("09:00", "10:00"), "LeetCode": ("10:30", "12:00"), "Lunch": ("12:00", "12:30")}
    # Same length: each takes exactly the other's start time.
    plan(http, me["agent"], day, [{**LEET, "end": "10:00"}, STRIVER])
    ids = {t: b["id"] for t, b in blocks(http, me, day).items()}
    tool(http, me["agent"], "swap_tasks", one=ids["LeetCode"], other=ids["Striver"])
    assert times(http, me, day) == {"Striver": ("09:00", "10:00"), "LeetCode": ("11:00", "12:00")}
    press(http, me["device"], ids["Striver"], "skip")
    assert "can't be moved" in tool(http, me["agent"], "swap_tasks", one=ids["LeetCode"], other=ids["Striver"])


def test_undo_goes_back_step_by_step(world):
    http, _, _ = world
    me = new_user()
    day = "2030-04-05"
    use = lambda name, **a: tool(http, me["agent"], name, **a)
    assert "nothing to undo" in use("undo_last_change")
    plan(http, me["agent"], day, [LEET, STRIVER])
    first = blocks(http, me, day)
    use("shift_tasks", date=day, minutes=30)
    use("delete_block", id=first["Striver"]["id"])
    plan(http, me["agent"], day, [REST])
    assert set(blocks(http, me, day)) == {"Lunch"}

    assert use("undo_last_change")["undone"] == "a new plan for the day"
    assert set(blocks(http, me, day)) == {"LeetCode"}
    assert use("undo_last_change")["undone"] == "taking out Striver"
    assert use("undo_last_change")["undone"] == "moving tasks by 30 minutes"
    assert blocks(http, me, day) == first  # ids too

    # What I did in the meantime isn't undone.
    use("shift_tasks", date=day, minutes=30)
    press(http, me["device"], first["LeetCode"]["id"], "done")
    use("undo_last_change")
    assert times(http, me, day) == {"LeetCode": ("09:30", "11:00"), "Striver": ("11:00", "12:00")}
    assert blocks(http, me, day)["LeetCode"]["status"] == "done"


def test_an_answer_reaches_a_second_phone(world):
    http, me, _ = world
    day = "2030-03-05"
    plan(http, me["agent"], day, [LEET])
    ask = lambda etag="": http.get("/v1/sync", params={"from": day}, headers={**phone(me["device"]), "If-None-Match": etag})
    before = ask().headers["etag"]
    leet = blocks(http, me, day)["LeetCode"]["id"]
    press(http, me["device"], leet, "snooze")
    assert ask(before).status_code == 304
    done = press(http, me["device"], leet, "done")
    after = ask(before)
    assert after.json()["days"][0]["blocks"][0]["status"] == "done"
    press(http, me["device"], leet, "done", done)  # sent again after a lost reply
    assert ask(after.headers["etag"]).status_code == 304


def test_reading_a_day_costs_three_queries(world):
    http, me, _ = world
    blocks(http, me)  # the key is remembered now
    seen = []
    listen = lambda conn, cursor, statement, *rest: seen.append(statement)
    event.listen(engine.sync_engine, "before_cursor_execute", listen)
    try:
        blocks(http, me)
    finally:
        event.remove(engine.sync_engine, "before_cursor_execute", listen)
    assert len(seen) == 3, seen


def new_user():
    lines = subprocess.run([sys.executable, "-m", "scripts.create_tokens", "New", "Asia/Kolkata"], check=True,
                           capture_output=True, text=True, cwd=Path(__file__).parents[1]).stdout.splitlines()
    return {"agent": lines[0].split()[-1], "device": lines[1].split()[-1]}


def script(name, *words):
    """Runs a script as I would on the server, and returns the last word that it prints."""
    done = subprocess.run([sys.executable, "-m", f"scripts.{name}", *words], check=True,
                          capture_output=True, text=True, cwd=Path(__file__).parents[1])
    return done.stdout.split()[-1]


def test_old_and_replaced_keys_stop_working(world):
    http, me, _ = world
    key = script("create_tokens", "Old key", "Asia/Kolkata")
    ask = lambda k: http.get("/v1/history", headers=phone(k)).status_code
    assert ask(key) == 200
    new = script("replace_key", "Old key", "device")
    auth.checked.clear()  # as if a minute had passed
    assert (ask(key), ask(new)) == (401, 200)
    subprocess.run(["psql", URL, "-qc", f"update api_tokens set expires_at = now() where token_hash = '{auth.scramble(new)}'"], check=True)
    auth.checked.clear()
    assert ask(new) == 401


def test_too_many_requests_are_refused(world):
    http, _, other = world
    replies = [http.get("/v1/history", headers=phone(other["device"])).status_code for _ in range(70)]
    assert replies[0] == 200 and replies[-1] == 429


def test_the_bucket_fills_up_again(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(limits.time, "monotonic", lambda: clock[0])
    limit = limits.Limit(per_minute=60, burst=2)
    assert [limit.take("me") for _ in range(3)] == [True, True, False]
    clock[0] = 1
    assert [limit.take("me") for _ in range(2)] == [True, False]


def test_ready_checks_the_database_and_logs_hold_no_secrets(world):
    http, me, _ = world
    assert http.get("/ready").json() == {"ok": True}
    screen, written = logs._out.stream, io.StringIO()
    logs._out.setStream(written)
    try:
        r = http.get("/v1/history", headers=phone(me["device"]))
    finally:
        logs._out.setStream(screen)
    line = json.loads(written.getvalue())
    assert line["path"] == "/v1/history"
    assert line["request"] == r.headers["x-request-id"] and line["status"] == 200 and line["ms"] > 0
    assert me["device"] not in json.dumps(line)


def test_migrations_match_the_models(world):
    """Fails if someone changes models.py and forgets the migration."""
    subprocess.run([sys.executable, "-m", "alembic", "check"], check=True, cwd=Path(__file__).parents[1])
