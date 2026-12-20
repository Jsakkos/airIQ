"""Sliced Bambu Studio projects for the shape-study models (airq-mini-a, airq-mini-b) on a P1S.

One project per model, two plates, on the textured PEI plate (airq-mini-{a,b}.p1s.gcode.3mf):
  plate 1  the shell, front face down, with window_co2 and window_pm as parts of the same object
           (shell = filament 1, avocado PETG Matte; windows = filament 2, clear PETG Translucent)
  plate 2  the base, floor down (filament 1)
And one project with all four objects on one plate, on the smooth PEI plate (airq-mini-ab.p1s-smooth.gcode.3mf):
the same objects, blockers and settings, A's parts in the left column and B's in the right, one prime tower.

The script writes the process and filament presets (flattened from Bambu Studio's system presets,
with the few keys this print changes), builds each project 3MF from the committed exports, slices it
with the Bambu Studio CLI, and fills `different_settings_to_system` in the result: the CLI leaves it
empty, and Bambu Studio then reopens the file at the parent presets' defaults, silently dropping every
change the presets make (found on the light-guide slice, on the unmerged branch claude/light-guide-tuning-459fda).
Written for Bambu Studio STUDIO_VERSION: the two stages and the patch work round that version's CLI.

    python enclosure/print/slice_shape_study.py            # both models and the one-plate project
    python enclosure/print/slice_shape_study.py a          # one (a, b or ab)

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
MODELS = ("a", "b")
COMBINED = "ab"                          # the one-plate project with both models
JOBS = (*MODELS, COMBINED)

DEFAULT_STUDIO = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
STUDIO_VERSION = "02.06.00.51"           # the Bambu Studio (exe file version) the committed projects were sliced with
SYSTEM = Path(os.environ.get("APPDATA", "")) / "BambuStudio" / "system" / "BBL"

MACHINE_JSON = HERE / "p1s_0.4.machine.json"
PROCESS_JSON = HERE / "shape_study.process.json"
PROCESS_SMOOTH_JSON = HERE / "shape_study_smooth.process.json"
AVOCADO_JSON = HERE / "avocado_petg_matte.filament.json"
CLEAR_JSON = HERE / "clear_petg.filament.json"

PROCESS_PARENT = "0.20mm Standard @BBL X1C"
AVOCADO_PARENT = "Bambu PETG Basic @BBL X1C"
CLEAR_PARENT = "Bambu PETG Translucent @BBL X1C"

PROCESS_NAME = "airQ shape study @P1S"
PROCESS_SMOOTH_NAME = "airQ shape study smooth PEI @P1S"
AVOCADO_NAME = "Bambu PETG Matte (avocado)"
CLEAR_NAME = "Bambu PETG Translucent (clear)"
AVOCADO_COLOUR = "#A3B18A"
CLEAR_COLOUR = "#E6F0F2"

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
# The one-plate project's: the same, on the smooth PEI plate ("Smooth PEI Plate / High Temp Plate" in Bambu Studio,
# "High Temp Plate" in the config). The bed temperatures are the filaments' own for that plate (hot_plate_temp and
# hot_plate_temp_initial_layer, 70 °C in both PETG parents), so the filament presets don't change.
PROCESS_SMOOTH_CHANGES = {**PROCESS_CHANGES, "curr_bed_type": "High Temp Plate"}
AVOCADO_CHANGES: dict = {}               # Bambu PETG Basic's settings, renamed for the Matte spool
CLEAR_CHANGES: dict = {}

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


def changed_keys(kind: str, preset: dict) -> list[str]:
    """Keys whose value differs from the parent system preset (Bambu Studio's
    `different_settings_to_system` entry for this preset)."""
    parent = flatten(kind, preset["inherits"])
    return sorted(k for k in preset if k not in _IDENTITY and preset[k] != parent.get(k))


def write_presets(out_dir: Path = HERE) -> dict:
    """The four presets, written to out_dir (by default the committed ones next to this script); returns
    them with their paths ("paths": machine, process, filament 1, filament 2). "smooth" is the same set with
    the smooth-PEI process in place of the textured one."""
    process = user_preset("process", PROCESS_PARENT, PROCESS_NAME, PROCESS_CHANGES)
    smooth = user_preset("process", PROCESS_PARENT, PROCESS_SMOOTH_NAME, PROCESS_SMOOTH_CHANGES)
    avocado = user_preset("filament", AVOCADO_PARENT, AVOCADO_NAME, AVOCADO_CHANGES,
                          {"default_filament_colour": [AVOCADO_COLOUR]})
    clear = user_preset("filament", CLEAR_PARENT, CLEAR_NAME, CLEAR_CHANGES,
                        {"default_filament_colour": [CLEAR_COLOUR]})
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = [out_dir / p.name for p in (PROCESS_JSON, AVOCADO_JSON, CLEAR_JSON)]
    smooth_path = out_dir / PROCESS_SMOOTH_JSON.name
    for path, d in (*zip(paths, (process, avocado, clear)), (smooth_path, smooth)):
        path.write_text(json.dumps(d, indent=4) + "\n", encoding="utf-8", newline="\n")
    out = {"process": process, "avocado": avocado, "clear": clear, "paths": [MACHINE_JSON, *paths]}
    out["smooth"] = {**out, "process": smooth, "paths": [MACHINE_JSON, smooth_path, *paths[1:]]}
    return out


# ---------------------------------------------------------------- project 3MF
#
# The CLI cannot slice a hand-built project in one go: a 3MF that names Bambu Studio as its application
# but has no project_settings.config crashes it, and any other 3MF loads as plain meshes (its plates are
# dropped, and a part on filament 2 crashes the slicer's filament-map step: the map stays one entry
# long). So it is two passes. Stage 1: the plain 3MF, every part on filament 1, sliced, which gives a
# full Bambu project. Stage 2: that project with the windows put on filament 2, the objects moved to their
# plates (per model: the base to a second plate; one-plate project: all four laid out on one), the project's
# filament lists made two long, then sliced again.

_VERT = re.compile(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"')
_MESH = re.compile(rb"<mesh>.*?</mesh>", re.S)
BED = 256.0
PLATE_PITCH = BED * 1.2          # Bambu Studio puts plate n (from 0) at x = n * 1.2 beds: a fifth of a bed between plates
NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
      'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
WINDOWS = ("window_co2", "window_pm")

# Flush (mm³, purged on each change; the matrix is [from][to]). Bambu Studio's colour formula gives about 350-390
# for avocado to clear and about 170 back; the clear windows show any avocado left in the nozzle through their whole
# 2.8 mm, so to the clear is set well over the formula, back to the avocado a little over it.
FLUSH_TO_CLEAR = 450
FLUSH_TO_AVOCADO = 200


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
    return f"airq-mini-{model} shell + windows"


def base_name(model: str) -> str:
    return f"airq-mini-{model} base"


def model_objects(model: str) -> list:
    """A model's two objects, (name, export stem, parts, modifier volumes): the shell with both windows as
    parts and its support blockers, and the base."""
    stem = f"airq-mini-{model}"
    return [(shell_name(model), stem, ["shell", *WINDOWS], support_blockers(model)),
            (base_name(model), stem, ["base"], [])]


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
    """The plain 3MF: the objects (model_objects' tuples; the modifiers are (name, subtype, mesh) in the
    object's frame), every part on filament 1, in the exports' own frames, laid out by stage1_layout."""
    root, settings, files = [], [], {}
    next_id = 1
    loaded = []
    for oname, stem, parts, modifiers in objects:
        meshes = [(p, "normal_part", *read_mesh(EXPORT / f"{stem}-{p}.3mf")) for p in parts]
        lo = [min(m[3][i] for m in meshes) for i in range(3)]
        hi = [max(m[4][i] for m in meshes) for i in range(3)]
        loaded.append((meshes, lo, hi))
    shift = stage1_layout([(lo, hi) for _, lo, hi in loaded])
    for idx, ((oname, _, _, modifiers), (meshes, lo, hi)) in enumerate(zip(objects, loaded)):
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
        settings.append(f'  <object id="{oid}">\n    <metadata key="name" value="{oname}"/>\n'
                        '    <metadata key="extruder" value="1"/>\n' + "\n".join(psets) + "\n  </object>")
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
    """A model's project: plate 1 the shell, plate 2 the base, each centred on its plate."""
    return [("shell + windows", {shell_name(model): (BED / 2, BED / 2)}),
            ("base", {base_name(model): (BED / 2, BED / 2)})]


# The one-plate project's layout, on the mesh boxes (stage1_bboxes): A's shell and base in the left column, B's
# in the right, the bases in front (low y), the shells behind them, their open bottoms toward the back (+y). A shell's tree supports stand on the bed beyond its open bottom, up to SUPPORT_REACH past
# its box; everything else prints inside its box. The prime tower stays at the process's (15, 220), back left;
# the bed's exclude area (the P1S's 18 x 28 at the front left) is left clear in front of it.
AB_GAP = 25.0           # between neighbouring parts' boxes, either way
AB_FRONT = 45.0         # the bases' front edge (y); the exclude area ends at y 28
SUPPORT_REACH = 20.0    # the trees reach 16.6 (A) and 17.6 (B) past the shell's box (the per-model slices)


def combined_plates(bbox: dict) -> list:
    """The one-plate project: its one plate and the four objects' bbox centres on it (layout above)."""
    cols = [(shell_name(m), base_name(m)) for m in MODELS]
    widths = [max(bbox[n]["width"] for n in col) for col in cols]
    x = BED / 2 - (sum(widths) + AB_GAP * (len(cols) - 1)) / 2
    shell_y = AB_FRONT + max(bbox[base]["depth"] for _, base in cols) + AB_GAP
    centres = {}
    for (shell, base), w in zip(cols, widths):
        centres[base] = (x + w / 2, AB_FRONT + bbox[base]["depth"] / 2)
        centres[shell] = (x + w / 2, shell_y + bbox[shell]["depth"] / 2)
        x += w + AB_GAP
    top = max(shell_y + bbox[shell]["depth"] for shell, _ in cols) + SUPPORT_REACH
    assert top < BED, f"the shells' supports reach y {top:.1f}, off the bed"
    return [("airq-mini-a + airq-mini-b", centres)]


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
    solid = set(re.findall(r'<part id="(\d+)" subtype="normal_part">', ms))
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


def build_stage2(stage1: Path, dest: Path, plates) -> Path:
    """Stage 1's project with the windows on filament 2, the objects moved to their plates, and the
    project's per-filament lists two long. Gcode and thumbnails are dropped. plates: [(plate name,
    {object name: its bbox centre on that plate})], or a function of stage 1's bboxes ({name: bbox})
    giving that list."""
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
    shells = sum(1 for n in names.values() if n.endswith(" shell + windows"))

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
            for w in WINDOWS:                   # one of each per shell
                s, n = re.subn(rf'(<metadata key="name" value="{w}"/>.*?<metadata key="extruder" value=")1(")',
                               r"\g<1>2\2", s, flags=re.S)
                assert n == shells, f"{w}: {n} extruder entries in stage 1's model_settings, not {shells}"
            s = re.sub(r"  <plate>.*</plate>\n", "", s, flags=re.S)
            plate_xml = "".join(
                f'  <plate>\n    <metadata key="plater_id" value="{p + 1}"/>\n'
                f'    <metadata key="plater_name" value="{plate_name}"/>\n'
                '    <metadata key="locked" value="false"/>\n'
                '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
                '    <metadata key="filament_maps" value="1 1"/>\n'
                '    <metadata key="filament_volume_maps" value="0 0"/>\n'
                + "".join(f'    <model_instance>\n      <metadata key="object_id" value="{oid}"/>\n'
                          '      <metadata key="instance_id" value="0"/>\n    </model_instance>\n'
                          for oid, (q, _, _) in sorted(place.items()) if q == p)
                + '  </plate>\n'
                for p, (plate_name, _) in enumerate(plates))
            data = s.replace("  <assemble>", plate_xml + "  <assemble>").encode()
        elif name == "Metadata/project_settings.config":
            cfg = json.loads(data)
            n = len(plates)                      # one prime tower position per plate
            cfg.update({
                "filament_colour": [AVOCADO_COLOUR, CLEAR_COLOUR],
                "filament_map": ["1", "1"], "filament_nozzle_map": ["1", "1"], "filament_volume_map": ["0", "0"],
                "flush_volumes_matrix": ["0", str(FLUSH_TO_CLEAR), str(FLUSH_TO_AVOCADO), "0"],
                "wipe_tower_x": [cfg["wipe_tower_x"][0]] * n, "wipe_tower_y": [cfg["wipe_tower_y"][0]] * n,
            })
            data = json.dumps(cfg, indent=4).encode()
        elif name == "_rels/.rels":
            data = re.sub(rb' ?<Relationship Target="/Metadata/plate[^>]*/>\n', b"", data)
        entries.append((name, data))
    _zip_write(dest, entries)
    return dest


# ---------------------------------------------------------------- support blockers
#
# The shell prints face down with tree supports from the bed only (`support_on_build_plate_only`): every
# tree reaches the plate through the shell's open bottom, so none stands on the face, a window or a wall.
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
    """The face-slab blocker, and a column over each airflow hole field in the face (B's intake), from
    the bed to the top of the shell: no tree tip stands over a hole, so no tree is rooted in one. A
    blocker only removes tips, not trunks: B's rear-top-rib tree still drops one single-line trunk
    through an intake hole to the bed (see the README), the only way it can reach the bed."""
    mesh, lo, hi = read_mesh(EXPORT / f"airq-mini-{model}-shell.3mf")
    out = [face_slab_blocker(lo, hi)]
    for i, (x0, x1, y0, y1) in enumerate(face_hole_fields(mesh)):
        m = HOLE_MARGIN
        out.append((f"blocker: face hole field {i + 1}", "support_blocker",
                    box_mesh((x0 - m, y0 - m, -1.0), (x1 + m, y1 + m, hi[2] + 1.0))))
    return out


# ---------------------------------------------------------------- slice and patch

def slice_project(project: Path, outdir: Path, out_name: str, studio: Path, arrange: bool, paths: list) -> dict:
    """Slice every plate with the CLI, with the presets `paths` (machine, process, filament 1, filament 2).
    Returns its result.json (return_code 0 when it sliced) plus the command and the exit code."""
    outdir.mkdir(parents=True, exist_ok=True)
    result = outdir / "result.json"
    if result.exists():
        result.unlink()
    cmd = [str(studio), "--slice", "0", "--arrange", "1" if arrange else "0",
           "--load-settings", f"{paths[0]};{paths[1]}",
           "--load-filaments", f"{paths[2]};{paths[3]}",
           "--outputdir", str(outdir), "--export-3mf", out_name, str(project)]
    proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    (outdir / f"{Path(out_name).stem}.log").write_text(proc.stdout + proc.stderr, encoding="utf-8")
    info = json.loads(result.read_text(encoding="utf-8")) if result.exists() else {}
    info["exit"] = proc.returncode
    info["cmd"] = cmd
    return info


def settings_lists(presets: dict) -> list[str]:
    """`different_settings_to_system`: process; filament 1; filament 2; machine (the system P1S)."""
    return [";".join(changed_keys("process", presets["process"])),
            ";".join(changed_keys("filament", presets["avocado"])),
            ";".join(changed_keys("filament", presets["clear"])),
            ""]


def patch_settings(src: Path, dest: Path, presets: dict) -> list[str]:
    """Copy src to dest with `different_settings_to_system` and `inherits_group` filled."""
    lists = settings_lists(presets)
    z = zipfile.ZipFile(src)
    entries = []
    for info in z.infolist():
        data = z.read(info.filename)
        if info.filename == "Metadata/project_settings.config":
            cfg = json.loads(data)
            cfg["different_settings_to_system"] = lists
            cfg["inherits_group"] = [PROCESS_PARENT, AVOCADO_PARENT, CLEAR_PARENT, ""]
            data = json.dumps(cfg, indent=4).encode()
        entries.append((info, data))
    z.close()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as out:
        for info, data in entries:
            out.writestr(info, data)
    return lists


def slice_job(stem: str, out_name: str, objects: list, plates, studio: Path, presets: dict,
              out_dir: Path, build: Path, arrange: bool = True) -> dict:
    """Stage 1 (every part on filament 1, arranged by the CLI if `arrange`), stage 2 (windows on filament 2,
    the objects on `plates`, see build_stage2), then the settings patch; the project, out_name, lands in out_dir."""
    work = build / stem
    s1 = build_stage1(objects, stem, work / "stage1.3mf")
    r1 = slice_project(s1, work / "s1", "stage1.gcode.3mf", studio, arrange=arrange, paths=presets["paths"])
    if r1.get("return_code", r1["exit"]) != 0:
        return {"stage": 1, **r1}
    s2 = build_stage2(work / "s1" / "stage1.gcode.3mf", work / "stage2.3mf", plates)
    r2 = slice_project(s2, work / "s2", out_name, studio, arrange=False, paths=presets["paths"])
    if r2.get("return_code", r2["exit"]) != 0:
        return {"stage": 2, **r2}
    final = Path(out_dir) / out_name
    patch_settings(work / "s2" / out_name, final, presets)
    return {"stage": "done", "out": str(final), **r2}


def project_name(job: str) -> str:
    return "airq-mini-ab.p1s-smooth.gcode.3mf" if job == COMBINED else f"airq-mini-{job}.p1s.gcode.3mf"


def slice_model(model: str, studio: Path, presets: dict, out_dir: Path = HERE, build: Path = BUILD) -> dict:
    """One model's two-plate project on the textured plate, or (model COMBINED) the one-plate project with
    both models' objects on the smooth plate."""
    if model == COMBINED:                    # unarranged: the CLI's arrange turns A's base 90° on the crowded plate
        objects = [o for m in MODELS for o in model_objects(m)]
        return slice_job("airq-mini-ab", project_name(model), objects, combined_plates, studio, presets["smooth"],
                         out_dir, build, arrange=False)
    return slice_job(f"airq-mini-{model}", project_name(model), model_objects(model), model_plates(model), studio,
                     presets, out_dir, build)


def run(models=JOBS) -> int:
    studio = studio_path()
    if not studio:
        print("Bambu Studio not found (install it or set BAMBU_STUDIO)")
        return 2
    found = studio_version(studio)
    if found != STUDIO_VERSION:
        print(f"warning: Bambu Studio {found or '(version unreadable)'}, not {STUDIO_VERSION}: check the result")
    presets = write_presets()
    status = 0
    for m in models:
        info = slice_model(m, studio, presets)
        plates = info.get("sliced_plates", [])
        print(m, info["stage"], info.get("error_string"), info["exit"],
              [(p["id"], round(p["total_predication"]), [round(f["total_used_g"], 2) for f in p["filaments"]],
                p.get("warning_message")) for p in plates])
        if info["stage"] != "done":
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(run(tuple(sys.argv[1:]) or JOBS))
