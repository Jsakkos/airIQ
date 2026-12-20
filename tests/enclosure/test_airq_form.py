"""airq_form: the airQ in mini B's form (docs/superpowers/specs/2026-12-20-airq-rework-design.md, "Form"; Global
Constraints "Form" and "Colours"). Pure Python on the built script; the build's own run shows the fillets succeed."""
import math

import pytest

import airq
import airq_check
import airq_face as F

S = airq.build()
V = S.v
CMDS = S.to_dict()["commands"]


def _feature(name):
    for c in CMDS:
        if isinstance(c.get("params"), dict) and c["params"].get("name") == name:
            return c
    raise KeyError(name)


def test_rounds_and_facet():
    assert (V("r_plan"), V("r_top"), V("r_crease")) == (3.0, 3.0, 4.0)
    assert V("r_top") <= V("r_plan")
    assert 0.4 <= V("plate_facet") <= 0.6 and V("reveal") == 0.6
    for name in ("Hood plan fillet", "Hood top fillet", "Face rim fillet", "Crease fillet", "Base plan front fillet",
                 "Base plan rear fillet", "Base form plan fillet", "Base form top fillet", "Window round"):
        assert _feature(name)["command"] == "solid.fillet", name
    # each plate-side round turns 45 deg and leaves plate_facet of its bevel at the plate
    assert V("face_bevel") == pytest.approx(V("plate_facet") + V("r_plan") * (1 - 2 ** 0.5 / 2))
    assert V("win_bevel") <= V("bezel")
    # the crease's facet: 45 deg to the face, and after its round into the top plate_facet of it is left at the plate
    turn = math.radians(45) - V("tilt_deg")
    left = V("crease_l") - V("r_crease") * math.tan(turn / 2)
    assert left * math.sin(math.radians(45)) == pytest.approx(V("plate_facet"))
    # the facet's two ends: on the face, and on the top plane
    p0 = (V("y_top - crease_a * sin_t"), V("H - crease_a * cos_t"))
    q = (p0[0] + V("crease_l") * math.cos(turn), p0[1] + V("crease_l") * math.sin(turn))
    assert q == pytest.approx((V("crease_fy"), V("H")))


def test_face_round_leaves_the_bezel_over_the_pocket():
    """The panel pocket reaches the inner side wall behind the bezel: the face's side bevel must leave >= 1.0 over its
    corner (the thinnest line through the corner, (wall + bezel - face_bevel) / sqrt 2)."""
    assert V("pocket_x0") == pytest.approx(-V("inner_x"))
    assert (V("wall") + V("bezel") - V("face_bevel")) / math.sqrt(2) >= 1.0 - 1e-9
    assert V("r_plan") >= 3.0


def test_plan_rounds_leave_the_wall_over_sharp_inside_corners():
    """The inside corners stay sharp (the parts reach them); the plan round over one leaves >= 1.2 (three lines)."""
    assert V("wall") * math.sqrt(2) - V("r_plan") * (math.sqrt(2) - 1) >= 1.2
    assert V("wrap_d") >= V("r_plan") + 0.5


def test_no_chamfer_on_visible_edges():
    chamfers = [c["params"]["name"] for c in CMDS if c["command"] == "solid.chamfer"
                and c["params"].get("body") in ("shell", "base", "face_env", "base_env")]
    assert chamfers and set(chamfers) <= set(airq.HIDDEN_CHAMFERS), set(chamfers) - set(airq.HIDDEN_CHAMFERS)
    assert all(len(r) > 20 for r in airq.HIDDEN_CHAMFERS.values())
    assert "Edge chamfers" not in S.features and "Window chamfer" not in S.features


def test_crease_has_no_straight_path():
    """No straight line through the parting line over the lip: the lap rib is in every ray's way."""
    length, _ = airq_check.light_paths(S)["crease_front"]
    assert length >= 1.2
    assert V("lap_y0") >= 0.4 - 1e-9                                   # the lip's outer edge keeps 0.4
    assert V("lap_y0 + crease_gap + (lap_h - crease_gap) * tan(lap_tilt)") < V("wall")


def test_dot_is_black_and_flush():
    assert "dot" in S.bodies and airq.COLOURS["dot"] == "black"
    assert _feature("Dot outline")["params"]["offset"] == F.toff("0")


