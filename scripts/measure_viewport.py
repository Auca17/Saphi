"""Measure horizontal overflow on public pages with headless Chrome (CDP).

Drives headless Chrome through the DevTools protocol (no browser login needed):
for each public page and each viewport width it navigates, evaluates
``document.documentElement.scrollWidth`` vs ``window.innerWidth``, and lists
elements whose box pokes out of the viewport. It can also capture PNG
screenshots (``--shots``) used for the PR description.

Usage (dev server must be running, default port 8002):

    uv run --with websocket-client python scripts/measure_viewport.py
    uv run --with websocket-client python scripts/measure_viewport.py --shots
    uv run --with websocket-client python scripts/measure_viewport.py --widths 320 375

Exits non-zero when any page overflows horizontally.
"""

import argparse
import base64
import json
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

import websocket

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
# (name, path, shot_name) — shot_name defaults to "{name}-{theme}-375.png".
PAGES = [
    ("m1-landing", "/", "m1-landing-375-{theme}.png"),
    ("privacy", "/privacidad/", "privacy-375-{theme}.png"),
    ("catalog", "/catalogo/", "catalog-{theme}-375.png"),
    ("plant-tomate", "/catalogo/tomate/", "plant-tomate-{theme}-375.png"),
    ("glossary", "/glosario/", "glossary-{theme}-375.png"),
    ("term-zonda", "/glosario/zonda/", "term-zonda-{theme}-375.png"),
    ("m3-entrar", "/entrar/", "m3-entrar-{theme}-375.png"),
]

MEASURE_JS = """(() => {
  const de = document.documentElement;
  const w = de.clientWidth;
  const bad = [];
  for (const el of document.querySelectorAll('body *')) {
    const r = el.getBoundingClientRect();
    if (r.width === 0) continue;
    if (r.right > w + 1 || r.left < -1) {
      const cls = typeof el.className === 'string'
        ? '.' + el.className.trim().split(/\\s+/).join('.')
        : '';
      const box = ' [' + Math.round(r.left) + '..' + Math.round(r.right) + ']';
      bad.push(el.tagName.toLowerCase() + cls + box);
    }
  }
  return JSON.stringify({inner: window.innerWidth, scroll: de.scrollWidth, client: w, bad});
})()"""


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
            return proc, line.split("DevTools listening on", 1)[1].strip()
    raise RuntimeError("Chrome did not print a DevTools websocket URL")


def run(base, widths, shots_dir=None):
    results = []
    with tempfile.TemporaryDirectory() as tmpdir:
        proc, browser_ws = launch_chrome(tmpdir)
        try:
            cdp = Cdp(browser_ws)
            height = 1000
            for name, path, shot_name in PAGES:
                for theme in ("light", "dark") if shots_dir else ("light",):
                    url = f"{base}{path}?theme={theme}"
                    for width in widths:
                        target = cdp.call("Target.createTarget", {"url": "about:blank"})["targetId"]
                        session = cdp.call(
                            "Target.attachToTarget",
                            {"targetId": target, "flatten": True},
                        )["sessionId"]
                        cdp.call(
                            "Emulation.setDeviceMetricsOverride",
                            {
                                "width": width,
                                "height": height,
                                "deviceScaleFactor": 1,
                                "mobile": True,
                            },
                            session,
                        )
                        cdp.call("Page.enable", session=session)
                        cdp.call("Page.navigate", {"url": url}, session)
                        # Give HTMX/fonts a moment, then measure.
                        info = json.loads(
                            cdp.call(
                                "Runtime.evaluate",
                                {
                                    "expression": MEASURE_JS,
                                    "awaitPromise": True,
                                    "returnByValue": True,
                                },
                                session,
                            )["result"]["value"]
                        )
                        # mobile=True enables shrink-to-fit, which inflates
                        # innerWidth beyond the emulated width when content
                        # overflows — compare against `width`, not innerWidth.
                        overflow = info["scroll"] > width or info["inner"] > width
                        results.append(
                            {
                                "page": name,
                                "theme": theme,
                                "width": width,
                                "ok": not overflow,
                                **info,
                            }
                        )
                        if shots_dir and width == 375:
                            png = cdp.call(
                                "Page.captureScreenshot",
                                {"format": "png"},
                                session,
                            )["data"]
                            out = Path(shots_dir) / shot_name.format(theme=theme)
                            out.write_bytes(base64.b64decode(png))
                        cdp.call("Target.closeTarget", {"targetId": target})
        finally:
            proc.terminate()
            proc.wait(timeout=10)
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=8002)
    ap.add_argument("--widths", type=int, nargs="+", default=[320, 375, 414])
    ap.add_argument("--shots", metavar="DIR", help="also save 375px light/dark PNGs here")
    args = ap.parse_args()

    if args.shots:
        Path(args.shots).mkdir(parents=True, exist_ok=True)
    # Sanity: dev server reachable.
    urllib.request.urlopen(f"http://127.0.0.1:{args.port}/healthz", timeout=5)

    results = run(f"http://127.0.0.1:{args.port}", args.widths, args.shots)

    print(f"{'page':<14}{'theme':<7}{'vw':>5}{'inner':>7}{'scroll':>8}  result")
    failed = False
    for r in results:
        mark = "OK" if r["ok"] else "OVERFLOW"
        failed |= not r["ok"]
        print(
            f"{r['page']:<14}{r['theme']:<7}{r['width']:>5}{r['inner']:>7}{r['scroll']:>8}  {mark}"
        )
        for el in r["bad"][:6]:
            print(f"    -> {el}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
