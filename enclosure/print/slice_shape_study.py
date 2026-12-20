"""Sliced Bambu Studio projects for the shape-study models on a P1S (0.4 nozzle, AMS), on the textured PEI plate.

Four projects, two plates each but the holder test's one:
  airq-mini-a.p1s.gcode.3mf        the study's model A (first build; only resliced with --model a)
           plate 1  the shell, front face down, with window_co2 and window_pm as parts of the same object
                    (shell = filament 1, avocado PETG Matte; windows = filament 2, clear PETG), tree supports
           plate 2  the base, floor down (filament 1)
  airq-mini-b.p1s.gcode.3mf        model B revision 2, no support anywhere
           plate 1  the hood, front face down, with the windows (filament 2) and the label inlays label_co2 and
                    label_pm (filament 3, matte black PETG) as parts of the same object
           plate 2  the L-base, floor down (filament 1)
  airq-mini-b-joint.p1s.gcode.3mf  B revision 1's joint test, filament 1 only, no support
           plate 1  the hood piece alone, cut face down, with a brim (about 30 mm tall on a 1.8 mm wall)
           plate 2  the base piece and the grip coupon, floor down
  airq-mini-b-holders.p1s.gcode.3mf  B revision 2's holder test, filament 1 only, no support
           plate 1  the tongue piece and the roof piece (front face down as the hood; the roof piece, cut face
                    down, with a brim) and the cradle piece (floor down)

The script writes the process and filament presets (flattened from Bambu Studio's system presets,
with the few keys this print changes and the owner's calibrated values, CALIBRATION), builds each project 3MF from
the committed exports, slices it with the Bambu Studio CLI, and fills `different_settings_to_system` in the result:
the CLI leaves it empty, and Bambu Studio then reopens the file at the parent presets' defaults, silently dropping
every change the presets make (found on the light-guide slice, on the unmerged branch claude/light-guide-tuning-459fda).
Written for Bambu Studio STUDIO_VERSION: the two stages and the patch work round that version's CLI.

    python enclosure/print/slice_shape_study.py                      # B, its joint test and its holder test
    python enclosure/print/slice_shape_study.py --model b-joint      # one (a, b, b-joint or b-holders; repeatable)
    python enclosure/print/slice_shape_study.py --calibrated         # first read the owner's calibrated presets

Needs Bambu Studio (BAMBU_STUDIO, or its default install path) and its system presets
(%APPDATA%/BambuStudio/system/BBL, written on its first start).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import uuid
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENC = HERE.parent
EXPORT = ENC / "export"
BUILD = ENC / ".build" / "print"
JOBS = ("a", "b", "b-joint", "b-holders")
DEFAULT_JOBS = ("b", "b-joint", "b-holders")          # A's committed project is the study's first build: resliced only on request

DEFAULT_STUDIO = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
STUDIO_VERSION = "02.09.02.65"           # the Bambu Studio (exe file version) B's projects were sliced with (A's: 02.06.00.51)
SYSTEM = Path(os.environ.get("APPDATA", "")) / "BambuStudio" / "system" / "BBL"
USER = Path(os.environ.get("APPDATA", "")) / "BambuStudio" / "user"    # <user id>/filament/<preset name>.json

MACHINE_JSON = HERE / "p1s_0.4.machine.json"
PROCESS_JSON = HERE / "shape_study.process.json"
PROCESS_B1_JSON = HERE / "shape_study_b1.process.json"
AVOCADO_JSON = HERE / "avocado_petg_matte.filament.json"
CLEAR_JSON = HERE / "clear_petg.filament.json"
BLACK_JSON = HERE / "black_petg_matte.filament.json"

PROCESS_PARENT = "0.20mm Standard @BBL X1C"
# Bambu's own PETG Matte profile (filament_id GFG03, the id the AMS reads off both matte spools), new in Bambu Studio
# 02.09. Its "@BBL X1C" variant lists only the X1 printers; this one lists the P1P and the P1S with the 0.4 nozzle.
AVOCADO_PARENT = "Bambu PETG Matte @BBL P1P 0.4 nozzle"
A_AVOCADO_PARENT = "Bambu PETG Basic @BBL X1C"    # what A's committed project (sliced on 02.06) inherits
CLEAR_PARENT = "Bambu PETG Translucent @BBL X1C"  # lists the P1S 0.4 nozzle itself
BLACK_PARENT = AVOCADO_PARENT

PROCESS_NAME = "airQ shape study @P1S"
PROCESS_B1_NAME = "airQ mini B revision 1 @P1S"
AVOCADO_NAME = "Bambu PETG Matte (avocado)"
CLEAR_NAME = "Bambu PETG Translucent (clear)"
BLACK_NAME = "Bambu PETG Matte (black)"
AVOCADO_COLOUR = "#A3B18A"
CLEAR_COLOUR = "#E6F0F2"
BLACK_COLOUR = "#1A1A1A"

# What this print changes from 0.20mm Standard @BBL X1C (enclosure/README.md, Shape study, Printing).
PROCESS_CHANGES = {
    "wall_loops": "3",                    # brief: walls 3, so the hole fields' walls are solid
    "top_shell_layers": "5",              # brief: top/bottom 5 (the parent's top is already 5)
    "bottom_shell_layers": "5",
    "curr_bed_type": "Textured PEI Plate",
    "enable_support": "1",                # the rear wall (the ceiling face down) spans the interior
    "support_type": "tree(auto)",         # the parent's already: stated, not changed
    "support_on_build_plate_only": "1",   # trees only from the bed, in through the open bottom
    "tree_support_branch_diameter": "5",  # thick trunks (parent 2): B's rear top rib's tree, the one that can't
    "tree_support_branch_diameter_angle": "10",  # reach the open bottom, stands as a 4 mm tube, not one line
    "support_filament": "1",              # supports in avocado: never the clear (the default picks
    "support_interface_filament": "1",    # whichever is loaded, and so put clear under the shell)
}
# B's (its revision 1 preset, kept for revision 2 and the joint and holder tests): the same, but no support anywhere
# (airq_mini_b.PRINT_UNSLOPED is empty, every bridge is in PRINT_BRIDGES), so the tree-support keys go and support is off (the parent's own "0").
_TREE_KEYS = ("support_type", "support_on_build_plate_only", "tree_support_branch_diameter",
              "tree_support_branch_diameter_angle")
PROCESS_B1_CHANGES = {**{k: v for k, v in PROCESS_CHANGES.items() if k not in _TREE_KEYS}, "enable_support": "0"}

# Each filament preset is its parent's settings, renamed for the spool and given its colour, plus the owner's
# calibrated values (CALIBRATION_KEYS; a value given as one string is set for every entry of the parent's list).
# All three are the parents' defaults until the owner sends the calibrated presets (--calibrated reads them,
# read_user_calibration). The owner's flow-dynamics result (K 0.030 for the avocado) is not here, nor read from their
# presets: Bambu Studio 02.09 calls the presets' pressure_advance and enable_pressure_advance "Useless for Bambu
# Printer" and writes no M900 for the P1S, which uses the K it stores for each AMS slot (README).
CALIBRATION_KEYS = ("nozzle_temperature", "filament_flow_ratio", "filament_retraction_length")
CALIBRATION: dict = {"avocado": {}, "clear": {}, "black": {}}
# the owner's calibrated presets in Bambu Studio (USER), by filament; --calibrated name=... changes one
CALIBRATED_PRESETS = {"avocado": AVOCADO_NAME, "clear": CLEAR_NAME, "black": BLACK_NAME}

# filament key: (preset name, parent, colour, committed path)
FILAMENTS = {
    "avocado": (AVOCADO_NAME, AVOCADO_PARENT, AVOCADO_COLOUR, AVOCADO_JSON),
    "clear": (CLEAR_NAME, CLEAR_PARENT, CLEAR_COLOUR, CLEAR_JSON),
    "black": (BLACK_NAME, BLACK_PARENT, BLACK_COLOUR, BLACK_JSON),
}
# per job: its process, and its filaments in AMS order (filament 1, 2, 3)
JOB_PROCESS = {"a": "a", "b": "b1", "b-joint": "b1", "b-holders": "b1"}
JOB_FILAMENTS = {"a": ("avocado", "clear"), "b": ("avocado", "clear", "black"), "b-joint": ("avocado",),
                 "b-holders": ("avocado",)}

# Identity keys: they name the preset; they are not settings it changes.
_IDENTITY = {"name", "inherits", "from", "instantiation", "setting_id", "print_settings_id",
             "filament_settings_id", "description", "filament_id", "compatible_printers",
             "compatible_printers_condition", "version", "is_custom_defined"}


def studio_path() -> Path | None:
    env = os.environ.get("BAMBU_STUDIO")
    if env:
        return Path(env) if Path(env).exists() else None
    return DEFAULT_STUDIO if DEFAULT_STUDIO.exists() else None


def studio_version(path: Path) -> str | None:
    """The exe's file version as Windows shows it ("02.06.00.51"), from its version resource; None where it can't
    be read (not Windows, no resource)."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes
    ver = ctypes.WinDLL("version")
    size = ver.GetFileVersionInfoSizeW(str(path), None)
    if not size:
        return None
    buf = ctypes.create_string_buffer(size)
    if not ver.GetFileVersionInfoW(str(path), 0, size, buf):
        return None
    ptr, n = ctypes.c_void_p(), wintypes.UINT()
    if not ver.VerQueryValueW(buf, "\\", ctypes.byref(ptr), ctypes.byref(n)) or n.value < 16:
        return None
    ffi = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_uint32 * 4)).contents   # VS_FIXEDFILEINFO's first four words
    ms, ls = ffi[2], ffi[3]                                                 # dwFileVersionMS, dwFileVersionLS
    return f"{ms >> 16:02d}.{ms & 0xFFFF:02d}.{ls >> 16:02d}.{ls & 0xFFFF:02d}"


