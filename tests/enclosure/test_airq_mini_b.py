"""The airQ mini shape study's model B, the upright slab (enclosure/src/airq_mini_b.py), and its check
(enclosure/src/shape_study_check.py, shared with model A). Spec: docs/superpowers/specs/2026-12-17-mini-shape-study-design.md.

Fast tests (CI included): the bodies, the envelope and the poses from `shape_layout.layout_b`, the board's
positions read from interface.yaml, the vertical light windows and their labels, the hole fields' open areas, the
print parts, the button's reach, the USB-C opening on J1's (turned) axis, the board's slots and top ribs, the SEN66
cradle, the tongue's posts and cage, the snap clear of the SEN66's outlet, the slack bay, the tip stability, the
registration. SolidCraft tests (skipped without solidcraft-cli): the build, and the check design (interference with
the references and the cable keep-outs, the shell's way on, the board's way in, the windows touching the shell, the
SEN66 at its depth extremes, nothing open under 10 mm but the button's slot, the intake to outlet distance, the
antenna distance).
"""
import math

import pytest

import airq_mini_b as M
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


def _sketch_pts(name):
    i = next(i for i, c in enumerate(S.commands) if c["command"] == "sketch.create" and c["params"]["name"] == name)
    j = next(j for j in range(i, len(S.commands)) if S.commands[j]["command"] == "sketch.finish")
    return [(V(a), V(b)) for c in S.commands[i:j] if c["command"] == "sketch.line" for a, b in c["params"]["points"]]


def test_bodies():
    assert S.bodies == ["shell", "base", "window_co2", "window_pm"]


def test_envelope_matches_layout():
    assert LAY.name == "b-down-side"
    assert (V("W"), V("D"), V("H")) == pytest.approx((LAY.W, LAY.D, LAY.H))
    assert (V("case_w"), V("case_d"), V("case_h")) == pytest.approx((LAY.W, LAY.D, LAY.H))
    # controller ruling 2: the layout's plan radius, not the form's 6.0
    assert V("r_plan") == LAY.r_plan >= SL.R_PLAN_B          # owner: B about 3 to 3.5
    assert "shape_layout.layout_b" in S.params["r_plan"].comment


def test_layout_parameters_say_so():
    for n in ("W", "D", "H", "board_x0", "board_y0", "board_z0", "sen_x0", "sen_y0", "sen_z0", "tongue_x0", "tongue_y0",
              "tongue_top", "snap_mid"):
        assert "shape_layout.layout_b" in S.params[n].comment, n


def test_board_positions_read_from_interface():
    """B's pose (shape_layout._b, antenna end down): STEP x down from the board's top end, STEP y = -Y from its
    rear edge, STEP z (parts up) toward +x from its bare face."""
    m = B.MAIN
    bx0, y_rear, z_top = LAY.board_at
    t = m["thickness"]
    assert V("board_x0") == pytest.approx(bx0) and V("board_y1") == pytest.approx(y_rear) and V("board_z1") == pytest.approx(z_top)
    assert V("board_y0") == pytest.approx(y_rear - m["outline"][1]) and V("board_z0") == pytest.approx(z_top - m["outline"][0])
    assert V("led_y") == pytest.approx(y_rear - m["leds"]["face_y"])
    assert V("led_x") == pytest.approx(bx0 + t + m["leds"]["light_center_z"])
    assert V("sw_x") == pytest.approx(bx0 + t + m["button"]["actuator_center_z"])
    assert V("sw_z") == pytest.approx(z_top - m["button"]["actuator_center_x"])
    assert V("usb_x") == pytest.approx(bx0 + t + m["usb_c"]["shell"][1] / 2)
    assert V("usb_z") == pytest.approx(z_top - m["usb_c"]["center_x"])


def test_placements_are_rigid_and_follow_the_layout():
    pls = M.placements(S)
    assert [p["path"].name for p in pls] == ["sen66.sc", "airq-tongue.sc", "airq-main.sc"]
    for p, (rot, at) in zip(pls, ((LAY.sen_rot, LAY.sen_at), (LAY.tongue_rot, LAY.tongue_at), (LAY.board_rot, LAY.board_at))):
        assert _det(p["matrix"]) == 1
        assert [row[:3] for row in p["matrix"]] == [list(r) for r in rot]
        for row, t in zip(p["matrix"], at):
            assert isinstance(row[3], str) and V(row[3]) == pytest.approx(t)


