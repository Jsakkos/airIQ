"""The shape study's check (models A and B): one SolidCraft run on a model's committed design.

`check_script(mod)` inserts the references where `mod.placements` puts them and adds the probes the model
gives (`keepouts`, `opening_probes`, `low_probes`, `board_column`, `extremes`, `antenna_probe`); `run(mod)` runs it
on `enclosure/<mod.OUTPUT>` and returns:

- `interference`: overlaps among the parts, the references and the keep-outs at rest (each reference's own
  bodies, the keep-outs with each other and each plug with the connector it mates excepted), as text;
- `shell_base`: the shell's overlaps with the base at rest (they may only touch: the seat, the snap);
- `windows`: {overlap_mm3: the clear windows' overlap with the shell at rest (they fill their recesses),
  nudged_mm3: the overlap once moved NUDGE along x (> 0: they touch it)};
- `labels` (a model with inlays among SHELL_PARTS, B's labels): {inlay: {overlap_mm3, nudged_mm3}}, as `windows`
  per inlay;
- `sweep`: the shell's way on, SHELL_PARTS (the shell, its windows, B's labels) raised along +z by `sweep_dz` (every
  1.0 up to case_h, then the plan's larger steps beyond it): what they meet but each other
  (the USB-C plug goes in after closing; the ridges riding over the pads, or the walls over the base tabs' ridges,
  in the snap strips, or B's catches over their pads, are `snap_engage`);
- `flex_room`: what is in the air each snap tab flexes into (base tabs: snap_bump + clr_snap inward of it; B: its
  locking tabs' rooms);
- `board_in`: the board's outline from where it rests up out of the case (less its holes) against the base, the
  SEN66 and the tongue;
- `board_grip` (a model with `board_bites`, B): the board's designed bites into the base's grip, going in
  (`board_in`) and at rest (`ref_main`), each in its region and within its bound (not faults);
- `rider_grip` (a model with `rider_bites`, B revision 2): the shell's designed bites into a part that rides with it
  (the tongue's crush ribs), at rest, inside the box round the bites' regions and within their bound (not faults);
- `rest_grip` (a model with `rest_bites`, A revision 1): the base's designed bites into a part at rest (A's tongue
  ribs), inside the part's region and within its bound (not faults);
- `extremes`: the SEN66 20.8 and 21.8 deep (port face the datum) and its plug, against everything but the SEN66;
- `low`: the wall slabs under the 10 mm rule that are not all material (an opening there);
- `open_mm2`: each opening's open area, (probe volume - its overlap with the parts it is in, OPENINGS_IN) / the
  probe's depth, per kind and per probe;
- `apart_mm`: the least distance between the intake and outlet probes (through the walls);
- `antenna_mm`: the antenna strip to the SEN66's body;
- `open_expect`: {probe: expected open area} where the model gives one (USB-C, light window);
- `unchecked`: pairs any run could not evaluate; `pairs`: the main run's counts (candidate, intersected, ...).

A run takes at most EXCLUDE_MAX excluded pairs (solidcraft-cli's limit). A tall case's sweep (model B: 75 raises of
six copies, SHELL_PARTS and the tongue) passes it, so its raises are then checked in chunks: the first chunk in the main run, each further one
in a run of its own after the last chunk's copies are deleted, with every pair the main run checked left out; their
overlaps join the main run's and `pairs` sums the runs. Under the limit (model A) the check is one main run.

`run` raises when a run stops early (budget, truncation) or a distance finds nothing (inf), so no check passes
because nothing was measured.

The model contract (`contract_faults(mod)` lists what a module misses):

- `DESIGN`, `OUTPUT` (the committed design `run` opens), `LAYOUT` (a `shape_layout.Layout`: `snap_sides`,
  `snap_tab`), `build()` -> Script with the bodies PARTS (by default "shell", "base", "window_co2", "window_pm") and
  the parameters `wall`, `case_h`, `snap_len`, `snap_bump`;
- `REFS`: the component names its placements make ("ref_sen66", "ref_tongue", "ref_main": the SEN66's body is
  `sen66_body`); `placements(s)`: one insert_design step {path, matrix} per REFS entry;
- `keepouts(s)`: `ko_*` boxes, among them `ko_usb_plug` (it goes in after closing), `ko_plug_sen66` and `ko_gh_1`
  (they move with the SEN66); `PLUG_REFS` {ko name: the REFS entry whose connector it mates};
- `opening_probes(s)`: (probe `op_<kind>_...`, kind, expected open area expression or None, depth expression),
  the kinds "intake" and "outlet" among them;
- `low_probes(s)`: `low_*` slabs that must be all material, or (slab, expected open area expression, depth
  expression) for a slab with one opening the model accounts for (B: the button shroud's rod hole; `open_mm2` and
  `open_expect` report it, `low` faults it when more is open); `board_column(s)`: the body `board_in` (and cuts of
  it); `extremes(s)`: `ext_*` boxes; `antenna_probe(s)`: the box `cl_antenna`;
- optional `RIDES_WITH_SHELL`: REFS entries the shell carries (B: the tongue in its grooves), with `rider_box(s, ref)`
  (x0, y0, z0, x1, y1, z1 expressions, the part's envelope): the sweep raises that box with the shell
  (`ride_<ref>_up_<dz>`) and checks it like the shell's copies; the shell's copies and the riders skip the rider at
  rest and the plug rooms that mate it.

Optional hooks, each read with a default, so a model that defines none (A) gets the check unchanged (mini B revision 1
defines them all):

- `PARTS`, `SHELL_PARTS`: the bodies, and those that come down together (default PARTS above and the shell with its
  windows); SHELL_PARTS besides the shell and the windows are inlays (B's labels): swept with the shell, nudged as
  the windows, reported in `labels`;
- `flex_probes(s)`: the `flex_<side>` boxes of the air the snap tabs flex into (default: the base tabs' from the
  layout);
- `snap_rides(s)`: ([(x0, y0, z0, x1, y1, z1)] numbers, bound mm3): where a raised shell may overlap the base as the
  snaps ride over and how much at most (default: the layout's snap strips and their ridges' bound);
- `board_bites(s)`: ([regions], bound per bite): where the board may bite into the base by design (B's grip bump),
  going in and at rest; the hits there within the bound go to `board_grip` (default: none, every hit a fault);
- `rider_bites(s)`: ([regions], bound for them all): where the shell may bite into a rider (RIDES_WITH_SHELL) at rest
  by design (B's tongue ribs); the run reports one box for the shell and the rider's body, so a hit inside the box
  round the regions and within the bound goes to `rider_grip` (default: none, every hit a fault);
- `rest_bites(s)`: {ref: ([regions], bound)}: where the base may bite a reference at rest by design (A's tongue
  ribs); the run reports one box for the base and the reference, so a hit inside one region and within the bound
  goes to `rest_grip` (default: none, every hit a fault);
- `OPENINGS_IN`: the parts the openings and the low slabs are cut in (default ("shell",); B: the hood and the base).
"""
from __future__ import annotations

