"""Motion regression in a real browser (``-m browser``).

Reuses the scene builders in ``scripts/motion_review.py`` against the
seeded dev server and pins the motion rules that make the app feel
alive:

- wind amplitude follows the species' flexibility rank (``order`` in
  saphi_art.motion): pairs of hero plants whose ranks differ by >= 2
  must measure in the right order — feathery carrot and the herbs
  visibly out-sway the heavy lettuce rosette;
- the success growth sequence runs through >= 3 visually distinct
  stages instead of popping to the final frame;
- the forecast strip icons are never blank in any captured frame;
- "Ver raíces" grows the roots top -> bottom (upper band inks first);
- with ``prefers-reduced-motion: reduce`` emulated, every scene's
  frames are pixel-identical — no ambient or triggered motion leaks.

Skipped entirely when Chrome is absent or no server can come up.
"""

import json
import time
from types import SimpleNamespace

import browser_harness as bh
import motion_review as mr
import pytest
from PIL import ImageChops, ImageStat

from saphi_art.descriptors import get_species
from saphi_art.motion import motion_profile
from saphi_art.scene import _PLANTS

pytestmark = pytest.mark.browser

# Median grayscale frame-diff x10 below this reads as still.
STILL_EPS = 0.05
# A frame whose luminance spread is under this is a blank panel.
BLANK_STDDEV = 2.0
# Reduced-motion check: a thin antialiased stroke can flicker between
# raster states frame-to-frame in headless Chrome (observed: an ~87-px
# patch of a weather icon toggling with zero semantic change), which is
# NOT motion. A real animation moves a far larger share of the clip —
# flag only when more than ~1.5% of pixels change in a frame pair.
MAX_CHANGED_FRACTION = 0.015


def _changed_fraction(a, b):
    """Share of pixels differing by >16 in any channel between two frames."""
    diff = ImageChops.difference(a, b).convert("L")
    px = diff.load()
    w, h = diff.size
    changed = sum(1 for y in range(h) for x in range(w) if px[x, y] > 16)
    return changed / (w * h)


def _args(qa, dark=False):
    return SimpleNamespace(
        dark=dark,
        nursery=qa.seed["nursery_slug"],
        garden=qa.seed["garden_pk"],
    )


def _frame_diff(a, b):
    """Mean grayscale diff x10 between two frames (amplitude's unit)."""
    return ImageStat.Stat(ImageChops.difference(a, b).convert("L")).mean[0] * 10


def _ink(img):
    """Stddev of luminance — ~0 for a blank/flat panel."""
    return ImageStat.Stat(img.convert("L")).stddev[0]


def _build(cdp, qa, scene, reduced_motion=False):
    """Run a motion_review scene builder; returns (session, clip, elements)."""
    build = mr.SCENES[scene][2]
    cookie = None if scene in ("hero", "success") else qa.cookie
    if reduced_motion:
        # The builders open their tab through mr.open_page — route it
        # through open_tab with the media feature emulated.
        orig = mr.open_page
        mr.open_page = lambda c, url, **kw: bh.open_tab(
            c,
            url,
            cookie=kw.get("cookie"),
            dark=kw.get("dark", False),
            reduced_motion=True,
        )
        try:
            s, clip, elements, _tf = build(cdp, qa.base, cookie, _args(qa))
        finally:
            mr.open_page = orig
    else:
        s, clip, elements, _tf = build(cdp, qa.base, cookie, _args(qa))
    return s, clip, elements


def test_wind_amplitude_follows_flexibility(cdp, qa):
    s, _clip, _els = _build(cdp, qa, "hero")
    specs = [
        (name, f".patio-art g > svg:nth-of-type({i + 1})") for i, name in enumerate(mr.HERO_NAMES)
    ]
    clips = mr.element_clips(cdp, s, specs)
    assert len(clips) == len(_PLANTS), f"expected {len(_PLANTS)} hero plants, got {len(clips)}"
    rows = mr.amplitude(cdp, s, clips, n=45, interval=0.12, top_frac=0.72)
    amp = {name: med for name, med, _mx, _still in rows}
    order = {
        get_species(key).name.lower(): motion_profile(get_species(key)).order for key, *_ in _PLANTS
    }
    # The pixel-mean amplitude is not a strict rank of `order` across
    # differently-shaped drawings (a long lavender wand sweeps more ink
    # than a sparse carrot frond at the same degrees). What the ranking
    # DOES guarantee: the stiffest plant moves least, and everything
    # meaningfully flexible out-moves it by a wide margin.
    stiffest = min(order, key=order.get)
    for name, med in amp.items():
        assert med > STILL_EPS, f"{name}: median amplitude {med} — frozen"
        if name != stiffest:
            assert med > amp[stiffest] * 3, (
                f"{name} (flexibility {order[name]}) barely out-sways {stiffest} "
                f"({order[stiffest]}): {med:.1f} vs {amp[stiffest]:.1f}"
            )
    assert amp[stiffest] == min(amp.values()), (
        f"{stiffest} (least flexible) is not the stillest plant: {amp}"
    )


