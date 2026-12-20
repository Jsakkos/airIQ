"""The airQ mini shape study's model B, the upright slab (enclosure/src/airq_mini_b.py), and its check
(enclosure/src/shape_study_check.py, shared with model A). Spec: docs/superpowers/specs/2026-12-17-mini-shape-study-design.md;
revision 1 (hood and L-base): docs/superpowers/specs/2026-12-19-mini-b-revision-design.md.

Fast tests (CI included): the bodies, the envelope and the poses from `shape_layout_b1.layout_b1`, the board's
positions read from interface.yaml, the vertical light windows and their inlaid labels, the hole bands' open areas
(every hole through its wall's local thickness), the print parts, the button's reach, the USB-C opening, plug well,
cable channel and notch on the base, the board held by the base (floor slots, the back-wall channel and its detent,
nothing in the antenna's way in) and located at its top front corner by the hood, the clearance beside the hole
bands, the SEN66 cradle (revision 2: taller, low under the outlet), the front rim's round (revision 2), the board's
rear locator in the hood (revision 2: lead-in, clear of the plugs, the bay and the cables, printable), the tongue's
grooves in the shell (revision 2: slid in from the back, ledges only where no part sweeps, one crush rib squeezing
in the layer plane, its hold and push and the README's tuning range, intake shading, the Qwiic with the shell
lifted), the button's shroud (its clearance to the beam and its leak), printing without supports, the locking snaps (low, clear of the SEN66 and its outlet, their flex room), the slack bay, the
tip stability, the joint test's values, the registration, and the check's inputs (the sweep's parts, its chunks, the
probes, the snap ride and the grip's bite as the check reads them). SolidCraft tests (skipped without
solidcraft-cli): the build, and the check design (interference with the references and the cable keep-outs, the
side-angle plug's envelope and the cable's run, the hood's way on over the back wall, the locking tabs' flex room,
the board's way in biting only at the grip, the tongue's crush rib the only contact with the tongue, the windows and
the labels touching the shell, the SEN66 at its depth extremes, nothing open under 10 mm but the ring round the button's rod in its shroud, the cable's route and the
back's seam (the assembly joint), the open areas, the intake to outlet distance, the antenna distance).
"""
import math
import re

import pytest

import airq_mini_b as M
import board_sources as B
import encbuild
import hood_base as HB
import shape_layout as SL
import shape_layout_b1 as L1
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
    assert M.PARTS == ("shell", "base", "window_co2", "window_pm", "label_co2", "label_pm")
    assert M.SHELL_PARTS == ("shell", "window_co2", "window_pm", "label_co2", "label_pm")
    assert S.bodies == list(M.PARTS)


def test_envelope_matches_layout():
    """Revision 1: Task 1's layout (W + 5 toward J1, D to the plug envelope's end), the form's r_plan 6 and r_top 4."""
    lay = L1.layout_b1()
    assert LAY == lay and LAY.name == "b1"           # by value: test_shape_layout_b1 clears layout_b1's cache
    assert (V("W"), V("D"), V("H")) == pytest.approx((lay.W, lay.D, lay.H), abs=1e-4)
    assert (V("case_w"), V("case_d"), V("case_h")) == pytest.approx((lay.W, lay.D, lay.H), abs=1e-4)
    assert V("D") == pytest.approx(V("board_y1 + plug_out + clr_remove"), abs=1e-4)      # the envelope ends flush
    assert V("r_plan") == L1.FORM["r_plan"] == 6.0 and V("r_top") == L1.FORM["r_top"] == 4.0


def test_layout_parameters_say_so():
    for n in ("W", "D", "H", "board_x0", "board_y0", "board_z0", "sen_x0", "sen_y0", "sen_z0", "tongue_x0", "tongue_y0",
              "tongue_top"):
        assert "shape_layout_b1.layout_b1" in S.params[n].comment, n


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


def test_labels_are_inlays():
    """Spec 'Labels': flush inlays label_depth (0.6) deep, bodies label_co2 and label_pm, each label's text cut from the
    shell and filled by its body; every stroke >= 0.8; each label at least WEB from its window."""
    assert V("label_depth") == pytest.approx(0.6) and HB.label_size_ok(V)
    for half in ("co2", "pm"):
        assert f"label_{half}" in S.bodies
        rec, seed, fill = CMDS[f"Label {half} recess"], CMDS[f"Label {half} seed"], CMDS[f"Label {half}"]
        assert rec["operation"] == "cut" and rec["targets"] == ["shell"] and V(rec["distance"]) == pytest.approx(V("label_depth"))
        assert rec["sketch"] == seed["sketch"] == fill["sketch"] == f"Label {half} outline"
        assert seed["body_name"] == f"label_{half}" and fill["targets"] == [f"label_{half}"]
    assert "Labels" not in CMDS                                      # shape_study's deboss is gone
    # the owner's real subscript: its own sketch (hood_base.subscript_sketch), cut and joined into label_co2
    sub_rec, sub = CMDS["Label co2 sub recess"], CMDS["Label co2 sub"]
    assert sub_rec["operation"] == "cut" and sub_rec["targets"] == ["shell"] and sub["targets"] == ["label_co2"]
    assert sub_rec["sketch"] == sub["sketch"] == "Label co2 sub outline"
    assert V("label_sub_h + 2 * label_sub_off") < 0.75 * V("label_h")
    feats = M.face_features(S)["front"]
    # the CO2 label's keep-off box reaches down to the subscript's thickened outline
    assert feats[3][2] == pytest.approx(V("lab_co2_z - label_sub_drop - label_sub_off") - M.LABEL_OVERSHOOT)
    assert feats[3][1] - feats[3][0] == pytest.approx(V("label_co_w + label_sub_gap + label_sub_w"))
    for win, lab in ((feats[0], feats[3]), (feats[1], feats[4])):
        assert win[0] - lab[1] >= SL.WEB - 1e-9                       # left of its window by WEB at least


def test_labels_sit_on_the_minus_x_side_of_their_windows():
    """Each label right of its centre ends lab_gap short of its window's left edge, its cap height within the window's z."""
    co_w = V("label_co_w + label_sub_gap + label_sub_w")
    for half, text_w in (("co2", co_w), ("pm", V("label_pm_w"))):
        x1 = V(f"lab_{half}_x") + text_w / 2
        assert x1 == pytest.approx(V("win_x0 - lab_gap"))
        z0, z1 = V(f"lab_{half}_z"), V(f"lab_{half}_z + label_h")
        assert V(f"win_{half}_z0") <= z0 and z1 <= V(f"win_{half}_z0 + win_len")
        assert V(f"lab_{half}_x") - text_w / 2 >= V("r_plan")       # on the face's flat


def _holes():
    """{(kind, face): [(u, z, cylinder params)]} of every band hole the build cuts."""
    out = {}
    for c in S.commands:
        n = c["params"].get("name", "") if isinstance(c.get("params"), dict) else ""
        if c["command"] == "solid.cylinder" and " hole " in n and n.startswith(("Intake ", "Outlet ")):
            kind, face = n.split(" ")[0].lower(), n.split(" ")[1]
            b = [V(e) for e in c["params"]["base"]]
            u = b[0] if face in ("front", "rear") else b[1]
            out.setdefault((kind, face), []).append((u, b[2], c["params"]))
    return out


def _blind(c) -> bool:
    """A band hole's cylinder ends in the wall (it leaves the inner skin): front or left, from outside."""
    return V(c["base"][1]) + V(c["height"]) < V("wall") - 1e-6 if c["axis"] == "Y" and V(c["base"][1]) < 0 else False


def _open_holes():
    return {k: [h for h in hs if not _blind(h[2])] for k, hs in _holes().items()}


def _facing(face="front"):
    """What faces the front wall within clr_holes, independently of the model's own list: every rigid part (the
    tongue included) and every box joined to the hood, standing between the wall's inner face and clr_holes behind
    it."""
    lim = V("wall + clr_holes") - 1e-9
    boxes = [SL.part_boxes(LAY)[n] for n in ("board", "board_parts", "antenna", "sen66", "tongue")]
    boxes += [_box(n) for n, c in CMDS.items() if c.get("operation") == "join" and c.get("targets") == ["shell"] and "corner" in c]
    return [b for b in boxes if b[1] < lim and b[4] > V("wall")]


def _meets(b, x, z):
    return math.hypot(max(b[0] - x, 0.0, x - b[3]), max(b[2] - z, 0.0, z - b[5])) < V("hole_d") / 2


def test_openings_meet_their_areas():
    """The spec's minimums (intake >= 155, outlet >= 296 mm2), counted on the open holes the generator cuts (Task 4
    fix 1: the blind ones do not count): Task 1's bands, hole for hole (intake on the front and right walls, outlet on
    the left wall and the base's back wall)."""
    holes, opened = _holes(), _open_holes()
    cut = {k: sum(len(v) for (kk, _), v in opened.items() if kk == k) for k in ("intake", "outlet")}
    assert cut["intake"] == V("in_holes") and cut["outlet"] == V("out_holes")
    assert SS.field_area(int(V("in_holes")), V("hole_d")) >= 155.0
    assert SS.field_area(int(V("out_holes")), V("hole_d")) >= 296.0
    blind = sum(len(hs) - len(opened[k]) for k, hs in holes.items())
    assert blind == sum(len(hs) for _, hs in L1.band_centres(LAY)["intake"]) - V("in_holes")
    assert SS.field_area(int(V("out_holes")), V("hole_d")) == pytest.approx(L1.open_area_b1(LAY, "outlet"))
    for kind, pieces in L1.band_centres(LAY).items():
        for face, hs in pieces:
            got = [c for u, z, _ in holes[(kind, face)] for c in (u, z)]
            assert got == pytest.approx([c for h in hs for c in h], abs=1e-4), (kind, face)
            target = "base" if face == "rear" else "shell"
            assert all(c["targets"] == [target] for _, _, c in holes[(kind, face)]), (kind, face)
    assert {f for k, f, _ in M.fields(S) if k == "intake"} == {"front", "right"}
    assert {f for k, f, _ in M.fields(S) if k == "outlet"} == {"left", "rear"}
    assert min(V(p[2]) for _, _, p in M.fields(S)) >= 10.0


def test_holes_keep_off_the_face_features():
    """Every hole's circle keeps WEB off the face's own features (windows, light window, labels, flexure; on the back
    face the USB opening and the plug well)."""
    r = V("hole_d") / 2
    feats = M.face_features(S)
    for (kind, face), hs in _holes().items():
        for u, z, _ in hs:
            for o in feats.get(face, []):
                d = math.hypot(max(o[0] - u, 0.0, u - o[1]), max(o[2] - z, 0.0, z - o[3]))
                assert d >= r + SL.WEB - 1e-6, (kind, face, u, z, o)


def test_every_band_hole_opens_through():
    """Controller ruling (Task 4): where a side wall's band reaches the hood frame's 45 deg inside slope, or the rear
    band passes behind the back wall's edge tongue rib, the hole is cut through the local thickness (a longer
    cylinder, its centre kept): every cylinder runs from outside its wall's outer plane to past the material inside."""
    xf0, xf1, _, _ = (V(e) for e in HB._frame_extent())
    ft, r, w = V("case_d - frame_t"), V("hole_d / 2"), V("wall")
    rib = V("groove_lip + groove_w - groove_play")
    px0, px1 = V("r_plan + frame_lip"), V("case_w - r_plan - frame_lip")
    n_deep = 0
    for (kind, face), hs in _holes().items():
        for u, z, c in hs:
            a, h = V(c["base"][0 if face in ("left", "right") else 1]), V(c["height"])
            if face == "front":
                inner = w
                if _blind(c):                                                # Task 4 fix 1: the skin stays
                    assert a < 0 and w - (a + h) == pytest.approx(V("blind_skin")) and V("blind_skin") >= 0.6
                    continue
                assert a < 0 and a + h >= inner + 0.05, (face, u, z)
            elif face == "left":
                inner = max(w, xf0 - (ft - u - r))
                assert a < 0 and a + h >= inner + 0.05, (face, u, z, inner)
            elif face == "right":
                inner = max(w, V("case_w") - xf1 - (ft - u - r))
                assert a + h > V("case_w") and a <= V("case_w") - inner - 0.05, (face, u, z, inner)
            else:                                                            # rear, the base's back wall
                inner = rib if (u - r < px0 + w or u + r > px1 - w) else w
                assert a + h > V("case_d") and a <= V("case_d") - inner - 0.05, (face, u, z, inner)
            n_deep += inner > w + 1e-9
    assert n_deep > 0                                                    # the slope zone and the rib do take some