import math
from pathlib import Path

import airq_check as A
import encbuild
import shape_layout as SL
import shape_study as SS

ENCLOSURE = Path(__file__).resolve().parents[1]
PLAN_DZ = (1, 2, 4, 8, 16, 32, 64)     # the plan's raises; inside the case's height every 1.0 (review: a feature
SWEEP_STEP = 1.0                       # passing a 1.6 board can slip between doubling steps)
RIDE_MARGIN = 1.02                     # the ride bound's allowance for the boolean's meshing
NUDGE = 0.05                # the windows moved this far along x (less than any clearance)
PARTS = ("shell", "base", "window_co2", "window_pm")
SHELL_PARTS = ("shell", "window_co2", "window_pm")      # what comes down together
# a model may name its own (mini B revision 1: the label inlays): `_parts(mod)`, `_shell_parts(mod)` read them


def _parts(mod) -> tuple:
    return tuple(getattr(mod, "PARTS", PARTS)) if mod is not None else PARTS


def _shell_parts(mod) -> tuple:
    return tuple(getattr(mod, "SHELL_PARTS", SHELL_PARTS)) if mod is not None else SHELL_PARTS


TAGS = {"shell": "shell", "window_co2": "wco2", "window_pm": "wpm"}     # a copy's name: `<tag>_up_<dz>`, `<tag>_nx`
WINDOWS = ("window_co2", "window_pm")