def test_windows_sit_in_front_of_their_leds():
    """Vertical bars on the front at the LEDs' light centre x, each centred along z on its LED pair."""
    chain = {d["ref"]: d["center_x"] for d in B.MAIN["leds"]["chain"]}
    for half, (a, b) in (("co2", ("D1", "D2")), ("pm", ("D3", "D4"))):
        zc = V("board_z1") - (chain[a] + chain[b]) / 2
        assert V(f"win_{half}_z0") + V("win_len") / 2 == pytest.approx(zc)
    assert V("win_x0") + V("win_h") / 2 == pytest.approx(V("led_x"))
    assert V("win_y_back") == pytest.approx(V("led_y") - V("lg_gap"))
    assert SS.divider_ok(V)
    assert V("win_co2_z0") - V("win_pm_z0") - V("win_len") == pytest.approx(V("win_gap"))
    # the layout's face keep-outs are the windows the model cuts
    for half in ("co2", "pm"):
        ko = SL.keepouts(LAY)[f"face_window_{half}"]
        assert (ko[0], ko[3], ko[2], ko[5]) == pytest.approx(
            (V("win_x0"), V("win_x0 + win_h"), V(f"win_{half}_z0"), V(f"win_{half}_z0 + win_len")))


def test_windows_are_vertical():
    """Brief: each window's z extent is greater than its x extent."""
    for half in ("co2", "pm"):
        pts = _sketch_pts(f"Window {half} outline")
        xs, zs = [p[0] for p in pts], [p[1] for p in pts]
        assert max(zs) - min(zs) > max(xs) - min(xs), half


def test_labels_sit_on_the_minus_x_side_of_their_windows():
    """Each label right of its centre ends lab_gap short of its window's left edge, its cap height within the window's z."""
    co_w = V("label_co_w + label_sub_gap + label_sub_w")
    for half, text_w in (("co2", co_w), ("pm", V("label_pm_w"))):
        x1 = V(f"lab_{half}_x") + text_w / 2
        assert x1 == pytest.approx(V("win_x0 - lab_gap"))
        z0, z1 = V(f"lab_{half}_z"), V(f"lab_{half}_z + label_h")
        assert V(f"win_{half}_z0") <= z0 and z1 <= V(f"win_{half}_z0 + win_len")
        assert V(f"lab_{half}_x") - text_w / 2 >= V("r_plan")       # on the face's flat


def test_openings_meet_their_areas():
    """The spec's minimums (intake >= 154.5, outlet >= 296 mm2), counted on the holes the generator cuts."""
    cut = {k: sum(1 for c in S.commands if c["command"] == "solid.cylinder" and c["params"]["name"].startswith(f"{k} ")
                  and " hole " in c["params"]["name"]) for k in ("Intake", "Outlet")}
    assert cut["Intake"] == V("in_holes") and cut["Outlet"] == V("out_holes")
    assert SS.field_area(int(V("in_holes")), V("hole_d")) >= 154.5
    assert SS.field_area(int(V("out_holes")), V("hole_d")) >= 296.0
    # the intake on the front, the outlet on the SEN66's side wall (left) and the rear: different faces, none under 10 mm
    assert {f for k, f, _ in M.fields(S) if k == "intake"} == {"front"}
    assert {f for k, f, _ in M.fields(S) if k == "outlet"} == {"left", "rear"}
    assert min(V(p[2]) for _, _, p in M.fields(S)) >= 10.0


def test_holes_keep_off_the_labels_and_the_button():
    for kind, face, (u0, u1, z0, z1) in M.fields(S):
        for o in M.face_features(S).get(face, []):
            a = (V(u0), V(u1), V(z0), V(z1))
            assert (a[1] <= o[0] - SL.WEB + 1e-9 or o[1] + SL.WEB <= a[0] + 1e-9
                    or a[3] <= o[2] - SL.WEB + 1e-9 or o[3] + SL.WEB <= a[2] + 1e-9), (kind, face, a, o)


def test_print_parts_cover_every_body():
    assert set(M.PRINT_PARTS) == set(S.bodies)
    assert M.PRINT_PARTS["shell"]["turns"] == [("x", 90)]           # face down on the textured plate
    for w in ("window_co2", "window_pm"):
        assert M.PRINT_PARTS[w] == {"turns": [("x", 90)], "ref": "shell"}
    assert M.PRINT_PARTS["base"] == {"turns": []}
    assert M.EXPORTS == [f"export/airq-mini-b-{p}.{e}" for p in M.PRINT_PARTS for e in ("3mf", "step")]


