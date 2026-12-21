"""The airQ enclosure (Plan 3 Task 3a, R22, R24-R29): enclosure/src/airq.py and its check design.

Fast tests (CI included): the generator's names and parameters, R22's envelope, the board pose
against the layout study, the SEN66's pose (R17, R12), the positions read from their sources
(R27), the grille and air-path arithmetic (R18, R25, R26, M4), and the shell's insertion
arithmetic. SolidCraft tests (skipped without solidcraft-cli) cover the build and its bounding
box; the check design (interference 0 with every reference, the cables' keep-outs, the air
probes and the shell's sweep; the measured air sections; the gaskets touching what they seal);
and the rebuild over wall 1.6 / 2.4 and clr_* +-0.1.
"""
import json
import math
import re
import subprocess
from dataclasses import replace

import pytest
import yaml

import airq
import airq_check
import airq_face as F
import airq_hold as H
import board_sources as B
import encbuild
import layout_study as L
import ref_epd
import ref_sen66
from sclib import ENCLOSURE, REPO, interface

S = airq.build()
V = S.v
# positions Task 3b needs (task-3-scope, M6), fixed here as parameters
FACE = ["panel_x0", "panel_s0", "bezel", "window_xc", "pocket_x0", "pocket_x1", "led_f0", "led_h_slot", "led_len", "led_z",
        "guide_t", "adapter_x", "adapter_s", "adapter_t", "ffc_len", "j7_x0", "j7_x1", "sw_x", "sw_z", "dot_f", "dot_d",
        "lsw_x", "lsw_z", "lsw_d", "in_z0", "in_z1", "in_f_x0", "in_f_x1", "in_s_y0", "in_s_y1",
        "out_z0", "out_z1", "out_x0", "out_xm0", "out_xm1", "out_x1", "exh_x0", "exh_x1", "exh_z0", "exh_z1",
        "usb_x", "usb_z", "usb_well", "usb_round", "well_x0", "well_x1", "well_z0", "well_z1", "chan_x0", "chan_x1",
        "win_x0", "win_x1", "win_s0", "win_s1", "win_bevel", "win_r", "win_open_t",
        "ffc_w", "ffc_t", "ffc_r", "ffc_s_c3", "ffc_s_b0", "ffc_t_a", "ffc_x_m", "ffc_xc", "ffc_x_c1", "ffc_insert", "ffc_service_dz",
        "hold_s0", "hold_s1", "hold_t0", "hold_t1", "hold_x0", "hold_x1",
        "led_x0", "led_x1", "led_s0", "led_s1", "gd_t0", "gd_t1", "gd_sg", "gd_s0", "gd_y_e", "gd_l1x0", "gd_l1x1", "gd_l2x0", "gd_l2x1", "crease_y0", "crease_squeeze",
        "dot_s", "flex_s0", "flex_s1", "flex_x0", "flex_x1", "flex_stop", "y_pad", "sw_tip", "rod_y0"]


FORBIDDEN_FEATURE = re.compile(r"screw|insert|boss|pilot|grommet|gasket|foam|seal|hcho|sfa40|key\b|finger|latch", re.I)
FORBIDDEN_PARAM = ("sfa_", "hg_", "lid_", "pad_", "ring_", "wiper_", "grommet", "boss")


def _feature_names(s) -> list[str]:
    return [c["params"]["name"] for c in s.to_dict()["commands"]
            if c["command"] != "parameters.add" and isinstance(c.get("params"), dict) and "name" in c["params"]]


def test_one_build():
    """The airQ rework (2026-12-20): one fastener-free build named airq, no variant switch."""
    assert airq.build.__code__.co_argcount == 0
    assert S.design == "airq"


def test_bodies():
    assert set(S.bodies) == {"shell", "dot", "base", "zone_wall", "light_guide", "led_mask", "gap_stop", "adapter_keeper"}


def test_no_fastener_seal_or_sfa40_feature():
    assert not [n for n in _feature_names(S) if FORBIDDEN_FEATURE.search(n)]
    assert not [n for n in S.params if n.startswith(FORBIDDEN_PARAM)]


def test_bodies_and_plan_parameters():
    # the plan's names (Task 4 reuses them); the plan's `floor` is floor_t (SolidCraft reserves floor)
    for name in ("W", "D", "H", "tilt_deg", "wall", "floor_t", "grille_min_z", "slot_w",
                 "clr_align", "clr_remove", "clr_snap", "lip"):
        assert name in S.params, name
    for name in FACE:
        assert name in S.params, name


def test_r22_envelope():
    assert (V("W"), V("D"), V("H"), S.params["tilt_deg"].value, V("lip")) == (95.0, 55.0, 51.0, 30.0, 15.0)
    m = airq.MODEL
    assert L.min_depth(m, 0) <= V("D")                     # the lip layout fits 55 deep
    assert L.min_face_height(m) <= V("H") - 0.8            # the study's face plus the ledge's 1 mm


def test_board_pose_satisfies_the_layout_study():
    """The model's board (front-bottom corner at board_y0, board_z0) is a feasible pose of the
    study: every half-plane holds, and the LED/guide corner binds."""
    fy, fz = V("board_y0"), V("board_z0")
    for a, b, c, name in L.constraints(airq.MODEL, 0):
        assert a * fy + b * fz <= c + 1e-6, name
    front = next(c for a, b, c, n in L.constraints(airq.MODEL, 0) if n.startswith("front slope"))
    assert -V("cos_t") * fy + V("sin_t") * fz == pytest.approx(front, abs=1e-6)


def test_sen66_pose_keeps_r17_and_the_zone_rule():
    """The module stands (long axis along x, port face vertical, R17), its port face to the rear
    (the placement maps the module's port normal, -z, to +y) and its top under the zone wall."""
    m = airq_check.placements(S)[0]["matrix"]
    rot = [row[:3] for row in m]
    assert [rot[i][2] for i in range(3)] == [0, -1, 0]        # module +z -> world -y: ports (-z) face +y
    assert [rot[i][0] for i in range(3)] == [-1, 0, 0]        # long axis along x
    det = (rot[0][0] * (rot[1][1] * rot[2][2] - rot[1][2] * rot[2][1]) - rot[0][1] * (rot[1][0] * rot[2][2] - rot[1][2] * rot[2][0])
           + rot[0][2] * (rot[1][0] * rot[2][1] - rot[1][1] * rot[2][0]))
    assert det == 1
    assert V("sen_top") + V("zone_gap") == pytest.approx(V("zw_z0"))
    assert V("board_z0") >= V("zw_z1")                         # the zone rule: electronics above
    y_slant = (V("zw_tf") + V("zone_t") + (V("sen_top") - V("lip")) * V("sin_t")) / V("cos_t")
    assert V("sen_y0") >= y_slant                              # its front top edge behind the slant
    assert V("sen_x0") >= -V("tub_x") and V("sen_x1") <= V("tub_x")