def test_colours_are_the_three_filaments():
    assert set(airq.COLOURS) >= set(airq.PRINT_PARTS)
    assert set(airq.COLOURS.values()) <= {"avocado", "black", "clear"}
    assert airq.COLOURS["shell"] == airq.COLOURS["base"] == "avocado" and airq.COLOURS["zone_wall"] == "black"


def test_corner_rounds_lie_on_one_part():
    """The base wraps round its four corners, so each plan round is on the base; the hood's side walls end on the
    flats behind them (their datum at the rear)."""
    for name in ("Front wrap L", "Front wrap R", "Rear wrap L", "Rear wrap R", "Front wrap seat L", "Rear wrap seat R"):
        assert name in S.features
    assert V("wrap_d") >= V("r_plan") + 0.5
    assert V("hood_wall_y0") == pytest.approx(V("wrap_d + clr_remove"))
    assert V("hood_wall_y1") == pytest.approx(V("D - wrap_d - clr_remove"))


# --- Task 8: the hex bands, the light window and the USB-C route --------------------------------------------------------

import airq_form as A                                                       # noqa: E402

BANDS = airq.BANDS
R = V("band_d") / 2
HOLE = math.pi * R * R


def _holes(piece):
    for kind in BANDS.values():
        if piece in kind.get("holes", {}):
            return kind["holes"][piece]
    raise KeyError(piece)


def _cyls(prefix):
    return [c["params"] for c in CMDS if c["command"] == "solid.cylinder" and c["params"]["name"].startswith(prefix)]


def test_intake_band():
    front, side = _holes("intake front"), _holes("intake side")
    rp = V("band_pitch") * math.sqrt(3) / 2
    zf = sorted({round(z, 6) for _, z, _ in front})
    assert len(zf) == 1 and zf[0] - R >= V("grille_min_z") - 1e-9 and zf[0] + R <= V("ledge_z0")   # one row under the ledge
    # the side's rows: the front's row and on up the same lattice
    for _, z, _ in side:
        k = (z - zf[0]) / rp
        assert k == pytest.approx(round(k), abs=1e-6) and round(k) >= 0
    assert min(z for _, z, _ in front + side) - R >= V("grille_min_z") - 1e-9
    # whole rows centred on each flat: the front's row as cut (the window's holes are inside it), the side's lattice
    us = [u for u, _, _ in front]
    assert min(us) - R - V("in_f_x0") == pytest.approx(V("in_f_x1") - max(us) - R, abs=1e-6)
    zs = sorted({round(z, 6) for _, z, _ in side})
    lattice = A._rows(V("in_s_y0"), V("in_s_y1"), zs, V("band_pitch"), V("band_d"))
    flat = [y for row in lattice for y in row]
    assert min(flat) - R - V("in_s_y0") == pytest.approx(V("in_s_y1") - max(flat) - R, abs=1e-6)
    for y, z, _ in side:
        assert any(abs(y - q) < 1e-6 for q in lattice[zs.index(round(z, 6))])
    # the open area (R18) counts only the open holes; the blind ones keep blind_skin on the inner face
    n_open = sum(1 for *_, st in front + side if st == "open")
    assert BANDS["intake"]["open"] == n_open and BANDS["intake"]["area"] == pytest.approx(n_open * HOLE)
    assert BANDS["intake"]["window"] == pytest.approx(math.pi / 4 * V("lsw_d") ** 2)
    assert BANDS["intake"]["open_area"] == pytest.approx(BANDS["intake"]["area"] + BANDS["intake"]["window"])
    assert BANDS["intake"]["open_area"] >= 154.5 and V("blind_skin") == 0.6        # R18: 2 x the inlets' 77.3
    cyl = {c["name"]: c for c in _cyls("Intake side hole")}
    rails = {(round(V(c["base"][1]), 4), round(V(c["base"][2]), 4)) for c in _cyls("Rail hole")}
    top = A.rail_top(V)
    for i, (y, z, st) in enumerate(side):
        c = cyl[f"Intake side hole {i + 1}"]
        assert (V(c["base"][1]), V(c["base"][2])) == pytest.approx((y, z), abs=1e-4) and c["axis"] == "X"
        if st == "blind":       # the zone wall's ledge or slant behind it (or the electronics zone in front of the slant)
            assert V(c["base"][0]) == pytest.approx(V("inner_x + blind_skin"))
            assert (A._under_rail_top(V, y, z, top) < V("rail_hole_d / 2 + rail_cap")
                    or any(A._box_dist((y, z), b) < V("rail_hole_d") / 2 for b in A.behind_rail(V)))
            assert (round(y, 4), round(z, 4)) not in rails
        else:                   # the rail is drilled behind it, rail_cap of rail left under the zone wall
            assert V(c["base"][0]) + V(c["height"]) > V("W / 2") and V(c["base"][0]) < V("inner_x")
            assert A._under_rail_top(V, y, z, top) >= V("rail_hole_d / 2 + rail_cap") - 1e-9
            assert (round(y, 4), round(z, 4)) in rails
    assert BANDS["intake"]["blind"] == sum(1 for *_, st in side if st == "blind") > 0
    # a side hole whose rail hole would end in a standoff (H2's post and collar stand in the rail) is blind
    behind = A.behind_rail(V)
    assert behind
    for y, z, st in side:
        if any(A._box_dist((y, z), b) < V("rail_hole_d") / 2 for b in behind):
            assert st == "blind", (y, z)
    # the side band keeps band_web off the hood snaps' slots and off the face's side round
    for q in A.snap_slot_polys(V).values():
        assert all(A._poly_dist((y, z), q) >= V("band_web") + R - 1e-9 for y, z, _ in side)
    assert all(y * V("cos_t") - (z - V("lip")) * V("sin_t") >= V("flat_e + band_web") + R - 1e-9 for y, z, _ in side)


