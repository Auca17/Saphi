"""Motion QA: frame contact sheets, per-element amplitude and render cost.

Drives headless Chrome through the DevTools protocol (same harness as
``scripts/measure_viewport.py``) against a running dev server seeded with
``dev_qa_seed``. For each scene it can:

- ``--sheets DIR``: capture a timed frame sequence of the scene's region
  and tile it into one contact sheet PNG (frame timestamps underneath).
- ``--amp``: measure per-element motion amplitude — the median grayscale
  frame-to-frame diff (x10) inside each element's clip over ~10 s. Use it
  to compare species/pieces before and after a motion change.
- ``--perf``: diff ``Performance.getMetrics`` over a timed window so a
  motion change can be checked for layout/paint storms.
- ``--shots DIR``: one full-viewport frame per scene (375 px, mid-motion)
  for the PR screenshots section — e.g. docs/screenshots/motion-*.png.

Scenes: ``hero`` (landing patio wind, amplitude per plant), ``success``
(signup success seedling sequence), ``inicio`` (5-day weather strip,
amplitude per day icon), ``sheet`` (catalog plant sheet growth strip,
amplitude per stage cell), ``sandbox-drop`` (squash-settle + soil puff
after a real drag), ``sandbox-add`` (marker grows from a seed dot when a
catalog plant is placed) and ``roots-reveal`` (roots grow downward on
"Ver raíces"), plus the UX-parity scenes ``done-moment``, ``toast``,
``spark``, ``ref-pop`` and ``roots-hint``. The sandbox scenes dismiss the first-run coach mark.
``landing-scroll`` is captured by scroll instead of time: it scrolls the
landing story in 12 even steps at 375 and 1280 px and tiles the viewports
(labelled with their scrollY) so the scroll-drawn roots can be checked.

Usage (dev server must be running, default port 8017):

    uv run python manage.py runserver 8017
    uv run python manage.py dev_qa_seed --email motion@saphi.test
    uv run --with websocket-client python scripts/motion_review.py --sheets out/before
    uv run --with websocket-client python scripts/motion_review.py --amp
    uv run --with websocket-client python scripts/motion_review.py --only hero --amp --perf

Chrome runs with a dedicated temp --user-data-dir and is terminated by
PID (never by image name).
"""

import argparse
import base64
import io
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, "scripts")
sys.path.insert(0, ".")
from measure_viewport import Cdp, launch_chrome, manage, wait_for  # noqa: E402
from PIL import Image, ImageChops, ImageDraw, ImageStat  # noqa: E402

from saphi_art.descriptors import get_species  # noqa: E402
from saphi_art.scene import _PLANTS  # noqa: E402

EMAIL = "motion@saphi.test"

# Landing hero plant columns, in paint order (see saphi_art/scene.py::_PLANTS).
HERO_NAMES = [get_species(key).name.lower() for key, *_ in _PLANTS]


def shot(cdp, session, clip):
    """PNG screenshot of a page clip; returns a PIL image."""
    data = cdp.call(
        "Page.captureScreenshot",
        {"format": "png", "clip": {**clip, "scale": 1}},
        session,
    )["data"]
    return Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")


def frames(cdp, session, clip, n, interval):
    """A timed frame sequence of one clip: [(t_seconds, image), ...]."""
    out = []
    t0 = time.monotonic()
    for i in range(n):
        delay = t0 + i * interval - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        out.append((time.monotonic() - t0, shot(cdp, session, clip)))
    return out


