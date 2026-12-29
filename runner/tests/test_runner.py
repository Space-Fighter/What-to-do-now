"""The runner, with a small script in place of Claude Code."""
import json
import os
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parents[1]))
os.environ["RUNNER_KEY"] = "secret"
import app  # noqa: E402

http = TestClient(app.app)
JOB = {"model": "haiku", "system": "s", "prompt": "my words", "key": "turn_1", "max_steps": 3, "seconds": 5}


@pytest.fixture
def fake(tmp_path, monkeypatch):
    def write(code):
        script = tmp_path / "claude"
        script.write_text(f"#!{sys.executable}\nimport json, os, sys, time\nsay = lambda d: print(json.dumps(d, separators=(',', ':')), flush=True)\n{code}")
        script.chmod(0o755)
        monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")
    return write


def run(**changes):
    r = http.post("/run", json=JOB | changes, headers={"Authorization": "Bearer secret"})
    return [json.loads(line) for line in r.text.splitlines()]


def test_needs_the_key():
    assert http.post("/run", json=JOB).status_code == 401
    assert http.post("/run", json=JOB, headers={"Authorization": "Bearer é".encode()}).status_code == 401


def test_passes_on_only_what_is_needed_and_hides_keys(fake):
    fake("""
say({'type': 'system', 'tools': []})
say({'type': 'stream_event', 'event': {'type': 'message_start'}})
say({'type': 'result', 'heard': sys.stdin.read(), 'words': sys.argv[1:], 'turn': os.environ['DAYPILOT_TURN'], 'own': os.environ.get('RUNNER_KEY')})
time.sleep(30)""")
    began = time.monotonic()
    first, last = run()
    assert time.monotonic() - began < 5  # it doesn't wait for the program to end by itself
    assert first["type"] == "stream_event" and last["heard"] == "my words"
    assert (last["turn"], last["own"]) == ("turn_1", None)
    assert "turn_1" not in " ".join(last["words"])
    assert last["words"][last["words"].index("--tools") + 1] == ""


def test_stops_a_slow_or_silent_one(fake):
    fake("time.sleep(30)")
    assert run(seconds=0.3) == [{"type": "runner_error", "why": "too slow"}]
    fake("pass")
    assert run() == [{"type": "runner_error", "why": "Claude Code stopped without an answer"}]
