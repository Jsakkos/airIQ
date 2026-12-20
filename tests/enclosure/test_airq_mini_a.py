"""The airQ mini shape study's model A, revision 1: the hood and the L-base (enclosure/src/airq_mini_a.py), and its
check (enclosure/src/shape_study_check.py). Spec: docs/superpowers/specs/2026-12-20-mini-a-revision-design.md; plan:
docs/superpowers/plans/2026-12-20-mini-a-revision.md.

Fast tests (CI included): the bodies, the envelope and the poses from `shape_layout_a1.layout_a1`, the board's
positions read from interface.yaml, the windows, labels and button on the quiet front, the bands' open areas, the
locking snaps, the print rules, the registration. SolidCraft tests (skipped without solidcraft-cli): the build, and
the check design.
"""
import math

import pytest

import airq_mini_a as M
import board_sources as B
import encbuild
import hood_base as HB
import shape_layout as SL
import shape_layout_a1 as SLA1
import shape_study as SS
import snapfit

S = M.build()
V = S.v
LAY = M.LAYOUT
CMDS = {c["params"]["name"]: c["params"] for c in S.commands if isinstance(c.get("params"), dict) and "name" in c["params"]}


def _det(m):
    r = [row[:3] for row in m]
    return (r[0][0] * (r[1][1] * r[2][2] - r[1][2] * r[2][1]) - r[0][1] * (r[1][0] * r[2][2] - r[1][2] * r[2][0])
            + r[0][2] * (r[1][0] * r[2][1] - r[1][1] * r[2][0]))


def _box(name):
    """A solid.box feature's (x0, y0, z0, x1, y1, z1), as numbers."""
    c = CMDS[name]
    x, y, z = (V(e) for e in c["corner"])
    return x, y, z, x + V(c["length"]), y + V(c["width"]), z + V(c["height"])


def _chamfers():
    return {c["params"]["name"]: c["params"] for c in S.commands if c["command"] == "solid.chamfer"}


def _sketch_points(name):
    i = next(i for i, c in enumerate(S.commands) if c["command"] == "sketch.create" and c["params"]["name"] == name)
    j = next(j for j in range(i, len(S.commands)) if S.commands[j]["command"] == "sketch.finish")
    return [(V(x), V(y)) for c in S.commands[i:j] if c["command"] == "sketch.line" for x, y in c["params"]["points"]]


# --- the case and the parts -----------------------------------------------------------------------------

def test_bodies():
    assert S.bodies == ["shell", "base", "window_co2", "window_pm", "label_co2", "label_pm"]
    assert M.PARTS == tuple(S.bodies)
    assert set(M.SHELL_PARTS) == set(S.bodies) - {"base"}


def test_envelope_matches_layout():
    assert (V("W"), V("D"), V("H")) == pytest.approx((LAY.W, LAY.D, LAY.H))
    assert (V("case_w"), V("case_d"), V("case_h")) == pytest.approx((LAY.W, LAY.D, LAY.H))
    assert (V("W"), V("D"), V("H")) == pytest.approx((72.45, 45.3, 38.48), abs=0.01)
    assert V("r_plan") == 6.0 and V("r_top") == 4.0                     # spec 'Form': B's family


def test_hood_and_lbase_with_plain_fillets():
    """Owner 2026-12-20: no 45 deg facet; hood_base's plate="fillet" (no chamfer on show)."""
    assert "Shell face fillet" in CMDS and "Base plate fillet" in CMDS
    assert "Hood plate bevel" not in CMDS and "Base plate bevel" not in CMDS and "Hood bevel" not in CMDS


def test_layout_parameters_say_so():
    for n in ("W", "D", "H", "board_x0", "board_y0", "board_z0", "sen_x0", "sen_y1", "sen_z0", "tongue_x0", "tongue_y0", "tongue_z0"):
        assert "shape_layout_a1.layout_a1" in S.params[n].comment, n


def test_board_positions_read_from_interface():
    m = B.MAIN
    x0, y_rear, z0 = LAY.board_at                       # the STEP origin: the board's rear-left corner, its bottom
    assert V("board_x0") == pytest.approx(x0) and V("board_y0") == pytest.approx(y_rear - m["outline"][1])
    assert V("board_z0") == pytest.approx(z0) and V("board_z1") == pytest.approx(z0 + m["thickness"])
    assert V("led_y") == pytest.approx(y_rear - m["leds"]["face_y"])
    assert V("led_z") == pytest.approx(z0 + m["thickness"] + m["leds"]["light_center_z"])
    assert V("sw_x") == pytest.approx(x0 + m["button"]["actuator_center_x"])
    assert V("sw_z") == pytest.approx(z0 + m["thickness"] + m["button"]["actuator_center_z"])
    assert V("usb_x") == pytest.approx(x0 + m["usb_c"]["center_x"])
    assert V("usb_z") == pytest.approx(z0 + m["thickness"] + m["usb_c"]["shell"][1] / 2)
    assert (V("usb_x"), V("usb_z")) == pytest.approx(SLA1.axis(LAY))


def test_placements_are_rigid_and_follow_the_layout():
    pls = M.placements(S)
    assert [p["path"].name for p in pls] == ["sen66.sc", "airq-tongue.sc", "airq-main.sc"]
    for p, (rot, at) in zip(pls, ((LAY.sen_rot, LAY.sen_at), (LAY.tongue_rot, LAY.tongue_at), (LAY.board_rot, LAY.board_at))):
        assert _det(p["matrix"]) == 1
        assert [row[:3] for row in p["matrix"]] == [list(r) for r in rot]
        for row, t in zip(p["matrix"], at):
            assert isinstance(row[3], str) and V(row[3]) == pytest.approx(t)


# --- the front -----------------------------------------------------------------------------------------

def test_windows_sit_in_front_of_their_leds():
    chain = {d["ref"]: d["center_x"] for d in B.MAIN["leds"]["chain"]}
    for half, (a, b) in (("co2", ("D1", "D2")), ("pm", ("D3", "D4"))):
        xc = V("board_x0") + (chain[a] + chain[b]) / 2
        assert V(f"win_{half}_x0") + V("win_len") / 2 == pytest.approx(xc)
    assert V("win_z0") + V("win_h") / 2 == pytest.approx(V("led_z"))
    assert V("win_y_back") == pytest.approx(V("led_y") - V("lg_gap"))
    assert SS.divider_ok(V)


