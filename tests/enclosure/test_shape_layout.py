"""The airQ mini shape study's layouts (enclosure/src/shape_layout.py): where the main board, the tongue and
the SEN66 sit in models A and B, and how B's candidate is chosen. Pure Python, CI included."""
import pytest
import shape_layout as SL
import shape_study as SS

def _det(r): return (r[0][0]*(r[1][1]*r[2][2]-r[1][2]*r[2][1]) - r[0][1]*(r[1][0]*r[2][2]-r[1][2]*r[2][0])
                     + r[0][2]*(r[1][0]*r[2][1]-r[1][1]*r[2][0]))

@pytest.mark.parametrize("lay", [SL.layout_a(), SL.layout_b()], ids=["a", "b"])
def test_poses_are_rigid(lay):
    for r in (lay.board_rot, lay.sen_rot, lay.tongue_rot):
        assert _det(r) == 1

def test_a_is_smaller_than_today():
    a = SL.layout_a()
    assert a.W <= 69.0 and a.D <= 42.0 and a.H <= 38.0     # owner 2026-12-17: plug room needs ~68.5
    assert a.W * a.D * a.H < 69.5 * 50 * 42 * 0.8

def test_b_footprint_is_small():
    b = SL.layout_b()
    assert b.W <= 46.0 and b.D <= 43.0     # owner 2026-12-17: wider B for antenna margin
    assert b.H / min(b.W, b.D) <= 2.0          # steadier than 2:1

def test_b_rule_picks_best_antenna_distance():
    ok = [c for c in SL.candidates_b() if SL.hard_ok(c)]
    # the greatest antenna distance, then the least volume, then the name (coordinator 2026-12-17)
    assert ok and SL.layout_b() == min(ok, key=lambda c: (-c.antenna_to_sen66, c.W * c.D * c.H, c.name))

def test_b_sen66_inlets_above_outlet():
    assert SL.inlet_z(SL.layout_b()) > SL.outlet_z(SL.layout_b())

@pytest.mark.parametrize("lay", [SL.layout_a(), SL.layout_b()], ids=["a", "b"])
def test_cable_routes_fit_the_cables_on_hand(lay):
    assert lay.routes["gh"] <= 100.0
    assert lay.routes["qwiic"] <= 100.0
    assert SL.slack_capacity(lay) >= 100.0 - lay.routes["gh"]   # mm of ⌀3 cable the bay holds as a loop

@pytest.mark.parametrize("lay", [SL.layout_a(), SL.layout_b()], ids=["a", "b"])
def test_openings_obey_the_air_rules(lay):
    assert lay.intake_face != lay.outlet_face
    assert SL.lowest_opening_z(lay) >= 10.0


# --- the poses map each reference's own frame as the next tasks insert it ------------------------

ALL = [SL.layout_a()] + SL.candidates_b()
IDS = ["a"] + [c.name for c in SL.candidates_b()]


def _apply(rot, at, p):
    return tuple(sum(rot[i][j] * p[j] for j in range(3)) + at[i] for i in range(3))


def _dir(rot, v):
    return tuple(sum(rot[i][j] * v[j] for j in range(3)) for i in range(3))


@pytest.mark.parametrize("lay", ALL, ids=IDS)
def test_every_pose_is_rigid(lay):
    for r in (lay.board_rot, lay.sen_rot, lay.tongue_rot):
        assert _det(r) == 1
        assert all(sorted(abs(v) for v in row) == [0, 0, 1] for row in r)


@pytest.mark.parametrize("lay", ALL, ids=IDS)
def test_the_board_faces_the_user(lay):
    # the main board's front edge (STEP y = -30, LED faces) looks along -y, wall + light pipe + lg_gap behind the face
    assert _dir(lay.board_rot, (0, -1, 0)) == (0, -1, 0)
    front = _apply(lay.board_rot, lay.board_at, (0, -SL.MAIN["outline"][1], 0))
    assert front[1] == pytest.approx(SL.board_front_y())
    # and the tongue's front edge (STEP y = 0, its VEML7700) looks forward too
    assert _dir(lay.tongue_rot, (0, 1, 0)) == (0, -1, 0)


