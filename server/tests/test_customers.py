"""Customers: signing in, staying apart, what the paid API may cost, and leaving."""
import base64
import hashlib
import json
import os
import secrets
import subprocess
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import anthropic
import jwt
import pytest
from conftest import URL
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from test_chat import say
from test_server import DAY, LEET, blocks, new_user, phone, rpc, tool

from src import claude, gateway, gemini, signin, usage
from src.auth import scramble
from src.models import Base

ZONE = "Asia/Kolkata"


class StandIn:
    """Plays Google, Apple, the email service and Claude's API, over real HTTP."""

    def __init__(self):
        self.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.wrong_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.claims, self.sign_with, self.forms, self.mails = {}, self.key, [], []
        self.turns, self.asked = [], []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_): pass

            def answer(self, body, kind="application/json", status=200):
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):  # the public keys
                public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(outer.key.public_key()))
                self.answer(json.dumps({"keys": [public | {"kid": "k", "use": "sig", "alg": "RS256"}]}).encode())

            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                if self.path == "/token":
                    outer.forms.append({k: v[0] for k, v in parse_qs(body.decode()).items()})
                    signed = jwt.encode(outer.claims, outer.sign_with, algorithm="RS256", headers={"kid": "k"})
                    return self.answer(json.dumps({"id_token": signed}).encode())
                if self.path == "/emails":
                    outer.mails.append(json.loads(body))
                    return self.answer(b"{}")
                outer.asked.append(json.loads(body))
                step = outer.turns.pop(0)
                if isinstance(step, int):
                    return self.answer(b'{"type":"error","error":{"type":"api_error","message":"no"}}', status=step)
                self.answer(as_stream(step), "text/event-stream")

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.address = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


def as_stream(step):
    """One reply of the model, cut into the events that the real API sends."""
    block, stop, used = step
    if block["type"] == "tool_use":
        start, delta = block | {"input": {}}, {"type": "input_json_delta", "partial_json": json.dumps(block["input"])}
    else:
        start, delta = {"type": "text", "text": ""}, {"type": "text_delta", "text": block["text"]}
    events = [
        {"type": "message_start", "message": {"id": "m", "type": "message", "role": "assistant", "content": [], "model": "x",
                                              "stop_reason": None, "stop_sequence": None, "usage": used | {"output_tokens": 1}}},
        {"type": "content_block_start", "index": 0, "content_block": start},
        {"type": "content_block_delta", "index": 0, "delta": delta},
        {"type": "content_block_stop", "index": 0},
        {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": used["output_tokens"]}},
        {"type": "message_stop"}]
    return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()


USED = {"input_tokens": 1000, "cache_creation_input_tokens": 2000, "cache_read_input_tokens": 10_000, "output_tokens": 200}
ONE_CALL = 550  # 1000 x 0.10 + 2000 x 0.125 + 10000 x 0.01 + 200 x 0.50, in millionths of a dollar
words = lambda t, stop="end_turn": ({"type": "text", "text": t}, stop, USED)
call = lambda name, stop="tool_use", **given: ({"type": "tool_use", "id": f"t{secrets.token_hex(4)}", "name": name, "input": given}, stop, USED)


@pytest.fixture(scope="module")
def outside():
    it = StandIn()
    yield it
    it.server.shutdown()


@pytest.fixture
def ready(world, outside, monkeypatch):
    """The server, set up for every way to sign in."""
    apple = ec.generate_private_key(ec.SECP256R1())
    pem = apple.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    for name, value in {"GOOGLE_CLIENT_ID": "goof", "GOOGLE_CLIENT_SECRET": "s", "APPLE_CLIENT_ID": "goof", "APPLE_TEAM_ID": "T",
                        "APPLE_KEY_ID": "K", "APPLE_PRIVATE_KEY": pem.decode().replace("\n", "\\n"),
                        "ANTHROPIC_API_KEY": "sk-test", "RESEND_API_KEY": "r", "EMAIL_FROM": "DayGoof <hi@example.org>"}.items():
        monkeypatch.setenv(name, value)
    for provider in signin.PROVIDERS.values():
        monkeypatch.setattr(provider, "exchange", f"{outside.address}/token")
        monkeypatch.setattr(provider, "keys", jwt.PyJWKClient(f"{outside.address}/keys"))
    monkeypatch.setattr(signin, "MAIL_SERVICE", f"{outside.address}/emails")
    outside.sign_with, outside.apple = outside.key, apple
    outside.forms.clear()
    signin.codes_per_address.buckets.clear()
    return world[0]


def begin(http, way="google"):
    secret = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(secret.encode()).digest()).rstrip(b"=").decode()
    r = http.get(f"/v1/auth/{way}/start", params={"challenge": challenge, "timezone": ZONE}, follow_redirects=False)
    assert r.status_code == 302, r.text
    return secret, {k: v[0] for k, v in parse_qs(urlparse(r.headers["location"]).query).items()}


