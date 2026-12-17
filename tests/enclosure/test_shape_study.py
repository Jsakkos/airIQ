import math, pytest
import shape_study as SS
from sclib import Script

def _s():
    s = Script("t"); SS.form_params(s); return s

def test_hex_grid_holes_inside_and_packed():
    pts = SS.hex_grid(30.0, 10.0)
    assert all(1.1 <= u <= 28.9 and 1.1 <= v <= 8.9 for u, v in pts)
    for i, a in enumerate(pts):
        for b in pts[i + 1:]:
            assert math.dist(a, b) >= 3.5 - 1e-9

def test_field_area():
    assert SS.field_area(41) == pytest.approx(155.86, abs=0.01)   # 41 holes meet the 154.5 intake

def test_hand_snap_is_hand_openable():
    sp = SS.hand_snap_specs(_s().v)
    assert sp["strain"] <= 0.010                 # 20+ cycles (half snapfit.STRAIN_MAX)
    assert 10.0 <= sp["release_n"] <= 40.0       # a hand pull, both sides together
    assert sp["hold_n"] >= 10.0                  # carried by the shell without dropping the base

def test_divider_is_opaque():
    assert SS.divider_ok(_s().v)

def test_form_params_are_named_and_commented():
    s = _s()
    for n in ("r_plan", "r_top", "bed_chamfer", "reveal", "rim_h", "snap_len", "snap_bump", "skirt_free",
              "hole_d", "hole_pitch", "win_h", "win_len", "win_gap", "lg_gap", "label_h", "label_depth", "clr_snap", "wall"):
        assert n in s.params and s.params[n].comment

def test_geometry_helpers_emit_named_features():
    s = _s()
    for n, v in (("W", 60), ("D", 40), ("H", 40), ("fx", 10), ("fz", 10)):
        s.param(n, v, "smoke-test size")
    SS.shell_and_base(s, "W", "D", "H")
    n_holes = SS.hole_field(s, "intake", "left", "10", "40", "10", "20", "shell")
    assert n_holes == len(SS.hex_grid(30.0, 10.0))
    SS.clear_window(s, "co2", "fx", "fz", "win_len", "win_h", "wall + 1", vertical=False)
    SS.hand_snap(s, ("left", "right"))
    assert s.bodies == ["shell", "base", "window_co2"]
    names = [c["params"]["name"] for c in s.commands if "name" in c["params"] and c["command"] != "parameters.add"]
    assert len(names) == len(set(names))
    assert s.to_dict()["commands"]

def test_hand_snap_tabs_are_free_cantilevers():
    s = _s()
    for n, v in (("W", 60), ("D", 40), ("H", 40)):
        s.param(n, v, "smoke-test size")
    SS.shell_and_base(s, "W", "D", "H")
    SS.hand_snap(s, ("left", "right"))
    assert s.v("snap_gap") >= s.v("clr_remove") + s.v("snap_bump")
    cmds = {c["params"]["name"]: c["params"] for c in s.commands if "name" in c["params"]}
    for side in ("left", "right"):
        assert f"Snap tab {side}" in s.features
        assert "snap_arm" in cmds[f"Snap tab {side}"]["height"]
    # the ridge's centre (the 3rd point of each 5-point outline) is snap_arm below the ledge's underside (the root)
    root_z = s.v(cmds["Snap ledge left"]["corner"][2])
    tips = [s.v(c["params"]["points"][2][1]) for c in s.commands
            if c["command"] == "sketch.line" and len(c["params"]["points"]) == 5]
    assert len(tips) == 4
    assert all(abs((root_z - z) - s.v("snap_arm")) < 1e-9 for z in tips)
    assert SS.hand_snap_specs(s.v)["arm"] == s.v("snap_arm")
    assert s.bodies == ["shell", "base"]
