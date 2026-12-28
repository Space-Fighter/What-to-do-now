"""Export every docs/architecture/*.excalidraw to a .png and a -dark.png beside it.

Usage: python docs/architecture/tools/render.py [name ...]

Uses headless Edge or Chrome and the official Excalidraw exporter (downloaded from
the npm registry the first time).
"""
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
TYPES = {".html": "text/html", ".js": "text/javascript", ".woff2": "font/woff2"}
BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


VENDOR = os.path.join(tempfile.gettempdir(), "daypilot-excalidraw")
PACKAGES = {"react": "react/-/react-18.3.1.tgz", "react-dom": "react-dom/-/react-dom-18.3.1.tgz",
            "excalidraw": "@excalidraw/excalidraw/-/excalidraw-0.17.6.tgz"}


def fetch_libraries():
    for name, path in PACKAGES.items():
        if not os.path.isdir(os.path.join(VENDOR, name)):
            file, _ = urllib.request.urlretrieve("https://registry.npmjs.org/" + path)
            with tarfile.open(file) as tar:
                tar.extractall(os.path.join(VENDOR, name), filter="data")


def find_browser():
    for p in BROWSERS:
        if os.path.exists(p):
            return p
    for name in ("msedge", "google-chrome", "chromium", "chrome"):
        if shutil.which(name):
            return shutil.which(name)
    sys.exit("No Edge or Chrome found.")


def main():
    names = sys.argv[1:] or sorted(f[:-11] for f in os.listdir(DOCS) if f.endswith(".excalidraw"))
    fetch_libraries()
    done, failed = threading.Event(), []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            name = self.path.split("?")[0].lstrip("/")
            path = os.path.join(HERE if name == "export.html" else DOCS, os.path.basename(name))
            if name.startswith("vendor/") and ".." not in name:
                _, package, rest = name.split("/", 2)
                path = os.path.join(VENDOR, package, "package", rest)
            if not os.path.isfile(path):
                return self.send_error(404)
            with open(path, "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", TYPES.get(os.path.splitext(name)[1], "application/json"))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            kind, _, name = self.path.lstrip("/").partition("/")
            if kind == "save" and name.removesuffix("-dark") in names:
                with open(os.path.join(DOCS, name + ".png"), "wb") as f:
                    f.write(body)
                print("ok  ", name + ".png")
            elif kind == "error":
                failed.append(name)
                print("FAIL", name, body.decode())
            self.send_response(204)
            self.end_headers()
            if kind == "done":
                done.set()

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    profile = tempfile.mkdtemp(prefix="excal-")
    browser = subprocess.Popen(
        [find_browser(), "--headless=new", "--disable-gpu", "--no-sandbox", f"--user-data-dir={profile}",
         "--remote-debugging-port=0",
         f"http://127.0.0.1:{srv.server_address[1]}/export.html?boards={','.join(names)}"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finished = done.wait(100)
    browser.terminate()
    browser.wait()
    shutil.rmtree(profile, ignore_errors=True)
    if not finished or failed:
        sys.exit("Export did not finish." if not finished else f"Failed: {failed}")


if __name__ == "__main__":
    main()
