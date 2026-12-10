"""Screenshot pass for the art/motion polish: drives headless Chrome via
CDP on a dedicated profile (killed by PID at the end — never by name).

Usage (dev server on SAPHI_BASE, default :8007):

    SAPHI_SESSION=<user session key> \
    SAPHI_SESSION_STAFF=<staff session key> \
    SAPHI_SPACE=<space id> \
    uv run python scripts/shoot_screens.py

Captures at 375 px, light + dark, into docs/screenshots/:
  - art-gallery-pares-{light,dark}.png ("Pares parecidos" section)
  - catalog-{light,dark}-375.png (catalog list with art thumbs)
  - sandbox-drop-{light,dark}.png (~0.3 s after a synthetic drop, so the
    settle squash + soil puff are mid-flight)
"""

import base64
import itertools
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

import websocket

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = int(os.environ.get("SAPHI_CDP_PORT", "9337"))
BASE = os.environ.get("SAPHI_BASE", "http://127.0.0.1:8007")
SPACE = os.environ.get("SAPHI_SPACE", "1")
SESSION = os.environ.get("SAPHI_SESSION")
STAFF = os.environ.get("SAPHI_SESSION_STAFF")
OUT = "docs/screenshots"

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


def shot(name, clip=None):
    params = {"format": "png"}
    if clip:
        params["clip"] = clip
        params["captureBeyondViewport"] = True
    data = send("Page.captureScreenshot", params)["data"]
    path = os.path.join(OUT, name)
    with open(path, "wb") as f:
        f.write(base64.b64decode(data))
    print("saved", path)


def nav(url):
    send("Page.navigate", {"url": url})
    time.sleep(1.4)


def set_session(key):
    send(
        "Network.setCookie",
        {
            "name": "sessionid",
            "value": key,
            "domain": "127.0.0.1",
            "path": "/",
            "httpOnly": True,
            "sameSite": "Lax",
        },
    )


def viewport(width=375):
    send(
        "Emulation.setDeviceMetricsOverride",
        {"width": width, "height": 720, "deviceScaleFactor": 1, "mobile": True},
    )


def mouse(kind, x, y):
    send(
        "Input.dispatchMouseEvent",
        {
            "type": kind,
            "x": x,
            "y": y,
            "button": "left",
            "clickCount": 1,
            "pointerType": "mouse",
        },
    )


def main():
    global _ws
    if not (SESSION and STAFF):
        sys.exit("need SAPHI_SESSION (user) and SAPHI_SESSION_STAFF (staff)")
    os.makedirs(OUT, exist_ok=True)
    profile = tempfile.mkdtemp(prefix="saphi-chrome-")
    chrome = subprocess.Popen(  # noqa: S603 — dev tool launching a fixed Chrome path
        [
            CHROME,
            "--headless=new",
            f"--remote-debugging-port={PORT}",
            f"--user-data-dir={profile}",
            "--window-size=375,720",
            "--hide-scrollbars",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print("chrome pid", chrome.pid)
    try:
        time.sleep(2.5)
        targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json"))
        page = next(t for t in targets if t["type"] == "page")
        _ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=30)
        send("Page.enable")
        send("Network.enable")
        send("Network.setCacheDisabled", {"cacheDisabled": True})
        viewport(375)

        # --- Pares parecidos (staff-only gallery) ---
        set_session(STAFF)
        for mode in ("light", "dark"):
            nav(f"{BASE}/arte/")
            # the staff gallery themes via data-mode + localStorage, not ?theme=
            dom = "day" if mode == "light" else "night"
            evaluate(f"document.documentElement.dataset.mode='{dom}'")
            time.sleep(0.3)
            rect = evaluate(
                "(function(){var h=[...document.querySelectorAll('h2')]"
                ".find(e=>e.textContent.includes('Pares'));"
                "if(!h)return null;var top=h.getBoundingClientRect().top"
                "+window.scrollY-8;return {y:top,"
                "h:document.documentElement.scrollHeight-top}})()"
            )
            if not rect:
                sys.exit("Pares parecidos section not found")
            shot(
                f"art-gallery-pares-{mode}.png",
                {"x": 0, "y": rect["y"], "width": 375, "height": min(rect["h"], 1600), "scale": 1},
            )

        # --- catalog list (user session) ---
        set_session(SESSION)
        for mode in ("light", "dark"):
            nav(f"{BASE}/catalogo/?theme={mode}")
            if not evaluate("document.querySelector('.cat-art svg') != null"):
                sys.exit("catalog art thumbs missing")
            shot(f"catalog-{mode}-375.png")

        # --- sandbox right after a drop ---
        for mode in ("light", "dark"):
            nav(f"{BASE}/espacios/{SPACE}/?theme={mode}")
            if not evaluate("document.querySelector('#stage svg .pl') != null"):
                sys.exit("sandbox plants missing")
            box = evaluate(
                "(function(){const g=document.querySelector('#stage svg .pl');"
                "const r=g.getBoundingClientRect();"
                "return {x:r.x+r.width/2,y:r.y+r.height/2}})()"
            )
            mouse("mousePressed", box["x"], box["y"])
            for i in range(1, 6):
                mouse("mouseMoved", box["x"] + i * 10, box["y"])
                time.sleep(0.03)
            mouse("mouseReleased", box["x"] + 50, box["y"])
            time.sleep(0.32)  # settle squash done, soil puff mid-flight
            shot(f"sandbox-drop-{mode}.png")
            time.sleep(1.2)  # let the PATCH land before the next pass

        print("all screenshots done")
    finally:
        try:
            if _ws:
                send("Browser.close")
        except Exception:  # noqa: S110 — terminate() below is the fallback
            pass
        chrome.terminate()
        try:
            chrome.wait(timeout=5)
        except subprocess.TimeoutExpired:
            chrome.kill()


if __name__ == "__main__":
    main()
