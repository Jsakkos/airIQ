"""The airQ mini shape study's model A, the soft block (enclosure/src/airq_mini_a.py), and its check
(enclosure/src/shape_study_check.py). Spec: docs/superpowers/specs/2026-12-17-mini-shape-study-design.md.

Fast tests (CI included): the bodies, the envelope and the poses from `shape_layout.layout_a`, the board's
positions read from interface.yaml, the hole fields' open areas, the print parts, the button's reach, the
USB-C opening on J1's axis, the board's pins over free space, the slack bay, the registration. SolidCraft
tests (skipped without solidcraft-cli): the build, and the check design (interference with the references and
the cable keep-outs, the shell's way on, the board's way in, the windows touching the shell, the SEN66 at its
depth extremes, nothing open under 10 mm, the intake to outlet distance, the antenna distance).
"""
import math

import pytest

import airq_mini_a as M
import board_sources as B
import encbuild
import shape_layout as SL
import shape_study as SS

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


def test_bodies():
    assert S.bodies == ["shell", "base", "window_co2", "window_pm"]


def test_envelope_matches_layout():
    assert (V("W"), V("D"), V("H")) == pytest.approx((LAY.W, LAY.D, LAY.H))
    assert (V("case_w"), V("case_d"), V("case_h")) == pytest.approx((LAY.W, LAY.D, LAY.H))
    # controller ruling 3: the layout's plan radius, not the form's 6.0
    assert V("r_plan") == LAY.r_plan == 3.0
    assert "shape_layout.layout_a" in S.params["r_plan"].comment


def test_layout_parameters_say_so():
    for n in ("W", "D", "H", "board_x0", "board_y0", "board_z0", "sen_x0", "sen_y1", "sen_z0", "tongue_x0", "tongue_y0", "tongue_z0"):
        assert "shape_layout.layout_a" in S.params[n].comment, n


def test_board_positions_read_from_interface():
    m = B.MAIN
    x0, y_rear, z0 = LAY.board_at                       # the STEP origin: the board's rear-left corner, its bottom
    assert V("board_x0") == pytest.approx(x0) and V("board_y0") == pytest.approx(y_rear - m["outline"][1])
    assert V("board_z0") == pytest.approx(z0)
    assert V("led_y") == pytest.approx(y_rear - m["leds"]["face_y"])
    assert V("led_z") == pytest.approx(z0 + m["thickness"] + m["leds"]["light_center_z"])
    assert V("sw_x") == pytest.approx(x0 + m["button"]["actuator_center_x"])
    assert V("sw_z") == pytest.approx(z0 + m["thickness"] + m["button"]["actuator_center_z"])
    assert V("usb_x") == pytest.approx(x0 + m["usb_c"]["center_x"])
    assert V("usb_z") == pytest.approx(z0 + m["thickness"] + m["usb_c"]["shell"][1] / 2)
    for i, hole in enumerate(("h1", "h2")):
        hx, hy = m["mounting_holes"]["centers"][i]
        assert (V(f"{hole}_x"), V(f"{hole}_y")) == pytest.approx((x0 + hx, y_rear - hy))


def test_windows_sit_in_front_of_their_leds():
    chain = {d["ref"]: d["center_x"] for d in B.MAIN["leds"]["chain"]}
    for half, (a, b) in (("co2", ("D1", "D2")), ("pm", ("D3", "D4"))):
        xc = V("board_x0") + (chain[a] + chain[b]) / 2
        assert V(f"win_{half}_x0") + V("win_len") / 2 == pytest.approx(xc)
    assert V("win_z0") + V("win_h") / 2 == pytest.approx(V("led_z"))
    assert V("win_y_back") == pytest.approx(V("led_y") - V("lg_gap"))
    assert SS.divider_ok(V)
    assert V("win_pm_x0") - V("win_co2_x0") - V("win_len") == pytest.approx(V("win_gap"))


def test_placements_are_rigid_and_follow_the_layout():
    pls = M.placements(S)
    assert [p["path"].name for p in pls] == ["sen66.sc", "airq-tongue.sc", "airq-main.sc"]
    for p, (rot, at) in zip(pls, ((LAY.sen_rot, LAY.sen_at), (LAY.tongue_rot, LAY.tongue_at), (LAY.board_rot, LAY.board_at))):
        assert _det(p["matrix"]) == 1
        assert [row[:3] for row in p["matrix"]] == [list(r) for r in rot]
        for row, t in zip(p["matrix"], at):
            assert isinstance(row[3], str) and V(row[3]) == pytest.approx(t)