def claims(asked, way="google", **more):
    now = int(time.time())
    return {"iss": signin.PROVIDERS[way].issuers[0], "aud": "goof", "sub": "1", "nonce": asked["nonce"], "iat": now, "exp": now + 300,
            "email": "sam@gmail.com", "email_verified": True, "name": "Sam"} | more


def return_to(http, asked, way="google", **more):
    """The provider sends the browser back. Gives what the app is opened with."""
    given = {"code": "c", "state": asked["state"], **more}
    address = f"/v1/auth/{way}/callback"
    r = (http.post(address, data=given, follow_redirects=False) if way == "apple"
         else http.get(address, params=given, follow_redirects=False))
    assert r.headers["location"].startswith("daygoof://signed-in?"), r.text
    return {k: v[0] for k, v in parse_qs(urlparse(r.headers["location"]).query).items()}


def sign_in(http, outside, way="google", form=None, **more):
    secret, asked = begin(http, way)
    outside.claims = claims(asked, way, **more)
    back = return_to(http, asked, way, **(form or {}))
    r = http.post("/v1/auth/finish", json={"code": back["code"], "verifier": secret})
    assert r.status_code == 200, r.text
    return {"device": r.json()["key"]}


def account(http, me):
    return http.get("/v1/account", headers=phone(me["device"])).json()


def ask_for_code(http, outside, email):
    outside.mails.clear()
    r = http.post("/v1/auth/email", json={"email": email})
    assert r.status_code == 200, r.text
    return outside.mails[0]["subject"][:6]


def check(http, email, code):
    return http.post("/v1/auth/email/check", json={"email": email, "code": code, "timezone": ZONE})


def sql(question):
    return subprocess.run(["psql", URL, "-qAtc", question], check=True, capture_output=True, text=True).stdout.strip()


def owner(me):
    """Whose key is it? The server never tells, so the database has to."""
    return sql(f"select user_id from api_tokens where token_hash = '{scramble(me['device'])}'")


# ------------------------------------------------------------ signing in
def test_only_ways_that_are_set_up_are_offered(world):
    http = world[0]
    assert http.get("/v1/auth/ways").json() == {"google": False, "apple": False, "email": False}
    r = http.get("/v1/auth/google/start", params={"challenge": "a" * 43, "timezone": ZONE}, follow_redirects=False)
    assert r.status_code == 404
    assert http.post("/v1/auth/email", json={"email": "a@example.org"}).status_code == 429


def test_google_twice_is_the_same_customer(ready, outside):
    first, again = (sign_in(ready, outside, sub="g1", email="g1@gmail.com") for _ in range(2))
    assert first["device"] != again["device"] and owner(first) == owner(again)
    me = account(ready, first)
    assert (me["name"], me["email"], me["timezone"], me["used_today"]) == ("Sam", "g1@gmail.com", ZONE, 0)
    assert outside.forms[-1]["client_secret"] == "s" and outside.forms[-1]["redirect_uri"].endswith("/v1/auth/google/callback")


