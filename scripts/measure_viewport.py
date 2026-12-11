"""Mobile QA: inner overflow, tap targets and axe-core via headless Chrome.

Drives headless Chrome through the DevTools protocol. For each page,
theme (light/dark) and viewport width (320/375/414 by default) it flags:

- viewport overflow: ``scrollWidth``/``innerWidth`` past the emulated
  width, or an element's border box extending past the viewport.
- inner overflow: an element's border box extending past the nearest
  ancestor "card" (an element with a visible background, border or
  border-radius). Intentional horizontal scrollers (``overflow-x:
  auto|scroll``, e.g. the .sow chips) and clipped content are ignored.
- tap targets: interactive elements smaller than 44x44 px (inline links
  inside prose and the .check hit-area pseudo-element are exempt).
- axe-core (pinned cdnjs URL, injected only here — never shipped in the
  app): serious/critical violations fail the run.

Logged-in pages are covered through ``dev_login_cookie`` (DEBUG-only
management command that prints a ``sessionid``) and ``dev_qa_seed``
(example spaces + a demo nursery + a granizo/Zonda/calor/lluvia/helada
forecast fixture).

Usage (dev server must be running, default port 8008):

    uv run --with websocket-client python scripts/measure_viewport.py
    uv run --with websocket-client python scripts/measure_viewport.py --shots docs/screenshots
    uv run --with websocket-client python scripts/measure_viewport.py --no-axe --only inicio

Exits non-zero on any finding. Chrome runs with a dedicated temp
--user-data-dir and is terminated by PID (never by image name).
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
AXE_URL = "https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.3/axe.min.js"
QA_EMAIL = "qa-mobile@saphi.test"
SHOT_WIDTH = 375
FAIL_IMPACTS = ("serious", "critical")


# Page spec: name, path, auth (needs session), optional ready JS selector
# (polled until truthy), prep JS (run once after load, e.g. open the roots
# view) and shot filename. Paths may use {nursery}/{garden}/{hail}/{zonda},
# shot names {theme}.
def _pub(name, path, shot=None):
    return {"name": name, "path": path, "auth": False, "shot": shot}


PUBLIC_PAGES = [
    _pub("m1-landing", "/", "m1-landing-375-{theme}.png"),
    _pub("landing-qr", "/v/{nursery}/"),
    _pub("landing-link", "/l/{nursery}/"),
    _pub("privacy", "/privacidad/", "privacy-375-{theme}.png"),
    _pub("catalog", "/catalogo/", "catalog-{theme}-375.png"),
    _pub("plant-tomate", "/catalogo/tomate/", "plant-tomate-{theme}-375.png"),
    _pub("glossary", "/glosario/", "glossary-{theme}-375.png"),
    _pub("term-zonda", "/glosario/zonda/", "term-zonda-{theme}-375.png"),
    _pub("m3-entrar", "/entrar/", "m3-entrar-{theme}-375.png"),
    _pub("share-public", "/p/{share}/", "share-public-{theme}-375.png"),
]

AUTH_PAGES = [
    {"name": "guide-zone", "path": "/guia/", "auth": True, "shot": "guide-zone-{theme}-375.png"},
    {
        "name": "guide-space",
        "path": "/guia/espacio/",
        "auth": True,
        "shot": "guide-space-{theme}-375.png",
    },
    {
        "name": "guide-plants",
        "path": "/guia/plantas/",
        "auth": True,
        "shot": "guide-plants-{theme}-375.png",
    },
    {
        "name": "coach",
        "path": "/espacios/{garden}/",
        "auth": True,
        "shot": "coach-{theme}-375.png",
        "ready": "!!document.querySelector('#stage svg') && !!document.querySelector('.coach')",
    },
    {
        # Dismisses the coach mark so the sandbox/roots entries measure clean.
        "name": "coach-done",
        "path": "/espacios/{garden}/",
        "auth": True,
        "ready": "!!document.querySelector('#stage svg') && !document.querySelector('.coach')",
        "prep": "document.querySelector('.coach [data-act=coach-done]').click()",
    },
    {"name": "inicio", "path": "/inicio/", "auth": True, "shot": "inicio-{theme}-375.png"},
    {
        # Expanded 'Hoy' list scrolled to the first care task (sowing,
        # planting date, harvest window or issue), under the weather rows.
        "name": "inicio-tareas",
        "path": "/inicio/?tareas=1",
        "auth": True,
        "shot": "inicio-tareas-{theme}-375.png",
        "post": "document.querySelectorAll('.stg .row')[3]?.scrollIntoView({block: 'center'})",
    },
    {"name": "jardin", "path": "/jardin/", "auth": True, "shot": "jardin-{theme}-375.png"},
    {"name": "cosecha", "path": "/cosecha/", "auth": True, "shot": "cosecha-{theme}-375.png"},
    {
        # The plant sheet on the harvest example's first plant (tomate):
        # 'Registrar cosecha' form plus the logged-entries list.
        "name": "plant-sheet",
        "path": "/espacios/{harvest}/",
        "auth": True,
        "shot": "plant-sheet-{theme}-375.png",
        "ready": "!!document.querySelector('#sheet.open')",
        # .pl groups open on Enter/pointer-tap, not click — simulate a key.
        "prep": "document.querySelector('#stage svg .pl')?.dispatchEvent("
        "new KeyboardEvent('keydown', {key: 'Enter', bubbles: true}))",
        # Then scroll the sheet to the 'Cosechas' section for the shot.
        "post": "document.getElementById('harvest-box')?.closest('.section')"
        "?.scrollIntoView({block: 'center'})",
    },
    {"name": "perfil", "path": "/perfil/", "auth": True, "shot": "perfil-{theme}-375.png"},
    {
        "name": "logros",
        "path": "/perfil/logros/",
        "auth": True,
        "shot": "logros-{theme}-375.png",
    },
    {
        # The per-digit code cells: needs an anonymous session that only
        # carries accounts_pending_email (dev_login_cookie --pending-email).
        "name": "codigo",
        "path": "/entrar/codigo/",
        "auth": False,
        "pending": True,
        "shot": "entrar-codigo-{theme}-375.png",
    },
    {
        # The forecast bottom sheet on Inicio: first .fday click swaps the
        # day panel into #day-sheet-body and app.js opens the sheet.
        "name": "inicio-sheet",
        "path": "/inicio/",
        "auth": True,
        "shot": "inicio-sheet-{theme}-375.png",
        "ready": "!!document.querySelector('#day-sheet.open')",
        "prep": "document.querySelector('.forecast .fday')?.click()",
    },
    {
        "name": "sandbox",
        "path": "/espacios/{garden}/",
        "auth": True,
        "shot": "sandbox-top-{theme}.png",
        "ready": "!!document.querySelector('#stage svg')",
    },
    {
        "name": "roots",
        "path": "/espacios/{garden}/",
        "auth": True,
        "shot": "roots-{theme}.png",
        "ready": "!!document.querySelector('#stage .roots')",
        "prep": "document.getElementById('roots-btn').click()",
    },
    {
        "name": "share-sheet",
        "path": "/espacios/{garden}/",
        "auth": True,
        "shot": "share-sheet-{theme}-375.png",
        "ready": "!!document.querySelector('#share-sheet.open')",
        "prep": "document.querySelector('[data-share]').click()",
    },
    {
        "name": "day-sheet",
        "path": "/clima/dia/{hail}/",
        "auth": True,
        "shot": "day-sheet-{theme}-375.png",
    },
]

# An element is a "card" when it paints a visible background, border or
# border-radius — the box siblings visually belong inside.
MEASURE_JS = r"""(() => {
  const de = document.documentElement;
  const w = de.clientWidth;
  const CLIP = new Set(["auto", "scroll", "hidden", "clip"]);
  const alpha = (c) => {
    if (!c || c === "transparent") return 0;
    const m = c.match(/rgba?\(([^)]*)\)/);
    if (!m) return 1;
    const p = m[1].split(/[ ,/]+/).filter(Boolean).map(parseFloat);
    return p.length >= 4 ? p[3] : 1;
  };
  const isCard = (cs) =>
    alpha(cs.backgroundColor) > 0 ||
    (cs.backgroundImage && cs.backgroundImage !== "none") ||
    (["Top", "Right", "Bottom", "Left"].some(
      (s) => parseFloat(cs["border" + s + "Width"]) > 0) &&
      cs.borderStyle !== "none" && alpha(cs.borderColor) > 0) ||
    ["TopLeft", "TopRight", "BottomRight", "BottomLeft"].some(
      (c) => parseFloat(cs["border" + c + "Radius"]) > 0);
  const sel = (el) => {
    let s = el.tagName.toLowerCase();
    if (el.id) return s + "#" + el.id;
    if (typeof el.className === "string" && el.className.trim())
      s += "." + el.className.trim().split(/\s+/).join(".");
    return s;
  };
  const out = { viewport: [], card: [], target: [] };
  const rectS = (r) => "[" + Math.round(r.left) + ".." + Math.round(r.right) + "]";
  for (const el of document.querySelectorAll("body *")) {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    if (el.tagName.toLowerCase() !== "svg" && el.closest("svg")) continue;
    // Walk ancestors: a horizontal clipper/scroller legitimately contains
    // its content; a fixed ancestor re-anchors to the viewport (no card).
    let card = null, clipped = false, fixed = getComputedStyle(el).position === "fixed";
    for (let a = el.parentElement; a && a !== de; a = a.parentElement) {
      const cs = getComputedStyle(a);
      if (cs.position === "fixed") fixed = true;
      if (CLIP.has(cs.overflowX)) { clipped = true; break; }
      if (!card && isCard(cs)) card = a;
    }
    const s = sel(el);
    if (!clipped && (r.right > w + 1 || r.left < -1))
      out.viewport.push(s + " " + rectS(r));
    if (card && !fixed) {
      const cr = card.getBoundingClientRect();
      const over = Math.max(r.right - cr.right, cr.left - r.left);
      if (over > 1)
        out.card.push(s + " +" + Math.round(over) + "px over " + sel(card));
    }
    // Tap targets >= 44 px. Exempt: inline links embedded in prose (the
    // parent has more text than the link), .check and .gloss (their
    // ::after gives the ~44 px hit area — the WCAG inline-link case).
    // Elements inside a <label> use the label's box.
    const INTERACTIVE = /^(A|BUTTON|INPUT|SELECT|TEXTAREA|SUMMARY)$/;
    const role = el.getAttribute("role") || "";
    const interactive = INTERACTIVE.test(el.tagName)
      || /^(button|checkbox|switch|tab|link|radio|slider)$/.test(role)
      || el.getAttribute("tabindex") !== null;
    if (!interactive || el.disabled) continue;
    const label = el.closest("label");
    const tr = label ? label.getBoundingClientRect() : r;
    const inlineLink = el.tagName === "A"
      && getComputedStyle(el).display === "inline"
      && el.parentElement
      && el.parentElement.textContent.trim().length > el.textContent.trim().length;
    const exempt = inlineLink || el.classList.contains("check") || el.classList.contains("gloss");
    if (!exempt && (tr.width < 43.5 || tr.height < 43.5))
      out.target.push(s + " " + Math.round(tr.width) + "x" + Math.round(tr.height));
  }
  return JSON.stringify({
    inner: window.innerWidth, scroll: de.scrollWidth, client: w, ...out,
  });
})()"""

AXE_JS = (
    "(async () => {"
    "if (!window.axe) { await new Promise((res, rej) => {"
    "const s = document.createElement('script'); s.src = '" + AXE_URL + "';"
    "s.onload = res; s.onerror = () => rej(new Error('axe load failed'));"
    "document.head.appendChild(s); }); }"
    "const res = await axe.run(document, { resultTypes: ['violations'] });"
    "return JSON.stringify(res.violations.map((v) => ({"
    "id: v.id, impact: v.impact, n: v.nodes.length,"
    "targets: v.nodes.slice(0, 30).map((n) => n.target.join(' ')),"
    "})));"
    "})()"
)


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
    """Run a manage.py command with the same interpreter; return stdout."""
    out = subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, "manage.py", *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return out.stdout.strip()


def wait_for(cdp, session, expr, timeout=8.0):
    """Poll a JS expression until truthy (page load, async render)."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if cdp.eval(expr, session):
            return True
        time.sleep(0.15)
    return False


