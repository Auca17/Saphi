"""Sandbox micro-motion: drop settle puff, badge pop-once.

Grep-based pins on static/js/sandbox.js + static/css/sandbox.css: the JS
emits the markup hooks, the CSS owns the keyframes (transform/opacity
only — layout properties are pinned separately in the P4 guard).
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "static/js/sandbox.js").read_text(encoding="utf-8")
CSS = (ROOT / "static/css/sandbox.css").read_text(encoding="utf-8")


def _keyframes(name):
    m = re.search(rf"@keyframes {name}\s*\{{(.*?)\n\}}", CSS, re.S)
    assert m, f"sandbox.css: @keyframes {name} missing"
    return m.group(1)


class TestSettlePuff:
    def test_drop_emits_puff_dots(self):
        """A dropped plant gets 6-8 fading soil specks at its base."""
        m = re.search(r'settleUid === p\.uid[\s\S]{0,800}?class="puff"', JS)
        assert m, "sandbox.js never emits .puff for the settled plant"
        assert re.search(r'class="pd"', JS), "puff markup has no .pd dots"
        dots = re.search(r"PUFF_DOTS\s*=\s*\[([\s\S]*?)\];", JS)
        assert dots, "sandbox.js should define a PUFF_DOTS speck table"
        n = len(re.findall(r"\[", dots.group(1)))
        assert 6 <= n <= 8, f"puff should emit 6-8 specks, found {n}"

    def test_puff_specks_drift_outward_and_up(self):
        """Each speck carries its own --dx/--dy drift so the puff bursts
        outward instead of rising in a single column."""
        assert re.search(r"--dx", JS) and re.search(r"--dy", JS), (
            "puff specks need per-speck --dx/--dy drift vars"
        )
        body = _keyframes("puffDot")
        assert "var(--dx)" in body and "var(--dy)" in body

    def test_puff_soil_color(self):
        m = re.search(r"\.pl\.settle \.puff \.pd\s*\{[^}]*\}", CSS)
        assert m and "var(--soil)" in m.group(0), "puff specks should be soil-colored"

    def test_puff_keyframes_fade_and_drift(self):
        body = _keyframes("puffDot")
        assert "opacity" in body
        assert "transform" in body
        assert ".pl.settle .puff" in CSS
        m = re.search(r"animation:\s*puffDot\s+([\d.]+)s", CSS)
        assert m and 0.4 <= float(m.group(1)) <= 0.55, "puff should last ~450 ms"

    def test_puff_animates_once(self):
        m = re.search(r"animation:\s*puffDot[^;}]*", CSS)
        assert m and "forwards" in m.group(0), "puff must end invisible (forwards), not loop"

    def test_squash_and_settle(self):
        """The marker itself squashes 1.08 -> 0.96 -> 1 over ~320 ms,
        anchored at its base so it lands instead of teleporting."""
        m = re.search(r"animation:\s*settle\s+([\d.]+)s", CSS)
        assert m and 0.25 <= float(m.group(1)) <= 0.4, "settle should last ~320 ms"
        body = _keyframes("settle")
        assert re.search(r"scale\(\s*1\.0[5-9]", body), "settle should start oversize"
        assert re.search(r"scale\([^)]*\.9[0-9]", body), "settle should squash below 1"
        origin = re.search(r"\.pl\.settle \.pl-b\s*\{[^}]*transform-origin:\s*[^;}]+", CSS)
        assert origin and "100%" in origin.group(0), (
            "settle transform-origin should be the marker's base"
        )

    def test_settle_survives_the_patch_redraw(self):
        """applyResponse re-renders ~100 ms after the drop; the puff/settle
        must re-emit with a negative animation-delay (settleAt) so the
        animation continues instead of being cut or restarted."""
        assert "settleAt" in JS, "no settleAt timestamp: redraws cut the drop animation"
        assert re.search(r"animation-delay:\s*\$\{", JS), (
            "re-emitted specks should carry a negative animation-delay"
        )

    def test_only_real_drops_settle(self):
        """Tap (no move) opens the plant sheet without a settle; only the
        pointer-move commit path may set settleUid."""
        for m in re.finditer(r"settleUid\s*=", JS):
            ctx = JS[max(0, m.start() - 400) : m.start()]
            assert "openPlant" not in ctx[-80:], "tap path must not emit a settle"


class TestBadgePopOnce:
    def test_badge_marks_only_new_flags(self):
        """.pop goes on a flag badge only the first time it appears;
        a seen-set keyed by uid prevents a pop on every redraw."""
        assert re.search(r"class=\"flag-badge[^\"]*\"", JS) or "flag-badge" in JS
        assert "seenBadges" in JS, "no seen-set: badge would pop every redraw"
        assert re.search(r"pop", JS)

    def test_badge_pop_keyframes(self):
        body = _keyframes("badgePop")
        assert "transform" in body and "opacity" in body


class TestBadgePlacement:
    def test_badge_sits_outside_the_footprint(self):
        """The badge rides the footprint's top-right edge pushed outward
        (edge point + a fraction of the badge radius), so it never lands
        on the marker or the plant's own label."""
        assert "BADGE_R" in JS
        assert re.search(r"p\.sx / 2\) \* 0\.72 \+ BADGE_R", JS), (
            "badge x should be the ellipse edge point pushed outward"
        )
        assert re.search(r"p\.sy / 2\) \* 0\.72 - BADGE_R", JS), (
            "badge y should be pushed above the ellipse edge"
        )

    def test_labels_avoid_badge_boxes(self):
        """The label collision pass must consult the emitted badge boxes —
        badges were recorded (badges.push) and each candidate row is
        rejected while its label box intersects a badge (hitBadge)."""
        assert "badges.push" in JS, "badge boxes are not collected for the label pass"
        assert "hitBadge" in JS, "label placement never checks badge boxes"
        assert re.search(r"hitBadge\([^)]*rowY", JS), "hitBadge should gate label rows"