def test_front_is_quiet():
    """Owner 2026-12-20: the front keeps only the windows, the labels, the button and the light hole."""
    assert {f for _, f, _ in M.fields(S)} == {"left", "right", "rear"}
    assert not [n for n in CMDS if n.startswith(("Intake front", "Outlet front"))]


def test_labels_are_inlays():
    """Spec 'Labels': flush black inlays 0.6 deep, cap height 6, under their windows, WEB from the windows and the
    button's slot, the PM2.5 label at most moved left."""
    assert V("label_h") == 6.0 and V("label_depth") == 0.6
    assert CMDS["Label co2 recess"]["targets"] == ["shell"] and CMDS["Label pm recess"]["targets"] == ["shell"]
    feats = M.face_features(S)["front"]
    wins, labels, flex = feats[:2], feats[3:5], feats[5]
    for lab in labels:
        assert lab[3] <= wins[0][2] - V("lab_gap") + SL.LABEL_OVERSHOOT + 1e-9        # under the windows
    assert labels[1][1] <= flex[0] - SL.WEB + 1e-9                                       # WEB from the button's slot
    assert V("lab_co2_x") == pytest.approx(V("win_co2_x0 + win_len / 2"))
    assert V("lab_pm_x") <= V("win_pm_x0 + win_len / 2")
    assert labels[0][1] <= labels[1][0] - SL.WEB                                         # the two labels apart


def test_button_reaches_sw1():
    """airq_face.flex_params' arithmetic: the rod's end flex_gap in front of the actuator's tip, and its stop on
    SW1's body (flush with the board's front edge) leaves the switch's own stop to take the push."""
    m = B.MAIN["button"]
    assert V("sw_tip") == pytest.approx(V("board_y0") + V("board_d") - m["actuator_tip_y"])
    assert V("y_pad") == pytest.approx(V("sw_tip") - V("flex_gap"))
    assert V("flex_over") >= 0
    rod = CMDS["Pad rod"]
    assert V(rod["base"][0]) == pytest.approx(V("sw_x")) and V(rod["base"][2]) == pytest.approx(V("sw_z"))
    assert V(rod["base"][1]) + V(rod["height"]) == pytest.approx(V("y_pad"))


def test_flexure_stays_on_the_faces_flat():
    """Spec 'Size': the case grew to the right so the beam's U slot stays flex_flat_m clear of where the plan round
    starts; the beam centred on SW1, at least 4.0 wide, the rod and the ring on it."""
    xs = [x for x, _ in _sketch_points("Flex slot outline")]
    assert xs and max(xs) <= V("W - r_plan - flex_flat_m") + 1e-9 and min(xs) >= V("r_plan + flex_flat_m")
    assert V("flex_bx1 + flex_slot") <= V("W - r_plan - flex_flat_m") + 1e-9
    assert V("flex_w") >= 4.0 and V("flex_bx1") - V("flex_bx0") == pytest.approx(V("flex_w"))
    assert V("flex_bx0") <= V("sw_x - rod_d / 2") and V("sw_x + rod_d / 2") <= V("flex_bx1")
    ring = CMDS["Flex ring recess"]
    assert V("flex_bx0") <= V(ring["base"][0]) - V(ring["diameter"]) / 2 and V(ring["base"][0]) + V(ring["diameter"]) / 2 <= V("flex_bx1")
    sp = SS.flexure_specs(V)
    assert sp["over"] >= 0 and sp["push_n"] < 2 * V("sw_force")
    assert V("sw_z + rod_d / 2 + 0.5 + flex_slot") <= V("H - r_top")                 # under the front-top round


# --- the bands -----------------------------------------------------------------------------------------

def _cut_holes(kind):
    return [c for c in S.commands if c["command"] == "solid.cylinder" and c["params"]["name"].startswith(f"{kind} ")
            and " hole " in c["params"]["name"]]


def test_openings_meet_their_areas():
    """The study's minimums (intake >= 155, outlet >= 296 mm2), counted on the open holes the generator cuts; the
    intake on the left, the outlet on the right and the back; none under 10 mm."""
    assert len(_cut_holes("Intake")) >= V("in_holes") and len(_cut_holes("Outlet")) >= V("out_holes")
    assert SS.field_area(int(V("in_holes")), V("hole_d")) >= 155.0
    assert SS.field_area(int(V("out_holes")), V("hole_d")) >= 296.0
    assert {f for k, f, _ in M.fields(S) if k == "intake"} == {"left"}
    assert {f for k, f, _ in M.fields(S) if k == "outlet"} == {"rear", "right"}
    assert min(V(p[2]) for _, _, p in M.fields(S)) >= 10.0 - 1e-9


def test_rear_band_cut_in_the_base():
    assert all(c["params"]["targets"] == ["base"] for c in _cut_holes("Outlet") if c["params"]["name"].startswith("Outlet rear"))
    assert all(c["params"]["targets"] == ["shell"] for c in _cut_holes("Intake"))


def test_tongue_faces_open_holes():
    """Spec 'Hole bands': the tongue's bare back stands 2.5 behind the left wall, outside clr_holes: its holes stay
    open (it sits in the intake air)."""
    assert V("tongue_x0") - V("wall") >= V("clr_holes")
    assert SL.part_boxes(LAY)["tongue"] not in M.facing_boxes(S, "left")


def test_blind_holes_where_something_faces_the_wall():
    """A box standing within clr_holes of a wall's inner face blinds the holes it covers (a skin left inside)."""
    s = M.build()
    s.held.append((0.0, 10.0, 10.0, s.v("wall + 0.3"), 20.0, 20.0))        # a strip against the left wall
    hs = dict(SLA1.band_centres(LAY)["intake"])["left"]
    blind = M.blind_holes(s, "left", hs)
    assert blind and all(10.0 - 1.1 < hs[i][0] < 20.0 + 1.1 and 10.0 - 1.1 < hs[i][1] < 20.0 + 1.1 for i in blind)


# --- the joint -----------------------------------------------------------------------------------------