def test_positions_are_read_from_their_sources():
    """R27: every board and reference position the design uses equals its source."""
    main, tongue = interface()["mechanical"]["main"], interface()["mechanical"]["tongue"]
    sen, epd = ref_sen66.build().v, ref_epd.build().v
    x0, ztop = V("board_x0"), V("board_z0") + V("board_t")
    assert V("sw_x") - x0 == main["button"]["actuator_center_x"]
    assert V("sw_z") - ztop == pytest.approx(main["button"]["actuator_center_z"])
    assert V("led_z") - ztop == pytest.approx(main["leds"]["light_center_z"])
    assert (V("j7_x0") + V("j7_x1")) / 2 - x0 == pytest.approx(main["fpc"]["center_x"])
    assert V("j7_x1") - V("j7_x0") == pytest.approx(float(re.search(r"body ([\d.]+) wide", (REPO / "hardware/interface.yaml").read_text()).group(1)))
    assert V("usb_x") - x0 == pytest.approx(main["usb_c"]["center_x"])
    assert V("usb_z") - ztop == pytest.approx(main["usb_c"]["shell"][1] / 2)
    assert V("tongue_x1") - V("lsw_x") == pytest.approx(tongue["veml7700"]["window_center"][0])
    assert V("lsw_z") - V("tongue_z0") - V("tongue_t") == pytest.approx(tongue["veml7700"]["window_center"][2])
    assert V("sen_x1") - V("outlet_x") == pytest.approx(sen("outlet_x"))
    assert V("sen_top") - V("outlet_z") == pytest.approx(sen("outlet_y"))
    assert V("outlet_d") == sen("outlet_d")
    assert V("panel_x0") + V("panel_l") - V("window_xc") == pytest.approx(epd("va_far") + epd("va_w") / 2)
    h = main["mounting_holes"]["centers"]
    assert (V("h1_x") - x0, V("board_y0") + V("board_d") - V("h1_y")) == pytest.approx(tuple(h[0]))
    # U2 (buck): layout.yaml placement and its footprint's courtyard (interface.yaml has no U2)
    place = yaml.safe_load((REPO / "hardware/src/main/layout.yaml").read_text())["placement"]
    u2 = B.layout_part("U2")
    assert u2["center"] == tuple(place["U2"]["at"][:2])
    (bx0, by0), (bx1, by1) = u2["box"]
    assert bx0 < u2["center"][0] < bx1 and by0 < u2["center"][1] < by1
    assert B.layout_part("U4")["center"] == tuple(place["U4"]["at"][:2])


BOARD_NUMBERS = {57.0, 42.4, 12.8, 20.5, 18.35, 1.95, 28.8, 7.75, 24.6, 3.16, 8.94, 7.35, 67.5, 2.7, 25.4, 4.25, 2.95,
                 12.36, 8.55, 57.4, 22.8, 5.99}


def _code_numbers(path):
    """Numbers in a generator's code: numeric literals and the numbers inside expression strings,
    leaving out docstrings and the comments given to parameters (the third argument of p(...))."""
    import ast
    tree = ast.parse(path.read_text(encoding="utf-8"))
    skip = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(node, (ast.Module, ast.FunctionDef)) and body and isinstance(body[0], ast.Expr) \
                and isinstance(body[0].value, ast.Constant):
            skip.add(id(body[0].value))
        if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) in ("p", "param"):
            for a in node.args[2:3]:
                skip.add(id(a))
                skip.update(id(n) for n in ast.walk(a))
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and id(node) not in skip:
            if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                out.append(float(node.value))
            elif isinstance(node.value, str):
                out += [float(x) for x in re.findall(r"(?<![\w.])\d+\.\d+(?![\w.])", node.value)]
    return out


def test_generator_retypes_no_board_numbers():
    """R27: the generators' code carries no copies of the boards' or references' numbers."""
    for f in ("airq.py", "airq_check.py", "enclosure_common.py"):
        found = BOARD_NUMBERS & set(_code_numbers(ENCLOSURE / "src" / f))
        assert not found, (f, found)


def test_distances_answered_by_the_layout():
    d = airq_check.distances(S)
    assert d["antenna_to_sen66"] >= 15 and d["antenna_to_usb_plug"] >= 15          # R12
    assert d["tongue_to_u3"] >= 20 and d["tongue_to_u2"] >= 20                     # plan
    assert d["h1_to_usb_c_centre"] <= 8.0                                            # support boss within 8 mm
    assert d["h1_free_above_plenum"] <= 2.5                                         # M7: braced to 2.1 under the board
    assert 0 < d["antenna_end_to_rear_wall"] < 1.0


def test_air_paths_by_their_parameters():
    """R25 from the parameters (the check design measures the same on the geometry)."""
    assert V("port_gap") * (V("zw_z0") - V("floor_t")) >= 77.3                       # inlets: the gap
    assert math.pi * V("outlet_bore_d") ** 2 / 4 >= 330.1                            # outlet: the plate's bore
    assert V("outlet_bore_d") > V("outlet_d")


def test_tongue_leaves_the_intake_rows_open():
    """M4: the tongue is set back from the lip; the band's holes in front of it (and the light window) feed a channel
    whose side exits pass at least their open area."""
    exits = 2 * V("tongue_gap") * (V("ledge_z0") - V("tongue_z0") - V("tongue_t"))
    x0, x1 = V("tongue_x1 - tongue_w"), V("tongue_x1")
    n = sum(1 for u, _, _ in airq.BANDS["intake"]["holes"]["intake front"] if x0 <= u <= x1)
    in_front = n * math.pi * V("band_d") ** 2 / 4 + math.pi * V("lsw_d") ** 2 / 4
    assert n > 0 and exits >= in_front
    assert V("tongue_z0") + V("tongue_t") + V("tongue_parts_h") <= V("ledge_z0")     # under the ledge


def _feature(name):
    return next(c["params"] for c in S.commands if c["params"].get("name") == name)


def test_shell_keeps_clr_remove_off_its_datums():
    """Review N1: the shell sits on the floor (z) and against the rear wall's front face (y); at
    the lip it keeps clr_remove: its side walls end clr_remove behind the lip's inner face, its
    slope stops crease_gap above the lip's top (a fixed gap since R57)."""
    lip = _feature("Lip to the base")
    y1 = V(lip["corner"][1]) + V(lip["width"])
    z1 = V(lip["corner"][2]) + V(lip["height"])
    assert y1 == pytest.approx(V("wall") + V("clr_remove")) and z1 == pytest.approx(V("lip") + V("crease_gap"))
    crease = _feature("Crease seat")
    assert V(crease["corner"][2]) + V(crease["height"]) == pytest.approx(V("lip") + V("crease_gap"))
    # the datums: the side walls end on the rear wall (y) and stand on the floor (z)
    assert V(_feature("Rear wall seat")["corner"][1]) == pytest.approx(V("D") - V("wall"))
    assert V(_feature("Floor seat")["height"]) - V("wall") == pytest.approx(V("floor_t"))


def test_cables_install_with_their_plugs_on():
    """Review I2: the zone wall's drawer is open to its left end, so its cables are laid in from the side: no plug
    passes a closed opening (the GH plug, up to 10.75 x 4.25, passes none at all)."""
    notch = _feature("Drawer notch")
    assert V(notch["corner"][0]) < V("-inner_x + clr_remove")                     # through the zone wall's left end
    assert V(notch["corner"][0]) + V(notch["length"]) == pytest.approx(V("pt_x1"))
    assert airq_check.PLUG_PASSES == ()


def test_zone_wall_is_held():
    """Review N5: the zone wall sits on the standoffs' spigots and carries pads up to the board, so the board
    (held by the base, Task 4) keeps it down: no gap between its pads and the board's underside."""
    assert _profile_top(S, "Zone wall pad H1") == pytest.approx(V("board_z0"))      # a frustum up to the board
    assert V(_feature("Standoff H1")["height"]) == pytest.approx(V("zw_z0 - floor_t + 0.5"))   # up to the zone wall only
    assert V("spigot_h") > 0


def test_plug_room_at_the_deepest_module():
    """Review round 3, B2: a 21.8 module's plug and cable bend (their keep-outs moved sen_d_tol
    forward with its connector face) stay clr_remove clear of the zone wall's slant, in the pocket
    over them; the slant keeps 1.3 there."""
    tb = V("zw_tf + zone_t")
    mid = V("sen_top - sen_up / 2")
    front = V("sen_y0 - sen_d_tol")
    for y, z in ((front - 6.0, mid + 2.5), (front - 6.94, mid + 0.7)):        # the plug's and the bend's top front corners
        depth = y * V("cos_t") - (z - V("lip")) * V("sin_t")                  # t of the corner
        assert depth >= tb - V("plug_room_d") + V("clr_remove") - 1e-9, (y, z, depth)
        assert V("plug_room_z0") < z < V("plug_room_z1")
    assert V("zone_t") - V("plug_room_d") >= 1.2