class TestIssueResolved:
    def test_resolved_flags_are_diffed(self):
        """applyResponse must diff uid->severity flags before/after each
        mutation so a resolved issue can cue the user."""
        assert "flagMap" in JS, "no flagMap helper: flags can't be diffed"
        assert "resolvedUids" in JS, "no resolvedUids set for the resolve cue"

    def test_resolve_markup_emitted(self):
        """A resolved plant emits a shrinking badge (.bye) plus a green
        check sparkle (.spark) at the badge spot."""
        for cls in ('class="resolved"', 'class="bye"', 'class="spark"'):
            assert cls in JS, f"sandbox.js never emits {cls}"

    def test_resolve_keyframes(self):
        for name in ("badgeBye", "sparkIn"):
            body = _keyframes(name)
            assert "transform" in body and "opacity" in body
        assert re.search(r"animation:\s*badgeBye[^;}]*forwards", CSS), (
            "the old badge must shrink away and stay gone"
        )


class TestDragLiftRing:
    def test_lift_scales_and_shadows_marker(self):
        m = re.search(r"\.pl\.lift \.pl-b\s*\{[^}]*\}", CSS)
        assert m and "scale(1.04)" in m.group(0) and "drop-shadow" in m.group(0)

    def test_footprint_ring_follows_the_drag(self):
        """While dragging, a dashed ring at real adult size tracks the
        finger so the beginner sees the space the plant will take."""
        assert '"drag-ring"' in JS or "drag-ring" in JS, "no footprint ring emitted during drag"
        assert re.search(r'createElementNS\([^)]*"ellipse"\)', JS), (
            "the ring should be a live ellipse updated on pointermove"
        )
        assert re.search(r"ring\.setAttribute\(\"rx\", p\.sx / 2\)", JS), (
            "ring must use the plant's real adult size"
        )
        m = re.search(r"\.drag-ring\s*\{[^}]*\}", CSS)
        assert m and "dasharray" in m.group(0), "ring should read as a dashed outline"

    def test_ring_removed_on_drop(self):
        assert re.search(r"ring\?\.remove\(\)|ring\.remove\(\)", JS), (
            "the ring must be removed when the drag ends"
        )