def test_rear_holes_pass_the_tongue_rib_profile():
    """Review (Task 4 fix 1): the back wall's edge tongue's real profile (`hood_base.tongue_profile`: s outward from
    the panel's side edge, d in from the back face): at every point of each rear hole's circle, the material's depth
    there (the profile's, else wall) is less than the hole's cut."""
    prof = HB.tongue_profile(V)
    px0, px1 = V("r_plan + frame_lip"), V("case_w - r_plan - frame_lip")
    r = V("hole_d / 2")

    def depth(s):
        """The material's depth behind the back face at s: the profile's d where its polygon spans s."""
        best = V("wall")
        for (s0, d0), (s1, d1) in zip(prof, prof[1:] + prof[:1]):
            if min(s0, s1) - 1e-9 <= s <= max(s0, s1) + 1e-9:
                d = d0 if abs(s1 - s0) < 1e-12 else d0 + (d1 - d0) * (s - s0) / (s1 - s0)
                best = max(best, d0 if abs(s1 - s0) < 1e-12 else d, d1 if abs(s1 - s0) < 1e-12 else d)
        return best
    for u, z, c in _holes()[("outlet", "rear")]:
        cut = V("case_d") - V(c["base"][1])                                  # from the cut's start to the back face
        for k in range(41):
            x = u - r + 2 * r * k / 40
            s = max(px0 - x, x - px1)                                        # outward from the nearer side edge
            assert cut >= depth(s) + 0.05, (u, z, x, s, depth(s), cut)


def test_print_parts_cover_every_body():
    assert set(M.PRINT_PARTS) == set(S.bodies)
    assert M.PRINT_PARTS["shell"]["turns"] == [("x", 90)]           # face down on the textured plate
    for w in ("window_co2", "window_pm", "label_co2", "label_pm"):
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


def _lock_box(side):
    """The left or right locking snap's extent (x0, y0, z0, x1, y1, z1): its tab with the root web and the catch, from
    hood_base._lock's expressions at the build's lock_at and lock_z."""
    g = HB._lock(side, "lock_at", "lock_z")
    o0, o1 = V("wall - 0.3"), V(f"{g['o_ti']} + {g['hc']}")
    x0, x1 = (o0, o1) if side == "left" else (V("case_w") - o1, V("case_w") - o0)
    return x0, V(f"({g['y_r']}) - ({g['w45']})"), V(g["z_t"]), x1, V(g["y_f"]), V(f"({g['z_t']}) + snap_len")


def test_lock_snaps_low_and_clear_of_the_sen66():
    """Controller ruling (Task 4): hood_base.lock_snap on the left and right walls, low: the tabs end under the 10 mm
    line (under the left outlet band); the left one under the SEN66 (its pad clr_align below the module) and between
    the cradle's port-side ribs, clr_remove off them; each holds 20 N, strains <= 0.02 and releases through the floor."""
    import snapfit
    sp = HB.lock_snap_specs(V)
    assert sp["hold_n"] >= 20.0 and sp["strain"] <= snapfit.STRAIN_MAX and sp["release_ok"]
    for side in ("left", "right"):
        assert CMDS[f"Lock tab {side}"]["targets"] == ["shell"] and CMDS[f"Lock pad {side}"]["targets"] == ["base"]
        assert CMDS[f"Lock release {side}"]["targets"] == ["base"]
        b = _lock_box(side)
        assert b[5] <= SL.OPEN_MIN - 0.5                                   # below the bands' lowest holes
        assert V("r_plan") <= b[1] and b[4] <= V("case_d - r_plan")          # on the wall's flat
    pad = _box("Lock pad left")
    assert pad[5] <= V("sen_z0 - clr_align") + 1e-9                         # under the SEN66
    left = _lock_box("left")
    for n in CMDS:
        if n.startswith(("Cradle port", "Cradle end")):
            rib = _box(n)
            if rib[0] < left[3] and left[0] < rib[3]:                     # the ribs it could meet in x
                assert rib[4] + V("clr_remove") <= left[1] + 1e-9 or left[4] + V("clr_remove") <= rib[1] + 1e-9, n
    g = HB._lock("left", "lock_at", "lock_z")
    assert V(g["o_ti"]) <= V("sen_x0 - clr_align") + 1e-9                    # the tab beside the module
    # review (Task 4 fix 1): as the hood comes down the catch passes the module's port face and its port-side ribs
    # (the module may sit against them): its inner face stays clr_align off the ribs' inner face the whole way
    catch_x1 = V(f"{g['o_ti']} + {g['hc']}")
    assert catch_x1 + V("clr_align") <= V("crib_px1") + 1e-9
    yc0, yc1 = V(g["y_c"]), V(g["y_f"])
    assert V("sen_y0") < yc0 < yc1 < V("sen_y1")                              # it does pass the module's face
    assert V(g["z"]) <= V("sen_z0 - clr_align") + 1e-9                       # the catch (further in) under it


OUTLET_BLOCK_MAX = 0.02       # the SEN66's outlet may lose at most 2 % of its port to the snap and the cradle


def test_sen66_outlet_is_not_blocked_by_the_snap():
    """Task 2 finding: the left snap tab stood 1.25 in front of the SEN66's port face over the outlet. The outlet's
    projection on its wall (ref_sen66's ⌀20.5 port at module x 42.4) is blocked by the left locking snap (tab, web,
    catch) and the port-side cradle ribs by no more than OUTLET_BLOCK_MAX of its area."""
    yc, zc, r = V("sen_out_y"), V("sen_out_z"), V("sen_out_d") / 2
    assert (yc, zc, 2 * r) == pytest.approx((V("sen_y0") + SL.SEN["outlet_y"], V("sen_top") - SL.SEN["outlet_x"], SL.SEN["outlet_d"]))
    lk = _lock_box("left")
    blocks = [(lk[1], lk[2], lk[4], lk[5])]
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
    """J1 turned with the board: the overmold's 12.1 runs along z, its 6.5 along x; cut from the base (it holds the
    board, so the opening lines up with J1 by construction)."""
    box = CMDS["USB opening"]
    assert box["targets"] == ["base"] and CMDS["USB opening chamfer"]["body"] == "base"
    x0, _, z0 = (V(e) for e in box["corner"])
    w, h = V(box["length"]), V(box["height"])
    assert (x0 + w / 2, z0 + h / 2) == pytest.approx((V("usb_x"), V("usb_z")))
    assert (w, h) == pytest.approx((6.5 + 2 * V("clr_remove"), 12.1 + 2 * V("clr_remove")))
    ko = SL.keepouts(LAY)["face_usb"]
    assert (x0, z0, x0 + w, z0 + h) == pytest.approx((ko[0], ko[2], ko[3], ko[5]))


def test_usb_well_and_channel_on_the_base():
    """Spec 'USB-C and cable': the well (the plug envelope, clr_remove round it, from J1's mouth to the back face), its
    top a 45 deg roof and a bridge; the cable channel down the back to the shelf with lips leaving a cable_d - 0.4
    mouth, and the notch through the foot; all cut from the base, nothing from the shell there."""
    well = L1.well_box(LAY)
    assert (V("well_x0"), V("board_y1"), V("well_z0"), V("well_x1"), V("case_d"), V("well_z1")) == pytest.approx(well, abs=1e-4)
    for n in ("USB opening", "Plug well", "Plug well roof", "Cable channel", "Cable notch", "Antenna column"):
        assert CMDS[n]["operation"] == "cut" and CMDS[n]["targets"] == ["base"], n
    pw = _box("Plug well")
    assert pw[0] == pytest.approx(well[0]) and pw[3] == pytest.approx(well[3])
    assert pw[1] == pytest.approx(well[1]) and pw[4] >= well[4]                     # through to the back face
    assert pw[2] == pytest.approx(well[2]) and pw[5] == pytest.approx(well[5])
    # the roof: 45 deg from the side walls up to the antenna's way in, its top a bridge
    roof = _sketch_pts("Plug well roof outline")
    top = max(z for _, z in roof)
    for (xa, za), (xb, zb) in zip(roof, roof[1:] + roof[:1]):
        if abs(za - zb) > 1e-6 and min(za, zb) >= V("well_z1") - 1e-6:
            assert abs(abs(zb - za) - abs(xb - xa)) < 1e-6, (xa, za, xb, zb)     # the slopes: 45 deg
    assert top > V("well_z1") and V(M.PRINT_BRIDGES["Plug well roof"]) <= 10.0
    # straight overmold 12.1 x 6.5 (turned) through the opening and the well
    ox0, ox1 = V("usb_x - usb_h / 2"), V("usb_x + usb_h / 2")
    oz0, oz1 = V("usb_z - usb_w / 2"), V("usb_z + usb_w / 2")
    assert pw[0] <= ox0 and ox1 <= pw[3] and pw[2] <= oz0 and oz1 <= pw[5]
    # the channel and the notch: Task 1's cable path
    ch, nt = _box("Cable channel"), _box("Cable notch")
    cp = L1.cable_path(LAY)
    assert (ch[0], ch[1], ch[2], ch[3]) == pytest.approx(cp[0][:4], abs=1e-4) and ch[4] >= V("case_d") and ch[5] >= cp[0][5]
    assert (nt[0], nt[1], nt[3]) == pytest.approx((cp[1][0], cp[1][1], cp[1][3]), abs=1e-4)
    assert nt[2] < 0 and nt[5] >= cp[1][5] - 1e-6 and nt[4] >= V("case_d")           # through the foot and the reveal
    ll, lr = _box("Cable lip left"), _box("Cable lip right")
    assert lr[0] - ll[3] == pytest.approx(V("cable_d") - 0.4)
    assert ll[0] == pytest.approx(ch[0]) and lr[3] == pytest.approx(ch[3])
    assert ll[4] == pytest.approx(V("case_d")) and ll[2] == 0 and ll[5] >= cp[0][5] - 1e-6    # floor up, vertical
    for n in ("Cable lip left", "Cable lip right"):
        assert CMDS[n]["targets"] == ["base"]
    # nothing of the shell is cut where the well and the channel are
    for n, c in CMDS.items():
        if c.get("operation") == "cut" and c.get("targets") == ["shell"] and "corner" in c:
            assert not SL.overlaps(_box(n), (pw[0], pw[1], V("wall"), pw[3], V("case_d") + 1, pw[5])), n    # the skirt trim is under


def test_board_stands_in_two_slots():
    """Brief: two vertical channels in base ribs, board_t + 2 clr_align wide, holding the board's front and rear edges
    below its parts; the board rests on their seats (revision 1: the shell's top ribs are gone, the front locator and
    the back-wall channel take their place)."""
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
    # the front slot stands clr_align behind the button shroud's plate, inside the base core's outline
    for n in ("Board slot front seat", "Board slot front lip", "Board slot front stop"):
        assert _box(n)[1] == pytest.approx(V("shroud_y0 + shroud_t + clr_align")) and _box(n)[1] >= V("wall + clr_snap")
    assert _box("Board slot front stop")[4] - _box("Board slot front stop")[1] >= 0.6
    assert _box("Board slot rear stop")[1] == pytest.approx(V("board_y1 + clr_align"))
    # the parts nearest the slots (interface.yaml): SW1's body 4.5 long round X 57, the module from X 59
    sw_low = V("board_z1") - (B.MAIN["button"]["actuator_center_x"] + 2.25)
    mod_low = V("board_z1") - B.MAIN["antenna"]["module_body"][1][0]
    assert V("board_z0 + toe_h") <= min(sw_low, mod_low) - V("clr_align") + 1e-9
    assert not [n for n in CMDS if n.startswith(("Board top rib", "Board top prong"))]


def _courtyards_world():
    """Every main-board part's courtyard as world (y0, y1, z_low): y = board_y1 - Y, its lowest point z = board_z1 - X1."""
    by1, bz1 = V("board_y1"), V("board_z1")
    return {ref: (by1 - y1, by1 - y0, bz1 - x1) for ref, ((x0, y0), (x1, y1)) in HB.board_courtyards().items()}


def test_board_detent_grips():
    """Review (Task 4 fix 1, controller ruling): with the hood off, the base alone holds the board. The grip at its
    lower end: a sprung lip on the bare face with the detent bump, and facing it across slot_gap a wall on the parts
    face standing at the bump's y and z (the reaction), so with the board in the bump bends the lip detent_h and
    `detent_specs`' forces apply (strain <= 0.02 with a thick board; the hold well over the board's weight)."""
    import snapfit
    c = HB._grip("board_x0", "board_z0")
    for n in ("Board grip pedestal", "Board grip wall", "Board grip lip", "Board grip detent"):
        assert CMDS[n]["operation"] == "join" and CMDS[n]["targets"] == ["base"], n
    lip, det = _sketch_pts("Board grip lip outline"), _sketch_pts("Board grip detent outline")
    wall = _box("Board grip wall")
    # the bump: its apex, its y span (the detent's extrusion from grip_y0 by grip_w) and its z span
    xmax = max(x for x, _ in det)
    zb = [z for x, z in det if abs(x - xmax) < 1e-9][0]
    hb = V("detent_h + slot_gap - board_t")
    by0, by1 = V("grip_y0"), V("grip_y0 + grip_w")
    assert V(CMDS["Board grip detent"]["distance"]) == pytest.approx(by1 - by0)
    assert max(x for x, _ in lip) == pytest.approx(V("board_x0 - clr_align"))          # the lip on the bare face
    # the reaction: the wall's face on the parts face side, clr_align off it, over the bump's whole y and z
    assert wall[0] == pytest.approx(V("board_x0 + board_t + clr_align"))
    assert wall[1] <= by0 + 1e-9 and by1 <= wall[4] + 1e-9
    assert wall[2] <= V("wall") and wall[5] >= zb + hb - 1e-9 and wall[2] <= zb - hb
    # with the board against the wall the bump bites detent_h into its bare face: the lip bends that much
    assert xmax - (wall[0] - V("board_t")) == pytest.approx(V("detent_h")) and V("detent_h") >= 0.2
    # the lip rooted at the board's seat, the bump detent_arm up, inside the board's length
    assert V(c["z_bump"]) == pytest.approx(zb) and zb - V("board_z0") == pytest.approx(V("detent_arm"))
    assert _box("Board grip pedestal")[5] == pytest.approx(V("board_z0"))
    # the wall is rigid next to the lip: (t_wall / t_lip)^3 (L_lip / L_wall)^3 >= 10
    stiff = (V("grip_wall_t") / V("slot_t")) ** 3 * (V("detent_arm") / (wall[5] - V("board_z0"))) ** 3
    assert stiff >= 10.0
    sp = HB.detent_specs(V, "grip_w")
    assert sp["strain_max"] <= snapfit.STRAIN_MAX
    board_n = 0.15                                                           # the main board with its parts, about 15 g
    assert sp["hold_min_n"] >= 3 * board_n
    # the bump bears on the bare face clear of the mounting holes
    m = B.MAIN["mounting_holes"]
    for hx, hy in m["centers"]:
        hz, hyy = V("board_z1") - hx, V("board_y1") - hy
        assert abs(zb - hz) >= m["clear_diameter"] / 2 + hb or not (hyy - 2.2 < by1 and by0 < hyy + 2.2), (hx, hy)


