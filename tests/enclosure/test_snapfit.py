"""The fastener-free variants (airq-snap, airq-mini-snap): docs/superpowers/specs/2026-12-15-fastener-free-enclosure-design.md.

Fast tests: the default builds are unchanged (golden hashes), the variants carry no screw feature,
and the joints' spring arithmetic (strain, finger force, the catches' draw and hold). SolidCraft
tests (skipped without solidcraft-cli) build and export the variants and run the check design on
them (no interference with the references, the air paths and the gaskets as the screwed design's).
"""
import hashlib
import math
import json
import re

import pytest

import airq
import airq_mini

# sha256 of the default scripts at the commit before the variant (0675737): the flag must not change them
GOLDEN = {"airq": "fa9af47aaaf65fe91572679cb68b427a692bd44c20a68dec14148c1026ba551e",
          "airq_mini": "26ad062214583aad46cf03d6e7881fa7684fba7fe83920f6af35f6b981041f72"}
FORBIDDEN = re.compile(r"^(Insert boss|Insert hole|Rear insert|Screw hole|Screw head|Rear screw|Standoff \S+ pilot|"
                       r"Zone wall pilot|SFA40 screw|SFA40 hold-down \d+ pilot)")
MODS = [airq, airq_mini]


def script_hash(mod, **kw) -> str:
    return hashlib.sha256(json.dumps(mod.build(**kw).to_dict(), sort_keys=True).encode()).hexdigest()


def feature_names(s) -> list[str]:
    return [c["params"]["name"] for c in s.to_dict()["commands"] if isinstance(c.get("params"), dict) and "name" in c["params"]]


@pytest.mark.parametrize("mod", MODS, ids=lambda m: m.__name__)
def test_default_build_is_unchanged(mod):
    assert script_hash(mod) == GOLDEN[mod.__name__]


@pytest.mark.parametrize("mod", MODS, ids=lambda m: m.__name__)
def test_variant_has_no_screw_features(mod):
    s = mod.build(fastener_free=True)
    assert s.design == mod.DESIGN + "-snap"
    names = feature_names(s)
    assert not [n for n in names if FORBIDDEN.match(n)]


# --- board: pins and spring fingers (Task 2) ----------------------------------------------

import snapfit  # noqa: E402

SNAP = {m.__name__: m.build(fastener_free=True) for m in MODS}


@pytest.mark.parametrize("name", SNAP)
def test_finger_force_window(name):
    """Each finger's force stays in its window over a +-0.2 stack-up, at strain <= 2 %."""
    v = SNAP[name].v
    specs = snapfit.finger_specs(v)
    assert set(specs) == ({"H1", "H2"})
    for hole, f in specs.items():
        k = snapfit.beam_k(f["b"], f["t"], f["L"])
        assert k * (f["preload"] - 0.2) >= f["f_min"], hole
        assert k * (f["preload"] + 0.2) <= f["f_max"], hole
        assert snapfit.strain(f["t"], f["preload"] + 0.2, f["L"]) <= 0.02, hole
        assert f["gap"] >= f["preload"] + 0.2 + 0.2, hole      # the beam can rise that far under the top wall


def test_finger_windows_follow_the_spec():
    """8-25 N on the airQ, whose fingers hold its zone wall down; 2-8 N on the mini, whose shell's hold
    pads hold its zone wall (the fingers only keep the board seated), and whose H2 lies over the SEN66."""
    for name, s in SNAP.items():
        for hole, f in snapfit.finger_specs(s.v).items():
            light = name == "airq_mini"
            assert (f["f_min"], f["f_max"]) == ((2, 8) if light else (8, 25)), (name, hole)


@pytest.mark.parametrize("name", SNAP)
def test_pins_and_rings_fit_the_board_holes(name):
    s = SNAP[name]
    v = s.v
    assert v("pin_d") == pytest.approx(2.2 - 2 * v("clr_align"))
    assert v("pin_d") < v("screw_d")                                  # through the zone wall's existing hole
    assert v("finger_ring_od") <= 4.2
    assert v("finger_ring_id") == pytest.approx(v("pin_d") + 2 * v("clr_remove"))
    assert v("finger_bore") >= v("pin_above") + v("finger_preload") + 0.2
    names = feature_names(s)
    pins = {"airq": {"Board pin H1", "Board pin H2"}, "airq_mini": {"Board pin H1"}}[name]
    assert pins <= set(names) and not ({"Board pin H1", "Board pin H2"} - pins) & set(names)
    assert {"Finger H1 beam", "Finger H2 beam", "Finger H1 post", "Finger H2 post"} <= set(names)


