"""Headless-Chrome check for the sandbox (M3-C S7): drives Chrome via CDP.

Usage (dev server on :8005, a session cookie in SAPHI_SESSION;
optionally SAPHI_SESSION_EMPTY for a user without spaces):

    uv pip install websocket-client   # dev-only, not a project dep
    uv run python scripts/check_sandbox.py

Checks, at 320/375/414px viewports:
  - scrollWidth == innerWidth (no horizontal overflow) on the sandbox top
    view and the roots cross-section, both themes
  - a synthetic drag moves a plant (PATCH round-trip persists new x/y)
  - screenshots: top view + roots view + plant sheet at 375 (light/dark),
    roots view at 414 (light), and Jardín -> docs/screenshots/

Chrome runs with a dedicated --user-data-dir in a temp folder and is
killed by PID when the script ends (never by image name).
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
PORT = int(os.environ.get("SAPHI_CDP_PORT", "9335"))
BASE = "http://127.0.0.1:8005"
SPACE = os.environ.get("SAPHI_SPACE", "1")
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


def viewport(width):
    send(
        "Emulation.setDeviceMetricsOverride",
        {"width": width, "height": 720, "deviceScaleFactor": 1, "mobile": True},
    )


def overflow_ok():
    return evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def main():
    global _ws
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
        set_session(SESSION)

        # pot one plant so the roots cross-section shows a maceta
        nav(f"{BASE}/espacios/{SPACE}/")
        evaluate(
            "(function(){var s=JSON.parse(document.getElementById('saphi-state').textContent);"
            "var p=s.plants.find(p=>p.pid==='menta');"
            "return fetch('/api/espacios/'+s.space.id+'/plantas/'+p.uid+'/',{method:'PATCH',"
            "headers:{'Content-Type':'application/json','X-CSRFToken':document.querySelector('meta[name=csrf]').content},"
            "body:JSON.stringify({pot:30})}).then(r=>r.status)})()"
        )

        # overflow sweep at the three phone widths, both views
        for width in (320, 375, 414):
            viewport(width)
            nav(f"{BASE}/espacios/{SPACE}/?theme=light")
            check(overflow_ok(), f"no horizontal overflow on sandbox [{width}px]")
            evaluate("document.querySelector('[data-act=roots]').click()")
            time.sleep(0.9)
            check(
                evaluate("document.querySelector('.roots svg') != null"),
                f"roots svg renders [{width}px]",
            )
            check(overflow_ok(), f"no horizontal overflow on roots [{width}px]")
            evaluate("document.querySelector('[data-act=roots]').click()")
            time.sleep(0.4)

        # screenshots at 375 both themes, plus a 414 light pass
        viewport(375)
        for mode, suffix in (("light", "?theme=light"), ("dark", "?theme=dark")):
            nav(f"{BASE}/espacios/{SPACE}/{suffix}")
            check(
                evaluate("document.querySelector('#stage svg') != null"),
                f"sandbox svg renders [{mode}]",
            )
            evaluate(  # close the map key if it auto-opened
                "var p=document.querySelector('#legend-pop');"
                "if(p&&p.classList.contains('open'))document.querySelector('#legend-btn').click()"
            )
            shot(f"sandbox-top-{mode}.png")

            evaluate("document.querySelector('[data-act=roots]').click()")
            time.sleep(1.0)
            check(
                evaluate("document.querySelector('.roots svg') != null"),
                f"roots svg renders [{mode}]",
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
                evaluate("document.querySelector('#sheet.open .stages svg') != null"),
                f"stage buttons in plant sheet [{mode}]",
            )
            shot(f"plant-sheet-{mode}.png")
            evaluate("document.querySelector('#sheet [data-act=close]').click()")
            time.sleep(0.4)

        viewport(414)
        nav(f"{BASE}/espacios/{SPACE}/?theme=light")
        evaluate("document.querySelector('[data-act=roots]').click()")
        time.sleep(1.0)
        shot("roots-414-light.png")

        # synthetic drag on the first plant: pointerdown center, +60px right, up
        # (fresh nav + settle: a queued resize redraw must not swap the svg
        # between the coords read and the synthetic press)
        viewport(375)
        nav(f"{BASE}/espacios/{SPACE}/?theme=light")
        time.sleep(0.6)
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
            f"fetch('/api/espacios/{SPACE}/').then(r=>r.json())"
            f".then(s=>({{x:(s.plants.find(p=>p.uid=={box['uid']})||{{}}).x,"
            f"n:s.plants.length,uids:s.plants.map(p=>p.uid)}}))"
            ".catch(e=>String(e))"
        )
        check(
            isinstance(dragged, dict) and dragged.get("x") is not None and dragged["x"] != before,
            f"drag moved plant {box['uid']} x: {before} -> {dragged}",
        )

        nav(f"{BASE}/jardin/?theme=light")
        check(overflow_ok(), "no horizontal overflow on jardin")
        shot("jardin-light.png")
        nav(f"{BASE}/jardin/?theme=dark")
        shot("jardin-dark.png")

        # Jardín empty state: second user without spaces
        empty = os.environ.get("SAPHI_SESSION_EMPTY")
        if empty:
            set_session(empty)
            nav(f"{BASE}/jardin/?theme=light")
            check(overflow_ok(), "no horizontal overflow on jardin empty")
            shot("jardin-empty-light.png")
            nav(f"{BASE}/jardin/?theme=dark")
            shot("jardin-empty-dark.png")

        print("all checks done")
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