def _tag(body: str) -> str:
    return TAGS.get(body, body)


def _inlays(mod) -> tuple:
    """What comes down with the shell besides it and the windows, filling recesses in it (B: the label inlays)."""
    return tuple(b for b in _shell_parts(mod) if b != "shell" and b not in WINDOWS)


VOL_EPS = 1e-3              # mm3: an overlap under this is a touch
LOW_EPS = 0.05              # mm3: a low slab missing less than this is all material (one hole is 6.8)
EXCLUDE_MAX = 10000         # solidcraft-cli: one interference run's exclude_pairs at most
LOW_EXPECT_MARGIN = 1.05    # a low slab's accounted opening may measure this much over its expected area (meshing)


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


def sweep_dz(case_h: float) -> list[int]:
    """The raises: every SWEEP_STEP from 1 up to the case's height, then the plan's larger steps beyond it."""
    return [*range(1, int(math.floor(case_h / SWEEP_STEP)) + 1), *(d for d in PLAN_DZ if d > case_h)]


def _openings_in(mod) -> tuple:
    """The parts the openings and the low slabs are in (B: the hood's and the base's back wall)."""
    return tuple(getattr(mod, "OPENINGS_IN", ("shell",)))


def _riders(mod) -> tuple:
    return tuple(getattr(mod, "RIDES_WITH_SHELL", ()) or ()) if mod is not None else ()


def sweeps(s, mod=None) -> list[dict]:
    """Per raise: the shell and what comes down with it (SHELL_PARTS: its windows, B's labels) moved up, and each part
    that rides with the shell (its envelope box)."""
    out = []
    for dz in sweep_dz(s.v("case_h")):
        out += [_moved(f"{_tag(body)}_up_{dz}", body, (0, 0, dz)) for body in _shell_parts(mod)]
        for ref in _riders(mod):
            x0, y0, z0, x1, y1, z1 = mod.rider_box(s, ref)
            up = [z + dz if _num(z) else f"({z}) + {dz}" for z in (z0, z1)]
            out.append(box(f"ride_{ref}_up_{dz}", x0, y0, up[0], x1, y1, up[1]))
    return out


def flex_probes(mod, s) -> list[dict]:
    """The air each snap tab flexes into, as `flex_<side>` boxes: the model's own `flex_probes(s)` where it gives them
    (B: its locking tabs), else with tab_on "base" each base tab's (shape_study.snap_flex_room)."""
    if hasattr(mod, "flex_probes"):
        return mod.flex_probes(s)
    if getattr(mod.LAYOUT, "snap_tab", "shell") != "base":
        return []
    return [box(f"flex_{side}", *SS.snap_flex_room(s, side)) for side in mod.LAYOUT.snap_sides]


def _groups(mod, s) -> dict:
    ko = _names(mod.keepouts(s))
    return {"ko": ko, "sweep": _names(sweeps(s, mod)), "board_in": ["board_in"], "ext": _names(mod.extremes(s)),
            "flex": _names(flex_probes(mod, s))}


