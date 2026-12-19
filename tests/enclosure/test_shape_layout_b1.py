"""Mini B revision 1's layout (enclosure/src/shape_layout_b1.py): the size, the plug well and cable path on the back
face, and the two hole bands. Pure Python, CI included."""
import math

import pytest

import clearances as CL
import shape_layout as SL
import shape_layout_b1 as L1

PITCH, HOLE_D = 3.5, 2.2
ROW_PITCH = PITCH * math.sqrt(3) / 2
R = HOLE_D / 2
APPROX = dict(abs=1e-6)


@pytest.fixture
def lay():
    L1.layout_b1.cache_clear()
    yield L1.layout_b1()
    L1.layout_b1.cache_clear()


def _board_y1(lay):
    return SL.part_boxes(lay)["board"][4]


def _axis(lay):
    u = SL.place(lay.board_rot, lay.board_at, SL.usb_local(1.0, 1.0))
    return (u[0] + u[3]) / 2, (u[2] + u[5]) / 2


def _pt(lay, face, u, z):
    return {"front": (u, 0.0, z), "rear": (u, lay.D, z), "left": (0.0, u, z), "right": (lay.W, u, z)}[face]


def _flat(lay, face):
    n = lay.W if face in ("front", "rear") else lay.D
    return lay.r_plan, n - lay.r_plan


def _holes(lay):
    """{kind: [(face, u, z, world point)]}"""
    out = {}
    for kind, pieces in L1.band_centres(lay).items():
        out[kind] = [(f, u, z, _pt(lay, f, u, z)) for f, hs in pieces for u, z in hs]
    return out


def _fixed(lay, *kinds):
    return [(k, f, b) for k, f, b in lay.openings if k in kinds]


def test_size_grows_right_and_back(lay):
    b = SL.layout_b()
    assert lay.W == pytest.approx(b.W + 5.0)
    assert lay.D == pytest.approx(_board_y1(lay) + 12.0 + CL.CLR_REMOVE)
    assert lay.H == pytest.approx(b.H)
    assert lay.r_plan == 6.0 and lay.snap_sides == ()
    for k in ("board_rot", "board_at", "sen_rot", "sen_at", "tongue_rot", "tongue_at"):
        assert getattr(lay, k) == getattr(b, k)


def test_plug_envelope_is_parametric(lay, monkeypatch):
    w0, d0 = L1.well_box(lay), lay.D
    monkeypatch.setitem(L1.PLUG, "plug_out", 13.0)
    L1.layout_b1.cache_clear()
    big = L1.layout_b1()
    wb = L1.well_box(big)
    assert big.D == pytest.approx(d0 + 1.0)
    assert (wb[4] - wb[1]) == pytest.approx((w0[4] - w0[1]) + 1.0)
    assert wb[4] == pytest.approx(big.D)
    L1.layout_b1.cache_clear()


def test_well_on_the_back_panel(lay):
    wb, pn = L1.well_box(lay), L1.panel(lay)
    ax, az = _axis(lay)
    assert pn[0] + SL.WEB <= wb[0]
    assert wb[3] + 1.0 <= pn[1]            # the right of the well keeps 1.1 of panel (see the strict xfail below)
    for pb in SL.part_boxes(lay).values():
        assert not SL.overlaps(wb, pb)
    assert (wb[0] + wb[3]) / 2 == pytest.approx(ax)
    c = CL.CLR_REMOVE
    assert wb[2] == pytest.approx(az - 24.0 - c) and wb[5] == pytest.approx(az + 7.0 + c)
    assert wb[3] - wb[0] == pytest.approx(7.5 + 2 * c)
    assert wb[1] == pytest.approx(_board_y1(lay)) and wb[4] == pytest.approx(lay.D)
    assert pn == pytest.approx((L1.FORM["r_plan"] + L1.FORM["frame_lip"], lay.W - 7.0, 0.6, lay.H - 4.0 - 1.0))


@pytest.mark.xfail(strict=True, reason="brief's numbers leave 1.1 mm, not WEB 1.2, between the well and the panel's +x "
                                       "end (W = layout_b.W + 5, r_plan 6, frame_lip 1, plug_w 7.5): controller to decide")