def test_face_positions_follow_their_parts():
    assert V("dot_f") == pytest.approx(V("lip") + (V("sw_z") - V("lip")) / V("cos_t"))   # on SW1's push axis
    assert V("sw_x") - V("dot_d") / 2 > V("panel_x0") + V("panel_l") + V("clr_remove") + 1.2   # right of the pocket
    zf = airq.BANDS["intake"]["holes"]["intake front"][0][1]
    assert zf - V("band_d") / 2 >= V("grille_min_z") and zf + V("band_d") / 2 <= V("ledge_z0")   # the band's row under the ledge
    led_inner_z = V("lip") + (V("led_f0") - V("lip")) * V("cos_t") - V("wall") * V("sin_t")
    assert led_inner_z >= V("ledge_z1")                                             # LED slot above the ledge
    s_top = V("panel_s0") + V("panel_w")
    assert V("lip") + s_top * V("cos_t") - (V("bezel") + V("panel_t")) * V("sin_t") <= V("H") - V("wall")
    assert V("adapter_t") <= V("zw_tf")                                             # adapter in front of the zone wall
    assert V("in_f_x0") < V("lsw_x") < V("in_f_x1")                                   # the light window in the band


def test_window_and_pocket_follow_the_panel():
    """3b-1 feature 1: the window is the active area (3.00 from the far end, 3.82 from the long
    edges, 66.90 x 29.06) and the pocket is the panel plus clr_remove, with the block's room."""
    epd = ref_epd.build().v
    assert (V("aa_w"), V("aa_h"), V("aa_far"), V("aa_edge")) == pytest.approx((66.90, 29.06, 3.00, 3.82))
    assert V("panel_x0") + V("panel_l") - V("win_x1") == pytest.approx(3.00)
    assert V("win_s0") - V("panel_s0") == pytest.approx(3.82) and V("panel_s0") + V("panel_w") - V("win_s1") == pytest.approx(3.82)
    assert V("win_x1") - V("win_x0") == pytest.approx(66.90) and V("win_s1") - V("win_s0") == pytest.approx(29.06)
    assert V("win_open_t") < V("bezel")                                     # a land is left at the panel
    assert V("pocket_x1") - (V("panel_x0") + V("panel_l")) == pytest.approx(V("clr_remove"))
    assert V("panel_x0") - V("block_out") - V("pocket_x0") == pytest.approx(V("clr_remove"))   # room for the hatched block
    assert V("pocket_x0") >= -V("inner_x") - 1e-9                           # inside the side walls
    assert V("block_out") == pytest.approx(epd("block_out")) == pytest.approx(4.6)


def test_ffc_route_length_and_service_lift():
    """3b-1 feature 2 (R42: at most three 45-degree direction-change folds, made once at assembly over a jig; R49):
    the FFC is 12.5 x 0.3; the keep-out's pieces show at most three folds (flat, 45 deg, no radius, not re-flexed)
    and one radiused bend into J7 of inner radius >= 1 (the only bend that moves); its centre line plus the two
    insertions fills the bought 73 mm; at both ends of the FFC's length tolerance and of the insertion's, the
    jog (inside its limits) takes the difference, so there is no slack to place and no bow; and with both ends
    plugged in, the shell can be lifted the service distance with 3 mm or more over the allowance, also for the
    shortest FFC."""
    g = F.ffc_geometry(V, V("ffc_s_c3"))
    assert (V("ffc_w"), V("ffc_t")) == pytest.approx((12.5, 0.3))
    folds = airq_check.ffc_folds(S)                                                  # from the pieces' shared edges and depths
    assert 1 <= len(folds) <= 3 and len(folds) == g["creases"] / V("ffc_crease"), folds     # at most three (R42), as the route counts
    assert all(f["angle"] == pytest.approx(45.0) and abs(f["dt"]) == pytest.approx(V("ffc_pitch")) for f in folds), folds
    assert V("ffc_r") - V("ffc_t") / 2 >= 1.0 and g["arc1"] > 0 and g["arc2"] > 0     # the J7 bend: inner radius >= 1
    assert 3.0 <= V("ffc_insert") <= 4.0                                              # J7's insertion: about 3.5 (hardware/README.md:167, :176)
    assert V("ffc_insert") - V("ffc_insert_tol") >= 3.0 - 1e-9 and V("ffc_insert") + V("ffc_insert_tol") <= 4.0 + 1e-9
    spare = V("ffc_len") - 2 * V("ffc_insert") - g["centre_len"]
    assert 0 <= spare < 0.01                                                        # the route is the bought length (the jog rounded up)
    assert V("ffc_len") == 73.0 and V("ffc_len_tol") == 1.0                         # a custom length, +-1 (to confirm)
    lo, hi = F._jog_limits(V)
    r_min, r_max = F.ffc_route_range(V)
    assert lo <= V("ffc_s_c3") <= hi
    assert hi <= V("ffc_s_b0") - V("ffc_w") / 2 + 1e-9                              # crease 3 ends before layer D's bend starts
    win = F.ffc_len_window(V)                                                       # R57: order a length inside it
    assert win[0] < V("ffc_len") < win[1], f"ffc_len {V('ffc_len')} is outside the jog's window {win}: set ffc_len (airq.py) inside it"
    margins = []
    for ln in (V("ffc_len") - V("ffc_len_tol"), V("ffc_len") + V("ffc_len_tol")):
        for ins in (V("ffc_insert") - V("ffc_insert_tol"), V("ffc_insert") + V("ffc_insert_tol")):
            sp = ln - 2 * ins - g["centre_len"]                                     # over (+) or short (-) at the nominal jog
            assert r_min - g["centre_len"] < sp < r_max - g["centre_len"], (ln, ins, sp)   # inside the jog's real range
            sc = F.ffc_fit(V, ln, ins)
            assert sc is not None and lo < sc < hi, (ln, ins, sc)
            gt = F.ffc_geometry(V, sc)
            assert gt["centre_len"] + 2 * ins == pytest.approx(ln, abs=1e-6)
            sv = F.ffc_service(V, gt, V("ffc_service_dz"), ln, ins)
            margins.append(sv["chain"] - sv["d_lift"] - V("ffc_service_margin"))
            assert sv["ok"] and margins[-1] >= 3.0, (ln, ins, sv)                   # service lift: 3 mm over the allowance, shortest FFC too
    # J7: the ribbon enters its mouth between D2 and D3, inside the 15.5 body, flat, 1 mm over the board
    leds = B.MAIN["leds"]["chain"]
    d2, d3 = V("board_x0") + leds[1]["center_x"] + 2.0, V("board_x0") + leds[2]["center_x"] - 2.0
    assert d2 < V("ffc_xc") - V("ffc_w") / 2 and V("ffc_xc") + V("ffc_w") / 2 < d3
    assert V("j7_x0") <= V("ffc_xc") - V("ffc_w") / 2 and V("ffc_xc") + V("ffc_w") / 2 <= V("j7_x1")
    assert V("ffc_z_j7") - V("board_z0") - V("board_t") == pytest.approx(B.MAIN["fpc"].get("slot_h", 1.0))
    path = F.ffc_path(V, g)
    assert path[-1][0] == pytest.approx(V("board_y0"), abs=0.02) and path[-1][1] == pytest.approx(V("ffc_z_j7"))
    assert path[-1][2] == 0.0 and g["l_v"] >= 0 and g["u"] > 0                      # horizontal into J7, a real route
    # the run under the LEDs stays below their faces; the adapter's mouth is where the route starts
    led_lo = V("board_y0") * V("sin_t") + (V("led_z") - 1.0 - V("lip")) * V("cos_t")
    assert V("ffc_s_c3") + V("ffc_w") / 2 <= led_lo - 0.29
    assert V("ffc_x_m") == pytest.approx(V("adapter_x") + V("ad_l") / 2)
    sv = F.ffc_service(V, g, V("ffc_service_dz"))
    assert sv["ok"] and sv["chain"] - sv["d_lift"] - V("ffc_service_margin") >= 3.0, sv   # service lift: 3 mm over the allowance
    # the contacts side and pin 1 (hardware/interface.yaml mechanical.main.fpc.pin_order)
    out = F.ffc_pin_outcome()
    assert out == {"creases": 3, "contacts_up": True, "pin1_x": 1, "mirrored": False}
    assert B.MAIN["fpc"]["pin1_x"] > B.MAIN["fpc"]["center_x"]                       # pin 1 on the viewer's right


