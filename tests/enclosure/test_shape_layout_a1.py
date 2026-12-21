"""Mini A revision's layout (enclosure/src/shape_layout_a1.py). Spec:
docs/superpowers/specs/2026-12-20-mini-a-revision-design.md; plan: docs/superpowers/plans/2026-12-20-mini-a-revision.md,
Task 1."""
import math

import pytest

import board_sources as B
import shape_layout as SL
import shape_layout_a1 as A1

L = A1.layout_a1()
A = SL.layout_a()
D_HOLE = 2.2


def _ax():
    return A1.axis(L)


def test_case_size():
    assert L.W == pytest.approx(A.W + 4.0)
    assert L.D == pytest.approx(A1.board_y1(L) + 12.0 + 0.2)
    assert L.D == pytest.approx(45.3, abs=0.01)
    assert L.H == pytest.approx(_ax()[1] + 3.5 + 0.2 + 4.0)
    assert L.H == pytest.approx(38.48, abs=0.01)
    assert L.r_plan == 6.0


def test_flexure_fits_the_flat():
    sw_x = L.board_at[0] + B.MAIN["button"]["actuator_center_x"]
    # the rod's half (1.0), the beam's end past it (0.5), the slot (0.5), the slot's margin to the round (0.5)
    assert sw_x + 1.0 + 0.5 + 0.5 + 0.5 <= L.W - 6.0 + 1e-9


def test_board_and_tongue_poses_are_a():
    assert L.board_at == A.board_at and L.board_rot == A.board_rot
    assert L.tongue_at == A.tongue_at and L.tongue_rot == A.tongue_rot


def test_sen66_keeps_the_port_gap():
    port_face = SL.part_boxes(L)["sen66"][4]
    assert A1.drop_box(L)[1] - port_face >= 4.45 - 1e-9
    assert L.sen_at[0] == A.sen_at[0] and L.sen_at[2] == A.sen_at[2]


def test_slack_bay_in_front_of_the_cradle():
    bay, sen = L.slack_bay, SL.part_boxes(L)["sen66"]
    assert bay[4] <= sen[1] - 0.5 - 0.15 - 1.2 + 1e-9
    assert bay[4] - bay[1] >= 5.0
    assert bay[5] == SL.OPEN_MIN


def test_gh_path_starts_at_the_moved_plug():
    gh = dict(L.paths)["gh"]
    plug = SL.apply(L.sen_rot, L.sen_at, SL.sen_local()["end"])
    assert gh[0] == pytest.approx(plug)
    assert gh[-1] == pytest.approx(dict(A.paths)["gh"][-1])      # J2 does not move


def test_plug_envelope_is_parametric(monkeypatch):
    base = (A1.head_box(L), A1.drop_box(L), A1.step_box(L), A1.cable_path(L))
    monkeypatch.setitem(A1.PLUG_A, "plug_down", 20.0)
    monkeypatch.setitem(A1.PLUG_A, "plug_up", 3.0)
    monkeypatch.setitem(A1.PLUG_A, "plug_w", 13.0)
    head, drop, step, cable = A1.head_box(L), A1.drop_box(L), A1.step_box(L), A1.cable_path(L)
    assert head[0] == pytest.approx(base[0][0] - 0.25) and head[3] == pytest.approx(base[0][3] + 0.25)
    assert head[5] == pytest.approx(base[0][5] - 0.5)
    assert drop[2] == pytest.approx(base[1][2] + 4.0)
    assert step[5] == pytest.approx(base[2][5] - 0.5) and step[0] == pytest.approx(base[2][0] - 0.25)
    assert cable[0][5] == pytest.approx(base[3][0][5] + 4.0)


