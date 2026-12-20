"""Mini B revision 1's hood and L-base helpers (enclosure/src/hood_base.py): the hood with its back return frame, the
L-shaped base whose back wall runs in the frame's grooves, the plate bevels, the locking snap, the inlaid labels and the
band holes. The fast tests read the command script; the SolidCraft tests skip without solidcraft-cli."""
import json
import math
import subprocess

import pytest

import encbuild
import hood_base as HB
import shape_layout_b1 as L1
import shape_study as SS
import snapfit
from sclib import REPO, Script

CASE = (51.0, 45.0, 76.0)           # the brief's build case


def _s():
    s = Script("hood-base-test")
    SS.form_params(s)
    HB.hood_params(s)
    return s


def _case(W=CASE[0], D=CASE[1], H=CASE[2], snaps=True, labels=True):
    s = _s()
    HB.hood_and_lbase(s, W, D, H)
    if snaps:
        for side in ("left", "right"):
            HB.lock_snap(s, side, "case_d / 2", "wall + rim_h / 2 + lock_h")
    if labels:
        HB.inlay_labels(s, [("CO2", "case_w / 3", "case_h / 2"), ("PM2.5", "2 * case_w / 3", "case_h / 2")])
    return s


def _features(s):
    return {c["params"]["name"]: c for c in s.commands if c["command"] != "parameters.add" and "name" in c["params"]}


def _sketch_lines(s, name):
    """The polylines (lists of evaluated points) drawn in sketch `name`."""
    out, inside = [], False
    for c in s.commands:
        if c["command"] == "sketch.create":
            inside = c["params"]["name"] == name
        elif c["command"] == "sketch.finish":
            inside = False
        elif inside and c["command"] == "sketch.line":
            out.append([(s.v(x), s.v(y)) for x, y in c["params"]["points"]])
    return out


# --- numbers ---------------------------------------------------------------------------------------

def test_hood_params_values():
    s = _s()
    v = s.v
    assert v("r_plan") == 6.0 and v("r_top") == 4.0 and v("frame_lip") == 1.0
    assert v("groove_d") == 1.2 and v("groove_play") == v("clr_snap") and v("plate_bevel") == 1.0
    assert v("clr_holes") == pytest.approx(v("clr_remove") + 0.5) and v("label_depth") == 0.6
    assert v("reveal") == 0.6
    for n in ("r_top", "frame_lip", "groove_d", "groove_play", "plate_bevel", "clr_holes", "label_depth", "lock_d", "lock_h",
              "release_w", "release_t", "groove_lip", "groove_w", "frame_t", "lock_gap"):
        assert s.params[n].comment.strip(), n
    # the overrides replaced form_params' own values (one definition each, no feature yet)
    adds = [c["params"]["name"] for c in s.commands if c["command"] == "parameters.add"]
    assert len(adds) == len(set(adds))


def test_lock_snap_holds_20_n():
    sp = HB.lock_snap_specs(_s().v)
    assert sp["hold_n"] >= 20.0
    assert sp["strain"] <= snapfit.STRAIN_MAX
    assert sp["strain"] == pytest.approx(1.5 * 1.8 * 0.45 / 10.0 ** 2)          # lock_d 0.45 (Task 4 fix 1)
    assert _s().v("snap_len") == 6.0                     # Task 4: model B's left snap lies under the SEN66
    assert sp["hold_n"] == pytest.approx(HB.TAU_PETG * 6.0 * 1.2)
    assert 0 < sp["push_n"] < 100.0


def test_panel_matches_task_1():
    """The hood's panel expressions give Task 1's `panel` on the revision's layout."""
    lay = L1.layout_b1()
    s = _s()
    HB.hood_and_lbase(s, lay.W, lay.D, lay.H)
    got = tuple(s.v(e) for e in HB.panel_exprs())
    assert got == pytest.approx(L1.panel(lay), abs=1e-9)


def test_frame_slopes_45():
    s = _case()
    names = [n for n in s.sketches if n.startswith("Frame ") and n.endswith(" outline")]
    assert len(names) >= 3
    for n in names:
        lines = _sketch_lines(s, n)
        assert lines, n
        for pts in lines:
            edges = list(zip(pts, pts[1:] + pts[:1]))
            slopes = [(abs(b[0] - a[0]), abs(b[1] - a[1])) for a, b in edges]
            assert any(dx > 0.1 and dx == pytest.approx(dy, abs=1e-9) for dx, dy in slopes), n
            assert all(dx < 1e-9 or dy < 1e-9 or dx == pytest.approx(dy, abs=1e-9) for dx, dy in slopes), n