def test_board_grip_wall_is_not_swept():
    """The grip's wall stands on the parts face: no part whose courtyard (layout.yaml, `hood_base.board_courtyards`)
    lies within clr_align of the wall's y span reaches down to the wall's top as the board comes in from above (each
    stops above it); and the strip is the only one at the lower end: the module's courtyard on one side, R11's on the
    other, clr_align off each."""
    wall = _box("Board grip wall")
    ca = V("clr_align")
    seen = []
    for ref, (y0, y1, z_low) in _courtyards_world().items():
        if y1 > wall[1] - ca + 1e-9 and y0 < wall[4] + ca - 1e-9:
            assert z_low > wall[5], (ref, y0, y1, z_low, wall)
            seen.append(ref)
    cy = _courtyards_world()
    assert wall[4] == pytest.approx(cy["U3"][0] - ca) and wall[1] == pytest.approx(cy["R11"][1] + ca)
    assert cy["U3"][2] < wall[5] and cy["R11"][2] < wall[5]                   # both reach lower than the wall's top


def test_board_guide_on_the_back_wall():
    """The back-wall guide (Task 4 fix 1: no detent there, no parts-face wall can stand there): the bare-face lip clr_align
    off the board, tied to its stop over its height by the web (no slit: not a spring), from the board's seat to its
    top end, the stop clr_align behind the rear edge and under the board's thickness."""
    c = HB._channel("board_x0", "board_y1", "board_z0", "ch_z1", False)
    assert V(c["x_lip1"]) == pytest.approx(V("board_x0 - clr_align"))
    assert V(c["y_stop"]) == pytest.approx(V("board_y1 + clr_align"))
    assert V(c["x_stop1"]) <= V("board_x1 - clr_align") + 1e-9
    for n in ("Board guide channel", "Board guide lip", "Board guide web", "Board guide pedestal"):
        assert CMDS[n]["operation"] == "join" and CMDS[n]["targets"] == ["base"], n
    assert not [n for n in CMDS if n.startswith("Board channel") or n == "Board guide detent"]
    web = _box("Board guide web")
    assert web[1] <= V(c["y_lip1"]) + 1e-9 and web[4] >= V(c["y_stop"]) and web[5] == pytest.approx(V("ch_z1"))
    assert V(CMDS["Board guide lip"]["distance"]) == pytest.approx(V("ch_z1 - board_z0"))
    assert V("ch_z1") == pytest.approx(V("board_z1"))


def test_board_keeps_off_the_antenna_sweep():
    """Controller ruling (Task 4): the ESP32 module's antenna overhangs the board's rear edge (6 mm, its parts face,
    z 6.95 to 24.95) and comes down from above with the board: nothing of the base comes within clr_align of its way
    in (its section from its lowest point to over the case). The well block's column is cut after every join that
    reaches it, and the channels stand x <= board_x1 - clr_align."""
    ant = SL.part_boxes(LAY)["antenna"]
    assert (V("ant_x0"), V("ant_y1"), V("ant_z0"), V("ant_x1")) == pytest.approx((ant[0], ant[4], ant[2], ant[3]), abs=1e-4)
    ca = V("clr_align")
    sweep = (ant[0] - ca, V("board_y1"), ant[2] - ca, ant[3] + ca, ant[4] + ca, V("case_h") + 5)
    col = _box("Antenna column")
    assert col[0] <= sweep[0] + 1e-9 and sweep[3] <= col[3] + 1e-9 and col[1] <= sweep[1] and sweep[4] <= col[4] + 1e-9
    assert col[2] <= sweep[2] + 1e-9 and col[5] >= V("blk_z1")
    names = [c["params"]["name"] for c in S.commands if isinstance(c.get("params"), dict) and "name" in c["params"]
             and c["command"] != "parameters.add"]
    i_col = names.index("Antenna column")
    for i, n in enumerate(names):
        c = CMDS[n]
        if c.get("operation") == "join" and c.get("targets") == ["base"] and "corner" in c and SL.overlaps(_box(n), sweep):
            assert i < i_col, n
    for n in ("Board guide channel outline", "Board guide lip outline"):
        assert max(p[0] for p in _sketch_pts(n)) <= V("board_x1 - clr_align") + 1e-9, n


def test_front_rib_locates_the_top_corner():
    """Spec 'Holding the parts': the hood only locates the board's top front corner: a slot slot_gap wide over the
    board's thickness, its front end clr_align in front of the board's front edge and its roof clr_align over the
    board's top end; prongs down both faces. Task 4 fix 1: its face stands clr_holes behind the front wall across the
    intake band (the holes there stay open), a bridge (<= 10) between a foot under the band and a head over it, both
    grown from the front wall and clear of the band's holes. Final review: the bridge may sag toward the wall, so its
    face stands a sag allowance (at least SHROUD_SAG_MIN, the shroud's rule) further back; the board's front stop is
    a block grown from the wall over the slot's width (not the bridge's first layers), the holes it faces blind."""
    rib, slot = _box("Board front locator"), _box("Board front locator slot")
    foot, head = _box("Board front locator foot"), _box("Board front locator head")
    assert CMDS["Board front locator"]["targets"] == ["shell"] and CMDS["Board front locator slot"]["targets"] == ["shell"]
    assert V("loc_sag") >= SHROUD_SAG_MIN
    assert rib[1] == pytest.approx(V("wall + clr_holes + loc_sag"))
    stop = _box("Board front locator stop")
    assert CMDS["Board front locator stop"]["targets"] == ["shell"] and CMDS["Board front locator stop"]["operation"] == "join"
    assert stop[1] <= V("wall") and stop[4] == pytest.approx(slot[1])             # from the wall to the slot's front
    assert stop[4] - V("wall") >= LOC_STOP_MIN
    assert (stop[0], stop[3]) == pytest.approx((slot[0], slot[3]))                 # over the slot's width only
    assert stop[2] <= V("board_z1 - prong_d") and stop[5] == pytest.approx(slot[5])   # the board's whole front edge in it
    faced = [c for x, z, c in _holes()[("intake", "front")] if _meets(stop, x, z)]
    assert faced and all(_blind(c) for c in faced)
    assert foot[1] <= V("wall") and head[1] <= V("wall") and foot[4] > rib[1] and head[4] > rib[1]
    assert foot[0] == rib[0] and foot[3] == rib[3] and head[0] == rib[0] and head[3] == rib[3]
    assert foot[5] >= rib[2] and head[2] <= rib[5]
    r = V("hole_d") / 2
    for x, z, _ in _holes()[("intake", "front")]:
        assert not _meets(foot, x, z) and not _meets(head, x, z), (x, z)
    assert V(M.PRINT_BRIDGES["Board front locator"]) == pytest.approx(head[2] - foot[5]) and head[2] - foot[5] <= 10.0
    assert slot[3] - slot[0] == pytest.approx(V("slot_gap"))
    assert slot[0] == pytest.approx(V("board_x0 - clr_align"))
    assert slot[1] == pytest.approx(V("board_y0 - clr_align"))              # the front edge's stop
    assert slot[5] == pytest.approx(V("board_z1 + clr_align"))              # the top end's stop
    assert rib[2] < V("board_z1") and rib[0] < slot[0] and slot[3] < rib[3]
    assert rib[4] <= SL.keepouts(LAY)["plug_j2"][1] - V("clr_align") + 1e-9     # off J2's plug room (the bay)


LOC_STOP_MIN = 1.0             # final review: the locator's front stop was 0.45 (the bridge's first layers); at least this
BOW_IPC = 0.0075               # IPC-6012 class 2, surface-mount boards: bow and twist at most 0.75 % of the length


def test_front_locator_prongs_have_lead_ins():
    """Final review: the hood closes blind over the board's top end, which nothing holds on its parts side with the
    hood off, and a board may bow (BOW_IPC of its length). Each prong's tip carries a 45 deg lead-in on its edge
    toward the board (prong_lead, along y: a vertical face in the hood's face-down print), so a top end off its place
    by up to clr_align + prong_lead is cammed into the slot."""
    leads = {n: c for n, c in _chamfers().items() if n.startswith("Board front locator lead")}
    assert set(leads) == {"Board front locator lead bare", "Board front locator lead parts"}
    slot = _box("Board front locator slot")
    tips = {"bare": (V("board_x0 - clr_align"), V("board_z1 - prong_d")), "parts": (V("slot_tx0"), V("board_z1 - prong_fd"))}
    for side, (x, z) in tips.items():
        c = leads[f"Board front locator lead {side}"]
        assert c["distance"] == "prong_lead" and c["body"] == "shell"
        ex, ey, ez = c["edges"][0]
        assert (ex, ez) == pytest.approx((x, z)) and slot[1] < ey < V("top_fy1")
    assert V("prong_lead") <= V("prong_fd") / 2 and V("prong_lead") < V("slot_tx0 + slot_t") - V("slot_tx0")
    assert V("board_bow") == pytest.approx(BOW_IPC * V("board_w"))
    assert V("clr_align + prong_lead") >= V("board_bow")
    names = [c["params"].get("name") if isinstance(c.get("params"), dict) else None for c in S.commands]
    assert names.index("Board front locator parts") < names.index("Board front locator lead bare")       # after the cuts


def test_rear_locator_takes_the_top_rear_corner():
    """Revision 2 goal 2: the board's top end is located at both corners. At the rear the base's back-wall guide holds
    its bare face up to its top end (ch_z1); the hood's rear locator (hung from its roof) takes its parts face: an arm
    whose face stands clr_align off the parts face, rl_contact forward of the rear edge and on past it, from rl_d down
    the board to clr_align under its top end (under the bay), with a prong_lead 45 deg lead-in on its tip's edge
    toward the board (a top end up to clr_align + prong_lead off is cammed in, the board's bow at most)."""
    assert V("ch_z1") == pytest.approx(V("board_z1"))                          # the bare face: the guide, to the top
    plane, z0, z1, arm = _extrusion("Board rear locator arm")
    assert plane == "XY" and CMDS["Board rear locator arm"]["targets"] == ["shell"]
    assert z0 == pytest.approx(V("board_z1 - rl_d")) and z1 == pytest.approx(V("board_z1 - clr_align"))
    face = [p for p in arm if abs(p[0] - V("board_x1 + clr_align")) < 1e-6]
    assert len(face) == 2 and min(p[0] for p in arm) == pytest.approx(V("board_x1 + clr_align"))
    assert min(p[1] for p in face) == pytest.approx(V("board_y1 - rl_contact"))
    assert max(p[1] for p in face) == pytest.approx(V("board_y1 + rl_back")) and V("rl_contact") >= 1.0
    lead = _chamfers()["Board rear locator lead"]
    assert lead["distance"] == "prong_lead" and lead["body"] == "shell"
    ex, ey, ez = lead["edges"][0]
    assert (ex, ez) == pytest.approx((V("board_x1 + clr_align"), z0)) and V("board_y1 - rl_contact") < ey < V("board_y1 + rl_back")
    assert V("clr_align + prong_lead") >= V("board_bow")
    plane, x0, x1, fin = _extrusion("Board rear locator fin")
    assert plane == "YZ" and CMDS["Board rear locator fin"]["targets"] == ["shell"]
    assert max(p[1] for p in fin) >= V("H - wall")                              # hung from the roof
    assert x0 == pytest.approx(V("rl_fx0")) and x1 - x0 == pytest.approx(V("rl_t"))
    assert min(p[1] for p in fin) == pytest.approx(z0)                         # as deep as the arm
    assert max(p[0] for p in arm) == pytest.approx(x0 + 0.1)                   # the arm runs into the fin