def test_button_reaches_sw1():
    """airq_face.flex_params' arithmetic, as A: the rod's end flex_gap in front of the actuator's tip, its stop on SW1's
    body (flush with the board's front edge) leaving the switch's own stop to take the push."""
    m = B.MAIN["button"]
    assert V("sw_tip") == pytest.approx(V("board_y0") + V("board_d") - m["actuator_tip_y"])
    assert V("y_pad") == pytest.approx(V("sw_tip") - V("flex_gap"))
    assert V("flex_stop") == pytest.approx(V("board_y0") - V("y_pad"))
    assert V("flex_over") == pytest.approx(V("flex_stop") - V("flex_gap") - V("sw_travel"))
    assert V("flex_over") >= 0
    rod = CMDS["Pad rod"]
    assert V(rod["base"][0]) == pytest.approx(V("sw_x")) and V(rod["base"][2]) == pytest.approx(V("sw_z"))
    assert V(rod["base"][1]) + V(rod["height"]) == pytest.approx(V("y_pad"))


def test_flexure_lies_under_the_pm_window_on_the_flat():
    """SW1 is under the PM window (the board's X = 60 end is down): the beam runs along x, its root toward -x, its
    U slot on the face's flat and WEB under the PM window; the rod on SW1's axis and on the beam."""
    pts = _sketch_pts("Flex slot outline")
    xs, zs = [p[0] for p in pts], [p[1] for p in pts]
    assert max(xs) - min(xs) > max(zs) - min(zs)                       # along x
    assert V("r_plan") + 0.5 <= min(xs) and max(xs) <= V("W - r_plan") - 0.5
    assert max(zs) + SL.WEB <= V("win_pm_z0") + 1e-9
    assert V("sw_z - rod_d / 2") >= V("sw_z - flex_w / 2") - 1e-9 and V("sw_z + rod_d / 2") <= V("sw_z + flex_w / 2") + 1e-9
    sp = SS.flexure_specs(V)
    assert sp["over"] >= 0 and sp["push_n"] < 2 * V("sw_force")


def test_hand_snap_on_the_side_walls_toward_the_rear():
    """Shell tabs on the left and right walls (the layout's tab_on), centred snap_mid along the wall: toward the rear,
    on the wall's flat, so the left one keeps off the SEN66's outlet."""
    assert LAY.snap_tab == "shell" and LAY.snap_sides == ("left", "right")
    assert V("snap_mid") == pytest.approx(LAY.snap_at)
    assert V("snap_mid + snap_len / 2") <= V("D - r_plan") + 1e-9
    for side in LAY.snap_sides:
        assert CMDS[f"Snap tab {side}"]["targets"] == ["shell"]
        assert CMDS[f"Snap pad {side}"]["targets"] == ["base"]
        tab = _box(f"Snap tab {side}")
        assert (tab[1] + tab[4]) / 2 == pytest.approx(V("snap_mid"))


OUTLET_BLOCK_MAX = 0.02       # the SEN66's outlet may lose at most 2 % of its port to the snap and the cradle


def test_sen66_outlet_is_not_blocked_by_the_snap():
    """Task 2 finding: the left snap tab stood 1.25 in front of the SEN66's port face over the outlet. The outlet's
    projection on its wall (ref_sen66's ⌀20.5 port at module x 42.4) is blocked by the snap strip (tab, ridge, ledge,
    pad) and the port-side cradle ribs by no more than OUTLET_BLOCK_MAX of its area."""
    yc, zc, r = V("sen_out_y"), V("sen_out_z"), V("sen_out_d") / 2
    assert (yc, zc, 2 * r) == pytest.approx((V("sen_y0") + SL.SEN["outlet_y"], V("sen_top") - SL.SEN["outlet_x"], SL.SEN["outlet_d"]))
    strip = SL.snap_strips(LAY)["snap_left"]
    blocks = [(strip[1], strip[2], strip[4], strip[5])]
    for n in CMDS:
        if n.startswith("Cradle port"):
            b = _box(n)
            blocks.append((b[1], b[2], b[4], b[5]))
    n_in = n_hit = 0
    step = 0.1
    for i in range(int(2 * r / step) + 1):
        for j in range(int(2 * r / step) + 1):
            y, z = yc - r + i * step, zc - r + j * step
            if (y - yc) ** 2 + (z - zc) ** 2 > r * r:
                continue
            n_in += 1
            n_hit += any(b[0] <= y <= b[2] and b[1] <= z <= b[3] for b in blocks)
    assert n_hit / n_in <= OUTLET_BLOCK_MAX