def test_grooves_and_tongues_fit():
    """Every groove's roof is 45 deg (prints face down) and each tongue sits in its groove with groove_play round it."""
    s = _case()
    v = s.v
    for n in ("Groove side outline", "Groove top outline", "Tongue side outline", "Tongue top outline"):
        for pts in _sketch_lines(s, n):
            edges = list(zip(pts, pts[1:] + pts[:1]))
            assert all(abs(b[0] - a[0]) < 1e-9 or abs(b[1] - a[1]) < 1e-9
                       or abs(b[0] - a[0]) == pytest.approx(abs(b[1] - a[1]), abs=1e-9) for a, b in edges), n
    g = HB.groove_profile(v)
    t = HB.tongue_profile(v)
    assert max(p[0] for p in g) - v("groove_play") == pytest.approx(v("groove_d + groove_play"))   # depth past the mouth
    assert max(p[0] for p in t) - v("groove_play") == pytest.approx(v("groove_d"))                 # reach past the mouth
    # the tongue's roof is groove_play (perpendicular) inside the groove's roof
    (g_s, g_d), (t_s, t_d) = g[1], t[1]
    assert ((t_d - t_s) - (g_d - g_s)) / math.sqrt(2) == pytest.approx(v("groove_play"))
    assert max(p[1] for p in g) - max(p[1] for p in t) == pytest.approx(v("groove_play"))


def test_bevels_on_plate_edges():
    s = _case()
    f = _features(s)
    v = s.v
    for n in ("Hood plate bevel", "Hood plate bevel top", "Base plate bevel"):
        assert f[n]["command"] == "solid.chamfer", n
        assert "plate_bevel" in f[n]["params"]["distance"], n
    # the box-edge chamfer less the part the round takes leaves a 45 deg facet plate_bevel high at the plate
    assert v(f["Hood plate bevel"]["params"]["distance"]) - v("r_plan") * (1 - math.sqrt(2) / 2) == pytest.approx(v("plate_bevel"))
    assert v(f["Hood plate bevel top"]["params"]["distance"]) - v("r_top") * (1 - math.sqrt(2) / 2) == pytest.approx(v("plate_bevel"))
    assert v(f["Base plate bevel"]["params"]["distance"]) < v("reveal")        # the foot is only reveal thick
    hood = {"shell", "hood_env", "frame_fill"}
    base = {"base", "base_core", "base_pocket"}
    fillets = [c["params"] for c in s.commands if c["command"] == "solid.fillet"]
    assert fillets
    for p in fillets:
        if p.get("body") in hood:
            assert all(abs(e[1]) > 1e-6 for e in p["edges"]), p["name"]
        if p.get("body") in base:
            assert all(abs(e[2]) > 1e-6 for e in p["edges"]), p["name"]


def test_corner_blends():
    """The two ridges at each front top corner are blended; the picks lie on them (the mitre: x - y is the same on
    both r_top rounds; the second ridge: on the side-top round and the front plan round)."""
    s = _case()
    v = s.v
    f = _features(s)
    m, r = f["Hood corner blend"]["params"], f["Hood corner blend 2"]["params"]
    assert m["radius"] == "corner_blend" and r["radius"] == "corner_blend_2"
    order = [c["params"].get("name") for c in s.commands]
    assert order.index("Shell hollow") < order.index("Hood corner blend") < order.index("Frame fill block")
    cs, ct = (v(f[n]["params"]["distance"]) for n in ("Hood plate bevel", "Hood plate bevel top"))
    rt, rp, h, w = v("r_top"), v("r_plan"), v("case_h"), v("case_w")
    yc_top, yc_plan = ct - rt + rt * math.sqrt(2), cs - rp + rp * math.sqrt(2)
    for (x, y, z), (x2, y2, z2) in ((m["edges"][0], r["edges"][0]),):
        assert math.hypot(x - rt, z - (h - rt)) == pytest.approx(rt) and math.hypot(y - yc_top, z - (h - rt)) == pytest.approx(rt)
        assert math.hypot(x2 - rt, z2 - (h - rt)) == pytest.approx(rt) and math.hypot(x2 - rp, y2 - yc_plan) == pytest.approx(rp)
    assert m["edges"][1][0] == pytest.approx(w - m["edges"][0][0]) and r["edges"][1][0] == pytest.approx(w - r["edges"][0][0])