def test_openings_meet_their_areas():
    """The spec's minimums (intake >= 154.5, outlet >= 296 mm2), counted on the holes the generator cuts."""
    cut = {k: sum(1 for c in S.commands if c["command"] == "solid.cylinder" and c["params"]["name"].startswith(f"{k} ")
                  and " hole " in c["params"]["name"]) for k in ("Intake", "Outlet")}
    assert cut["Intake"] == V("in_holes") and cut["Outlet"] == V("out_holes")
    assert SS.field_area(int(V("in_holes")), V("hole_d")) >= 154.5
    assert SS.field_area(int(V("out_holes")), V("hole_d")) >= 296.0
    # the outlet on the rear and the right wall, the intake on the left wall (Task 5b ruling): different faces, the
    # front quiet, none under 10 mm
    faces = {f for _, f, _ in M.fields(S)}
    assert {f for k, f, _ in M.fields(S) if k == "intake"} == {"left"}
    assert {f for k, f, _ in M.fields(S) if k == "outlet"} == {"rear", "right"} and "front" not in faces
    assert min(V(p[2]) for _, _, p in M.fields(S)) >= 10.0


def test_holes_keep_off_the_labels_and_the_button():
    """The layout's blocks keep WEB clear of the model's own face features too (labels, the flexure)."""
    for kind, face, (u0, u1, z0, z1) in M.fields(S):
        for o in M.face_features(S).get(face, []):
            a = (V(u0), V(u1), V(z0), V(z1))
            assert (a[1] <= o[0] - SL.WEB + 1e-9 or o[1] + SL.WEB <= a[0] + 1e-9
                    or a[3] <= o[2] - SL.WEB + 1e-9 or o[3] + SL.WEB <= a[2] + 1e-9), (kind, face, a, o)


INTAKE_SHADE_DEPTH = 3.0     # Task 5b ruling: what stands within this behind the left wall's inner face shades the intake
INTAKE_SHADE_MAX = 0.5       # the tongue stands 2.5 behind the wall in the intake's passage (its HDC3022 in the intake air)


def _box(name):
    c = CMDS[name]
    x, y, z = (V(e) for e in c["corner"])
    return x, y, z, x + V(c["length"]), y + V(c["width"]), z + V(c["height"])


def _intake_holes():
    return [(V(c["params"]["base"][1]), V(c["params"]["base"][2]), c["params"]) for c in S.commands
            if c["command"] == "solid.cylinder" and c["params"]["name"].startswith("Intake ") and " hole " in c["params"]["name"]]


def test_intake_holes_clear_the_tongue_tip_rib():
    """Task 5b: the tongue's tip rib stands off the left wall (grown from the front wall), past the intake's hole cuts."""
    cut_x1 = max(V(p["base"][0]) + V(p["height"]) for _, _, p in _intake_holes())
    rib = _box("Tongue tip rib")
    assert rib[0] >= cut_x1 + 0.3 and rib[1] < V("wall")
    assert rib[3] == pytest.approx(V("tch_x0"))


def test_intake_shading_by_what_stands_behind_the_left_wall():
    """Task 5b ruling: the left intake's holes whose circle meets the projection of a part, a cable's run or a shell or
    base feature within INTAKE_SHADE_DEPTH behind the wall: at most INTAKE_SHADE_MAX of them (the tongue, by design)."""
    r = V("hole_d") / 2
    holes = _intake_holes()
    assert len(holes) == V("in_holes")
    x_max = V("wall") + INTAKE_SHADE_DEPTH
    near = [_box(n) for n, c in CMDS.items() if n in {c2["params"]["name"] for c2 in S.commands if c2["command"] == "solid.box"}
            and c.get("operation", "join") == "join"]
    near += list(SL.part_boxes(LAY).values())
    d = {"gh": SL._gh_d(), "qwiic": SL._qw_d()}
    for name, pts in LAY.paths:
        for a, b in zip(pts, pts[1:]):
            near.append(tuple(min(a[k], b[k]) - d[name] / 2 for k in range(3)) + tuple(max(a[k], b[k]) + d[name] / 2 for k in range(3)))
    near = [b for b in near if b[0] < x_max and b[3] > V("wall")]
    hit = sum(1 for y, z, _ in holes if any(b[1] - r < y < b[4] + r and b[2] - r < z < b[5] + r for b in near))
    assert hit / len(holes) <= INTAKE_SHADE_MAX


