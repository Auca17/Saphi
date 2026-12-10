"""Headless-Chrome check for the sandbox (M3-C S7): drives Chrome via CDP.

Usage (dev server on :8005, a session cookie in SAPHI_SESSION;
optionally SAPHI_SESSION_EMPTY for a user without spaces):

    uv pip install websocket-client   # dev-only, not a project dep
    uv run python scripts/check_sandbox.py

Checks, at a 375px viewport:
  - scrollWidth == innerWidth (no horizontal overflow) on /jardin/, sandbox,
    and the roots view
  - a synthetic drag moves a plant (PATCH round-trip persists new x/y)
  - screenshots: sandbox top view + roots view + plant sheet (light/dark)
    and Jardín empty state -> docs/screenshots/
"""

import base64
import itertools
import json
import os
import subprocess
import sys
import time
import urllib.request

import websocket

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = 9333
BASE = "http://127.0.0.1:8005"
SESSION = os.environ["SAPHI_SESSION"]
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


def shot(name):
    data = send("Page.captureScreenshot", {"format": "png"})["data"]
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


def check(cond, label):
    print(("PASS" if cond else "FAIL"), label)
    if not cond:
        sys.exit(1)


def main():
    global _ws
    os.makedirs(OUT, exist_ok=True)
    subprocess.Popen(  # noqa: S603 — dev tool launching a fixed Chrome path
        [
            CHROME,
            "--headless=new",
            f"--remote-debugging-port={PORT}",
            "--user-data-dir=/tmp/saphi-chrome",
            "--window-size=375,720",
            "--hide-scrollbars",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(2.5)
    targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json"))
    page = next(t for t in targets if t["type"] == "page")
    _ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=30)
    send("Page.enable")
    send("Network.enable")
    send("Network.setCacheDisabled", {"cacheDisabled": True})
    send(
        "Emulation.setDeviceMetricsOverride",
        {"width": 375, "height": 720, "deviceScaleFactor": 1, "mobile": True},
    )
    set_session(SESSION)

    # pot one plant so the roots cross-section shows a maceta
    nav(f"{BASE}/espacios/1/")
    evaluate(
        "(function(){var s=JSON.parse(document.getElementById('saphi-state').textContent);"
        "var p=s.plants.find(p=>p.pid==='menta');"
        "return fetch('/api/espacios/1/plantas/'+p.uid+'/',{method:'PATCH',"
        "headers:{'Content-Type':'application/json','X-CSRFToken':document.querySelector('meta[name=csrf]').content},"
        "body:JSON.stringify({pot:30})}).then(r=>r.status)})()"
    )

    for mode, suffix in (("light", "?theme=light"), ("dark", "?theme=dark")):
        nav(f"{BASE}/espacios/1/{suffix}")
        check(
            evaluate("document.querySelector('#stage svg') != null"),
            f"sandbox svg renders [{mode}]",
        )
        check(
            evaluate("document.documentElement.scrollWidth <= window.innerWidth"),
            f"no horizontal overflow on sandbox [{mode}]",
        )
        evaluate(  # close the map key if it auto-opened
            "var p=document.querySelector('#legend-pop');"
            "if(p&&p.classList.contains('open'))document.querySelector('#legend-btn').click()"
        )
        shot(f"sandbox-top-{mode}.png")

        # roots view
        evaluate("document.querySelector('[data-act=roots]').click()")
        time.sleep(0.9)
        check(
            evaluate("document.querySelector('.roots svg') != null"),
            f"roots svg renders [{mode}]",
        )
        check(
            evaluate("document.documentElement.scrollWidth <= window.innerWidth"),
            f"no horizontal overflow on roots [{mode}]",
        )
        shot(f"roots-{mode}.png")
        evaluate("document.querySelector('[data-act=roots]').click()")
        time.sleep(0.5)

        # plant sheet with growth strip
        pl = "document.querySelector('.pl')"
        evaluate(pl + ".dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}))")
        evaluate(pl + ".dispatchEvent(new PointerEvent('pointerup',{bubbles:true}))")
        time.sleep(0.8)
        check(
            evaluate("document.querySelector('#sheet.open .strip svg') != null"),
            f"growth strip in plant sheet [{mode}]",
        )
        shot(f"plant-sheet-{mode}.png")
        evaluate("document.querySelector('#sheet [data-act=close]').click()")
        time.sleep(0.4)

    # synthetic drag on the first plant: pointerdown center, +60px right, up
    box = evaluate(
        "(function(){const g=document.querySelector('.pl');const r=g.getBoundingClientRect();"
        "return {x:r.x+r.width/2,y:r.y+r.height/2,uid:g.dataset.uid}})()"
    )
    before = evaluate(
        f"(function(){{const s=JSON.parse(document.getElementById('saphi-state').textContent);"
        f"return s.plants.find(p=>p.uid=={box['uid']}).x}})()"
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

    mouse("mousePressed", box["x"], box["y"])
    for i in range(1, 6):
        mouse("mouseMoved", box["x"] + i * 12, box["y"])
        time.sleep(0.03)
    mouse("mouseReleased", box["x"] + 60, box["y"])
    time.sleep(1.4)
    dragged = evaluate(
        "fetch('/api/espacios/1/').then(r=>r.json())"
        f".then(s=>s.plants.find(p=>p.uid=={box['uid']}).x)"
    )
    check(
        dragged is not None and dragged != before,
        f"drag moved plant {box['uid']} x: {before} -> {dragged}",
    )

    nav(f"{BASE}/jardin/?theme=light")
    check(
        evaluate("document.documentElement.scrollWidth <= window.innerWidth"),
        "no horizontal overflow on jardin",
    )
    shot("jardin-light.png")
    nav(f"{BASE}/jardin/?theme=dark")
    shot("jardin-dark.png")

    # Jardín empty state: second user without spaces
    empty = os.environ.get("SAPHI_SESSION_EMPTY")
    if empty:
        set_session(empty)
        nav(f"{BASE}/jardin/?theme=light")
        check(
            evaluate("document.documentElement.scrollWidth <= window.innerWidth"),
            "no horizontal overflow on jardin empty",
        )
        shot("jardin-empty-light.png")
        nav(f"{BASE}/jardin/?theme=dark")
        shot("jardin-empty-dark.png")

    print("all checks done")


if __name__ == "__main__":
    main()