@pytest.mark.parametrize("lay", SL.candidates_b(), ids=[c.name for c in SL.candidates_b()])
def test_b_stands_the_board_and_the_sen66_upright(lay):
    assert _dir(lay.board_rot, (1, 0, 0))[2] != 0                    # board X vertical
    assert _dir(lay.sen_rot, (1, 0, 0)) == (0, 0, -1)                 # SEN66 long axis vertical, inlet end up
    ports = _dir(lay.sen_rot, (0, 0, -1))                             # the port face's outward normal
    assert ports[2] == 0                                              # never up or down (Sensirion)
    # the SEN66 lies on the board's bare side: its centre and the components are on opposite sides of the board
    comp = _dir(lay.board_rot, (0, 0, 1))[0]
    sen_c = _apply(lay.sen_rot, lay.sen_at, (SL.SEN["L"] / 2, SL.SEN["W"] / 2, SL.SEN["H"] / 2))[0]
    assert (sen_c - lay.board_at[0]) * comp < 0


@pytest.mark.parametrize("lay", ALL, ids=IDS)
def test_parts_fit_inside_the_case(lay):
    for name, box in SL.part_boxes(lay).items():
        assert 0 < box[0] and box[3] < lay.W, name
        assert 0 < box[1] and box[4] < lay.D, name
        assert 0 < box[2] and box[5] < lay.H, name


def test_report_lists_every_candidate():
    text = SL.report()
    for c in [SL.layout_a()] + SL.candidates_b():
        assert c.name in text


def test_a_meets_every_hard_constraint():
    assert SL.violations(SL.layout_a()) == []


@pytest.mark.parametrize("lay", [SL.layout_a(), SL.layout_b()], ids=["a", "b"])
def test_cables_keep_a_margin_and_their_slack_fits(lay):
    rt = lay.routes
    for k in ("gh", "qwiic"):
        assert rt[k] + SL.CABLE_MARGIN <= rt[f"{k}_cable"]
        assert rt[f"{k}_cable"] == min(c for c in SL.CABLES[k] if c >= rt[k] + SL.CABLE_MARGIN)   # the shortest that does
    assert SL.slack_needed(lay) <= SL.slack_capacity(lay)


@pytest.mark.parametrize("lay", [SL.layout_a(), SL.layout_b()], ids=["a", "b"])
def test_plan_radius_fits(lay):
    assert lay.r_plan <= SL.plan_radius_max(lay)
    assert 0 < lay.r_plan <= 6.0 and (lay.r_plan / 0.5).is_integer()


@pytest.mark.parametrize("lay", ALL, ids=IDS)
def test_snap_strips_are_marked_for_the_hole_fields(lay):
    kos = SL.keepouts(lay)
    for side in lay.snap_sides:
        strip = kos[f"snap_{side}"]
        f = SL.case_features(lay.W, lay.D, lay.H, lay.snap_sides, lay.snap_tab, lay.snap_at)
        for feat in (f["shell"][side], f["base"][side]):
            assert all(strip[i] <= feat[i] and feat[i + 3] <= strip[i + 3] for i in range(3))


def test_a_shell_comes_down_past_the_board():
    """Task 3 (the check's sweep): nothing of the shell's snap lies in the board's plan below it, else the shell
    cannot be lowered over the board: A's tabs are on the base (controller ruling)."""
    a = SL.layout_a()
    assert a.snap_tab == "base"
    board = SL.part_boxes(a)["board"]
    f = SL.case_features(a.W, a.D, a.H, a.snap_sides, a.snap_tab)
    for side, b in f["shell"].items():
        below = b[2] < board[2]
        in_plan = b[0] < board[3] and board[0] < b[3] and b[1] < board[4] and board[1] < b[4]
        assert not (below and in_plan), side


# --- review fix round 1 ------------------------------------------------------------------------------

@pytest.mark.parametrize("lay", ALL, ids=IDS)
def test_cable_paths_go_round_the_parts(lay):
    """No path segment enters a rigid part: the centre line none, the cable (its diameter) none but the two it joins."""
    assert SL.path_hits(lay) == []
    names = {n for n, _ in lay.paths}
    assert names == {"gh", "qwiic"}


def test_r_plan_max_is_the_forms():
    assert SL.R_PLAN_MAX == SL._form()["r_plan"]


@pytest.mark.parametrize("lay", SL.candidates_b(), ids=[c.name for c in SL.candidates_b()])
def test_b_veml7700_sits_at_the_front_wall(lay):
    """The VEML7700's face no more than clr_align + lg_gap behind the front wall's inner face, and the
    tongue's front corner past the plan fillet's tangent (on the flat of the front wall)."""
    assert SL.veml_behind_wall(lay) <= SL.CLR_ALIGN + SL._form()["lg_gap"] + 1e-9
    tg = SL.part_boxes(lay)["tongue"]
    assert min(tg[0], lay.W - tg[3]) >= lay.r_plan - 1e-9