def test_well_and_step_on_the_back():
    head, drop, step = A1.head_box(L), A1.drop_box(L), A1.step_box(L)
    x, z = _ax()
    assert head[0] == pytest.approx(x - 12.5 / 2 - 0.2) and head[3] == pytest.approx(x + 12.5 / 2 + 0.2)
    assert head[1] == pytest.approx(A1.board_y1(L)) and head[4] == L.D
    assert head[2] == pytest.approx(z - 3.5 - 0.2) and head[5] == pytest.approx(z + 3.5 + 0.2)
    assert drop[1] == pytest.approx(A1.board_y1(L) + 12.0 - 7.5 - 0.2) and drop[4] == L.D
    assert drop[2] == pytest.approx(z - 24.0 - 0.2)
    assert head[5] > A1.panel(L)[3]                                  # the step exists
    assert step[5] == pytest.approx(head[5]) and step[2] == pytest.approx(A1.panel(L)[3])
    assert step[0] == pytest.approx(head[0] - 1.8) and step[3] == pytest.approx(head[3] + 1.8)
    assert head[5] <= L.H - 4.0 + 1e-9                               # the opening stays under the back-top round


def test_cable_path_down_the_back():
    run, notch = A1.cable_path(L)
    w = 4.5 + 0.4
    assert run[3] - run[0] == pytest.approx(w) and (run[0] + run[3]) / 2 == pytest.approx(_ax()[0])
    assert run[4] == L.D and run[5] == pytest.approx(A1.drop_box(L)[2])
    assert notch[2] == 0.0


def _holes():
    return A1.band_centres(L)


def test_bands_faces():
    c = _holes()
    assert [f for f, _ in c["intake"]] == ["left"]
    assert sorted(f for f, _ in c["outlet"]) == ["rear", "right"]


def test_bands_above_10_mm_and_whole_rows():
    c = _holes()
    for kind in c:
        for face, hs in c[kind]:
            assert hs, (kind, face)
            assert min(z for _, z in hs) - D_HOLE / 2 >= SL.OPEN_MIN - 1e-9
    rows = {f: sorted({round(z, 6) for _, z in hs}) for f, hs in c["outlet"]}
    assert rows["right"] == rows["rear"]


def test_intake_under_the_plugs():
    ko = SL.keepouts(L)
    top = min(ko["plug_j2"][2], ko["plug_j4"][2]) - SL.WEB
    for _, hs in _holes()["intake"]:
        assert max(z for _, z in hs) + D_HOLE / 2 <= top + 1e-9
        assert min(u for u, _ in hs) - D_HOLE / 2 >= L.r_plan - 1e-9
        assert max(u for u, _ in hs) + D_HOLE / 2 <= L.D - L.r_plan + 1e-9


def test_rear_band_clear_of_the_well_and_channel():
    step, (run, _) = A1.step_box(L), A1.cable_path(L)
    rear = dict(_holes()["outlet"])["rear"]
    assert min(u for u, _ in rear) - D_HOLE / 2 >= max(step[3], run[3]) + SL.WEB - 1e-9
    assert max(u for u, _ in rear) + D_HOLE / 2 <= A1.panel(L)[1] + 1e-9


def test_open_areas():
    assert A1.open_area_a1(L, "intake") >= 155.0
    assert A1.open_area_a1(L, "outlet") >= 296.0


def test_intake_and_outlet_apart():
    c = _holes()
    world = {"left": lambda u, z: (0.0, u, z), "right": lambda u, z: (L.W, u, z), "rear": lambda u, z: (u, L.D, z)}
    gap = min(math.dist(world[f](u, z), world[g](v, y)) for f, hs in c["intake"] for u, z in hs
              for g, hv in c["outlet"] for v, y in hv)
    assert gap - D_HOLE >= SL.SEP_MIN


def test_openings_carry_the_bands_and_fixed():
    kinds = [k for k, _, _ in L.openings]
    assert kinds.count("intake") == 1 and kinds.count("outlet") == 2
    assert {"window_co2", "window_pm", "light", "usb"} <= set(kinds)
    usb = [b for k, f, b in L.openings if k == "usb"][0]
    assert usb[1] == usb[4] == L.D