# ---------------------------------------------------------------- presets

_index: dict | None = None


def _system_index() -> dict:
    global _index
    if _index is None:
        _index = {}
        for kind in ("machine", "process", "filament"):
            for f in (SYSTEM / kind).glob("*.json"):
                try:
                    d = json.loads(f.read_text(encoding="utf-8"))
                except (ValueError, UnicodeDecodeError):
                    continue
                if isinstance(d, dict) and "name" in d:
                    _index[(kind, d["name"])] = d
    return _index


def flatten(kind: str, name: str) -> dict:
    """A system preset with its `inherits` chain and `include` templates resolved."""
    d = _system_index()[(kind, name)]
    out: dict = {}
    if d.get("inherits"):
        out.update(flatten(kind, d["inherits"]))
    for inc in d.get("include", []):
        out.update(flatten(kind, inc))
    out.update({k: v for k, v in d.items() if k != "include"})
    return out


def user_preset(kind: str, parent: str, name: str, changes: dict, extra: dict | None = None) -> dict:
    p = flatten(kind, parent)
    p.update(changes)
    p.update(extra or {})
    p["name"] = name
    p["inherits"] = parent
    p["from"] = "User"
    p["instantiation"] = "true"
    p.pop("setting_id", None)
    p.pop("description", None)
    if kind == "process":
        p["print_settings_id"] = name
    else:
        p["filament_settings_id"] = [name]
    return p


def changed_keys(kind: str, preset: dict, pinned=()) -> list[str]:
    """Keys whose value differs from the parent system preset, and the `pinned` keys (the calibrated values, listed
    even where they equal the parent's today), as Bambu Studio's `different_settings_to_system` entry for this
    preset."""
    parent = flatten(kind, preset["inherits"])
    return sorted({k for k in preset if k not in _IDENTITY and preset[k] != parent.get(k)} | set(pinned))


def _fit(parent_value, value):
    """A calibrated value in the parent's form: one string is set for every entry of the parent's list (the
    BBL filament presets carry two, one per nozzle volume type), a list is kept."""
    if isinstance(value, list):
        return value
    if isinstance(parent_value, list):
        return [str(value)] * max(1, len(parent_value))
    return [str(value)]                    # per-filament keys missing from the parent are lists


def calibration_changes(key: str) -> dict:
    """The owner's calibrated values for one filament (CALIBRATION[key]), in the parent preset's form."""
    parent = flatten("filament", FILAMENTS[key][1])
    return {k: _fit(parent.get(k), v) for k, v in CALIBRATION.get(key, {}).items()}


