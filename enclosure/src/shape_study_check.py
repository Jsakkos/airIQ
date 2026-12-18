"""The shape study's check (models A and B): one SolidCraft run on a model's committed design.

`check_script(mod)` inserts the references where `mod.placements` puts them and adds the probes the model
gives (`keepouts`, `opening_probes`, `low_probes`, `board_column`, `extremes`, `antenna_probe`); `run(mod)` runs it
on `enclosure/<mod.OUTPUT>` and returns:

- `interference`: overlaps among the parts, the references and the keep-outs at rest (each reference's own
  bodies, the keep-outs with each other and each plug with the connector it mates excepted), as text;
- `shell_base`: the shell's overlaps with the base at rest (they may only touch: the seat, the snap);
- `windows`: {overlap_mm3: the clear windows' overlap with the shell at rest (they fill their recesses),
  nudged_mm3: the overlap once moved NUDGE along x (> 0: they touch it)};
- `sweep`: the shell's way on, the shell and its windows raised along +z by SWEEP_DZ: what they meet but each other
  (the USB-C plug goes in after closing; the ridges riding over the pads, or the walls over the base tabs' ridges,
  in the snap strips are `snap_engage`);
- `flex_room`: with base tabs, what is in the air each tab flexes into (snap_bump + clr_snap inward of it);
- `board_in`: the board's outline from where it rests up out of the case (less its holes) against the base, the
  SEN66 and the tongue;
- `extremes`: the SEN66 20.8 and 21.8 deep (port face the datum) and its plug, against everything but the SEN66;
- `low`: the wall slabs under the 10 mm rule that are not all material (an opening there);
- `open_mm2`: each opening's open area, (probe volume - its overlap with the shell) / wall, per kind and per probe;
- `apart_mm`: the least distance between the intake and outlet probes (through the walls);
- `antenna_mm`: the antenna strip to the SEN66's body.
"""
from __future__ import annotations

import math
from pathlib import Path

import airq_check as A
import encbuild
import shape_layout as SL
import shape_study as SS

ENCLOSURE = Path(__file__).resolve().parents[1]
SWEEP_DZ = (1, 2, 4, 8, 16, 32, 64)
NUDGE = 0.05                # the windows moved this far along x (less than any clearance)
PARTS = ("shell", "base", "window_co2", "window_pm")
SHELL_PARTS = ("shell", "window_co2", "window_pm")      # what comes down together
VOL_EPS = 1e-3              # mm3: an overlap under this is a touch
LOW_EPS = 0.05              # mm3: a low slab missing less than this is all material (one hole is 6.8)


def _num(*v) -> bool:
    return all(isinstance(x, (int, float)) for x in v)


def box(name, x0, y0, z0, x1, y1, z1) -> dict:
    """A probe box from its corners, numbers or expressions over the design's parameters."""
    def size(a, b):
        return round(b - a, 6) if _num(a, b) else f"({b}) - ({a})"
    corner = [round(c, 6) if _num(c) else c for c in (x0, y0, z0)]
    return {"command": "solid.box", "params": {"name": name, "body_name": name, "corner": corner, "length": size(x0, x1),
                                               "width": size(y0, y1), "height": size(z0, z1), "operation": "new"}}


def _moved(name: str, body: str, t) -> dict:
    return {"command": "solid.move", "params": {"name": name, "bodies": [body], "translate": list(t), "copy": True, "body_name": name}}


def _names(cmds) -> list[str]:
    return [c["params"]["body_name"] for c in cmds if c["params"].get("body_name")]


def _pairs(names: list[str]) -> list[list[str]]:
    return [[a, b] for i, a in enumerate(names) for b in names[i + 1:]]


def sweeps() -> list[dict]:
    return [_moved(f"{tag}_up_{dz}", body, (0, 0, dz)) for dz in SWEEP_DZ
            for body, tag in (("shell", "shell"), ("window_co2", "wco2"), ("window_pm", "wpm"))]


def flex_probes(mod, s) -> list[dict]:
    """tab_on "base": the air each base tab flexes into (shape_study.snap_flex_room), as `flex_<side>` boxes."""
    if getattr(mod.LAYOUT, "snap_tab", "shell") != "base":
        return []
    return [box(f"flex_{side}", *SS.snap_flex_room(s, side)) for side in mod.LAYOUT.snap_sides]


def _groups(mod, s) -> dict:
    ko = _names(mod.keepouts(s))
    return {"ko": ko, "sweep": _names(sweeps()), "board_in": ["board_in"], "ext": _names(mod.extremes(s)),
            "flex": _names(flex_probes(mod, s))}


