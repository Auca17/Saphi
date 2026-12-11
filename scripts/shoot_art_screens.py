"""Screenshot the art surfaces touched by the soil-line fix at 375 px,
light + dark: landing hero, /arte/ gallery, plant sheet (catalogo).

    SAPHI_SESSION_STAFF=<key> uv run python scripts/shoot_art_screens.py

Chrome runs headless with a dedicated temp --user-data-dir and is killed
via its own Popen object â€” never by image name.
"""

import base64
import itertools
import json
import os
import subprocess
import tempfile
import time
import urllib.request

import websocket

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = int(os.environ.get("SAPHI_CDP_PORT", "9337"))
BASE = os.environ.get("SAPHI_BASE", "http://127.0.0.1:8025")
STAFF = os.environ.get("SAPHI_SESSION_STAFF")
OUT = "docs/screenshots"

PAGES = [
    ("landing", "/", None),
    ("art-gallery", "/arte/", "staff"),
    ("plant-sheet-lechuga", "/catalogo/lechuga/", None),
    ("plant-sheet-agapanto", "/catalogo/agapanto/", None),
    ("plant-sheet-zapallito", "/catalogo/zapallito/", None),
]

_msg = itertools.count(1)
_ws = None


def send(method, params=None):
    mid = next(_msg)
    _ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
    while True:
        m = json.loads(_ws.recv())
        if m.get("id") == mid:
            if "error" in m:
                raise RuntimeError(f"{method}: {m['error']}")
            return m.get("result", {})


def evaluate(expr):
    r = send("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
    return r.get("result", {}).get("value")


def shot(name):
    data = send("Page.captureScreenshot", {"format": "png"})["data"]
    path = os.path.join(OUT, name)
    with open(path, "wb") as f:
        f.write(base64.b64decode(data))
    print("saved", path)


def nav(url):
    send("Page.navigate", {"url": url})
    time.sleep(1.5)


def set_staff_session():
    send(
        "Network.setCookie",
        {
            "name": "sessionid",
            "value": STAFF,
            "domain": "127.0.0.1",
            "path": "/",
            "httpOnly": True,
        },
    )


def main():
    global _ws
    os.makedirs(OUT, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="saphi-chrome-")
    proc = subprocess.Popen(  # noqa: S603 — dev tool launching a fixed Chrome path
        [
            CHROME,
            "--headless=new",
            f"--remote-debugging-port={PORT}",
            f"--user-data-dir={tmp}",
            "--window-size=375,760",
            "--hide-scrollbars",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print("chrome pid", proc.pid)
    try:
        page = None
        for _ in range(50):
            try:
                targets = json.loads(
                    urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json", timeout=1).read()
                )
                page = next(t for t in targets if t["type"] == "page")
                break
            except Exception:
                time.sleep(0.3)
        if not page:
            raise RuntimeError("no page target")
        _ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=15)
        send("Page.enable")
        send("Network.enable")
        send("Runtime.enable")
        send(
            "Emulation.setDeviceMetricsOverride",
            {"width": 375, "height": 760, "deviceScaleFactor": 2, "mobile": True},
        )
        if STAFF:
            set_staff_session()
        nav(f"{BASE}/")  # establish origin for localStorage theme
        evaluate("localStorage.setItem('saphi-mode', 'day')")
        for name, path, auth in PAGES:
            if auth == "staff" and not STAFF:
                print("skip", name, "(no staff session)")
                continue
            for theme, mode in (("light", "day"), ("dark", "night")):
                evaluate(f"localStorage.setItem('saphi-mode', '{mode}')")
                nav(f"{BASE}{path}")
                shot(f"{name}-{theme}-375.png")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