def test_apple_comes_back_with_a_form_and_a_name(ready, outside):
    me = sign_in(ready, outside, "apple", {"user": json.dumps({"name": {"firstName": "Ana", "lastName": "Roy"}})},
                 sub="a1", email="a1@privaterelay.appleid.com", email_verified="true")
    assert account(ready, me)["name"] == "Ana Roy"
    signed = jwt.decode(outside.forms[-1]["client_secret"], outside.apple.public_key(), algorithms=["ES256"],
                        audience="https://appleid.apple.com")
    assert (signed["iss"], signed["sub"]) == ("T", "goof")
    assert return_to(ready, begin(ready, "apple")[1], "apple", code="c", user="nonsense")["error"]


def test_one_person_has_one_account_whatever_the_way(ready, outside):
    google = sign_in(ready, outside, sub="p1", email="Pat@gmail.com")
    apple = sign_in(ready, outside, "apple", sub="p2", email="pat@gmail.com")
    r = check(ready, "PAT@gmail.com ", ask_for_code(ready, outside, "pat@gmail.com"))
    assert owner(google) == owner(apple) == owner({"device": r.json()["key"]})


@pytest.mark.parametrize("more", [{"email": "boss@company.example"}, {"email": "kim@gmail.com", "email_verified": False}])
def test_an_address_that_google_does_not_run_joins_nothing(ready, outside, more):
    """Or somebody could make a Google account with another person's address and get their plan."""
    victim = check(ready, more["email"], ask_for_code(ready, outside, more["email"])).json()["key"]
    stranger = sign_in(ready, outside, sub=f"evil-{more['email']}", **more)
    assert owner(stranger) != owner({"device": victim}) and account(ready, stranger)["email"] is None


@pytest.mark.parametrize("wrong", [{"aud": "another app"}, {"iss": "https://evil.example"}, {"exp": 1}, {"nonce": "old"}, "signature"])
def test_a_wrong_statement_opens_nothing(ready, outside, wrong):
    _, asked = begin(ready)
    outside.claims = claims(asked, sub="w1", email="w1@gmail.com") | (wrong if wrong != "signature" else {})
    if wrong == "signature":
        outside.sign_with = outside.wrong_key
    assert "code" not in return_to(ready, asked)
    assert sql("select count(*) from users where email = 'w1@gmail.com'") == "0"


def test_a_stolen_code_is_worth_nothing(ready, outside):
    secret, asked = begin(ready)
    outside.claims = claims(asked, sub="s1", email="s1@gmail.com")
    code = return_to(ready, asked)["code"]
    finish = lambda verifier: ready.post("/v1/auth/finish", json={"code": code, "verifier": verifier}).status_code
    assert finish("x" * 60) == 400  # without the phone's secret
    assert finish(secret) == 400    # and one wrong try uses it up
    assert "error" in return_to(ready, asked)  # the same visit can't be repeated
    assert return_to(ready, asked | {"state": "made up"})["error"]
    assert ready.get("/v1/auth/google/callback", params={"error": "access_denied"}, follow_redirects=False
                     ).headers["location"] == "daygoof://signed-in?error=stopped"


def test_an_old_sign_in_has_ended(ready, outside):
    secret, asked = begin(ready)
    outside.claims = claims(asked, sub="o1", email="o1@gmail.com")
    code = return_to(ready, asked)["code"]
    sql("update sign_ins set started_at = now() - interval '11 minutes'")
    assert ready.post("/v1/auth/finish", json={"code": code, "verifier": secret}).status_code == 400


def test_a_code_by_email(ready, outside):
    code = ask_for_code(ready, outside, "ana@example.org")
    wrong = f"{(int(code) + 1) % 1_000_000:06}"
    assert check(ready, "ana@example.org", wrong).status_code == 400
    assert check(ready, "bob@example.org", code).status_code == 400
    key = check(ready, "ana@example.org", code).json()["key"]
    assert account(ready, {"device": key})["name"] == "ana"
    assert check(ready, "ana@example.org", code).status_code == 400  # it works once
    assert code not in sql("select * from email_codes") and code in outside.mails[0]["text"]