def test_a_veml7700_is_as_close_as_the_base_rim_allows():
    """A's tongue stands on the floor inside the base rim: its front edge clr_align inside the rim's inner face
    (the VEML7700 2.45 behind the wall's inner face, more than clr_align + lg_gap: the rim prevents it)."""
    a = SL.layout_a()
    assert SL.part_boxes(a)["tongue"][1] == pytest.approx(SL.snap_reach()["rim"] + SL.CLR_ALIGN)
    assert SL.veml_behind_wall(a) == pytest.approx(2.45, abs=0.01)


@pytest.mark.parametrize("lay", ALL, ids=IDS)
def test_hole_fields_skip_the_light_openings(lay):
    """Every light opening (both windows, the VEML7700's hole) is a keep-out, and no intake or outlet piece comes
    within WEB of one, of the USB-C opening or of a snap strip on its face."""
    kos = SL.keepouts(lay)
    kinds = {k for k, _, _ in lay.openings}
    assert {"window_co2", "window_pm", "light", "usb", "intake", "outlet"} <= kinds
    for k in ("window_co2", "window_pm", "light", "usb"):
        assert kos[f"face_{k}"] == SL.opening(lay, k)
    for kind, face, b in lay.openings:
        if kind not in ("intake", "outlet"):
            continue
        u0, u1, z0, z1 = SL._face_uz(face, b)
        assert SL._holes(u1 - u0, z1 - z0) > 0
        for o in SL.face_obstacles(lay, face):
            apart = (u1 <= o[0] - SL.WEB + 1e-9 or o[1] + SL.WEB <= u0 + 1e-9
                     or z1 <= o[2] - SL.WEB + 1e-9 or o[3] + SL.WEB <= z0 + 1e-9)
            assert apart, (kind, face, b, o)


def test_carve_keeps_the_web_between_pieces():
    """Neighbouring pieces' holes keep the field's web (pitch - hole_d) between them."""
    pieces = SL.carve((0.0, 40.0, 0.0, 20.0), [(15.0, 25.0, 8.0, 10.0)])
    assert len(pieces) == 4
    f = SL._form()
    r, web = f["hole_d"] / 2, f["hole_pitch"] - f["hole_d"]
    holes = []
    import shape_study as SS
    for u0, u1, z0, z1 in pieces:
        holes += [(u0 + du, z0 + dv) for du, dv in SS.hex_grid(u1 - u0, z1 - z0, f["hole_d"], f["hole_pitch"])]
    for i, a in enumerate(holes):
        for b in holes[i + 1:]:
            assert ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 >= 2 * r + web - 1e-6
        assert not (15.0 - SL.WEB - r < a[0] < 25.0 + SL.WEB + r and 8.0 - SL.WEB - r < a[1] < 10.0 + SL.WEB + r)


# --- Task 4 (model B) ------------------------------------------------------------------------------

def test_b_snap_keeps_off_the_sen66_outlet():
    """Task 4: with the ports to a side wall the snap tabs sit toward the rear (their ends clr_remove short of the
    base's pocket, inside the rear rim), so the side wall's strip stays off most of the SEN66's outlet port."""
    b = SL.layout_b()
    assert b.snap_at == pytest.approx(b.D - SL.snap_reach()["rim"] - SL.CLR_REMOVE - SL._form()["snap_len"] / 2)
    oc = SL.apply(b.sen_rot, b.sen_at, SL.sen_local()["outlet"])
    r = SL.SEN["outlet_d"] / 2
    strip = SL.keepouts(b)["snap_left"]
    assert strip[1] >= oc[1] + r * 0.8                  # only the port's far edge reaches the strip's y
    assert SL.case_features(b.W, b.D, b.H, b.snap_sides, b.snap_tab, b.snap_at)["shell"]["left"][4] <= b.D - SL.snap_reach()["rim"] - SL.CLR_REMOVE + 1e-9


def test_b_cable_runs_beside_the_deepest_sen66s_plug():
    """Task 4 (the check's extremes): the GH cable's run beside the SEN66's plug clears the plug of a 21.8 deep module."""
    b = SL.layout_b()
    plug = SL.keepouts(b)["plug_sen66"]
    r = SL._gh_d() / 2
    xs = [p[0] for name, pts in b.paths if name == "gh" for p in pts[1:]]
    assert min(xs) - r >= plug[3] + SL.SEN_D_TOL - 1e-9


