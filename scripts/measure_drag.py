"""P4 client-side measurement: sandbox drag frame time at N placements.

Launches headless Chrome (dedicated temp --user-data-dir, terminated by
PID), emulates a 375 px phone at 4x CPU throttling, drags one plant across
the space and reports requestAnimationFrame frame gaps collected inside
the page — the number that maps to "fps while dragging".

Also times the drop redraw: `drawSpace` re-renders the whole SVG once per
drop, so the frames right after pointer-up show its cost.

Usage (dev server must be running):

    uv run --with websocket-client python scripts/measure_drag.py --port 8014
    uv run --with websocket-client python scripts/measure_drag.py --placements 200 --drags 3
"""

import argparse
import json
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import websocket

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import os  # noqa: E402

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402

django.setup()

from measure_queries import manage, seed_big_space  # noqa: E402

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
QA_EMAIL = "qa-perf@saphi.test"

# Collect absolute rAF timestamps; the Python side brackets the drag with
# performance.now() probes so only in-drag frames count.
ARM_JS = """(() => {
  window.__raf = [];
  (function tick(t) { window.__raf.push(t); requestAnimationFrame(tick); })(performance.now());
  return true;
})()"""

READY_JS = '!!document.querySelector("#stage svg .pl")'


class Cdp:
    """Minimal DevTools-protocol client (flattened sessions)."""

    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=30)
        self.next_id = 0

    def call(self, method, params=None, session=None):
        self.next_id += 1
        msg = {"id": self.next_id, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        self.ws.send(json.dumps(msg))
        while True:
            data = json.loads(self.ws.recv())
            if data.get("id") == self.next_id:
                if "error" in data:
                    raise RuntimeError(f"{method}: {data['error']}")
                return data.get("result", {})

    def eval(self, expr, session):
        return self.call(
            "Runtime.evaluate",
            {"expression": expr, "awaitPromise": True, "returnByValue": True},
            session,
        )["result"].get("value")


def launch_chrome(tmpdir):
    proc = subprocess.Popen(  # noqa: S603 - fixed local Chrome binary, fixed flags
        [
            CHROME,
            "--headless",
            "--remote-debugging-port=0",
            f"--user-data-dir={tmpdir}",
            "--no-first-run",
            "--hide-scrollbars",
            "about:blank",
        ],
        stderr=subprocess.PIPE,
        text=True,
    )
    for line in proc.stderr:
        if "DevTools listening on" in line:
            print(f"chrome pid {proc.pid}")
            return proc, line.split("DevTools listening on", 1)[1].strip()
    raise RuntimeError("Chrome did not print a DevTools websocket URL")


def wait_for(cdp, session, expr, timeout=10.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if cdp.eval(expr, session):
            return True
        time.sleep(0.15)
    return False


def mouse(cdp, session, kind, x, y, button="none", clicks=0):
    cdp.call(
        "Input.dispatchMouseEvent",
        {"type": kind, "x": x, "y": y, "button": button, "clickCount": clicks},
        session,
    )


def frames_between(cdp, session, t0, t1):
    ts = cdp.eval("window.__raf", session) or []
    in_window = [t for t in ts if t0 <= t <= t1]
    return [b - a for a, b in zip(in_window, in_window[1:], strict=False)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=8014)
    ap.add_argument("--placements", type=int, default=200)
    ap.add_argument("--drags", type=int, default=3, help="measured drags")
    ap.add_argument("--steps", type=int, default=40, help="pointermove steps per drag")
    ap.add_argument("--cpu", type=int, default=4, help="CPU throttling rate")
    args = ap.parse_args()

    base = f"http://127.0.0.1:{args.port}"
    urllib.request.urlopen(f"{base}/healthz", timeout=5)  # noqa: S310 - fixed local dev URL

    manage("dev_qa_seed", "--email", QA_EMAIL)
    session_key = manage("dev_login_cookie", "--email", QA_EMAIL)
    from django.contrib.auth import get_user_model

    user = get_user_model().objects.get(email=QA_EMAIL)
    big = seed_big_space(user, args.placements)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        proc, browser_ws = launch_chrome(tmpdir)
        try:
            cdp = Cdp(browser_ws)
            target = cdp.call("Target.createTarget", {"url": "about:blank"})["targetId"]
            session = cdp.call("Target.attachToTarget", {"targetId": target, "flatten": True})[
                "sessionId"
            ]
            cdp.call(
                "Emulation.setDeviceMetricsOverride",
                {"width": 375, "height": 812, "deviceScaleFactor": 1, "mobile": True},
                session,
            )
            cdp.call("Page.enable", session=session)
            cdp.call("Network.enable", session=session)
            cdp.call(
                "Network.setCookie",
                {
                    "name": "sessionid",
                    "value": session_key,
                    "domain": "127.0.0.1",
                    "path": "/",
                    "httpOnly": True,
                    "sameSite": "Lax",
                },
                session,
            )
            cdp.call("Emulation.setCPUThrottlingRate", {"rate": args.cpu}, session)
            cdp.call(
                "Page.navigate",
                {"url": f"{base}/espacios/{big.pk}/"},
                session,
            )
            if not wait_for(cdp, session, READY_JS):
                raise RuntimeError("sandbox plants never rendered")
            # Dismiss the first-run coach overlay — it sits above the stage.
            if cdp.eval('!!document.querySelector(".coach")', session):
                cdp.eval(
                    "document.querySelector('.coach [data-act=coach-done]').click()",
                    session,
                )
                wait_for(cdp, session, '!document.querySelector(".coach")')
            time.sleep(0.5)
            cdp.eval(ARM_JS, session)

            # Plant center -> drag target: move right and down ~150 px.
            cx, cy = cdp.eval(
                """(() => { const r = document.querySelector('#stage svg .pl')
                     .getBoundingClientRect();
                     return [r.left + r.width / 2, r.top + r.height / 2]; })()""",
                session,
            )
            all_gaps, drop_gaps = [], []
            for d in range(args.drags):
                dx = 60 if d % 2 == 0 else -60
                mouse(cdp, session, "mousePressed", cx, cy, "left", 1)
                time.sleep(0.05)
                t0 = cdp.eval("performance.now()", session)
                for i in range(1, args.steps + 1):
                    k = i / args.steps
                    mouse(cdp, session, "mouseMoved", cx + dx * k, cy + 80 * k)
                    time.sleep(0.03)
                t1 = cdp.eval("performance.now()", session)
                gaps = frames_between(cdp, session, t0, t1)
                all_gaps += gaps
                mouse(cdp, session, "mouseReleased", cx + dx, cy + 80, "left", 1)
                # Frames right after the drop include the settle animation
                # and the full drawSpace re-render.
                time.sleep(0.8)
                t2 = cdp.eval("performance.now()", session)
                drop_gaps += frames_between(cdp, session, t1, t2)
                if gaps:
                    med = statistics.median(gaps)
                    print(f"drag {d + 1}: {len(gaps)} frames, median {med:.1f} ms")
                else:
                    print(f"drag {d + 1}: no frames")
                time.sleep(0.5)

            def report(name, gaps):
                if not gaps:
                    print(f"{name}: no frames recorded")
                    return
                med = statistics.median(gaps)
                p95 = sorted(gaps)[int(len(gaps) * 0.95)]
                fps = 1000 / med
                print(
                    f"{name}: n={len(gaps)} median={med:.1f} ms ({fps:.0f} fps) "
                    f"p95={p95:.1f} ms worst={max(gaps):.1f} ms"
                )

            report("drag move", all_gaps)
            report("drop redraw", drop_gaps)
        finally:
            try:
                cdp.call("Browser.close")
            except Exception:  # noqa: S110 - terminate() is the fallback
                pass
            proc.terminate()
            proc.wait(timeout=10)


if __name__ == "__main__":
    main()
