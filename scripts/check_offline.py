"""Offline QA: verifies the service worker contract with headless Chrome.

Drives Chrome through the DevTools protocol (same harness pattern as
scripts/measure_viewport.py): real page loads while online so the SW
installs and caches them, then ``Network.emulateNetworkConditions`` cuts
the signal and the same pages must render from cache while an unvisited
page shows the friendly /offline/ fallback.

Checks:
- /inicio/ renders from cache offline and the offline banner shows.
- A previously visited sandbox renders from cache offline.
- A never-visited page shows the "Estás sin conexión" fallback.

Usage (dev server must be running, default port 8013):

    uv run --with websocket-client python scripts/check_offline.py
    uv run --with websocket-client python scripts/check_offline.py --shots docs/screenshots

Chrome runs with a dedicated temp --user-data-dir and is terminated by PID
(never by image name).
"""

import argparse
import base64
import json
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import websocket

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
QA_EMAIL = "qa-offline@saphi.test"
WIDTH, HEIGHT = 375, 1000


class Cdp:
    """Minimal DevTools-protocol client over one websocket (flattened sessions)."""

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


def manage(*args):
    out = subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, "manage.py", *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return out.stdout.strip()


def wait_for(cdp, session, expr, timeout=15.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if cdp.eval(expr, session):
            return True
        time.sleep(0.2)
    return False


class Page:
    """One emulated 375 px tab, optionally carrying a session cookie."""

    def __init__(self, cdp, session_key=None):
        self.cdp = cdp
        self.target = cdp.call("Target.createTarget", {"url": "about:blank"})["targetId"]
        self.session = cdp.call(
            "Target.attachToTarget", {"targetId": self.target, "flatten": True}
        )["sessionId"]
        cdp.call(
            "Emulation.setDeviceMetricsOverride",
            {"width": WIDTH, "height": HEIGHT, "deviceScaleFactor": 1, "mobile": True},
            self.session,
        )
        cdp.call("Page.enable", session=self.session)
        cdp.call("Network.enable", session=self.session)
        if session_key:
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
                self.session,
            )

    def goto(self, url, ready=None):
        self.cdp.call("Page.navigate", {"url": url}, self.session)
        wait_for(self.cdp, self.session, 'document.readyState === "complete"')
        if ready and not wait_for(self.cdp, self.session, ready):
            raise RuntimeError(f"{url}: ready selector never appeared ({ready})")
        time.sleep(0.3)

    def eval(self, expr):
        return self.cdp.eval(expr, self.session)

    def _emulate(self, on, session):
        self.cdp.call(
            "Network.emulateNetworkConditions",
            {
                "offline": on,
                "latency": 0,
                "downloadThroughput": -1,
                "uploadThroughput": -1,
            },
            session,
        )

    def offline(self, on=True):
        """Cut the signal for real. Page-level emulation only reaches the
        page's own requests; the service worker's fetch() uses its own
        network context, so its target must be emulated too — otherwise the
        SW still reaches the server and nothing is really "offline"."""
        self._emulate(on, self.session)
        targets = self.cdp.call("Target.getTargets")["targetInfos"]
        for t in targets:
            if t["type"] == "service_worker" and t["url"].endswith("/sw.js"):
                sws = self.cdp.call(
                    "Target.attachToTarget", {"targetId": t["targetId"], "flatten": True}
                )["sessionId"]
                self.cdp.call("Network.enable", session=sws)
                self._emulate(on, sws)

    def shot(self, path):
        png = self.cdp.call("Page.captureScreenshot", {"format": "png"}, self.session)["data"]
        Path(path).write_bytes(base64.b64decode(png))
        print(f"  shot -> {path}")

    def close(self):
        self.cdp.call("Target.closeTarget", {"targetId": self.target})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=8013)
    ap.add_argument("--shots", metavar="DIR", help="also save 375px light/dark PNGs here")
    ap.add_argument("--email", default=QA_EMAIL)
    args = ap.parse_args()

    base = f"http://127.0.0.1:{args.port}"
    urllib.request.urlopen(f"{base}/healthz", timeout=5)  # noqa: S310 - fixed local dev URL
    shots = Path(args.shots) if args.shots else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)

    seed = json.loads(manage("dev_qa_seed", "--email", args.email))
    session_key = manage("dev_login_cookie", "--email", args.email)
    sandbox_url = f"{base}/espacios/{seed['garden_pk']}/"

    results = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        proc, browser_ws = launch_chrome(tmpdir)
        try:
            cdp = Cdp(browser_ws)
            page = Page(cdp, session_key)

            # ---- online: install the SW, let it cache real pages ----
            page.goto(f"{base}/inicio/")
            ok = wait_for(cdp, page.session, "!!navigator.serviceWorker.controller")
            results.append(("service worker controls the page", ok))
            # First /inicio/ load raced the SW install and was never cached;
            # re-navigate now that the SW controls the page so it is.
            page.goto(f"{base}/inicio/", ready="!!document.querySelector('.greet')")
            page.goto(sandbox_url, ready='!!document.querySelector("#stage svg")')

            # ---- signal drops ----
            page.offline(True)

            page.goto(f"{base}/inicio/")
            results.append(
                (
                    "/inicio/ renders from cache while offline",
                    page.eval("!!document.querySelector('.greet')"),
                )
            )
            results.append(
                (
                    "offline banner is visible",
                    page.eval("!document.getElementById('offline-banner').hidden"),
                )
            )
            if shots:
                # theme defaults to local time; pin it so the shot is deterministic
                page.eval("localStorage.setItem('saphi-mode','day')")
                page.goto(f"{base}/inicio/", ready="!!document.querySelector('.greet')")
                page.shot(shots / "offline-banner-light-375.png")
                page.eval("localStorage.setItem('saphi-mode','night')")
                page.goto(f"{base}/inicio/")
                page.shot(shots / "offline-banner-dark-375.png")

            page.goto(sandbox_url, ready='!!document.querySelector("#stage svg")')
            results.append(("sandbox renders from cache while offline", True))

            page.goto(f"{base}/perfil/")  # never visited while online
            results.append(
                (
                    "unvisited page shows the offline fallback",
                    page.eval('document.title.startsWith("Sin conexión")'),
                )
            )
            if shots:
                page.shot(shots / "offline-fallback-dark-375.png")
                page.eval("localStorage.setItem('saphi-mode','day')")
                page.goto(f"{base}/perfil/")
                page.shot(shots / "offline-fallback-light-375.png")

            # ---- signal back: landing with the compact country selector ----
            if shots:
                page.offline(False)
                page.close()
                pub = Page(cdp)
                for mode, theme in (("day", "light"), ("night", "dark")):
                    pub.goto(f"{base}/")
                    pub.eval(f"localStorage.setItem('saphi-mode','{mode}')")
                    pub.goto(f"{base}/")
                    pub.shot(shots / f"dial-select-{theme}-375.png")
                pub.close()
        finally:
            try:
                cdp.call("Browser.close")
            except Exception:  # noqa: S110 - terminate() is the fallback
                pass
            proc.terminate()
            proc.wait(timeout=10)

    print("\noffline QA")
    failed = False
    for name, ok in results:
        failed |= not ok
        print(f"  {'OK  ' if ok else 'FAIL'} {name}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