def test_b_usb_opening_and_its_chamfer_on_the_rear_flat():
    """Task 4: the USB-C opening's chamfer stays on the rear's flat (the build's chamfer failed past it), and B keeps
    the owner's plan radius of at least 3."""
    b = SL.layout_b()
    usb = SL.keepouts(b)["face_usb"]
    assert b.r_plan >= SL.R_PLAN_B
    assert usb[3] + SL.USB_CHAMFER + SL.USB_FLAT_MARGIN <= b.W - b.r_plan + 1e-9 and usb[0] - SL.USB_CHAMFER >= b.r_plan - 1e-9
    # the width the USB-C opening sets (review fix round 1: the chamfer USB_FLAT_MARGIN inside the flat)
    assert b.W == pytest.approx(usb[3] + SL.USB_CHAMFER + SL.USB_FLAT_MARGIN + SL.R_PLAN_B)


def test_b_bay_clear_of_the_shell_tabs_way_down():
    """Task 4 (the check's sweep): the slack bay stays clr_remove clear of the shell tabs' columns."""
    b = SL.layout_b()
    for tb in SL.case_features(b.W, b.D, b.H, b.snap_sides, b.snap_tab, b.snap_at)["shell"].values():
        bay = b.slack_bay
        apart_x = bay[3] + SL.CLR_REMOVE <= tb[0] + 1e-9 or tb[3] + SL.CLR_REMOVE <= bay[0] + 1e-9
        apart_y = bay[4] + SL.CLR_REMOVE <= tb[1] + 1e-9 or tb[4] + SL.CLR_REMOVE <= bay[1] + 1e-9
        assert apart_x or apart_y


def test_b_fields_meet_the_open_area_minimums():
    """Task 4 (controller ruling 3): B's intake on the front, the outlet on the SEN66's side wall and the rear."""
    b = SL.layout_b()
    assert SL.open_area(b, "intake") >= 154.5 and SL.open_area(b, "outlet") >= 296.0
    assert {f for k, f, _ in b.openings if k == "intake"} == {"front"}
    assert {f for k, f, _ in b.openings if k == "outlet"} == {"left", "rear"}


# --- Task 5b: the hole fields as whole aligned blocks ----------------------------------------------------

def _models():
    """Model A's whole blocks (model B's revision 1 cuts Task 1's hex bands instead, `shape_layout_b1.bands`:
    test_b_bands_as_planned here, hole for hole in test_airq_mini_b)."""
    import airq_mini_a as MA
    return [(MA, MA.build())]


MODELS = _models()


def _rows(q):
    """The holes `hex_grid` cuts in a piece (u0, u1, z0, z1), as rows (lists of u, from the piece's corner)."""
    f = SL._form()
    pts = SS.hex_grid(q[1] - q[0], q[3] - q[2], f["hole_d"], f["hole_pitch"])
    zs = sorted({round(p[1], 6) for p in pts})
    return [sorted(p[0] for p in pts if abs(p[1] - z) < 1e-6) for z in zs]


def _holes(q):
    f = SL._form()
    return [(q[0] + du, q[2] + dv) for du, dv in SS.hex_grid(q[1] - q[0], q[3] - q[2], f["hole_d"], f["hole_pitch"])]


@pytest.mark.parametrize("model", MODELS, ids=["a"])
def test_every_field_piece_is_a_whole_block(model):
    """Task 5b: every piece is one whole symmetric hex block, at least 3 rows by 3 columns: the long rows hold C holes,
    the short rows C - 1 centred between them, no stray hole and no partial row; and the piece's box is the holes'
    extent (its probe and its neighbours stay tight)."""
    M, s = model
    f = SL._form()
    d, p, rp = f["hole_d"], f["hole_pitch"], f["hole_pitch"] * SS.ROW_K
    for kind, face, q in M._field_pieces(s):
        rows = _rows(q)
        n = [len(r) for r in rows]
        c = n[0]
        assert len(rows) >= 3 and c >= 3, (kind, face, q, n)
        assert n == [c if i % 2 == 0 else c - 1 for i in range(len(n))], (kind, face, q, n)
        assert rows[1][0] - rows[0][0] == pytest.approx(p / 2)
        assert 0.0 <= (q[1] - q[0]) - (d + (c - 1) * p) < 0.01
        assert 0.0 <= (q[3] - q[2]) - (d + (len(n) - 1) * rp) < 0.01