def test_well_keeps_web_to_the_panel_edge(lay):
    assert L1.well_box(lay)[3] + SL.WEB <= L1.panel(lay)[1]


def test_straight_overmold_passes(lay):
    ax, az = _axis(lay)
    c = CL.CLR_REMOVE
    # the 12.1 x 6.5 overmold turned (6.5 along x, 12.1 along z), grown by clr_remove: (x0, x1, z0, z1)
    ov = (ax - 3.25 - c, ax + 3.25 + c, az - 6.05 - c, az + 6.05 + c)
    wb = L1.well_box(lay)
    well = (wb[0], wb[3], wb[2], wb[5])
    usb = next(b for k, f, b in lay.openings if k == "usb")
    opening = (usb[0], usb[3], usb[2], usb[5])
    assert opening[0] <= ov[0] + 1e-9 and ov[1] <= opening[1] + 1e-9           # J1's opening takes it exactly
    # every corner of the section lies in the well's section or the opening's
    for x in ov[:2]:
        for z in ov[2:]:
            assert any(s[0] - 1e-9 <= x <= s[1] + 1e-9 and s[2] - 1e-9 <= z <= s[3] + 1e-9 for s in (well, opening))


def test_cable_reaches_the_shelf(lay):
    path, wb = L1.cable_path(lay), L1.well_box(lay)
    need = 4.5 + 2 * CL.CLR_REMOVE
    assert max(b[5] for b in path) == pytest.approx(wb[2]) and min(b[2] for b in path) == pytest.approx(0.0)
    order = sorted(path, key=lambda b: -b[5])
    for a, b in zip(order, order[1:]):                         # each box meets the next going down
        assert b[5] == pytest.approx(a[2]) or b[5] > a[2] - 1e-9
    for b in path:
        assert min(b[3] - b[0], b[4] - b[1], b[5] - b[2]) >= need - 1e-9
        assert b[4] <= lay.D + 1e-9
        for k, pb in SL.part_boxes(lay).items():
            assert not SL.overlaps(b, pb), k
    for face, (u0, u1, z0, z1) in L1.bands(lay)["outlet"]:
        pb = SL._opening("outlet", face, lay.W, lay.D, u0, u1, z0, z1)[2]
        for b in path:
            assert SL.box_gap(b, pb) >= SL.WEB - 1e-9


def test_bands_are_whole_matching_rows(lay):
    for kind, pieces in L1.bands(lay).items():
        rows = [L1.band_rows(z0, z1) for _, (_, _, z0, z1) in pieces]
        assert len(pieces) == 2 and all(r == pytest.approx(rows[0]) for r in rows) and len(rows[0]) >= 3
    for kind, pieces in L1.band_centres(lay).items():
        rows = L1.band_rows(*(lambda b: (b[0][1][2], b[0][1][3]))(L1.bands(lay)[kind]))
        for face, hs in pieces:
            n_flat = lay.W if face in ("front", "rear") else lay.D
            lo, hi = lay.r_plan, n_flat - lay.r_plan
            if face == "rear":
                pn, wb = L1.panel(lay), L1.well_box(lay)
                lo, hi = pn[0], wb[0] - SL.WEB                 # the panel left of the well
            for u, z in hs:
                assert any(abs(z - r) < 1e-6 for r in rows)
                assert lo - 1e-6 <= u - R and u + R <= hi + 1e-6        # whole circle on the flat
                assert z + R <= lay.H - L1.FORM["r_top"] + 1e-6
            us = [u for u, _ in hs]
            assert (min(us) + max(us)) / 2 == pytest.approx((lo + hi) / 2, abs=0.01)