def test_rear_locator_keeps_off_the_plugs_bay_and_cables():
    """Revision 2 goal 2: the rear locator stands clear (clr_align) of J2's and J4's plug rooms, the slack bay and
    every cable run and plug room (the check's keep-outs), and of the base (the back-wall guide and the well block
    under it); the hood's way down is the check's sweep."""
    cA = V("clr_align")
    _, z0, z1, arm = _extrusion("Board rear locator arm")
    _, x0, x1, fin = _extrusion("Board rear locator fin")
    base = [_box(n) for n, c in CMDS.items() if c.get("operation") == "join" and c.get("targets") == ["base"] and "corner" in c]
    for name, k in [*_ko_boxes().items(), *(("base", b) for b in base)]:
        if k[2] - cA < z1 and z0 < k[5] + cA:
            assert not _poly_meets_rect(arm, (k[0], k[1], k[3], k[4]), cA), ("arm", name)
        if k[0] - cA < x1 and x0 < k[3] + cA:
            assert not _poly_meets_rect(fin, (k[1], k[2], k[4], k[5]), cA), ("fin", name)
    assert V("rl_fx0") == pytest.approx(SL.keepouts(LAY)["plug_j2"][3] + cA) and V("rl_fx0") >= V("bay_x1") + cA
    assert z1 <= V("bay_z0") - cA + 1e-9


def test_rear_locator_prints_without_support():
    """Revision 2 goal 2: in the hood's face-down print (+y up) the fin hangs from the roof with its front 45 deg (no
    point of it further forward than the roof's line at 45 deg), and the arm grows out of the fin with its front 45
    deg in plan, each layer of it over the fin's full depth or the layer below."""
    _, z0, z1, arm = _extrusion("Board rear locator arm")
    _, x0, x1, fin = _extrusion("Board rear locator fin")
    roof = V("H - wall")
    ya = min(p[0] for p in fin if p[1] >= roof - 1e-6)
    for y, z in fin:
        if z < roof - 1e-6:
            assert y - ya >= roof - z - 1e-6, (y, z)
    yb = min(p[0] for p in fin if abs(p[1] - z0) < 1e-6)                        # the fin's full depth from here
    root = x0 + 0.1
    for x, y in arm:
        assert y - yb >= root - x - 1e-6, (x, y)                                 # 45 deg in plan from the fin
    assert z0 >= min(p[1] for p in fin) - 1e-9 and z1 <= roof


CRIB_H = 12.0                  # revision 2 goal 3: the SEN66 cradle's end and connector-side ribs, about this high


def test_sen66_cradle_is_tall_but_low_under_the_outlet():
    """Revision 2 goal 3: the cradle's ribs on the module's front and rear ends and its connector side stand about
    CRIB_H over its bottom (5 before); the port side's stay low, clear of the outlet port's disc; the module drops in
    from above (no rib inside its footprint at its deepest), clear of the GH plug's room and cable."""
    assert V("crib_h") == pytest.approx(CRIB_H)
    tall = [n for n in CMDS if n.startswith(("Cradle conn", "Cradle end"))]
    low = [n for n in CMDS if n.startswith("Cradle port")]
    assert len(tall) == 6 and len(low) == 2
    for n in tall:
        assert _box(n)[5] == pytest.approx(V("sen_z0 + crib_h")), n
    cy, cz, r = V("sen_out_y"), V("sen_out_z"), V("sen_out_d") / 2
    for n in low:
        b = _box(n)
        assert b[5] == pytest.approx(V("sen_z0 + crib_ph"))
        assert math.hypot(max(b[1] - cy, 0, cy - b[4]), max(b[2] - cz, 0, cz - b[5])) >= r + V("clr_align"), n
    body = (V("sen_x0"), V("sen_y0"), V("sen_z0"), V("sen_x1 + sen_d_tol"), V("sen_y1"), V("H"))
    ko = _ko_boxes()
    for n in tall + low:
        b = _box(n)
        assert not SL.overlaps(b, body), n
        for k in ("ko_plug_sen66", *(k for k in ko if k.startswith("ko_gh_"))):
            assert not SL.overlaps(b, ko[k]), (n, k)


RIM_FACET = (0.4, 0.6)         # revision 2 goal 4: the 45 deg facet at the plate, its height
INNER_FACET_MIN = 0.08         # mm: the facet's length left inside the shell's wall offset (0.03 built, too near 0)


def test_front_rim_reads_round():
    """Revision 2 goal 4: the front rim reads as a round. The rounds from the side walls and the top turn through 45
    deg into a facet only plate_bevel high at the plate (RIM_FACET; 1.0 before): B's own value, hood_base's default
    left as it is (model A and the joint test unchanged); the base's foot bevel stays bed_chamfer. The front's
    features stay on the flat inside the chamfers."""
    assert RIM_FACET[0] <= V("plate_bevel") <= RIM_FACET[1]
    assert "revision 2" in S.params["plate_bevel"].comment
    # the shell's wall offset shortens the facet by wall tan(22.5 deg) inside (its plate edge moves, its round's edge
    # doesn't): the facet must outlast it, by INNER_FACET_MIN (0.5 failed: "a wall of 1.8 mm does not fit")
    assert V("plate_bevel") * math.sqrt(2) - V("wall") * math.tan(math.radians(22.5)) >= INNER_FACET_MIN
    import hood_base
    from sclib import Script
    t = Script("t")
    SS.form_params(t)
    hood_base.hood_params(t)
    assert t.v("plate_bevel") == 1.0                                            # hood_base's own default unchanged
    k = 1 - math.sqrt(2) / 2
    cs, ct = V("plate_bevel + r_plan * (1 - sqrt(2) / 2)"), V("plate_bevel + r_top * (1 - sqrt(2) / 2)")
    assert V(CMDS["Hood plate bevel"]["distance"]) == pytest.approx(cs) and cs == pytest.approx(V("plate_bevel") + V("r_plan") * k)
    assert V(CMDS["Hood plate bevel top"]["distance"]) == pytest.approx(ct)
    assert CMDS["Hood front plan fillet"]["radius"] == "r_plan" and CMDS["Hood front top fillet"]["radius"] == "r_top"
    assert V("min(plate_bevel, bed_chamfer)") == pytest.approx(V("bed_chamfer"))
    w, h = V("W"), V("H")
    feats = list(M.face_features(S)["front"])
    r = V("hole_d") / 2
    feats += [(x - r, x + r, z - r, z + r) for x, z, _ in _holes()[("intake", "front")]]
    for u0, u1, z0, z1 in feats:
        assert cs <= u0 and u1 <= w - cs and z1 <= h - ct, (u0, u1, z0, z1)


CLEARANCE_PARTS = ("board", "board_parts", "antenna", "sen66", "tongue")    # the rigid parts, the tongue included


def test_clearance_beside_holes():
    """Spec 'Holding the parts' (Task 4 fix 1: the tongue included): wherever a board edge, a part, the antenna or the
    tongue faces an open band hole, the gap to the wall's inner face is at least clr_holes (clr_remove + 0.5 for the
    holes' printed roughness). So does everything the hood grows behind the front wall."""
    parts = SL.part_boxes(LAY)
    inner = {"front": V("wall"), "rear": V("case_d - wall"), "left": V("wall"), "right": V("case_w - wall")}
    hood = [_box(n) for n, c in CMDS.items() if c.get("operation") == "join" and c.get("targets") == ["shell"] and "corner" in c]
    n = 0
    for (kind, face), hs in _open_holes().items():
        for u, z, _ in hs:
            boxes = [(name, parts[name]) for name in CLEARANCE_PARTS] + ([("hood", b) for b in hood] if face == "front" else [])
            for name, b in boxes:
                lo, hi = (b[0], b[3]) if face in ("front", "rear") else (b[1], b[4])
                pb = (lo, 0, b[2], hi, 0, b[5])
                if not _meets(pb, u, z):
                    continue                                                 # does not face the hole
                gap = {"front": b[1] - inner["front"], "rear": inner["rear"] - b[4],
                       "left": b[0] - inner["left"], "right": inner["right"] - b[3]}[face]
                if name == "hood":
                    if b[4] <= inner["front"] + 1e-9:
                        continue                                             # a box in the wall's own thickness
                    gap = max(gap, 0.0)                                      # grown from the wall: it stands at 0
                assert gap >= V("clr_holes") - 1e-9, (kind, face, name, u, z, gap)
                n += 1
    assert n > 0


def test_blind_holes_where_parts_face_the_band():
    """Controller ruling (Task 4 fix 1): the front holes a part or a hood feature faces within clr_holes of the wall's
    inner face (the tongue at 0.2, its grooves' rails grown from the wall) are cut blind from the outside, a
    blind_skin (>= 0.6) skin on the inner face; every other hole opens; the open ones still meet 155 mm2. Each skin
    is a hole_d bridge in the hood's face-down print (PRINT_BRIDGES)."""
    facing = _facing()
    blind = []
    for x, z, c in _holes()[("intake", "front")]:
        faced = any(_meets(b, x, z) for b in facing)
        assert _blind(c) == faced, (x, z)
        if faced:
            blind.append(c["name"])
            assert M.PRINT_BRIDGES[c["name"]] == "hole_d"
    assert blind and V("blind_skin") >= 0.6
    assert SS.field_area(int(V("in_holes")), V("hole_d")) >= 155.0
    tongue = SL.part_boxes(LAY)["tongue"]
    assert tongue[1] - V("wall") < V("clr_holes")                           # why the tongue's holes are blind


def test_sen66_cradle_takes_the_deep_module():
    """The port face is the datum: the connector-side ribs stand clr_align beyond a 21.8 deep module."""
    assert V("sen_x1") - V("sen_x0") == pytest.approx(V("sen_d"))
    assert V("crib_cx0") == pytest.approx(V("sen_x0 + sen_d + sen_d_tol + clr_align"))
    for n in CMDS:
        if n.startswith("Cradle conn"):
            assert _box(n)[0] >= V("crib_cx0") - 1e-9
    assert _box("Cradle rail port")[5] == pytest.approx(V("sen_z0"))


def _hull(pts):
    """The convex hull of 2-D points (monotone chain), counter-clockwise."""
    pts = sorted(set((round(a, 9), round(b, 9)) for a, b in pts))
    if len(pts) < 3:
        return pts

    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                     - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out
    lo, hi = half(pts), half(reversed(pts))
    return lo[:-1] + hi[:-1]


def _poly_meets_rect(poly, rect, gap=0.0):
    """A convex polygon and the rectangle (u0, v0, u1, v1) grown by gap overlap (separating axes)."""
    u0, v0, u1, v1 = rect[0] - gap, rect[1] - gap, rect[2] + gap, rect[3] + gap
    r = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for shape in (poly, r):
        for i in range(len(shape)):
            (ax, ay), (bx, by) = shape[i], shape[(i + 1) % len(shape)]
            nx, ny = by - ay, ax - bx
            pa, pb = [nx * x + ny * y for x, y in poly], [nx * x + ny * y for x, y in r]
            if max(pa) <= min(pb) + 1e-9 or max(pb) <= min(pa) + 1e-9:
                return False
    return True


def _extrusion(name):
    """A sketch's extrusion: (plane, its offset, the far end along the plane's normal, hull of its points). XZ sketches
    (SS._XZ, normal -y) extruded "negative" run +y from y = -offset; YZ ones +x from x = offset; XY ones +z."""
    ex = CMDS[name]
    sk = CMDS[ex["sketch"]]
    off, dist = V(sk["offset"]), V(ex["distance"])
    plane = sk["plane"] if isinstance(sk["plane"], str) else "XZ"
    a = -off if plane == "XZ" else off
    return plane, a, a + dist, _hull(_sketch_pts(ex["sketch"]))


def _ko_boxes():
    out = {}
    for c in M.keepouts(S):
        q = c["params"]
        x, y, z = (V(e) for e in q["corner"])
        out[q["body_name"]] = (x, y, z, x + V(q["length"]), y + V(q["width"]), z + V(q["height"]))
    return out


def _hold_solids():
    """The tongue holding's material, as boxes (numbers) after its cuts: each rail's back wall, ceiling and (left)
    ledge, the front ledge, the two stops and the rib's extent."""
    gl, rl = _box("Tongue groove left"), _box("Tongue rail left")
    gr, rr = _box("Tongue groove right"), _box("Tongue rail right")
    out = {"left back wall": (rl[0], rl[1], rl[2], gl[0], rl[4], rl[5]),
           "left ledge": (gl[0], rl[1], rl[2], rl[3], rl[4], gl[2]),
           "left ceiling": (gl[0], rl[1], gl[5], rl[3], rl[4], rl[5]),
           "right ceiling": (rr[0], rr[1], gr[5], gr[3], rr[4], rr[5]),
           "right wall": (gr[3], rr[1], rr[2], rr[3], rr[4], rr[5]),
           "front ledge": _box("Tongue ledge front")}
    assert gr[0] < rr[0] and gr[2] < rr[2]                           # the right groove leaves no ledge under the tongue
    plane, a, b, pts = _extrusion("Tongue rib right")
    xs, zs = [p[0] for p in pts], [p[1] for p in pts]
    out["right rib"] = (min(xs), a, min(zs), max(xs), b, max(zs))
    for side in SIDES:
        out[f"{side} stop"] = _box(f"Tongue stop {side}")
    return out