def exclusions(mod, s) -> list[list[str]]:
    """The main run's pairs that are not checked. Every probe group is checked only against what it is for."""
    g = _groups(mod, s)
    refs = [f"{r}:1" for r in mod.REFS]
    everything = [*PARTS, *refs, *g["ko"], *g["sweep"], *g["board_in"], *g["ext"], *g["flex"]]
    out = [[r, r] for r in refs]
    out += _pairs(g["ko"])
    out += [[k, f"{r}:1"] for k, r in mod.PLUG_REFS.items()]
    # the shell's copies: not with each other nor with what comes down with them, nor the plug that goes in after
    out += _pairs(g["sweep"])
    out += [[a, p] for a in g["sweep"] for p in SHELL_PARTS + ("ko_usb_plug",)]
    # the board's column: only against the base and the parts under it
    keep = {"base", "ref_sen66:1", "ref_tongue:1"}
    out += [["board_in", n] for n in everything if n not in keep and n != "board_in"]
    # the SEN66's extremes: against all but the SEN66 itself, its own plug room and cable, each other and the probes
    sen_own = {"ref_sen66:1", "ko_plug_sen66", "ko_gh_1", *g["ext"], *g["sweep"], "board_in"}
    out += [[e, n] for e in g["ext"] for n in everything if n in sen_own and n != e]
    # the tabs' flex room: against everything but the other probes
    out += _pairs(g["flex"]) + [[f, n] for f in g["flex"] for n in (*g["board_in"], *g["ext"])]
    return out


def check_script(mod, save: Path | None = None, budget_s: float = 900) -> dict:
    s = mod.build()
    steps = [{"command": "component.insert_design", "params": {"path": str(pl["path"]), "matrix": pl["matrix"]}}
             for pl in mod.placements(s)]
    steps += mod.keepouts(s) + sweeps() + mod.board_column(s) + mod.extremes(s) + flex_probes(mod, s)
    mark = {"interference": len(steps)}
    steps.append({"command": "inspect.interference", "params": {"budget_s": budget_s, "exclude_pairs": exclusions(mod, s)}})
    mark["measure"] = len(steps)
    steps.append({"command": "inspect.measure", "params": {"summary": True}})
    # the windows nudged along x: they must meet the shell (they fill their recesses exactly)
    nudged = [_moved(f"{tag}_nx", body, (NUDGE, 0, 0)) for body, tag in (("window_co2", "wco2"), ("window_pm", "wpm"))]
    steps += nudged
    mark["nudge"] = len(steps)
    steps.append({"command": "inspect.interference", "params": {"budget_s": 120, "bodies": [*_names(nudged), "shell"],
                                                                "exclude_pairs": _pairs(_names(nudged))}})
    # the openings' areas and the low slabs (probes that overlap the shell by design)
    ops = [c for c, _, _ in mod.opening_probes(s)]
    lows = mod.low_probes(s)
    steps += ops + lows
    mark["openings"] = len(steps)
    names_o = _names(ops + lows)
    steps.append({"command": "inspect.interference", "params": {"budget_s": 300, "bodies": [*names_o, "shell"],
                                                                "exclude_pairs": _pairs(names_o)}})
    # distances: intake to outlet (through the walls), the antenna strip to the SEN66
    ins = [n for n in _names(ops) if n.startswith("op_intake_")]
    outs = [n for n in _names(ops) if n.startswith("op_outlet_")]
    steps.append(mod.antenna_probe(s))
    mark["clearance"] = len(steps)
    steps.append({"command": "inspect.clearance", "params": {"bodies": ins, "against": outs, "clearance": 200}})
    steps.append({"command": "inspect.clearance", "params": {"bodies": ["cl_antenna"], "against": ["sen66_body"], "clearance": 200}})
    save = save or encbuild.BUILD_DIR / f"{mod.DESIGN}-check.sc"
    steps.append({"command": "file.save", "params": {"path": str(save), "cache": False}})
    return {"commands": steps, "mark": mark}


# --- the results ------------------------------------------------------------------------------------

def _who(p: dict, k: str) -> str:
    part = p[f"{k}_part"]
    return part["component"] or p[k]


def _txt(p: dict) -> str:
    b = p["bbox"]
    lo, hi = ([round(c, 2) for c in b[e]] for e in ("min", "max"))
    return f"{p['a']} x {p['b']}: {p['volume_mm3']:.3f} mm3 in {lo}..{hi}"


def _inside(bb: dict, region, tol: float = 0.05) -> bool:
    return all(region[i] - tol <= bb["min"][i] and bb["max"][i] <= region[i + 3] + tol for i in range(3))