def test_label_sizes_print():
    assert HB.label_size_ok(_s().v)
    assert HB.STROKE_K * _s().v("label_h") >= 0.8


SUB_H = (0.6, 0.7)        # owner: a typographic subscript, its visible cap height this much of the label's
SUB_DROP = (0.3, 0.4)     # and its baseline dropped this much of the label's cap height


def test_subscript_is_a_real_subscript():
    """Owner (post-plan): the CO2 label's "2" reads as a subscript, visibly smaller and lowered; its strokes stay
    >= STROKE_MIN at its own height, the outline thickened by label_sub_off (the thinnest stroke, STROKE_K_THIN, plus
    2 label_sub_off); CO and PM2.5 keep one cap height (label_h)."""
    v = _s().v
    seen = v("label_sub_h + 2 * label_sub_off")
    assert SUB_H[0] <= seen / v("label_h") <= SUB_H[1]
    assert SUB_DROP[0] <= v("label_sub_drop") / v("label_h") <= SUB_DROP[1]
    assert HB.STROKE_K_THIN * v("label_sub_h") + 2 * v("label_sub_off") >= HB.STROKE_MIN
    assert HB.STROKE_K_THIN < HB.STROKE_K
    assert v("label_sub_w") == pytest.approx(0.664 * v("label_sub_h") + 2 * v("label_sub_off"))


def test_labels_are_inlays():
    s = _case()
    assert {"label_co2", "label_pm"} <= set(s.bodies)
    f = _features(s)
    for half in ("co2", "pm"):
        cut, seed, fill = (f[f"Label {half}{x}"]["params"] for x in (" recess", " seed", ""))
        assert cut["sketch"] == seed["sketch"] == fill["sketch"] == f"Label {half} outline"
        assert cut["operation"] == "cut" and cut["targets"] == ["shell"]
        # one body per label: begun from one profile, every profile joined into it (a join keeps disjoint glyphs)
        assert seed["operation"] == "new" and seed["profiles"] == [0]
        assert fill["operation"] == "join" and fill["targets"] == [f"label_{half}"]
        assert cut["distance"] == seed["distance"] == fill["distance"] == "label_depth"
    # the subscript: its own sketch, the "2" and its outline offset label_sub_off outward; both profiles (the glyph
    # and the ring round it) cut and joined into label_co2
    cmds = s.commands
    i = next(i for i, c in enumerate(cmds) if c["command"] == "sketch.create" and c["params"]["name"] == "Label co2 sub outline")
    j = next(j for j in range(i, len(cmds)) if cmds[j]["command"] == "sketch.finish")
    body = [c for c in cmds[i:j] if c["command"] in ("sketch.text", "sketch.offset")]
    assert [c["command"] for c in body] == ["sketch.text", "sketch.offset"]
    assert body[0]["params"]["text"] == "2" and body[0]["params"]["height"] == "label_sub_h"
    off = body[1]["params"]
    assert off["curves"] == ["l1"] and off["distance"] == "label_sub_off" and off["chain"] is True
    cut, fill = f["Label co2 sub recess"]["params"], f["Label co2 sub"]["params"]
    assert cut["operation"] == "cut" and cut["targets"] == ["shell"] and cut["profiles"] == [0, 1]
    assert fill["operation"] == "join" and fill["targets"] == ["label_co2"] and fill["profiles"] == [0, 1]
    assert cut["distance"] == fill["distance"] == "label_depth"
    assert not any(c["command"] == "sketch.text" and c["params"].get("text") == "2" and c["params"]["height"] == "label_h"
                   for c in cmds)