def test_codes_can_not_be_guessed(ready, outside):
    code = ask_for_code(ready, outside, "eve@example.org")
    wrong = f"{(int(code) + 1) % 1_000_000:06}"
    assert [check(ready, "eve@example.org", wrong).status_code for _ in range(5)] == [400] * 5
    assert check(ready, "eve@example.org", code).status_code == 400  # five tries are over
    late = ask_for_code(ready, outside, "eve@example.org")
    sql("update email_codes set sent_at = now() - interval '11 minutes'")
    assert check(ready, "eve@example.org", late).status_code == 400
    for _ in range(3):
        ask_for_code(ready, outside, "eve@example.org")
    assert ready.post("/v1/auth/email", json={"email": "eve@example.org"}).status_code == 429


@pytest.mark.parametrize("given", [{"email": "nobody"}, {"email": "a@example.org, b@example.org"}, {"email": "a@b.c\nBcc: x@y.z"}])
def test_only_one_real_address(ready, given):
    assert ready.post("/v1/auth/email", json=given).status_code == 400


# ------------------------------------------------------------ apart, and gone
def test_signing_out_ends_one_phone_at_once(ready, outside):
    one, two = (sign_in(ready, outside, sub="out", email="out@gmail.com") for _ in range(2))
    assert account(ready, one) == account(ready, two)
    assert ready.post("/v1/auth/sign-out", headers=phone(one["device"])).json() == {"signed_out": True}
    assert ready.get("/v1/account", headers=phone(one["device"])).status_code == 401
    assert ready.get("/v1/account", headers=phone(two["device"])).status_code == 200


def fill(me):
    """One line for a customer in every table that belongs to customers."""
    who, day, block, doc, message = owner(me), *(str(uuid.uuid4()) for _ in range(4))
    sql(f"""insert into schedules values ('{day}', '{who}', '{DAY}', 1);
        insert into blocks (id, schedule_id, start_time, end_time, title, category) values ('{block}', '{day}', '09:00', '10:00', 'x', 'other');
        insert into progress_log values (gen_random_uuid(), '{who}', '{block}', 'done', now());
        insert into plan_changes (id, user_id, schedule_id, what, before) values (gen_random_uuid(), '{who}', '{day}', 'x', '[]');
        insert into facts (id, user_id, body) values (gen_random_uuid(), '{who}', 'x');
        insert into commitments (id, user_id, title, weekday, start_time, end_time) values (gen_random_uuid(), '{who}', 'x', 1, '09:00', '10:00');
        insert into calendar_events values (gen_random_uuid(), '{who}', 'x', 'x', '{DAY}', '09:00', '10:00', true);
        insert into documents (id, user_id, kind, body) values ('{doc}', '{who}', 'note', 'x');
        insert into chunks (id, document_id, user_id, position, body) values (gen_random_uuid(), '{doc}', '{who}', 0, 'x');
        insert into messages (id, user_id, role, body) values ('{message}', '{who}', 'me', 'x');
        insert into messages (id, user_id, role, body, reply_to) values (gen_random_uuid(), '{who}', 'assistant', 'x', '{message}');
        insert into traces (message_id, user_id, route, steps, tools, tokens, ms) values ('{message}', '{who}', 'quick', 1, '[]', '{{}}', '{{}}');
        insert into usage values ('{who}', '{DAY}', 1, 1);
        insert into sign_ins (state_hash, provider, challenge, nonce, timezone, user_id) values ('{who}', 'google', '', '', '', '{who}')""")
    return who


def lines_of(who):
    """How many lines each table has about a customer."""
    found = {t.name: int(sql(f"select count(*) from {t.name} where user_id = '{who}'"))
             for t in Base.metadata.sorted_tables if "user_id" in t.c}
    return found | {"blocks": int(sql(f"select count(*) from blocks b join schedules s on s.id = b.schedule_id where s.user_id = '{who}'"))}


def test_leaving_deletes_everything_of_one_customer_only(ready, outside):
    leaver, stayer = (sign_in(ready, outside, sub=n, email=f"{n}@gmail.com") for n in ("leaver", "stayer"))
    gone, here = fill(leaver), fill(stayer)
    before = lines_of(here)
    assert all(before.values()) and all(lines_of(gone).values())  # no table was forgotten in this test
    assert ready.delete("/v1/account", headers=phone(leaver["device"])).json() == {"deleted": True}
    assert not any(lines_of(gone).values()) and sql(f"select count(*) from users where id = '{gone}'") == "0"
    assert lines_of(here) == before
    assert ready.get("/v1/account", headers=phone(leaver["device"])).status_code == 401