class TestPlantIn:
    def test_planted_class_on_the_marker(self):
        """A plant added from the catalog sheet 'plants itself': the
        marker node gets .planted so it grows from a seed dot."""
        assert re.search(r'classList\.add\("planted"\)', JS)
        assert re.search(r"\.pl\.planted \.pl-b\s*\{[^}]*animation:\s*plantIn", CSS)

    def test_plant_in_keyframes(self):
        body = _keyframes("plantIn")
        assert "transform" in body and "opacity" in body
        m = re.search(r"animation:\s*plantIn\s+([\d.]+)s", CSS)
        assert m and 0.3 <= float(m.group(1)) <= 0.5, "plant-in should last ~400 ms"

    def test_reduced_motion_skips_plant_in(self):
        m = re.search(r"if\s*\(!reduceMotion\(\)\)[\s\S]{0,120}classList\.add\(\"planted\"\)", JS)
        assert m, "plant-in must be skipped under prefers-reduced-motion"


class TestRootsReveal:
    def test_clip_reveal_emitted_per_plant(self):
        """Roots grow downward progressively: each plant's root fragment
        is wrapped in a clipPath whose cover rect reveals top→bottom."""
        assert re.search(r'clipPath id="rc\$\{it\.uid\}"', JS), "no per-plant clipPath"
        assert re.search(r'class="rt-clip"', JS), "clipPath must use the .rt-clip rect"
        assert re.search(r'clip-path="url\(#rc\$\{it\.uid\}\)"', JS), (
            "the root fragment group must reference its clip"
        )

    def test_reveal_keyframes_top_down(self):
        body = _keyframes("rootreveal")
        assert "scaleY" in body and "transform" in body
        m = re.search(
            r"\.roots\.reveal \.rt-clip\s*\{[^}]*animation:\s*rootreveal\s+([\d.]+)s", CSS
        )
        assert m and 0.55 <= float(m.group(1)) <= 0.9, "reveal should last ~700 ms"
        assert re.search(r"\.rt-clip\s*\{[^}]*transform-origin:\s*50% 0", CSS), (
            "the clip must grow from the soil line down (origin top)"
        )

    def test_staggered_per_plant(self):
        assert re.search(r'class="rt-clip"[^>]*animation-delay:\$\{idx \* \d+\}ms', JS), (
            "each plant's reveal should be staggered"
        )

    def test_reduced_motion_skips_reveal(self):
        """Existing guard: .reveal is dropped under reduced motion, and
        without it .rt-clip carries no animation (full clip = shown)."""
        assert 'classList.remove("reveal")' in JS


class TestRootsLayerLabels:
    def test_layer_names_leave_the_root_plot(self):
        """Soil-layer names (tierra vegetal, subsuelo, caliche…) sit rotated
        in the right margin, outside the root plot — a rhizome crossing the
        right edge (menta) must never cross a label."""
        m = re.search(r'class="layer-name"[^>]*/?>', JS)
        assert m, "roots view no longer emits .layer-name labels"
        assert re.search(r'class="layer-name"[^>]*rotate\(-90', JS), (
            "layer names should be rotated -90° into the margin"
        )
        assert re.search(r'layer-name[^>]*x="\$\{axisL \+ plotW \+', JS), (
            "layer name anchors must sit right of the root plot (plotW)"
        )

    def test_right_margin_reserved_for_labels(self):
        """padR reserves room for the rotated annotations so they never
        share ink with the plot."""
        m = re.search(r"padR\s*=\s*(\d+)", JS)
        assert m and int(m.group(1)) >= 10, "right margin must fit a rotated 9px label (>=10px)"