@pytest.mark.parametrize("model", MODELS, ids=["a"])
def test_field_pieces_clear_every_label_by_web(model):
    """Task 5b: the labels are keep-outs of the layout (its label boxes are the model's), and no piece comes within WEB
    of one."""
    M, s = model
    labels = M.face_features(s)["front"][3:5]
    kos = SL.keepouts(M.LAYOUT)
    assert [SL._face_uz("front", kos[f"face_label_{k}"]) for k in ("co2", "pm")] == [pytest.approx(o, abs=1e-3) for o in labels]
    for kind, face, q in M._field_pieces(s):
        if face != "front":
            continue
        for o in labels:
            assert (q[1] <= o[0] - SL.WEB + 1e-9 or o[1] + SL.WEB <= q[0] + 1e-9
                    or q[3] <= o[2] - SL.WEB + 1e-9 or o[3] + SL.WEB <= q[2] + 1e-9), (kind, q, o)


@pytest.mark.parametrize("model", MODELS, ids=["a"])
def test_pieces_on_a_face_share_the_lattice_and_their_top_row(model):
    """Task 5b: the pieces of a field on one face sit on one hex lattice (the same pitch phase: any two holes a lattice
    vector apart) and side by side share their top row."""
    M, s = model
    f = SL._form()
    p, rp = f["hole_pitch"], f["hole_pitch"] * SS.ROW_K
    by_face = {}
    for kind, face, q in M._field_pieces(s):
        by_face.setdefault((kind, face), []).append(q)
    for (kind, face), qs in by_face.items():
        holes = [h for q in qs for h in _holes(q)]
        u0, z0 = holes[0]
        for u, z in holes:
            k = (z - z0) / rp
            assert k == pytest.approx(round(k), abs=1e-3), (kind, face)
            j = (u - u0) / p - (0.5 if round(k) % 2 else 0.0)
            assert j == pytest.approx(round(j), abs=1e-3), (kind, face)
        tops = {round(max(h[1] for h in _holes(q)), 3) for q in qs}
        assert len(tops) == 1, (kind, face, tops)


def test_a_intake_on_the_left_wall_and_a_quiet_front():
    """Controller ruling (Task 5b, option 1): A's intake is one whole block on its left wall (beside the tongue's passage
    and the SEN66's inlet end); its front has no holes; the outlet (rear and right) keeps a margin over the minimum."""
    a = SL.layout_a()
    assert a.intake_face == "left"
    ins, outs = SL.openings_of(a, "intake"), SL.openings_of(a, "outlet")
    assert len(ins) == 1 and {f for k, f, _ in a.openings if k == "intake"} == {"left"}
    assert not [k for k, f, _ in a.openings if f == "front" and k in ("intake", "outlet")]
    assert SL.open_area(a, "intake") >= 154.5
    assert SL.open_area(a, "outlet") >= 310.0
    assert min(b[2] for b in ins + outs) >= SL.OPEN_MIN


def test_b_bands_as_planned():
    """Mini B revision 1 (Task 4; was Task 5b's blocks): B cuts Task 1's bands, one piece per face: the intake on the
    front (30 holes) and the right wall (26), the outlet on the left wall (51) and the base's back wall (45)."""
    import airq_mini_b as MB
    import shape_layout_b1 as L1
    s = MB.build()
    lay = L1.layout_b1()
    assert [(k, f, q) for k, f, q in MB._field_pieces(s)] == [(k, f, q) for k, ps in L1.bands(lay).items() for f, q in ps]
    got = sorted((k, f, len(hs)) for k, ps in L1.band_centres(lay).items() for f, hs in ps)
    assert got == sorted([("intake", "front", 30), ("intake", "right", 26), ("outlet", "left", 51), ("outlet", "rear", 45)])


def test_a_blocks_as_planned():
    """Task 5b (controller ruling): A's intake 5 x 10 on the left wall, its outlet 7 x 7 on the rear and 7 x 10 on the
    right wall (rows x long-row holes), as the README's table gives them."""
    import airq_mini_a as MA
    s = MA.build()
    got = sorted((k, f, len(_rows(q)), len(_rows(q)[0])) for k, f, q in MA._field_pieces(s))
    assert got == sorted([("intake", "left", 5, 10), ("outlet", "rear", 7, 7), ("outlet", "right", 7, 10)])