def test_lock_snaps_specs():
    sp = HB.lock_snap_specs(V)
    assert sp["hold_n"] >= 20.0 and sp["strain"] <= snapfit.STRAIN_MAX
    assert sp["release_margin"] > 0
    assert (V("lock_d"), V("snap_len")) == (0.45, 6.0)                         # B's values (spec 'Joint')


def test_lock_snaps_below_the_bands():
    """Spec 'Joint': each snap low on its side wall, the tab's top WEB under the bands' lowest hole edge."""
    tab_top = V("lock_z - lock_h + snap_len")
    for kind, face, (u0, u1, z0, z1) in M.fields(S):
        assert tab_top <= V(z0) - SL.WEB + 1e-9, (kind, face)
    assert V("lock_z - lock_h - clr_snap") >= V("wall")                         # its pocket over the floor


def test_lock_snaps_behind_the_tongue():
    """The tab's root web and the base's notch start clr_remove behind the tongue's rear groove (lock_front), and the
    base's pad ends inside the rim."""
    for side in M.SIDES:
        notch = _box(f"Lock notch {side}")
        assert notch[1] >= V("lock_front") - 1e-9
        assert notch[1] >= V("tongue_y1") + V("clr_remove")
        pad = _box(f"Lock pad {side}")
        assert pad[4] <= V("D - 2 * wall - clr_snap") + 1e-9


# --- holding the board -----------------------------------------------------------------------------------

def _ev(e):
    return e if isinstance(e, (int, float)) else V(e)


def _ko_boxes():
    out = {}
    for c in M.keepouts(S):
        q = c["params"]
        x, y, z = (_ev(e) for e in q["corner"])
        out[q["name"]] = (x, y, z, x + _ev(q["length"]), y + _ev(q["width"]), z + _ev(q["height"]))
    return out


def _meets(a, b, eps=1e-6):
    return all(a[k] < b[k + 3] - eps and b[k] < a[k + 3] - eps for k in range(3))


def _grow(b, d):
    return (b[0] - d, b[1] - d, b[2] - d, b[3] + d, b[4] + d, b[5] + d)


def _posts():
    return {n: b for n, b in M.board_hold_boxes(S).items() if not n.startswith("Board clamp")}


def test_board_held_at_four_corners():
    """Spec 'Holding the board': four rigid guides from the base, one round each corner: a ledge under it clr_align
    below the board, a side wall clr_align off its left or right edge with a 45 deg lead-in on its top inner edge."""
    hb = M.board_hold_boxes(S)
    ledge = V("board_z0 - clr_align")
    assert V("bp_ledge_z") == pytest.approx(ledge)
    x0, y0, x1, y1 = V("board_x0"), V("board_y0"), V("board_x1"), V("board_y1")
    corners = {"FL": (x0, y0), "FR": (x1, y0), "RL": (x0, y1), "RR": (x1, y1)}
    for c, (cx, cy) in corners.items():
        under = [b for n, b in hb.items() if n.startswith(f"Board post {c}") or n.startswith(f"Board ledge {c}")]
        # the ledge: its top at the ledge height, under the board's corner (as wide as the SEN66 and the tongue's way
        # down leave it: FL 2.0 x 0.75 in front of the tongue, RR 1.85 wide beside the SEN66)
        tops = [b for b in under if b[5] == pytest.approx(ledge)]
        def _under(b):
            dx = min(b[3], x1) - max(b[0], x0)
            dy = min(b[4], y1, cy + 6) - max(b[1], y0, cy - 6)
            return dx, dy
        assert any(min(_under(b)) >= 0.7 and _under(b)[0] * _under(b)[1] >= 1.5 - 1e-6 for b in tops), c
        side = hb[f"Board post {c} side"]
        face = side[3] if cx == x0 else side[0]
        assert face == pytest.approx(cx - V("clr_align") if cx == x0 else cx + V("clr_align")), c
        assert side[5] == pytest.approx(V("bp_top")) and V("bp_top") == pytest.approx(V("board_z1 + bp_lead + 1.0"))
        assert max(side[1] - cy, cy - side[4], 0) <= 2.0, c                                 # round the corner
        assert f"Board post {c} lead" in _chamfers() and _chamfers()[f"Board post {c} lead"]["distance"] == "bp_lead"
    assert V("bp_ledge") == 2.0 and V("bp_lead") == 1.0


def test_board_stopped_front_and_back():
    """The rear posts' rear walls stand clr_align behind the board's rear edge (its stop going back; RR's under the
    module's overhang, its top clr_align under the module); in front, with the hood on, the light frame's back face
    stands lg_gap in front of the board's front edge."""
    hb = M.board_hold_boxes(S)
    for c in ("RL", "RR"):
        rear = hb[f"Board post {c} rear"]
        assert rear[1] == pytest.approx(V("board_y1 + clr_align")) and rear[2] == pytest.approx(V("bp_ledge_z"))
        assert rear[5] >= V("board_z1") - V("clr_align") - 1e-6
    assert hb["Board post RR rear"][5] == pytest.approx(V("board_z1 - clr_align"))
    assert f"Board post RL rear lead" in _chamfers()
    frame = _box("Light frame")
    assert V("board_y0") - frame[4] <= V("lg_gap + clr_align") + 1e-9 and frame[4] < V("board_y0")


def test_board_hold_specs():
    """The crush bumps by airq_mini_b's rib model (its yield RIB_SIGMA and relaxation RIB_RELAX), the board's width
    +-0.1 (+-0.05 at each bump) and thickness +-0.16: the aged hold at the low yield and the smallest bite holds the
    board (about 0.1 N) three times over; the press at the high yield and the largest bite stays under 30 N."""
    sp = M.board_hold_specs(V)
    assert sp["hold_min_n"] >= 0.3 and sp["push_max_n"] <= 30.0
    assert sp["interference"] == pytest.approx(V("bp_rib_i")) and sp["i_min"] == pytest.approx(V("bp_rib_i - bp_out_tol / 2"))
    assert sp["i_min"] > 0 and sp["n_rib"] > 0
    import airq_mini_b as MB
    assert sp["sigma"] == MB.RIB_SIGMA and sp["relax"] == MB.RIB_RELAX