def test_ffc_jog_takes_one_custom_length():
    """R57: whatever the coupons give, some nominal FFC length fits every corner of its tolerance and of the
    insertion's (the window `ffc_len_window`: 72.81 ... 73.14 at the defaults, 73.02 ... 73.12 at clr_remove 0.15,
    72.38 ... 73.17 at 0.30): a custom length, ordered after the coupons. The 73 mm in airq.py fits it for
    clr_remove 0.16 ... 0.30 (`test_ffc_route_length_and_service_lift`)."""
    lo, hi = F.ffc_len_window(V)
    assert hi - lo > 0.05, (lo, hi)                                                  # 0.33 at the defaults, 0.10 at clr_remove 0.15
    for ln in (lo + 1e-3, hi - 1e-3):
        for d in (-1, 1):
            for e in (-1, 1):
                L_, ins = ln + d * V("ffc_len_tol"), V("ffc_insert") + e * V("ffc_insert_tol")
                assert F.ffc_fit(V, L_, ins) is not None, (ln, L_, ins)


def test_adapter_holder_flanks_the_board():
    """Task 7: the holder is `adapter_keeper`, a black block stuck on the panel's back by the guide's adhesive pad
    over the adapter board's upper edge, along its whole length."""
    assert V("hold_s0") - (V("adapter_s") + V("ad_w") / 2) == pytest.approx(V("clr_remove"))      # clr_remove over the upper edge
    assert V("hold_t0") == pytest.approx(V("gd_t0")) and V("hold_t1") > V("adapter_t") - V("ad_pcb_t")  # pad to past the board's front
    assert V("hold_t1") < V("zw_tf")                                                               # short of the zone wall's depth
    assert V("hold_x0") == pytest.approx(V("adapter_x") - V("ad_l") / 2) and V("hold_x1") == pytest.approx(V("adapter_x") + V("ad_l") / 2)
    # it must not sit in the cables' strip (airq cable_params): the arm is above its top end
    assert V("hold_s0") * V("cos_t") + V("lip") - V("hold_t1") * V("sin_t") > V("zw_z1") + 2.6      # z above the strip's top


def test_led_slot_and_light_guide_follow_the_leds():
    """3b-1 feature 3: a 30 mm slot centred under the window; a clear guide whose entry faces are gd_clr in
    front of the four LED faces (at their real positions, 4.0 x 2.0 centred 1.0 above the board), whose
    legs end at the faces' top edge, and which keeps out of the FFC's strip into J7 and behind the panel."""
    leds = B.MAIN["leds"]["chain"]
    assert V("led_x1") - V("led_x0") == pytest.approx(30.0) and (V("led_x0") + V("led_x1")) / 2 == pytest.approx(V("window_xc"))
    for i, led in enumerate(leds, 1):
        assert V(f"led_d{i}_x") - V("board_x0") == pytest.approx(led["center_x"])
    assert (V("led_face_w"), V("led_face_h")) == pytest.approx((4.0, 2.0))
    assert V("led_z") - V("board_z0") - V("board_t") == pytest.approx(1.0)                  # the face's centre, 1.0 above the board
    assert V("gd_y_e") == pytest.approx(V("board_y0") - V("gd_clr"))
    assert V("gd_t0") >= V("bezel") + V("panel_t") + V("gd_pad") - 1e-9                   # behind the panel's back face and its pad
    assert V("gd_t1") - V("gd_t0") == pytest.approx(V("guide_t"))
    # R45: the feet are inside D1's and D2's faces (a line toward U4 enters their bodies); D3 and D4 are masked
    assert V("gd_l1x0") - (V("led_d1_x") - 2.0) == pytest.approx(V("gd_win_xm")) and V("gd_la_x1") <= V("led_d1_x") + 2.0
    assert V("gd_lb_x0") - (V("led_d2_x") - 2.0) == pytest.approx(V("gd_win_xm")) and V("gd_l1x1") <= V("led_d2_x") + 2.0
    assert V("gd_la_x1") < V("gd_lb_x0")                                                    # no guide face over the gap between D1 and D2
    assert V("gd_l2x0") < V("led_d3_x") - 2.0 and V("led_d4_x") + 2.0 < V("gd_l2x1")        # the mask covers D3 and D4
    # R50: the gap stop fills the gap between the feet with gd_clr of air to each (their side faces keep TIR), over the
    # FFC's run, its profile inside the leg's from stop_s0 up (so it keeps the leg's clearances)
    pts, x0, x1 = F.foam_stops()["gap_stop"]
    assert V(x0) - V("gd_la_x1") == pytest.approx(V("gd_clr")) and V("gd_lb_x0") - V(x1) == pytest.approx(V("gd_clr"))
    leg = F.guide_profile_pts()["leg"]
    assert pts[1:5] == leg[1:5] and V(pts[0][0]) > V(leg[0][0]) and V(pts[0][0]) < V("gd_sf")
    assert V("ffc_t_c") - V("ffc_t") / 2 - V("gd_t1") >= 1.0 - 1e-9 and V("gd_sc") > V("ffc_s_c3") + V("ffc_w") / 2   # 1.0 in front of the FFC's C run, the foot above it
    assert V("gd_l1x1") < V("ffc_xc") - V("ffc_w") / 2 and V("ffc_xc") + V("ffc_w") / 2 < V("gd_l2x0")   # the FFC's strip is clear
    assert V("gd_l1x1") - V("gd_l1x0") < 10.0 and V("gd_l2x1") <= V("board_x0") + V("board_w")
    zmin = V("lip") + V("gd_sg") * V("cos_t") - V("gd_t0") * V("sin_t")
    assert zmin >= V("lip") + V("crease_gap") + 0.2 - 1e-9                                  # no part of the guide lower than 0.4 over the lip's top
    assert V("gd_top_z") == pytest.approx(V("led_z") + V("led_face_h") / 2)                 # no surface sees over the LEDs
    assert V("panel_s0") - V("clr_remove") - V("led_s1") >= 0.9                                  # a bar of about 1 between slot and pocket


def test_guide_fits_come_from_the_clearances():
    """Review I2: the guide's fits are clr_align / clr_remove, not literals (a coupon result moves them), and the
    bar's gap to the panel (the adhesive pad that holds the guide) is clr_remove."""
    assert V("gd_tg") == V("clr_align") and V("gd_clr") == V("clr_remove")
    assert V("gd_t0") - (V("bezel") + V("panel_t")) == pytest.approx(V("gd_pad"))            # the adhesive pad (R57: not a fit)
    assert V("gd_rec") >= V("clr_remove")                                          # the tongue's face is behind the face
    assert V("led_s1") - V("led_s0") - 2 * V("gd_tg") > 0.4                         # a visible tongue


