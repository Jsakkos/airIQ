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