def test_beam_formulas():
    assert snapfit.strain(2.0, 0.5, 10.0) == pytest.approx(1.5 * 2.0 * 0.5 / 100)
    assert snapfit.beam_k(6, 2, 10) == pytest.approx(3 * 2000 * 6 * 8 / 12 / 1000)


# --- the shell's latches (Task 3) ------------------------------------------------------------

@pytest.mark.parametrize("name", SNAP)
def test_latch_strains_under_2_percent(name):
    for side, l in snapfit.latch_specs(SNAP[name].v).items():
        assert snapfit.strain(l["t"], l["delta_max"], l["L"]) <= snapfit.STRAIN_MAX, side


def test_deflection_along_a_cantilever():
    """Deflection at x from the root, per unit deflection at the load point a: the cubic up to a, then
    straight on the slope at a (a free end past its load swings further)."""
    assert snapfit.defl_ratio(10.0, 10.0) == pytest.approx(1.0)
    assert snapfit.defl_ratio(5.0, 10.0) == pytest.approx(25 * 25 / 2000)
    assert snapfit.defl_ratio(12.0, 10.0) == pytest.approx(1.3)


@pytest.mark.parametrize("name", SNAP)
def test_front_latch_foot_has_room_to_swing(name):
    """Review C1: the beam's foot, below the barb, swings further than the barb. At snap-in (the barb's
    tip passing the catch) and with the key home, the foot stays 0.1 short of the window's front wall,
    and the beam's strain at its root stays within 2 %."""
    f = snapfit.latch_specs(SNAP[name].v)["front"]
    assert f["foot_snap"] <= f["room"] - 0.1
    assert f["foot_home"] <= f["room"] - 0.1
    assert f["strain_snap"] <= snapfit.STRAIN_MAX
    assert f["strain_home"] <= snapfit.STRAIN_MAX


@pytest.mark.parametrize("name", SNAP)
def test_key_holds_the_barb_clear_while_the_shell_lifts(name):
    """Review C2: with the key home, the barb's tip (its top corner, after the beam's slope) stands
    0.15 in front of the ledge's front edge, and the prong's square face holds it there while the shell
    rises until the tip's top has passed the ledge's underside, with 0.3 to spare."""
    v = SNAP[name].v
    k = snapfit.key_specs(v)
    assert k["tip_top_y"] <= v("latch_yw") - 0.15
    assert k["hold_rise"] >= k["escape_rise"] + 0.3


@pytest.mark.parametrize("name", SNAP)
def test_front_catch_vertical_window(name):
    """Review I3: the catch holds over a vertical error of the ledge: down (a sagging bridge) by its
    engagement x tan(draw), up by its take-up before the shell has play."""
    f = snapfit.latch_specs(SNAP[name].v)["front"]
    assert f["engage"] * f["draw_tan"] >= 0.15
    assert f["takeup"] >= 0.1


@pytest.mark.parametrize("name", SNAP)
def test_front_catch_draws_the_shell_down(name):
    """The draw face self-locks (inside the friction angle), keeps the beam deflected at rest so the
    shell is pulled onto the floor, and still hooks well under a ledge at least 1.0 thick."""
    f = snapfit.latch_specs(SNAP[name].v)["front"]
    assert math.degrees(math.atan(f["draw_tan"])) < snapfit.FRICTION_DEG
    assert f["takeup"] >= 0.1
    assert f["ledge_t"] >= 1.0
    assert f["engage"] >= 0.4


@pytest.mark.parametrize("name", SNAP)
def test_front_latch_inside_the_boss_pocket(name):
    """The beam, its barb and its swing stay inside the boss pocket (outside the sensor zone) and
    clear of the shell's side wall; nothing stands below the bed."""
    v = SNAP[name].v
    f = snapfit.latch_specs(v)["front"]
    assert f["x0"] >= v("bp_x0 + iwall") + v("clr_remove") - 1e-9
    assert f["x1"] <= v("inner_x") - 0.5
    assert f["y0"] >= v("wall - clr_remove") + 0.05 - 1e-9     # the window's front wall, behind the lip's recess (the foot's swing: test_front_latch_foot_has_room_to_swing)
    assert f["y1"] <= v("bp_y1 - iwall") + 1e-9                  # the recess behind the barb, inside the pocket's back wall
    assert f["zb"] >= 0