def test_guide_delivers_light_to_the_exit():
    """R48, analytic: a 3-D Monte Carlo ray trace of the guide as built (its four prisms), every face bare (TIR at
    39.6 deg, else the ray leaves), Fresnel losses at the entry and the exit. D1 and D2 each deliver at least 3 %
    of their emission to the exit, bare and with the adhesive pad on the bar's front (worst case: all of it). No
    ray gets there in a straight line: each delivered ray reflects at least twice (the foot facet, then the bottom
    facet). The lit x-span is reported, not asserted even: the line's ends get no direct light (README, "To
    confirm"); that, and the 3 % itself, are for the print to confirm."""
    assert 90 - S.params["tilt_deg"].value > airq_check.CRIT_DEG + 10              # the foot facet's incidence (60 deg)
    x0, x1 = V("led_x0") + V("gd_tg"), V("led_x1") - V("gd_tg")
    for pad in (False, True):
        d = airq_check.guide_delivery(S, pad=pad)
        for led in ("D1", "D2"):
            assert d["leds"][led]["fraction"] >= 0.03 and d["leds"][led]["delivered"] >= 200, (pad, d)
        assert d["min_reflections"] >= 2, d
        assert d["exit_x"] == pytest.approx((x0, x1))
        lo, hi = d["lit_x"]
        assert x0 <= lo < d["lit_x90"][0] < d["lit_x90"][1] < hi <= x1, d             # the lit span, inside the exit
        assert sum(d["bins"]) == sum(q["delivered"] for q in d["leds"].values())


def test_guide_light_stays_off_the_crease_the_sensor_and_u4():
    """3b-1 feature 3: from every non-exit surface of the guide, every straight line to the light
    sensor, to the lip's window and to the crease (the 0.2 parting line's front, which the foam tape
    plugs) crosses at least 1.2 mm of opaque material; no line from an LED face, a foot's entry face or any
    exposed face of the guide (sides and ends included, fine x) reaches the MS5611 (R13, R50), and without
    `gap_stop` the check finds the hole it closes (the D2 foot's tail-side face, through the D1-D2 gap). About
    2 % of D3's and D4's emission passes `led_mask`'s edges (stated, R50)."""
    paths = airq_check.light_paths(S)
    for name, (length, _) in paths.items():
        assert length >= 1.2 - 1e-6, (name, length)
    # the crease seal: the lip's top to the shell's lowest plane, over 1.2 of foam
    assert V("wall") - V("crease_y0") >= 1.2                                                 # foam tape: 1.2 or more along the line


def test_led_mask_leaks_about_2_percent():
    """R50 (stated, not a rule; split out, R57): about 2 % of D3's and D4's emission passes `led_mask`'s edges
    through its gd_clr (clr_remove) gap to their faces. It grows with that gap: under 3 % to clr_remove 0.25,
    3.8 % at 0.30 (README "Supported window per rule")."""
    leak = airq_check.mask_leak(S)
    for led in ("D3", "D4"):
        assert 0.01 < leak[led]["total"] < 0.03, leak                                 # the README's "about 2 %"


def test_ms5611_sees_no_led_or_guide_face():
    """R13 / R50 (split from the test above, R57: its clearance window is narrower): no straight line from an
    LED face, a foot's entry face or any exposed face of the guide (sides and ends included, fine x) reaches
    the MS5611, and without `gap_stop` the check finds the hole it closes (the D2 foot's tail-side face,
    through the D1-D2 gap). The lines pass behind gap_stop through the guide's gd_clr (clr_remove) slab in
    front of the LED faces, so the rule holds to clr_remove 0.20 (README "Supported window per rule")."""
    sight = airq_check.ms5611_sight(S)
    assert sight["unblocked"] == {"led_faces": 0, "entry_windows": 0, "guide_faces": 0}, sight["unblocked"]
    assert sight["samples"]["entry_windows"] == 98 and sight["samples"]["guide_faces"] > 15000, sight["samples"]
    faces = sight["faces"]
    assert {"D1 foot end x -3.80", "D2 foot end x 1.30", "D2 foot entry", "bar face 2", "tongue face 1"} <= set(faces), sorted(faces)
    hole = airq_check.guide_surface_sight(S, stops=False)
    assert hole["all"][1] > 0 and hole["D2 foot end x 1.30"][1] > 0                  # without the stop: the R13 hole
    assert {k for k, r in hole.items() if r[1] and k != "all"} <= {"D2 foot end x 1.30", "D2 foot face 4"}


def test_panel_top_keeps_clr_remove_under_the_top_wall():
    top_z = V("lip") + (V("panel_s0") + V("panel_w")) * V("cos_t") - (V("bezel") + V("panel_t")) * V("sin_t")
    assert V("H") - V("wall") - top_z >= V("clr_remove") - 1e-9


def test_dot_and_flexure_on_sw1s_axis():
    """3b-1 feature 4: the dot is on SW1's push axis (the axis meets the face at the dot), top right; the flexure
    is the coupon's (flex_t, flex_len, flex_gap); the pad stops flex_gap short of the actuator tip; the hard
    stop lets the dot move flex_gap + the switch's travel and no more; beam stress stays small."""
    z_on_face = V("lip") + V("dot_s") * V("cos_t")
    assert z_on_face == pytest.approx(V("sw_z"))
    assert V("sw_x") - V("dot_d") / 2 > V("pocket_x1")
    assert (V("sw_travel"), V("sw_force")) == pytest.approx((0.2, 1.6))
    assert V("flex_s1") - V("flex_s0") >= V("flex_len") and V("flex_x1") - V("flex_x0") == pytest.approx(V("flex_w"))
    assert V("sw_tip") - V("y_pad") == pytest.approx(V("flex_gap"))
    assert V("rod_d") >= V("sw_aw")
    # the stop is SW1's body, reached after flex_stop along y: past the switch's travel, a few hundredths over
    assert V("flex_stop") == pytest.approx(V("flex_gap") + V("sw_travel") + V("flex_over")) and 0 < V("flex_over") < 0.1
    dot_travel = V("flex_stop") / V("cos_t")                                     # along the face's normal, to the stop
    k = 3 * 2100 * (V("flex_w") * V("flex_t") ** 3 / 12) / V("flex_len") ** 3     # N/mm, PETG 2100 MPa
    assert k * dot_travel < 1.0                                                  # the beam's own force at the stop, under the switch's 1.6 N
    assert 3 * V("flex_t") * dot_travel / (2 * V("flex_len") ** 2) < 0.005      # strain < 0.5 %


# --- SolidCraft --------------------------------------------------------------------------

def test_build_and_bounding_box(cli):
    r = encbuild.build("airq", cli, commit=False)
    box = encbuild.union(r["bodies"].values())
    assert box["min"] == pytest.approx([-47.5, 0.0, 0.0], abs=0.01)
    assert box["max"] == pytest.approx([47.5, 55.0, 51.0], abs=0.01)
    assert not r["warnings"]


@pytest.fixture(scope="module")
def check(cli):
    return airq_check.run(cli)


def test_no_interference_with_the_references(check):
    """R9: no shared volume between the enclosure, the references (ref_main included), the
    cables' keep-outs, the air probes and the shell's sweep along -z (I1)."""
    inter = check["interference"]
    assert inter["count"] == 0, [(p["a"], p["b"], p["volume_mm3"]) for p in inter["interferences"]]
    assert not inter["unchecked"]
    names = {b["name"] for b in check["measure"]["bodies"]}
    assert {"ko_sen66_plug", "ko_strip", "ko_j2_plug", "ko_j4_plug", "ko_tongue_plug", "shell_up_32"} <= names
    assert inter["checked"] > 380                                    # ref_main's 308 bodies included