def test_usb_opening_on_j1_axis():
    """J1 turned with the board: the overmold's 12.1 runs along z, its 6.5 along x."""
    box = CMDS["USB opening"]
    x0, _, z0 = (V(e) for e in box["corner"])
    w, h = V(box["length"]), V(box["height"])
    assert (x0 + w / 2, z0 + h / 2) == pytest.approx((V("usb_x"), V("usb_z")))
    assert (w, h) == pytest.approx((6.5 + 2 * V("clr_remove"), 12.1 + 2 * V("clr_remove")))
    ko = SL.keepouts(LAY)["face_usb"]
    assert (x0, z0, x0 + w, z0 + h) == pytest.approx((ko[0], ko[2], ko[3], ko[5]))


def test_board_stands_in_two_slots():
    """Brief: two vertical channels in base ribs, board_t + 2 clr_align wide, holding the board's front and rear edges
    below its parts; the board rests on their seats; the shell's top ribs stop clr_align over its top end."""
    assert V("slot_gap") == pytest.approx(V("board_t") + 2 * V("clr_align"))
    for end in ("front", "rear"):
        lip, toe = _box(f"Board slot {end} lip"), _box(f"Board slot {end} toe")
        assert lip[3] == pytest.approx(V("board_x0 - clr_align")) and toe[0] == pytest.approx(V("board_x1 + clr_align"))
        assert toe[0] - lip[3] == pytest.approx(V("slot_gap"))
        seat = _box(f"Board slot {end} seat")
        assert seat[5] == pytest.approx(V("board_z0"))
        # the toe stays under the board's first part on its face (SW1 at the front, the module at the rear)
        assert toe[5] <= V("board_z0 + toe_h") + 1e-9
    assert _box("Board slot front stop")[4] == pytest.approx(V("board_y0 - clr_align"))
    assert _box("Board slot rear stop")[1] == pytest.approx(V("board_y1 + clr_align"))
    # the parts nearest the slots (interface.yaml): SW1's body 4.5 long round X 57, the module from X 59
    sw_low = V("board_z1") - (B.MAIN["button"]["actuator_center_x"] + 2.25)
    mod_low = V("board_z1") - B.MAIN["antenna"]["module_body"][1][0]
    assert V("board_z0 + toe_h") <= min(sw_low, mod_low) - V("clr_align") + 1e-9
    for end in ("front", "rear"):
        rib = _box(f"Board top rib {end}")
        assert rib[2] == pytest.approx(V("board_z1 + clr_align"))
        assert CMDS[f"Board top rib {end}"]["targets"] == ["shell"]


def test_sen66_cradle_takes_the_deep_module():
    """The port face is the datum: the connector-side ribs stand clr_align beyond a 21.8 deep module."""
    assert V("sen_x1") - V("sen_x0") == pytest.approx(V("sen_d"))
    assert V("crib_cx0") == pytest.approx(V("sen_x0 + sen_d + sen_d_tol + clr_align"))
    for n in CMDS:
        if n.startswith("Cradle conn"):
            assert _box(n)[0] >= V("crib_cx0") - 1e-9
    assert _box("Cradle rail port")[5] == pytest.approx(V("sen_z0"))