SIDES = ("left", "right")
TONGUE_THIN = 0.1              # fix round 1: a tongue this far under nominal in the rib's squeeze direction ...
BITE_MIN = 0.1                 # ... still has this much real bite (so the default interference is 0.20-0.23)
RIB_I_TUNE = (0.17, 0.23)      # the tg_rib_i the README lets the owner set after the holder print: each passes
RIB_I = (TONGUE_THIN + BITE_MIN, RIB_I_TUNE[1])   # the default tg_rib_i: a real bite when thin, and in the range
RIB_LAND_MIN = 0.4             # the rib's flat land (a 0.42 perimeter rounds a 90 deg point back about 0.09)
HOLD_MIN_N = 2.0               # review: held at least 2 N at worst (soft print, relaxed, thin tongue)
PUSH_MAX_N = 25.0              # review: a hand push for a board this size, at most about 25 N with a hard print


def test_tongue_slides_into_rigid_grooves_from_the_back():
    """Revision 2 goal 1: no flexing part. Each end of the tongue slides into a groove in a rail grown from the front
    wall, entering from the hood's open back (+y to -y); two stops on the front wall in the grooves take its front
    edge clr_remove off the wall (fix round 1: where the layout, the hold model and the check have it).
    Left: back wall, ledge under, ceiling over, each clr_align off it. Right: back wall and ceiling only (no ledge: the
    VEML7700 at the front edge sweeps the whole right end as the tongue slides in). Both grooves open at the rear
    (the old closed end, the clip fin, its hook and the top fin are gone), with 45 deg lead-ins round the mouths."""
    cA, cR = V("clr_align"), V("clr_remove")
    tg = SL.part_boxes(LAY)["tongue"]
    x0, y0, x1, y1, top, pcb0 = V("tongue_x0"), V("tongue_y0"), V("tongue_x1"), V("tongue_y1"), V("tongue_top"), V("tongue_pcb0")
    assert (x0, y0, x1, y1, top) == pytest.approx((tg[0], tg[1], tg[3], tg[4], tg[5]))
    assert M.TONGUE_HOLD == ("Tongue rail left", "Tongue rail right", "Tongue ledge front", "Tongue stop left", "Tongue stop right",
                             "Tongue rib right")
    gone = ("Tongue clip fin", "Tongue clip hook", "Tongue clip hook front", "Tongue clip hook lead", "Tongue top fin",
            "Tongue groove mouth")
    assert not [n for n in CMDS if n in gone or n.startswith(("Tongue post", "Tongue stub"))]
    assert "Tongue groove left" not in M.PRINT_BRIDGES
    for n in M.TONGUE_HOLD:
        assert CMDS[n]["targets"] == ["shell"] and CMDS[n]["operation"] == "join", n
    for n in ("Tongue rail left", "Tongue rail right", "Tongue ledge front", "Tongue stop left", "Tongue stop right"):
        assert _box(n)[1] <= V("wall") - 0.3 + 1e-9, n                          # grown from the front wall
    gl, gr = _box("Tongue groove left"), _box("Tongue groove right")
    for g in (gl, gr):
        assert CMDS["Tongue groove left"]["operation"] == "cut" and CMDS["Tongue groove right"]["operation"] == "cut"
        assert g[1] == pytest.approx(V("wall")) and g[5] == pytest.approx(top + cA)      # from the wall; +z
    assert (gl[0], gl[2]) == pytest.approx((x0 - cA, pcb0 - cA))                         # -x; -z the ledge
    assert gr[3] == pytest.approx(x1 + cA) and gr[2] < pcb0 - cA                          # +x; no ledge
    rl, rr = _box("Tongue rail left"), _box("Tongue rail right")
    assert rl[3] == pytest.approx(x0 + V("tg_ledge")) and rl[2] == pytest.approx(pcb0 - cA - V("tg_ledge_t"))
    assert rr[2] == pytest.approx(pcb0 - cA) and rr[0] == pytest.approx(x1 - V("tg_rceil"))
    # open at the rear: each groove runs out past its rail's rear end, which is past the tongue's rear edge
    for g, r in ((gl, rl), (gr, rr)):
        assert r[4] == pytest.approx(V("tg_y1")) and r[4] > y1 and g[4] > r[4]
    # the -y stop: two pads on the front wall, their faces clr_remove off it, where the tongue rests in the layout;
    # the left one across the left end's face, the right one above the VEML7700 (it sweeps the right end below the PCB)
    sl, sr = _box("Tongue stop left"), _box("Tongue stop right")
    assert y0 - V("wall") == pytest.approx(cR)
    for st in (sl, sr):
        assert st[4] == pytest.approx(y0)
    assert sl[0] <= x0 and sl[3] >= x0 + V("tg_ledge") / 2 and sl[2] <= pcb0 and sl[5] >= top
    assert sr[3] >= x1 and sr[0] <= x1 - 1.0 and sr[2] >= pcb0 + cA - 1e-9 and sr[5] >= top
    leads = {n: c for n, c in _chamfers().items() if n.startswith("Tongue entry")}
    assert set(leads) == {"Tongue entry left", "Tongue entry right"}
    for n, c in leads.items():
        assert c["distance"] == "tg_lead" and c["body"] == "shell"
        assert all(e[1] == pytest.approx(V("tg_y1")) for e in c["edges"])
    assert len(leads["Tongue entry left"]["edges"]) == 3 and len(leads["Tongue entry right"]["edges"]) == 2
    assert M.RIDES_WITH_SHELL == ("ref_tongue",) and M.rider_box(S, "ref_tongue") == pytest.approx(tg)


def test_tongue_ledges_only_where_no_part_sweeps():
    """Revision 2 goal 1: the lower ledges run only along strips no part of the tongue sweeps as it slides in from
    the back: the left end's strip short of the HDC3022 island's slot (X 1.5), and a strip along the front edge in
    front of every part (the slot's front arm at Y 1.5) as far as the VEML7700. Every part (its courtyard, swept along
    +y from where it rests), the PCB (but at the rib) and the Qwiic plug room (the plug goes in first) keep clr off
    every holding solid; so do the Qwiic's cable run and the plug room at rest."""
    cA = V("clr_align")
    solids = _hold_solids()
    parts = M.tongue_parts(S)
    assert set(parts) == {"U1", "U2", "C1", "C2", "J1"}
    for ref, p in parts.items():
        assert p[5] <= V("tongue_pcb0") + 1e-9 and p[2] >= V("tongue_pcb0 - 3.0") - 1e-9, ref   # parts down
        swept = (p[0], p[1], p[2], p[3], p[4] + 60, p[5])
        for n, b in solids.items():
            assert not SL.overlaps(swept, b), (ref, n)
    pcb = (V("tongue_x0"), V("tongue_y0"), V("tongue_pcb0"), V("tongue_x1"), V("tongue_y1") + 60, V("tongue_top"))
    for n, b in solids.items():
        if not n.endswith(" rib"):
            assert not SL.overlaps(pcb, b), n
    ko = _ko_boxes()
    plug = ko["ko_plug_tongue"]
    for n, b in solids.items():
        assert not SL.overlaps((plug[0], plug[1], plug[2], plug[3], plug[4] + 60, plug[5]), b), n
        for k in (k for k in ko if k.startswith("ko_qwiic_")):
            assert not SL.overlaps(ko[k], b), (k, n)
    # the strips' sources: interface.yaml's slot and the VEML7700's body
    slot = B.TONGUE["hdc3022"]["slot"]
    assert V("tg_ledge") < min(p[0] for p in slot) and V("tg_front_y1") <= V("tongue_y0") + min(p[1] for p in slot) - cA + 1e-9
    assert V("tg_front_x1") <= V("tongue_x0") + B.TONGUE["veml7700"]["body"][0][0] - cA
    # the left ledge carries the left end over its whole depth, the front ledge its front edge
    ledge, front = solids["left ledge"], solids["front ledge"]
    assert ledge[1] <= V("tongue_y0") and ledge[4] >= V("tongue_y1") and front[3] - V("tongue_x0") >= 0.6 * V("tongue_w")


def test_tongue_crush_rib_squeezes_in_the_layer_plane():
    """Revision 2 goal 1, fix round 1: one crush rib, in the right groove by the front wall, pressing the tongue's right
    end face toward the left groove's back wall (x, in the hood's print layers). One, not two: under the hold model
    (test_tongue_hold_specs) two ribs at a bite that survives a thin tongue need more than a hand push. Its section is
    a trapezoid, solid to its base (nothing bends along y): a flat land tg_rib_w >= RIB_LAND_MIN wide (a 0.42 mm
    perimeter rounds a 90 deg point back about (sqrt 2 - 1) 0.21 = 0.09, which ate revision 2's 0.10 bite; a land
    prints true and its 135 deg corners round about 0.02), 45 deg flanks. The land stands tg_rib_i into the seated
    tongue (its left end on the back wall) and is centred on the groove's height, so it meets the end face with the
    tongue on its ledge or against its ceiling. tg_rib_l long from the tongue's front edge (on its stops), then a ramp
    of rise tg_rib_rise back to the wall (at most 45 deg: it faces up in the print). The default tg_rib_i leaves
    BITE_MIN of real bite in a tongue TONGUE_THIN under nominal."""
    cA, i, w, h = V("clr_align"), V("tg_rib_i"), V("tg_rib_w"), V("tg_rib_h")
    assert RIB_I[0] <= i <= RIB_I[1] and i - TONGUE_THIN >= BITE_MIN - 1e-9 and M.TONGUE_THIN == TONGUE_THIN
    assert w >= RIB_LAND_MIN and h == pytest.approx(2 * cA + i)
    assert not [n for n in CMDS if n.startswith("Tongue rib left")]
    plane, a, b, pts = _extrusion("Tongue rib right")
    assert plane == "XZ" and a <= V("wall") - 0.3 + 1e-9 and b == pytest.approx(V("tg_rib_y2"))
    assert CMDS["Tongue rib right"]["direction"] == "negative" and CMDS["Tongue rib right"]["targets"] == ["shell"]
    sec = _sketch_pts("Tongue rib right section")
    assert len(set(sec)) == 4
    xmin = min(p[0] for p in sec)
    land = sorted(p for p in sec if p[0] == pytest.approx(xmin))
    base = sorted(p for p in sec if p[0] != pytest.approx(xmin))
    assert len(land) == 2 and len(base) == 2
    seated_x1 = V("tongue_x0 - clr_align + tongue_w")                                 # its left end on the back wall
    assert xmin == pytest.approx(seated_x1 - i)
    assert land[1][1] - land[0][1] == pytest.approx(w)
    mid = V("tongue_pcb0 + tongue_t / 2")                                           # the groove's mid-height
    assert (land[0][1] + land[1][1]) / 2 == pytest.approx(mid)
    for zl, zh in ((V("tongue_pcb0 - clr_align"), V("tongue_top - clr_align")),   # on its ledge ...
                   (V("tongue_pcb0 + clr_align"), V("tongue_top + clr_align"))):  # ... or against its ceiling
        assert zl < land[0][1] and land[1][1] < zh
    for q, r in zip(land, base):                                                    # 45 deg flanks, into the wall
        assert abs(r[0] - q[0]) == pytest.approx(abs(r[1] - q[1])) and r[0] >= V("tongue_x1 + clr_align")
    assert V("tg_rib_y1") == pytest.approx(V("tongue_y0 + tg_rib_l"))
    assert V("tg_rib_y2") == pytest.approx(V("tg_rib_y1 + tg_rib_h / tg_rib_rise"))
    assert V("tg_rib_rise") <= 1.0 + 1e-9
    n = "Tongue rib right ramp"
    assert CMDS[n]["operation"] == "cut" and CMDS[n]["targets"] == ["shell"]
    u = [p[1] for p in _sketch_pts(f"{n} outline")]                                 # y, the XY sketch's second
    assert min(u) == pytest.approx(V("tg_rib_y1")) and max(u) > V("tg_rib_y2")
    # the rib sits by the front wall, so its wall doesn't bend: within the first quarter of the tongue's depth
    assert V("tg_rib_y2") - V("wall") <= V("tongue_dp") / 4


RIB_GIVE_MAX = 0.25             # the rib's wall gives at most this share of the interference


