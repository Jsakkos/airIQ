"""airq_hold: the base holds the board, the zone wall, the SEN66 and the tongue, with rigid baffles in place of seals
(docs/superpowers/specs/2026-12-20-airq-rework-design.md, "Holding the parts", "Air without seals"; the lessons'
rules 8-10). Pure Python on the built script."""
import math

import pytest

import airq
import airq_hold as H
import snapfit

S = airq.build()
V = S.v


def _feature(name):
    for c in S.to_dict()["commands"]:
        if isinstance(c.get("params"), dict) and c["params"].get("name") == name:
            return c["params"]
    raise KeyError(name)


def test_cradle_ribs_a_quarter_high():
    """Rule 9: ribs over at least a quarter of the module's standing height, on both ends and the connector face."""
    assert V("cradle_h") >= 0.25 * V("sen_up") and V("cradle_h") >= 12.0
    faces = {r["face"] for r in H.CRADLE_RIBS}
    assert faces == {"left", "right", "front"}
    for r in H.CRADLE_RIBS:
        assert r["name"] in S.features, r["name"]
        assert V(r["z1"]) - V("sen_z0") >= 0.25 * V("sen_up") - 1e-9, r["name"]
        assert V("rib_lead") >= 0.5                                           # 45 deg lead-in on every rib's top
    assert V("crush_i") > 0
    # the ribs keep off the plug and its cable's bend, and off the inlets' air
    for r in H.CRADLE_RIBS:
        if r["face"] == "front":
            assert V(r["x1"]) <= V("plug_x0") - 0.5 or V(r["x0"]) >= V("plug_x1") + 1.5, r["name"]


def test_sen66_seats_rigidly():
    """It stands on rigid feet (the foam is gone), its port face on rigid stops at the datum sen_y1, its connector face
    behind front ribs set for the deepest module, and it is squeezed in x by crush ribs (in the layer plane)."""
    assert V("sen_z0") == pytest.approx(V("floor_t") + V("sen_seat"))
    for st in H.PORT_STOPS:
        f = _feature(st)
        assert V(f["corner"][1]) == pytest.approx(V("sen_y1"))               # the stop's face is the datum
    for r in H.CRADLE_RIBS:
        if r["face"] == "front":
            assert V(r["y1"]) == pytest.approx(V("sen_y0 - sen_d_tol - clr_align"))
    axes = {c["axis"] for c in H.CRUSH if c["holds"] == "sen66"}
    assert axes == {"x"} and all(V(c["interference"]) > 0 for c in H.CRUSH)


def test_outlet_collar_and_inlet_baffle_gaps():
    assert V("collar_bore") ** 2 * math.pi / 4 >= 346.0
    assert V("collar_gap") == V("clr_align") and V("baffle_gap") == V("clr_align")
    assert V("collar_y0") == pytest.approx(V("sen_y1 + collar_gap"))
    # the baffle stands between the collar and the inlets
    assert V("outlet_x + collar_od / 2") < V("baffle_x0") < V("baffle_x0 + iwall") < V("inlet_x0")
    assert not [b for b in S.bodies if "seal" in b or "gasket" in b or "foam" in b or "grommet" in b]
    # the bore's roof is printable: 45 deg flanks to a bridge no wider than 10
    assert V("bore_bridge") <= 10.0 and "outlet bore roof" in airq.PRINT_BRIDGES


def test_tongue_in_rigid_grooves():
    assert not [k for k in airq.SPRINGS if "tongue" in k]
    tc = [c for c in H.CRUSH if c["holds"] == "tongue"]
    assert tc and all(c["axis"] in ("x", "y") and V(c["interference"]) > 0 for c in tc)
    # the VEML7700 behind the light window
    assert V("tongue_x1 - veml_x") == pytest.approx(V("lsw_x"), abs=0.3)
    assert V("tongue_z0 + tongue_t + veml_z") == pytest.approx(V("lsw_z"), abs=0.3)
    # the grooves' ceilings are 45 deg (held by their faces, the tongue's ends stop them in x)
    for side in ("L", "R"):
        assert f"Tongue groove {side}" in S.features
    assert V("tongue_lead") >= 0.5


def test_board_located_at_both_ends_of_each_free_edge():
    """Rule 8 on the rear and front edges: a holder within 10 of each end (the pins count for the ends they're
    near); the one end held through the board's stiffness has its lift bounded."""
    x0, x1 = V("board_x0"), V("board_x0 + board_w")
    yf, yr = V("board_y0"), V("board_y0 + board_d")
    ends = {("rear", "left"): (x0, yr), ("rear", "right"): (x1, yr), ("front", "left"): (x0, yf), ("front", "right"): (x1, yf)}
    held = {}
    for h in H.BOARD_HOLDERS:
        if h["kind"] == "stiffness":
            held[(h["edge"], h["end"])] = h
            continue
        x, y = V(h["x"]), V(h["y"])
        for key, (ex, ey) in ends.items():
            if abs(x - ex) <= 10.0 and abs(y - ey) <= 10.0:
                held.setdefault(key, h)
    assert set(held) == set(ends), set(ends) - set(held)
    assert [k for k, h in held.items() if h["kind"] == "stiffness"] == [("front", "left")]
    assert H.board_corner_lift(V) <= 1.0
    for h in H.BOARD_HOLDERS:
        if h["kind"] == "v-lip":
            assert h["name"] in S.features and V("lip_grip") >= 0.5             # 45 deg underside, over the top by lip_grip


def test_board_pins_hold_by_crush_ribs():
    bc = [c for c in H.CRUSH if c["holds"] == "board"]
    assert {c["name"] for c in bc} >= {"Board pin H1 crush", "Board pin H2 crush"}
    assert all(c["axis"] == "radial" and V(c["interference"]) > 0 for c in bc)
    assert V("pin_d") == pytest.approx(V("hole_d - 2 * clr_align"))
    assert V("pin_top") >= V("board_z0 + board_t") + 0.5                     # through the board, its tip chamfered
    assert V("lip_gap_r") >= V("clr_align") + V("board_bow") - 1e-9          # the far rear corner takes the bow


def test_zone_wall_cannot_slide_or_lift():
    for key in H.ZONE_WALL_KEYS:
        assert key in S.features
    assert V("spigot_d + 2 * clr_align") <= V("spigot_d") + 0.31
    for name in ("Zone wall pad H1", "Zone wall pad H2"):
        f = _feature(name)
        assert V(f["base"][2]) + V(f["height"]) == pytest.approx(V("board_z0"))
    # its ledge closes to clr_align from the lip; the drawer is an open notch with a lead-in, no grooves
    assert V("ledge_y0") == pytest.approx(V("wall + clr_align"))
    assert "Drawer notch" in S.features and "Drawer lead-in" in S.features
    assert not [f for f in S.features if f.startswith("Drawer groove")]


def test_springs_lie_in_their_layers():
    for name, sp in airq.SPRINGS.items():
        axis = H.turned(sp["axis"], airq.PRINT_PARTS[sp["part"]]["turns"])
        assert abs(axis[2]) <= 0.01, (name, axis)
        assert snapfit.strain(sp["t"], sp["delta"], sp["L"]) <= snapfit.STRAIN_MAX, name


def test_turned_follows_the_print_turns():
    assert H.turned((0, 1, 0), [("x", 120)]) == pytest.approx((0, math.cos(math.radians(120)), math.sin(math.radians(120))))
    assert H.turned((1, 0, 0), [("y", 90)]) == pytest.approx((0, 0, -1))