def test_customers_never_see_each_other(ready, outside):
    ana, bob = (sign_in(ready, outside, sub=n, email=f"{n}@gmail.com") for n in ("ana-x", "bob-x"))
    fill(ana)
    old = str(uuid.uuid4())
    sql(f"""insert into schedules values ('{old}', '{owner(ana)}', current_date - 3, 1);
        insert into blocks (id, schedule_id, start_time, end_time, title, category) values (gen_random_uuid(), '{old}', '09:00', '10:00', 'x', 'other')""")
    nothing = new_user()
    for path in (f"/v1/sync?from={DAY}", "/v1/history?days=366", "/v1/chat", "/v1/memory"):
        hers, his, empty = (ready.get(path, headers=phone(me["device"])).json() for me in (ana, bob, nothing))
        assert hers != his == empty, path
    fact = sql(f"select id from facts where user_id = '{owner(ana)}'")
    assert ready.delete(f"/v1/memory/{fact}", headers=phone(bob["device"])).status_code == 404
    block = sql(f"select b.id from blocks b join schedules s on s.id = b.schedule_id where s.user_id = '{owner(ana)}' and s.day = '{DAY}'")
    ready.post("/v1/progress", headers=phone(bob["device"]), json=[
        {"id": str(uuid.uuid4()), "block_id": block, "action": "skip", "at": "2030-01-15T10:00:00+05:30"}])
    assert sql(f"select string_agg(action, ',') from progress_log where block_id = '{block}'") == "done"


def test_a_customer_with_the_owners_name_does_not_get_the_owners_keys(ready, outside, monkeypatch):
    customer = sign_in(ready, outside, sub="me", email="me@gmail.com", name="Me")
    keys = {kind: secrets.token_urlsafe(32) for kind in ("device", "agent")}
    subprocess.run([sys.executable, "-m", "scripts.first_start"], check=True, cwd=Path(__file__).parents[1], env=os.environ | {
        "OWNER_NAME": "Me", "OWNER_TIMEZONE": ZONE, "DEVICE_KEY": keys["device"], "AGENT_KEY": keys["agent"]})
    assert owner(keys) != owner(customer) and account(ready, customer)["name"] == "Me"


