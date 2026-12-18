"""The airQ mini shape study's layouts (enclosure/src/shape_layout.py): where the main board, the tongue and
the SEN66 sit in models A and B, and how B's candidate is chosen. Pure Python, CI included."""
import pytest
import shape_layout as SL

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
        f = SL.case_features(lay.W, lay.D, lay.H, lay.snap_sides)
        for feat in (f["shell"][side], f["base"][side]):
            assert all(strip[i] <= feat[i] and feat[i + 3] <= strip[i + 3] for i in range(3))