def test_tongue_clips_into_the_shell_located_to_clr_align():
    """Review fix round 1: no base posts. The tongue clips into the shell: the left rail's groove (back wall, ledge
    under, rail over), the clip's hook under its right end and the arm beyond it, front stops, a rear stop and stubs
    over it, each clr_align off it, all on the shell (it rides with the shell: the check's RIDES_WITH_SHELL)."""
    cA = V("clr_align")
    tg = SL.part_boxes(LAY)["tongue"]
    x0, y0, x1, y1, top, pcb0 = V("tongue_x0"), V("tongue_y0"), V("tongue_x1"), V("tongue_y1"), V("tongue_top"), V("tongue_pcb0")
    assert (x0, y0, x1, y1, top) == pytest.approx((tg[0], tg[1], tg[3], tg[4], tg[5]))
    assert not [n for n in CMDS if n.startswith("Tongue post")]
    for n in M.TONGUE_HOLD:
        assert CMDS[n]["targets"] == ["shell"], n
    groove = _box("Tongue groove left")
    assert CMDS["Tongue groove left"]["operation"] == "cut"
    assert (groove[0], groove[2], groove[5]) == pytest.approx((x0 - cA, pcb0 - cA, top + cA))
    rail = _box("Tongue rail left")
    assert rail[2] == pytest.approx(pcb0 - cA - V("tg_ledge_t")) and rail[3] == pytest.approx(x0 + V("tg_ledge"))
    hook, arm = _box("Tongue clip hook"), _box("Tongue clip arm")
    assert hook[5] == pytest.approx(pcb0 - cA) and hook[0] == pytest.approx(x1 - V("tg_hook"))
    assert arm[0] == pytest.approx(x1 + cA)
    for i in (1, 2):
        assert _box(f"Tongue stop front {i}")[4] == pytest.approx(y0 - cA)
    assert _box("Tongue stop rear")[1] == pytest.approx(y1 + cA)
    for i in (1, 2):
        b = _box(f"Tongue stub {i}")
        assert b[2] == pytest.approx(top + cA) and x0 <= b[0] and b[3] <= x1 and y0 <= b[1] and b[4] <= y1
    # off the Qwiic plug's room and over the SEN66
    plug = SL.keepouts(LAY)["plug_tongue"]
    for n in M.TONGUE_HOLD:
        assert not SL.overlaps(_box(n), plug), n
        assert _box(n)[2] > SL.part_boxes(LAY)["sen66"][5], n
    assert M.RIDES_WITH_SHELL == ("ref_tongue",) and M.rider_box(S, "ref_tongue") == pytest.approx(tg)


def test_tongue_is_supported_over_two_thirds_of_its_depth():
    """The left ledge and the hook carry the tongue along y over at least 2/3 of its depth, each round its centre
    of mass (its parts' middle, about 6.5 behind its front edge)."""
    y0, y1 = V("tongue_y0"), V("tongue_y1")
    spans = [(_box("Tongue rail left")[1], _box("Tongue rail left")[4]), (_box("Tongue clip hook")[1], _box("Tongue clip hook")[4])]
    cover = max(b for _, b in spans) - min(a for a, _ in spans)
    assert cover >= 2 / 3 * (y1 - y0)
    com = (y0 + y1) / 2
    assert all(a <= com <= b for a, b in spans)


def test_tongue_clip_is_stiff_and_fits():
    """Review: at least 1 N/mm at the tongue in every direction (tongue_hold_specs' arithmetic, PETG); the clip's
    strain under snapfit.STRAIN_MAX as the hook passes the tongue's edge, and a hand's force."""
    import snapfit
    sp = M.tongue_hold_specs(V)
    for d in ("+x", "-x", "+y", "-y", "+z", "-z"):
        assert sp[d] >= 1.0, (d, sp[d])
    assert sp["clip_strain"] <= snapfit.STRAIN_MAX
    assert sp["clip_force_n"] < 10.0


INTAKE_SHADE_MAX = 0.05        # review: the tongue's holding shades at most 5 % of the intake's holes
SHADE_DEPTH = 2.0              # what stands within this of the front wall's inner face shades the holes in front of it


def _hole_centres(prefix):
    return [(V(c["params"]["base"][0]), V(c["params"]["base"][2])) for c in S.commands
            if c["command"] == "solid.cylinder" and c["params"]["name"].startswith(prefix) and " hole " in c["params"]["name"]]


def test_tongue_holding_shades_little_of_the_intake():
    """The intake's holes (front) whose circle meets the projection of a tongue-holding feature standing within
    SHADE_DEPTH behind the wall: at most INTAKE_SHADE_MAX of them."""
    r = V("hole_d") / 2
    holes = _hole_centres("Intake ")
    assert len(holes) == V("in_holes")
    near = [_box(n) for n in M.TONGUE_HOLD if _box(n)[1] < V("wall") + SHADE_DEPTH]
    hit = sum(1 for x, z in holes if any(b[0] - r < x < b[3] + r and b[2] - r < z < b[5] + r for b in near))
    assert hit / len(holes) <= INTAKE_SHADE_MAX


def test_qwiic_reaches_the_tongue_with_the_shell_lifted():
    """The tongue rides in the shell: with the shell held a whole case height over its seat (clear of everything in
    the base) the Qwiic's straight run from J4's plug to the tongue's, plus a bend at each plug and the cable margin,
    is within the 100 mm cable."""
    pts = dict(LAY.paths)["qwiic"]
    a, b = pts[0], pts[-1]                                   # the tongue's plug end, J4's
    lifted = (a[0], a[1], a[2] + V("H"))
    run = math.dist(lifted, b) + 2 * SL.PLUG_BEND + SL.CABLE_MARGIN
    assert run <= LAY.routes["qwiic_cable"]