# ------------------------------------------------------------ the paid API
@pytest.fixture
def api(world, outside, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("MONTHLY_DOLLARS", "1000")
    monkeypatch.setattr(claude, "client", lambda: anthropic.AsyncAnthropic(base_url=outside.address, max_retries=0))
    outside.asked.clear()
    outside.turns.clear()
    return outside


def test_the_loop_runs_tools_and_counts_every_call(world, api):
    http, me = world[0], new_user()
    api.turns += [call("add_tasks", date=DAY, tasks=[LEET]), call("add_tasks", date=DAY, tasks=[LEET]), words("LeetCode is at 9:00.")]
    events = say(http, me, "add leetcode on the 15th at nine")
    assert events[-1] == {"type": "done", "text": "LeetCode is at 9:00.", "needs_yes": False, "changed": True}
    assert {"type": "working", "tool": "add_tasks"} in events and list(blocks(http, me)) == ["LeetCode"]
    first, second, third = api.asked
    assert first["model"] == "claude-haiku-5-5" and [t["name"] for t in first["tools"]] == sorted(t["name"] for t in first["tools"])
    assert first["system"] == third["system"] and first["tools"] == third["tools"] and first["system"][0]["cache_control"]
    assert third["messages"][:3] == second["messages"]  # the talk only grows, or the cache would miss
    good, bad = second["messages"][-1]["content"][0], third["messages"][-1]["content"][0]
    assert good["is_error"] is False and bad["is_error"] is True and "overlap" in bad["content"]
    assert sql(f"select messages, micros from usage where user_id = '{owner(me)}'") == f"1|{3 * ONE_CALL}"
    assert account(http, me)["used_today"] == 1


@pytest.mark.parametrize("turn", [529, 400, words("half", "max_tokens"), words("", "refusal"),
                                  call("add_tasks", "max_tokens", date=DAY, tasks=[LEET])])
def test_a_broken_answer_changes_nothing(world, api, turn):
    me = new_user()
    api.turns.append(turn)
    reply = say(world[0], me, "add leetcode at nine")[-1]
    assert reply["text"].startswith("I can't think right now.") and not blocks(world[0], me)
    assert sql(f"select coalesce(sum(micros), 0) from usage where user_id = '{owner(me)}'") == ("0" if isinstance(turn, int) else str(ONE_CALL))


def test_a_day_has_a_limit(world, api, monkeypatch):
    http, me = world[0], new_user()
    monkeypatch.setenv("DAILY_DOLLARS_EACH", str(ONE_CALL * 1.5 / 1_000_000))
    api.turns += [call("get_schedule"), call("get_schedule"), words("never asked")]
    assert "no room left" in say(http, me, "what about today, and tomorrow?")[-1]["text"]  # it ends in the middle
    assert len(api.asked) == 2
    assert say(http, me, "one more thing")[-1]["text"].startswith("You've used up today's thinking.")
    assert len(api.asked) == 2 and account(http, me)["used_today"] == 100
    assert say(http, me, "what's next?")[-1]["text"] == "Nothing more is planned for today."  # needs no AI
    api.turns[:] = [words("Hello.")]
    assert say(http, new_user(), "hi there")[-1]["text"] == "Hello."  # others go on


def test_a_month_has_a_limit_for_all_together(world, api, monkeypatch):
    monkeypatch.setenv("MONTHLY_DOLLARS", "0")
    assert "until next month" in say(world[0], new_user(), "hi there")[-1]["text"] and not api.asked


def test_my_own_subscription_never_works_for_customers(ready, outside, monkeypatch):
    """Anthropic's rules: my subscription is for me alone. Without a paid key, customers sign in and bring their own Claude."""
    customer = sign_in(ready, outside, sub="late", email="late@gmail.com")
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    monkeypatch.setattr(gateway, "ask_runner", lambda job: pytest.fail("the runner was asked"))
    assert all(ready.get("/v1/auth/ways").json().values())
    assert say(ready, customer, "hi there")[-1]["text"].startswith("I need my free brain on your phone")
    assert account(ready, customer)["thinks"] is False and account(ready, new_user())["thinks"] is True
    assert say(ready, customer, "what's next?")[-1]["text"] == "Nothing more is planned for today."  # needs no AI


def test_a_customer_connects_their_own_claude(ready, outside, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    sam, ana = (sign_in(ready, outside, sub=s, email=f"{s}@gmail.com") for s in ("own1", "own2"))
    opens = lambda key: rpc(ready, key, "tools/list").status_code == 200
    new_key = lambda: ready.post("/v1/claude-key", headers=phone(sam["device"])).json()
    assert account(ready, sam)["claude"] is None
    made = new_key()
    assert made["address"].endswith("/mcp") and account(ready, sam)["claude"] == {"last_used": None}

    assert "added" in tool(ready, made["key"], "add_tasks", date=DAY, tasks=[LEET])
    day = lambda who: ready.get("/v1/sync", params={"from": DAY}, headers=phone(who["device"])).json()["days"]
    assert [b["title"] for b in day(sam)[0]["blocks"]] == ["LeetCode"] and not day(ana)
    assert account(ready, sam)["claude"]["last_used"]
    assert ready.get("/v1/account", headers=phone(made["key"])).status_code == 401  # it opens only /mcp

    again = new_key()
    assert not opens(made["key"]) and opens(again["key"])  # the old one stopped at once
    assert ready.delete("/v1/claude-key", headers=phone(sam["device"])).json() == {"disconnected": True}
    assert not opens(again["key"]) and account(ready, sam)["claude"] is None
    assert ready.post("/v1/claude-key").status_code == 401


def test_prices_match_the_models():
    assert set(usage.PRICES) - {gemini.MODEL} == set(claude.MODELS.values())