@pytest.mark.parametrize("name", SNAP)
def test_rear_dimple_clear_of_usb_and_sensor_zone(name):
    v = SNAP[name].v
    r = snapfit.latch_specs(v)["rear"]
    usb_half = v("usb_plug_w") / 2 + v("clr_remove")
    assert r["x1"] <= v("usb_x") - usb_half - 2.0                # the dimple and the beam, left of the USB-C plug's way
    assert r["beam_z0"] >= v("zw_z1") + 0.5                      # above the zone wall's top
    assert r["beam_z1"] <= v("H - wall") - 0.5                    # under the top wall, free of it
    assert r["depth"] <= v("wall") - 0.6                          # a blind dimple: at least 0.6 of rear wall left
    assert r["dimple_z0"] >= v("zw_z1") + 1.0


@pytest.mark.parametrize("name", SNAP)
def test_rear_detent_holds_its_share(name):
    """The rear detent lets go when pulled, but holds 1.5 x its share of the fingers' push (at +0.2)."""
    r = snapfit.latch_specs(SNAP[name].v)["rear"]
    assert r["share_n"] > 0
    assert r["hold_n"] >= 1.5 * r["share_n"]
    assert r["hold_shifted_n"] >= r["share_n"]                          # the shell pushed forward its clr_remove
    assert r["L"] == pytest.approx(r["beam_l"] - r["barb_w"])          # review I1: the barb's inner end bends least
    assert r["dimple_gap"] >= 0.2                                       # the dimple's outline does not cross itself
    assert r["release_n"] <= 80                                         # a firm pull by hand, not a tool
    assert r["return_deg"] + snapfit.FRICTION_DEG < 90                # it releases when pulled


@pytest.mark.parametrize("name", SNAP)
def test_latch_features_are_built(name):
    names = set(feature_names(SNAP[name]))
    need = {f"Front latch {sd} {part}" for sd in ("L", "R") for part in ("root", "beam", "barb", "catch", "recess")}
    need |= {"Rear latch beam", "Rear latch barb", "Rear latch dimple"}
    assert need <= names, need - names


# --- hcho_lid detents and the release key (Task 4) -------------------------------------------

def test_lid_pins_press_into_blind_sockets():
    """airQ (review I2): the lid's pins press into blind sockets on crush ribs (no spring legs): the
    floor stays closed under them (>= 0.6), the ribs pass the SFA40's hole freely and crush 0.05-0.15
    into the socket, the stub clears it."""
    v = SNAP["airq"].v
    d = snapfit.lid_specs(v)
    assert d["socket_floor"] >= 0.6
    assert d["rib_d"] <= v("sfa_hole_d") - 2 * v("clr_align") + 1e-9
    assert 0.05 <= d["crush"] <= 0.15
    assert d["stub_clear"] >= v("clr_align") - 1e-9
    assert v("lid_pin_d") == pytest.approx(v("sfa_hole_d") - 2 * v("clr_align"))
    names = set(feature_names(SNAP["airq"]))
    assert {"Lid pin 1", "Lid pin 4", "Lid pin 1 stub", "Lid pin 1 rib 4", "Lid socket 1", "Lid socket 4"} <= names
    assert not {"Lid pin 2", "Lid pin 3"} & names                     # the other two holes keep the base's pins


@pytest.mark.parametrize("name", SNAP)
def test_release_key_reaches_both_barbs(name):
    """The key's prongs sit at both front latches and, with its stop on the floor, push each barb
    forward by its engagement + 0.2, while staying under the ledge and inside the cavity."""
    v = SNAP[name].v
    k = snapfit.key_specs(v)
    f = snapfit.latch_specs(v)["front"]
    assert k["push"] >= f["engage"] + 0.2
    assert k["prong_top"] < v("latch_zl")
    assert k["prong_back"] <= v("latch_yr") - v("clr_align") + 1e-9
    assert k["prong_x"] == pytest.approx((v("latch_x0") + v("latch_x1")) / 2)
    assert "release_key" in SNAP[name].bodies


# --- SolidCraft: build, export and check the variants (Task 5) -------------------------------

import airq_check  # noqa: E402
import airq_mini_check  # noqa: E402
import encbuild  # noqa: E402
from sclib import ENCLOSURE  # noqa: E402

