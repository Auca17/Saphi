"""E2E journeys over the CDP harness (``-m browser``).

Each journey drives a real headless-Chrome tab against the seeded dev
server and asserts visible outcomes plus a clean console (the error trap
collects uncaught errors, rejections and ``console.error`` calls).

Journeys:
1. QR visit -> waitlist signup -> success.
2. Email-code login -> 3-step onboarding -> sandbox with 3 plants.
   Needs a server we spawned (the code arrives over the console email
   backend, i.e. its stdout) — skipped against a reused one.
3. Drag a plant onto a neighbour -> issue count grows -> undo restores.
4. "Ver raíces" toggles the cross-section on and back off.
5. Harvest log on the seeded harvest space.
6. Share link -> public page loads logged out -> revoke -> 404.
7. Offline: a visited page renders from the service-worker cache.
"""

import json
import re
import time

import browser_harness as bh
import motion_review as mr
import pytest

pytestmark = pytest.mark.browser


def _tap_js(cdp, s, selector):
    """Click an element the way the app expects (real press for .pl, .click() elsewhere)."""
    return cdp.eval(
        f"""(() => {{ const e = document.querySelector({json.dumps(selector)});
        if (!e) return false; e.click(); return true; }})()""",
        s,
    )


def _center(cdp, s, selector):
    pt = mr._el_center(cdp, s, selector)
    assert pt, f"missing {selector}"
    return pt


def _mouse(cdp, s, kind, x, y, button="none", clicks=0):
    mr._mouse(cdp, s, kind, x, y, button, clicks)


def _no_errors(cdp, s, journey):
    errs = bh.page_errors(cdp, s)
    assert not errs, f"{journey}: page console errors {errs}"


def test_j1_qr_waitlist_success(cdp, qa):
    target, s = bh.open_tab(cdp, qa.url(f"/v/{qa.seed['nursery_slug']}/"))
    try:
        bh.wait_true(cdp, s, "!!document.querySelector('form')", msg="no waitlist form")
        mr.submit_signup(cdp, s)
        bh.wait_true(cdp, s, "!!document.querySelector('.success')", msg="no .success block")
        shown = cdp.eval(
            "(() => { const e = document.querySelector('.success');"
            " return e && e.offsetParent !== null && e.textContent.trim().length > 0; })()",
            s,
        )
        assert shown, "success block not visible"
        _no_errors(cdp, s, "j1")
    finally:
        bh.close_tab(cdp, target)


def test_j2_code_login_onboarding_sandbox(cdp, qa):
    if not qa.server.own:
        pytest.skip("login code is read from the spawned server's stdout")
    email = f"qa-journey2-{int(time.time())}@saphi.test"
    target, s = bh.open_tab(cdp, qa.url("/entrar/"))
    try:
        bh.wait_true(cdp, s, "!!document.querySelector('input[name=email]')")
        # the console email backend prints the code to the dev server's
        # stdout — mark before the POST so the mail lands after it
        marker = len(qa.server.stdout)
        cdp.eval(
            f"""(() => {{ const f = document.querySelector('form');
            f.querySelector('input[name=email]').value = {json.dumps(email)};
            f.requestSubmit(); return true; }})()""",
            s,
        )
        bh.wait_true(cdp, s, "!!document.querySelector('input[name=code]')", msg="no code form")

        deadline = time.monotonic() + 10
        code = None
        while time.monotonic() < deadline and code is None:
            mail = qa.server.console_mail_since(marker)
            m = re.search(r"^\s*(\d{6})\s*$", mail, re.MULTILINE)
            if m:
                code = m.group(1)
            else:
                time.sleep(0.3)
        assert code, "login code never reached server stdout"

        cdp.eval(
            f"""(() => {{ const f = document.querySelector('form');
            f.querySelector('input[name=code]').value = '{code}';
            f.requestSubmit(); return true; }})()""",
            s,
        )
        # a fresh user lands on the guide (onboarding middleware)
        bh.wait_true(
            cdp,
            s,
            "location.pathname.startsWith('/guia/') && !!document.querySelector('#id_zone')",
            10,
            "did not land on /guia/",
        )

        cdp.eval(
            """(() => { const sel = document.querySelector('#id_zone');
            sel.value = sel.options[1].value;
            document.querySelector('#step-form').requestSubmit(); return true; })()""",
            s,
        )
        bh.wait_true(cdp, s, "!!document.querySelector('input[name=type]')", 10, "no space step")
        cdp.eval(
            """(() => { document.querySelector('input[name=type]').click();
            document.querySelector('#step-form').requestSubmit(); return true; })()""",
            s,
        )
        bh.wait_true(cdp, s, "!!document.querySelector('input[name=plants]')", 10, "no plants step")
        cdp.eval(
            """(() => { const boxes = document.querySelectorAll('input[name=plants]');
            boxes.forEach((b, i) => { b.checked = i < 3; });
            document.querySelector('#step-form').requestSubmit(); return true; })()""",
            s,
        )
        bh.wait_true(
            cdp,
            s,
            "location.pathname.startsWith('/espacios/') && !!document.querySelector('#stage svg')",
            10,
            "did not land in the sandbox",
        )
        plants = cdp.eval("document.querySelectorAll('#stage svg .pl').length", s)
        assert plants == 3, f"expected 3 plants in the sandbox, got {plants}"
        _no_errors(cdp, s, "j2")
    finally:
        bh.close_tab(cdp, target)