def test_shell_snap_tabs_have_room_to_flex():
    """Review: the shell tab's gap to the outer wall (snap_gap) takes its deflection (snap_bump) with clr_remove to
    spare, the base's notch opens the rim over the whole gap, and nothing of the model stands in it."""
    assert V("snap_gap") >= V("snap_bump + clr_remove") - 1e-9
    for side in LAY.snap_sides:
        tab = _box(f"Snap tab {side}")
        notch = _box(f"Snap notch {side}")
        if side == "left":
            gap = (V("wall"), tab[1], tab[2], tab[0], tab[4], tab[5])
        else:
            gap = (tab[3], tab[1], tab[2], V("W - wall"), tab[4], tab[5])
        assert gap[3] - gap[0] == pytest.approx(V("snap_gap"))
        assert notch[1] <= gap[1] and gap[4] <= notch[4] and notch[0] <= gap[0] + 1e-9 and gap[3] <= notch[3] + 1e-9
        for n, c in CMDS.items():
            if c.get("operation") == "join" and "corner" in c and not n.startswith("Snap") and "length" in c:
                assert not SL.overlaps(_box(n), gap), (side, n)


def test_board_prongs_have_lead_ins():
    """Review: each top-rib prong's tip is chamfered on its edge toward the board (the shell closed blind lands on it)."""
    leads = {c["params"]["name"]: c["params"] for c in S.commands if c["command"] == "solid.chamfer" and "prong" in c["params"]["name"]}
    assert len(leads) == 4
    for n, c in leads.items():
        assert c["distance"] == "prong_chamfer" and c["body"] == "shell"
        x, _, z = c["edges"][0]
        assert x == pytest.approx(V("board_x0 - clr_align")) or x == pytest.approx(V("slot_tx0"))
        assert z < V("board_z1")


def test_slack_bay_holds_the_spare_cable_out_of_the_air_and_the_light():
    """The layout's bay over the board's top end (J2's and J4's plugs in it) holds both cables' spare, plug rooms
    deducted, and lies outside the light path and the air's way from the intake to the SEN66's inlets."""
    bay = LAY.slack_bay
    assert (V("bay_x0"), V("bay_y0"), V("bay_z0"), V("bay_x1"), V("bay_y1"), V("bay_z1")) == pytest.approx(bay)
    kos = SL.keepouts(LAY)
    plugs = sum(SL._vol(kos[k]) for k in ("plug_j2", "plug_j4"))
    cap = (SL._vol(bay) - plugs) / (math.pi * (V("cable_gh_d") / 2) ** 2) * SL.PACKING
    assert cap >= SL.slack_needed(LAY)
    # the light path: the windows from the face back to the LEDs
    light = [(V("win_x0"), 0, V(f"win_{h}_z0"), V("win_x0 + win_h"), V("led_y"), V(f"win_{h}_z0 + win_len")) for h in ("co2", "pm")]
    # the air: the front band behind the intake, the plenum at the port face, and over the SEN66 in front of the tongue's back
    tg = SL.part_boxes(LAY)["tongue"]
    air = [(0, 0, 0, V("W"), V("sen_y0"), V("H")), (0, 0, 0, V("sen_x0"), V("D"), V("H")),
           (0, 0, V("sen_top"), V("sen_x1"), tg[4], V("H"))]
    for b in light + air:
        assert not SL.overlaps(bay, b), b


def test_tip_stability():
    """Brief: the base's footprint centre stays inside its support at a 10 degree tilt (centre of mass at half height)."""
    half = min(LAY.W, LAY.D) / 2 - V("reveal") - V("bed_chamfer")         # the base's foot, chamfer off
    assert math.degrees(math.atan(half / (LAY.H / 2))) > 10.0
    assert math.degrees(math.atan((min(LAY.W, LAY.D) / 2) / (LAY.H / 2))) > 10.0