def test_print_parts_cover_every_body():
    assert set(M.PRINT_PARTS) == set(S.bodies)
    assert M.PRINT_PARTS["shell"]["turns"] == [("x", 90)]           # face down on the textured plate
    for w in ("window_co2", "window_pm"):
        assert M.PRINT_PARTS[w] == {"turns": [("x", 90)], "ref": "shell"}   # the shell's job, kept in place
    assert M.PRINT_PARTS["base"] == {"turns": []}
    assert M.EXPORTS == [f"export/airq-mini-a-{p}.{e}" for p in M.PRINT_PARTS for e in ("3mf", "step")]


def test_button_reaches_sw1():
    """airq_face.flex_params' arithmetic: the rod's end flex_gap in front of the actuator's tip, and its stop on
    SW1's body (flush with the board's front edge) leaves the switch's own stop to take the push."""
    m = B.MAIN["button"]
    assert V("sw_tip") == pytest.approx(V("board_y0") + V("board_d") - m["actuator_tip_y"])
    assert V("y_pad") == pytest.approx(V("sw_tip") - V("flex_gap"))
    assert V("flex_stop") == pytest.approx(V("board_y0") - V("y_pad"))
    assert V("flex_over") == pytest.approx(V("flex_stop") - V("flex_gap") - V("sw_travel"))
    assert V("flex_over") >= 0
    rod = CMDS["Pad rod"]
    assert V(rod["base"][0]) == pytest.approx(V("sw_x")) and V(rod["base"][2]) == pytest.approx(V("sw_z"))
    assert V(rod["base"][1]) + V(rod["height"]) == pytest.approx(V("y_pad"))


def test_flexure_stays_on_the_faces_flat():
    """Controller ruling: the beam and its U slot on the front's flat, at least 0.5 from where the plan fillets start;
    the beam at least 4.0 wide; the rod on SW1's axis and on the beam; the ring on the beam."""
    flat0, flat1 = V("r_plan") + 0.5, V("W - r_plan") - 0.5
    i = next(i for i, c in enumerate(S.commands) if c["command"] == "sketch.create" and c["params"]["name"] == "Flex slot outline")
    j = next(j for j in range(i, len(S.commands)) if S.commands[j]["command"] == "sketch.finish")
    xs = [V(x) for c in S.commands[i:j] if c["command"] == "sketch.line" for x, _ in c["params"]["points"]]
    assert xs
    assert flat0 <= min(xs) and max(xs) <= flat1 + 1e-9
    assert V("flex_w") >= 4.0 and V("flex_bx1") - V("flex_bx0") == pytest.approx(V("flex_w"))
    assert V("rod_d") >= 2.0
    assert V("flex_bx0") <= V("sw_x - rod_d / 2") + 1e-9 and V("sw_x + rod_d / 2") <= V("flex_bx1") + 1e-9
    assert V(CMDS["Pad rod"]["base"][0]) == pytest.approx(V("sw_x"))
    ring = CMDS["Flex ring recess"]
    assert V("flex_bx0") <= V(ring["base"][0]) - V(ring["diameter"]) / 2 and V(ring["base"][0]) + V(ring["diameter"]) / 2 <= V("flex_bx1")
    sp = SS.flexure_specs(V)
    assert sp["over"] >= 0 and sp["push_n"] < 2 * V("sw_force")      # the beam stays soft next to the switch


def test_hand_snap_tabs_are_on_the_base():
    """Controller ruling: the board overhangs the front tab's place, so A's tabs stand on the base (front and rear),
    the grooves in the shell; nothing of the shell's snap behind its walls."""
    assert LAY.snap_tab == "base" and LAY.snap_sides == ("front", "rear")
    for side in LAY.snap_sides:
        assert CMDS[f"Snap tab {side}"]["targets"] == ["base"]
        assert CMDS[f"Snap groove {side}"]["targets"] == ["shell"]
        assert f"Snap ledge {side}" not in S.features and f"Snap pad {side}" not in S.features


def test_usb_opening_on_j1_axis():
    box = CMDS["USB opening"]
    x0, _, z0 = (V(e) for e in box["corner"])
    w, h = V(box["length"]), V(box["height"])
    assert (x0 + w / 2, z0 + h / 2) == pytest.approx((V("usb_x"), V("usb_z")))
    assert (w, h) == pytest.approx((12.1 + 2 * V("clr_remove"), 6.5 + 2 * V("clr_remove")))
    # the overmold reaches in to J1's mouth: its top is over the top wall's inner face, so the wall is pocketed there
    assert V("usb_z + usb_h / 2") > V("H - wall")
    pocket = CMDS["USB pocket"]
    assert V(pocket["corner"][2]) + V(pocket["height"]) == pytest.approx(V("usb_z + usb_h / 2 + clr_remove"))