def test_board_bumps_sit_in_the_edge():
    """Each bump's crushed zone (its peak, its 45 deg underside and its entry ramp, at the largest bite) lies inside
    the board's edge with the board home on its ledges, at both thickness extremes."""
    z0, z1 = M.bump_zone(V, V("bp_rib_i + bp_out_tol / 2"))
    lo = V("bp_ledge_z")
    assert z0 >= lo + 0.2 and z1 <= lo + V("board_t - board_t_tol") - 0.2
    for c in M.BOARD_POSTS:
        b = M.board_hold_boxes(S)[f"Board bump {c}"]
        side = M.board_hold_boxes(S)[f"Board post {c} side"]
        assert side[1] < b[1] and b[4] < side[4]                         # on its side wall
        yc = (b[1] + b[4]) / 2
        assert V("board_y0") < yc < V("board_y1")                         # on the board's edge


def test_board_posts_clear_the_keepouts():
    """The posts and bumps keep out of the plugs' rooms and the cables' runs, the slack bay, the SEN66 at both depth
    extremes, the tongue and its way down, the antenna's way down, the VEML7700's light path, the snaps' tabs on
    their way down and the base's pockets and release slots, and the band holes' clr_holes (they stay open)."""
    posts = _posts()
    kos = _ko_boxes()
    pb = SL.part_boxes(LAY)
    H, eps = V("H"), 1e-6
    sen = pb["sen66"]
    avoid = dict(kos)
    for dy in (-V("sen_d_tol"), V("sen_d_tol")):
        avoid[f"sen66 {dy:+}"] = _grow((sen[0], sen[1] + dy, sen[2], sen[3], sen[4], sen[5]), V("clr_align") - eps)
    t = pb["tongue"]
    avoid["tongue way"] = _grow((t[0], t[1], t[2], t[3], t[4], H), V("clr_align") - eps)
    a = pb["antenna"]
    avoid["antenna way"] = _grow((a[0], a[1], a[2], a[3], a[4], H), V("clr_align") - eps)
    light = SL.keepouts(LAY)["face_light"]
    avoid["light path"] = (light[0], V("wall"), light[2], light[3], V("tongue_y0"), light[5])
    for side in M.SIDES:
        g = HB._lock(side, "lock_at", "lock_z")
        arm, catch = V(f"{g['o_ti']} + clr_snap"), V(f"{g['o_ti']} + {g['hc']} + clr_snap")
        W = V("W")
        lo = (lambda o: (V("wall"), o)) if side == "left" else (lambda o: (W - o, W - V("wall")))
        xa, xc = lo(arm), lo(catch)
        avoid[f"arm {side}"] = (xa[0], V(f"({g['y_r']}) - ({g['w45']})"), V(g["z_t"]) - V("clr_snap"), xa[1], V(g["y_f"]) + V("clr_snap"), H)
        avoid[f"catch {side}"] = (xc[0], V(g["y_c"]) - V("clr_snap"), V(g["z_t"]) - V("clr_snap"), xc[1], V(g["y_f"]) + V("clr_snap"), H)
        avoid[f"pocket {side}"] = _box(f"Lock pocket {side}")
        avoid[f"release {side}"] = _box(f"Lock release {side}")
    for n, b in posts.items():
        for k, o in avoid.items():
            assert not _meets(b, o), (n, k)
        assert b[0] >= V("wall + clr_holes") - eps and b[3] <= V("W - wall - clr_holes") + eps, n
        assert b[1] >= V("wall + clr_snap") - eps, n                       # inside the base's core
    for n in M.BOARD_POSTS:
        assert M.board_hold_boxes(S)[f"Board post {n} side"][5] <= V("H - wall") - 1.0


def test_board_springs_flex_in_layer():
    """No part of the board's hold flexes across the layers: the posts are rigid blocks from the base's floor, and
    each crush bump is a 90 deg tooth sketched in the XY plane (the base's layers) and extruded along z, so it is
    squeezed in the layer plane."""
    for c in M.BOARD_POSTS:
        i = next(i for i, cmd in enumerate(S.commands) if cmd["command"] == "sketch.create"
                 and cmd["params"]["name"] == f"Board bump {c} outline")
        assert S.commands[i]["params"]["plane"] == "XY"
        pts = _sketch_points(f"Board bump {c} outline")
        tip = max(pts, key=lambda q: abs(q[0] - pts[0][0]))
        base = [q for q in pts if q is not tip]
        assert len(pts) == 3 and abs(abs(tip[1] - base[0][1]) - abs(tip[0] - base[0][0])) < 1e-6       # 90 deg
        assert CMDS[f"Board bump {c} join"]["target"] == "base"
    for n, b in M.board_hold_boxes(S).items():
        if n.startswith("Board post"):
            assert CMDS[n]["targets"] == ["base"], n
    assert not [n for n in CMDS if n.startswith(("Board pin", "Board standoff", "Board clamp rib"))]


def test_board_clamps_print():
    """The hood's clamps over the board's bare top corners (FL's left strip, RL's corner; FR has SW1, RR the module):
    FL a fin grown from the front wall, RL a fin hung from the roof with its -y face 45 deg (both print face down
    unsupported), each clr_align over the board's top."""
    assert M.BOARD_CLAMPS == ("FL", "RL")
    fl = _box("Board clamp FL")
    assert CMDS["Board clamp FL"]["targets"] == ["shell"] and fl[1] <= V("wall") - 0.3 + 1e-9
    assert fl[2] == pytest.approx(V("board_z1 + clr_align")) and fl[5] >= V("H - wall")
    pts = _sketch_points("Board clamp RL section")
    z0 = V("board_z1 + clr_align")
    assert min(z for _, z in pts) == pytest.approx(z0)
    tip_y = min(y for y, z in pts if abs(z - z0) < 1e-6)
    top = [(y, z) for y, z in pts if z > V("H - wall")]
    y_top = min(y for y, _ in top)
    assert (tip_y - y_top) == pytest.approx(max(z for _, z in top) - z0)             # its -y face at 45 deg
    assert CMDS["Board clamp RL"]["targets"] == ["shell"]
    # the bow: the clamps' stop and the ledges leave the board's thickness and clr_align each way
    assert V("board_z1 + clr_align") - V("bp_ledge_z") == pytest.approx(V("board_t + 2 * clr_align"))


