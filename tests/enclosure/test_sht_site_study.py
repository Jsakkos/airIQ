"""The SHT45-on-the-main-board site study (enclosure/src/sht_site_study.py; simplification brief,
option A). Fast tests (pure Python): they pin the study's conclusions, so a change to the board's
placement, the enclosures or their keep-outs that changes a conclusion fails here.
"""
import pytest

import sht_site_study as S


@pytest.fixture(scope="module")
def study():
    return S.study()


def test_only_the_front_left_corner_keeps_the_heat_rule(study):
    for model in ("airq", "mini"):
        ok = {c for c, r in study[model].items() if r["heat_ok"]}
        assert ok == {"front-left"}, model
        fl = study[model]["front-left"]
        assert fl["to_U2"] >= S.HEAT_RULE and fl["to_U3"] >= S.HEAT_RULE
        assert study[model]["rear-left"]["to_U2"] < S.HEAT_RULE       # the buck is 14.9 away
        assert study[model]["front-right"]["to_U3"] < S.HEAT_RULE     # the module is 4.0 away


def test_airq_front_left_has_no_room_air_vent(study):
    """In the airQ the front-left island is boxed in: the panel and the FFC in front, the cables'
    route to the left, the board itself to the right and rear, and a chimney up meets the face
    stack at the top wall. Under it is the SEN66, not the intake stream."""
    fl = study["airq"]["front-left"]
    assert S.open_vents(fl) == []
    assert "ko_route" in fl["vents"]["left"]["blocked_by"]
    assert {"panel", "ffc_and_adapter"} <= set(fl["vents"]["front"]["blocked_by"])
    assert fl["vents"]["top"]["blocked_by"]
    assert fl["below"].startswith("SEN66") and fl["strip"][1].startswith("SEN66")


def test_mini_front_left_has_vents_and_the_intake_passage_beside_it(study):
    """In the mini the island is 5.7 from the left wall, over a strip whose underside is the
    intake passage (the tongue's place today), and the face left of the CO2 band is free."""
    fl = study["mini"]["front-left"]
    assert set(S.open_vents(fl)) == {"left", "front", "top"}
    width, under = fl["strip"]
    assert width == pytest.approx(5.7, abs=0.05) and under.startswith("intake")
    x0, x1 = fl["vents"]["front"]["free_x_beside_band"]
    assert x1 - x0 >= 8.0