class TestMotionReviewScenes:
    SCRIPT = (ROOT / "scripts/motion_review.py").read_text(encoding="utf-8")

    def test_sandbox_scenes_registered(self):
        for key in (
            '"sandbox-drop"',
            '"sandbox-add"',
            '"roots-reveal"',
            '"sun-sweep"',
            '"water-drop"',
            '"pair-draw"',
        ):
            assert key in self.SCRIPT, f"motion_review.py missing scene {key}"

    def test_sandbox_scenes_dismiss_coach(self):
        """Every sandbox scene goes through _sandbox_page, which dismisses
        the first-run coach mark before interacting."""
        assert "dismiss_coach" in self.SCRIPT
        for fn in (
            "scene_sandbox_drop",
            "scene_sandbox_add",
            "scene_roots_reveal",
            "scene_sun_sweep",
            "scene_water_drop",
            "scene_pair_draw",
        ):
            body = re.search(rf"def {fn}\(.*?\n(?:.*\n)*?    return", self.SCRIPT)
            assert body and "_sandbox_page" in body.group(0), fn

    def test_drop_scene_samples_at_30ms_or_finer(self):
        """The squash + puff run ~620 ms; frames at >30 ms gaps blur the
        read — the contact sheet must sample at 30 ms or finer."""
        m = re.search(r'"sandbox-drop":\s*\([^)]*?(\d+),\s*([\d.]+),\s*(\d+)\)', self.SCRIPT)
        assert m, "sandbox-drop scene tuple not found"
        n_frames, interval = int(m.group(1)), float(m.group(2))
        assert interval <= 0.03, f"drop scene samples every {interval}s, want <=0.03s"
        assert n_frames * interval >= 0.6, "frame window should cover the whole settle"


class TestSunShadows:
    def test_shadows_follow_the_sun(self):
        """Shadows are directional: a per-plant ellipse offset along the
        shadow vector (sun azimuth + 180°), tagged by uid so the sheet can
        re-aim them live without a full redraw."""
        assert "sunPos" in JS, "no solar position model in the client"
        assert re.search(r'class="shade"[^>]*data-uid', JS)
        assert "updateShade" in JS, "no live shadow updater for the hour sweep"

    def test_noon_default(self):
        """Planning defaults to the noon shadow the copy already explains."""
        assert re.search(r"sunHour\s*=\s*12", JS)


class TestIssueRings:
    def test_flagged_plants_get_a_breathing_ring(self):
        assert re.search(r'class="breathe"', JS)
        body = _keyframes("breathe")
        assert "transform" in body and "opacity" in body
        m = re.search(r"animation:\s*breathe\s+([\d.]+)s", CSS)
        assert m and 2 <= float(m.group(1)) <= 5, "breathing should be a slow pulse"

    def test_ring_only_when_flagged(self):
        m = re.search(r'class="breathe"[\s\S]{0,200}', JS)
        ctx = JS[max(0, m.start() - 400) : m.start()]
        assert "flag" in ctx, "breathe ring must be emitted only for flagged plants"


class TestPairLinesDrawThemselves:
    def test_new_pairs_reveal_via_clip(self):
        assert "pair-clip" in JS and "pairIn" in CSS
        assert "seenPairs" in JS, "pair lines must draw only the first time"

    def test_clip_animates_transform_only(self):
        body = _keyframes("pairIn")
        assert "transform" in body