def test_lock_snap_features_and_flex_room():
    s = _case()
    f = _features(s)
    v = s.v
    for side in ("left", "right"):
        for n in (f"Lock tab {side}", f"Lock catch {side}", f"Lock pad {side}", f"Lock pocket {side}", f"Lock release {side}"):
            assert n in f, n
        x0, y0, z0, x1, y1, z1 = (v(e) for e in HB.lock_flex_room(s, side, "case_d / 2", "wall + rim_h / 2 + lock_h"))
        assert x1 - x0 == pytest.approx(v("lock_gap")) and z1 - z0 == pytest.approx(v("snap_len"))
        # the release slot: release_w x release_t, through the floor
        rel = f[f"Lock release {side}"]["params"]
        assert sorted([v(rel["length"]), v(rel["width"])]) == pytest.approx(sorted([v("release_w"), v("release_t")]))
        assert v(rel["corner"][2]) < 0
        # the pocket's ceiling is a bridge no longer than 10 mm, held at both ends by the pad
        pk, pad = f[f"Lock pocket {side}"]["params"], f[f"Lock pad {side}"]["params"]
        assert v(pk["width"]) <= 10.0 + 1e-9
        assert v(pad["corner"][1]) < v(pk["corner"][1]) and v(pad["corner"][1]) + v(pad["width"]) > v(pk["corner"][1]) + v(pk["width"])
    # the tab's gap leaves room for the catch's far end (the tab bends ahead of the catch, which rides on)
    assert v("lock_gap") >= v("clr_remove") + v("lock_d")


def test_band_holes_count_and_place():
    s = _case(snaps=False, labels=False)
    n = HB.band_holes(s, "Intake front", "front", [(10.0, 60.0), (13.5, 60.0)], "shell")
    m = HB.band_holes(s, "Outlet rear", "rear", [(10.0, 20.0)], "base", at="case_d")
    assert (n, m) == (2, 1)
    f = _features(s)
    h = f["Intake front hole 2"]["params"]
    assert h["base"][0] == "13.5000" and h["base"][2] == "60.0000" and h["axis"] == "Y"
    r = f["Outlet rear hole 1"]["params"]
    assert r["targets"] == ["base"] and s.v(r["base"][1]) == pytest.approx(s.v("case_d - wall - 0.5"))


def test_bodies_named():
    s = _case()
    assert {"shell", "base"} <= set(s.bodies)
    names = [c["params"]["name"] for c in s.commands if c["command"] != "parameters.add" and "name" in c["params"]]
    assert len(names) == len(set(names))
    assert s.to_dict()["commands"]


SHAPE_STUDY_BASE = "fffb17d"       # the revision's base (docs(enclosure): mini B revision 1 design and plan)


def test_shape_study_untouched():
    """Model A's sources are as the revision found them: compared with its base commit, not with the index (a
    committed change would pass that)."""
    if subprocess.run(["git", "cat-file", "-e", f"{SHAPE_STUDY_BASE}^{{commit}}"], cwd=REPO).returncode != 0:
        pytest.skip(f"{SHAPE_STUDY_BASE} not in this clone (shallow)")
    r = subprocess.run(["git", "diff", "--quiet", SHAPE_STUDY_BASE, "--", "enclosure/src/shape_study.py",
                        "enclosure/src/shape_layout.py"], cwd=REPO)
    assert r.returncode == 0


# --- SolidCraft ------------------------------------------------------------------------------------

def _run(cli, s, stem, extra):
    encbuild.BUILD_DIR.mkdir(parents=True, exist_ok=True)
    path = encbuild.BUILD_DIR / f"{stem}.json"
    script = s.to_dict()
    script["commands"] += extra
    path.write_text(json.dumps(script, indent=1), encoding="utf-8")
    res = encbuild.run_script(path, cli, encbuild.BUILD_DIR / f"{stem}.results.json")
    encbuild.check_results(stem, script["commands"], res)
    return res


def test_label_stroke_measured(cli):
    s = Script("stroke-k")
    s.param("cap_h", 6.0, "the stroke test's cap height")
    with s.sketch("Glyph outline", "XY") as sk:
        sk.text("I", (0, 0), "cap_h")
    s.extrude("Glyph", "Glyph outline", 1.0, body="glyph")
    res = _run(cli, s, "hood-base-stroke", [{"command": "inspect.measure", "params": {"summary": True}}])
    b = {x["name"]: x["bbox"] for x in res[-1]["bodies"]}["glyph"]
    assert b["max"][0] - b["min"][0] == pytest.approx(HB.STROKE_K * 6.0, abs=0.03)