def classify(mod, s, res: dict) -> dict:
    """Sort the main run's overlaps into the faults of each check."""
    g = _groups(mod, s)
    strips = list(SL.snap_strips(mod.LAYOUT).values())
    # the most a raised shell may overlap the base in the snap strips: per side the ridge's part past the face it
    # rides on (the pad's, or with tab_on "base" the wall's), a triangle snap_bump deep and 2 snap_bump high, along snap_len
    ride = len(strips) * s.v("snap_len * snap_bump * snap_bump") + VOL_EPS
    sweep = set(g["sweep"])
    out = {"interference": [], "shell_base": [], "sweep": [], "board_in": [], "extremes": [], "flex_room": [],
           "snap_engage": False, "windows_mm3": 0.0}
    for p in res["interferences"]:
        a, b = _who(p, "a"), _who(p, "b")
        pair, vol = {a, b}, p["volume_mm3"]
        win = pair & {"window_co2", "window_pm"}
        if pair & set(g["flex"]):
            if vol > VOL_EPS:
                out["flex_room"].append(_txt(p))
        elif pair & sweep:
            up = next(iter(pair & sweep))
            if up.startswith("shell_up_") and pair == {up, "base"} and _snap_ride(p, strips, ride):
                out["snap_engage"] = True
            elif vol > VOL_EPS:
                out["sweep"].append(_txt(p))
        elif "board_in" in pair:
            if vol > VOL_EPS:
                out["board_in"].append(_txt(p))
        elif pair & set(g["ext"]):
            if vol > VOL_EPS:
                out["extremes"].append(_txt(p))
        elif pair == {"shell", "base"}:
            if vol > VOL_EPS:
                out["shell_base"].append(_txt(p))
        elif win and pair <= {"shell", "window_co2", "window_pm"} and len(win) == 1:
            out["windows_mm3"] += vol
        elif vol > VOL_EPS:
            out["interference"].append(_txt(p))
    return out


def _snap_ride(p: dict, strips: list, ride: float) -> bool:
    """A raised shell's overlap with the base that is the ridges riding over the pads: within the snap strips' extent
    (the run reports one box for a pair, round both sides), each end of it in a strip, and no more than `ride`."""
    lo = [min(b[i] for b in strips) for i in range(3)]
    hi = [max(b[i + 3] for b in strips) for i in range(3)]
    bb = p["bbox"]
    ends_in = all(any(_inside({"min": c, "max": c}, b) for b in strips) for c in (bb["min"], bb["max"]))
    return _inside(bb, (*lo, *hi)) and ends_in and p["volume_mm3"] <= ride


def open_areas(mod, s, res: dict) -> tuple[dict, list[str]]:
    """({kind: mm2, probe: mm2}, low faults) from the openings run."""
    got = {}
    for p in res["interferences"]:
        n = p["a"] if p["a"].startswith(("op_", "low_")) else p["b"]
        got[n] = got.get(n, 0.0) + p["volume_mm3"]
    wall = s.v("wall")
    areas: dict = {}
    for c, kind, _ in mod.opening_probes(s):
        n = c["params"]["body_name"]
        a = (A._volume(c, s) - got.get(n, 0.0)) / wall
        areas[n] = a
        areas[kind] = areas.get(kind, 0.0) + a
    low = []
    for c in mod.low_probes(s):
        n = c["params"]["body_name"]
        miss = A._volume(c, s) - got.get(n, 0.0)
        if miss > LOW_EPS:
            low.append(f"{n}: {miss:.2f} mm3 not material under the 10 mm rule")
    return areas, low


def run(mod, cli: str | None = None) -> dict:
    sc = check_script(mod)
    s = mod.build()
    res = A.run_commands(sc["commands"], f"{mod.DESIGN}-check", ENCLOSURE / mod.OUTPUT, cli)
    m = sc["mark"]
    main = res[m["interference"]]
    if main.get("budget_exceeded") or main.get("truncated"):
        raise RuntimeError(f"the interference run did not finish: {main.get('budget_exceeded')}, {main.get('truncated')}")
    out = classify(mod, s, main)
    nudge = res[m["nudge"]]
    out["windows"] = {"overlap_mm3": out.pop("windows_mm3"), "nudged_mm3": sum(p["volume_mm3"] for p in nudge["interferences"])}
    out["open_mm2"], out["low"] = open_areas(mod, s, res[m["openings"]])
    out["apart_mm"] = A._near(res[m["clearance"]])
    out["antenna_mm"] = A._near(res[m["clearance"] + 1])
    out["unchecked"] = [*main.get("unchecked", []), *nudge.get("unchecked", []), *res[m["openings"]].get("unchecked", [])]
    out["measure"] = res[m["measure"]]
    return out