def write_presets(out_dir: Path = HERE, jobs=JOBS) -> dict:
    """The presets: the two processes (A's and B's, named for revision 1) and the three filaments, with the owner's calibrated
    values (CALIBRATION); those the `jobs` use are written to out_dir (by default the committed ones next to this
    script, so slicing B leaves A's process preset as A's project was sliced with). Returns {"process": {name:
    preset}, "filament": {key: preset}, "pinned": {key: calibrated keys}, "path": {name or key: path}}; job_presets
    picks a job's set."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out: dict = {"process": {}, "filament": {}, "pinned": {}, "path": {}}
    for name, pname, changes, path in (("a", PROCESS_NAME, PROCESS_CHANGES, PROCESS_JSON),
                                       ("b1", PROCESS_B1_NAME, PROCESS_B1_CHANGES, PROCESS_B1_JSON)):
        out["process"][name] = user_preset("process", PROCESS_PARENT, pname, changes)
        out["path"][name] = out_dir / path.name
    for key, (fname, parent, colour, path) in FILAMENTS.items():
        cal = calibration_changes(key)
        out["filament"][key] = user_preset("filament", parent, fname, cal, {"default_filament_colour": [colour]})
        out["pinned"][key] = sorted(cal)
        out["path"][key] = out_dir / path.name
    used = {JOB_PROCESS[j] for j in jobs} | {k for j in jobs for k in JOB_FILAMENTS[j]}
    for name, d in (*out["process"].items(), *out["filament"].items()):
        if name in used:
            out["path"][name].write_text(json.dumps(d, indent=4) + "\n", encoding="utf-8", newline="\n")
    return out


def job_presets(presets: dict, job: str) -> dict:
    """A job's presets: {"process", "filaments": [preset, ...] in AMS order, "keys", "pinned", "paths": machine,
    process, filament 1, ...}."""
    proc, keys = JOB_PROCESS[job], JOB_FILAMENTS[job]
    return {"process": presets["process"][proc], "keys": keys,
            "filaments": [presets["filament"][k] for k in keys],
            "pinned": [presets["pinned"][k] for k in keys],
            "paths": [MACHINE_JSON, presets["path"][proc], *(presets["path"][k] for k in keys)]}


def read_user_calibration(name: str) -> dict:
    """The owner's calibrated values (CALIBRATION_KEYS) from their Bambu Studio user preset `name`
    (USER/<user id>/filament/<name>.json; not its pressure advance, inert on the P1S); {} when there is no such
    preset."""
    for path in sorted(USER.glob(f"*/filament/{name}.json")):
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, UnicodeDecodeError):
            continue
        return {k: d[k] for k in CALIBRATION_KEYS if k in d}
    return {}


def fold_calibration(names: dict | None = None) -> dict:
    """--calibrated: the owner's presets' values (read_user_calibration, by CALIBRATED_PRESETS with `names` over
    it) folded into CALIBRATION. Returns what was read, by filament."""
    found = {}
    for key, name in {**CALIBRATED_PRESETS, **(names or {})}.items():
        found[key] = read_user_calibration(name)
        CALIBRATION.setdefault(key, {}).update(found[key])
    return found


# ---------------------------------------------------------------- project 3MF
#
# The CLI cannot slice a hand-built project in one go: a 3MF that names Bambu Studio as its application
# but has no project_settings.config crashes it, and any other 3MF loads as plain meshes (its plates are
# dropped, and a part on filament 2 crashes the slicer's filament-map step: the map stays one entry
# long). So it is two passes. Stage 1: the plain 3MF, every part on filament 1, sliced, which gives a
# full Bambu project. Stage 2: that project with the windows put on filament 2 and the labels on 3 (PART_EXTRUDER),
# the objects moved to their plates, the project's filament lists made as long as the job's filaments, then sliced
# again.

_VERT = re.compile(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"')
_MESH = re.compile(rb"<mesh>.*?</mesh>", re.S)
BED = 256.0
PLATE_PITCH = BED * 1.2          # Bambu Studio puts plate n (from 0) at x = n * 1.2 beds: a fifth of a bed between plates
NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
      'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
WINDOWS = ("window_co2", "window_pm")
LABELS = ("label_co2", "label_pm")
PART_EXTRUDER = {**{w: 2 for w in WINDOWS}, **{lb: 3 for lb in LABELS}}   # every other part on filament 1

# Flush (mm³, purged on each change; the matrix is [from][to], in AMS order: avocado, clear, black). Bambu Studio's
# colour formula gives about 350-390 for avocado to clear and about 170 back; the clear windows show any avocado left
# in the nozzle through their whole 2.8 mm, so to the clear is set well over the formula, back to the avocado a little
# over it. The black hides what comes before it (200 into it); out of the black is the hardest change, most of all into
# the clear (600), then into the avocado (300).
FLUSH_TO_CLEAR = 450
FLUSH_TO_AVOCADO = 200
FLUSH = {("avocado", "clear"): FLUSH_TO_CLEAR, ("clear", "avocado"): FLUSH_TO_AVOCADO,
         ("avocado", "black"): 200, ("clear", "black"): 200,
         ("black", "clear"): 600, ("black", "avocado"): 300}


def flush_matrix(keys) -> list[str]:
    """flush_volumes_matrix for the filaments `keys` in AMS order, row-major [from][to]."""
    return [str(0 if a == b else FLUSH[(a, b)]) for a in keys for b in keys]


def read_mesh(path: Path) -> tuple[bytes, list[float], list[float]]:
    """The export's <mesh> element (kept byte for byte) and its bounding box."""
    s = zipfile.ZipFile(path).read("3D/3dmodel.model")
    mesh = _MESH.search(s).group(0)
    v = [tuple(float(c) for c in m.groups()) for m in _VERT.finditer(mesh)]
    return mesh, [min(p[i] for p in v) for i in range(3)], [max(p[i] for p in v) for i in range(3)]


