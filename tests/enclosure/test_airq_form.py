"""airq_form: the airQ in mini B's form (docs/superpowers/specs/2026-12-20-airq-rework-design.md, "Form"; Global
Constraints "Form" and "Colours"). Pure Python on the built script; the build's own run shows the fillets succeed."""
import math

import pytest

import airq
import airq_check
import airq_face as F

S = airq.build()
V = S.v
CMDS = S.to_dict()["commands"]


def _feature(name):
    for c in CMDS:
        if isinstance(c.get("params"), dict) and c["params"].get("name") == name:
            return c
    raise KeyError(name)


def test_rounds_and_facet():
    assert (V("r_plan"), V("r_top"), V("r_crease")) == (3.0, 3.0, 4.0)
    assert V("r_top") <= V("r_plan")
    assert 0.4 <= V("plate_facet") <= 0.6 and V("reveal") == 0.6
    for name in ("Hood plan fillet", "Hood top fillet", "Face rim fillet", "Crease fillet", "Base plan front fillet",
                 "Base plan rear fillet", "Base form plan fillet", "Base form top fillet", "Window round"):
        assert _feature(name)["command"] == "solid.fillet", name
    # each plate-side round turns 45 deg and leaves plate_facet of its bevel at the plate
    assert V("face_bevel") == pytest.approx(V("plate_facet") + V("r_plan") * (1 - 2 ** 0.5 / 2))
    assert V("win_bevel") <= V("bezel")
    # the crease's facet: 45 deg to the face, and after its round into the top plate_facet of it is left at the plate
    turn = math.radians(45) - V("tilt_deg")
    left = V("crease_l") - V("r_crease") * math.tan(turn / 2)
    assert left * math.sin(math.radians(45)) == pytest.approx(V("plate_facet"))
    # the facet's two ends: on the face, and on the top plane
    p0 = (V("y_top - crease_a * sin_t"), V("H - crease_a * cos_t"))
    q = (p0[0] + V("crease_l") * math.cos(turn), p0[1] + V("crease_l") * math.sin(turn))
    assert q == pytest.approx((V("crease_fy"), V("H")))


def test_face_round_leaves_the_bezel_over_the_pocket():
    """The panel pocket reaches the inner side wall behind the bezel: the face's side bevel must leave >= 1.0 over its
    corner (the thinnest line through the corner, (wall + bezel - face_bevel) / sqrt 2)."""
    assert V("pocket_x0") == pytest.approx(-V("inner_x"))
    assert (V("wall") + V("bezel") - V("face_bevel")) / math.sqrt(2) >= 1.0 - 1e-9
    assert V("r_plan") >= 3.0


def test_plan_rounds_leave_the_wall_over_sharp_inside_corners():
    """The inside corners stay sharp (the parts reach them); the plan round over one leaves >= 1.2 (three lines)."""
    assert V("wall") * math.sqrt(2) - V("r_plan") * (math.sqrt(2) - 1) >= 1.2
    assert V("wrap_d") >= V("r_plan") + 0.5


def test_no_chamfer_on_visible_edges():
    chamfers = [c["params"]["name"] for c in CMDS if c["command"] == "solid.chamfer"
                and c["params"].get("body") in ("shell", "base", "face_env", "base_env")]
    assert chamfers and set(chamfers) <= set(airq.HIDDEN_CHAMFERS), set(chamfers) - set(airq.HIDDEN_CHAMFERS)
    assert all(len(r) > 20 for r in airq.HIDDEN_CHAMFERS.values())
    assert "Edge chamfers" not in S.features and "Window chamfer" not in S.features


def test_crease_has_no_straight_path():
    """No straight line through the parting line over the lip: the lap rib is in every ray's way."""
    length, _ = airq_check.light_paths(S)["crease_front"]
    assert length >= 1.2
    assert V("lap_y0") >= 0.4 - 1e-9                                   # the lip's outer edge keeps 0.4
    assert V("lap_y0 + crease_gap + (lap_h - crease_gap) * tan(lap_tilt)") < V("wall")


def test_dot_is_black_and_flush():
    assert "dot" in S.bodies and airq.COLOURS["dot"] == "black"
    assert _feature("Dot outline")["params"]["offset"] == F.toff("0")


def test_colours_are_the_three_filaments():
    assert set(airq.COLOURS) >= set(airq.PRINT_PARTS)
    assert set(airq.COLOURS.values()) <= {"avocado", "black", "clear"}
    assert airq.COLOURS["shell"] == airq.COLOURS["base"] == "avocado" and airq.COLOURS["zone_wall"] == "black"


def test_corner_rounds_lie_on_one_part():
    """The base wraps round its four corners, so each plan round is on the base; the hood's side walls end on the
    flats behind them (their datum at the rear)."""
    for name in ("Front wrap L", "Front wrap R", "Rear wrap L", "Rear wrap R", "Front wrap seat L", "Rear wrap seat R"):
        assert name in S.features
    assert V("wrap_d") >= V("r_plan") + 0.5
    assert V("hood_wall_y0") == pytest.approx(V("wrap_d + clr_remove"))
    assert V("hood_wall_y1") == pytest.approx(V("D - wrap_d - clr_remove"))