def test_board_pins_stand_where_nothing_is_under_the_hole():
    """H2 lies in front of the SEN66: a standoff and pin up from the base. H1 lies over the SEN66 (no room for a
    pin from the floor): its pin hangs from the shell's clamp rib. Both pins fit the 2.2 hole with clr_align."""
    sen = SL.part_boxes(LAY)["sen66"]

    def over_sen66(x, y):
        return sen[0] < x < sen[3] and sen[1] < y < sen[4]

    assert over_sen66(V("h1_x"), V("h1_y")) and not over_sen66(V("h2_x"), V("h2_y"))
    assert V("pin_d") == pytest.approx(B.MAIN["mounting_holes"]["diameter"] - 2 * V("clr_align"))
    assert V("standoff_d") <= B.MAIN["mounting_holes"]["clear_diameter"]
    assert "Board pin H2" in S.features and "Board standoff H2" in S.features and "Board pin H1" in S.features
    # the clamp ribs stop clr_align over the board's top, inside each hole's part-free circle
    # (H2's rib is longer in front and chamfered back: its stop starts where the chamfer ends)
    for hole in ("H1", "H2"):
        x0, y0, z0, x1, y1, _ = _box(f"Clamp rib {hole}")
        if hole == "H2":
            y0 += V(_chamfers()["Clamp rib H2 lean"]["distance"])
        assert z0 == pytest.approx(V("board_z0 + board_t + clr_align"))
        cx, cy = V(f"{hole.lower()}_x"), V(f"{hole.lower()}_y")
        reach = max(math.hypot(x - cx, y - cy) for x in (x0, x1) for y in (y0, y1))
        assert reach <= B.MAIN["mounting_holes"]["clear_diameter"] / 2
    # H1's pin ends at the board's underside: clr_remove over the SEN66
    pin = CMDS["Board pin H1"]
    assert V(pin["base"][2]) == pytest.approx(V("board_z0")) and V("board_z0") - V("sen_top") >= V("clr_remove") - 1e-9


def test_h2_clamp_rib_prints_without_support():
    """Fix round 1 (Task 6 review): A prints face down (+y up). H1's clamp rib is held by a tree support through the
    open bottom; H2's stands over the button, where no tree reaches, so its front is a 45 degree chamfer from the
    roof to its stop (no flat underside more than 0.1 deep), and the chamfer passes over SW1 with clr_align."""
    x0, y0, z0, x1, y1, z1 = _box("Clamp rib H2")
    c = _chamfers()["Clamp rib H2 lean"]
    lean = V(c["distance"])
    assert [V(e) for e in c["edges"][0]] == pytest.approx([V("h2_x"), y0, z0])      # the rib's front lower edge
    roof = V("case_h - wall")
    assert roof - z0 - lean <= 0.1 + 1e-9                                             # what is left flat under the roof
    assert y0 + lean == pytest.approx(V("h2_y"))                                      # the stop from H2's centre line
    # SW1's courtyard (layout.yaml, KiCad) in the case frame: the chamfer's plane over it by clr_align
    (sx0, sy0), (sx1, sy1) = B.layout_part("SW1")["box"]
    sw_back = V("board_y0") + V("board_d") - sy0                                       # its rear edge (+Y is the front)
    sw_top = V("board_z0 + board_t") + B.sw_body_h()
    assert V("board_x0") + sx0 < x1 and V("board_x0") + sx1 > x0                       # SW1 is under the rib's front
    assert y0 < sw_back
    assert z0 + (y0 + lean - sw_back) >= sw_top + V("clr_align") - 1e-9


def test_sen66_cradle_takes_the_deep_module():
    """The cradle's front ribs stand clr_align in front of a 21.8 deep module (the port face is the datum)."""
    assert V("sen_y1") - V("sen_y0") == pytest.approx(V("sen_d"))
    assert V("crib_y1") == pytest.approx(V("sen_y0 - sen_d_tol - clr_align"))
    assert V("bay_y1") <= V("sen_y0 - sen_d_tol - clr_align") + 1e-9


def test_slack_bay_holds_the_spare_cable():
    cap = V("(bay_x1 - bay_x0) * (bay_y1 - bay_y0) * (bay_z1 - bay_z0)") / (math.pi * (V("cable_gh_d") / 2) ** 2) * SL.PACKING
    assert cap >= SL.slack_needed(LAY)
    assert V("bay_z1") <= 10.0 + 1e-9         # under the hole fields (the 10 mm rule)


def test_tongue_channel_takes_the_board():
    assert V("tch_gap") == pytest.approx(V("tongue_t") + 2 * V("clr_align"))