def test_board_clamps_clear_the_parts():
    """The clamps meet no part on the board's top: FL stands left of J3's courtyard; RL's 45 deg face passes over the
    parts behind it (J4, U4) at the board's max part height."""
    cy = HB.board_courtyards()
    x0, y1 = V("board_x0"), V("board_y1")
    z1, top = V("board_z1"), V("board_z1") + B.MAIN["max_part_height"]
    world = {r: (x0 + a[0], y1 - b[1], z1, x0 + b[0], y1 - a[1], top) for r, (a, b) in cy.items()}
    fl = M.board_hold_boxes(S)["Board clamp FL"]
    for r, w in world.items():
        assert not _meets(fl, w), r
    rl = M.board_hold_boxes(S)["Board clamp RL"]
    pts = _sketch_points("Board clamp RL section")
    zc = V("board_z1 + clr_align")
    tip_y = min(y for y, z in pts if abs(z - zc) < 1e-6)
    for r, w in world.items():
        if w[0] < rl[3] and rl[0] < w[3] and w[1] < rl[4]:
            z_face = zc + (tip_y - (w[4] + V("clr_align")))           # the face's height over the part's far edge
            assert tip_y >= w[4] or z_face >= top - 1e-6, r


def test_board_bites_cover_the_bumps():
    regions, bound = M.board_bites(S)
    assert len(regions) == 1 and bound > 0
    for c in M.BOARD_POSTS:
        b = M.board_hold_boxes(S)[f"Board bump {c}"]
        r = regions[0]
        assert all(r[k] <= b[k] + 1e-6 and b[k + 3] <= r[k + 3] + 1e-6 for k in range(3))


# --- holding the SEN66 and the tongue ---------------------------------------------------------------------

def _pieces(prefix):
    return {n: b for n, b in M.hold_boxes(S).items() if n.startswith(prefix)}


def _ports():
    """The SEN66's ports on its port face (the rear), as (x0, x1, z0, z1) in the world."""
    sq0 = SL.apply(LAY.sen_rot, LAY.sen_at, (SL.SEN["inlet_sq_x0"], SL.SEN["inlet_sq_y0"], 0))
    sq1 = SL.apply(LAY.sen_rot, LAY.sen_at, (SL.SEN["inlet_sq_x1"], SL.SEN["inlet_sq_y1"], 0))
    rd = SL.apply(LAY.sen_rot, LAY.sen_at, (SL.SEN["inlet_rd_x"], SL.SEN["inlet_rd_y"], 0))
    ou = SL.apply(LAY.sen_rot, LAY.sen_at, (SL.SEN["outlet_x"], SL.SEN["outlet_y"], 0))
    r_rd, r_ou = SL.SEN["inlet_rd_d"] / 2, SL.SEN["outlet_d"] / 2
    return {"square": (min(sq0[0], sq1[0]), max(sq0[0], sq1[0]), min(sq0[2], sq1[2]), max(sq0[2], sq1[2])),
            "round": (rd[0] - r_rd, rd[0] + r_rd, rd[2] - r_rd, rd[2] + r_rd),
            "outlet": (ou[0] - r_ou, ou[0] + r_ou, ou[2] - r_ou, ou[2] + r_ou)}


def test_sen66_cradle_is_tall():
    """Spec 'Holding the SEN66': ribs crib_h 12 over the module's bottom on the connector face's two ends (clear of
    the GH plug's room), on the right end and on the left end behind the tongue's rear groove; the port face's ribs
    crib_rh 2.5 low, none in front of a port; clr_align round the module, the port face the datum."""
    cr = _pieces("Cradle")
    top, low = V("sen_z0 + crib_h"), V("sen_z0 + crib_rh")
    assert V("crib_h") == 12.0 and V("crib_rh") == 2.5
    tall = {n: b for n, b in cr.items() if not n.startswith("Cradle port")}
    assert set(tall) == {"Cradle conn left", "Cradle conn right", "Cradle end right", "Cradle end left"}
    for n, b in tall.items():
        assert b[5] == pytest.approx(top), n
    assert cr["Cradle conn left"][4] == pytest.approx(V("sen_y1 - sen_d - sen_d_tol - clr_align"))
    assert cr["Cradle end right"][0] == pytest.approx(V("sen_x1 + clr_align"))
    assert cr["Cradle end left"][3] == pytest.approx(V("sen_x0 - clr_align"))
    assert cr["Cradle end left"][1] >= _pieces("Tongue groove rear")["Tongue groove rear end"][4] - 1e-6   # behind the groove
    plug = SL.keepouts(LAY)["plug_sen66"]
    for n in ("Cradle conn left", "Cradle conn right"):
        assert not _meets(cr[n], plug), n
    ports = _ports()
    port = {n: b for n, b in cr.items() if n.startswith("Cradle port")}
    assert len(port) >= 2
    for n, b in port.items():
        assert b[1] == pytest.approx(V("sen_y1 + clr_align")) and b[5] == pytest.approx(low), n
        for k, (x0, x1, z0, z1) in ports.items():
            assert b[3] <= x0 or b[0] >= x1 or b[5] <= z0, (n, k)          # not in front of a port
    assert ports["square"][2] > low                                       # the square inlet's rib under it


def test_sen66_cradle_takes_the_deep_module():
    """The 21.8 module (port face the datum) fits clr_align inside the connector-face ribs; the 20.8 one still meets
    the end ribs."""
    cr = _pieces("Cradle")
    deep_front = V("sen_y1 - sen_d - sen_d_tol")
    assert cr["Cradle conn left"][4] <= deep_front - V("clr_align") + 1e-9
    shallow_front = V("sen_y1 - sen_d + sen_d_tol")
    for n in ("Cradle end right", "Cradle end left"):
        assert cr[n][1] < V("sen_y1") and cr[n][4] > shallow_front, n


def _tongue_world():
    """The tongue's PCB and its parts' courtyards (A: on edge, its X up, its Y back from the front edge, its parts
    face +x, max_part_height deep), as world boxes."""
    return M.tongue_parts(S)