def test_tongue_hold_specs():
    """Revision 2 goal 1, fix round 1 (tongue_hold_specs). The rib is PETG crushed at its compressive yield (RIB_SIGMA:
    soft, nominal, hard print): its force is the yield over the crushed land's contact (the force can't rise past
    that: the land crushes). Checked against hand values for the default rib, then over the tuning range the README
    offers: every tg_rib_i in RIB_I_TUNE holds HOLD_MIN_N at worst and pushes in under PUSH_MAX_N."""
    import hood_base
    from sclib import Script
    sp = M.tongue_hold_specs(V)
    # Hand values for tg_rib_i 0.2, a 0.4 land 0.35 long, a 45 deg ramp (rise 1), mu = tan 17 deg = 0.3057:
    #   the face of a tongue crushing c meets the rib over a strip 0.4 + 2c wide (on the ramp too: the cut-back tooth
    #   is wider there), 0.35 + c long: c 0.2: 0.8 x 0.55 = 0.44 mm2; c 0.1 (a thin tongue): 0.6 x 0.45 = 0.27 mm2.
    #   Nominal 40 MPa: N = 17.6 N; the pull out of the back slides the rib and the wall it presses on: hold 2 mu N =
    #   10.76 N. Worst (30 MPa, half relaxed, thin): 2 mu x 30 x 0.27 / 2 = 2.48 N. The push crushes the land's
    #   section ahead (0.4c + c^2 = 0.12 mm2) and slides both faces: 40 x 0.12 + 10.76 = 15.56 N nominal,
    #   55 x 0.12 + 2 mu x 55 x 0.44 = 21.40 N hard.
    assert (V("tg_rib_i"), V("tg_rib_w"), V("tg_rib_l"), V("tg_rib_rise")) == pytest.approx((0.2, 0.4, 0.35, 1.0))
    assert M.RIB_SIGMA == (30.0, 40.0, 55.0) and M.RIB_RELAX == 0.5
    hand = {"n_rib": 17.6, "hold_n": 10.76, "hold_min_n": 2.48, "push_n": 15.56, "push_max_n": 21.40}
    for k, val in hand.items():
        assert sp[k] == pytest.approx(val, rel=0.005), k
    assert sp["interference"] == pytest.approx(0.2) and sp["bite_thin"] == pytest.approx(0.1)
    assert sp["hold_min_n"] >= HOLD_MIN_N and sp["push_max_n"] <= PUSH_MAX_N
    # the tuning range: each value a fresh B with that tg_rib_i
    lo, hi = RIB_I_TUNE
    for k in range(round((hi - lo) / 0.01) + 1):
        t = Script("t")
        M.params(t)
        hood_base._set(t, "tg_rib_i", round(lo + 0.01 * k, 3), "tuning")
        q = M.tongue_hold_specs(t.v)
        assert q["hold_min_n"] >= HOLD_MIN_N and q["push_max_n"] <= PUSH_MAX_N, (t.v("tg_rib_i"), q)
    # just past the range's top the push gate fails, so RIB_I_TUNE is the range the gates allow, not a narrower one
    t = Script("t")
    M.params(t)
    hood_base._set(t, "tg_rib_i", round(hi + 0.01, 3), "tuning")
    assert M.tongue_hold_specs(t.v)["push_max_n"] > PUSH_MAX_N
    for d in ("+x", "-x", "-y", "+z", "-z"):
        assert sp[d] >= 1.0, (d, sp[d])
    # the rib crushes the tongue, not its own wall: the wall carrying the rib and the face it presses the tongue on
    # give under n_rib by at most RIB_GIVE_MAX of the interference (the rib's wall is a 0.9 mm strip under the right
    # ceiling's block)
    assert 0 < sp["rib_give"] <= RIB_GIVE_MAX * V("tg_rib_i")


def test_readme_states_the_tuning_range():
    """The README's tuning paragraph ("airq-mini-b revision 2") gives the default tg_rib_i and the range that passes the
    tests: both as the model and RIB_I_TUNE have them (fix round 2: tied, so neither moves alone)."""
    from sclib import ENCLOSURE
    text = re.sub(r"\s+", " ", (ENCLOSURE / "README.md").read_text(encoding="utf-8"))
    (default,) = re.findall(r"`tg_rib_i` \((\d\.\d+)\) sets the interference", text)
    (rng,) = re.findall(r"Any value from (\d\.\d+) to (\d\.\d+) passes the tests", text)
    assert float(default) == pytest.approx(V("tg_rib_i"))
    assert tuple(float(v) for v in rng) == pytest.approx(RIB_I_TUNE)
    assert RIB_I_TUNE[0] <= V("tg_rib_i") <= RIB_I_TUNE[1]


def test_tongue_rib_bite_is_read_from_the_rib():
    """The shell meets the tongue only at its crush rib (`rider_bites`): the rib's land in the nominal tongue (it sits
    clr_align off every face in the layout) by d = clr_align + tg_rib_i: the crushed trapezoid's section (w d + d^2)
    over tg_rib_l and its ramp's share (the tooth cut back, so wider, along the ramp). The run reports one box for the
    shell and the tongue's PCB: inside the rib's region and within the bound is the rib; more, or past it, a fault."""
    import shape_study_check as C
    regions, bound = M.rider_bites(S)
    assert len(regions) == 1
    # by hand (d 0.35, w 0.4, L 0.35, rise 1): the land (0.14 + 0.1225) 0.35 = 0.0919; the ramp, the tooth cut back
    # and widened as it goes, (1.1 x 0.1225 / 2 - 0.0429 / 3) = 0.0531: 0.1450 mm3 (SolidCraft measured 0.158 with a
    # 0.4 land, = 0.1450 + 0.2625 x 0.05)
    assert bound == pytest.approx(0.1450, rel=0.005)
    d = V("clr_align + tg_rib_i")
    (r,) = regions
    assert r[0] == pytest.approx(V("tongue_x1") - d) and r[3] == pytest.approx(V("tongue_x1"))
    assert r[1] == pytest.approx(V("tongue_y0"))
    lo = tuple(r[k] + 0.05 for k in range(3))
    hi = tuple(r[k + 3] - 0.05 for k in range(3))
    got = C.classify(M, S, {"interferences": [_hit("shell", "airq-tongue_PCB", bound * 0.8, lo, hi, comp_b="ref_tongue")]})
    assert got["interference"] == [] and len(got["rider_grip"]) == 1
    for bad in (_hit("shell", "airq-tongue_PCB", bound * 1.3, lo, hi, comp_b="ref_tongue"),
                _hit("shell", "airq-tongue_PCB", 0.01, lo, (hi[0], hi[1] + 3, hi[2]), comp_b="ref_tongue")):
        got = C.classify(M, S, {"interferences": [bad]})
        assert len(got["interference"]) == 1 and got["rider_grip"] == []


PATH_CLR = 1.0                 # mm: the tongue's way in keeps this off the frame and every shell feature


def _shell_join_boxes():
    """Every feature joined to the shell, as its box (numbers): solid.box joins and sketch extrusions."""
    out = {}
    for n, c in CMDS.items():
        if c.get("operation") != "join" or c.get("targets") != ["shell"]:
            continue
        if "corner" in c:
            out[n] = _box(n)
        elif "sketch" in c:
            plane, a, b, pts = _extrusion(n)
            u, w = [p[0] for p in pts], [p[1] for p in pts]
            out[n] = {"XZ": (min(u), a, min(w), max(u), b, max(w)), "YZ": (a, min(u), min(w), b, max(u), max(w)),
                      "XY": (min(u), min(w), a, max(u), max(w), b)}[plane]
    return out


def test_tongue_has_a_way_in_from_the_back():
    """Fix round 1 (review, minor 4): the back opening's frame covers the hood's left side at the back face (x below
    its edge), where the tongue's left end lies, so the tongue (with its parts and the Qwiic plug in J1) goes in
    shifted right, forward until its front edge is just behind the grooves' mouths, left into line, then home. With
    PATH_CLR all round: through the opening (its sides and top), in the lane forward and in the move left (behind the
    frame's 45 deg inside slope, which ends frame_t + run in from the back) no shell feature is in its way."""
    import hood_base as HB
    c = PATH_CLR
    xf0, xf1, zf, run = (V(e) for e in HB._frame_extent())
    plug = _ko_boxes()["ko_plug_tongue"]
    x0, x1 = min(V("tongue_x0"), plug[0]), max(V("tongue_x1"), plug[3])
    z0 = min(V("tongue_pcb0") - B.TONGUE["max_part_height"], plug[2]) - V("clr_align")
    z1 = max(V("tongue_top"), plug[5]) + V("clr_align")
    depth = max(V("tongue_y1"), plug[4]) - V("tongue_y0")
    shift = xf0 + c - x0
    assert x1 + shift <= xf1 - c and z1 <= zf - c                                   # through the opening
    y_side = V("tg_y1") + c                                                         # its front edge for the move left
    y_back = y_side + depth
    # the frame's inside slope narrows the opening's left side from frame_t + run in: the PCB's left end stays in
    # front of it during the move; the plug (J1, mid-tongue) lies right of the frame's edges wherever it is
    assert y_side + V("tongue_dp") <= V("case_d - frame_t") - run - c
    assert plug[0] - c >= xf0 and plug[3] + shift + c <= xf1
    assert x0 - c >= V("wall")                                                      # the move ends at its place
    lane = (x0 + shift - c, y_side - c, z0 - c, x1 + shift + c, V("case_d") + 1, z1 + c)
    sweep = (x0 - c, y_side - c, z0 - c, x1 + shift + c, y_back + c, z1 + c)
    for n, b in _shell_join_boxes().items():
        assert not SL.overlaps(lane, b) and not SL.overlaps(sweep, b), n
    assert shift == pytest.approx(4.75)                                             # the README's "about 5 mm"


def _chamfers():
    return {c["params"]["name"]: c["params"] for c in S.commands if c["command"] == "solid.chamfer"}


def _on(b, below):
    """Box b stands on box `below` in the hood's print (up +y): b's front face in below's y range, its x-z footprint
    inside below's."""
    return (below[1] - 1e-9 <= b[1] <= below[4] + 1e-9 and below[0] - 1e-9 <= b[0] and b[3] <= below[3] + 1e-9
            and below[2] - 1e-9 <= b[2] and b[5] <= below[5] + 1e-9)


def test_prints_without_supports():
    """Spec 'Parts and printing': no support anywhere. The hood prints front face down (+y up): every box joined to
    it starts in the front wall, carries a 45 deg chamfer on its -y underside, is a bridge of PRINT_BRIDGES or stands
    on one. The base prints floor down: every box joined to it starts on the floor (the bed or the floor's top; the
    back wall's own ribs are its sketches). Every bridge's span is <= 10 mm; nothing is left unsloped."""
    assert M.PRINT_UNSLOPED == {}
    ch = _chamfers()
    shell = [n for n, c in CMDS.items() if c.get("operation") == "join" and c.get("targets") == ["shell"] and "corner" in c]
    bridges = {n: _box(n) for n in M.PRINT_BRIDGES if "corner" in CMDS[n] and CMDS[n].get("targets") == ["shell"]}
    for n in shell:
        b = _box(n)
        if b[1] <= V("wall"):
            continue                                                       # grown from the front wall
        if n in bridges or any(_on(b, x) for x in bridges.values()):
            continue
        sloped = [c for c in ch.values() if c.get("body") == "shell" and abs(c["edges"][0][1] - b[1]) < 1e-6
                  and b[0] - 1e-6 <= c["edges"][0][0] <= b[3] + 1e-6 and b[2] - 1e-6 <= c["edges"][0][2] <= b[5] + 1e-6
                  and V(c["distance"]) > 0]
        assert sloped, n                                                   # its -y underside chamfered
    base = [n for n, c in CMDS.items() if c.get("operation") == "join" and c.get("targets") == ["base"] and "corner" in c]
    assert base
    for n in base:
        assert _box(n)[2] <= V("wall") + 1e-9, n                           # from the floor (or the bed)
    for n, span in M.PRINT_BRIDGES.items():
        assert n in CMDS, n
        assert V(span) <= 10.0, (n, V(span))


def test_qwiic_reaches_the_tongue_with_the_shell_lifted():
    """The tongue rides in the shell: with the shell held a whole case height over its seat (clear of everything in
    the base) the Qwiic's straight run from J4's plug to the tongue's, plus a bend at each plug and the cable margin,
    is within the 100 mm cable."""
    pts = dict(LAY.paths)["qwiic"]
    a, b = pts[0], pts[-1]                                   # the tongue's plug end, J4's
    lifted = (a[0], a[1], a[2] + V("H"))
    run = math.dist(lifted, b) + 2 * SL.PLUG_BEND + SL.CABLE_MARGIN
    assert run <= LAY.routes["qwiic_cable"]


def test_lock_snaps_have_room_to_flex():
    """The locking tabs' flex rooms (flex_probes: hood_base.lock_flex_room) are lock_gap wide and snap_len high, the
    base's notch opens the rim over each, and no box of the model stands in one."""
    rooms = M.flex_probes(S)
    assert [c["params"]["body_name"] for c in rooms] == ["flex_left", "flex_right"]
    for side, c in zip(("left", "right"), rooms):
        x0, y0, z0 = (V(e) for e in c["params"]["corner"])
        room = (x0, y0, z0, x0 + V(c["params"]["length"]), y0 + V(c["params"]["width"]), z0 + V(c["params"]["height"]))
        assert room[3] - room[0] == pytest.approx(V("lock_gap")) and room[5] - room[2] == pytest.approx(V("snap_len"))
        notch = _box(f"Lock notch {side}")
        assert notch[1] <= room[1] and room[4] <= notch[4] and notch[0] <= room[0] + 1e-9 and room[3] <= notch[3] + 1e-9
        for n, cc in CMDS.items():
            if cc.get("operation") == "join" and "corner" in cc and "length" in cc:
                assert not SL.overlaps(_box(n), room), (side, n)