def _issue_count(cdp, s):
    """Problem count rendered in the stats card (sandbox.js is a module —
    its internals aren't evaluable, the DOM is the contract)."""
    return int(
        cdp.eval(
            "parseInt(document.querySelector('[data-act=issues] .value').textContent)",
            s,
        )
    )


def _drag_first_onto_second(cdp, s):
    """Drag plant marker[0] onto marker[1]'s center; returns the origin point."""
    a = _center(cdp, s, "#stage svg .pl")
    b = cdp.eval(
        """(() => { const e = document.querySelectorAll('#stage svg .pl')[1];
        const r = e.getBoundingClientRect();
        return {x: r.x + r.width / 2, y: r.y + r.height / 2}; })()""",
        s,
    )
    _mouse(cdp, s, "mousePressed", a["x"], a["y"], "left", 1)
    for i in range(1, 9):
        _mouse(
            cdp,
            s,
            "mouseMoved",
            a["x"] + (b["x"] - a["x"]) * i / 8,
            a["y"] + (b["y"] - a["y"]) * i / 8,
        )
        time.sleep(0.03)
    _mouse(cdp, s, "mouseReleased", b["x"], b["y"], "left", 1)
    bh.wait_true(cdp, s, "!document.querySelector('#undo-btn').disabled", 8, "drag did not commit")
    return a


def test_j3_drag_updates_issues(cdp, qa):
    target, s = bh.open_tab(cdp, qa.url(f"/espacios/{qa.seed['garden_pk']}/"), cookie=qa.cookie)
    try:
        mr.dismiss_coach(cdp, s)
        bh.wait_true(cdp, s, "!!document.querySelector('#stage svg .pl')")
        bh.wait_true(cdp, s, "!!document.querySelector('[data-act=issues] .value')")
        before = _issue_count(cdp, s)
        n_plants = cdp.eval("document.querySelectorAll('#stage svg .pl').length", s)
        assert n_plants >= 2, "seeded garden needs >= 2 plants for a collision drag"

        _drag_first_onto_second(cdp, s)
        # undo arms at drop; the issues card re-renders when the PATCH
        # round-trip returns — wait for the count to actually change
        bh.wait_true(
            cdp,
            s,
            f"document.querySelector('[data-act=issues] .value').textContent !== '{before}'",
            8,
            "issues card never updated after the drag",
        )
        after = _issue_count(cdp, s)
        assert after > before, (
            f"dropping a plant on its neighbour did not raise issues ({before} -> {after})"
        )
        _no_errors(cdp, s, "j3")
    finally:
        bh.close_tab(cdp, target)


