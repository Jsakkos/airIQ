"""Sliced Bambu Studio projects for the airQ and its joint test on a P1S (0.4 nozzle, AMS), on the textured PEI plate,
with no support anywhere (airq.PRINT_UNSLOPED is empty: every overhang is a named bridge, level hole or 45 deg cone).

  airq.p1s.gcode.3mf        four plates, three filaments (1 avocado PETG Matte, 2 clear PETG, 3 matte black PETG)
           plate 1  the hood (shell) turned 120 deg about x, with the dot as a part of the same object (filament 3)
           plate 2  the base, floor down
           plate 3  the zone wall, the light stops (led_mask, gap_stop) and the adapter keeper (filament 3), each its
                    own object
           plate 4  the light guide (filament 2): on plate 3 it would change filament on every layer
  airq-joint.p1s.gcode.3mf  the joint test (airq_joint): the hood piece and the base piece on one plate, filament 1

It is slice_shape_study's two-stage CLI round and settings patch (imported, not edited: that file stays as model B's
session keeps it), with the airQ's process preset (airq.process.json: B revision 1's changes, no support) and B's
committed filament presets (read, not rewritten), and each part's filament from airq.COLOURS.

    python enclosure/print/slice_airq.py                  # both
    python enclosure/print/slice_airq.py --job airq-joint # one (repeatable)
"""
from __future__ import annotations

import json
import math
import re
import sys
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import airq                    # noqa: E402
import airq_joint              # noqa: E402
import slice_shape_study as SS  # noqa: E402

JOBS = ("airq", "airq-joint")
PROCESS_NAME = "airQ @P1S"
PROCESS_JSON = HERE / "airq.process.json"
PROCESS_CHANGES = dict(SS.PROCESS_B1_CHANGES)       # walls 3, top and bottom 5, textured plate, support off
FILAMENT_ORDER = ("avocado", "clear", "black")       # AMS slots 1, 2, 3
JOB_FILAMENTS = {"airq": FILAMENT_ORDER, "airq-joint": ("avocado",)}
EXTRUDER = {k: i + 1 for i, k in enumerate(FILAMENT_ORDER)}
# every part not on filament 1, by its export's part name (slice_shape_study.set_part_extruders reads this table)
PART_EXTRUDER = {part: EXTRUDER[c] for part, c in airq.COLOURS.items() if EXTRUDER[c] != 1}
PLATE_GAP = 15.0           # between the objects of a plate that holds more than one

HOOD = "airq hood + dot"
BASE = "airq base"
SMALL = {"zone_wall": "airq zone wall", "light_guide": "airq light guide", "led_mask": "airq led mask",
         "gap_stop": "airq gap stop", "adapter_keeper": "airq adapter keeper"}
JOINT = {"hood": "airq-joint hood piece", "base": "airq-joint base piece"}

# Every "; FEATURE: Floating vertical shell" run of the projects (slice_shape_study.floating_shells), by plate and
# print height, and what it is (filled from the slice: a run not here fails the test).
FLOATING_ACCOUNTED: dict[str, list[tuple]] = {
    "airq": [(2, 4.5, 4.9, "base: solid layers that start over sparse infill between the sensor's rear (y 39.7) and the "
                           "plenum plate (y 42.7), x -39 to -18; no model face faces down there"),
             (2, 28.1, 28.5, "base: solid layers that start over sparse infill along the rear wall (y 53.1-53.5) either "
                             "side of the USB-C well, under the zone wall's seat (z 28.9); no model face faces down "
                             "there")],
    "airq-joint": [],
}


def project_name(job: str) -> str:
    return f"{job}.p1s.gcode.3mf"


def job_objects(job: str) -> list:
    """(name, export stem, parts, modifiers, per-object settings) per object."""
    if job == "airq-joint":
        return [(JOINT[p], "airq-joint", [p], [], {}) for p in airq_joint.PRINT_PARTS]
    return [(HOOD, "airq", ["shell", "dot"], [], {}), (BASE, "airq", ["base"], [], {}),
            *((name, "airq", [part], [], {}) for part, name in SMALL.items())]


def _row(bbox: dict, names: list) -> dict:
    """The objects side by side along x, PLATE_GAP apart, the row centred on the plate."""
    span = sum(bbox[n]["width"] for n in names) + PLATE_GAP * (len(names) - 1)
    assert span <= SS.BED - 20, f"{names} need {span:.0f} mm across"
    out, x = {}, SS.BED / 2 - span / 2
    for n in names:
        out[n] = (x + bbox[n]["width"] / 2, SS.BED / 2)
        x += bbox[n]["width"] + PLATE_GAP
    return out


def plate_columns(n: int) -> int:
    """Bambu Studio's plate grid: round(sqrt(n)) columns, one more when sqrt(n) rounds down (its compute_colum_count)."""
    r = round(math.sqrt(n))
    return r + 1 if math.sqrt(n) > r else r


