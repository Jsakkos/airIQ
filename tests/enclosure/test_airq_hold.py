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
        assert _profile_top(S, name) == pytest.approx(V("board_z0"))                  # a frustum up to the board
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


# --- Task 6: the hood's lock snaps and its location ------------------------------------------------------------------

def test_snap_beams_run_along_the_slope():
    """Each snap's beam runs along the face's slope (horizontal in the hood's face-down print: it bends within the
    layers) and flexes in x; every snap is listed in SPRINGS (test_springs_lie_in_their_layers turns it)."""
    slope = (0.0, V("sin_t"), V("cos_t"))
    names = [f"hood snap {sn['side']}{sn['n']}" for sn in H.SNAPS]
    assert len(names) >= 4 and {sn["side"] for sn in H.SNAPS} == {"L", "R"}
    for name in names:
        sp = airq.SPRINGS[name]
        assert sp["part"] == "shell" and sp["axis"] == pytest.approx(slope)
        assert abs(H.turned(sp["axis"], airq.PRINT_PARTS["shell"]["turns"])[2]) <= 0.01
        assert sp["L"] == V("snap_arm") and sp["t"] == V("wall")
    # the beam's underside in the print is a bridge from its root to the tip's web: <= 10 mm
    assert V("snap_arm + slot_g") <= 10.0 and V("web_h") <= 0.4


def test_snap_holds_20N_and_strain_ok():
    sp = H.snap_specs(V)
    assert sp["hold_N"] >= 20.0
    assert sp["strain"] <= snapfit.STRAIN_MAX and sp["release_strain"] <= snapfit.STRAIN_MAX
    assert sp["release_ok"] and sp["release_travel"] >= V("lock_d - clr_remove")      # the catch clears the ledge
    assert V("lock_d - clr_remove") >= 0.4                                              # what it holds by


def test_catch_is_square_with_a_lead_in():
    """The catch's hold face is perpendicular to the hood's lowering direction (z) and its entry face is 45 deg."""
    for side in ("L", "R"):
        pts = H.catch_profile(V, side)                       # (x, z): hold face, inner face, lead-in
        (x0, z0), (x1, z1), (x2, z2), (x3, z3) = pts
        assert z0 == pytest.approx(z1) and abs(x1 - x0) == pytest.approx(V("lock_d"))          # the hold face, level
        assert x2 == pytest.approx(x1) and z1 - z2 == pytest.approx(V("lock_h"))                # the straight face
        assert math.degrees(math.atan2(abs(z2 - z3), abs(x3 - x2))) == pytest.approx(45.0)      # the lead-in
        assert abs(x3) == pytest.approx(V("inner_x"))


def test_release_pockets_are_closed():
    """Each release pocket runs from the base's underside to its catch, inside the rail: clear of the sensor zone's tub
    (a skin of the rail left inside it), closed outside by the hood's side wall, and below every opening."""
    pockets = H.release_pockets(V)
    assert len(pockets) == len(H.SNAPS)
    for (x0, y0, z0, x1, y1, z1), sn in zip(pockets, H.SNAPS):
        ax0, ax1 = sorted((abs(x0), abs(x1)))
        assert z0 <= 0.0                                                   # open to the underside only
        assert ax0 >= V("tub_x") + 0.6 - 1e-9                              # the rail's skin stays inside it
        assert ax1 <= V("inner_x") + 1e-9                                  # closed by the hood's side wall
        assert z1 == pytest.approx(V("snap_hold_z + lock_play"))           # it ends at the catch's ledge
        assert y1 - y0 == pytest.approx(V("release_w")) and ax1 - ax0 == pytest.approx(V("release_t"))
        cy = (y0 + y1) / 2
        assert V("hood_wall_y0") <= cy <= V("hood_wall_y1")
    assert z1 < V("zw_z0")


def test_side_walls_located_without_springs():
    """Each side wall's lower edge sits between the rail (inside) and the base's outer lip (outside), each within
    clr_remove: the joint takes racking without the snaps."""
    inner_gap = V("inner_x") - (V("tub_x") + V("iwall"))
    outer_gap = (V("W / 2") - V("side_lip_t")) - (V("inner_x") + V("hood_foot_t"))
    assert 0 < inner_gap <= V("clr_remove") + 1e-9 and 0 < outer_gap <= V("clr_remove") + 1e-9
    assert V("side_lip_h") >= 1.0 and V("side_lip_t") >= 0.8 and V("hood_foot_t") >= 0.8
    for name in ("Side lip L", "Side lip R", "Hood foot rebate L", "Hood foot rebate R"):
        assert name in S.features


def _profile_top(s, name):
    """The highest z of a revolved feature's profile (airq.cone draws it on XZ as (x, -z))."""
    i = next(i for i, c in enumerate(s.commands) if c["command"] == "sketch.create" and c["params"].get("name") == f"{name} profile")
    line = next(c for c in s.commands[i:] if c["command"] == "sketch.line")
    return max(-s.v(p[1]) for p in line["params"]["points"])
