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


def _snap_script(tab_on):
    s = _s()
    for n, v in (("W", 60), ("D", 40), ("H", 40)):
        s.param(n, v, "smoke-test size")
    SS.shell_and_base(s, "W", "D", "H")
    SS.hand_snap(s, ("front", "rear"), tab_on=tab_on)
    return s


def test_hand_snap_on_the_base_is_the_same_cantilever():
    """Controller ruling (Task 3): tab_on "base" puts the tab and ridge on the base, the groove in the shell; the
    arm is snap_arm from the root (the rim's top) to the ridge's centre, so hand_snap_specs holds unchanged."""
    s = _snap_script("base")
    cmds = {c["params"]["name"]: c for c in s.commands if "name" in c["params"]}
    for side in ("front", "rear"):
        tab = cmds[f"Snap tab {side}"]["params"]
        assert tab["targets"] == ["base"] and tab["operation"] == "join"
        assert cmds[f"Snap ridge {side}"]["params"]["targets"] == ["base"]
        assert cmds[f"Snap groove {side}"]["params"]["targets"] == ["shell"]
        assert f"Snap pad {side}" not in s.features and f"Snap notch {side}" not in s.features
        assert f"Snap ledge {side}" not in s.features
        # the tab: snap_len wide, wall thick, clr_snap inside the skirt (in line with the rim)
        assert s.v(tab["width"]) == pytest.approx(s.v("wall"))
        assert s.v(tab["length"]) == pytest.approx(s.v("snap_len"))
    front = cmds["Snap tab front"]["params"]
    assert s.v(front["corner"][1]) == pytest.approx(s.v("wall + clr_snap"))
    ridges = [c["params"]["points"] for c in s.commands if c["command"] == "sketch.line" and len(c["params"]["points"]) == 5]
    assert len(ridges) == 4                       # a ridge and a groove per side
    root = s.v(SS.SNAP_ROOT)
    assert all(abs(s.v(p[2][1]) - root - s.v("snap_arm")) < 1e-9 for p in ridges)
    assert s.v(front["corner"][2]) < root < s.v(front["corner"][2]) + s.v(front["height"])
    assert SS.hand_snap_specs(s.v)["arm"] == s.v("snap_arm")
    # the ridge reaches snap_bump into the wall; the groove is snap_seat deeper than that
    tip = min(s.v(q[0]) for q in ridges[0])
    assert s.v("wall") - tip == pytest.approx(s.v("snap_bump"))
    assert s.bodies == ["shell", "base"]


def test_base_tab_flex_room():
    s = _snap_script("base")
    x0, y0, z0, x1, y1, z1 = (s.v(e) for e in SS.snap_flex_room(s, "front"))
    assert y0 == pytest.approx(s.v("2 * wall + clr_snap")) and y1 - y0 == pytest.approx(s.v("snap_bump + clr_snap"))
    assert x1 - x0 == pytest.approx(s.v("snap_len")) and z0 == pytest.approx(s.v(SS.SNAP_ROOT))
    _, ry0, _, _, ry1, _ = (s.v(e) for e in SS.snap_flex_room(s, "rear"))
    assert ry1 == pytest.approx(s.v("case_d - (2 * wall + clr_snap)"))


def test_hand_snap_default_is_still_the_shell_tab():
    s = _snap_script("shell")
    assert "Snap pad front" in s.features and "Snap ledge rear" in s.features
    with pytest.raises(ValueError):
        _snap_script("lid")


def test_flexure_specs_follow_the_beam_width():
    s = _s()
    for n, v in (("sw_travel", 0.2), ("sw_force", 1.6), ("flex_stop", 0.34), ("flex_w", 4.0)):
        s.param(n, v, "smoke-test value", unit="" if n == "sw_force" else "mm")
    sp = SS.flexure_specs(s.v)
    k = 3 * 2000.0 * (4.0 * s.v("flex_t") ** 3 / 12) / s.v("flex_len") ** 3
    assert sp["k_n_per_mm"] == pytest.approx(k)
    assert sp["push_n"] == pytest.approx(k * (s.v("flex_gap") + 0.2) + 1.6)
    assert sp["over"] == pytest.approx(0.34 - s.v("flex_gap") - 0.2)


def _stub_of(mod, drop=(), **over):
    """A stand-in for a model module: its attributes, less `drop`, with `over` replacing some."""
    import types
    attrs = {k: v for k, v in vars(mod).items() if not k.startswith("__") and k not in drop}
    return types.SimpleNamespace(**{**attrs, **over})


def test_contract_faults_name_what_a_model_misses():
    """Final review: shape_study_check.contract_faults must report a broken model, not only pass a whole one."""
    import airq_mini_a as MA
    import shape_study_check as C
    assert C.contract_faults(_stub_of(MA)) == []
    assert C.contract_faults(_stub_of(MA, drop=("REFS",))) == ["missing REFS"]
    short = _stub_of(MA, opening_probes=lambda s: [o[:3] for o in MA.opening_probes(s)])
    assert C.contract_faults(short) == ["opening_probes: (probe, kind, expected or None, depth) tuples"]
    no_intake = _stub_of(MA, opening_probes=lambda s: [o for o in MA.opening_probes(s) if o[1] != "intake"])
    assert C.contract_faults(no_intake) == ["opening_probes lack kind intake"]