def on_grid(plates: list) -> list:
    """The plates' centres moved from slice_shape_study.build_stage2's single row (plate p at x p * PLATE_PITCH) to
    Bambu Studio's grid (plate p at column p % cols, row p // cols, rows going to -y): with three plates the third is
    in the second row, and an object left in the row lies on no plate ("One of the plate is empty")."""
    cols = plate_columns(len(plates))
    out = []
    for p, (name, centres) in enumerate(plates):
        dx, dy = (p % cols - p) * SS.PLATE_PITCH, -(p // cols) * SS.PLATE_PITCH
        out.append((name, {o: (cx + dx, cy + dy) for o, (cx, cy) in centres.items()}))
    return out


def airq_plates(bbox: dict) -> list:
    """Plates of one filament each but the hood's (its flush dot is in a few layers): the small black parts on one, the
    clear light guide on its own; together they would change filament on every layer."""
    black = [n for p, n in SMALL.items() if PART_EXTRUDER.get(p) == EXTRUDER["black"]]
    clear = [n for p, n in SMALL.items() if PART_EXTRUDER.get(p) == EXTRUDER["clear"]]
    return on_grid([("hood + dot", {HOOD: (SS.BED / 2, SS.BED / 2)}), ("base", {BASE: (SS.BED / 2, SS.BED / 2)}),
                    ("zone wall, stops, keeper", _row(bbox, black)), ("light guide", _row(bbox, clear))])


def joint_plates(bbox: dict) -> list:
    return [("hood piece + base piece", _row(bbox, list(JOINT.values())))]


def presets(out_dir: Path = HERE) -> dict:
    """The airQ's process preset (written to out_dir) and B's committed filament presets (read)."""
    proc = SS.user_preset("process", SS.PROCESS_PARENT, PROCESS_NAME, PROCESS_CHANGES)
    path = Path(out_dir) / PROCESS_JSON.name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(proc, indent=4) + "\n", encoding="utf-8", newline="\n")
    fil = {k: json.loads(SS.FILAMENTS[k][3].read_text(encoding="utf-8")) for k in FILAMENT_ORDER}
    return {"process": proc, "process_path": path, "filament": fil,
            "pinned": {k: sorted(SS.calibration_changes(k)) for k in FILAMENT_ORDER}}


def job_presets(p: dict, job: str) -> dict:
    keys = JOB_FILAMENTS[job]
    return {"process": p["process"], "keys": keys, "filaments": [p["filament"][k] for k in keys],
            "pinned": [p["pinned"][k] for k in keys],
            "paths": [SS.MACHINE_JSON, p["process_path"], *(SS.FILAMENTS[k][3] for k in keys)]}


@contextmanager
def part_extruders():
    """slice_shape_study's stage 2 with this file's PART_EXTRUDER, and its part extruders also set on the object
    level of every object whose parts all share one filament (set_object_extruders)."""
    saved = SS.PART_EXTRUDER, SS.set_part_extruders
    SS.PART_EXTRUDER = PART_EXTRUDER
    SS.set_part_extruders = lambda ms, n, _parts=saved[1]: set_object_extruders(_parts(ms, n))
    try:
        yield
    finally:
        SS.PART_EXTRUDER, SS.set_part_extruders = saved


def set_object_extruders(ms: str) -> str:
    """model_settings.config with each object whose normal parts are all on one PART_EXTRUDER filament on that
    filament at the object level: Bambu Studio prints a one-part object on its object's extruder and drops the part's
    own (02.09; B's objects all mix parts, so slice_shape_study sets parts only)."""
    def fix(m):
        obj = m.group(0)
        names = [re.search(r'<metadata key="name" value="([^"]+)"/>', b).group(1)
                 for b in re.findall(r'<part id="\d+" subtype="normal_part"[^>]*>(.*?)</part>', obj, re.S)]
        es = {PART_EXTRUDER.get(n, 1) for n in names}
        if len(es) != 1 or es == {1}:
            return obj
        head, rest = obj.split("<part", 1)
        head = re.sub(r'(<metadata key="extruder" value=")\d+(")', rf"\g<1>{es.pop()}\2", head, count=1)
        return head + "<part" + rest

    return re.sub(r'<object id="\d+">.*?</object>', fix, ms, flags=re.S)


def slice_one(job: str, studio: Path, p: dict, out_dir: Path = HERE, build: Path = SS.BUILD) -> dict:
    plates = joint_plates if job == "airq-joint" else airq_plates
    with part_extruders():
        return SS.slice_job(job, project_name(job), job_objects(job), plates, studio, job_presets(p, job), out_dir, build)


def unaccounted_floating(job: str, project: Path) -> list[tuple]:
    bands = FLOATING_ACCOUNTED.get(job, [])
    return [r for r in SS.floating_shells(project)
            if not any(r[0] == pl and z0 <= r[1] and r[2] <= z1 for pl, z0, z1, _ in bands)]


def run(jobs=JOBS) -> int:
    studio = SS.studio_path()
    if not studio:
        print("Bambu Studio not found (install it or set BAMBU_STUDIO)")
        return 2
    found = SS.studio_version(studio)
    if found != SS.STUDIO_VERSION:
        print(f"warning: Bambu Studio {found or '(version unreadable)'}, not {SS.STUDIO_VERSION}: check the result")
    p = presets()
    status = 0
    for job in jobs:                         # one slicer process at a time
        info = slice_one(job, studio, p)
        print(job, info["stage"], info.get("error_string"), info["exit"],
              [(pl["id"], round(pl["total_predication"]), [round(f["total_used_g"], 2) for f in pl["filaments"]],
                pl.get("warning_message")) for pl in info.get("sliced_plates", [])])
        if info["stage"] != "done":
            status = 1
            continue
        # a plate's warning ("floating regions": a sharp tail starting in the air) is not kept in the project
        for pl in info.get("sliced_plates", []):
            if pl.get("warning_message"):
                print("  WARNING plate %d: %s" % (pl["id"], pl["warning_message"]))
                status = 1
        for r in SS.floating_shells(Path(info["out"])):
            print("  floating vertical shell: plate %d z %.1f-%.1f x %.1f-%.1f y %.1f-%.1f" % r)
        for r in unaccounted_floating(job, Path(info["out"])):
            print("  UNACCOUNTED floating vertical shell: plate %d z %.1f-%.1f" % r[:3])
            status = 1
    return status


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--job", action="append", choices=JOBS, help="the project to slice (repeatable); default both")
    a = ap.parse_args(argv)
    return run(tuple(a.job or JOBS))


if __name__ == "__main__":
    sys.exit(main())