class TestSheetGrabSnap:
    SHARE = (ROOT / "static/js/share.js").read_text(encoding="utf-8")
    SHARE_CSS = (ROOT / "static/css/share.css").read_text(encoding="utf-8")

    def test_grab_handle_is_draggable(self):
        """The .grab pill is the sheet's drag affordance: touch-action:none
        (pointer events alone don't suppress scrolling), a grab cursor and
        pointer capture so the move stream survives past the handle."""
        assert re.search(r"\.sheet \.grab\s*\{[^}]*touch-action:\s*none", CSS)
        assert re.search(r"\.sheet \.grab\s*\{[^}]*cursor:\s*grab", CSS)
        assert "setPointerCapture" in JS
        assert "setPointerCapture" in self.SHARE, "share sheet grab must drag too"

    def test_grab_hit_area_is_a_touch_target(self):
        """The visible pill is 5 px but the tappable strip must be a real
        thumb target (>= 24 px tall)."""
        m = re.search(r"\.sheet \.grab\s*\{([^}]*)\}", CSS)
        h = re.search(r"height:\s*(\d+)px", m.group(1)) if m else None
        assert h and int(h.group(1)) >= 24, "grab hit area must be thumb-sized"

    def test_two_snap_points(self):
        """Peek (natural content height) and .full (~84%) snap points."""
        assert re.search(r"\.sheet\.full\s*\{[^}]*height:\s*84%", CSS)
        assert 'classList.add("full")' in JS
        assert 'classList.remove("full")' in JS

    def test_pull_down_past_threshold_closes(self):
        """A downward pull released beyond the dismiss threshold routes
        through the normal close path (scrim/focus cleanup included)."""
        assert re.search(r"dy\s*>[^;\n]*\{[^}]*closeSheet\(\)", JS), (
            "no pull-down dismiss threshold wired to closeSheet()"
        )

    def test_drag_disables_the_snap_transition(self):
        """While the finger is down the sheet tracks 1:1 — transitions off."""
        assert re.search(r"\.sheet\.dragging\s*\{[^}]*transition:\s*none", CSS)
        assert 'classList.add("dragging")' in JS

    def test_share_sheet_matches(self):
        """The injected share sheet gets the same snap points + drag-off
        transition kill."""
        assert re.search(r"#share-sheet\.full\s*\{[^}]*height:\s*84%", self.SHARE_CSS)
        assert re.search(r"#share-sheet\.dragging\s*\{[^}]*transition:\s*none", self.SHARE_CSS)
        assert 'classList.add("full")' in self.SHARE


class TestViewTransition:
    def test_view_switch_is_a_camera_tilt(self):
        """top -> roots tips the bed like a camera dropping to the soil
        line: the stage rotates on a perspective rotateX hinged at the
        bottom edge, then the new view swings up from the fold."""
        assert "switchView" in JS, "view switching is still an instant swap"
        assert re.search(r"perspective\(\d+px\)", JS), "no perspective on the tilt"
        assert "rotateX" in JS, "no rotateX on the tilt"
        assert re.search(r"50% 100%", JS), "the tilt must hinge at the soil line (bottom edge)"

    def test_crossfade_fallback(self):
        """Where 3D transforms or WAAPI are missing (or reduced motion is
        on) the same switch degrades to a clean opacity cross-fade."""
        assert "CSS.supports" in JS, "no feature check for the tilt"
        assert re.search(r"\{ opacity: 1 \}, \{ opacity: 0 \}", JS), (
            "missing fade-out fallback frames"
        )
        assert re.search(r"\{ opacity: 0 \}, \{ opacity: 1 \}", JS), (
            "missing fade-in fallback frames"
        )
        assert re.search(
            r"reduceMotion\(\)[^|&]*\|\|[^|&]*!stage\.animate|!stage\.animate[^|&]*\|\|[^|&]*reduceMotion\(\)",
            JS,
        ), "reduced motion must bypass the tilt entirely"

    def test_roots_button_uses_the_transition(self):
        m = re.search(r'case "roots":[\s\S]{0,80}?switchView\(', JS)
        assert m, "the rail button must route through switchView, not a raw redraw"


class TestWaterDrop:
    def test_tap_sends_a_drop_down_the_column(self):
        """Tapping a root column sends a droplet down the root zone —
        water finding the roots you just touched."""
        assert "waterDrop" in JS, "no water-drop emitter"
        assert re.search(r'"water-drop"', JS), "drop node must be tagged .water-drop"
        assert re.search(r"\.water-drop\s*\{[^}]*pointer-events:\s*none", CSS)
        assert re.search(r'createElementNS\([^)]*"circle"\)', JS), (
            "the drop should be a live svg circle animated by WAAPI"
        )

    def test_reduced_motion_skips_drop(self):
        m = re.search(r"function waterDrop\([^)]*\)\s*\{[\s\S]{0,200}?reduceMotion\(\)", JS)
        assert m, "waterDrop must no-op under prefers-reduced-motion"