def test_subscript_stroke_measured(cli):
    """The subscript as inlay_labels draws it (HB.subscript_sketch: the "2" at label_sub_h, its outline offset
    label_sub_off), measured: its bottom bar and its top arch (its thinnest strokes, STROKE_K_THIN) are each >=
    STROKE_MIN thick, an "I" drawn the same way (its stem) too; its visible cap height label_sub_h + 2 label_sub_off."""
    s = _s()
    v = s.v
    s.param("sub_x", 10.0, "the test's subscript centre")
    s.param("sub_z", 0.0, "the test's subscript baseline (z here is the sketch's y)")
    with s.sketch("Sub outline", "XY") as sk:
        HB.subscript_sketch(sk, "2", "sub_x", "sub_z")
    s.extrude("Sub", "Sub outline", 1.0, body="sub", profiles=[0, 1])
    s.param("stem_x", 20.0, "the test's I centre")
    with s.sketch("Stem outline", "XY") as sk:
        HB.subscript_sketch(sk, "I", "stem_x", "sub_z")
    s.extrude("Stem", "Stem outline", 1.0, body="stem", profiles=[0, 1])
    w, off, h = v("label_sub_w"), v("label_sub_off"), v("label_sub_h")
    # columns 0.2 wide, through the glyph: the bar under the bowl at the right (0.8-0.87 of the width), the arch at the
    # middle over 0.72 of the height (nothing else of a "2" there)
    cols = {"bar": (10 - w / 2 + 0.82 * w, -1.0, 0.45 * h), "arch": (9.9, 0.72 * h, h + 1.0)}
    extra = []
    for n, (x, y0, y1) in cols.items():
        extra += [{"command": "solid.box", "params": {"name": f"Col {n}", "corner": [x, y0, -1], "length": 0.2,
                                                      "width": y1 - y0, "height": 3, "body_name": f"col_{n}"}},
                  {"command": "solid.combine", "params": {"name": f"Col {n} cut", "target": f"col_{n}", "tools": ["sub"],
                                                          "operation": "intersect", "keep_tools": True}}]
    extra.append({"command": "inspect.measure", "params": {"summary": True}})
    res = _run(cli, s, "hood-base-subscript", extra)
    bodies = res[-1]["bodies"]
    b = {x["name"]: x["bbox"] for x in bodies}
    assert len([x for x in bodies if x["name"] == "sub"]) == 1                   # one solid: the glyph and its ring
    assert b["stem"]["max"][0] - b["stem"]["min"][0] >= HB.STROKE_MIN
    for n in cols:
        pieces = [x for x in bodies if x["name"].startswith(f"col_{n}")]
        assert len(pieces) == 1, (n, pieces)                                  # one stroke crossed, whole
        t = pieces[0]["bbox"]["max"][1] - pieces[0]["bbox"]["min"][1]
        assert t >= HB.STROKE_MIN, (n, t)
    assert b["sub"]["max"][1] - b["sub"]["min"][1] == pytest.approx(h + 2 * off, abs=0.1)     # the round top overshoots
    assert b["sub"]["max"][0] - b["sub"]["min"][0] == pytest.approx(w, abs=0.05)


@pytest.fixture(scope="module")
def built(cli):
    s = _case()
    v = s.v
    x0, x1 = (v(e) for e in HB.panel_exprs()[:2])
    ins, D = v("wall + clr_snap"), v("case_d")
    # the probe: the clr_snap gap between the core's back and the back wall, over the panel, at the rim's height
    probe = {"corner": [x0, D - ins + 0.02, v("wall")], "length": x1 - x0, "width": ins - v("wall") - 0.04,
             "height": v("rim_h")}
    res = _run(cli, s, "hood-base-case", [
        {"command": "inspect.measure", "params": {"summary": True}},
        {"command": "inspect.interference", "params": {"bodies": ["shell", "base"], "budget_s": 300}},
        {"command": "solid.box", "params": {"name": "Probe back seam", **probe, "body_name": "probe"}},
        {"command": "solid.combine", "params": {"name": "Probe back seam fill", "target": "probe", "tools": ["base"],
                                                "operation": "intersect", "keep_tools": True}},
        {"command": "inspect.measure", "params": {"summary": True}}])
    return s, {"measure": res[-5], "interference": res[-4], "probe": res[-1],
               "probe_volume": probe["length"] * probe["width"] * probe["height"]}