def test_tongue_in_rigid_grooves():
    """Spec 'Holding the tongue': two rigid grooves on the base from the floor round its vertical edges, each
    tongue_t + 2 clr_align wide where it holds the bare strip; the front one's end is the FL guide's back, the rear
    one's a wall behind the rear edge; the floor is the stop; nothing of the hood comes near the tongue."""
    for g in ("front", "rear"):
        pc = _pieces(f"Tongue groove {g}")
        left, right = pc[f"Tongue groove {g} left"], pc[f"Tongue groove {g} right"]
        assert right[0] - left[3] == pytest.approx(V("tongue_t + 2 * clr_align")), g
        assert left[3] == pytest.approx(V("tongue_x0 - clr_align")), g
        for b in pc.values():
            assert b[2] == pytest.approx(V("wall - 0.3")), g                   # from the floor
    assert _pieces("Tongue groove rear")["Tongue groove rear end"][1] == pytest.approx(V("tongue_y1 + clr_align"))
    assert V("bp_fl_y1") == pytest.approx(V("tongue_y0 - clr_align"))         # the FL guide stops its front edge
    assert V("tongue_z0 - wall") == pytest.approx(V("clr_align"))               # it rests on the floor
    tb = _grow(SL.part_boxes(LAY)["tongue"], V("clr_align") - 1e-6)
    for c in S.commands:
        q = c["params"]
        if c["command"] == "solid.box" and q.get("operation") == "join" and q.get("targets") == ["shell"]:
            x, y, z = (V(e) for e in q["corner"])
            assert not _meets((x, y, z, x + V(q["length"]), y + V(q["width"]), z + V(q["height"])), tb), q["name"]
    for n in ("Tongue groove front lead", "Tongue groove rear lead"):
        assert n in _chamfers() and _chamfers()[n]["distance"] == "tg_lead"
    assert V("tg_lead") == 0.6


def test_tongue_grooves_keep_off_parts_and_veml():
    """The grooves (and their ribs) touch only the tongue's bare board: they miss its parts' courtyards, and the front groove stays out of the VEML7700's cone (55 deg half-angle) over its
    first 3 mm and below the light window by veml_d."""
    parts = _tongue_world()
    gr = _pieces("Tongue")
    for n, b in gr.items():
        for r, w in parts.items():
            assert not _meets(b, w), (n, r)
    die = (V("veml_x"), V("tongue_y0") + B.TONGUE["veml7700"]["window_center"][1], V("veml_z"))
    k = math.tan(math.radians(B.TONGUE["veml7700"]["half_sensitivity_angle"]))
    for n, b in gr.items():
        # the cone's section at the box's nearest y to the die (in front of it, up to 3 mm) against the box
        for y in (b[1], min(b[4], die[1]), max(b[1], die[1] - 3.0)):
            d = die[1] - y
            if 0 < d <= 3.0:
                r = d * k
                assert not (b[0] < die[0] + r and die[0] - r < b[3] and b[2] < die[2] + r and die[2] - r < b[5]), (n, y)
    front = _pieces("Tongue groove front")
    assert max(b[5] for b in front.values()) <= V("veml_z - veml_d / 2 - veml_d") + 1e-9


def test_tongue_hold_specs():
    """By airq_mini_b's rib model: the aged hold at the low yield against the Qwiic's pull >= 1.0 N, the press at
    the high yield <= 15 N; tg_rib_i 0.15."""
    sp = M.tongue_hold_specs_a(V)
    assert sp["hold_min_n"] >= 1.0 and sp["push_max_n"] <= 15.0
    assert sp["interference"] == pytest.approx(0.15) and sp["ribs"] == 2


def test_tongue_ribs_squeeze_in_layer():
    """Each groove's crush rib is a 90 deg tooth sketched in XY (the base's layers), extruded along z, on the groove's
    bare-face cheek pressing the tongue's back face (+x)."""
    for g in ("front", "rear"):
        i = next(i for i, c in enumerate(S.commands) if c["command"] == "sketch.create"
                 and c["params"]["name"] == f"Tongue rib {g} outline")
        assert S.commands[i]["params"]["plane"] == "XY"
        pts = _sketch_points(f"Tongue rib {g} outline")
        tip = max(pts, key=lambda q: q[0])
        assert tip[0] == pytest.approx(V("tongue_x0 - clr_align + 2 * clr_align + tg_rib_i"))
        assert CMDS[f"Tongue rib {g} join"]["target"] == "base"


def test_check_rest_bites_default():
    """shape_study_check's optional `rest_bites`: a model without it (B) classifies as before (no rest_grip); A's
    tongue ribs at rest, inside their region and bound, go to rest_grip, not interference."""
    import airq_mini_b as MB
    import shape_study_check as C
    sb = MB.build()
    assert "rest_grip" not in C.classify(MB, sb, {"interferences": []})
    hits = M.rest_bites(S)
    (regions, bound), = hits.values()
    assert set(hits) == {"ref_tongue"}
    r = regions[0]
    lo, hi = tuple(r[k] + 0.05 for k in range(3)), tuple(r[k + 3] - 0.05 for k in range(3))
    rec = lambda vol, h: {"a": "base", "b": "airq-tongue_PCB", "a_part": {"component": ""},             # noqa: E731
                          "b_part": {"component": "ref_tongue"}, "volume_mm3": vol, "bbox": {"min": list(lo), "max": list(h)}}
    got = C.classify(M, S, {"interferences": [rec(bound * 0.8, hi)]})
    assert got["interference"] == [] and len(got["rest_grip"]) == 1
    for bad in (rec(bound * 1.3, hi), rec(0.01, (hi[0], hi[1] + 30, hi[2]))):
        got = C.classify(M, S, {"interferences": [bad]})
        assert len(got["interference"]) == 1 and got["rest_grip"] == []


def test_cradle_and_grooves_clear_the_keepouts():
    """The cradle's ribs and the grooves keep out of the plugs' rooms, the cables' runs, the slack bay, the snaps' way
    down, the board's way down and the band holes' clr_holes."""
    kos = _ko_boxes()
    bw = (V("board_x0"), V("board_y0"), V("board_z0"), V("board_x1"), V("board_y1"), V("H"))
    for n, b in {**_pieces("Cradle"), **_pieces("Tongue")}.items():
        for k, o in kos.items():
            assert not _meets(b, o), (n, k)
        assert not _meets(b, _grow(bw, V("clr_align") - 1e-6)), n
        assert b[0] >= V("wall + clr_holes") - 1e-6 and b[3] <= V("W - wall - clr_holes") + 1e-6, n
        assert b[4] <= V("D - wall - clr_holes") + 1e-6, n
    sen = SL.part_boxes(LAY)["sen66"]
    for n, b in _pieces("Tongue").items():
        assert not _meets(b, _grow(sen, V("clr_align") - 1e-6)), n