@pytest.mark.xfail(
    strict=True,
    reason=(
        "BUG-undo-count-null: undo PATCHes the full placement snapshot "
        "(sandbox.js:141 api(`/plantas/{uid}/`, 'PATCH', h.before)); "
        "plants without a count send `count: null`, which hits `int(None)` "
        "in apps/spaces/api.py::_placement_fields (the "
        "`int(v) if key in ('pot','count')` branch — `pot` has a null "
        "guard, `count` does not) -> 500 -> restore() re-arms undo while "
        "the toast still says 'Cambio deshecho'."
    ),
)
def test_j3_undo_restores(cdp, qa):
    target, s = bh.open_tab(cdp, qa.url(f"/espacios/{qa.seed['garden_pk']}/"), cookie=qa.cookie)
    try:
        mr.dismiss_coach(cdp, s)
        bh.wait_true(cdp, s, "!!document.querySelector('#stage svg .pl')")
        bh.wait_true(cdp, s, "!!document.querySelector('[data-act=issues] .value')")
        before = _issue_count(cdp, s)
        origin = _drag_first_onto_second(cdp, s)
        bh.wait_true(
            cdp,
            s,
            f"document.querySelector('[data-act=issues] .value').textContent !== '{before}'",
            8,
            "issues card never updated after the drag",
        )

        assert _tap_js(cdp, s, "#undo-btn"), "undo button missing"
        bh.wait_true(
            cdp,
            s,
            "parseInt(document.querySelector('[data-act=issues] .value')"
            f".textContent) === {before}",
            8,
            "undo did not restore issues",
        )
        bh.wait_true(cdp, s, "document.querySelector('#undo-btn').disabled", 4, "undo stayed armed")
        back = _center(cdp, s, "#stage svg .pl")
        assert abs(back["x"] - origin["x"]) < 20 and abs(back["y"] - origin["y"]) < 20, (
            f"undo left the plant at {back}, expected near {origin}"
        )
        _no_errors(cdp, s, "j3-undo")
    finally:
        bh.close_tab(cdp, target)


def test_j4_roots_toggle(cdp, qa):
    target, s = bh.open_tab(cdp, qa.url(f"/espacios/{qa.seed['garden_pk']}/"), cookie=qa.cookie)
    try:
        mr.dismiss_coach(cdp, s)
        bh.wait_true(cdp, s, "!!document.querySelector('#stage svg')")
        assert _tap_js(cdp, s, "#roots-btn"), "roots button missing"
        bh.wait_true(
            cdp, s, '!!document.querySelector("#stage .roots")', 8, "roots view never came"
        )
        assert cdp.eval("document.querySelectorAll('.roots .rt').length", s) >= 1, (
            "roots view shows no plants"
        )
        assert _tap_js(cdp, s, "#roots-btn")
        bh.wait_true(
            cdp, s, '!document.querySelector("#stage .roots")', 8, "roots view did not close"
        )
        _no_errors(cdp, s, "j4")
    finally:
        bh.close_tab(cdp, target)


def test_j5_harvest_log(cdp, qa):
    target, s = bh.open_tab(cdp, qa.url(f"/espacios/{qa.seed['harvest_pk']}/"), cookie=qa.cookie)
    try:
        mr.dismiss_coach(cdp, s)
        bh.wait_true(cdp, s, "!!document.querySelector('#stage svg .pl')")
        # .pl opens the sheet on a real press
        pt = _center(cdp, s, "#stage svg .pl")
        _mouse(cdp, s, "mousePressed", pt["x"], pt["y"], "left", 1)
        _mouse(cdp, s, "mouseReleased", pt["x"], pt["y"], "left", 1)
        bh.wait_true(cdp, s, "!!document.querySelector('#sheet.open')", 8, "sheet did not open")
        rows_before = cdp.eval("document.querySelectorAll('#harvest-box .row').length", s)
        assert _tap_js(cdp, s, "[data-act=harvest-form]"), "no 'Registrar cosecha' button"
        bh.wait_true(
            cdp, s, "!!document.querySelector('#hv-amount')", 8, "harvest form did not open"
        )
        cdp.eval(
            """(() => { document.querySelector('#hv-amount').value = '4';
            document.querySelector('[data-act=harvest-save]').click(); return true; })()""",
            s,
        )
        bh.wait_true(
            cdp,
            s,
            f"document.querySelectorAll('#harvest-box .row').length === {rows_before + 1}",
            8,
            "harvest entry did not appear",
        )
        _no_errors(cdp, s, "j5")
    finally:
        bh.close_tab(cdp, target)


