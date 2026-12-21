"""R57: the enclosures' rule checks at one point of the coupons' clearance window (no SolidCraft).

    uv run --with pytest --with pyyaml python tests/enclosure/clearance_window.py CLR_ALIGN CLR_REMOVE

sets `clearances.py`'s values (`clr_snap` = `clr_remove` + 0.05, the README's rule) before anything
imports them, builds both generators' scripts as the fast tests do, and runs every rule test: each
no-argument test of `test_airq.py`, `test_airq_form.py` and `test_airq_hold.py` (the arithmetic
and analytic checks, from the parameters) except those in `NOT_RULES`, which pin a default value or
a committed file rather than a rule. Prints {test: null if it passes, else its error} as JSON.

`test_clearance_window.py` runs this at the window's corners and edges and holds each test to the
window `WINDOWS` gives it (README "Coupon results": the supported window per rule).
"""
from __future__ import annotations

import importlib
import inspect
import json
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODULES = ("test_airq", "test_airq_form", "test_airq_hold")

# The coupons' plausible results (R57): the rules should hold over all of it.
ALIGN = (0.10, 0.20)
REMOVE = (0.15, 0.30)

# Tests that are not rules: they pin a value at the defaults (the committed numbers the README
# quotes) or read committed files, so they move with any clearance by design.
NOT_RULES: dict[str, str] = {}

# A rule that cannot be made independent of the clearances by a local change (R57 point 3) holds
# only over the windows given here: rectangles (clr_align low, high, clr_remove low, high), the
# rule held at any point inside one of them. The README's "Supported window per rule" table gives
# the same windows and the parameter to change outside them. Every other rule test holds over
# ALIGN x REMOVE.
WINDOWS: dict[str, tuple[tuple[float, float, float, float], ...]] = {
    # the 73 mm FFC bought: the jog's window of nominal lengths moves with the board (clr_remove); below 0.16 73 is
    # outside it: set ffc_len inside `airq_face.ffc_len_window` and order that (`test_ffc_jog_takes_one_custom_length`
    # holds over the whole window)
    "test_airq::test_ffc_route_length_and_service_lift": ((0.10, 0.20, 0.16, 0.30),),
    # R13: lines from the D2 foot's tail-side face pass behind gap_stop through the gd_clr (clr_remove) slab
    "test_airq::test_ms5611_sees_no_led_or_guide_face": ((0.10, 0.20, 0.15, 0.20),),
    # stated, not a rule: led_mask's leak grows with its gd_clr gap
    "test_airq::test_led_mask_leaks_about_2_percent": ((0.10, 0.20, 0.15, 0.25),),
    # the fastener-free airQ (2026-12-20 rework), each where clr_remove eats a fixed thickness or reach:
    # the light guide's tongue clears the zone wall's ledge by clr_remove in its print turn (gd_* sizes)
    "test_airq::test_light_guide_prints_standing_on_its_tongue": ((0.10, 0.20, 0.15, 0.25),),
    # R18's 154.5 mm2 of intake: past 0.25 two more side holes go blind behind the rail (behind_rail, RAIL_AIR):
    # 149.4 at 0.30 (band_d, band_pitch)
    "test_airq_form::test_intake_band": ((0.10, 0.20, 0.15, 0.25),),
    # the angled plug's envelope (plug_out) plus clr_remove behind J1's mouth to the back face
    "test_airq_form::test_straight_plug_reaches_j1": ((0.10, 0.20, 0.15, 0.25),),
    # the side wall's foot and the base's lip both two lines (0.8) in the 1.8 wall: hood_foot_t = wall - side_lip_t
    # - clr_remove (0.75 at 0.25)
    "test_airq_hold::test_side_walls_located_without_springs": ((0.10, 0.20, 0.15, 0.20),),
    # the snap holds by lock_d - clr_remove >= 0.4; a deeper catch (lock_d) strains the beam past 2 % (snap_arm)
    "test_airq_hold::test_snap_holds_20N_and_strain_ok": ((0.10, 0.20, 0.15, 0.25),),
    # the zone wall's spigots: play 2 clr_align <= 0.31 in their seats (the seat diameters)
    "test_airq_hold::test_zone_wall_cannot_slide_or_lift": ((0.10, 0.15, 0.15, 0.30),),
}


def windows(test: str) -> tuple[tuple[float, float, float, float], ...]:
    return WINDOWS.get(test, ((*ALIGN, *REMOVE),))


def inside(test: str, align: float, remove: float) -> bool:
    e = 1e-9
    return any(a0 - e <= align <= a1 + e and r0 - e <= remove <= r1 + e for a0, a1, r0, r1 in windows(test))


def rule_tests(mod) -> list[str]:
    out = []
    for name, fn in vars(mod).items():
        if name.startswith("test_") and inspect.isfunction(fn) and not inspect.signature(fn).parameters:
            key = f"{mod.__name__}::{name}"
            if key not in NOT_RULES:
                out.append(name)
    return out


def _where(exc: BaseException, mod_name: str) -> str:
    """The error and the test's line that raised it (outside pytest a bare assert has no message)."""
    frames = [f for f in traceback.extract_tb(exc.__traceback__) if Path(f.filename).stem == mod_name]
    at = f" at {mod_name}.py:{frames[-1].lineno}: {frames[-1].line}" if frames else ""
    msg = str(exc).splitlines()[0][:300] if str(exc) else ""
    return f"{type(exc).__name__}{at}" + (f" | {msg}" if msg else "")


def run(align: float, remove: float) -> dict[str, str | None]:
    sys.path[:0] = [str(HERE.parents[1] / "enclosure" / "src"), str(HERE)]
    import clearances
    if any(m in sys.modules for m in ("enclosure_common", "layout_study", "airq", "airq_form", "airq_hold")):
        raise RuntimeError("clearance_window.run must set clearances.py's values before the generators are imported")
    clearances.CLR_ALIGN, clearances.CLR_REMOVE, clearances.CLR_SNAP = align, remove, round(remove + 0.05, 6)
    out: dict[str, str | None] = {}
    for mod_name in MODULES:
        mod = importlib.import_module(mod_name)
        for name in rule_tests(mod):
            try:
                getattr(mod, name)()
                out[f"{mod_name}::{name}"] = None
            except Exception as exc:     # noqa: BLE001 (the test's own assertion or error, reported)
                out[f"{mod_name}::{name}"] = _where(exc, mod_name)
    return out


if __name__ == "__main__":
    print(json.dumps(run(float(sys.argv[1]), float(sys.argv[2]))))