def measure_page(cdp, base, page, theme, width, session_key, shots_dir, run_axe, pending_key):
    """One page/theme/width visit. Returns the findings dict."""
    sep = "&" if "?" in page["path"] else "?"
    url = f"{base}{page['path']}{sep}theme={theme}"
    name, auth = page["name"], page["auth"]
    cookie_value = pending_key if page.get("pending") else (session_key if auth else None)
    ready, prep, shot = page.get("ready"), page.get("prep"), page.get("shot")
    post = page.get("post")
    target = cdp.call("Target.createTarget", {"url": "about:blank"})["targetId"]
    try:
        session = cdp.call("Target.attachToTarget", {"targetId": target, "flatten": True})[
            "sessionId"
        ]
        cdp.call(
            "Emulation.setDeviceMetricsOverride",
            {"width": width, "height": 1000, "deviceScaleFactor": 1, "mobile": True},
            session,
        )
        cdp.call("Page.enable", session=session)
        cdp.call("Network.enable", session=session)
        cookie = {
            "name": "sessionid",
            "domain": "127.0.0.1",
            "path": "/",
            "httpOnly": True,
            "sameSite": "Lax",
        }
        if cookie_value:
            cdp.call("Network.setCookie", {**cookie, "value": cookie_value}, session)
        else:
            cdp.call("Network.deleteCookies", cookie, session)
        cdp.call("Page.navigate", {"url": url}, session)
        wait_for(cdp, session, 'document.readyState === "complete"')
        if prep:
            cdp.eval(prep, session)
        if ready and not wait_for(cdp, session, ready):
            raise RuntimeError(f"{name}: ready selector never appeared ({ready})")
        if post:
            cdp.eval(post, session)
        time.sleep(0.9)  # fonts / HTMX / reveal animations settle
        info = json.loads(cdp.eval(MEASURE_JS, session))
        if run_axe and width == SHOT_WIDTH:
            info["axe"] = json.loads(cdp.eval(AXE_JS, session))
        # mobile=True enables shrink-to-fit, which inflates innerWidth past
        # the emulated width on real overflow — compare against `width`.
        result = {
            "page": name,
            "theme": theme,
            "width": width,
            "scroll_ok": info["scroll"] <= width and info["inner"] <= width,
            **info,
        }
        if shots_dir and width == SHOT_WIDTH and shot:
            png = cdp.call("Page.captureScreenshot", {"format": "png"}, session)["data"]
            out = Path(shots_dir) / shot.format(theme=theme)
            out.write_bytes(base64.b64decode(png))
        return result
    finally:
        cdp.call("Target.closeTarget", {"targetId": target})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=8008)
    ap.add_argument("--widths", type=int, nargs="+", default=[320, 375, 414])
    ap.add_argument("--shots", metavar="DIR", help="also save 375px light/dark PNGs here")
    ap.add_argument("--no-axe", action="store_true", help="skip the axe-core pass")
    ap.add_argument("--email", default=QA_EMAIL, help="QA user email")
    ap.add_argument("--only", nargs="+", help="limit to these page names")
    args = ap.parse_args()

    if args.shots:
        Path(args.shots).mkdir(parents=True, exist_ok=True)
    base = f"http://127.0.0.1:{args.port}"
    urllib.request.urlopen(f"{base}/healthz", timeout=5)  # noqa: S310 - fixed local dev URL

    seed = json.loads(manage("dev_qa_seed", "--email", args.email))
    session_key = manage("dev_login_cookie", "--email", args.email)
    pending_key = None
    if any(p.get("pending") for p in PUBLIC_PAGES + AUTH_PAGES):
        pending_key = manage("dev_login_cookie", "--email", args.email, "--pending-email")
    fmt = {
        "nursery": seed["nursery_slug"],
        "garden": seed["garden_pk"],
        "harvest": seed["harvest_pk"],
        "hail": seed["hail_day"],
        "zonda": seed["zonda_day"],
        "share": seed["share_token"],
    }
    pages = PUBLIC_PAGES + AUTH_PAGES
    for page in pages:
        page["path"] = page["path"].format(**fmt)

    results = []
    with tempfile.TemporaryDirectory() as tmpdir:
        proc, browser_ws = launch_chrome(tmpdir)
        try:
            cdp = Cdp(browser_ws)
            for page in pages:
                if args.only and page["name"] not in args.only:
                    continue
                for theme in ("light", "dark"):
                    for width in args.widths:
                        results.append(
                            measure_page(
                                cdp,
                                base,
                                page,
                                theme,
                                width,
                                session_key,
                                args.shots,
                                not args.no_axe,
                                pending_key,
                            )
                        )
        finally:
            try:
                cdp.call("Browser.close")
            except Exception:  # noqa: S110 - terminate() is the fallback
                pass
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)

    print(f"\n{'page':<14}{'theme':<7}{'vw':>5}{'inner':>7}{'scroll':>8}  result")
    failed = False
    for r in results:
        findings = []
        if not r["scroll_ok"]:
            findings.append("scrollWidth")
        for el in r["viewport"]:
            findings.append(f"viewport {el}")
        for el in r["card"]:
            findings.append(f"card {el}")
        for el in r["target"]:
            findings.append(f"target {el}")
        failed |= bool(findings)
        print(
            f"{r['page']:<14}{r['theme']:<7}{r['width']:>5}"
            f"{r['inner']:>7}{r['scroll']:>8}  {'OK' if not findings else 'FAIL'}"
        )
        for f in findings[:8]:
            print(f"    -> {f}")

    print("\naxe-core (serious/critical fail; moderate/minor listed)")
    print(f"{'page':<14}{'theme':<7}{'rule':<34}{'impact':<10}{'nodes':>6}")
    for r in results:
        for v in r.get("axe", []):
            failed |= v["impact"] in FAIL_IMPACTS
            print(f"{r['page']:<14}{r['theme']:<7}{v['id']:<34}{v['impact']:<10}{v['n']:>6}")
            for t in v["targets"]:
                print(f"    -> {t}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
