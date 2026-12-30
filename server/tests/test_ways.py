"""Who thinks: the customer's own phone for free, or Gemini for those who pay."""
import json
import threading
import time
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from test_customers import account, outside, owner, ready, sign_in, sql  # noqa: F401
from test_server import DAY, LEET, phone, tool

from src import gemini, usage
from src import phone as phones


@pytest.fixture
def customer(ready, outside, monkeypatch):  # noqa: F811
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    name = uuid.uuid4().hex
    return sign_in(ready, outside, sub=name, email=f"{name}@gmail.com")


def think(http, me, text, answer):
    """Sends a message like the app: `answer` gets what the phone's model reads, and gives what it writes."""
    id, events = str(uuid.uuid4()), []

    def talk():
        r = http.post("/v1/chat", json={"id": id, "text": text, "can_think": True}, headers=phone(me["device"]))
        events.extend(json.loads(line[6:]) for line in r.text.splitlines() if line.startswith("data: "))
    line = threading.Thread(target=talk)
    line.start()
    for _ in range(200):
        if uuid.UUID(id) in phones._waiting or not line.is_alive():
            break
        time.sleep(0.02)
    if line.is_alive():
        reply = http.post(f"/v1/chat/{id}/thought", json={"answer": answer}, headers=phone(me["device"]))
        assert reply.status_code == 200, reply.text
    line.join()
    return events


def blocks(http, me, day=DAY):
    days = http.get("/v1/sync", params={"from": day}, headers=phone(me["device"])).json()["days"]
    return {b["title"]: (b["start"], b["end"]) for d in days if d["day"] == day for b in d["blocks"]}


wish = lambda *do, say="": json.dumps({"do": list(do), "say": say})


def test_the_phone_thinks_and_the_server_acts(ready, customer):  # noqa: F811
    today = f"{datetime.now(ZoneInfo(account(ready, customer)['timezone'])):%Y-%m-%d}"
    tool(ready, key(ready, customer), "add_tasks", date=today, tasks=[LEET])
    first, *_, last = think(ready, customer, "make leetcode shorter, half an hour is enough", wish({"cmd": "length", "task": "LeetCode", "how": "set", "minutes": 30}))
    assert first["type"] == "think" and "09:00-10:30 LeetCode" in first["prompt"] and "commands" in first["system"] and "LeetCode" in first["form"]
    assert last["changed"] and "30 minutes" in last["text"]
    assert blocks(ready, customer, today)["LeetCode"][1] == "09:30"
    assert account(ready, customer)["thinks"] is False and account(ready, customer)["plus"] is False
    assert sql(f"select count(*) from usage where user_id = '{owner(customer)}'") == "0"  # it is free


def key(http, me):
    return http.post("/v1/claude-key", headers=phone(me["device"])).json()["key"]


@pytest.mark.parametrize("answer", [None, "", "no json", '{"do": [{"cmd": "run"}], "say": ""}', '{"do": [{"cmd": "length", "task": "No such", "how": "set", "minutes": 5}], "say": ""}',
                                    '{"do": [{"cmd": "shift", "minutes": "x", "color": 1}], "say": ""}', '{"do": [{}], "say": ""}'])
def test_nonsense_from_a_phone_changes_nothing(ready, customer, answer):  # noqa: F811
    last = think(ready, customer, "do something with my day", answer)[-1]
    assert last["type"] == "done" and not last["changed"] and last["text"]


def test_nobody_answers_for_another_phone(ready, outside, customer):  # noqa: F811
    other = sign_in(ready, outside, sub="thief", email="thief@gmail.com")
    id = uuid.uuid4()
    line = threading.Thread(target=lambda: ready.post("/v1/chat", json={"id": str(id), "text": "hm what now then", "can_think": True}, headers=phone(customer["device"])))
    line.start()
    while id not in phones._waiting:
        time.sleep(0.02)
    hand_in = lambda who: ready.post(f"/v1/chat/{id}/thought", json={"answer": wish(say="Hi.")}, headers=phone(who["device"])).status_code
    assert hand_in(other) == 404 and hand_in(customer) == 200
    line.join()
    assert hand_in(customer) == 404


