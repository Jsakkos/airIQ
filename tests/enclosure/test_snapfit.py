"""The fastener-free variants (airq-snap, airq-mini-snap): docs/superpowers/specs/2026-12-15-fastener-free-enclosure-design.md.

Fast tests: the default builds are unchanged (golden hashes), the variants carry no screw feature,
and the joints' spring arithmetic (strain, finger force, the catches' draw and hold). SolidCraft
tests (skipped without solidcraft-cli) build and export the variants and run the check design on
them (no interference with the references, the air paths and the gaskets as the screwed design's).
"""
import hashlib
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
    """8-25 N where the zone wall stands on a post; the mini's H2 lies over the SEN66 (no post), so its
    finger only keeps the board's corner down (2-8 N) and does not press the zone wall onto the module."""
    for name, s in SNAP.items():
        for hole, f in snapfit.finger_specs(s.v).items():
            light = name == "airq_mini" and hole == "H2"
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