def test_intake_band_wraps_front_right(lay):
    br = L1.bands(lay)["intake"]
    assert {f for f, _ in br} == {"front", "right"}
    wins = _fixed(lay, "window_co2", "window_pm")
    top = max(b[5] for _, _, b in wins)
    for _, (u0, u1, z0, z1) in br:
        assert z0 >= top + SL.WEB - 1e-9 and z1 <= lay.H - L1.FORM["r_top"] + 1e-9
    light = next(b for k, f, b in lay.openings if k == "light")
    rows = L1.band_rows(br[0][1][2], br[0][1][3])
    assert abs((light[2] + light[5]) / 2 - rows[0]) <= R + 1e-9        # the window sits in the lowest row
    lo, hi = br[0][1][2], br[0][1][3]
    assert lo <= light[5] and light[2] <= hi
    for f, u, z, _ in _holes(lay)["intake"]:
        if f == "front":
            du = max(light[0] - u, 0.0, u - light[3])
            dz = max(light[2] - z, 0.0, z - light[5])
            assert math.hypot(du, dz) >= R + SL.WEB - 1e-9


def test_outlet_band_wraps_left_back(lay):
    br = L1.bands(lay)["outlet"]
    assert {f for f, _ in br} == {"left", "rear"}
    pn, wb, path = L1.panel(lay), L1.well_box(lay), L1.cable_path(lay)
    usb = next(b for k, f, b in lay.openings if k == "usb")
    for face, (u0, u1, z0, z1) in br:
        assert z0 >= SL.OPEN_MIN - 1e-9
        if face == "rear":
            assert pn[0] <= u0 and u1 <= pn[1] and pn[2] <= z0 and z1 <= pn[3]
            assert u1 + SL.WEB <= wb[0] + 1e-9 and u1 + SL.WEB <= usb[0] + 1e-9
            assert all(u1 + SL.WEB <= b[0] + 1e-9 for b in path)


def test_band_areas(lay):
    assert L1.open_area_b1(lay, "intake") >= 155.0
    assert L1.open_area_b1(lay, "outlet") >= 296.0


def test_air_rules(lay):
    ins, outs = L1.bands(lay)["intake"], L1.bands(lay)["outlet"]
    assert not {f for f, _ in ins} & {f for f, _ in outs}
    h = _holes(lay)
    pts = lambda p: p + p                                      # a point as a zero-size box
    sep = min(SL.box_gap(pts(a[3]), pts(b[3])) for a in h["intake"] for b in h["outlet"])
    assert sep >= SL.SEP_MIN
    assert min(z for _, _, z, _ in h["intake"] + h["outlet"]) - R >= SL.OPEN_MIN - 1e-9
    assert min(o[2][2] for o in lay.openings) >= SL.OPEN_MIN - 1e-9


def test_openings_hold_the_band_pieces_and_fixed_ones(lay):
    kinds = [k for k, _, _ in lay.openings]
    assert kinds.count("intake") == 2 and kinds.count("outlet") == 2
    for k in ("window_co2", "window_pm", "light", "usb"):
        assert kinds.count(k) == 1
    assert next(b for k, f, b in lay.openings if k == "usb")[1] == pytest.approx(lay.D)


def test_layout_b_unchanged():
    b = SL.layout_b()
    assert (b.W, b.D, b.H, b.r_plan) == pytest.approx((45.98, 41.09, 75.6, 3.0))
    got = tuple((k, f, tuple(round(x, 4) for x in bx)) for k, f, bx in b.openings)
    assert got == (
        ("intake", "front", (4.13, 0.0, 48.9779, 16.832, 0.0, 72.3975)),
        ("intake", "front", (25.13, 0.0, 55.04, 34.332, 0.0, 72.3975)),
        ("outlet", "left", (0.0, 4.47, 10.0, 0.0, 24.172, 27.3574)),
        ("outlet", "left", (0.0, 27.22, 19.0933, 0.0, 36.422, 27.3574)),
        ("outlet", "rear", (3.45, 41.09, 10.0, 26.652, 41.09, 27.3574)),
        ("window_co2", "front", (37.1, 0.0, 40.55, 39.6, 0.0, 61.05)),
        ("window_pm", "front", (37.1, 0.0, 13.25, 39.6, 0.0, 33.75)),
        ("light", "front", (20.35, 0.0, 61.55, 22.35, 0.0, 63.55)),
        ("usb", "rear", (35.48, 41.09, 43.5, 42.38, 41.09, 56.0)))