def exclusions(mod, s) -> list[list[str]]:
    """The main run's pairs that are not checked. Every probe group is checked only against what it is for."""
    g = _groups(mod, s)
    refs = [f"{r}:1" for r in mod.REFS]
    everything = [*_parts(mod), *refs, *g["ko"], *g["sweep"], *g["board_in"], *g["ext"], *g["flex"]]
    out = [[r, r] for r in refs]
    out += _pairs(g["ko"])
    out += [[k, f"{r}:1"] for k, r in mod.PLUG_REFS.items()]
    # the shell's copies: not with each other nor with what comes down with them, nor the plug that goes in after
    out += _pairs(g["sweep"])
    out += [[a, p] for a in g["sweep"] for p in _shell_parts(mod) + ("ko_usb_plug",)]
    # what rides with the shell: not with the shell's copies nor its own raised envelope, at rest (it comes down with them)
    for ref in _riders(mod):
        rest = [f"{ref}:1", *(k for k, r in mod.PLUG_REFS.items() if r == ref)]
        out += [[a, n] for a in g["sweep"] for n in rest]
    # the board's column: only against the base and the parts under it
    keep = {"base", "ref_sen66:1", "ref_tongue:1"}
    out += [["board_in", n] for n in everything if n not in keep and n != "board_in"]
    # the SEN66's extremes: against all but the SEN66 itself, its own plug room and cable, each other and the probes
    sen_own = {"ref_sen66:1", "ko_plug_sen66", "ko_gh_1", *g["ext"], *g["sweep"], "board_in"}
    out += [[e, n] for e in g["ext"] for n in everything if n in sen_own and n != e]
    # the tabs' flex room: against everything but the other probes
    out += _pairs(g["flex"]) + [[f, n] for f in g["flex"] for n in (*g["board_in"], *g["ext"])]
    return out


def _among(pairs: list[list[str]], names) -> list[list[str]]:
    keep = set(names)
    return [p for p in pairs if p[0] in keep and p[1] in keep]