def test_model_meets_the_check_contract():
    """shape_study_check.run relies on the module contract its docstring lists."""
    import shape_study_check as C
    assert C.contract_faults(M) == []


def test_sweep_steps_every_mm_through_the_case():
    """Review ruling: the way-on sweep every 1.0 from 1 up to case_h, the plan's larger steps beyond."""
    import shape_study_check as C
    dz = C.sweep_dz(V("case_h"))
    assert dz[: int(V("case_h"))] == list(range(1, int(V("case_h")) + 1))
    assert [d for d in dz if d > V("case_h")] == [d for d in C.PLAN_DZ if d > V("case_h")]


def test_opening_probes_know_their_depth():
    """Each probe's open area is its volume over its own depth (the USB-C probe stops short of the chamfer)."""
    probes = {c["params"]["body_name"]: (kind, exp, depth) for c, kind, exp, depth in M.opening_probes(S)}
    assert V(probes["op_usb"][2]) == pytest.approx(V("wall - usb_chamfer - 0.05"))
    assert V(probes["op_veml"][2]) == pytest.approx(V("wall"))
    assert all(exp is None for k, exp, _ in probes.values() if k in ("intake", "outlet"))


def test_registered():
    assert encbuild.DESIGNS["airq-mini-a"] == "airq_mini_a"
    assert M.DESIGN == "airq-mini-a" and M.OUTPUT == "airq-mini-a.sc"


# --- SolidCraft ------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def built(cli):
    return encbuild.build("airq-mini-a", cli, commit=False)


def test_build_and_bounding_box(built):
    assert not built["warnings"], built["warnings"]
    assert sorted(built["bodies"]) == sorted(S.bodies)
    box = encbuild.union(built["bodies"].values())
    assert box["min"] == pytest.approx([0, 0, 0], abs=0.01)
    assert box["max"] == pytest.approx([LAY.W, LAY.D, LAY.H], abs=0.01)
    files = {e["file"].name for e in built["exports"]}
    assert files == {f"airq-mini-a-{p}.{e}" for p in M.PRINT_PARTS for e in ("3mf", "step")}


@pytest.fixture(scope="module")
def check(cli):
    import shape_study_check
    return shape_study_check.run(M, cli)


def test_no_interference_with_the_references(check):
    assert check["interference"] == []


def test_shell_rests_on_the_base_without_overlap(check):
    """Controller ruling 5: at rest the shell meets the base only by touching (ridge in groove, the seat)."""
    assert check["shell_base"] == []


def test_shell_way_on_is_clear(check):
    assert check["sweep"] == []
    assert check["snap_engage"]                # the walls ride over the base tabs' ridges on the way (the tabs deflect)


def test_base_tabs_have_room_to_flex(check):
    """Each base tab's inner side: snap_bump + clr_snap of air, against everything."""
    assert check["flex_room"] == []


def test_board_goes_in(check):
    assert check["board_in"] == []


def test_windows_touch_the_shell_exactly(check):
    assert check["windows"]["overlap_mm3"] == pytest.approx(0, abs=1e-3)
    assert check["windows"]["nudged_mm3"] > 0


def test_sen66_depth_extremes_fit(check):
    assert check["extremes"] == []


def test_nothing_opens_below_10_mm(check):
    assert check["low"] == []


def test_every_pair_was_checked(check):
    """No pair left unevaluated in any run, and the main run saw the pairs a full model gives (fix round 1: 10533
    candidates with the 1.0 sweep, 2320 before it)."""
    assert check["unchecked"] == []
    assert check["pairs"]["pairs_candidate"] > 8000 and check["pairs"]["pairs_not_checked"] == 0


def test_intake_and_outlet_apart(check):
    assert math.isfinite(check["apart_mm"]) and check["apart_mm"] >= 20.0


def test_antenna_distance_reported(check):
    assert math.isfinite(check["antenna_mm"]) and check["antenna_mm"] > 0             # recorded in the report, not a gate (owner: A is the slim option)


def test_open_areas_measured(check):
    assert check["open_mm2"]["intake"] == pytest.approx(SS.field_area(int(V("in_holes")), V("hole_d")), rel=0.02)
    assert check["open_mm2"]["outlet"] == pytest.approx(SS.field_area(int(V("out_holes")), V("hole_d")), rel=0.02)


def test_usb_and_light_windows_open_as_drawn(check):
    """The USB-C and light openings' measured areas against the sections opening_probes expects."""
    assert set(check["open_expect"]) == {"op_usb", "op_veml"}
    for n, exp in check["open_expect"].items():
        assert check["open_mm2"][n] == pytest.approx(exp, rel=0.02), n