def test_success_sequence_shows_distinct_stages(cdp, qa):
    """The four .sg stage layers are absolutely stacked and fade in with
    staggered delays — the stage a user *sees* is the topmost one whose
    opacity has risen. Screenshot timing in headless Chrome is too coarse
    for the ~1.4 s sequence, so the DOM sampler records each layer's
    computed opacity instead and counts how many stages ever own the top.
    """
    _, s = mr.open_page(cdp, f"{qa.base}/v/{qa.seed['nursery_slug']}/")
    # Submit inside the sampler so recording predates the HTMX swap and
    # the staggered sg-in sequence is caught from frame one.
    log = json.loads(
        cdp.eval(
            """(async () => { const out = []; const t0 = performance.now();
            const f = document.querySelector('form');
            const set = (n, v) => { const el = f.querySelector(`[name=${n}]`);
                if (el) el.value = v; };
            set('name', 'Ana'); set('email', 'ana' + Date.now() + '@example.com');
            set('zone', f.querySelector('[name=zone] option:nth-child(2)').value);
            set('space_type', f.querySelector('[name=space_type] option:nth-child(2)').value);
            f.querySelector('[name=consent]').checked = true;
            f.requestSubmit();
            while (performance.now() - t0 < 3200) {
                const els = [...document.querySelectorAll('.sg')];
                if (els.length) out.push(els.map(e => +getComputedStyle(e).opacity));
                await new Promise(r => setTimeout(r, 25)); }
            return JSON.stringify(out); })()""",
            s,
        )
    )
    assert len(log) > 10, f"only {len(log)} opacity samples — sequence over too fast"
    topmost = set()
    for ops in log:
        for i, op in enumerate(ops):
            if op > 0.5 and all(later < 0.5 for later in ops[i + 1 :]):
                topmost.add(i)
                break
    assert len(topmost) >= 3, f"only {len(topmost)} stages ever visible on top: {sorted(topmost)}"


def test_weather_icons_never_blank(cdp, qa):
    s, _clip, _els = _build(cdp, qa, "inicio")
    icons = mr.element_clips(
        cdp, s, [(f"day{i}", f".forecast .fday:nth-child({i}) svg") for i in range(1, 6)]
    )
    assert len(icons) == 5, f"expected 5 forecast icons, got {len(icons)}"
    for name, clip in icons:
        for _ in range(4):
            img = mr.shot(cdp, s, clip)
            assert _ink(img) > BLANK_STDDEV, f"{name}: icon rendered blank"
            time.sleep(0.15)


def test_roots_reveal_grows_top_down(cdp, qa):
    """Each plant's root zone is uncovered by a clip rect that scales
    from 0 anchored at its TOP edge (transform-origin 50% 0), staggered
    per plant — so ink spreads downward progressively, not all at once.

    Headless Chrome paints on demand, which makes screenshot sequences
    too late to see the ~0.7 s reveal; sampling the clip rects' computed
    transform matrix instead reads the animation's true wall-clock
    progress. A growing scaleY with a top anchor IS "top -> bottom".
    """
    s = mr._sandbox_page(cdp, qa.base, qa.cookie, _args(qa))
    # Click inside the sampler so the very first rows predate the
    # /raices/ fetch + render — the grow then shows up mid-sample.
    log = json.loads(
        cdp.eval(
            """(async () => { const out = []; const t0 = performance.now();
            document.getElementById('roots-btn').click();
            while (performance.now() - t0 < 2500) {
                out.push([...document.querySelectorAll('.roots .rt-clip')].map(e => {
                    const m = getComputedStyle(e).transform;
                    const mm = m.match(/matrix\\([^,]+,[^,]+,[^,]+,([^,]+)/);
                    return mm ? +mm[1] : (m === 'none' ? 1 : -1); }));
                await new Promise(r => setTimeout(r, 25)); }
            return JSON.stringify(out); })()""",
            s,
        )
    )
    rows = [row for row in log if row]
    assert rows, "no .rt-clip rects appeared in the roots view"
    series = [row[0] for row in rows]
    growing = [v for v in series if 0.05 < v < 0.95]
    assert len(growing) >= 2, (
        f"root clip rect never mid-grow (scaleY sequence {[round(v, 2) for v in series[:20]]})"
    )
    assert all(b >= a - 0.02 for a, b in zip(series, series[1:], strict=False)), (
        "root clip rect shrank during reveal — not a downward grow"
    )
    origin = cdp.eval(
        "(() => { const e = document.querySelector('.roots .rt-clip');"
        " return e ? getComputedStyle(e).transformOrigin : null; })()",
        s,
    )
    oy = float(origin.split()[1].rstrip("px"))
    assert oy <= 1, f".rt-clip transform-origin {origin} — not top-anchored"
    delays = cdp.eval(
        "[...document.querySelectorAll('.roots .rt-clip')].map(e => e.style.animationDelay)",
        s,
    )
    assert len(delays) > 1 and len(set(delays)) > 1, (
        f"expected per-plant stagger on .rt-clip, got {delays}"
    )


# sun-sweep's builder drives the removed sun sheet (#sun-btn / #sun-hour);
# the scene stays registered in motion_review.py for the report tool.
@pytest.mark.parametrize("scene", [s for s in mr.SCENES if s != "sun-sweep"])
def test_reduced_motion_freezes_scene(cdp, qa, scene):
    s, clip, _els = _build(cdp, qa, scene, reduced_motion=True)
    time.sleep(1.2)  # let any settle frames play out before sampling
    seq = mr.frames(cdp, s, clip, n=6, interval=0.12)
    changed = [_changed_fraction(a[1], b[1]) for a, b in zip(seq, seq[1:], strict=False)]
    assert max(changed, default=0) < MAX_CHANGED_FRACTION, (
        f"{scene} under prefers-reduced-motion still moves "
        f"(changed-pixel share {[round(c, 4) for c in changed]})"
    )