def box_mesh(lo, hi) -> bytes:
    """A closed box, for support blockers."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    pts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
           (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    tris = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
            (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    return ("<mesh>\n    <vertices>\n"
            + "".join(f'     <vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>\n' for x, y, z in pts)
            + "    </vertices>\n    <triangles>\n"
            + "".join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in tris)
            + "    </triangles>\n   </mesh>").encode()


def _uuid() -> str:
    return str(uuid.uuid4())


def _zip_write(dest: Path, entries) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in entries:
            z.writestr(name, data)


def shell_name(model: str) -> str:
    return "airq-mini-b hood + windows + labels" if model == "b" else f"airq-mini-{model} shell + windows"


def base_name(model: str) -> str:
    return f"airq-mini-{model} base"


def joint_name(piece: str) -> str:
    return f"airq-mini-b-joint {piece}"


def holders_name(piece: str) -> str:
    return f"airq-mini-b-holders {piece}"


# The joint test's hood piece: about 30 mm tall on its 1.8 mm walls, so a brim holds it down (per object).
JOINT_HOOD_SETTINGS = {"brim_type": "outer_only", "brim_width": "5"}
# The holder test's roof piece: about 24 mm tall on its 1.8 mm roof and right wall (its cut face on the plate): a brim
HOLDERS_ROOF_SETTINGS = JOINT_HOOD_SETTINGS


def job_objects(job: str) -> list:
    """A job's objects, (name, export stem, parts, modifier volumes, per-object settings): A's shell with both windows
    as parts and its support blockers, and its base; B's hood (revision 2) with the windows and the labels as parts, and
    its L-base; the joint test's three pieces; the holder test's three pieces."""
    if job == "b-joint":
        stem = "airq-mini-b-joint"
        return [(joint_name("hood"), stem, ["hood"], [], JOINT_HOOD_SETTINGS),
                (joint_name("base"), stem, ["base"], [], {}),
                (joint_name("grip"), stem, ["grip"], [], {})]
    if job == "b-holders":
        stem = "airq-mini-b-holders"
        return [(holders_name("tongue"), stem, ["tongue"], [], {}),
                (holders_name("roof"), stem, ["roof"], [], HOLDERS_ROOF_SETTINGS),
                (holders_name("cradle"), stem, ["cradle"], [], {})]
    stem = f"airq-mini-{job}"
    if job == "b":                                   # no support, so no blockers
        return [(shell_name(job), stem, ["shell", *WINDOWS, *LABELS], [], {}),
                (base_name(job), stem, ["base"], [], {})]
    return [(shell_name(job), stem, ["shell", *WINDOWS], support_blockers(job), {}),
            (base_name(job), stem, ["base"], [], {})]


def stage1_layout(boxes: list) -> list:
    """(dx, dy) per (lo, hi) box: side by side 20 apart from x 20, in rows (20 apart, the block centred on
    y 128) where they don't fit across the bed, so stage 1 fits on its plate unarranged."""
    rows, x_at = [[]], 0.0
    for i, (lo, hi) in enumerate(boxes):
        if rows[-1] and x_at + 20 + hi[0] - lo[0] > BED:
            rows.append([])
            x_at = 0.0
        rows[-1].append((i, x_at + 20 - lo[0]))
        x_at += hi[0] - lo[0] + 20
    depth = [max(boxes[i][1][1] - boxes[i][0][1] for i, _ in row) for row in rows]
    y_at = BED / 2 - (sum(depth) + 20 * (len(rows) - 1)) / 2
    out = [None] * len(boxes)
    for row, d in zip(rows, depth):
        for i, dx in row:
            lo, hi = boxes[i]
            out[i] = (dx, y_at + d / 2 - (lo[1] + hi[1]) / 2)
        y_at += d + 20
    return out


