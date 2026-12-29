"""Sets up the DayGoof server on my own PC: Windows, Mac or Linux.

    python setup_pc.py "Sam" Asia/Kolkata               my phone reaches it through Tailscale
    python setup_pc.py "Sam" Asia/Kolkata daygoof.com   it gets my own domain, through Cloudflare

Needs Docker Desktop, running, and either Tailscale or a domain at Cloudflare.
Safe to run again: it keeps my data and my keys.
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
FILES = "compose.yaml;compose.pc.yaml"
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


def ask_for_tunnel_key(domain):
    print(f"""
{domain} needs a tunnel from Cloudflare to this PC. In dash.cloudflare.com:
  1. Networking, Tunnels, Create a tunnel. Name it daygoof.
  2. Choose Docker. In the command that it shows, copy only the long text after --token.
  3. In the tunnel, add a published application: hostname {domain}, service http://server:8000""")
    key = "".join(getpass.getpass("Paste the long text here. It stays invisible: ").split())
    if not key.startswith("eyJ"):
        sys.exit("That isn't a tunnel key. It is the long text that starts with eyJ. Nothing was changed.")
    return key


def set_value(settings, name, value):
    """Changes one line of the settings, or adds it."""
    lines = [line for line in settings.splitlines() if not line.startswith(f"{name}=")]
    return "\n".join([*lines, f"{name}={value}"]) + "\n"


def use_domain(domain):
    """Writes down the domain and the tunnel's key. Without a domain, the tunnel is off."""
    settings = ENV.read_text(encoding="utf-8")
    if domain and f"DOMAIN={domain}\n" not in settings:
        settings = set_value(set_value(settings, "TUNNEL_TOKEN", ask_for_tunnel_key(domain)), "DOMAIN", domain)
    files = f"{FILES};compose.domain.yaml" if domain else FILES
    ENV.write_text(set_value(settings, "COMPOSE_FILE", files), encoding="utf-8")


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
                   f"COMPOSE_FILE={FILES}\n"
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


def make_keys(name, timezone, address):
    """Makes my two keys, but only the first time, and shows the code that connects the phone."""
    users = ask("docker", "compose", "exec", "-T", "db", "psql", "-U", "daygoof", "-tAc", "select count(*) from users")
    if users is None:
        sys.exit("\nThe database doesn't answer. Run 'docker compose logs db' and show it to Claude.")
    if users != "0":
        print(f"\nMy keys already exist. To connect a phone, open {address} on this PC and paste the device key."
              "\nIf I lost it, this makes a new one:"
              f'  docker compose exec server python -m scripts.replace_key "{name}" device {address}')
        return
    print("\nThese keys are shown only once. Keep them secret, also in screenshots.")
    must("docker", "compose", "exec", "-T", "server", "python", "-m", "scripts.create_tokens", name, timezone, address)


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


def check_domain(domain):
    """Asks the server through the internet, the way my phone will."""
    address = f"https://{domain}"
    print(f"\nChecking {address}")
    # Cloudflare refuses Python's own name.
    question = urllib.request.Request(f"{address}/ready", headers={"User-Agent": "daygoof-setup"})
    for _ in range(30):
        try:
            with urllib.request.urlopen(question, timeout=5) as reply:
                if reply.status == 200:
                    return address
        except OSError:
            pass
        time.sleep(2)
    sys.exit(f"\nThe server runs, but {address} doesn't reach it yet. In Cloudflare, look at the tunnel:"
             f"\n  - Is it healthy? If not, run 'docker compose logs tunnel'. A wrong key shows there."
             f"\n  - Does it have the published application {domain} with the service http://server:8000 ?"
             "\nA new domain can take a few minutes. Then run me again.")


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    name, timezone = sys.argv[1:3]
    domain = sys.argv[3].lower().removeprefix("https://").strip("/") if len(sys.argv) == 4 else ""
    if not shutil.which("docker") or ask("docker", "info") is None:
        sys.exit("Docker isn't running. Install Docker Desktop, open it, wait until it says it is running, and run me again.")
    write_settings()
    use_domain(domain)
    print("\nBuilding and starting. The first time takes several minutes.")
    must("docker", "compose", "up", "-d", "--build", "--remove-orphans")
    must("docker", "compose", "exec", "-T", "server", "alembic", "upgrade", "head")
    wait_until_ready()
    chat = check_claude()
    address = check_domain(domain) if domain else open_for_phone()
    make_keys(name, timezone, address)
    print(f"\nDone. {chat}\nMy server's address: {address}")


if __name__ == "__main__":
    main()