def test_joint_uses_b_values():
    """The joint test print (airq_mini_b_joint) prints B's snap and channel: its sizes are B's build's."""
    import airq_mini_b_joint as J
    j = J.build()
    for n in ("wall", "groove_d", "groove_play", "frame_lip", "lock_d", "lock_h", "snap_len", "snap_arm", "slot_gap",
              "detent_h", "r_plan", "r_top", "groove_lip", "groove_w", "frame_t", "lock_gap", "release_w", "release_t",
              "rim_h", "reveal", "clr_snap", "clr_align", "board_t", "slot_t", "slot_grip", "detent_arm", "detent_w",
              "detent_slit"):
        assert j.v(n) == pytest.approx(V(n)), n
    assert (j.v("case_w"), j.v("case_d"), j.v("case_h")) == pytest.approx((V("case_w"), V("case_d"), V("case_h")), abs=1e-4)
    for n in ("grip_y0", "grip_y1", "grip_w", "grip_wall_t", "board_x0", "board_y1", "board_z0", "blind_skin"):
        assert j.v(n) == pytest.approx(V(n)), n
    # Task 4 fix 1: the joint builds B's grip and guide with the same helpers: the same features, the same kinds, the
    # same geometry (the grip on its own coupon body; the guide cut at the piece's height)
    jc = {c["params"]["name"]: c for c in j.commands if isinstance(c.get("params"), dict) and "name" in c["params"]}
    bc = {c["params"]["name"]: c for c in S.commands if isinstance(c.get("params"), dict) and "name" in c["params"]}
    mine = [n for n in bc if n.startswith(("Board grip", "Board guide")) and bc[n]["command"] != "parameters.add"]
    assert mine and all(n in jc for n in mine)
    assert not [n for n in jc if n.startswith(("Joint board", "Board channel"))]
    for n in mine:
        a, b = bc[n], jc[n]
        assert a["command"] == b["command"], n
        if a["command"] == "solid.box":
            pa = [V(e) for e in a["params"]["corner"]] + [V(a["params"][k]) for k in ("length", "width")]
            pb = [j.v(e) for e in b["params"]["corner"]] + [j.v(b["params"][k]) for k in ("length", "width")]
            assert pa == pytest.approx(pb), n
            if n.startswith("Board grip"):
                assert V(a["params"]["height"]) == pytest.approx(j.v(b["params"]["height"])), n
        if a["command"] == "sketch.create":
            pa = [c for q in _sketch_pts(n) for c in q]
            i = next(i for i, c in enumerate(j.commands) if c["command"] == "sketch.create" and c["params"]["name"] == n)
            k = next(k for k in range(i, len(j.commands)) if j.commands[k]["command"] == "sketch.finish")
            pb = [j.v(c) for cc in j.commands[i:k] if cc["command"] == "sketch.line" for q in cc["params"]["points"] for c in q]
            assert pa == pytest.approx(pb), n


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
    """Review fix rounds 1-2: SW1's axis is at z 8.95, so the button's U slot reaches under the 10 mm rule; a shroud
    plate seals it from the inside, the rod through a hole rod_d + 2 clr_remove across (a ring of at most 2 mm2 the
    only way in). The low probes cover every wall's flat; over the slot's span the front's probe is the wall under
    the slot and a layer through the plate, its one opening that ring (the check's expected area)."""
    pts = _sketch_pts("Flex slot outline")
    s0, s1 = min(p[0] for p in pts), max(p[0] for p in pts)
    z0, z1 = min(p[1] for p in pts), max(p[1] for p in pts)
    assert z0 < 10.0                                                     # the slot does reach under 10
    sh = _box("Button shroud")
    m = V("shroud_m")
    assert sh[0] == pytest.approx(s0 - m) and sh[3] == pytest.approx(s1 + m)
    assert sh[2] == pytest.approx(z0 - m) and sh[5] == pytest.approx(z1 + m)
    assert sh[1] < V("wall")                                             # joined to the wall round the slot
    assert sh[2] >= V("rim_h + wall") + V("clr_align") - 1e-9            # over the base rim
    hole, rod = CMDS["Button shroud rod hole"], CMDS["Pad rod rejoined"]
    assert V(hole["diameter"]) == pytest.approx(V("rod_d + 2 * clr_remove")) and hole["operation"] == "cut"
    assert V(hole["base"][1]) < sh[1] and V(hole["base"][1]) + V(hole["height"]) > V("y_pad")     # through, past the tip
    assert V(rod["diameter"]) == pytest.approx(V("rod_d")) and rod["operation"] == "join"
    assert [V(c) for c in rod["base"]] == pytest.approx([V(c) for c in CMDS["Pad rod"]["base"]])
    assert V(rod["height"]) == pytest.approx(V(CMDS["Pad rod"]["height"]))                       # the rod whole again
    assert V(rod["base"][1]) < sh[1] and V(rod["base"][1]) + V(rod["height"]) > V("shroud_y0 + shroud_thick")
    ring = math.pi / 4 * (V("shroud_hole_d") ** 2 - V("rod_d") ** 2)
    assert ring <= 2.0 and M.button_shroud_specs(V)["leak_mm2"] == pytest.approx(ring)
    # the plate: thin in front of the board's front slot, thicker either side, clr_align off the slot
    assert sh[4] - sh[1] >= 0.4 - 1e-9
    stop = _box("Board slot front stop")
    assert stop[1] - sh[4] == pytest.approx(V("clr_align"))
    for side in ("left", "right"):
        th = _box(f"Button shroud thick {side}")
        assert th[4] - sh[1] >= 0.8 - 1e-9
        assert not SL.overlaps(th, (stop[0] - V("clr_align"), stop[1], 0, stop[3] + V("clr_align"), stop[4], stop[5]))
        assert th[2] >= _box("Board slot front seat")[5] + V("clr_align") - 1e-9
    lows = {}
    for e in M.low_probes(S):
        c, exp, depth = e if isinstance(e, tuple) else (e, None, None)
        lows[c["params"]["body_name"]] = (c["params"], exp, depth)
    assert set(lows) == {"low_front_l", "low_front_under", "low_front_seal", "low_front_r", "low_rear_seam_l", "low_rear_l",
                         "low_rear_cable", "low_rear_r", "low_rear_seam_r", "low_left", "low_right"}
    lf, rf, un = lows["low_front_l"][0], lows["low_front_r"][0], lows["low_front_under"][0]
    assert V(lf["corner"][0]) + V(lf["length"]) == pytest.approx(s0) and V(rf["corner"][0]) == pytest.approx(s1)
    assert V(un["corner"][0]) == pytest.approx(s0) and V(un["length"]) == pytest.approx(s1 - s0)
    assert V(un["corner"][2]) + V(un["height"]) == pytest.approx(z0)     # the wall up to the slot
    sp, exp, depth = lows["low_front_seal"]
    assert V(sp["corner"][0]) == pytest.approx(s0) and V(sp["length"]) == pytest.approx(s1 - s0)
    assert sh[1] < V(sp["corner"][1]) and V(sp["corner"][1]) + V(sp["width"]) < sh[4]                  # in the plate
    assert V(sp["corner"][2]) <= z0 and V(sp["corner"][2]) >= sh[2] - 1e-9
    assert V(sp["corner"][2]) + V(sp["height"]) >= max(10.0, V("sw_z + shroud_hole_d / 2"))
    assert V(exp) == pytest.approx(ring) and V(depth) == pytest.approx(V(sp["width"]))
    for name, (p, exp, _) in lows.items():
        if exp is None and name != "low_front_under":
            assert V(p["corner"][2]) + V(p["height"]) == pytest.approx(10.0)
    for k, f, b in LAY.openings:
        assert b[2] >= 10.0, (k, f)
    assert V("veml_z - veml_d / 2") >= 10.0 and V("usb_z - (usb_w + 2 * clr_remove) / 2") >= 10.0


SHROUD_SAG_MIN = 0.2           # review fix round 2: a bridge's sag allowance at least this


def test_button_shroud_clears_the_beams_largest_excursion():
    """Review fix round 2: the beam's largest excursion is its free end (rod_d / 2 + 0.5 past the rod) with the rod
    at the hard stop flex_stop; a cantilever runs straight past its load (slope 1.5 d / L), so the free end goes
    flex_stop (1 + 1.5 (rod_d / 2 + 0.5) / flex_len). The plate's front stands clr_align past that plus a sag allowance
    of at least SHROUD_SAG_MIN; and clr_align is left everywhere once it sags, the switch bottomed or at the stop."""
    a = V("flex_len")
    free = V("flex_stop") * (1 + 1.5 * V("rod_d / 2 + 0.5") / a)
    assert V("flex_free") == pytest.approx(free)
    assert V("shroud_sag") >= SHROUD_SAG_MIN
    assert _box("Button shroud")[1] >= V("flex_t") + free + V("clr_align") + SHROUD_SAG_MIN - 1e-9
    sp = M.button_shroud_specs(V)
    for k in ("rod_bottom", "free_bottom", "rod_stop", "free_stop"):
        assert sp[k] >= V("clr_align") - 1e-9, (k, sp[k])
    # the beam's own end: the free end as the U slot's sketch has it
    pts = _sketch_pts("Flex slot outline")
    assert max(p[0] for p in pts) - V("flex_slot") == pytest.approx(V("sw_x + rod_d / 2 + 0.5"))


def test_model_meets_the_check_contract():
    import shape_study_check as C
    assert C.contract_faults(M) == []


def test_sweep_steps_every_mm_through_the_case():
    import shape_study_check as C
    dz = C.sweep_dz(V("case_h"))
    assert dz[: int(V("case_h"))] == list(range(1, int(V("case_h")) + 1))
    assert [d for d in dz if d > V("case_h")] == [d for d in C.PLAN_DZ if d > V("case_h")]


def test_sweep_carries_the_labels_and_meets_the_back_wall():
    """The hood's way on lowers SHELL_PARTS together (the labels ride in the hood with the windows), every raise, and
    every copy is checked against the base (its back wall in the grooves)."""
    import shape_study_check as C
    names = C._names(C.sweeps(S, M))
    n = len(C.sweep_dz(V("case_h")))
    for tag in ("shell", "wco2", "wpm", "label_co2", "label_pm", "ride_ref_tongue"):
        assert len([x for x in names if x.startswith(f"{tag}_up_")]) == n, tag
    excl = {frozenset(p) for p in C.exclusions(M, S)}
    assert not [x for x in names if frozenset({x, "base"}) in excl]


def test_sweep_is_checked_in_chunks_under_the_cli_limit():
    """B's 75 raises of six bodies (SHELL_PARTS, and the tongue rides with the shell) pass solidcraft-cli's 10000
    excluded pairs in one run: the check splits them into chunks of whole raises, every copy in one chunk, every run
    under the limit, each further run leaving out the pairs the main run checked (no copy pairs with another chunk's:
    their copies are deleted first)."""
    import shape_study_check as C
    chunks, runs = C.sweep_chunks(M, S)
    assert len(chunks) > 1 and all(len(r) <= C.EXCLUDE_MAX for r in runs)
    names = [n for ch in chunks for n in C._names(ch)]
    assert names == C._names(C.sweeps(S, M))
    assert all(len(ch) % 6 == 0 for ch in chunks)          # the shell, both windows, both labels and the tongue per raise
    assert len([n for n in names if n.startswith("ride_ref_tongue_up_")]) == len(C.sweep_dz(V("case_h")))
    sc = C.check_script(M)
    steps = sc["commands"]
    for i, prev in zip(sc["mark"]["sweep_more"], chunks):
        dels = [c for c in steps[:i] if c["command"] == "timeline.delete" and c["params"]["features"] == C._names(prev)]
        assert len(dels) == 1


def test_opening_probes_know_their_depth():
    probes = {c["params"]["body_name"]: (kind, exp, depth) for c, kind, exp, depth in M.opening_probes(S)}
    assert V(probes["op_usb"][2]) == pytest.approx(V("wall - usb_chamfer - 0.05"))
    # B's USB-C opening lies inside the plug well, which opens through the back face: the probe takes the well's mouth
    # (its section and its roof's trapezoid), wider than the straight overmold's opening
    assert V(probes["op_usb"][1]) == pytest.approx(V("(well_x1 - well_x0) * (well_z1 - well_z0) + (well_x1 - well_x0 - well_rise) * well_rise"))
    assert V(probes["op_usb"][1]) > V("(usb_h + 2 * clr_remove) * (usb_w + 2 * clr_remove)")
    assert V(probes["op_veml"][2]) == pytest.approx(V("wall"))
    assert all(exp is None for k, exp, _ in probes.values() if k in ("intake", "outlet"))
    # the front's probe spans the wall's inner blind_skin only, where the blind holes keep their skin: it counts the
    # open holes (in_holes), not the blind ones
    front = next(c for c, k, _, _ in M.opening_probes(S) if k == "intake" and V(c["params"]["corner"][1]) < V("wall"))
    assert V(front["params"]["corner"][1]) == pytest.approx(V("wall - blind_skin"))
    assert V(front["params"]["width"]) == pytest.approx(V(probes[front["params"]["body_name"]][2])) == pytest.approx(V("blind_skin"))


