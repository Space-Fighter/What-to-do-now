"""Starts the server and the runner next to each other, for Render's free plan.

They stay two programs with two users, as on Oracle: the server knows the database, the runner
knows my Claude key, and neither can read the other one's settings. If one stops, all stops,
and Render starts the container again.
"""
import os
import secrets
import signal
import subprocess
import sys
import time
import urllib.request

PORT = os.environ.get("PORT", "10000")
RUNNER_PORT = "9000"
PING_EVERY = 10 * 60  # Render stops a free server after 15 minutes without a visitor
CLAUDE = "CLAUDE_CODE_OAUTH_TOKEN"

shared = {"PATH": os.environ["PATH"], "RUNNER_KEY": secrets.token_hex(24), "PYTHONUNBUFFERED": "1",
          # Small stacks and few memory pools: 512 MB must be enough for everything.
          "MALLOC_ARENA_MAX": "2"}
server_env = {k: v for k, v in os.environ.items() if k != CLAUDE} | shared | {
    "HOME": "/tmp", "RUNNER_URL": f"http://127.0.0.1:{RUNNER_PORT}"}
runner_env = shared | {"HOME": "/home/runner", "AT_ONCE": "1", "DISABLE_AUTOUPDATER": "1",
                       "MCP_URL": f"http://127.0.0.1:{PORT}/mcp", CLAUDE: os.environ.get(CLAUDE, "")}
# So that Claude Code can go through a proxy or trust another certificate, if the host needs that.
runner_env |= {k: v for k, v in os.environ.items() if k in ("SSL_CERT_FILE", "NODE_EXTRA_CA_CERTS", "ANTHROPIC_BASE_URL")}


def as_server(*command):
    return {"args": command, "cwd": "/server", "env": server_env, "user": 1001, "group": 1001, "extra_groups": []}


def prepare():
    """Brings the tables up to date and makes my keys. A sleeping database can need a second try."""
    for command in (["alembic", "upgrade", "head"], ["python", "-m", "scripts.first_start"]):
        for attempt in range(5):
            if subprocess.run(**as_server(*command)).returncode == 0:
                break
            print(f"start: {command[0]} failed, try {attempt + 1} of 5", flush=True)
            time.sleep(3)
        else:
            sys.exit("start: the database isn't ready. Is DATABASE_URL right?")


def ping():
    """A visit through the public address counts as a visitor, so the server doesn't fall asleep."""
    address = os.environ.get("RENDER_EXTERNAL_URL")
    if not address or os.environ.get("STAY_AWAKE", "yes") != "yes":
        return
    # Render sits behind Cloudflare, and that refuses Python's own name.
    visit = urllib.request.Request(f"{address}/health", headers={"User-Agent": "daygoof-ping"})
    try:
        urllib.request.urlopen(visit, timeout=30).close()
    except OSError as e:
        print(f"start: ping failed: {e}", flush=True)


def main():
    prepare()
    uvicorn = ["uvicorn", "--no-access-log", "--port"]
    programs = [
        subprocess.Popen(**as_server(*uvicorn, PORT, "--host", "0.0.0.0", "--proxy-headers",
                                     "--forwarded-allow-ips", "*", "src.main:app")),
    ]
    if not os.environ.get("ANTHROPIC_API_KEY"):
        # Only for me, with my own subscription. With a paid key the server asks Claude itself.
        # Only this container reaches the runner.
        programs.append(subprocess.Popen([*uvicorn, RUNNER_PORT, "--host", "127.0.0.1", "app:app"], cwd="/runner",
                                         env=runner_env, user=1000, group=1000, extra_groups=[]))

    def stop(*_):
        for program in programs:
            program.terminate()

    signal.signal(signal.SIGTERM, stop)
    last_ping = time.monotonic()
    while all(program.poll() is None for program in programs):
        time.sleep(1)
        if time.monotonic() - last_ping >= PING_EVERY:
            last_ping = time.monotonic()
            ping()
    stop()
    codes = [program.wait(timeout=20) for program in programs]
    print("start: stopped", codes, flush=True)
    sys.exit(max(codes, key=abs))


if __name__ == "__main__":
    main()