def test_hood_and_lbase_build(built):
    s, res = built
    bodies = {b["name"]: b for b in res["measure"]["bodies"]}
    assert set(bodies) == {"shell", "base", "label_co2", "label_pm"}          # one body per label inlay
    assert all(b["closed"] for b in bodies.values())
    inter = res["interference"]
    assert not inter.get("budget_exceeded") and not inter.get("truncated")
    assert [p for p in inter["interferences"] if p["volume_mm3"] > 1e-4] == []
    D = CASE[1]
    assert bodies["shell"]["bbox"]["max"][1] == pytest.approx(D, abs=0.01)
    assert bodies["base"]["bbox"]["max"][1] == pytest.approx(D, abs=0.01)
    assert bodies["shell"]["bbox"]["min"] == pytest.approx([0, 0, s.v("reveal")], abs=0.01)
    assert bodies["shell"]["bbox"]["max"] == pytest.approx([CASE[0], D, CASE[2]], abs=0.01)
    assert bodies["base"]["bbox"]["min"][2] == pytest.approx(0, abs=0.01)


def test_back_wall_fused_to_floor(built):
    """SolidCraft: the base fills the gap between its core and its back wall over >= 80 % of the panel at the rim's
    height (the wall is not hung on the foot alone)."""
    s, res = built
    probe = {b["name"]: b for b in res["probe"]["bodies"]}["probe"]
    assert probe["volume_mm3"] >= 0.8 * res["probe_volume"]


def test_back_wall_bridge_geometry():
    """The command geometry: the bridge spans >= 80 % of the panel's width, overlaps the core (behind its clr_snap
    inset) and the back wall, and covers z wall..wall + rim_h; it stays clear of the hood's frame by clr_snap."""
    s = _case()
    v = s.v
    br = _features(s)["Base back bridge"]["params"]
    assert br["operation"] == "join" and br["targets"] == ["base"]
    bx0, by0, bz0 = (v(e) for e in br["corner"])
    bx1, by1, bz1 = bx0 + v(br["length"]), by0 + v(br["width"]), bz0 + v(br["height"])
    x0, x1, _, _ = (v(e) for e in HB.panel_exprs())
    D = v("case_d")
    assert (bx1 - bx0) >= 0.8 * (x1 - x0)
    assert by0 < D - v("wall + clr_snap") and by1 > D - v("wall")           # into the core and into the wall
    assert bz0 <= v("wall") and bz1 >= v("wall + rim_h") - 1e-9
    xf0, xf1, _, _ = (v(e) for e in HB._frame_extent())
    assert bx0 - xf0 >= v("clr_snap") - 1e-9 and xf1 - bx1 >= v("clr_snap") - 1e-9


def test_lock_release_clears():
    """The blade's travel at the slot (< hc before it slides off the lead-in) clears lock_d where the catch binds."""
    s = _case()
    v = s.v
    sp = HB.lock_snap_specs(v)
    assert sp["release_ok"] and sp["release_margin"] > 0
    L, hc = v("snap_arm"), v("lock_d + clr_snap")
    a = sp["release_at"]
    # the binding point: the catch's full depth begins hc past its near end
    xb = L + hc
    need_b = v("lock_d") / (xb * xb * (3 * a - xb) / (2 * a ** 3))
    assert sp["release_d"] == pytest.approx(need_b, rel=1e-3) and need_b < hc
    assert sp["release_far_d"] <= v("lock_gap") and sp["release_strain"] <= snapfit.STRAIN_MAX
    # the slot in the commands is where the arithmetic puts it, and begins at the full-depth catch
    f = _features(s)
    for side in ("left", "right"):
        g = HB._lock(side, "case_d / 2", "wall + rim_h / 2 + lock_h")
        rel = f[f"Lock release {side}"]["params"]
        y0 = v(rel["corner"][1])
        y1 = y0 + v(rel["width"])
        y_root = v(g["y_r"])
        assert (y0 + y1) / 2 - y_root == pytest.approx(a)
        assert y0 - y_root >= xb - 1e-9
    # the old slot, at the middle of the first (10 mm) catch, would not clear: the arithmetic catches it
    a_mid = L + v("10 - 2 * clr_snap") / 2
    assert v("lock_d") / (xb * xb * (3 * a_mid - xb) / (2 * a_mid ** 3)) > hc


# --- the board's back-wall channel -----------------------------------------------------------------