def test_light_window_in_the_band():
    front = _holes("intake front")
    x, z, rw = V("lsw_x"), V("lsw_z"), V("lsw_d") / 2
    zr = front[0][1]
    assert abs(z - zr) <= R                                                   # in the row
    assert all(math.hypot(u - x, zz - z) - R - rw >= V("band_web") - 1e-9 for u, zz, _ in front)
    # it replaces the holes round it, no more: each gap in the row's pitch holds a hole that would come within band_web
    us = sorted(u for u, _, _ in front)
    p = V("band_pitch")
    for a, b in zip(us, us[1:]):
        n = round((b - a) / p)
        assert b - a == pytest.approx(n * p, abs=1e-6)
        for k in range(1, n):
            assert math.hypot(a + k * p - x, zr - z) - R - rw < V("band_web")
    c = _feature("Light-sensor window")["params"]
    assert (V(c["base"][0]), V(c["base"][2]), V(c["diameter"])) == pytest.approx((x, z, V("lsw_d")))


def test_outlet_band():
    out = _holes("outlet")
    cyl = _cyls("Outlet hole")
    assert len(cyl) == len(out) and all(c["axis"] == "Y" and V(c["base"][1]) < V("D - wall") for c in cyl)
    assert all(V(c["base"][1]) + V(c["height"]) > V("D") for c in cyl)          # through the rear wall
    assert V("out_hole_pitch") == 3.0
    rows = {}
    for u, z, _ in out:
        rows.setdefault(round(z, 6), []).append(u)
    for us in rows.values():
        for half in ([u for u in us if u < V("usb_x")], [u for u in us if u > V("usb_x")]):
            half.sort()
            assert all(b - a == pytest.approx(V("out_hole_pitch")) for a, b in zip(half, half[1:]))
    assert min(rows) - R >= V("out_z0") - 1e-9 and max(rows) + R <= V("out_z1") + 1e-9
    # split either side of the well's tower (its cable channel under it), each half centred on its span
    left = [u for u, _, _ in out if u < V("usb_x")]
    right = [u for u, _, _ in out if u > V("usb_x")]
    assert max(left) + R <= V("tower_x0 - band_web") + 1e-9 and min(right) - R >= V("tower_x1 + band_web") - 1e-9
    assert min(left) - R - V("out_x0") == pytest.approx(V("out_xm0") - max(left) - R, abs=1e-6)
    assert min(right) - R - V("out_xm1") == pytest.approx(V("out_x1") - max(right) - R, abs=1e-6)
    b = BANDS["outlet"]
    assert b["area"] == pytest.approx(len(out) * HOLE) and b["area"] >= 296
    assert b["target"] == 660.1 and b["shortfall"] == pytest.approx(max(0.0, 660.1 - b["area"]))
    # the exhaust band: high on the rear wall, right of the well, apart from the outlet band
    ex = _holes("exhaust")
    assert min(u for u, _, _ in ex) - R >= V("well_x1 + band_web") - 1e-9
    assert min(z for _, z, _ in ex) - R >= V("zw_z1") + 2 and max(z for _, z, _ in ex) + R <= V("H - wall - clr_remove")