def sweep_chunks(mod, s) -> tuple[list[list[dict]], list[list[list[str]]]]:
    """The sweep's copies in chunks of whole raises, and each chunk's run's excluded pairs: one chunk (the main run's
    exclusions, unchanged) when they fit EXCLUDE_MAX, else as few as fit. A further chunk's run leaves out every pair
    of what is not the sweep (the main run checked them) besides the main run's exclusions among its bodies."""
    excl, sw = exclusions(mod, s), sweeps(s, mod)
    if len(excl) <= EXCLUDE_MAX:
        return [sw], [excl]
    g = _groups(mod, s)
    static = [*_parts(mod), *(f"{r}:1" for r in mod.REFS), *g["ko"], *g["board_in"], *g["ext"], *g["flex"]]
    done = [[r, r] for r in (f"{r}:1" for r in mod.REFS)] + _pairs(static)
    per = len(_shell_parts(mod)) + len(_riders(mod))           # copies per raise (SHELL_PARTS, the riders)
    for k in range(2, len(sw) // per + 1):
        n = -(-len(sw) // per // k) * per
        chunks = [sw[i:i + n] for i in range(0, len(sw), n)]
        runs = [_among(excl, [*static, *_names(chunks[0])])]
        for ch in chunks[1:]:
            own = set(_names(ch))
            runs.append(done + [p for p in _among(excl, [*static, *own]) if p[0] in own or p[1] in own])
        if all(len(r) <= EXCLUDE_MAX for r in runs):
            return chunks, runs
    raise RuntimeError("the sweep does not fit EXCLUDE_MAX in chunks of one raise")


def _low_box(c) -> dict:
    """A low probe's slab (a `low_probes` entry is the slab, or (slab, expected open area, depth))."""
    return c[0] if isinstance(c, tuple) else c


def check_script(mod, save: Path | None = None, budget_s: float = 900) -> dict:
    s = mod.build()
    chunks, runs = sweep_chunks(mod, s)
    steps = [{"command": "component.insert_design", "params": {"path": str(pl["path"]), "matrix": pl["matrix"]}}
             for pl in mod.placements(s)]
    steps += mod.keepouts(s) + chunks[0] + mod.board_column(s) + mod.extremes(s) + flex_probes(mod, s)
    mark = {"interference": len(steps)}
    steps.append({"command": "inspect.interference", "params": {"budget_s": budget_s, "exclude_pairs": runs[0]}})
    mark["measure"] = len(steps)
    steps.append({"command": "inspect.measure", "params": {"summary": True}})
    # a tall case's further raises, each chunk in a run of its own once the last chunk's copies are gone
    for prev, ch, excl in zip(chunks, chunks[1:], runs[1:]):
        steps.append({"command": "timeline.delete", "params": {"features": _names(prev)}})
        steps += ch
        mark.setdefault("sweep_more", []).append(len(steps))
        steps.append({"command": "inspect.interference", "params": {"budget_s": budget_s, "exclude_pairs": excl}})
    # the windows (and the inlays) nudged along x: they must meet the shell (they fill their recesses exactly)
    nudged = [_moved(f"{_tag(body)}_nx", body, (NUDGE, 0, 0)) for body in (*WINDOWS, *_inlays(mod))]
    steps += nudged
    mark["nudge"] = len(steps)
    steps.append({"command": "inspect.interference", "params": {"budget_s": 120, "bodies": [*_names(nudged), "shell"],
                                                                "exclude_pairs": _pairs(_names(nudged))}})
    # the openings' areas and the low slabs (probes that overlap the walls they are in by design)
    ops = [c for c, *_ in mod.opening_probes(s)]
    lows = [_low_box(c) for c in mod.low_probes(s)]
    steps += ops + lows
    mark["openings"] = len(steps)
    names_o, walls = _names(ops + lows), _openings_in(mod)
    steps.append({"command": "inspect.interference", "params": {"budget_s": 300, "bodies": [*names_o, *walls],
                                                                "exclude_pairs": _pairs(names_o) + _pairs(list(walls))}})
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


def _rides(mod, s) -> tuple[list, float]:
    """(regions, bound): where a raised shell may overlap the base as its snaps ride over, and how much at most. The
    model's own `snap_rides(s)` where it gives them (B: its locking catches over their pads), else the layout's snap
    strips: per side the ridge's part past the face it rides on (the pad's, or with tab_on "base" the wall's), a
    triangle snap_bump deep and 2 snap_bump high, along snap_len."""
    if hasattr(mod, "snap_rides"):
        regions, bound = mod.snap_rides(s)
        return list(regions), bound * RIDE_MARGIN + VOL_EPS
    strips = list(SL.snap_strips(mod.LAYOUT).values())
    return strips, len(strips) * s.v("snap_len * snap_bump * snap_bump") * RIDE_MARGIN + VOL_EPS


def _bitten(p: dict, bites) -> bool:
    """An overlap of the board with the base that is a designed bite (`board_bites`): inside one bite's region and no
    more than its bound."""
    regions, bound = bites
    return any(_inside(p["bbox"], r) for r in regions) and p["volume_mm3"] <= bound * RIDE_MARGIN + VOL_EPS


def classify(mod, s, res: dict) -> dict:
    """Sort the main run's overlaps into the faults of each check. A model with `board_bites` (B: the grip's bump) gets
    `board_grip`, the board's designed bites (going in, and ref_main at rest); with inlays (B's labels) `labels_mm3`,
    each inlay's overlap with the shell at rest."""
    g = _groups(mod, s)
    regions, ride = _rides(mod, s)
    bites = mod.board_bites(s) if hasattr(mod, "board_bites") else None
    rider = mod.rider_bites(s) if hasattr(mod, "rider_bites") else None
    rest = mod.rest_bites(s) if hasattr(mod, "rest_bites") else None
    inlays = _inlays(mod)
    sweep = set(g["sweep"])
    out = {"interference": [], "shell_base": [], "sweep": [], "board_in": [], "extremes": [], "flex_room": [],
           "snap_engage": False, "windows_mm3": 0.0}
    if bites is not None:
        out["board_grip"] = []
    if rider is not None:
        out["rider_grip"] = []
    if rest is not None:
        out["rest_grip"] = []
    if inlays:
        out["labels_mm3"] = dict.fromkeys(inlays, 0.0)
    for p in res["interferences"]:
        a, b = _who(p, "a"), _who(p, "b")
        pair, vol = {a, b}, p["volume_mm3"]
        win = pair & {"window_co2", "window_pm"}
        if pair & set(g["flex"]):
            if vol > VOL_EPS:
                out["flex_room"].append(_txt(p))
        elif pair & sweep:
            up = next(iter(pair & sweep))
            if up.startswith("shell_up_") and pair == {up, "base"} and _snap_ride(p, regions, ride):
                out["snap_engage"] = True
            elif vol > VOL_EPS:
                out["sweep"].append(_txt(p))
        elif "board_in" in pair:
            if vol > VOL_EPS:
                bite = bites is not None and pair == {"board_in", "base"} and _bitten(p, bites)
                out["board_grip" if bite else "board_in"].append(_txt(p))
        elif pair & set(g["ext"]):
            if vol > VOL_EPS:
                out["extremes"].append(_txt(p))
        elif pair == {"shell", "base"}:
            if vol > VOL_EPS:
                out["shell_base"].append(_txt(p))
        elif win and pair <= {"shell", "window_co2", "window_pm"} and len(win) == 1:
            out["windows_mm3"] += vol
        elif len(pair) == 2 and "shell" in pair and pair & set(inlays):
            out["labels_mm3"][next(iter(pair & set(inlays)))] += vol
        elif bites is not None and pair == {"base", "ref_main"} and vol > VOL_EPS and _bitten(p, bites):
            out["board_grip"].append(_txt(p))
        elif (rest is not None and vol > VOL_EPS and len(pair) == 2 and "base" in pair and (pair - {"base"}) <= set(rest)
              and _bitten(p, rest[next(iter(pair - {"base"}))])):
            out["rest_grip"].append(_txt(p))
        elif (rider is not None and vol > VOL_EPS and len(pair) == 2 and "shell" in pair and pair & set(_riders(mod))
              and _inside(p["bbox"], _hull(rider[0])) and vol <= rider[1] * RIDE_MARGIN + VOL_EPS):
            out["rider_grip"].append(_txt(p))
        elif vol > VOL_EPS:
            out["interference"].append(_txt(p))
    return out


def _hull(regions) -> tuple:
    """The box round boxes (x0, y0, z0, x1, y1, z1)."""
    return (*(min(b[i] for b in regions) for i in range(3)), *(max(b[i + 3] for b in regions) for i in range(3)))


def _snap_ride(p: dict, strips: list, ride: float) -> bool:
    """A raised shell's overlap with the base that is the ridges riding over the pads: within the snap strips' (or the
    model's ride regions') extent (the run reports one box for a pair, round both sides), each end of it in one, and
    no more than `ride`."""
    lo = [min(b[i] for b in strips) for i in range(3)]
    hi = [max(b[i + 3] for b in strips) for i in range(3)]
    bb = p["bbox"]
    ends_in = all(any(_inside({"min": c, "max": c}, b) for b in strips) for c in (bb["min"], bb["max"]))
    return _inside(bb, (*lo, *hi)) and ends_in and p["volume_mm3"] <= ride


def open_areas(mod, s, res: dict) -> tuple[dict, dict, list[str]]:
    """({kind: mm2, probe: mm2}, {probe: expected mm2}, low faults) from the openings run: each probe's open area is
    (its volume - its overlap with the parts it is in, OPENINGS_IN) / its own depth."""
    got = {}
    for p in res["interferences"]:
        n = p["a"] if p["a"].startswith(("op_", "low_")) else p["b"]
        got[n] = got.get(n, 0.0) + p["volume_mm3"]
    areas: dict = {}
    expect: dict = {}
    for c, kind, exp, depth in mod.opening_probes(s):
        n = c["params"]["body_name"]
        a = (A._volume(c, s) - got.get(n, 0.0)) / s.v(depth)
        areas[n] = a
        areas[kind] = areas.get(kind, 0.0) + a
        if exp is not None:
            expect[n] = s.v(exp)
    low = []
    for entry in mod.low_probes(s):
        c = _low_box(entry)
        n = c["params"]["body_name"]
        miss = A._volume(c, s) - got.get(n, 0.0)
        if isinstance(entry, tuple):                # one opening the model accounts for: its area, and no more
            exp, depth = s.v(entry[1]), s.v(entry[2])
            areas[n], expect[n] = miss / depth, exp
            if miss > exp * depth * LOW_EXPECT_MARGIN + LOW_EPS:
                low.append(f"{n}: {miss / depth:.2f} mm2 open under the 10 mm rule, {exp:.2f} expected")
        elif miss > LOW_EPS:
            low.append(f"{n}: {miss:.2f} mm3 not material under the 10 mm rule")
    return areas, expect, low


PAIR_STATS = ("checked", "pairs_candidate", "pairs_cleared", "pairs_excluded", "pairs_intersected", "pairs_not_checked",
              "skipped_pairs")


def _finished(res: dict, what: str) -> dict:
    """An interference run's result, or an error when it stopped early."""
    if res.get("budget_exceeded") or res.get("truncated"):
        raise RuntimeError(f"the {what} run did not finish: budget_exceeded {res.get('budget_exceeded')}, "
                           f"truncated {res.get('truncated')}")
    return res


def _distance(res: dict, what: str) -> float:
    d = A._near(res)
    if not math.isfinite(d):
        raise RuntimeError(f"{what}: the clearance found nothing (inf): the probes are missing or out of range")
    return d


def run(mod, cli: str | None = None) -> dict:
    sc = check_script(mod)
    s = mod.build()
    res = A.run_commands(sc["commands"], f"{mod.DESIGN}-check", ENCLOSURE / mod.OUTPUT, cli)
    m = sc["mark"]
    main = _finished(res[m["interference"]], "main interference")
    more = [_finished(res[i], "sweep chunk") for i in m.get("sweep_more", [])]
    nudge = _finished(res[m["nudge"]], "windows nudge")
    opening = _finished(res[m["openings"]], "openings")
    out = classify(mod, s, {"interferences": [p for r in (main, *more) for p in r["interferences"]]})
    nudged = {}                               # per nudged body: its overlap with the shell
    for p in nudge["interferences"]:
        n = p["b"] if p["a"] == "shell" else p["a"]
        nudged[n] = nudged.get(n, 0.0) + p["volume_mm3"]
    wins = {f"{_tag(w)}_nx" for w in WINDOWS}
    out["windows"] = {"overlap_mm3": out.pop("windows_mm3"), "nudged_mm3": sum(v for n, v in nudged.items() if n in wins)}
    if "labels_mm3" in out:
        out["labels"] = {b: {"overlap_mm3": v, "nudged_mm3": nudged.get(f"{_tag(b)}_nx", 0.0)} for b, v in out.pop("labels_mm3").items()}
    out["open_mm2"], out["open_expect"], out["low"] = open_areas(mod, s, opening)
    out["apart_mm"] = _distance(res[m["clearance"]], "intake to outlet")
    out["antenna_mm"] = _distance(res[m["clearance"] + 1], "antenna to SEN66")
    out["unchecked"] = [*(u for r in (main, *more) for u in r.get("unchecked", [])), *nudge.get("unchecked", []),
                        *opening.get("unchecked", [])]
    out["pairs"] = {k: main.get(k) for k in PAIR_STATS} | {"ms": main.get("ms")}
    if more:                                  # the runs' counts summed (the further chunks' own pairs)
        out["pairs"] = {k: sum(r.get(k) or 0 for r in (main, *more)) for k in (*PAIR_STATS, "ms")}
    out["sweep_dz"] = sweep_dz(s.v("case_h"))
    out["measure"] = res[m["measure"]]
    return out


# --- the model contract -------------------------------------------------------------------------------

CONTRACT_ATTRS = ("DESIGN", "OUTPUT", "LAYOUT", "REFS", "PLUG_REFS", "build", "placements", "keepouts", "opening_probes",
                  "low_probes", "board_column", "extremes", "antenna_probe")
CONTRACT_KO = ("ko_usb_plug", "ko_plug_sen66", "ko_gh_1")
CONTRACT_PARAMS = ("wall", "case_h", "snap_len", "snap_bump")


def contract_faults(mod) -> list[str]:
    """What a model module misses of the contract `run` relies on (the module docstring), as text; [] when none."""
    miss = [f"missing {a}" for a in CONTRACT_ATTRS if not hasattr(mod, a)]
    if miss:
        return miss
    out = []
    s = mod.build()
    parts = _parts(mod)
    if [b for b in parts if b not in s.bodies]:
        out.append(f"bodies {s.bodies} lack {[b for b in parts if b not in s.bodies]}")
    out += [f"parameter {n} missing" for n in CONTRACT_PARAMS if n not in s.params]
    if not hasattr(mod.LAYOUT, "snap_sides") or not hasattr(mod.LAYOUT, "snap_tab"):
        out.append("LAYOUT is not a shape_layout.Layout (snap_sides, snap_tab)")
    if tuple(mod.REFS) != ("ref_sen66", "ref_tongue", "ref_main"):
        out.append(f"REFS {mod.REFS}: the check names ref_sen66, ref_tongue, ref_main (sen66_body)")
    pls = mod.placements(s)
    if len(pls) != len(mod.REFS) or not all({"path", "matrix"} <= set(p) for p in pls):
        out.append("placements: one {path, matrix} per REFS entry")
    ko = _names(mod.keepouts(s))
    out += [f"keepouts: {n} is not ko_*" for n in ko if not n.startswith("ko_")]
    out += [f"keepouts lack {n}" for n in CONTRACT_KO if n not in ko]
    out += [f"PLUG_REFS: {k} not a keep-out or {r} not in REFS" for k, r in mod.PLUG_REFS.items() if k not in ko or r not in mod.REFS]
    ops = mod.opening_probes(s)
    if not all(isinstance(o, tuple) and len(o) == 4 for o in ops):
        out.append("opening_probes: (probe, kind, expected or None, depth) tuples")
    else:
        out += [f"opening probe {c['params'].get('body_name')} is not op_*" for c, *_ in ops if not str(c["params"].get("body_name")).startswith("op_")]
        kinds = {k for _, k, _, _ in ops}
        out += [f"opening_probes lack kind {k}" for k in ("intake", "outlet") if k not in kinds]
        for c, _, exp, depth in ops:
            try:
                s.v(depth)
                if exp is not None:
                    s.v(exp)
            except Exception as e:      # noqa: BLE001 - reported, not raised
                out.append(f"opening probe {c['params']['body_name']}: {e}")
    out += [f"low probe {n} is not low_*" for n in _names([_low_box(c) for c in mod.low_probes(s)]) if not n.startswith("low_")]
    out += [f"RIDES_WITH_SHELL: {r} not in REFS or no rider_box" for r in _riders(mod) if r not in mod.REFS or not hasattr(mod, "rider_box")]
    if "board_in" not in _names(mod.board_column(s)):
        out.append("board_column makes no board_in body")
    out += [f"extreme {n} is not ext_*" for n in _names(mod.extremes(s)) if not n.startswith("ext_")]
    if _names([mod.antenna_probe(s)]) != ["cl_antenna"]:
        out.append("antenna_probe is not the box cl_antenna")
    return out