def _channel_case(parts_wall=True):
    s = _s()
    HB.channel_params(s)
    s.param("tb_x0", 35.75, "test: the board's bare face")
    s.param("tb_y1", 33.1, "test: the board's rear edge")
    s.param("tb_z0", 5.95, "test: the channel's seat (the board's lower end)")
    HB.hood_and_lbase(s, *CASE)
    HB.board_channel(s, "Test board", "tb_x0", "tb_y1", "tb_z0", "tb_z0 + 15", "base", parts_wall=parts_wall)
    return s


def test_channel_params_values():
    s = _s()
    HB.channel_params(s)
    v = s.v
    assert v("slot_t") == 1.2 and v("detent_h") == 0.3
    assert v("slot_gap") == pytest.approx(v("board_t + 2 * clr_align")) and v("board_t") == 1.6
    for n in ("slot_t", "slot_gap", "slot_grip", "detent_h", "detent_arm", "detent_w", "detent_slit", "board_t_tol"):
        assert s.params[n].comment.strip(), n
    adds = [c["params"]["name"] for c in s.commands if c["command"] == "parameters.add"]
    assert len(adds) == len(set(adds))


def test_detent_specs():
    """The sprung lip: a PETG cantilever detent_w wide, slot_t thick, detent_arm from its root to the bump. It
    deflects detent_h with a nominal board in, detent_h + board_t_tol with a thick one: strain <= STRAIN_MAX both
    ways. Its press grips the board between the bump and the parts-face wall: hold = 2 mu k d (friction on both
    faces); a thin board still grips."""
    s = _s()
    HB.channel_params(s)
    v = s.v
    sp = HB.detent_specs(v)
    b, t, L = v("detent_w"), v("slot_t"), v("detent_arm")
    k = 3 * snapfit.E_PETG * (b * t ** 3 / 12) / L ** 3
    mu = math.tan(math.radians(snapfit.FRICTION_DEG))
    assert sp["k_n_per_mm"] == pytest.approx(k)
    assert sp["strain"] == pytest.approx(1.5 * t * v("detent_h") / L ** 2)
    assert sp["strain_max"] == pytest.approx(1.5 * t * v("detent_h + board_t_tol") / L ** 2)
    assert sp["strain_max"] <= snapfit.STRAIN_MAX
    assert sp["hold_n"] == pytest.approx(2 * mu * k * v("detent_h"))
    assert sp["hold_min_n"] == pytest.approx(2 * mu * k * v("detent_h - board_t_tol"))
    assert sp["hold_min_n"] >= 0.5                    # 5 x a 10 g board: the base tilted 90 deg or gently shaken
    assert sp["push_n"] == pytest.approx(k * v("detent_h") * ((1 + mu) / (1 - mu) + mu))
    assert 0 < sp["push_max_n"] <= 20.0               # the board goes in by hand
    assert sp["bump"] == pytest.approx(v("detent_h + slot_gap - board_t"))