def test_air_paths_are_free_sections(check):
    """R25 on the geometry: each probe is free air (interference 0) and its section is at least
    the port area its path serves; the plenum's branches carry their share of the outlet grille."""
    sec = airq_check.sections(check["measure"])
    for name, (_, need, _) in airq_check.AIR.items():
        if need:
            assert sec[name] >= need, (name, sec[name])
    for name, (got, need) in airq_check.branches(S, sec).items():
        if name in airq_check.REPORTED_BRANCHES:       # past the USB-C well: reported, as the band's shortfall (decision 4)
            assert got > 0, name
        else:
            assert got >= need, (name, got, need)
    assert airq_check.effective_outlet(S, sec) >= 296                                   # well over the mini's 296


def test_plugs_pass_their_openings(check):
    """Review I2 on the geometry: the open edges' ways out meet nothing of their parts."""
    plugs = check["plugs"]
    assert plugs["count"] == 0, [(p["a"], p["b"]) for p in plugs["interferences"]]
    assert plugs["checked"] == len(airq_check.PLUG_PASSES) + len(airq_check.OPEN_EDGES) + 1      # and the zone wall


def test_shell_nudged_meets_the_base_only_on_its_datums(check):
    """Review N1: the shell nudged 0.05 each way meets the base only when pushed into a datum (back
    against the rear wall, down onto the floor), and only on that face; forward, sideways and up it
    meets nothing, so a shell or base printed up to clr_remove off size still goes together."""
    assert airq_check.nudge_faults(check["nudge"], S) == []
    met = {p["a"] if p["a"] in airq_check.NUDGES else p["b"] for p in check["nudge"]["interferences"]}
    assert met == set(airq_check.NUDGE_DATUMS)


