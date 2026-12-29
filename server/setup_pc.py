"""Sets up the DayPilot server on my own PC: Windows, Mac or Linux.

    python setup_pc.py "Sam" Asia/Kolkata

Needs Docker Desktop and Tailscale, both running. Safe to run again: it keeps my data and my keys.
"""
import getpass
import json
import os
import secrets
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV = HERE / ".env"
PORT = 8000
# Where Tailscale is when the terminal doesn't know the command.
TAILSCALE = [r"C:\Program Files\Tailscale\tailscale.exe", "/Applications/Tailscale.app/Contents/MacOS/Tailscale"]


def run(*command, **options):
    return subprocess.run(command, cwd=HERE, **options)


def ask(*command):
    """Runs a command quietly and returns what it says, or None if it fails."""
    reply = run(*command, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return reply.stdout.strip() if reply.returncode == 0 else None


def must(*command):
    if run(*command).returncode != 0:
        sys.exit(f"\nThis step failed: {' '.join(command)}\nCopy the lines above and show them to Claude.")


def ask_for_claude_key():
    print("\nThe assistant needs a key from my Claude plan. In a second, wide terminal, run:  claude setup-token")
    print("Paste the key here. It stays invisible. Or press Enter to do it later: then only the chat doesn't work.")
    key = "".join(getpass.getpass("Key: ").split())
    if key and not key.startswith("sk-ant-oat"):
        sys.exit("That isn't a key from 'claude setup-token'. Those start with sk-ant-oat. Nothing was changed.")
    return key


def write_settings():
    """Creates .env with random passwords. Later it only fills in a missing Claude key."""
    if ENV.exists():
        settings = ENV.read_text(encoding="utf-8")
        if "compose.pc.yaml" not in settings:
            sys.exit("server/.env already exists, but it isn't for this PC. Rename it, then run me again.")
        empty = "CLAUDE_CODE_OAUTH_TOKEN=\n"
        if empty in settings and (key := ask_for_claude_key()):
            ENV.write_text(settings.replace(empty, f"CLAUDE_CODE_OAUTH_TOKEN={key}\n"), encoding="utf-8")
        return
    key = ask_for_claude_key()
    # Opened this way, so that other users of this PC can't read it (on Mac and Linux).
    with open(os.open(ENV, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as file:
        file.write("COMPOSE_PATH_SEPARATOR=;\n"
                   "COMPOSE_FILE=compose.yaml;compose.pc.yaml\n"
                   f"DB_PASSWORD={secrets.token_hex(24)}\n"
                   f"RUNNER_KEY={secrets.token_hex(24)}\n"
                   f"CLAUDE_CODE_OAUTH_TOKEN={key}\n"
                   "DATABASE_URL=\nDOMAIN=\n")


def check_claude():
    """Asks Claude for one word, so a wrong key shows now and not in the app."""
    if "CLAUDE_CODE_OAUTH_TOKEN=\n" in ENV.read_text(encoding="utf-8"):
        return "The chat doesn't work yet: run me again when you have the Claude key."
    print("\nAsking Claude for one word, to check the key.")
    if ask("docker", "compose", "exec", "-T", "runner", "claude", "--print", "--tools", "", "Say: ok") is None:
        return ("The chat doesn't work yet: Claude didn't accept the key. Delete it after CLAUDE_CODE_OAUTH_TOKEN= "
                "in server/.env, and run me again.")
    return "The chat works: Claude answered."


def wait_until_ready():
    for _ in range(60):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/ready", timeout=3) as reply:
                if reply.status == 200:
                    return
        except OSError:
            pass
        time.sleep(1)
    sys.exit("\nThe server doesn't answer. Run 'docker compose logs server' and show it to Claude.")


def make_keys(name, timezone):
    """Makes my two keys, but only the first time."""
    users = ask("docker", "compose", "exec", "-T", "db", "psql", "-U", "daypilot", "-tAc", "select count(*) from users")
    if users is None:
        sys.exit("\nThe database doesn't answer. Run 'docker compose logs db' and show it to Claude.")
    if users != "0":
        print("\nMy keys already exist. If I lost the device key, this makes a new one:"
              f'  docker compose exec server python -m scripts.replace_key "{name}" device')
        return
    print("\nThese keys are shown only once. Keep them secret, also in screenshots.")
    must("docker", "compose", "exec", "-T", "server", "python", "-m", "scripts.create_tokens", name, timezone)


def open_for_phone():
    """Gives this PC an https address that only my own devices reach."""
    tailscale = shutil.which("tailscale") or next((path for path in TAILSCALE if Path(path).exists()), None)
    status = json.loads((tailscale and ask(tailscale, "status", "--json")) or "{}")
    if status.get("BackendState") != "Running":
        sys.exit("\nThe server runs, but my phone can't reach it yet."
                 "\nInstall Tailscale (tailscale.com/download), sign in, and run me again.")
    print("\nIf a link appears now, open it and allow HTTPS.")
    must(tailscale, "serve", "--bg", str(PORT))
    return "https://" + status["Self"]["DNSName"].rstrip(".")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    if not shutil.which("docker") or ask("docker", "info") is None:
        sys.exit("Docker isn't running. Install Docker Desktop, open it, wait until it says it is running, and run me again.")
    write_settings()
    print("\nBuilding and starting. The first time takes several minutes.")
    must("docker", "compose", "up", "-d", "--build")
    must("docker", "compose", "exec", "-T", "server", "alembic", "upgrade", "head")
    wait_until_ready()
    make_keys(sys.argv[1], sys.argv[2])
    chat = check_claude()
    address = open_for_phone()
    print(f"\nDone. {chat}\nIn the app, open Settings, then Server, and enter:"
          f"\n  Server address: {address}\n  Device key: the one shown when it was made")


if __name__ == "__main__":
    main()