def test_board_channel_geometry():
    """The channel's walls stand vertical (axis-aligned plan sketches, printed floor down); the gap is slot_gap; the
    sprung lip lies on the board's bare face (x < x0) over its edge strip, a detent_slit gap short of the stop; the
    bump narrows the gap to board_t - detent_h and its faces are 45 deg (lead-ins both ways)."""
    s = _channel_case()
    v = s.v
    c = HB._channel("tb_x0", "tb_y1", "tb_z0", "tb_z0 + 15", True)
    for n in ("Test board channel outline", "Test board lip outline"):
        for pts in _sketch_lines(s, n):
            edges = list(zip(pts, pts[1:] + pts[:1]))
            assert all(abs(b[0] - a[0]) < 1e-9 or abs(b[1] - a[1]) < 1e-9 for a, b in edges), n
    assert v(c["x_wall0"]) - v(c["x_lip1"]) == pytest.approx(v("slot_gap"))
    assert v(c["x_lip1"]) == pytest.approx(v("tb_x0 - clr_align")) and v(c["x_lip0"]) == pytest.approx(v("tb_x0 - clr_align - slot_t"))
    assert v(c["y_stop"]) == pytest.approx(v("tb_y1 + clr_align"))
    assert v(c["y_stop"]) - v(c["y_lip1"]) == pytest.approx(v("detent_slit")) and v("detent_slit") >= 0.5
    assert v(c["y_lip1"]) - v(c["y_lip0"]) == pytest.approx(v("detent_w"))
    assert v(c["y_lip0"]) >= v("tb_y1 - slot_grip") and v(c["y_lip1"]) < v("tb_y1")
    assert v(c["y_wall0"]) == pytest.approx(v("tb_y1 - slot_grip")) and v(c["y_root"]) > v("case_d - wall")
    assert v(c["z_bump"]) - v(c["z0"]) == pytest.approx(v("detent_arm"))
    # the bump: (x, z) profile, its two working faces at 45 deg
    (pts,) = _sketch_lines(s, "Test board detent outline")
    apex = max(pts, key=lambda p: p[0])
    assert apex[0] - v(c["x_lip1"]) == pytest.approx(v("detent_h + slot_gap - board_t"))
    assert v(c["x_wall0"]) - apex[0] == pytest.approx(v("board_t - detent_h"))
    slopes = [(abs(b[0] - a[0]), abs(b[1] - a[1])) for a, b in zip(pts, pts[1:] + pts[:1])]
    assert sum(1 for dx, dz in slopes if dx > 0.1 and dx == pytest.approx(dz)) == 2
    assert all(dx < 1e-9 or dz < 1e-9 or dx == pytest.approx(dz) for dx, dz in slopes)
    assert v(c["z_bump"]) + v(c["bump_h"]) <= v(c["z1"])
    f = _features(s)
    for n in ("Test board pedestal", "Test board channel", "Test board lip", "Test board detent"):
        assert f[n]["params"]["targets"] == ["base"], n
    # the pedestal from into the floor to the seat, under the whole channel
    ped = f["Test board pedestal"]["params"]
    assert v(ped["corner"][2]) == pytest.approx(v("wall - 0.3")) and v(ped["corner"][2]) + v(ped["height"]) == pytest.approx(v("tb_z0"))


def test_board_channel_without_parts_wall():
    """Where the parts face is taken at the edge (the module's antenna strip below B's well), nothing of the channel
    passes the board's thickness less clr_align."""
    s = _channel_case(parts_wall=False)
    v = s.v
    xmax = v("tb_x0 + board_t - clr_align")
    for n in ("Test board channel outline", "Test board lip outline"):
        for pts in _sketch_lines(s, n):
            assert max(p[0] for p in pts) <= xmax + 1e-9, n
    ped = _features(s)["Test board pedestal"]["params"]
    assert v(ped["corner"][0]) + v(ped["length"]) <= xmax + 1e-9


# --- the plain plate fillets (mini A revision, plan Task 2) -------------------------------------------

def _fillet_case(W=72.45, D=45.3, H=38.48):
    s = _s()
    HB.hood_and_lbase(s, W, D, H, plate="fillet")
    return s


def test_plate_fillet_option():
    """owner 2026-12-20 (mini A): no 45 deg facet, plain fillets at the plate."""
    s = _fillet_case()
    f, v = _features(s), s.v
    for n in ("Hood plate bevel", "Hood plate bevel top", "Shell face chamfer", "Base plate bevel", "Hood bevel",
              "Hood corner blend", "Hood corner blend 2"):
        assert n not in f, n
    assert not [c for c in s.commands if c["command"] == "solid.chamfer"]
    assert "hood_env" not in {c["params"].get("body_name") for c in s.commands}
    for n, r in (("Shell plan fillet", "r_plan"), ("Shell top fillet", "r_top"),
                 ("Shell face fillet", "bed_chamfer"), ("Base plate fillet", "min(bed_chamfer, reveal)")):
        assert f[n]["command"] == "solid.fillet" and f[n]["params"]["radius"] == r, n
    # the block starts at the face: its front vertical edges and front top edge are rounded (picked at y 0)
    assert f["Shell block"]["params"]["corner"][1] == 0
    plan = f["Shell plan fillet"]["params"]["edges"]
    assert [e for e in plan if e[1] == 0.0] and len(plan) == 4
    assert [v("case_w") / 2, 0.0, v("case_h")] in f["Shell top fillet"]["params"]["edges"]


def test_plate_default_unchanged():
    a, b = _s(), _s()
    HB.hood_and_lbase(a, *CASE)
    HB.hood_and_lbase(b, *CASE, plate="bevel")
    assert a.commands == b.commands
    with pytest.raises(ValueError):
        HB.hood_and_lbase(_s(), *CASE, plate="round")