def test_button_slot_sealed_by_its_shroud():
    """Review fix round 1: SW1's axis is at z 8.95, so the button's U slot reaches under the 10 mm rule; a shroud
    plate seals it from the inside, clr_align behind the beam at its full travel, the rod through a hole rod_d +
    2 clr_remove across (a ring of at most 2 mm2 the only way in). The low probes cover every wall's flat; over the
    slot's span the front's probe is the seal's layer, its one opening that ring (the check's expected area)."""
    pts = _sketch_pts("Flex slot outline")
    s0, s1 = min(p[0] for p in pts), max(p[0] for p in pts)
    z0, z1 = min(p[1] for p in pts), max(p[1] for p in pts)
    assert z0 < 10.0                                                     # the slot does reach under 10
    sh = _box("Button shroud")
    m = V("shroud_m")
    assert sh[0] == pytest.approx(s0 - m) and sh[3] == pytest.approx(s1 + m)
    assert sh[2] == pytest.approx(z0 - m) and sh[5] == pytest.approx(z1 + m)
    assert sh[1] == pytest.approx(V("flex_t + sw_travel + flex_gap + clr_align"))      # clear of the beam's travel
    assert sh[4] > V("wall") and sh[4] + V("clr_align") <= V("wall + clr_snap") + 1e-9         # off the base core
    assert sh[2] > V("rim_h + wall") - 0.0                              # over the base rim
    hole, rod = CMDS["Button shroud rod hole"], CMDS["Pad rod rejoined"]
    assert V(hole["diameter"]) == pytest.approx(V("rod_d + 2 * clr_remove")) and hole["operation"] == "cut"
    assert V(hole["base"][1]) < sh[1] and V(hole["base"][1]) + V(hole["height"]) > V("y_pad")     # through, past the tip
    assert V(rod["diameter"]) == pytest.approx(V("rod_d")) and rod["operation"] == "join"
    assert [V(c) for c in rod["base"]] == pytest.approx([V(c) for c in CMDS["Pad rod"]["base"]])
    assert V(rod["height"]) == pytest.approx(V(CMDS["Pad rod"]["height"]))                       # the rod whole again
    ring = math.pi / 4 * (V("shroud_hole_d") ** 2 - V("rod_d") ** 2)
    assert ring <= 2.0
    assert V(rod["base"][1]) < sh[1] and V(rod["base"][1]) + V(rod["height"]) > sh[4]          # the rod runs through
    lows = {}
    for e in M.low_probes(S):
        c, exp, depth = e if isinstance(e, tuple) else (e, None, None)
        lows[c["params"]["body_name"]] = (c["params"], exp, depth)
    assert set(lows) == {"low_front_l", "low_front_seal", "low_front_r", "low_rear", "low_left", "low_right"}
    lf, seal, rf = lows["low_front_l"][0], lows["low_front_seal"], lows["low_front_r"][0]
    assert V(lf["corner"][0]) + V(lf["length"]) == pytest.approx(s0) and V(rf["corner"][0]) == pytest.approx(s1)
    sp = seal[0]
    assert V(sp["corner"][0]) == pytest.approx(s0) and V(sp["length"]) == pytest.approx(s1 - s0)
    assert V(sp["corner"][1]) == pytest.approx(sh[1]) and V(sp["corner"][1]) + V(sp["width"]) == pytest.approx(V("wall"))
    assert V(sp["corner"][2]) + V(sp["height"]) >= max(10.0, V("sw_z + shroud_hole_d / 2"))
    assert V(seal[1]) == pytest.approx(ring) and V(seal[2]) == pytest.approx(V("wall - shroud_y0"))
    for name, (p, exp, _) in lows.items():
        if exp is None:
            assert V(p["corner"][2]) + V(p["height"]) == pytest.approx(10.0)
    for k, f, b in LAY.openings:
        assert b[2] >= 10.0, (k, f)
    assert V("veml_z - veml_d / 2") >= 10.0 and V("usb_z - (usb_w + 2 * clr_remove) / 2") >= 10.0


def test_model_meets_the_check_contract():
    import shape_study_check as C
    assert C.contract_faults(M) == []


def test_sweep_steps_every_mm_through_the_case():
    import shape_study_check as C
    dz = C.sweep_dz(V("case_h"))
    assert dz[: int(V("case_h"))] == list(range(1, int(V("case_h")) + 1))
    assert [d for d in dz if d > V("case_h")] == [d for d in C.PLAN_DZ if d > V("case_h")]