class TestRailCraft:
    def test_tool_has_a_pressed_state(self):
        """Every rail button compresses under the thumb — deeper than the
        global .96 press so the rail feels tactile."""
        m = re.search(r"\.tool:active:not\(:disabled\)\s*\{([^}]*)\}", CSS)
        assert m, "no :active pressed state on .tool"
        assert "scale" in m.group(1)

    def test_long_press_shows_a_tooltip(self):
        """aria-labels are invisible on touch — a ~500 ms hold pops a
        .tool-tip bubble next to the button."""
        assert "tool-tip" in JS, "no tooltip emitter on the rail"
        assert re.search(r"\.tool-tip\s*\{[^}]*pointer-events:\s*none", CSS)
        assert re.search(r"pointerdown", JS), "tooltips need a pointerdown timer"
        m = re.search(r"TIP_MS\s*=\s*(\d+)", JS)
        assert m and 300 <= int(m.group(1)) <= 800, "long-press delay should sit near 500 ms"
        assert "contextmenu" in JS, (
            "Android long-press fires contextmenu — the rail must suppress it"
        )

    def test_undo_rewinds_its_icon(self):
        """Undo plays a rewind: the icon counter-rotates while the undo
        request is in flight."""
        assert 'classList.add("rewinding")' in JS
        body = _keyframes("undoRewind")
        assert "rotate" in body
        assert re.search(r"#undo-btn\.rewinding", CSS)


class TestSunArcPanel:
    def test_sun_sheet_has_an_arc_and_hour_slider(self):
        """The Sol sheet shows a small sun arc (horizon + dotted path + a
        sun dot) and an hour slider the beginner can scrub."""
        assert 'id="sun-hour"' in JS, "no hour slider in the sun sheet"
        assert "sun-arc" in JS and 'id="arc-sun"' in JS, "no arc widget"
        assert re.search(r'aria-label="Hora', JS), "slider needs an aria-label"

    def test_slider_drives_the_shadows_live(self):
        """Scrubbing re-aims shadows through updateShade (no full redraw)
        and stops the auto-sweep — the user's hand owns the sun."""
        assert re.search(r'\$\("#sun-hour"\)', JS)
        assert re.search(r'addEventListener\("input"[\s\S]{0,300}?updateShade\(', JS), (
            "slider input must re-aim shadows through updateShade"
        )
        assert re.search(r'addEventListener\("input"[\s\S]{0,300}?stopShadeSweep', JS), (
            "first scrub must stop the sweep"
        )

    def test_arc_dot_tracks_the_hour(self):
        """sunUi(h) moves the dot along the arc (x by cos, y by sin) and
        rewrites the HH:MM label."""
        assert "sunUi" in JS, "no shared sun-widget updater"
        assert re.search(r"Math\.cos\(Math\.PI \* t\)", JS) or re.search(
            r"Math\.cos\(Math\.PI\*t\)", JS
        )
        assert re.search(r"padStart\(2", JS), "hour label should render HH:MM"

    def test_sweep_moves_the_widget_too(self):
        """The day sweep drives the same widget, not just the shadows."""
        assert re.search(r"updateShade\(h\);\s*sunUi\(h\)", JS), (
            "sweep ticks should update shadows AND the arc/slider/label"
        )

    def test_scrubbing_enables_shadows_if_off(self):
        """Dragging the hour while shadows are off turns them on — the
        slider is the feature, not a dead control."""
        m = re.search(r'hour\.addEventListener\("input"[\s\S]{0,400}', JS)
        assert m and "prefs.showShadows = true" in m.group(0)


class TestReducedMotion:
    def test_global_rule_neutralizes_new_keyframes(self):
        """The app.css prefers-reduced-motion block force-shortens every
        animation — the new sandbox keyframes ride under it."""
        app = (ROOT / "static/css/app.css").read_text(encoding="utf-8")
        assert "@media (prefers-reduced-motion: reduce)" in app
        assert re.search(r"animation-duration:\s*\.001ms\s*!important", app)
        assert re.search(r"animation-delay:\s*0s\s*!important", app)