def sheet(seq, path, cols=6, label="", fmt="{:.2f}s"):
    """Tile a frame sequence into one contact sheet PNG."""
    w, h = seq[0][1].size
    rows = (len(seq) + cols - 1) // cols
    img = Image.new("RGB", (cols * w, rows * (h + 18) + 20), "white")
    d = ImageDraw.Draw(img)
    d.text((4, 2), label, fill="black")
    for i, (t, f) in enumerate(seq):
        x, y = (i % cols) * w, 20 + (i // cols) * (h + 18)
        img.paste(f, (x, y))
        d.text((x + 4, y + h + 2), fmt.format(t), fill="black")
    img.save(path)
    print("saved", path)


def open_page(cdp, url, width=375, height=800, cookie=None, dark=False):
    """New tab at ``url`` emulating a phone; returns (target_id, session_id)."""
    target = cdp.call("Target.createTarget", {"url": "about:blank"})["targetId"]
    s = cdp.call("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
    cdp.call(
        "Emulation.setDeviceMetricsOverride",
        {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": True},
        s,
    )
    cdp.call("Page.enable", session=s)
    cdp.call("Network.enable", session=s)
    if cookie:
        cdp.call(
            "Network.setCookie",
            {"name": "sessionid", "value": cookie, "domain": "127.0.0.1", "path": "/"},
            s,
        )
    sep = "&" if "?" in url else "?"
    cdp.call("Page.navigate", {"url": f"{url}{sep}theme={'dark' if dark else 'light'}"}, s)
    wait_for(cdp, s, 'document.readyState === "complete"')
    time.sleep(0.4)
    return target, s


def rect(cdp, s, selector):
    """Page-space bounding rect of the first element matching ``selector``."""
    r = cdp.eval(
        f"""(() => {{ const e = document.querySelector({json.dumps(selector)});
        if (!e) return null; e.scrollIntoView({{block: 'center'}});
        const b = e.getBoundingClientRect();
        return {{x: b.x + scrollX, y: b.y + scrollY, width: b.width, height: b.height}}; }})()""",
        s,
    )
    if not r:
        raise RuntimeError(f"missing {selector}")
    time.sleep(0.2)
    return r


def element_clips(cdp, s, specs):
    """[(name, clip)] for a list of (name, css-selector) specs; skips misses."""
    out = []
    for name, sel in specs:
        r = cdp.eval(
            f"""(() => {{ const e = document.querySelector({json.dumps(sel)});
            if (!e) return null; const b = e.getBoundingClientRect();
            return {{x: b.x + scrollX, y: b.y + scrollY,
                    width: b.width, height: b.height}}; }})()""",
            s,
        )
        if r and r["width"] > 0 and r["height"] > 0:
            out.append((name, r))
    return out


def amplitude(cdp, s, clips, n=100, interval=0.1, top_frac=1.0):
    """Median grayscale frame-diff (x10) per named clip over ~n*interval s.

    ``top_frac`` crops each clip to its top fraction (the hero plants move
    above the soil line — roots and ground must not count).
    """
    clips = [(name, (c["x"], c["y"], c["width"], c["height"])) for name, c in clips]
    series = {name: [] for name, _ in clips}
    prev = {}
    t0 = time.monotonic()
    for i in range(n):
        for name, (x, y, w, h) in clips:
            box = {"x": x, "y": y, "width": w, "height": h * top_frac}
            img = shot(cdp, s, box)
            if name in prev:
                diff = ImageStat.Stat(ImageChops.difference(img, prev[name]).convert("L")).mean[0]
                series[name].append(round(diff * 10, 1))
            prev[name] = img
        delay = t0 + (i + 1) * interval - time.monotonic()
        if delay > 0:
            time.sleep(delay)
    rows = []
    for name, values in series.items():
        if not values:
            continue
        med = sorted(values)[len(values) // 2]
        rows.append((name, med, max(values), sum(1 for v in values if v == 0)))
    return rows


def print_amplitude(scene, rows):
    print(f"\n{scene} amplitude (median frame-diff x10, higher = moves more)")
    print(f"  {'element':<14}{'median':>8}{'max':>8}{'still':>8}")
    for name, med, mx, still in sorted(rows, key=lambda r: -r[1]):
        print(f"  {name:<14}{med:>8.1f}{mx:>8.1f}{still:>8}")


def perf_metrics(cdp, s, seconds):
    """Diff of Performance.getMetrics over ``seconds`` of animation.

    Headless Chrome only produces frames when something asks for them, so
    a rAF pump runs during the window — otherwise layout/paint counters
    read ~0 even while CSS animations are active.
    """
    cdp.call("Performance.enable", session=s)
    m0 = {m["name"]: m["value"] for m in cdp.call("Performance.getMetrics", session=s)["metrics"]}
    cdp.eval("(()=>{let n=0;const p=()=>{if(++n<1e5)requestAnimationFrame(p)};p()})()", s)
    time.sleep(seconds)
    m1 = {m["name"]: m["value"] for m in cdp.call("Performance.getMetrics", session=s)["metrics"]}
    keys = (
        "ScriptDuration",
        "TaskDuration",
        "LayoutDuration",
        "RecalcStyleDuration",
        "LayoutCount",
        "RecalcStyleCount",
    )
    return {k: round(m1.get(k, 0) - m0.get(k, 0), 3) for k in keys}


def print_perf(scene, m, seconds):
    per_frame = m["ScriptDuration"] / (seconds * 60) * 1000  # ms of script per ~60fps frame
    print(
        f"{scene:<10} {seconds:.0f}s window: script={m['ScriptDuration']:.3f}s "
        f"({per_frame:.2f} ms/frame) layout={m['LayoutDuration']:.3f}s/{m['LayoutCount']} "
        f"style={m['RecalcStyleDuration']:.3f}s/{m['RecalcStyleCount']} "
        f"task={m['TaskDuration']:.3f}s"
    )


def submit_signup(cdp, s):
    """Fill the waitlist form and submit via HTMX; wait for .success."""
    cdp.eval(
        """(() => { const f = document.querySelector('form');
        const set = (n, v) => { const el = f.querySelector(`[name=${n}]`); if (el) el.value = v; };
        set('name', 'Ana'); set('email', 'ana' + Date.now() + '@example.com');
        set('zone', f.querySelector('[name=zone] option:nth-child(2)').value);
        set('space_type', f.querySelector('[name=space_type] option:nth-child(2)').value);
        f.querySelector('[name=consent]').checked = true;
        f.requestSubmit(); return true; })()""",
        s,
    )
    wait_for(cdp, s, "!!document.querySelector('.success')", 6)


def dismiss_coach(cdp, s):
    cdp.eval(
        """(() => { const b = [...document.querySelectorAll('button')]
        .find(x => x.textContent.trim() === 'Entendido'); b && b.click(); return !!b; })()""",
        s,
    )
    time.sleep(0.6)


def _mouse(cdp, s, kind, x, y, button="none", clicks=0):
    cdp.call(
        "Input.dispatchMouseEvent",
        {"type": kind, "x": x, "y": y, "button": button, "clickCount": clicks},
        s,
    )


def _tap(cdp, s, x, y):
    _mouse(cdp, s, "mousePressed", x, y, "left", 1)
    _mouse(cdp, s, "mouseReleased", x, y, "left", 1)


def _el_center(cdp, s, selector):
    return cdp.eval(
        f"""(() => {{ const e = document.querySelector({json.dumps(selector)});
        if (!e) return null; const b = e.getBoundingClientRect();
        return {{x: b.x + b.width / 2, y: b.y + b.height / 2}}; }})()""",
        s,
    )


def _sandbox_page(cdp, base, cookie, args):
    """The seeded garden sandbox with the coach mark already dismissed."""
    _, s = open_page(cdp, f"{base}/espacios/{args.garden}/", cookie=cookie, dark=args.dark)
    dismiss_coach(cdp, s)
    wait_for(cdp, s, '!!document.querySelector("#stage svg .pl")')
    return s


def scene_sandbox_drop(cdp, base, cookie, args):
    s = _sandbox_page(cdp, base, cookie, args)
    pt = _el_center(cdp, s, "#stage svg .pl")
    _mouse(cdp, s, "mousePressed", pt["x"], pt["y"], "left", 1)
    for i in range(1, 9):
        _mouse(cdp, s, "mouseMoved", pt["x"] + 50 * i / 8, pt["y"] + 60 * i / 8)
        time.sleep(0.03)
    # the drop squash (~320 ms) and soil puff (~450 ms) play right after
    # release — the frame sequence picks them up
    _mouse(cdp, s, "mouseReleased", pt["x"] + 50, pt["y"] + 60, "left", 1)
    clip = rect(cdp, s, "#stage")
    return s, clip, [("stage", clip)], 1.0


def scene_sandbox_add(cdp, base, cookie, args):
    s = _sandbox_page(cdp, base, cookie, args)
    pt = _el_center(cdp, s, '[data-act="add"]')
    _tap(cdp, s, pt["x"], pt["y"])
    wait_for(cdp, s, '!!document.querySelector("#cat-list .cat-row")', 8)
    row = _el_center(cdp, s, "#cat-list .cat-row")
    _tap(cdp, s, row["x"], row["y"])
    clip = rect(cdp, s, "#stage")
    return s, clip, [("stage", clip)], 1.0


def scene_roots_reveal(cdp, base, cookie, args):
    s = _sandbox_page(cdp, base, cookie, args)
    pt = _el_center(cdp, s, "#roots-btn")
    _tap(cdp, s, pt["x"], pt["y"])
    wait_for(cdp, s, '!!document.querySelector("#stage .roots")', 8)
    clip = rect(cdp, s, "#stage .roots svg")
    return s, clip, [("roots", clip)], 1.0


def scene_sun_sweep(cdp, base, cookie, args):
    """Sun sheet open: the shade sweep moves every plant's shadow around
    the clock while the arc dot travels with it."""
    s = _sandbox_page(cdp, base, cookie, args)
    pt = _el_center(cdp, s, "#sun-btn")
    _tap(cdp, s, pt["x"], pt["y"])
    wait_for(cdp, s, '!!document.querySelector("#sun-hour")', 8)
    if cdp.eval('!!document.querySelector(\'[data-act="shadows"][aria-checked="false"]\')', s):
        # DOM click, not a tap: the switch can sit below the sheet fold
        # at 375px, and a synthetic tap there hits the scrim instead.
        cdp.eval("document.querySelector('[data-act=\"shadows\"]').click()", s)
    clip = rect(cdp, s, "#stage")
    return s, clip, [("stage", clip)], 1.0


def scene_water_drop(cdp, base, cookie, args):
    """Tap a root column: a droplet falls along its root zone."""
    s = _sandbox_page(cdp, base, cookie, args)
    pt = _el_center(cdp, s, "#roots-btn")
    _tap(cdp, s, pt["x"], pt["y"])
    wait_for(cdp, s, '!!document.querySelector("#stage .roots .rt")', 8)
    rt = _el_center(cdp, s, "#stage .roots .rt")
    _tap(cdp, s, rt["x"], rt["y"])
    clip = rect(cdp, s, "#stage")
    return s, clip, [("stage", clip)], 1.0


def scene_pair_draw(cdp, base, cookie, args):
    """A drop creates a new neighbour relation; on the PATCH redraw the
    pair line draws itself from plant A to B."""
    s = _sandbox_page(cdp, base, cookie, args)
    pt = _el_center(cdp, s, "#stage svg .pl")
    _mouse(cdp, s, "mousePressed", pt["x"], pt["y"], "left", 1)
    for i in range(1, 9):
        _mouse(cdp, s, "mouseMoved", pt["x"] - 40 * i / 8, pt["y"] + 50 * i / 8)
        time.sleep(0.03)
    _mouse(cdp, s, "mouseReleased", pt["x"] - 40, pt["y"] + 50, "left", 1)
    clip = rect(cdp, s, "#stage")
    return s, clip, [("stage", clip)], 1.0


def scene_hero(cdp, base, cookie, args):
    _, s = open_page(cdp, f"{base}/", dark=args.dark)
    clip = rect(cdp, s, ".patio")
    specs = [
        (name, f".patio-art g > svg:nth-of-type({i + 1})") for i, name in enumerate(HERO_NAMES)
    ]
    return s, clip, element_clips(cdp, s, specs) or [("patio", clip)], 0.72


def scene_success(cdp, base, cookie, args):
    _, s = open_page(cdp, f"{base}/v/{args.nursery}/", dark=args.dark)
    submit_signup(cdp, s)
    clip = rect(cdp, s, ".success")
    specs = [
        ("art", ".success .success-art"),
        *[(f"gs{i}", f".success .gs{i}") for i in range(5)],
    ]
    return s, clip, element_clips(cdp, s, specs), 1.0


def scene_landing_entrance(cdp, base, cookie, args):
    """The hero choreography on first paint: scene fades up, the five
    plants sprout back-to-front. Reload so frame 0 lands mid-sprout."""
    _, s = open_page(cdp, "about:blank", dark=args.dark)
    sep = "&" if "?" in f"{base}/" else "?"
    cdp.call(
        "Page.navigate",
        {"url": f"{base}/{sep}theme={'dark' if args.dark else 'light'}"},
        s,
    )
    wait_for(cdp, s, "!!document.querySelector('.patio')")
    clip = rect(cdp, s, ".patio")
    specs = [(f"plant{i}", f".patio-art > svg:nth-of-type({i})") for i in range(1, 6)]
    return s, clip, element_clips(cdp, s, specs) or [("patio", clip)], 0.72


def scene_catalog_swap(cdp, base, cookie, args):
    """Search-as-you-type: old results dim, new rows rise in staggered."""
    _, s = open_page(cdp, f"{base}/catalogo/", dark=args.dark)
    clip = rect(cdp, s, "#catalogo-lista")
    cdp.eval(
        """(() => { const i = document.getElementById('cat-q');
        i.value = 'to'; i.dispatchEvent(new Event('input', {bubbles: true}));
        return true; })()""",
        s,
    )
    return s, clip, [("lista", clip)], 1.0


def scene_sheet_hero(cdp, base, cookie, args):
    """The plant sheet hero sprouting in on arrival."""
    _, s = open_page(cdp, "about:blank", dark=args.dark)
    url = f"{base}/catalogo/tomate/?theme={'dark' if args.dark else 'light'}"
    cdp.call("Page.navigate", {"url": url}, s)
    wait_for(cdp, s, "!!document.querySelector('.sh-hero')")
    clip = rect(cdp, s, ".sh-hero")
    return s, clip, [("hero", clip)], 1.0


def scene_inicio(cdp, base, cookie, args):
    _, s = open_page(cdp, f"{base}/inicio/", cookie=cookie, dark=args.dark)
    clip = rect(cdp, s, ".forecast")
    elements = []
    for i in range(1, 6):
        day = cdp.eval(
            f"""(() => {{ const d = document.querySelector('.fday:nth-child({i})');
            return d ? {{label: d.querySelector('b').textContent,
                         alert: d.classList.contains('alert')}} : null; }})()""",
            s,
        )
        if not day:
            continue
        name = f"day{i}:{day['label']}" + (":alert" if day["alert"] else "")
        elements.extend(element_clips(cdp, s, [(name, f".forecast .fday:nth-child({i}) svg")]))
    return s, clip, elements or [("forecast", clip)], 1.0


def scene_sheet(cdp, base, cookie, args):
    _, s = open_page(cdp, f"{base}/espacios/{args.garden}/", cookie=cookie, dark=args.dark)
    dismiss_coach(cdp, s)
    # A real press (pointerdown + click) opens the plant sheet; a synthetic
    # MouseEvent alone does not reach the sandbox's click handler.
    pt = cdp.eval(
        """(() => { const m = document.querySelector('g.pl');
        if (!m) return null; const b = m.getBoundingClientRect();
        return {x: b.x + b.width / 2, y: b.y + b.height / 2}; })()""",
        s,
    )
    if pt:
        for kind in ("mousePressed", "mouseReleased"):
            cdp.call(
                "Input.dispatchMouseEvent",
                {"type": kind, "x": pt["x"], "y": pt["y"], "button": "left", "clickCount": 1},
                s,
            )
    wait_for(cdp, s, "!!document.querySelector('.strip')", 8)
    clip = rect(cdp, s, ".strip")
    specs = [(f"stage{i}", f".strip svg > g:nth-of-type({i})") for i in range(1, 5)]
    return s, clip, element_clips(cdp, s, specs) or [("strip", clip)], 1.0


def vrect(cdp, s, selector):
    """Page-space rect without scrollIntoView — for position:fixed elements
    (scrolling under them corrupts both the rect and the capture)."""
    r = cdp.eval(
        f"""(() => {{ const e = document.querySelector({json.dumps(selector)});
        if (!e) return null; const b = e.getBoundingClientRect();
        return {{x: b.x + scrollX, y: b.y + scrollY, width: b.width, height: b.height}}; }})()""",
        s,
    )
    if not r:
        raise RuntimeError(f"missing {selector}")
    return r


def replay_anims(cdp, s, scope):
    """Restart CSS entrance animations inside ``scope`` (they ran during
    page load, before frame capture starts)."""
    cdp.eval(
        f"""(() => {{ const els = document.querySelectorAll({json.dumps(scope)});
        els.forEach((e) => {{ e.style.animation = 'none'; }});
        void document.body.offsetWidth;
        els.forEach((e) => {{ e.style.animation = ''; }}); return els.length; }})()""",
        s,
    )


def scene_task_check(cdp, base, cookie, args):
    _, s = open_page(cdp, f"{base}/inicio/?tareas=1", cookie=cookie, dark=args.dark)
    wait_for(cdp, s, '!!document.querySelector(".stg .row:not(.task-done) .check")', 8)
    pt = _el_center(cdp, s, ".stg .row:not(.task-done) .check")
    _tap(cdp, s, pt["x"], pt["y"])
    # optimistic draw fires at once; the fold-to-tray follows the HTMX swap
    clip = rect(cdp, s, "#today-panel")
    elements = element_clips(
        cdp,
        s,
        [("panel", "#today-panel"), ("count", "#hoy-count")],
    )
    return s, clip, elements or [("panel", clip)], 1.0


def scene_day_sheet(cdp, base, cookie, args):
    _, s = open_page(cdp, f"{base}/inicio/", cookie=cookie, dark=args.dark)
    cdp.eval("document.querySelector('.forecast .fday').click()", s)
    wait_for(cdp, s, '!!document.querySelector("#day-sheet.open")', 8)
    time.sleep(0.5)  # let the slide-up settle so the rect is the open box
    clip = vrect(cdp, s, "#day-sheet")
    # close then re-tap the day so a real populated slide-up lands
    # mid-capture (the first open finishes while the clip is measured)
    cdp.eval(
        "setTimeout(() => { window.SaphiSheet.close();"
        " setTimeout(() => document.querySelector('.forecast .fday').click(), 450); }, 150)",
        s,
    )
    return s, clip, [("sheet", clip)], 1.0


def scene_ring_fill(cdp, base, cookie, args):
    _, s = open_page(cdp, f"{base}/perfil/", cookie=cookie, dark=args.dark)
    replay_anims(cdp, s, ".lvl-arc")
    clip = rect(cdp, s, ".me .avatar")
    return s, clip, [("ring", clip)], 1.0


def scene_medal_shine(cdp, base, cookie, args):
    _, s = open_page(cdp, f"{base}/perfil/logros/", cookie=cookie, dark=args.dark)
    wait_for(cdp, s, '!!document.querySelector(".medal")', 8)
    clip = rect(cdp, s, ".medal")
    return s, clip, [("medal", clip)], 1.0


def scene_confetti(cdp, base, cookie, args):
    _, s = open_page(cdp, f"{base}/perfil/logros/", cookie=cookie, dark=args.dark)
    cdp.eval("window.SaphiConfetti && window.SaphiConfetti()", s)
    clip = {"x": 0, "y": 0, "width": 375, "height": 640}
    return s, clip, [("stage", clip)], 1.0


def scene_guide_step(cdp, base, cookie, args):
    _, s = open_page(cdp, f"{base}/guia/plantas/", cookie=cookie, dark=args.dark)
    wait_for(cdp, s, '!!document.querySelector(".gwrap, .gstep, .dots")', 8)
    replay_anims(cdp, s, ".gwrap *, .gstep *")
    clip = rect(cdp, s, "main")
    return s, clip, [("step", clip)], 1.0


def scene_code_cells(cdp, base, cookie, args):
    pending = manage("dev_login_cookie", "--email", EMAIL, "--pending-email")
    _, s = open_page(cdp, f"{base}/entrar/codigo/", cookie=pending, dark=args.dark)
    wait_for(cdp, s, '!!document.querySelector(".code-cells input")', 8)
    cdp.eval(
        """(() => { const bs = [...document.querySelectorAll('.code-cells input')];
        bs.slice(0, 4).forEach((b, i) => setTimeout(() => {
            b.value = String(i + 1);
            b.dispatchEvent(new Event('input', {bubbles: true}));
        }, i * 160)); return bs.length; })()""",
        s,
    )
    time.sleep(0.15)
    clip = rect(cdp, s, ".code-cells")
    return s, clip, [("cells", clip)], 1.0


def scene_install_card(cdp, base, cookie, args):
    # ?install-demo forces the card; the sway loop is 2.8 s so ~3.4 s of
    # frames captures a full swing of the leaf plus the entrance settle.
    _, s = open_page(cdp, f"{base}/?install-demo", cookie=cookie, dark=args.dark)
    wait_for(
        cdp,
        s,
        '!!document.getElementById("install-prompt") '
        '&& !document.getElementById("install-prompt").hidden',
        8,
    )
    clip = rect(cdp, s, ".install-prompt")
    specs = [("card", ".ip-card"), ("leaf", ".ip-leaf svg")]
    return s, clip, element_clips(cdp, s, specs) or [("card", clip)], 1.0


ANDROID_UA = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36"
)


def scene_landing_scroll(cdp, base, args, width):
    """Landing roots: scroll the story in even steps (never
    scroll-jacked, so plain scrollTo is what a reader does) and capture
    one viewport per step. Returns [(label, image)] for the sheet."""
    height = 800 if width < 600 else 860
    _, s = open_page(cdp, f"{base}/", width=width, height=height, dark=args.dark)
    if width < 600:
        # a phone gets the "Instalar en Android" variant (server-side UA)
        cdp.call("Emulation.setUserAgentOverride", {"userAgent": ANDROID_UA}, s)
        cdp.call("Page.reload", session=s)
        wait_for(cdp, s, "document.querySelector('.lv-page').dataset.platform === 'android'")
        time.sleep(0.4)
    top = cdp.eval("document.querySelector('.lv-ground').getBoundingClientRect().top + scrollY", s)
    # v3: the roots run to the end of the ground, then the plant band
    bottom = cdp.eval(
        "(() => { const r = document.querySelector('.lv-band').getBoundingClientRect();"
        " return r.top + scrollY + 240; })()",
        s,
    )
    start = max(0, top - height * 0.6)
    steps = 18
    out = []
    for i in range(steps):
        y = round(start + (bottom - height - start) * i / (steps - 1))
        cdp.eval(f"window.scrollTo(0, {y})", s)
        time.sleep(0.45)
        img = shot(cdp, s, {"x": 0, "y": y, "width": width, "height": height})
        if width > 600:
            img = img.resize((width // 2, height // 2), Image.LANCZOS)
        out.append((y, img))
    return out


# scenes captured by scrolling (not by time): name -> (file stem, label, build)
SCROLL_SCENES = {
    "landing-scroll": ("landing-scroll", "landing roots by scroll", scene_landing_scroll),
}


def scene_done_moment(cdp, base, cookie, args):
    # peak-end pill: ring pop + check draw (the real trigger is the day's
    # last task; the helper replays exactly that animation)
    _, s = open_page(cdp, f"{base}/inicio/", cookie=cookie, dark=args.dark)
    cdp.eval("setTimeout(() => window.SaphiDoneMoment(), 120)", s)
    clip = {"x": 0, "y": 40, "width": 375, "height": 120}
    return s, clip, [("pill", clip)], 1.0


def scene_toast(cdp, base, cookie, args):
    _, s = open_page(cdp, f"{base}/inicio/", cookie=cookie, dark=args.dark)
    cdp.eval("setTimeout(() => window.SaphiToast('Hecha: Regá la albahaca', () => {}), 120)", s)
    clip = {"x": 0, "y": 0, "width": 375, "height": 90}
    return s, clip, [("toast", clip)], 1.0


def scene_spark(cdp, base, cookie, args):
    # a REAL touch on the + tool (pointerdown path, like an Android tap);
    # the clip is measured first (scrollIntoView moves the page) and
    # padded 48 px around the button so the whole burst fits
    s = _sandbox_page(cdp, base, cookie, args)
    cdp.eval("document.querySelectorAll('.roots-hint').forEach((e) => e.remove())", s)
    rect(cdp, s, ".tools")
    b = vrect(cdp, s, ".tool.primary")
    cdp.eval("document.querySelectorAll('.roots-hint').forEach((e) => e.remove())", s)
    pad = 48
    clip = {
        "x": max(0, b["x"] - pad),
        "y": b["y"] - pad,
        "width": b["width"] + 2 * pad,
        "height": b["height"] + 2 * pad,
    }
    x = b["x"] - cdp.eval("scrollX", s) + b["width"] / 2
    y = b["y"] - cdp.eval("scrollY", s) + b["height"] / 2
    pt = [{"x": x, "y": y}]
    cdp.call("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": pt}, s)
    # cancel instead of lifting: pointerdown (the spark) fires, but no
    # click, so the catalog sheet stays closed and the burst reads on the plan
    cdp.call("Input.dispatchTouchEvent", {"type": "touchCancel", "touchPoints": []}, s)
    return s, clip, [("spark", clip)], 1.0


def scene_ref_pop(cdp, base, cookie, args):
    s = _sandbox_page(cdp, base, cookie, args)
    cdp.eval("document.querySelector('[data-act=details]').click()", s)
    wait_for(cdp, s, '!!document.querySelector("#sheet.open [data-act=ref-pop]")', 8)
    time.sleep(0.5)
    cdp.eval("setTimeout(() => document.querySelector('[data-act=ref-pop]').click(), 150)", s)
    clip = vrect(cdp, s, "#sheet")
    return s, clip, [("sheet", clip)], 1.0


def scene_roots_hint(cdp, base, cookie, args):
    _, s = open_page(cdp, f"{base}/espacios/{args.garden}/", cookie=cookie, dark=args.dark)
    dismiss_coach(cdp, s)
    # the hint is once per device: forget it and reload to replay it
    cdp.eval("localStorage.removeItem('saphi-roots-hint'); location.reload()", s)
    time.sleep(0.3)
    wait_for(cdp, s, '!!document.querySelector("#stage svg .pl")', 8)
    clip = rect(cdp, s, ".sandbox-row")
    return s, clip, [("hint", clip)], 1.0


SCENES = {
    "done-moment": (
        "done-moment",
        "peak-end ring pop + check draw",
        scene_done_moment,
        14,
        0.06,
        7,
    ),
    "toast": ("toast", "toast slides from the top", scene_toast, 12, 0.05, 6),
    "spark": ("spark", "tap spark burst (real touch)", scene_spark, 12, 0.03, 6),
    "ref-pop": ("ref-pop", "Referencias popover grows from its button", scene_ref_pop, 12, 0.04, 6),
    "roots-hint": ("roots-hint", "one-time Ver raices hint", scene_roots_hint, 10, 0.06, 5),
    "install-card": ("install-card", "install card sway", scene_install_card, 17, 0.2, 6),
    "entrance": ("landing-entrance", "landing entrance", scene_landing_entrance, 12, 0.09, 6),
    "catalog-swap": ("catalog-swap", "catalog search swap", scene_catalog_swap, 16, 0.08, 8),
    "sheet-hero": ("sheet-hero", "plant sheet hero", scene_sheet_hero, 12, 0.09, 6),
    "hero": ("hero-wind", "landing hero wind", scene_hero, 24, 0.5, 6),
    "success": ("success-growth", "success seedling", scene_success, 24, 0.07, 6),
    "inicio": ("weather-icons", "inicio 5-day strip", scene_inicio, 18, 0.15, 6),
    "sheet": ("growth-strip", "plant sheet growth strip", scene_sheet, 18, 0.08, 6),
    "sandbox-drop": ("sandbox-drop", "drop squash + soil puff", scene_sandbox_drop, 24, 0.03, 8),
    "sandbox-add": ("sandbox-add", "catalog plant-in", scene_sandbox_add, 16, 0.06, 8),
    "roots-reveal": (
        "roots-reveal",
        "camera tilt + roots grow-in",
        scene_roots_reveal,
        18,
        0.07,
        9,
    ),
    "sun-sweep": ("sun-sweep", "shade sweep + sun arc", scene_sun_sweep, 18, 0.15, 9),
    "water-drop": ("water-drop", "tap root: droplet falls", scene_water_drop, 16, 0.05, 8),
    "pair-draw": ("pair-draw", "pair line draws after a drop", scene_pair_draw, 24, 0.06, 8),
    "task-check": ("task-check", "check draw + fold to tray", scene_task_check, 16, 0.08, 8),
    "day-sheet": ("day-sheet", "forecast sheet slide-up", scene_day_sheet, 16, 0.07, 8),
    "ring-fill": ("ring-fill", "level ring entrance", scene_ring_fill, 16, 0.09, 8),
    "medal-shine": ("medal-shine", "tier medal sheen", scene_medal_shine, 18, 0.11, 9),
    "confetti": ("confetti", "leaf confetti burst", scene_confetti, 18, 0.12, 9),
    "guide-step": ("guide-step", "guide step entrance", scene_guide_step, 14, 0.08, 7),
    "code-cells": ("code-cells", "per-digit code cells", scene_code_cells, 14, 0.09, 7),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=8017)
    ap.add_argument("--sheets", metavar="DIR", help="write contact sheets here")
    ap.add_argument("--amp", action="store_true", help="print per-element amplitude")
    ap.add_argument("--perf", action="store_true", help="print Performance.getMetrics diffs")
    ap.add_argument("--shots", metavar="DIR", help="save one 375px frame per scene here")
    ap.add_argument("--perf-seconds", type=float, default=6.0)
    ap.add_argument("--only", nargs="*", help="limit to these scenes")
    ap.add_argument("--dark", action="store_true", help="capture dark theme")
    args = ap.parse_args()

    if not (args.sheets or args.amp or args.perf or args.shots):
        ap.error("pass --sheets DIR, --amp, --perf and/or --shots DIR")

    out = Path(args.sheets) if args.sheets else None
    shots_dir = Path(args.shots) if args.shots else None
    for d in (out, shots_dir):
        if d:
            d.mkdir(parents=True, exist_ok=True)
    base = f"http://127.0.0.1:{args.port}"
    seed = json.loads(manage("dev_qa_seed", "--email", EMAIL))
    args.nursery = seed["nursery_slug"]
    args.garden = seed["garden_pk"]
    cookie = manage("dev_login_cookie", "--email", EMAIL)

    names = [n for n in SCENES if not args.only or n in args.only]
    scroll_names = [n for n in SCROLL_SCENES if not args.only or n in args.only]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        proc, ws = launch_chrome(tmp)
        try:
            cdp = Cdp(ws)
            for name in scroll_names:
                if not (args.sheets or args.shots):
                    continue
                file_stem, label, build = SCROLL_SCENES[name]
                theme = "dark" if args.dark else "light"
                for width in (375, 1280):
                    seq = [(y, img) for y, img in build(cdp, base, args, width)]
                    if args.sheets:
                        # the sheet labels each frame with its scrollY in px
                        sheet(
                            [(float(y), img) for y, img in seq],
                            out / f"{file_stem}-{width}-{theme}.png",
                            6,
                            f"{label} ({width}px, {theme})",
                            fmt="scrollY {:.0f}",
                        )
                    if args.shots:
                        mid = seq[len(seq) // 2][1]
                        mid.save(shots_dir / f"motion-{file_stem}-{theme}-{width}.png")
                        print("saved", shots_dir / f"motion-{file_stem}-{theme}-{width}.png")
            for name in names:
                file_stem, label, build, n_frames, interval, cols = SCENES[name]
                s, clip, elements, top_frac = build(cdp, base, cookie, args)
                theme = "dark" if args.dark else "light"
                if args.shots:
                    # catch the scene mid-motion (the growth sequence is
                    # ~1.4s, so ~1s lands on a faded-in mid stage)
                    time.sleep(1.0)
                    y = max(0, clip["y"] - 8)
                    h = min(clip["height"] + 16, 800 - y)
                    shot(cdp, s, {"x": 0, "y": y, "width": 375, "height": h}).save(
                        shots_dir / f"motion-{file_stem}-{theme}-375.png"
                    )
                    print("saved", shots_dir / f"motion-{file_stem}-{theme}-375.png")
                if args.sheets:
                    sheet(
                        frames(cdp, s, clip, n_frames, interval),
                        out / f"{file_stem}-{theme}.png",
                        cols,
                        f"{label} ({interval * 1000:.0f}ms, {theme})",
                    )
                if args.amp:
                    print_amplitude(name, amplitude(cdp, s, elements, top_frac=top_frac))
                if args.perf:
                    print_perf(name, perf_metrics(cdp, s, args.perf_seconds), args.perf_seconds)
        finally:
            proc.terminate()
            proc.wait(timeout=10)


if __name__ == "__main__":
    main()