def test_bands_apart():
    intake = [(u, 0.0, z) for u, z, _ in _holes("intake front")] + [(V("W / 2"), y, z) for y, z, _ in _holes("intake side")]
    outlet = [(u, V("D"), z) for u, z, _ in _holes("outlet")]
    gap = min(math.dist(a, b) for a in intake for b in outlet) - V("band_d")
    assert gap >= V("band_apart") - 1e-9
    # nothing faces up: every band hole's axis lies in the plane of its wall (x or y)
    assert all(c["axis"] in ("X", "Y") for c in _cyls("Intake") + _cyls("Outlet") + _cyls("Exhaust") + _cyls("Rail hole"))


def test_usb_well_from_plug_params(monkeypatch):
    orig = airq.Script.param

    def bumped(self, name, value, *a, **k):
        return orig(self, name, value + 2 if name == "plug_down" else value, *a, **k)

    monkeypatch.setattr(airq.Script, "param", bumped)
    try:
        s2 = airq.build()
    finally:
        monkeypatch.undo()
        airq.build()                                                           # airq.BANDS back to this module's build
    assert s2.v("well_z0") == pytest.approx(V("well_z0") - 2)
    well = [c["params"] for c in s2.to_dict()["commands"] if c["params"].get("name") == "USB-C well"][0]
    assert s2.v(well["corner"][2]) == pytest.approx(V("well_z0") - 2)


def test_straight_plug_reaches_j1():
    c = _feature("USB-C well")["params"]
    x0, y0, z0 = (V(e) for e in c["corner"])
    x1, y1, z1 = x0 + V(c["length"]), y0 + V(c["width"]), z0 + V(c["height"])
    cr = V("clr_remove")
    assert (x0 + x1) / 2 == pytest.approx(V("usb_x")) and x1 - x0 >= V("usb_plug_w") + 2 * cr - 1e-9
    assert z0 <= V("usb_z - usb_plug_h / 2") - cr + 1e-9 and z1 >= V("usb_z + usb_plug_h / 2") + cr - 1e-9
    assert y1 > V("D") and y0 <= V("board_y0 + board_d") - cr + 1e-9                  # from J1's mouth out of the back face
    # the angled plug's envelope, clr_remove round it, and the well's floor over the 10 mm line
    assert x1 - x0 == pytest.approx(V("plug_w") + 2 * cr)
    assert z0 == pytest.approx(V("usb_z - plug_down") - cr) and z1 == pytest.approx(V("usb_z + plug_up") + cr)
    assert z0 >= V("grille_min_z") and V("plug_out") <= V("D") - V("board_y0 + board_d") - cr
    # the channel: cable_d + 2 clr_remove, flush with the back face, down through the floor's edge, its lips leaving chan_mouth
    ch = _feature("USB-C channel")["params"]
    assert V(ch["corner"][2]) < 0 and V(ch["corner"][2]) + V(ch["height"]) > V("well_z0")
    assert V(ch["corner"][1]) == pytest.approx(V("D - chan_w")) and V(ch["length"]) == pytest.approx(V("cable_d + 2 * clr_remove"))
    assert V("chan_mouth") < V("cable_d") < V("chan_w")
    for side in ("left", "right"):
        lp = _feature(f"USB-C channel lip {side}")["params"]
        assert V(lp["distance"]) == pytest.approx(V("(chan_w - chan_mouth) / 2"))       # each lip one 0.4 line
    assert _feature("USB-C well notch")["params"]["targets"] == ["zone_wall"]
    assert _feature("USB-C well round")["command"] == "solid.fillet" and V("usb_round") == 0.5
    assert "USB-C chamfer" not in airq.HIDDEN_CHAMFERS and "USB-C opening" not in S.features


def test_well_roof_bridge():
    assert V(airq.PRINT_BRIDGES["USB-C well roof"]) <= 10.0 and V(airq.PRINT_BRIDGES["USB-C well floor"]) <= 10.0
    assert V("well_rise") > 0 and V("well_x1 - well_x0 - 2 * well_rise") == pytest.approx(V("well_bridge"))
    pts = _feature("USB-C well roof profile")["params"]
    assert pts is not None


def test_slack_bay_recorded():
    assert airq.SLACK_BAY is None and len(airq.SLACK_BAY_REASON) > 40