def build_stage1(objects: list, title: str, dest: Path) -> Path:
    """The plain 3MF: the objects (job_objects' tuples; the modifiers are (name, subtype, mesh) in the object's
    frame; the per-object settings as the object's metadata), every part on filament 1, in the exports' own frames,
    laid out by stage1_layout."""
    root, settings, files = [], [], {}
    next_id = 1
    loaded = []
    for oname, stem, parts, modifiers, _ in objects:
        meshes = [(p, "normal_part", *read_mesh(EXPORT / f"{stem}-{p}.3mf")) for p in parts]
        lo = [min(m[3][i] for m in meshes) for i in range(3)]
        hi = [max(m[4][i] for m in meshes) for i in range(3)]
        loaded.append((meshes, lo, hi))
    shift = stage1_layout([(lo, hi) for _, lo, hi in loaded])
    for idx, ((oname, _, _, modifiers, obj_settings), (meshes, lo, hi)) in enumerate(zip(objects, loaded)):
        all_parts = [(n, st, mesh) for n, st, mesh, _, _ in meshes] + list(modifiers)
        sub = f"3D/Objects/object_{idx + 1}.model"
        objs, comps, psets = [], [], []
        for pname, subtype, mesh in all_parts:
            pid, next_id = next_id, next_id + 1
            objs.append(f'  <object id="{pid}" p:UUID="{_uuid()}" type="model">\n   '.encode() + mesh + b"\n  </object>\n")
            comps.append(f'    <component p:path="/{sub}" objectid="{pid}" p:UUID="{_uuid()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>')
            extr = '\n      <metadata key="extruder" value="1"/>' if subtype == "normal_part" else ""
            psets.append(f'    <part id="{pid}" subtype="{subtype}">\n      <metadata key="name" value="{pname}"/>\n'
                         f'      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>{extr}\n    </part>')
        oid, next_id = next_id, next_id + 1
        files[sub] = (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {NS}>\n'
                      ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n').encode() \
            + b"".join(objs) + b" </resources>\n <build/>\n</model>\n"
        t = (*shift[idx], -lo[2])                # stage 2 moves them to their plates
        root.append((oid, comps, "1 0 0 0 1 0 0 0 1 %.6f %.6f %.6f" % t, sub))
        extra = "".join(f'    <metadata key="{k}" value="{v}"/>\n' for k, v in obj_settings.items())
        settings.append(f'  <object id="{oid}">\n    <metadata key="name" value="{oname}"/>\n'
                        '    <metadata key="extruder" value="1"/>\n' + extra + "\n".join(psets) + "\n  </object>")
    res = "\n".join(f'  <object id="{oid}" p:UUID="{_uuid()}" type="model">\n   <components>\n'
                    + "\n".join(c) + "\n   </components>\n  </object>" for oid, c, _, _ in root)
    items = "\n".join(f'  <item objectid="{oid}" p:UUID="{_uuid()}" transform="{t}" printable="1"/>'
                      for oid, _, t, _ in root)
    rel = '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
    _zip_write(dest, [
        ("[Content_Types].xml",
         '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
         ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
         ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
         ' <Default Extension="png" ContentType="image/png"/>\n</Types>\n'),
        ("_rels/.rels", rel + ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
         'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n'),
        ("3D/3dmodel.model",
         f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {NS}>\n'
         ' <metadata name="Application">airQ-slice_shape_study</metadata>\n'
         ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
         f' <metadata name="Title">{title}</metadata>\n'
         f' <resources>\n{res}\n </resources>\n <build p:UUID="{_uuid()}">\n{items}\n </build>\n</model>\n'),
        ("3D/_rels/3dmodel.model.rels", rel + "\n".join(
            f' <Relationship Target="/{sub}" Id="rel-{i + 1}" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            for i, (_, _, _, sub) in enumerate(root)) + "\n</Relationships>\n"),
        *files.items(),
        ("Metadata/model_settings.config",
         '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "\n".join(settings) + "\n</config>\n"),
    ])
    return dest


_STAGE1_DROP = re.compile(r"Metadata/(plate_.*|top_\d+\.png|pick_\d+\.png|slice_info\.config|"
                          r"filament_sequence\.json|_rels/model_settings\.config\.rels)$")


def model_plates(model: str) -> list:
    """A model's project: plate 1 the shell (B: the hood), plate 2 the base, each centred on its plate."""
    return [("hood + windows + labels" if model == "b" else "shell + windows", {shell_name(model): (BED / 2, BED / 2)}),
            ("base", {base_name(model): (BED / 2, BED / 2)})]


JOINT_GAP = 20.0        # the joint test's base piece and grip coupon, side by side on plate 2


def joint_plates(bbox: dict) -> list:
    """The joint test: plate 1 the hood piece alone, centred; plate 2 the base piece and the grip coupon side by side
    (x), JOINT_GAP apart, the pair centred."""
    base, grip = joint_name("base"), joint_name("grip")
    span = bbox[base]["width"] + JOINT_GAP + bbox[grip]["width"]
    x0 = BED / 2 - span / 2
    return [("hood piece", {joint_name("hood"): (BED / 2, BED / 2)}),
            ("base piece + grip coupon", {base: (x0 + bbox[base]["width"] / 2, BED / 2),
                                          grip: (x0 + span - bbox[grip]["width"] / 2, BED / 2)})]


HOLDERS_GAP = 15.0      # the holder test's three pieces, side by side on its one plate


def holders_plates(bbox: dict) -> list:
    """The holder test: one plate, the tongue piece, the roof piece and the cradle piece side by side (x), HOLDERS_GAP
    apart, the row centred."""
    names = [holders_name(p) for p in ("tongue", "roof", "cradle")]
    span = sum(bbox[n]["width"] for n in names) + HOLDERS_GAP * (len(names) - 1)
    x, centres = BED / 2 - span / 2, {}
    for n in names:
        centres[n] = (x + bbox[n]["width"] / 2, BED / 2)
        x += bbox[n]["width"] + HOLDERS_GAP
    return [("holders", centres)]


def _apply(t: list[float], p) -> tuple:
    """A 3MF transform (m00 m01 m02 m10 m11 m12 m20 m21 m22 m30 m31 m32, row vectors) applied to point p."""
    return tuple(p[0] * t[c] + p[1] * t[3 + c] + p[2] * t[6 + c] + t[9 + c] for c in range(3))


def stage1_bboxes(z: zipfile.ZipFile) -> dict:
    """{object name: bbox} as the CLI's result.json gives it with --arrange (x, y: the low corner; width, depth):
    each object's parts, not its modifier volumes, placed by its components and its build item. The unarranged
    CLI leaves the objects out of result.json."""
    root = z.read("3D/3dmodel.model").decode()
    ms = z.read("Metadata/model_settings.config").decode()
    names = dict(re.findall(r'<object id="(\d+)">\s*<metadata key="name" value="([^"]+)"/>', ms))
    solid = set(re.findall(r'<part id="(\d+)" subtype="normal_part"[^>]*>', ms))   # 02.09 adds a uuid attribute
    items = {o: [float(v) for v in t.split()] for o, t in re.findall(r'<item objectid="(\d+)"[^>]*?transform="([^"]+)"', root)}
    meshes: dict = {}
    out = {}
    for oid, body in re.findall(r'<object id="(\d+)"[^>]*>\s*<components>(.*?)</components>', root, re.S):
        pts = []
        for path, cid, t in re.findall(r'<component p:path="([^"]+)" objectid="(\d+)"[^>]*?transform="([^"]+)"', body):
            if cid not in solid:
                continue
            if path not in meshes:
                sub = z.read(path.lstrip("/"))
                meshes[path] = {m.group(1).decode(): m.group(2) for m in
                                re.finditer(rb'<object id="(\d+)"[^>]*>\s*(<mesh>.*?</mesh>)', sub, re.S)}
            tc = [float(v) for v in t.split()]
            pts += [_apply(items[oid], _apply(tc, [float(c) for c in m.groups()]))
                    for m in _VERT.finditer(meshes[path][cid])]
        lo = [min(q[i] for q in pts) for i in range(3)]
        hi = [max(q[i] for q in pts) for i in range(3)]
        out[names[oid]] = {"x": lo[0], "y": lo[1], "width": hi[0] - lo[0], "depth": hi[1] - lo[1]}
    return out


_PART = re.compile(r'(<part id="\d+" subtype="normal_part"[^>]*>)(.*?)(</part>)', re.S)


def set_part_extruders(ms: str, n: int) -> str:
    """model_settings.config with each part of PART_EXTRUDER on its filament, within that part's own <part> element:
    Bambu Studio 02.06 writes every part's extruder, 02.09 only where it differs from the object's (so a stage-1
    part has none, and one is added after its name)."""
    found = {}

    def fix(m):
        head, body, tail = m.groups()
        name = re.search(r'<metadata key="name" value="([^"]+)"/>', body).group(1)
        if name not in PART_EXTRUDER:
            return m.group(0)
        e = PART_EXTRUDER[name]
        assert e <= n, f"{name} on filament {e}, but the job has {n}"
        found[name] = found.get(name, 0) + 1
        if '<metadata key="extruder"' in body:
            body = re.sub(r'(<metadata key="extruder" value=")\d+(")', rf"\g<1>{e}\2", body)
        else:
            body = re.sub(r'(<metadata key="name" value="[^"]+"/>\n)', rf'\1      <metadata key="extruder" value="{e}"/>\n',
                          body, count=1)
        return head + body + tail

    out = _PART.sub(fix, ms)
    for name in found:
        assert found[name] == ms.count(f'<metadata key="name" value="{name}"/>'), name
    return out


def build_stage2(stage1: Path, dest: Path, plates, keys) -> Path:
    """Stage 1's project with each part of PART_EXTRUDER on its filament, the objects moved to their plates, and the
    project's per-filament lists as long as `keys` (the job's filaments, JOB_FILAMENTS). Gcode and thumbnails are
    dropped. plates: [(plate name, {object name: its bbox centre on that plate})], or a function of stage 1's bboxes
    ({name: bbox}) giving that list."""
    z = zipfile.ZipFile(stage1)
    ms = z.read("Metadata/model_settings.config").decode()
    names = dict(re.findall(r'<object id="(\d+)">\s*<metadata key="name" value="([^"]+)"/>', ms))
    bbox = stage1_bboxes(z)
    if callable(plates):
        plates = plates(bbox)
    plate_of = {name: (p, c) for p, (_, centres) in enumerate(plates) for name, c in centres.items()}
    assert set(plate_of) == set(names.values()), (sorted(plate_of), sorted(names.values()))
    place = {}                                   # object id -> (plate index, dx, dy)
    for oid, name in names.items():
        plate, (cx, cy) = plate_of[name]
        b = bbox[name]
        place[oid] = (plate, plate * PLATE_PITCH + cx - (b["x"] + b["width"] / 2), cy - (b["y"] + b["depth"] / 2))
    n = len(keys)

    def move(m):
        oid, attrs, t = m.group(1), m.group(2), [float(v) for v in m.group(3).split()]
        t[9] += place[oid][1]
        t[10] += place[oid][2]
        return f'<item objectid="{oid}"{attrs}transform="' + " ".join(f"{v:.6f}" for v in t) + '"'

    entries = []
    for info in z.infolist():
        name, data = info.filename, z.read(info.filename)
        if _STAGE1_DROP.match(name):
            continue
        if name == "3D/3dmodel.model":
            data = re.sub(r'<item objectid="(\d+)"([^>]*?)transform="([^"]+)"', move, data.decode()).encode()
        elif name == "Metadata/model_settings.config":
            s = data.decode()
            s = set_part_extruders(s, n)
            s = re.sub(r"  <plate>.*</plate>\n", "", s, flags=re.S)
            plate_xml = "".join(
                f'  <plate>\n    <metadata key="plater_id" value="{p + 1}"/>\n'
                f'    <metadata key="plater_name" value="{plate_name}"/>\n'
                '    <metadata key="locked" value="false"/>\n'
                '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
                f'    <metadata key="filament_maps" value="{" ".join(["1"] * n)}"/>\n'
                f'    <metadata key="filament_volume_maps" value="{" ".join(["0"] * n)}"/>\n'
                + "".join(f'    <model_instance>\n      <metadata key="object_id" value="{oid}"/>\n'
                          '      <metadata key="instance_id" value="0"/>\n    </model_instance>\n'
                          for oid, (q, _, _) in sorted(place.items()) if q == p)
                + '  </plate>\n'
                for p, (plate_name, _) in enumerate(plates))
            data = s.replace("  <assemble>", plate_xml + "  <assemble>").encode()
        elif name == "Metadata/project_settings.config":
            cfg = json.loads(data)
            k = len(plates)                      # one prime tower position per plate
            cfg.update({
                "filament_colour": [FILAMENTS[key][2] for key in keys],
                "filament_map": ["1"] * n, "filament_nozzle_map": ["1"] * n, "filament_volume_map": ["0"] * n,
                "flush_volumes_matrix": flush_matrix(keys),
                "wipe_tower_x": [cfg["wipe_tower_x"][0]] * k, "wipe_tower_y": [cfg["wipe_tower_y"][0]] * k,
            })
            data = json.dumps(cfg, indent=4).encode()
        elif name == "_rels/.rels":
            data = re.sub(rb' ?<Relationship Target="/Metadata/plate[^>]*/>\n', b"", data)
        entries.append((name, data))
    _zip_write(dest, entries)
    return dest


# ---------------------------------------------------------------- support blockers (model A only)
#
# B (revision 1 and 2) needs no support, so it has no blockers. A's shell prints face down with tree supports from the bed
# only (`support_on_build_plate_only`): every tree reaches the plate through the shell's open bottom, so none stands on
# the face, a window or a wall.
# Two kinds of blocker volume keep the trees out of the face itself:

FACE_SLAB_TOP = 2.2   # the face wall is 1.8 thick (`wall`); B's button pocket roof is at 1.76
HOLE_PROBE_Z = 1.0    # a plane through the face wall, for finding the holes through it
HOLE_MARGIN = 1.0     # blocker margin round a hole field


def face_slab_blocker(lo, hi):
    """Over the whole face, from below the bed to FACE_SLAB_TOP: no support in the debossed labels and
    ring (0.4 and 0.3 deep: their roofs are bridged) or in B's sealed button pocket (1.0 high, bridged)."""
    return ("blocker: face slab", "support_blocker",
            box_mesh((lo[0] - 1, lo[1] - 1, -1.0), (hi[0] + 1, hi[1] + 1, FACE_SLAB_TOP)))


def face_hole_fields(mesh: bytes, min_holes: int = 3) -> list[tuple[float, float, float, float]]:
    """(x0, x1, y0, y1) of each field of airflow holes through the face: the closed loops under 3 mm
    across in the section at HOLE_PROBE_Z, grouped when they are less than 2 mm apart."""
    v = [tuple(float(c) for c in m.groups()) for m in _VERT.finditer(mesh)]
    tris = [tuple(int(i) for i in m.groups()) for m in
            re.finditer(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', mesh)]
    z = HOLE_PROBE_Z
    key = lambda p: (round(p[0], 4), round(p[1], 4))
    adj: dict = {}
    for t in tris:
        p = [v[i] for i in t]
        if not (min(q[2] for q in p) < z < max(q[2] for q in p)):
            continue
        cut = []
        for a, b in ((p[0], p[1]), (p[1], p[2]), (p[2], p[0])):
            if (a[2] - z) * (b[2] - z) < 0:
                u = (z - a[2]) / (b[2] - a[2])
                cut.append(key((a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1]))))
        if len(cut) == 2:
            adj.setdefault(cut[0], []).append(cut[1])
            adj.setdefault(cut[1], []).append(cut[0])
    seen, holes = set(), []
    for start in adj:
        if start in seen:
            continue
        loop, stack = [], [start]
        while stack:
            q = stack.pop()
            if q in seen:
                continue
            seen.add(q)
            loop.append(q)
            stack.extend(adj[q])
        xs, ys = [q[0] for q in loop], [q[1] for q in loop]
        if max(max(xs) - min(xs), max(ys) - min(ys)) < 3.0:
            holes.append([min(xs), max(xs), min(ys), max(ys), 1])
    fields: list = []
    for h in holes:
        hit = [f for f in fields if f[0] - 2 <= h[1] and h[0] <= f[1] + 2 and f[2] - 2 <= h[3] and h[2] <= f[3] + 2]
        for f in hit:
            fields.remove(f)
            h = [min(h[0], f[0]), max(h[1], f[1]), min(h[2], f[2]), max(h[3], f[3]), h[4] + f[4]]
        fields.append(h)
    return [tuple(f[:4]) for f in fields if f[4] >= min_holes]


def support_blockers(model: str) -> list:
    """The face-slab blocker, and a column over each airflow hole field in the face (the first build of B had an
    intake there; A has none), from the bed to the top of the shell: no tree tip stands over a hole, so no tree is
    rooted in one. A blocker only removes tips, not trunks."""
    mesh, lo, hi = read_mesh(EXPORT / f"airq-mini-{model}-shell.3mf")
    out = [face_slab_blocker(lo, hi)]
    for i, (x0, x1, y0, y1) in enumerate(face_hole_fields(mesh)):
        m = HOLE_MARGIN
        out.append((f"blocker: face hole field {i + 1}", "support_blocker",
                    box_mesh((x0 - m, y0 - m, -1.0), (x1 + m, y1 + m, hi[2] + 1.0))))
    return out


# ---------------------------------------------------------------- slice and patch

def slice_project(project: Path, outdir: Path, out_name: str, studio: Path, arrange: bool, paths: list) -> dict:
    """Slice every plate with the CLI, with the presets `paths` (machine, process, filament 1, ...).
    Returns its result.json (return_code 0 when it sliced) plus the command, the exit code and the log's path."""
    outdir.mkdir(parents=True, exist_ok=True)
    result = outdir / "result.json"
    if result.exists():
        result.unlink()
    cmd = [str(studio), "--slice", "0", "--arrange", "1" if arrange else "0",
           "--load-settings", f"{paths[0]};{paths[1]}",
           "--load-filaments", ";".join(str(p) for p in paths[2:]),
           "--outputdir", str(outdir), "--export-3mf", out_name, str(project)]
    proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    log = outdir / f"{Path(out_name).stem}.log"
    log.write_text(proc.stdout + proc.stderr, encoding="utf-8")
    info = json.loads(result.read_text(encoding="utf-8")) if result.exists() else {}
    info["exit"] = proc.returncode
    info["cmd"] = cmd
    info["log"] = str(log)
    return info


def settings_lists(job: dict) -> list[str]:
    """`different_settings_to_system` for a job's presets (job_presets): process; filament 1; ...; machine (the
    system P1S). The calibrated keys are listed even where they equal the parent's."""
    return [";".join(changed_keys("process", job["process"])),
            *(";".join(changed_keys("filament", f, pinned)) for f, pinned in zip(job["filaments"], job["pinned"])),
            ""]


def patch_settings(src: Path, dest: Path, job: dict) -> list[str]:
    """Copy src to dest with `different_settings_to_system` and `inherits_group` filled."""
    lists = settings_lists(job)
    z = zipfile.ZipFile(src)
    entries = []
    for info in z.infolist():
        data = z.read(info.filename)
        if info.filename == "Metadata/project_settings.config":
            cfg = json.loads(data)
            cfg["different_settings_to_system"] = lists
            cfg["inherits_group"] = [PROCESS_PARENT, *(f["inherits"] for f in job["filaments"]), ""]
            data = json.dumps(cfg, indent=4).encode()
        entries.append((info, data))
    z.close()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as out:
        for info, data in entries:
            out.writestr(info, data)
    return lists


def slice_job(stem: str, out_name: str, objects: list, plates, studio: Path, job: dict,
              out_dir: Path, build: Path, arrange: bool = True) -> dict:
    """Stage 1 (every part on filament 1, arranged by the CLI if `arrange`), stage 2 (PART_EXTRUDER's parts on their
    filaments, the objects on `plates`, see build_stage2), then the settings patch; the project, out_name, lands in
    out_dir. `job` is job_presets' set."""
    work = build / stem
    s1 = build_stage1(objects, stem, work / "stage1.3mf")
    r1 = slice_project(s1, work / "s1", "stage1.gcode.3mf", studio, arrange=arrange, paths=job["paths"])
    if r1.get("return_code", r1["exit"]) != 0:
        return {"stage": 1, **r1}
    s2 = build_stage2(work / "s1" / "stage1.gcode.3mf", work / "stage2.3mf", plates, job["keys"])
    r2 = slice_project(s2, work / "s2", out_name, studio, arrange=False, paths=job["paths"])
    if r2.get("return_code", r2["exit"]) != 0:
        return {"stage": 2, **r2}
    final = Path(out_dir) / out_name
    patch_settings(work / "s2" / out_name, final, job)
    return {"stage": "done", "out": str(final), **r2}


def project_name(job: str) -> str:
    return f"airq-mini-{job}.p1s.gcode.3mf"


def slice_model(job: str, studio: Path, presets: dict, out_dir: Path = HERE, build: Path = BUILD) -> dict:
    """One job's project on the textured plate (a, b, b-joint or b-holders), from write_presets' `presets`."""
    plates = {"b-joint": joint_plates, "b-holders": holders_plates}.get(job) or model_plates(job)
    return slice_job(f"airq-mini-{job}", project_name(job), job_objects(job), plates, studio,
                     job_presets(presets, job), out_dir, build)


def floating_log_lines(log: str) -> list[str] | None:
    """The CLI log's lines about floating regions; None when the log is missing or empty, so the check could not run
    (Bambu Studio 02.09's CLI writes nothing to it)."""
    try:
        text = Path(log).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if not text.strip():
        return None
    return [ln.strip() for ln in text.splitlines() if "floating" in ln.lower()]


# Every "; FEATURE: Floating vertical shell" region of B's projects, by plate and print height (G-code z), and what it
# is. Bambu Studio gives that feature to wall and solid-infill lines that rest on sparse infill (or on a 45 deg slope's
# steps) rather than on the walls or solid layers of the layer below. None of them stands over a flat roof or a span of
# the model: in each band the exports' only downward faces are the 45 deg slopes named (checked on the meshes, faces
# with normal z <= -0.7), and the base's bands have none. The hood prints front face down, so its z is the model's
# depth from the front face (the back face at z 45.3; the joint's hood piece, cut jt_d = 30 deep, has its back face at
# z 30).
FLOATING_ACCOUNTED = {
    "b": [(1, 40.9, 43.9, "hood's back frame (hood_base._frame): its 45 deg inside slope (z 39.4-41.05) and the side and "
                          "top grooves' 45 deg roofs (z 43.1-44.6) under the back plan and top rounds; the walls step "
                          "onto the frame's sparse infill"),
          (2, 1.9, 5.9, "L-base: the solid layers that start (z 2.0-2.6) and close (z 5.0-5.8) the rim (rim_h 4, z "
                        "1.8-5.8) along the back and the blocks on the floor at the rear right (the board's rear slot, "
                        "the well block) over their sparse-infill cores, and two single points among them; no model "
                        "face above the floor faces down there")],
    "b-joint": [(1, 25.5, 28.5, "the hood piece's back frame: the same frame and grooves as the hood's, 1.5-4.4 mm "
                                "from the back face")],
}


def floating_shells(project: Path) -> list[tuple]:
    """(plate, z0, z1, x0, x1, y0, y1) of each run of "; FEATURE: Floating vertical shell" extrusions in a sliced
    project's G-code: per layer the lines' boxes merged within 2 mm, then joined to the run of the layer below where
    their boxes meet."""
    out = []
    with zipfile.ZipFile(project) as z:
        plate = 1
        while f"Metadata/plate_{plate}.gcode" in z.namelist():
            layers: dict = {}
            zh = feat = None
            x = y = None
            for line in z.read(f"Metadata/plate_{plate}.gcode").decode(errors="replace").splitlines():
                if line.startswith("; Z_HEIGHT:"):
                    zh = round(float(line.split(":")[1]), 3)
                elif line.startswith("; FEATURE:"):
                    feat = line[10:].strip()
                elif line.startswith(("G1 ", "G2 ", "G3 ")):
                    c = line.split(";")[0]
                    mx, my, me = (re.search(rf"{a}(-?[\d.]+)", c) for a in "XYE")
                    nx, ny = (float(mx.group(1)) if mx else x), (float(my.group(1)) if my else y)
                    if feat == "Floating vertical shell" and me and float(me.group(1)) > 0 and x is not None:
                        layers.setdefault(zh, []).append([min(x, nx), max(x, nx), min(y, ny), max(y, ny)])
                    x, y = nx, ny
            runs: list = []
            for zh in sorted(layers):
                boxes: list = []
                for b in layers[zh]:
                    near = [o for o in boxes if o[0] - 2 <= b[1] and b[0] <= o[1] + 2 and o[2] - 2 <= b[3] and b[2] <= o[3] + 2]
                    for o in near:
                        boxes.remove(o)
                        b = [min(b[0], o[0]), max(b[1], o[1]), min(b[2], o[2]), max(b[3], o[3])]
                    boxes.append(b)
                for b in boxes:
                    for r in runs:
                        if zh - r[1] <= 0.21 and r[2] - 1 <= b[1] and b[0] <= r[3] + 1 and r[4] - 1 <= b[3] and b[2] <= r[5] + 1:
                            r[1:] = [zh, min(b[0], r[2]), max(b[1], r[3]), min(b[2], r[4]), max(b[3], r[5])]
                            break
                    else:
                        runs.append([zh, zh, *b])
            out += [(plate, *r) for r in runs]
            plate += 1
    return out


def unaccounted_floating(job: str, project: Path) -> list[tuple]:
    """The floating-shell runs (floating_shells) of a B project that no FLOATING_ACCOUNTED band holds."""
    bands = FLOATING_ACCOUNTED.get(job, [])
    return [r for r in floating_shells(project)
            if not any(r[0] == p and z0 <= r[1] and r[2] <= z1 for p, z0, z1, _ in bands)]


def run(jobs=DEFAULT_JOBS, calibrated: dict | None = None) -> int:
    studio = studio_path()
    if not studio:
        print("Bambu Studio not found (install it or set BAMBU_STUDIO)")
        return 2
    found = studio_version(studio)
    if found != STUDIO_VERSION:
        print(f"warning: Bambu Studio {found or '(version unreadable)'}, not {STUDIO_VERSION}: check the result")
    if calibrated is not None:
        for key, values in fold_calibration(calibrated).items():
            print(f"calibrated {key}: {values or 'no user preset found, defaults kept'}")
    presets = write_presets(jobs=jobs)
    status = 0
    for job in jobs:                         # one slicer process at a time
        info = slice_model(job, studio, presets)
        plates = info.get("sliced_plates", [])
        print(job, info["stage"], info.get("error_string"), info["exit"],
              [(p["id"], round(p["total_predication"]), [round(f["total_used_g"], 2) for f in p["filaments"]],
                p.get("warning_message")) for p in plates])
        lines = floating_log_lines(info.get("log", ""))
        if lines is None:
            print("  floating regions: the CLI log is empty, so the CLI's own floating-region check could not run; "
                  "the G-code's floating vertical shells follow")
        else:
            for line in lines:
                print("  floating (CLI log):", line)
        if info["stage"] != "done":
            status = 1
            continue
        for r in floating_shells(Path(info["out"])):
            print("  floating vertical shell: plate %d z %.1f-%.1f x %.1f-%.1f y %.1f-%.1f" % r)
        if job in FLOATING_ACCOUNTED:
            for r in unaccounted_floating(job, Path(info["out"])):
                print("  UNACCOUNTED floating vertical shell (not in FLOATING_ACCOUNTED): plate %d z %.1f-%.1f" % r[:3])
                status = 1
    return status


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--model", action="append", choices=JOBS,
                    help="the project to slice (repeatable); default b, b-joint and b-holders. a reslices A's committed project")
    ap.add_argument("--calibrated", nargs="*", metavar="KEY=PRESET",
                    help="first fold the owner's calibrated presets (Bambu Studio user folder) into CALIBRATION; "
                         "KEY=PRESET (avocado, clear, black) names a preset other than CALIBRATED_PRESETS'")
    a = ap.parse_args(argv)
    names = None
    if a.calibrated is not None:
        names = dict(kv.split("=", 1) for kv in a.calibrated)
        bad = set(names) - set(FILAMENTS)
        if bad:
            ap.error(f"--calibrated: unknown filament {sorted(bad)} (avocado, clear, black)")
    return run(tuple(a.model or DEFAULT_JOBS), names)


if __name__ == "__main__":
    sys.exit(main())