def test_rebuilds_over_wall_and_clearances(cli, tmp_path):
    """check_parameters: wall 1.6 and 2.4, every clr_* +-0.1, each back to its default."""
    states = [{"wall": "1.6 mm"}, {"wall": "2.4 mm"}, {"wall": "1.8 mm"}]
    for n in ("clr_align", "clr_remove", "clr_snap"):
        d = V(n)
        states += [{n: f"{d - 0.1:.2f} mm"}, {n: f"{d + 0.1:.2f} mm"}, {n: f"{d:.2f} mm"}]
    steps = []
    for st in states:
        steps += [{"command": "parameters.change", "params": {"changes": st}},
                  {"command": "document.inspect", "params": {"measure": True, "sketches": False, "timeline": "summary"}}]
    script = tmp_path / "walk.json"
    script.write_text(json.dumps({"commands": steps}), encoding="utf-8")
    out = tmp_path / "walk.out.json"
    proc = subprocess.run([cli, "run", str(script), "--in", str(ENCLOSURE / airq.OUTPUT), "--results", "--quiet",
                           "--json-out", str(out)], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    res = json.loads(out.read_text(encoding="utf-8"))
    vols = []
    for st, ins in zip(states, res[1::2]):
        bad = [f for f in ins["timeline"] if f.get("error") or f.get("warning")]
        assert not bad, (st, bad)
        assert len(ins["bodies"]) == len(S.bodies), st
        vols.append(sum(b["volume_mm3"] for b in ins["bodies"]))
    assert vols[1] > vols[2] > vols[0]                              # thicker walls, more material
    assert all(math.isclose(v, vols[2], rel_tol=1e-9) for v in vols[2::3])   # each back to the default


def _window_growth(t: float) -> float:
    """How far the screen window's opening reaches past the active area at depth t behind the face: the 45 deg bevel
    win_bevel, then the round win_r on its inner edge (tangent win_r * tan 22.5 along each face), then the wall."""
    c, r = V("win_bevel"), V("win_r")
    k = r * math.tan(math.radians(22.5))
    if t <= c - k / math.sqrt(2):
        return c - t
    if t <= c + k:
        return r - math.sqrt(max(r * r - (t - (c + k)) ** 2, 0.0))
    return 0.0


def test_window_over_the_active_area_with_a_facet_and_round(check):
    """3b-1 feature 1 on the geometry: the shell is open over the whole active area, solid round
    it (the ring's volume past the round is exact, so the window is the active area and no larger), and
    the plate facet and round take their volume off the outer edge; the pocket takes the panel's
    envelope plus clr_remove and the hatched block's room without touching the shell."""
    vol = airq_check.face_volumes(check["face"])
    assert ("fp_win_open", "shell") not in vol
    a, b, ot, bz = V("aa_w"), V("aa_h"), V("win_open_t"), V("bezel")
    assert _window_growth(ot) == pytest.approx(0.0, abs=1e-9)
    probe = (a + 2) * (b + 2)
    assert vol[("fp_win_ring", "shell")] == pytest.approx((probe - a * b) * (bz - ot - 0.05), rel=0.005)
    n = 4000
    edge = sum(probe - (a + 2 * _window_growth((i + .5) * ot / n)) * (b + 2 * _window_growth((i + .5) * ot / n))
               for i in range(n)) * ot / n
    assert vol[("fp_win_cham", "shell")] == pytest.approx(edge, rel=0.005)
    assert ("fp_pocket", "shell") not in vol and ("fp_block", "shell") not in vol


def test_ffc_keepout_is_the_route_and_the_holder_flanks_the_adapter(check):
    """3b-1 feature 2 on the geometry: `ref_ffc` is one body of exactly the route's volume (12.5 x 0.3,
    four layers cut by their creases and the bend over to J7), between the adapter's mouth and J7's, and
    it is in the main interference run (0 pairs: not crushed by, and clear of, every body); the holder
    arm lies clr_remove over the adapter board's upper edge."""
    bodies = {b["name"]: b for b in check["measure"]["bodies"]}
    ffc = bodies["ref_ffc"]
    assert ffc["volume_mm3"] == pytest.approx(airq_check.ffc_volume(S), rel=2e-3)
    lo, hi = ffc["bbox"]["min"], ffc["bbox"]["max"]
    assert lo[0] == pytest.approx(V("ffc_x_m"), abs=0.01) and hi[0] == pytest.approx(V("ffc_xc") + V("ffc_w") / 2, abs=0.01)
    assert check["interference"]["count"] == 0
    vol = airq_check.face_volumes(check["face"])
    assert vol[("fp_hold", "adapter_keeper")] == pytest.approx(0.05 * V("ad_l") * (V("hold_t1") - V("hold_t0")), rel=0.02)


def test_light_guide_on_the_geometry(check):
    """3b-1 feature 3 on the geometry: the light guide is one clear part from the slot's exit tongue to the
    LED faces' top edge, gd_clr in front of the LEDs, and clear of the FFC, the panel and the shell
    (interference 0 in the main run, including its raised copies along the shell's way down)."""
    bodies = {b["name"]: b for b in check["measure"]["bodies"]}
    lo, hi = bodies["light_guide"]["bbox"]["min"], bodies["light_guide"]["bbox"]["max"]
    assert hi[2] == pytest.approx(V("gd_top_z"), abs=0.01) and hi[1] == pytest.approx(V("gd_y_e"), abs=0.01)
    assert lo[0] == pytest.approx(V("led_x0") + V("clr_align"), abs=0.01) and hi[0] == pytest.approx(V("led_x1") - V("gd_tg"), abs=0.01)
    assert lo[2] >= V("lip") + V("clr_remove") + 0.0 - 1e-6                                      # off the parting line
    assert check["interference"]["count"] == 0
    names = {b["name"] for b in check["measure"]["bodies"]}
    assert {"guide_up_1", "guide_up_32", "mask_up_1", "mask_up_32", "stop_up_1", "stop_up_32", "ref_ffc", "led_mask", "gap_stop"} <= names
    mk = bodies["led_mask"]["bbox"]
    assert mk["max"][1] == pytest.approx(V("gd_y_e"), abs=0.02) and mk["min"][0] == pytest.approx(V("gd_l2x0"), abs=0.01)   # 0.2 in front of the LEDs
    gs = bodies["gap_stop"]["bbox"]
    assert gs["max"][1] == pytest.approx(V("gd_y_e"), abs=0.02) and gs["max"][2] == pytest.approx(V("gd_top_z"), abs=0.01)
    assert gs["min"][0] == pytest.approx(V("gd_la_x1 + gd_clr"), abs=0.01) and gs["max"][0] == pytest.approx(V("gd_lb_x0 - gd_clr"), abs=0.01)


def test_flexure_beam_stop_and_pad_on_the_geometry(check):
    """3b-1 feature 4 on the geometry: the beam's skin is flex_t thick; the pad rod ends flex_gap short of the tip with nothing in the gap;
    the whole shell, rod and dot clear every body (interference 0), at rest."""
    vol = airq_check.face_volumes(check["face"])
    assert vol[("fp_beam", "shell")] == pytest.approx((V("flex_w") - 1.0) * 1.0 * V("flex_t"), rel=0.01)
    assert vol[("fp_pad_end", "shell")] == pytest.approx(0.1, rel=0.02)
    assert ("fp_pad_gap", "shell") not in vol
    bodies = {b["name"]: b for b in check["measure"]["bodies"]}
    d = bodies["dot"]["bbox"]
    assert (d["min"][0] + d["max"][0]) / 2 == pytest.approx(V("sw_x"), abs=0.01)
    assert bodies["dot"]["volume_mm3"] == pytest.approx(3.14159 / 4 * V("dot_d") ** 2 * V("dot_depth"), rel=0.03)
    assert check["interference"]["count"] == 0


# --- Task 3b-2: the base openings and the Step 4 checks -----------------------------------

def _cuts(prefix):
    return [c["params"] for c in S.commands if str(c["params"].get("name", "")).startswith(prefix)]


def _lower_edge(q):
    """z of a cut's lowest point: a box's corner, a cylinder along y's centre less its radius."""
    if "length" in q:
        return V(q["corner"][2])
    return V(q["base"][2]) - V(q["diameter"]) / 2


def test_openings_are_cut_where_the_parameters_say():
    """Task 8: every band hole is a cut at its layout's place (the front's and the rear's in the base, the side's in
    the shell, the right rail drilled behind each open side hole); each opening's lower edge is on or over the 10 mm
    line; the well and the exhaust band keep band_web apart; the intake opens to the front and the right, the outlet
    and the exhaust to the rear."""
    bands = airq.BANDS
    for tag, piece, part in (("Intake front hole", "intake front", "base"), ("Intake side hole", "intake side", "shell"),
                             ("Outlet hole", "outlet", "base"), ("Exhaust hole", "exhaust", "base")):
        holes = next(k["holes"][piece] for k in bands.values() if piece in k["holes"])
        cuts = _cuts(tag)
        assert len(cuts) == len(holes) and all(q["targets"] == [part] and q["operation"] == "cut" for q in cuts), tag
        assert min(_lower_edge(q) for q in cuts) >= V("grille_min_z") - 1e-9, tag
    side = bands["intake"]["holes"]["intake side"]
    assert len(_cuts("Rail hole")) == sum(1 for *_, st in side if st == "open")
    assert all(q["targets"] == ["base"] for q in _cuts("Rail hole"))
    q = _cuts("Light-sensor window")[0]
    assert _lower_edge(q) >= V("grille_min_z")
    assert (V(q["base"][0]), V(q["base"][2]), V(q["diameter"])) == pytest.approx((V("lsw_x"), V("lsw_z"), V("lsw_d")))
    # the rear wall: the well's opening, the exhaust band right of it, the outlet band either side of its tower
    assert V("well_z0") >= V("grille_min_z")
    assert V("exh_x0") - V("well_x1") >= V("band_web") - 1e-9 and V("exh_z0") >= V("zw_z1") + 2 and V("exh_z1") <= V("H") - V("wall")
    assert V("out_z1") < V("exh_z0") - 5
    assert V(_feature("USB-C well")["corner"][1]) > V("D") / 2
    assert max(V(q["base"][1]) for q in _cuts("Intake front hole")) < V("D") / 2 < min(V(q["base"][1]) for q in _cuts("Outlet hole"))
    assert min(V(q["base"][0]) for q in _cuts("Intake side hole")) > V("tub_x")


def test_openings_measured_open_areas(check):
    """R18 on the geometry: every open band hole's probe meets nothing and every blind one's meets its skin, so the
    open counts are the layout's; the intake's open area meets 2 x its port (154.5), the outlet's stays over the mini's
    296 (its shortfall against 660.1 reported, owner decision 4)."""
    areas = airq_check.opening_areas(S, check["openings"])
    for band, q in areas.items():
        assert not q["faults"], (band, q["faults"][:5])
    b = airq.BANDS
    intake = areas["intake front"]["area"] + areas["intake side"]["area"] + math.pi / 4 * V("lsw_d") ** 2   # and the window
    assert areas["intake front"]["open"] + areas["intake side"]["open"] == b["intake"]["open"]
    assert areas["intake side"]["blind"] == b["intake"]["blind"]
    assert intake == pytest.approx(b["intake"]["open_area"]) and intake >= 154.5
    assert areas["outlet"]["area"] == pytest.approx(b["outlet"]["area"]) and areas["outlet"]["area"] >= 296
    assert areas["exhaust"]["area"] == pytest.approx(b["exhaust"]["area"]) and areas["exhaust"]["area"] > 100
    assert areas["window"]["open"] == 1


def test_nothing_opens_below_the_10_mm_line(check):
    """Every opening's lower edge is at least 10 above z = 0 (no feet): a slab from z 0 to the
    line over the lip, the rear wall, the rail and the shell's right wall is all material."""
    got = {}
    for p in check["openings"]["interferences"]:
        n, other = (p["a"], p["b"]) if p["a"].startswith("low_") else (p["b"], p["a"])
        if n.startswith("low_"):
            got[(n, other)] = got.get((n, other), 0.0) + p["volume_mm3"]
    for c in airq_check.low_probes(S):
        n = c["params"]["body_name"]
        assert got[(n, airq_check.LOW_PARTS[n])] == pytest.approx(airq_check._volume(c, S), rel=1e-6), n


def test_usb_route_fit(check):
    """The USB-C route on the geometry: a straight plug's overmold passes the well out of the rear wall, the angled
    plug's envelope fits the well through the tower and the zone wall's notch, and the cable fits its channel behind
    the lips: each probe meets nothing."""
    names = {c["params"]["body_name"] for c in airq_check.usb_probes(S)}
    met = {}
    for p in check["openings"]["interferences"]:
        for n in (p["a"], p["b"]):
            if n in names:
                met[n] = met.get(n, 0.0) + p["volume_mm3"]
    assert names == set(airq_check.usb_expect(S)) and not met, met


def test_the_air_in_front_of_every_opening_is_free(check):
    """The intake slots, the light-sensor window, the outlet and exhaust grilles and J1's plug axis
    face free air: their probes meet no reference (interference 0), and the tongue stays 4.5 behind the slots."""
    names = {b["name"] for b in check["measure"]["bodies"]}
    assert set(airq_check.OPENING_AIR) <= names
    assert check["interference"]["count"] == 0
    assert V("tongue_y0") - V("wall") >= 4.5


def test_distances_on_the_geometry(check):
    """R12 and the tongue's distances as exact distances between solids (`inspect.clearance`):
    never under the arithmetic of `distances()` (its boxes enclose), and over the rules."""
    d, c = airq_check.distances(S), check["clearance"]
    assert c["antenna_to_sen66"] >= d["antenna_to_sen66"] - 1e-3 and c["antenna_to_sen66"] >= 15
    assert c["antenna_to_usb_plug"] == pytest.approx(d["antenna_to_usb_plug"], abs=0.01) and c["antenna_to_usb_plug"] >= 15
    assert c["tongue_to_u3"] == pytest.approx(d["tongue_to_u3"], abs=0.01) and c["tongue_to_u3"] >= 20
    assert c["tongue_to_u2"] == pytest.approx(d["tongue_to_u2"], abs=0.01) and c["tongue_to_u2"] >= 20
    assert "intake_to_outlet" not in c and d["intake_to_outlet"] >= V("band_apart") - 1e-9       # the bands' holes, edge to edge


def test_shell_openings_are_above_the_10_mm_line():
    """Review M3: the shell's own openings (screen window, LED slot, flexure U-slot) are well over the 10 mm line (their
    lowest edge at the face's inner side), arithmetic from the parameters."""
    z = lambda sv, t=0.0: V("lip") + V(sv) * V("cos_t") - t * V("sin_t")   # noqa: E731
    for name, zz in (("screen window", z("win_s0")), ("LED slot", z("led_s0", V("wall"))), ("flexure U-slot", z("flex_s0", V("wall")))):
        assert zz >= V("grille_min_z"), (name, zz)


# --- Task 7: the face parts print without support -------------------------------------------------------------------

def test_light_stops_are_printed_black():
    """led_mask and gap_stop are black PETG prints of the foam's profiles, on the panel's back by the guide's pad
    (LIGHT_STOP_MODE "pad"): they ride with the shell, which the FFC's layer C needs (it comes down and goes up with
    the hood through gap_stop's place); no squeeze sets their size."""
    assert airq.LIGHT_STOP_MODE == "pad" and set(airq.LIGHT_STOPS) == {"led_mask", "gap_stop"}
    riders = {b for b, _ in airq_check.SHELL_RIDERS}
    for body in airq.LIGHT_STOPS:
        assert airq.COLOURS[body] == "black" and body in airq.PRINT_PARTS and body in riders
        pts, x0, x1 = F.foam_stops()[body]
        exprs = " ".join([x0, x1] + [e for p in pts for e in p])
        assert not any(q in exprs for q in airq_check.SQUEEZES), body
        axis = H.turned((1.0, 0.0, 0.0), airq.PRINT_PARTS[body]["turns"])             # a prism along x, on its end
        assert abs(abs(axis[2]) - 1) < 1e-9


def test_adapter_keeper_prints():
    """The holder's arm hung free in the hood's face-down print; the keeper is its own black part, printed on its
    pad face (its front, -t), so it has nothing to hang: the shell keeps no arm."""
    assert "Holder arm" not in S.features and "Adapter keeper" in S.features
    assert airq.COLOURS["adapter_keeper"] == "black" and "adapter_keeper" in {b for b, _ in airq_check.SHELL_RIDERS}
    front = (0.0, -V("cos_t"), V("sin_t"))                                              # -t: the face toward the panel
    assert H.turned(front, airq.PRINT_PARTS["adapter_keeper"]["turns"]) == pytest.approx((0.0, 0.0, -1.0))


def test_light_guide_prints_standing_on_its_tongue():
    """The guide stands on its low end (s up: the legs are columns, every x face a wall): the tongue's lower face
    is square to the slope (the bed) with a 45 deg corner to the bar's bottom facet, and each foot's back ends in a
    45 deg facet instead of the ledge that would hang."""
    up = (0.0, V("sin_t"), V("cos_t"))
    assert H.turned(up, airq.PRINT_PARTS["light_guide"]["turns"]) == pytest.approx((0.0, 0.0, 1.0))
    pc = {k: [(V(a), V(b)) for a, b in pts] for k, pts in airq.guide_profile_pts().items()}
    tongue, leg = pc["tongue"], pc["leg"]
    s_min = min(p[0] for poly in pc.values() for p in poly)
    assert [p for p in tongue if abs(p[0] - s_min) < 1e-9] == [tongue[0], tongue[-1]]   # one flat bed face
    (sa, ta), (sb, tb) = tongue[-2], tongue[-1]
    assert sa - sb == pytest.approx(ta - tb) and sa == pytest.approx(V("gd_sg"))        # the 45 deg corner
    (s3, t3), (s4, t4) = leg[3], leg[4]
    assert s3 - s4 == pytest.approx(t3 - t4) and t4 == pytest.approx(V("gd_t1"))        # the foot's back facet
    lowest = min(V("lip") + sv * V("cos_t") - tv * V("sin_t") for sv, tv in tongue)
    assert lowest - V("ledge_z1") >= V("clr_remove")                                    # over the zone wall's ledge


def test_leak_paths_reported():
    """Task 9: the zone's leak paths (no seals): each one's name and its section (mm2), all open (> 0)."""
    lp = airq_check.leak_paths(S)
    assert {"outlet collar gap", "inlet baffle gap", "drawer notch", "zone wall laps"} <= set(lp)
    assert all(x > 0 for x in lp.values()), lp
    # final review I1: the paths from under the 10 mm line into the rail-wall gap, the side intake's path. Each release
    # pocket opens through the floor (release_t x release_w) into the gap either side of it; each wrap seam is clr_remove
    # wide from the floor to the 10 mm line.
    gap = V("inner_x - tub_x - iwall")
    pocket = min(V("release_t * release_w"), 2 * gap * V("snap_hold_z + lock_play - floor_t"))
    assert lp["release pockets"] == pytest.approx(len(H.SNAPS) * pocket)
    assert lp["wrap seams"] == pytest.approx(4 * V("clr_remove * (grille_min_z - floor_t)"))


def _doc(path):
    return (REPO / path).read_text(encoding="utf-8")


def _readme_airq():
    t = _doc("enclosure/README.md")
    return t[t.index("## airQ enclosure"):t.index("## Retired builds")]


def test_guides_match_the_build():
    """Final review I2-I4: the board goes in left lip first (the two V-lips grip from the left and from the rear, and
    the pins stand over the board's underside); its front end is held by the pins' crush ribs alone, so the first print
    checks it floor up; a straight USB-C plug still reaches J1 (test_straight_plug_reaches_j1)."""
    guide, readme = _doc("docs/user-guide/sections/airq.md"), _readme_airq()
    for text in (guide, readme):
        assert "rear corners into" not in text
        step5 = re.search(r"\n5\. \*\*Main board[^\n]*(?:\n   [^\n]*)*", text).group(0)
        assert step5.index("left edge") < step5.index("antenna") < step5.index("H1 and H2"), step5
        assert "crush ribs" in step5
    assert "doesn't fit" not in guide and "A straight plug also fits" in guide
    assert "held by its stiffness" not in readme and "crush ribs alone" in readme
    assert re.search(r"\*\*Board hold:\*\*(?:[^\n]*\n  )*[^\n]*floor up", readme)
    assert "crush ribs" in guide[guide.index("## Opening"):guide.index("## Bill of materials")]


def _profile_top(s, name):
    """The highest z of a revolved feature's profile (airq.cone draws it on XZ as (x, -z))."""
    i = next(i for i, c in enumerate(s.commands) if c["command"] == "sketch.create" and c["params"].get("name") == f"{name} profile")
    line = next(c for c in s.commands[i:] if c["command"] == "sketch.line")
    return max(-s.v(p[1]) for p in line["params"]["points"])