def test_openings_measured_against_the_hood_and_the_base():
    """The rear outlet band, the USB-C opening and the back's low slabs are in the base: the openings run measures
    every probe against both parts (they do not overlap each other)."""
    import shape_study_check as C
    sc = C.check_script(M)
    q = sc["commands"][sc["mark"]["openings"]]["params"]
    assert {"shell", "base"} <= set(q["bodies"]) and ["shell", "base"] in q["exclude_pairs"]


def test_cable_route_is_the_only_low_opening_added():
    """Under the 10 mm rule the back's slab is split at the cable's channel: its mouth between the lips (and the
    notch through the foot under it) is the cable's route, an accounted opening as wide as the mouth; the rest of the
    back stays all material. With the button's rod ring, the only accounted openings."""
    acc = {e[0]["params"]["body_name"]: e for e in M.low_probes(S) if isinstance(e, tuple)}
    assert set(acc) == {"low_front_seal", "low_rear_cable"}
    slab, exp, depth = acc["low_rear_cable"]
    x0, y0, z0 = (V(e) for e in slab["params"]["corner"])
    assert (x0, x0 + V(slab["params"]["length"])) == pytest.approx((V("cab_x0"), V("cab_x1")))
    assert y0 >= V("case_d - cable_lip_t") and y0 + V(slab["params"]["width"]) <= V("case_d")
    assert z0 == pytest.approx(V("2 * reveal"))                      # over the back wall's 45 deg foot (hood_base._back_wall)
    assert V(exp) == pytest.approx(V("cable_mouth * (open_min - 2 * reveal)"))
    assert V(depth) == pytest.approx(V(slab["params"]["width"]))


def _hit(a, b, vol, lo, hi, comp_b=""):
    """An interference record as the run reports it."""
    return {"a": a, "b": b, "a_part": {"component": ""}, "b_part": {"component": comp_b}, "volume_mm3": vol,
            "bbox": {"min": list(lo), "max": list(hi)}}


def test_check_takes_the_lock_snaps_flex_rooms():
    import shape_study_check as C
    assert C._names(C.flex_probes(M, S)) == ["flex_left", "flex_right"]


def test_lock_snaps_ride_is_read_from_the_snaps():
    """The check reads B's snap ride from its locking snaps (`snap_rides`), not the layout's snap strips (none): per side
    the catch's length (y_c..y_f) over its pad, from the catch's inner face to the pad's back, up to the pad's top; the
    bound per side the catch's lock_d over its height and lead-in along snap_len (the joint's way-on bound). One box
    round both sides within it is the ride; more volume, or past the pads, is a fault."""
    import shape_study_check as C
    regions, bound = M.snap_rides(S)
    assert len(regions) == 2
    for side, r in zip(M.SIDES, regions):
        g = HB._lock(side, "lock_at", "lock_z")
        assert (r[1], r[4]) == pytest.approx((V(g["y_c"]) - 0.01, V(g["y_f"]) + 0.01))
        assert r[5] == pytest.approx(V("lock_z + clr_snap + lock_h") + 0.01)
        pad = _box(f"Lock pad {side}")
        assert r[0] <= pad[0] and pad[3] <= r[3]
    assert bound == pytest.approx(2 * V("snap_len * lock_d * (lock_h + lock_d + clr_snap)"))
    (l, r) = regions
    lo, hi = (l[0] + 0.5, l[1] + 0.5, l[2] + 1.4), (r[3] - 0.5, r[4] - 0.3, r[5] - 0.4)
    ride = C.classify(M, S, {"interferences": [_hit("base", "shell_up_1", 3.6, lo, hi)]})
    assert ride["snap_engage"] and ride["sweep"] == []
    for bad in (_hit("base", "shell_up_1", bound * 1.1, lo, hi), _hit("base", "shell_up_1", 1.0, lo, (hi[0], hi[1] + 2, hi[2]))):
        got = C.classify(M, S, {"interferences": [bad]})
        assert not got["snap_engage"] and len(got["sweep"]) == 1


def test_board_grip_bite_is_read_from_the_grip():
    """The board meets the base only at the grip's bump (`board_bites`): into the nominal board (centred in the grip's
    slot_gap) by detent_h plus the board's play to the wall (the joint's test puts it against the wall: detent_h), over
    the grip's width; a 45 deg ridge, so at most that bite squared times grip_w. The board going in and the board at
    rest (ref_main) bitten there are the grip; deeper, or elsewhere, a fault."""
    import shape_study_check as C
    regions, bound = M.board_bites(S)
    c = HB._grip("board_x0", "board_z0")
    bite = V("detent_h + clr_align")
    assert V(c["bump_h"]) - V("clr_align") == pytest.approx(bite)
    assert regions == [pytest.approx((V("board_x0"), V("grip_y0"), V(c["z_bump"]) - bite,
                                      V("board_x0") + bite, V("grip_y1"), V(c["z_bump"]) + bite))]
    assert bound == pytest.approx(bite * bite * V("grip_w"))
    x0, y0, z0, x1, y1, z1 = regions[0]
    hits = [_hit("base", "board_in", 0.5, (x0, y0, z0), (x1, y1, z1)),
            _hit("base", "airq-main_PCB", 0.5, (x0, y0, z0), (x1, y1, z1), comp_b="ref_main")]
    got = C.classify(M, S, {"interferences": hits})
    assert got["board_in"] == [] and got["interference"] == [] and len(got["board_grip"]) == 2
    deep = [_hit("base", "board_in", 0.5, (x0, y0, z0), (x1 + 0.2, y1, z1)),
            _hit("base", "airq-main_PCB", bound * 1.2, (x0, y0, z0), (x1, y1, z1), comp_b="ref_main")]
    got = C.classify(M, S, {"interferences": deep})
    assert len(got["board_in"]) == 1 and len(got["interference"]) == 1 and got["board_grip"] == []


def test_plug_envelope_and_cable_are_checked():
    """ko_plug_side starts at J1's mouth (Task 1's well_box: the board's rear edge) and stays out of J1, so it is
    checked against ref_main (not excepted as a plug in its connector) and the base; the cable's keep-outs against
    every part and the hood's way on."""
    import shape_study_check as C
    assert "ko_plug_side" not in M.PLUG_REFS
    ko = {c["params"]["body_name"]: c for c in M.keepouts(S)}
    assert V(ko["ko_plug_side"]["params"]["corner"][1]) == pytest.approx(L1.well_box(LAY)[1]) == pytest.approx(V("board_y1"))
    excl = {frozenset(p) for p in C.exclusions(M, S)}
    assert frozenset({"ko_plug_side", "ref_main:1"}) not in excl and frozenset({"ko_plug_side", "base"}) not in excl
    cables = [n for n in ko if n.startswith("ko_cable_")]
    assert len(cables) == 2 * len(L1.cable_path(LAY))
    sweep = C._names(C.sweeps(S, M))
    assert not [(k, n) for k in cables for n in (*M.PARTS, *sweep) if frozenset({k, n}) in excl]


def test_registered():
    assert encbuild.DESIGNS["airq-mini-b"] == "airq_mini_b"
    assert M.DESIGN == "airq-mini-b" and M.OUTPUT == "airq-mini-b.sc"


# --- SolidCraft ------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def built(cli):
    return encbuild.build("airq-mini-b", cli, commit=False)


# hood_base.inlay_labels joins every glyph into one body per label: SolidCraft notes the disjoint pieces (the intent)
LABEL_NOTE = re.compile(r"Label (co2|pm)( sub)?: the joined piece doesn't touch `label_(co2|pm)`, so `label_\3` is now in \d+ separate pieces")


def test_build_and_bounding_box(built):
    rest = [w for w in built["warnings"] if not LABEL_NOTE.match(w)]
    assert not rest, rest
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
    """SHELL_PARTS lowered straight down every mm (and the tongue with them) meet nothing, the base's back wall in its
    grooves included, but the locking catches riding over their pads (`snap_rides`' bound)."""
    assert check["sweep"] == []
    assert check["snap_engage"]                # the catches ride over the base's pads on the way


def test_snap_tabs_have_room_to_flex(check):
    assert check["flex_room"] == []           # the locking tabs' flex rooms (flex_probes): nothing in them


def test_plug_envelope_fits(check):
    """The side-angle plug's envelope in its well: nothing of the base or ref_main in it (its face on J1's mouth
    touches, 0 volume)."""
    assert not [t for k in ("interference", "sweep", "board_in", "extremes") for t in check[k] if "ko_plug_side" in t]
    assert check["interference"] == []


def test_cable_path_clear(check):
    """The USB-C cable's run down its channel, between the lips and through the notch: nothing in it, at rest or on the
    hood's way on."""
    assert not [t for k in ("interference", "sweep") for t in check[k] if "ko_cable_" in t]


def test_board_goes_in(check):
    """Lowered into the floor slots and the back-wall guide, the board meets the base only at the grip's bump, by at
    most detent_h (plus its play, `board_bites`): the board going in and the board at rest, one bite each."""
    assert check["board_in"] == []
    assert sorted(t.split(":")[0] for t in check["board_grip"]) == ["base x airq-main_PCB", "base x board_in"]


def test_tongue_rib_bites_the_tongue(check):
    """Revision 2 goal 1: the shell meets the tongue (at rest, in the layout's nominal place) only at its crush rib,
    one overlap within `rider_bites`' bound: no other shell part touches it (the stops touch its front edge)."""
    assert check["interference"] == []
    assert len(check["rider_grip"]) == 1 and check["rider_grip"][0].startswith("shell x airq-tongue")


def test_windows_touch_the_shell_exactly(check):
    assert check["windows"]["overlap_mm3"] == pytest.approx(0, abs=1e-3)
    assert check["windows"]["nudged_mm3"] > 0


def test_labels_touch_the_shell_exactly(check):
    """The label inlays fill their recesses: no overlap with the hood at rest, and each meets it once nudged along x."""
    assert set(check["labels"]) == {"label_co2", "label_pm"}
    for n, got in check["labels"].items():
        assert got["overlap_mm3"] == pytest.approx(0, abs=1e-3), n
        assert got["nudged_mm3"] > 0, n


def test_sen66_depth_extremes_fit(check):
    assert check["extremes"] == []


# controller ruling (Task 5): the back's U seam is the hood-to-base assembly joint, not a vent. Its two slabs are exempt
# by name, each capped at its measured miss + 10 % (4.55 mm3 in the Task 5 run: groove_play 0.25 through the tongue
# and groove, from the foot up)
SEAM_SLABS = ("low_rear_seam_l", "low_rear_seam_r")
SEAM_MAX_MM3 = 5.0
LOW_FAULT = re.compile(r"(low_\w+): ([0-9.]+) mm3 not material under the 10 mm rule$")


def test_nothing_opens_below_10_mm(check):
    """Nothing opens under the 10 mm rule but the accounted openings (the ring round the button's rod in its shroud and
    the cable's route: its channel's mouth, the notch under it), each no more than drawn, and the back's U seam (the
    assembly joint, controller ruling): its two slabs, each at most SEAM_MAX_MM3. Every other slab is all material."""
    assert {n for n in check["open_expect"] if n.startswith("low_")} == {"low_front_seal", "low_rear_cable"}
    for n in ("low_front_seal", "low_rear_cable"):
        assert check["open_mm2"][n] <= check["open_expect"][n] * 1.05, n
    faults = [LOW_FAULT.match(t) for t in check["low"]]
    assert all(faults), check["low"]                       # only "not material" faults (none over an accounted area)
    assert {m[1] for m in faults} <= set(SEAM_SLABS), check["low"]
    for m in faults:
        assert float(m[2]) <= SEAM_MAX_MM3, m[0]


PAIR_FLOOR = 11000            # about 75 % of B's measured 14818 candidate pairs (main run and the sweep's second chunk)


def test_every_pair_was_checked(check):
    assert check["unchecked"] == []
    assert check["pairs"]["pairs_candidate"] > PAIR_FLOOR and check["pairs"]["pairs_not_checked"] == 0


def test_intake_and_outlet_apart(check):
    assert math.isfinite(check["apart_mm"]) and check["apart_mm"] >= 20.0


def test_antenna_distance_reported(check):
    assert math.isfinite(check["antenna_mm"]) and check["antenna_mm"] > 0             # reported, not a gate


def test_open_areas_measured(check):
    """The open holes only (the blind ones keep their skin): intake >= 155, outlet >= 296, as the counts give."""
    assert check["open_mm2"]["intake"] == pytest.approx(SS.field_area(int(V("in_holes")), V("hole_d")), rel=0.02)
    assert check["open_mm2"]["outlet"] == pytest.approx(SS.field_area(int(V("out_holes")), V("hole_d")), rel=0.02)
    assert check["open_mm2"]["intake"] >= 155 and check["open_mm2"]["outlet"] >= 296


def test_usb_and_light_windows_open_as_drawn(check):
    assert set(check["open_expect"]) == {"op_usb", "op_veml", "low_front_seal", "low_rear_cable"}
    for n, exp in check["open_expect"].items():
        assert check["open_mm2"][n] == pytest.approx(exp, rel=0.02), n