DESIGNS = {"airq-snap": ("airq", airq_check, [-47.5, 0.0, 0.0], [47.5, 55.0, 51.0]),
           "airq-mini-snap": ("airq-mini", airq_mini_check, [-34.75, 0.0, 0.0], [34.75, 50.0, 42.0])}
# the check's results that must equal the screwed design's: the variant changes only its joints
SAME = ("nudge", "touch", "plugs", "face", "openings", "extremes")


def _pairs(res: dict) -> dict:
    return {tuple(sorted((p["a"], p["b"]))): round(p["volume_mm3"], 2) for p in res["interferences"]}


@pytest.fixture(scope="module")
def built(cli):
    return {d: encbuild.build(d, cli, commit=True) for d in DESIGNS}


@pytest.fixture(scope="module")
def checks(cli, built):
    return {d: (mod.run(cli), mod.run(cli, variant=True)) for d, (_, mod, _, _) in DESIGNS.items()}


@pytest.mark.parametrize("design", DESIGNS)
def test_snap_builds_and_exports(built, design):
    r = built[design]
    assert not r["warnings"]
    _, _, lo, hi = DESIGNS[design]
    box = encbuild.union(bb for body, bb in r["bodies"].items() if body != "release_key")
    assert box["min"] == pytest.approx(lo, abs=0.01) and box["max"] == pytest.approx(hi, abs=0.01)
    files = {e["file"].name for e in r["exports"]}
    parts = encbuild.module(design).PRINT_PARTS
    assert files == {f"{design}-{p}.{ext}" for p in parts for ext in ("3mf", "step")}
    for e in r["exports"]:
        if e["parts"] is not None:
            (bb,) = e["parts"].values()
            assert bb["min"][2] == pytest.approx(0, abs=1e-6)       # on the bed


@pytest.mark.parametrize("design", DESIGNS)
def test_snap_no_interference_with_the_references(checks, design):
    _, snap = checks[design]
    inter = snap["interference"]
    assert inter["count"] == 0, [(p["a"], p["b"], p["volume_mm3"]) for p in inter["interferences"]]
    assert not inter["unchecked"]


@pytest.mark.parametrize("design", DESIGNS)
def test_snap_checks_match_the_screwed_design(checks, design):
    """Everything the check design measures away from the joints is the screwed design's: the shell's
    datums (nudges), the seals touching, the plugs' ways, the face, the openings, the SEN66's extremes,
    and the air sections."""
    screwed, snap = checks[design]
    for key in SAME:
        if key == "nudge":
            # nudged down, the screwed shell's bosses also meet the floor: the variant has none, so it
            # meets the base on the same datums with less volume (and on nothing else)
            a, b = _pairs(snap[key]), _pairs(screwed[key])
            assert a.keys() == b.keys()
            down = ("base_plate", "shell_nz_m")
            assert 0 < a[down] < b[down]
            assert {k: x for k, x in a.items() if k != down} == {k: x for k, x in b.items() if k != down}
            continue
        assert _pairs(snap[key]) == _pairs(screwed[key]), key
    assert snap["clearance"] == pytest.approx(screwed["clearance"], abs=1e-3)
    sec = {b["name"]: b for b in snap["measure"]["bodies"] if b["name"].startswith("air_")}
    sec0 = {b["name"]: b for b in screwed["measure"]["bodies"] if b["name"].startswith("air_")}
    assert sec.keys() == sec0.keys()


@pytest.mark.parametrize("design", DESIGNS)
def test_latches_engage_at_rest(cli, built, design):
    """With their preloads, the barbs bear on their catches (the shell and the base share volume there);
    with the preloads at 0 they only touch."""
    zeros = {n: "0 mm" for n in ("latch_preload", "rear_preload")}
    steps = [{"command": "inspect.interference", "params": {"budget_s": 120, "bodies": ["shell", "base_plate"]}},
             {"command": "parameters.change", "params": {"changes": zeros}},
             {"command": "inspect.interference", "params": {"budget_s": 120, "bodies": ["shell", "base_plate"]}}]
    res = airq_check.run_commands(steps, f"{design}-engage", ENCLOSURE / encbuild.module(design).OUTPUT, cli)
    assert res[0]["count"] == 1 and res[0]["interferences"][0]["volume_mm3"] > 0.05
    assert res[2]["count"] == 0