# --- the USB-C plug's well, the seam's step, the cable ------------------------------------------------------

WELL_BOXES = ("Plug well block", "Plug head", "Plug drop", "Step post left", "Step post right", "Frame step notch",
              "Seam tongue cut", "Cable channel", "Cable notch", "Cable lip left", "Cable lip right")


def _boxes(s):
    cm = {c["params"]["name"]: c["params"] for c in s.commands if isinstance(c.get("params"), dict) and "name" in c["params"]}
    out = {}
    for n in WELL_BOXES:
        c = cm[n]
        x, y, z = (s.v(e) for e in c["corner"])
        out[n] = (x, y, z, x + s.v(c["length"]), y + s.v(c["width"]), z + s.v(c["height"]))
    return out


def test_well_follows_the_plug_params(monkeypatch):
    """The well, the step and the channel follow PLUG_A: a build with plug_down 20 and plug_up 3.0 moves the drop's
    bottom (and the channel's top) up 4 and the head's and the step's tops down 0.5; nothing else moves."""
    a = _boxes(S)
    monkeypatch.setitem(SLA1.PLUG_A, "plug_down", 20.0)
    monkeypatch.setitem(SLA1.PLUG_A, "plug_up", 3.0)
    s2 = M.build()
    b = _boxes(s2)
    assert s2.v("drop_z0") - V("drop_z0") == pytest.approx(4.0)
    assert s2.v("head_z1") - V("head_z1") == pytest.approx(-0.5)
    assert b["Plug drop"][2] - a["Plug drop"][2] == pytest.approx(4.0)
    assert b["Cable channel"][5] - a["Cable channel"][5] == pytest.approx(4.0)
    for n in ("Plug head", "Step post left", "Step post right"):
        assert b[n][5] - a[n][5] == pytest.approx(-0.5), n
    assert b["Frame step notch"][5] - a["Frame step notch"][5] == pytest.approx(-0.5)
    for n in ("Plug well block", "Seam tongue cut"):
        assert b[n] == pytest.approx(a[n]), n


def test_well_fits_the_envelope_and_ends_flush():
    """The head's and the drop's cuts are the layout's boxes (the envelope plus clr_remove), through to the back face;
    the envelope's back (the plug's drop) ends inside the back face, clr_remove in."""
    w = _boxes(S)
    hb, db = SLA1.head_box(LAY), SLA1.drop_box(LAY)
    head, drop = w["Plug head"], w["Plug drop"]
    for k in (0, 1, 2, 3, 5):
        assert head[k] == pytest.approx(hb[k]), k
    for k in (0, 2, 3):
        assert drop[k] == pytest.approx(db[k]), k
    assert drop[5] >= db[5] - 1e-9 and drop[5] <= head[5]
    assert head[4] > V("D") and drop[4] > V("D")
    assert V("drop_y0") == pytest.approx(db[1])
    assert V("board_y1 + plug_out") == pytest.approx(V("D - clr_remove"))       # the plug ends clr_remove inside the face


def test_straight_overmold_passes():
    """A straight 12.1 x 6.5 overmold on J1's axis (shape_layout's usb_plug room) runs from J1's mouth out through the
    head's cut and the hood's notch, missing the step's posts and every later join."""
    ov = SL.keepouts(LAY)["usb_plug"]
    w = _boxes(S)
    head, notch = w["Plug head"], w["Frame step notch"]
    assert head[0] < ov[0] and ov[3] < head[3] and head[2] < ov[2] and ov[5] < head[5]
    assert notch[0] < ov[0] and ov[3] < notch[3] and ov[5] < notch[5]
    for n in ("Step post left", "Step post right", "Cable lip left", "Cable lip right"):
        assert not _meets(w[n], ov), n


def test_well_keeps_the_port_gap():
    """Spec 'SEN66 ports': the plug's drop stands PORT_GAP behind the SEN66's port face, and so does the well block's
    front (the nearest base material behind its inlets); the drop's cut opens the block's front."""
    w = _boxes(S)
    gap = V("sen_y1") + SLA1.PORT_GAP
    assert V("drop_y0") >= gap - 1e-9
    assert w["Plug well block"][1] >= gap - 1e-9
    assert w["Plug drop"][1] <= w["Plug well block"][1]
    for n, c in CMDS.items():
        if c.get("operation") == "join" and c.get("targets") == ["base"] and "corner" in c and n not in WELL_BOXES:
            b = _box(n)
            if b[0] < w["Plug well block"][3] and w["Plug well block"][0] < b[3]:
                assert b[4] <= V("sen_y1") + 1.5 or b[1] >= gap - 1e-9, n    # the cradle's low ribs, or behind the gap


def test_step_sits_in_the_notch_with_play():
    """Spec 'the step': the base's posts (wall wide, either side of the head) rise from the floor over the back wall's
    thickness to the head's top, the layout's step_box; the hood's notch is step_box grown by groove_play across and
    over, open below, through the frame and its 45 deg slope over the head; the top tongue is cut away over the notch."""
    w = _boxes(S)
    sb = SLA1.step_box(LAY)
    gp = V("groove_play")
    l, r, notch, cut = w["Step post left"], w["Step post right"], w["Frame step notch"], w["Seam tongue cut"]
    assert l[0] == pytest.approx(sb[0]) and r[3] == pytest.approx(sb[3])
    assert l[3] == pytest.approx(V("head_x0")) and r[0] == pytest.approx(V("head_x1"))
    assert l[3] - l[0] == pytest.approx(V("wall")) and r[3] - r[0] == pytest.approx(V("wall"))
    for b in (l, r):
        assert b[1] == pytest.approx(sb[1]) and b[4] == pytest.approx(sb[4]) and b[5] == pytest.approx(sb[5])
        assert b[2] <= V("wall")
    assert sb[2] == pytest.approx(V("case_h - r_top - frame_lip"))
    assert notch[0] == pytest.approx(sb[0] - gp) and notch[3] == pytest.approx(sb[3] + gp)
    assert notch[5] == pytest.approx(sb[5] + gp) and notch[2] < V("case_h - r_top - frame_lip + groove_play")
    assert notch[1] <= V("case_d - frame_t - (head_z1 + groove_play - (case_h - r_top - frame_lip + groove_play))")
    assert CMDS["Frame step notch"]["targets"] == ["shell"] and CMDS["Seam tongue cut"]["targets"] == ["base"]
    assert cut[0] <= notch[0] and cut[3] >= notch[3] and cut[2] == pytest.approx(sb[2])
    assert cut[1] <= V("case_d - groove_lip - groove_w")
    assert V("head_z1") == pytest.approx(V("case_h - r_top"))               # the step's top meets the back round