def test_j6_share_public_revoke(cdp, qa):
    target, s = bh.open_tab(cdp, qa.url(f"/espacios/{qa.seed['garden_pk']}/"), cookie=qa.cookie)
    pub = None
    try:
        mr.dismiss_coach(cdp, s)
        assert _tap_js(cdp, s, "[data-share]"), "no Compartir button"
        bh.wait_true(
            cdp, s, "!!document.querySelector('#share-sheet.open')", 8, "sheet did not open"
        )
        bh.wait_true(
            cdp,
            s,
            "!!document.querySelector('#share-body a[download]')",
            8,
            "share link never rendered",
        )
        url = cdp.eval(
            "document.querySelector('#share-body a[download]').href.replace(/postal\\.png$/, '')",
            s,
        )
        assert "/p/" in url, f"bad share url: {url}"
        _no_errors(cdp, s, "j6-share")

        # logged-out tab: the public page renders
        pub, ps = bh.open_tab(cdp, url)
        try:
            bh.wait_true(
                cdp, ps, "!!document.querySelector('.share-plan')", 8, "public plan missing"
            )
            authed = cdp.eval("!!document.querySelector('a[href=\"/perfil/\"]')", ps)
            assert not authed, "public page renders the authed chrome"
        finally:
            bh.close_tab(cdp, pub)
            pub = None

        # revoke, then the public URL 404s
        revoke = qa.url(f"/api/espacios/{qa.seed['garden_pk']}/compartir/revocar/")
        status = cdp.eval(
            f"""fetch({json.dumps(revoke)}, {{method: 'POST', headers: {{
                'X-CSRFToken': document.querySelector('meta[name=csrf]').content }}}})
                .then(r => r.status)""",
            s,
        )
        assert status == 200, f"revoke returned {status}"
        gone = cdp.eval(f"fetch({json.dumps(url)}).then(r => r.status)", s)
        assert gone == 404, f"public page after revoke: {gone}, expected 404"
        _no_errors(cdp, s, "j6")
    finally:
        bh.close_tab(cdp, target)
        if pub is not None:
            bh.close_tab(cdp, pub)


def test_j7_offline_cached_page(cdp, qa):
    target, s = bh.open_tab(cdp, qa.url("/inicio/"), cookie=qa.cookie)
    try:
        bh.wait_true(cdp, s, "!!document.querySelector('.forecast')", 8, "inicio did not render")
        bh.wait_true(
            cdp,
            s,
            "navigator.serviceWorker && !!navigator.serviceWorker.controller",
            10,
            "service worker never took control",
        )
        # The first navigation ran before the SW claimed this client, so
        # it never passed through the fetch handler and nothing is cached.
        # One online reload puts the page copy into the SW cache.
        cdp.call("Page.navigate", {"url": qa.url("/inicio/")}, s)
        bh.wait_true(cdp, s, "!!document.querySelector('.forecast')", 10, "inicio did not reload")
        time.sleep(0.5)  # let the cache.put() promise settle
        cdp.call(
            "Network.emulateNetworkConditions",
            {"offline": True, "latency": 0, "downloadThroughput": -1, "uploadThroughput": -1},
            s,
        )
        cdp.call("Page.navigate", {"url": qa.url("/inicio/")}, s)
        bh.wait_true(cdp, s, 'document.readyState === "complete"')
        bh.wait_true(
            cdp,
            s,
            "!!document.querySelector('.forecast')",
            10,
            "inicio did not render from the SW cache",
        )
        # base.html carries a hidden "Estás sin conexión" banner in every
        # page, so the friendly fallback is identified by its title instead.
        is_fallback = cdp.eval('document.title.startsWith("Sin conexión")', s)
        assert not is_fallback, "rendered the offline fallback, not the cached page"
        _no_errors(cdp, s, "j7")
    finally:
        try:
            cdp.call(
                "Network.emulateNetworkConditions",
                {"offline": False, "latency": 0, "downloadThroughput": -1, "uploadThroughput": -1},
                s,
            )
        finally:
            bh.close_tab(cdp, target)