# ------------------------------------------------------------ Gemini
@pytest.fixture
def google(outside, monkeypatch):  # noqa: F811
    """Plays Gemini's API: a list of replies, each a list of parts."""
    import httpx
    asked, replies = [], []

    def answer(request):
        asked.append(json.loads(request.content) | {"key": request.headers["x-goog-api-key"]})
        reply = replies.pop(0)
        if isinstance(reply, int):
            return httpx.Response(reply)
        parts, why = reply
        used = {"promptTokenCount": 1000, "cachedContentTokenCount": 400, "candidatesTokenCount": 60, "thoughtsTokenCount": 40}
        pieces = [{"candidates": [{"content": {"role": "model", "parts": [p]}}]} for p in parts] + [{"candidates": [{"finishReason": why}], "usageMetadata": used}]
        return httpx.Response(200, text="".join(f"data: {json.dumps(p)}\n\n" for p in pieces))
    real = httpx.AsyncClient
    monkeypatch.setattr(gemini.httpx, "AsyncClient", lambda **k: real(transport=httpx.MockTransport(answer)))
    monkeypatch.setenv("GEMINI_API_KEY", "g-test")
    monkeypatch.setenv("MONTHLY_DOLLARS", "1000")
    return asked, replies


def pay(me):
    sql(f"update users set plus = true where id = '{owner(me)}'")


def test_gemini_answers_those_who_pay(ready, customer, google):  # noqa: F811
    asked, replies = google
    pay(customer)
    call = {"functionCall": {"name": "add_tasks", "id": "c1", "args": {"date": DAY, "tasks": [LEET]}}, "thoughtSignature": "sig"}
    replies += [([call], "STOP"), ([{"text": "LeetCode is "}, {"text": "at 9:00."}], "STOP")]
    events = say_(ready, customer, "add leetcode on the 15th at nine")
    assert events[-1]["text"] == "LeetCode is at 9:00." and events[-1]["changed"]
    assert {"type": "working", "tool": "add_tasks"} in events and list(blocks(ready, customer)) == ["LeetCode"]
    forms = [f["parametersJsonSchema"] for f in asked[0]["tools"][0]["functionDeclarations"]]
    assert "$ref" not in json.dumps(forms) and "LeetCode" not in json.dumps(forms) and asked[0]["key"] == "g-test"
    model, mine = asked[1]["contents"][1:]
    assert model["parts"] == [call]  # with its signature, or Gemini refuses it
    assert mine["parts"][0]["functionResponse"]["id"] == "c1" and "output" in mine["parts"][0]["functionResponse"]["response"]
    one = 1000 * 0.30 + 100 * 2.50
    assert sql(f"select messages, micros from usage where user_id = '{owner(customer)}'") == f"1|{round(2 * one)}"
    assert account(ready, customer)["thinks"] is True and account(ready, customer)["plus"] is True


def say_(http, me, text, **more):
    r = http.post("/v1/chat", json={"id": str(uuid.uuid4()), "text": text} | more, headers=phone(me["device"]))
    return [json.loads(line[6:]) for line in r.text.splitlines() if line.startswith("data: ")]


@pytest.mark.parametrize("reply", [429, 500, ([{"text": "half"}], "MAX_TOKENS"), ([], "SAFETY"),
                                   ([{"functionCall": {"name": "add_tasks", "args": {"date": DAY, "tasks": [LEET]}}}], "MAX_TOKENS")])
def test_a_broken_gemini_answer_changes_nothing(ready, customer, google, reply):  # noqa: F811
    pay(customer)
    google[1].append(reply)
    assert say_(ready, customer, "add leetcode at nine")[-1]["text"].startswith("I can't think right now.")
    assert not blocks(ready, customer)


def test_who_does_not_pay_never_reaches_gemini(ready, customer, google):  # noqa: F811
    assert "free brain" in say_(ready, customer, "hi there you")[-1]["text"] and not google[0]


def test_after_the_days_allowance_the_phone_goes_on(ready, customer, google, monkeypatch):  # noqa: F811
    pay(customer)
    monkeypatch.setenv("DAILY_DOLLARS_EACH", "0")
    assert think(ready, customer, "how are you today my friend", wish(say="Fine."))[-1]["text"] == "Fine."
    assert not google[0] and usage.gemini()
