"""Screenshot pass for the PWA/email milestone.

Drives headless Chrome over CDP on a throwaway profile
(--remote-debugging-port=0; Chrome picks the port and writes it to
DevToolsActivePort inside the temp --user-data-dir). Chrome is killed by
PID at the end — never by image name.

Captures:

- static/icons/screenshot-{narrow,wide}.png — the manifest screenshots.
- docs/screenshots/email-*-{375,desktop}-{light,dark}.png — the three
  transactional emails rendered with their CID leaf inlined.
- docs/screenshots/install-card-{light,dark}-375.png — the install
  prompt forced open via the ?install-demo preview hook.
- docs/screenshots/pwa-icons-{light,dark}.png — the icon set on paper.

Usage (dev server on SAPHI_BASE, default :8023):

    uv run --with websocket-client python scripts/shoot_pwa.py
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
from pathlib import Path

import websocket

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.template.loader import render_to_string  # noqa: E402

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = os.environ.get("SAPHI_BASE", "http://127.0.0.1:8023")
ICONS = ROOT / "static" / "icons"
SHOTS = ROOT / "docs" / "screenshots"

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


def shot(path, clip=None):
    params = {"format": "png"}
    if clip:
        params["clip"] = clip
        params["captureBeyondViewport"] = True
    data = send("Page.captureScreenshot", params)["data"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(base64.b64decode(data))
    print("saved", path)


def nav(url, wait=1.4):
    send("Page.navigate", {"url": url})
    time.sleep(wait)


def viewport(width, height=720, dsf=1, mobile=True):
    send(
        "Emulation.setDeviceMetricsOverride",
        {"width": width, "height": height, "deviceScaleFactor": dsf, "mobile": mobile},
    )


def scheme(mode):
    send(
        "Emulation.setEmulatedMedia",
        {"features": [{"name": "prefers-color-scheme", "value": mode}]},
    )


def launch_chrome():
    profile = tempfile.mkdtemp(prefix="saphi-pwa-chrome-")
    chrome = subprocess.Popen(  # noqa: S603 — dev tool launching a fixed Chrome path
        [
            CHROME,
            "--headless=new",
            "--remote-debugging-port=0",
            f"--user-data-dir={profile}",
            "--window-size=375,720",
            "--hide-scrollbars",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print("chrome pid", chrome.pid)
    port_file = Path(profile) / "DevToolsActivePort"
    for _ in range(50):
        if port_file.exists():
            break
        time.sleep(0.2)
    port = int(port_file.read_text().splitlines()[0])
    targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json"))
    page = next(t for t in targets if t["type"] == "page")
    ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=30)
    return chrome, ws


def email_html(template, context):
    """Render an email template with its CID leaf inlined as a data URI —
    the produced HTML is what a mail client sees."""
    html = render_to_string(f"email/{template}.html", context)
    leaf = base64.b64encode((ICONS / "email-leaf.png").read_bytes()).decode()
    return html.replace("cid:saphi-leaf", f"data:image/png;base64,{leaf}")


def icon_sheet(mode):
    """A small board showing the icon set — the PR's home-screen-icons shot."""

    def uri(name):
        return "data:image/png;base64," + base64.b64encode((ICONS / name).read_bytes()).decode()

    bg, ink = ("#0B1310", "#E6EEE8") if mode == "dark" else ("#F8FAF6", "#1B2620")
    tiles = [
        ("icon-192.png", "Launcher 192", bg),
        ("icon-512.png", "Launcher 512", bg),
        ("icon-maskable-512.png", "Maskable", bg),
        # alpha-only art: a tinted tile stands in for the launcher surface
        ("icon-monochrome-512.png", "Monochrome", "#3D7A4E"),
        ("apple-touch-icon-180.png", "Apple touch", bg),
        ("splash-1170x2532-" + mode + ".png", "Launch image", bg),
    ]
    cells = "".join(
        f'<figure style="margin:0;text-align:center;">'
        f'<img src="{uri(name)}" style="width:120px;height:120px;object-fit:contain;'
        f'border:1px solid #2A3B3240;border-radius:16px;background:{tile_bg};">'
        f'<figcaption style="font:12px Figtree,sans-serif;color:{ink};margin-top:6px;">'
        f"{label}</figcaption></figure>"
        for name, label, tile_bg in tiles
    )
    return (
        f'<!doctype html><html><body style="margin:0;background:{bg};display:grid;'
        f"grid-template-columns:repeat(3,1fr);gap:18px;padding:24px;"
        f'grid-auto-rows:150px;">{cells}</body></html>'
    )


def main():
    global _ws
    chrome, _ws = launch_chrome()
    try:
        send("Page.enable")
        send("Network.enable")
        send("Network.setCacheDisabled", {"cacheDisabled": True})

        # --- manifest screenshots (the richer install UI) ---
        viewport(375, 812, dsf=2)
        nav(BASE + "/")
        shot(ICONS / "screenshot-narrow.png")
        viewport(1280, 720, mobile=False)
        nav(BASE + "/")
        shot(ICONS / "screenshot-wide.png")

        # --- transactional emails, 375 + desktop, light + dark ---
        tmp = Path(tempfile.mkdtemp(prefix="saphi-mail-"))
        contexts = {"login_code": {"code": "428136"}, "welcome": {}, "account_deleted": {}}
        for name, ctx in contexts.items():
            path = tmp / f"{name}.html"
            path.write_text(email_html(name, ctx), encoding="utf-8")
            for mode in ("light", "dark"):
                scheme(mode)
                for label, width in (("375", 375), ("desktop", 600)):
                    viewport(width, 800, mobile=(width < 600))
                    nav(path.as_uri())
                    shot(SHOTS / f"email-{name}-{label}-{mode}.png")

        # --- install card (preview hook bypasses the space gate) ---
        viewport(375, 720)
        for mode in ("light", "dark"):
            nav(f"{BASE}/?install-demo&theme={mode}")
            if not evaluate("!document.getElementById('install-prompt').hidden"):
                sys.exit("install prompt did not open under ?install-demo")
            shot(SHOTS / f"install-card-{mode}-375.png")

        # --- icon contact sheet ---
        viewport(460, 330, mobile=False)
        for mode in ("light", "dark"):
            page = tmp / f"icons-{mode}.html"
            page.write_text(icon_sheet(mode), encoding="utf-8")
            nav(page.as_uri())
            shot(SHOTS / f"pwa-icons-{mode}.png")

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
