"""Screenshot pass for M5 (Perfil): drives headless Chrome via CDP on a
dedicated profile (killed by PID at the end — never by name).

Usage (dev server on SAPHI_BASE, default :8009):

    SAPHI_SESSION=<user session key> uv run --with websocket-client \
        python scripts/shoot_screens_m5.py

Captures full-page shots at 375 px, light + dark, into docs/screenshots/:
  - m5-perfil-{light,dark}-375.png
  - m5-logros-{light,dark}-375.png
  - m5-borrar-{light,dark}-375.png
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
PORT = int(os.environ.get("SAPHI_CDP_PORT", "0")) or None
BASE = os.environ.get("SAPHI_BASE", "http://127.0.0.1:8009")
SESSION = os.environ.get("SAPHI_SESSION")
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


def shot(name):
    data = send(
        "Page.captureScreenshot",
        {
            "format": "png",
            "clip": {
                "x": 0,
                "y": 0,
                "width": 375,
                "height": send(
                    "Runtime.evaluate",
                    {"expression": "document.documentElement.scrollHeight", "returnByValue": True},
                )["result"]["value"],
                "scale": 1,
            },
            "captureBeyondViewport": True,
        },
    )["data"]
    path = os.path.join(OUT, name)
    with open(path, "wb") as f:
        f.write(base64.b64decode(data))
    print("saved", path)


def nav(url):
    send("Page.navigate", {"url": url})
    time.sleep(1.6)


def main():
    global _ws
    if not SESSION:
        sys.exit("need SAPHI_SESSION (a logged-in user's session key)")
    os.makedirs(OUT, exist_ok=True)
    profile = tempfile.mkdtemp(prefix="saphi-chrome-")
    args = [
        CHROME,
        "--headless=new",
        f"--user-data-dir={profile}",
        "--window-size=375,720",
        "--hide-scrollbars",
        "about:blank",
    ]
    if PORT is None:
        args.insert(1, "--remote-debugging-port=0")
    else:
        args.insert(1, f"--remote-debugging-port={PORT}")
    chrome = subprocess.Popen(  # noqa: S603 — dev tool launching a fixed Chrome path
        args,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE if PORT is None else subprocess.DEVNULL,
    )
    print("chrome pid", chrome.pid)
    try:
        if PORT is None:
            # DevToolsActivePort file carries the ephemeral port.
            port_file = os.path.join(profile, "DevToolsActivePort")
            for _ in range(50):
                if os.path.exists(port_file):
                    break
                time.sleep(0.2)
            port = int(open(port_file).readline().strip())  # noqa: SIM115
        else:
            time.sleep(2.5)
            port = PORT
        targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json"))
        page = next(t for t in targets if t["type"] == "page")
        _ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=30)
        send("Page.enable")
        send("Network.enable")
        send("Network.setCacheDisabled", {"cacheDisabled": True})
        send(
            "Emulation.setDeviceMetricsOverride",
            {"width": 375, "height": 720, "deviceScaleFactor": 1, "mobile": True},
        )
        send(
            "Network.setCookie",
            {
                "name": "sessionid",
                "value": SESSION,
                "domain": "127.0.0.1",
                "path": "/",
                "httpOnly": True,
                "sameSite": "Lax",
            },
        )

        for page_name, url in (
            ("perfil", "/perfil/"),
            ("logros", "/perfil/logros/"),
            ("borrar", "/perfil/borrar/"),
        ):
            for mode in ("light", "dark"):
                nav(f"{BASE}{url}?theme={mode}")
                shot(f"m5-{page_name}-{mode}-375.png")
    finally:
        chrome.kill()


if __name__ == "__main__":
    main()