def test_sweep_is_checked_in_chunks_under_the_cli_limit():
    """B's 75 raises of four bodies (the tongue rides with the shell) pass solidcraft-cli's 10000 excluded pairs in one run: the check splits them
    into chunks of whole raises, every copy in one chunk, every run under the limit, each further run leaving out
    the pairs the main run checked (no copy pairs with another chunk's: their copies are deleted first)."""
    import shape_study_check as C
    chunks, runs = C.sweep_chunks(M, S)
    assert len(chunks) > 1 and all(len(r) <= C.EXCLUDE_MAX for r in runs)
    names = [n for ch in chunks for n in C._names(ch)]
    assert names == C._names(C.sweeps(S, M))
    assert all(len(ch) % 4 == 0 for ch in chunks)                    # the shell, both windows and the tongue per raise
    assert len([n for n in names if n.startswith("ride_ref_tongue_up_")]) == len(C.sweep_dz(V("case_h")))
    sc = C.check_script(M)
    steps = sc["commands"]
    for i, prev in zip(sc["mark"]["sweep_more"], chunks):
        dels = [c for c in steps[:i] if c["command"] == "timeline.delete" and c["params"]["features"] == C._names(prev)]
        assert len(dels) == 1


def test_opening_probes_know_their_depth():
    probes = {c["params"]["body_name"]: (kind, exp, depth) for c, kind, exp, depth in M.opening_probes(S)}
    assert V(probes["op_usb"][2]) == pytest.approx(V("wall - usb_chamfer - 0.05"))
    assert V(probes["op_veml"][2]) == pytest.approx(V("wall"))
    assert all(exp is None for k, exp, _ in probes.values() if k in ("intake", "outlet"))


def test_registered():
    assert encbuild.DESIGNS["airq-mini-b"] == "airq_mini_b"
    assert M.DESIGN == "airq-mini-b" and M.OUTPUT == "airq-mini-b.sc"


# --- SolidCraft ------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def built(cli):
    return encbuild.build("airq-mini-b", cli, commit=False)


def test_build_and_bounding_box(built):
    assert not built["warnings"], built["warnings"]
    assert sorted(built["bodies"]) == sorted(S.bodies)
    box = encbuild.union(built["bodies"].values())
    assert box["min"] == pytest.approx([0, 0, 0], abs=0.01)
    assert box["max"] == pytest.approx([LAY.W, LAY.D, LAY.H], abs=0.01)
    files = {e["file"].name for e in built["exports"]}
    assert files == {f"airq-mini-b-{p}.{e}" for p in M.PRINT_PARTS for e in ("3mf", "step")}


@pytest.fixture(scope="module")
def check(cli):
    import shape_study_check
    return shape_study_check.run(M, cli)


def test_no_interference_with_the_references(check):
    assert check["interference"] == []


def test_shell_rests_on_the_base_without_overlap(check):
    assert check["shell_base"] == []


def test_shell_way_on_is_clear(check):
    assert check["sweep"] == []
    assert check["snap_engage"]                # the tabs' ridges ride over the base's pads on the way


def test_snap_tabs_have_room_to_flex(check):
    assert check["flex_room"] == []           # shell tabs: no base-tab probes (their gap is built in)


def test_board_goes_in(check):
    assert check["board_in"] == []


def test_windows_touch_the_shell_exactly(check):
    assert check["windows"]["overlap_mm3"] == pytest.approx(0, abs=1e-3)
    assert check["windows"]["nudged_mm3"] > 0


def test_sen66_depth_extremes_fit(check):
    assert check["extremes"] == []


def test_nothing_opens_below_10_mm(check):
    assert check["low"] == []


PAIR_FLOOR = 11000            # about 75 % of B's measured 14818 candidate pairs (main run and the sweep's second chunk)


def test_every_pair_was_checked(check):
    assert check["unchecked"] == []
    assert check["pairs"]["pairs_candidate"] > PAIR_FLOOR and check["pairs"]["pairs_not_checked"] == 0


def test_intake_and_outlet_apart(check):
    assert math.isfinite(check["apart_mm"]) and check["apart_mm"] >= 20.0


def test_antenna_distance_reported(check):
    assert math.isfinite(check["antenna_mm"]) and check["antenna_mm"] > 0             # reported, not a gate


def test_open_areas_measured(check):
    assert check["open_mm2"]["intake"] == pytest.approx(SS.field_area(int(V("in_holes")), V("hole_d")), rel=0.02)
    assert check["open_mm2"]["outlet"] == pytest.approx(SS.field_area(int(V("out_holes")), V("hole_d")), rel=0.02)


def test_usb_and_light_windows_open_as_drawn(check):
    assert set(check["open_expect"]) == {"op_usb", "op_veml", "low_front_seal"}
    for n, exp in check["open_expect"].items():
        assert check["open_mm2"][n] == pytest.approx(exp, rel=0.02), n