def test_cable_path_to_the_shelf():
    """The channel runs from the drop's bottom down the back face and the notch through the foot to z 0, the layout's
    cable_path, continuous; the lips leave a cable_d - 0.4 mouth at the back face."""
    w = _boxes(S)
    ch, nt = w["Cable channel"], w["Cable notch"]
    (c0, c1) = SLA1.cable_path(LAY)
    for b, ref in ((ch, c0), (nt, c1)):
        assert b[0] == pytest.approx(ref[0]) and b[3] == pytest.approx(ref[3]) and b[1] == pytest.approx(ref[1])
        assert b[4] > V("D")
    assert nt[2] < 0 and nt[5] >= ch[2] and ch[5] > V("drop_z0")
    ll, lr = w["Cable lip left"], w["Cable lip right"]
    assert lr[0] - ll[3] == pytest.approx(V("cable_d - 0.4"))
    for b in (ll, lr):
        assert b[4] == pytest.approx(V("D")) and b[2] == 0 and b[5] == pytest.approx(V("drop_z0"))
    assert ll[0] == pytest.approx(ch[0]) and lr[3] == pytest.approx(ch[3])


def _on(b, under, eps=1e-6):
    """b stands on `under`: its bottom at under's top, its footprint inside under's."""
    return (abs(b[2] - under[5]) < eps and under[0] - eps <= b[0] and b[3] <= under[3] + eps
            and under[1] - eps <= b[1] and b[4] <= under[4] + eps)


def test_prints_without_supports():
    """Spec 'Parts and printing': no support anywhere. The hood prints front face down (+y up): every box joined to it
    starts in the front wall, carries a 45 deg chamfer on its -y underside, is a bridge of PRINT_BRIDGES or stands on
    one. The base prints floor down: every box joined to it starts on the floor (the bed or the floor's top) or stands
    on another that does (the corner guides' upper blocks); its sketches are their own tests'. Spans <= 10 mm."""
    ch = _chamfers()
    joins = lambda body: [n for n, c in CMDS.items() if c.get("operation") == "join" and c.get("targets") == [body]   # noqa: E731
                          and "corner" in c]
    bridges = {n: _box(n) for n in M.PRINT_BRIDGES if n in CMDS and "corner" in CMDS[n] and CMDS[n].get("targets") == ["shell"]}
    for n in joins("shell"):
        b = _box(n)
        if b[1] <= V("wall") or n in bridges or any(_on(b, x) for x in bridges.values()):
            continue
        sloped = [c for c in ch.values() if c.get("body") == "shell" and abs(c["edges"][0][1] - b[1]) < 1e-6
                  and b[0] - 1e-6 <= c["edges"][0][0] <= b[3] + 1e-6 and b[2] - 1e-6 <= c["edges"][0][2] <= b[5] + 1e-6
                  and V(c["distance"]) > 0]
        assert sloped, n
    base = {n: _box(n) for n in joins("base")}
    assert {"Plug well block", "Step post left", "Step post right", "Cable lip left", "Cable lip right"} <= set(base)
    floor = {n: b for n, b in base.items() if b[2] <= V("wall") + 1e-9}
    for n, b in base.items():
        assert n in floor or any(_on(b, u) for u in floor.values()), n
    for n, span in M.PRINT_BRIDGES.items():
        assert n in CMDS, n
        assert V(span) <= 10.0, (n, V(span))


# --- printing ------------------------------------------------------------------------------------------

def test_print_parts_cover_every_body():
    assert set(M.PRINT_PARTS) == set(S.bodies)
    assert M.PRINT_PARTS["shell"]["turns"] == [("x", 90)]           # face down on the textured plate
    for w in ("window_co2", "window_pm", "label_co2", "label_pm"):
        assert M.PRINT_PARTS[w] == {"turns": [("x", 90)], "ref": "shell"}
    assert M.PRINT_PARTS["base"] == {"turns": []}
    assert M.EXPORTS == [f"export/airq-mini-a-{p}.{e}" for p in M.PRINT_PARTS for e in ("3mf", "step")]


def test_plate_fillets_only_unsloped():
    """The only undersides past 45 deg are the plate-side fillets the owner accepted (2026-12-20)."""
    assert set(M.PRINT_UNSLOPED) == {"Shell plan fillet", "Shell top fillet", "Shell face fillet", "Base plate fillet"}
    assert all("owner 2026-12-20" in why for why in M.PRINT_UNSLOPED.values())
    for n in M.PRINT_UNSLOPED:
        assert n in CMDS
    for n, span in M.PRINT_BRIDGES.items():
        assert n in CMDS, n
        assert V(span) <= 10.0, (n, V(span))


# --- the check's contract and registration ----------------------------------------------------------------

def test_model_meets_the_check_contract():
    """shape_study_check.run relies on the module contract its docstring lists."""
    import shape_study_check as C
    assert C.contract_faults(M) == []


def test_keepouts_take_the_down_angle_plug():
    ko = {c["params"]["body_name"]: c for c in M.keepouts(S)}
    assert {"ko_usb_plug", "ko_usb_drop", "ko_plug_sen66", "ko_gh_1", "ko_bay"} <= set(ko)
    assert set(M.PLUG_REFS) <= set(ko)


def test_registered():
    assert encbuild.DESIGNS["airq-mini-a"] == "airq_mini_a"
    assert M.DESIGN == "airq-mini-a" and M.OUTPUT == "airq-mini-a.sc"
