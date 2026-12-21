"""The airQ's printable exports (Plan 3 Task 5): one 3MF and one STEP per printed body, each in its
print orientation on the bed (z = 0).

Fast tests read the committed 3MF as plain XML. SolidCraft tests (skipped where solidcraft-cli is
missing, as in CI) reopen every file and compare it with the design's body.
"""
import math
import xml.etree.ElementTree as ET
import zipfile

import pytest

import airq
import encbuild
from sclib import ENCLOSURE

EXPORT = ENCLOSURE / "export"
PRINTED = list(airq.PRINT_PARTS)
# Bodies of airq.sc that are bought (cut or stuck on), not printed
BOUGHT: list[str] = []                    # Task 7 prints the light stops black
LIMIT = 5 * 1024 * 1024
TOL = 0.05


def mesh_box(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("3D/3dmodel.model"))
    ns = {"m": root.tag[root.tag.index("{") + 1:root.tag.index("}")]}
    objs = root.findall(".//m:object", ns)
    pts = [(float(v.get("x")), float(v.get("y")), float(v.get("z"))) for v in root.findall(".//m:vertex", ns)]
    return len(objs), [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]


def test_exports_are_registered_per_part():
    assert encbuild.exports_of("airq") == [f"export/airq-{p}.{e}" for p in PRINTED for e in ("3mf", "step")]
    assert not set(PRINTED) & set(BOUGHT)
    assert not any("seal" in e or "foam" in e or "pad" in e for e in encbuild.exports_of("airq"))


def mesh_areas(path, tol=0.05, steep=-0.72):
    """(down-facing flat area on the bed, down-facing area above the bed steeper than 45 deg), mm2, from
    the 3MF's triangles: a flat face counts as on the bed when it lies within `tol` of the lowest z."""
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("3D/3dmodel.model"))
    ns = {"m": root.tag[root.tag.index("{") + 1:root.tag.index("}")]}
    v = [(float(e.get("x")), float(e.get("y")), float(e.get("z"))) for e in root.findall(".//m:vertex", ns)]
    zmin = min(p[2] for p in v)
    bed = over = 0.0
    for t in root.findall(".//m:triangle", ns):
        a, b, c = (v[int(t.get(k))] for k in ("v1", "v2", "v3"))
        u = [b[i] - a[i] for i in range(3)]
        w = [c[i] - a[i] for i in range(3)]
        n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
        length = math.sqrt(sum(x * x for x in n))
        if not length:
            continue
        nz = n[2] / length
        if nz < -0.999 and max(a[2], b[2], c[2]) - zmin < tol:
            bed += length / 2
        elif nz < steep:
            over += length / 2
    return zmin, bed, over


# Per part: the least flat area (mm2) that must rest on the bed, measured on the committed meshes. What hangs over the
# bed is print_rules' (test_no_unnamed_overhang, Task 9): every overhang is a named bridge, level hole or cone.
BED_CONTACT = {
    "shell": 1500,
    "dot": 10,
    "base": 4500,
    "zone_wall": 80,
    "light_guide": 50,               # Task 7: on its tongue's lower face, s up
    "led_mask": 5,                   # on its +x end: its profile
    "gap_stop": 10,
    "adapter_keeper": 30,            # on its pad face
}


def down_faces(path, tol=0.05, steep=-0.72):
    """{(nx, ny, nz, z): area mm2} of the down-facing faces above the bed steeper than 45 deg, grouped by
    plane (the normal rounded to 0.05, the lowest z of the face rounded to 0.1)."""
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("3D/3dmodel.model"))
    ns = {"m": root.tag[root.tag.index("{") + 1:root.tag.index("}")]}
    v = [(float(e.get("x")), float(e.get("y")), float(e.get("z"))) for e in root.findall(".//m:vertex", ns)]
    zmin = min(p[2] for p in v)
    groups = {}
    for t in root.findall(".//m:triangle", ns):
        a, b, c = (v[int(t.get(k))] for k in ("v1", "v2", "v3"))
        u = [b[i] - a[i] for i in range(3)]
        w = [c[i] - a[i] for i in range(3)]
        n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
        length = math.sqrt(sum(x * x for x in n))
        if not length or n[2] / length >= steep:
            continue
        if max(a[2], b[2], c[2]) - zmin < tol:
            continue                               # on the bed
        key = tuple(round(round(x / length / 0.05) * 0.05, 2) + 0.0 for x in n) + (round(min(a[2], b[2], c[2]), 1),)
        groups[key] = groups.get(key, 0.0) + length / 2
    return groups


# Task 7: the guide stands on its tongue (s up) and hangs nothing (R54's two supported foot end faces are gone).
GUIDE_SUPPORTED: dict = {}


def test_light_guide_hangs_only_the_named_faces():
    got = down_faces(EXPORT / "airq-light_guide.3mf")
    named = dict(GUIDE_SUPPORTED.values())
    assert len(got) == len(named), f"light_guide hangs faces {sorted(got)}"
    for key, area in got.items():
        match = [k for k in named if all(abs(x - y) < 0.1 for x, y in zip(key[:3], k[:3])) and abs(key[3] - k[3]) < 0.15]
        assert match, f"light_guide hangs {area:.1f} mm2 over the bed on an unnamed face {key}"
        assert area <= named[match[0]] * 1.1
    assert sum(got.values()) <= 0


def test_every_printed_part_has_a_bed_contact_budget():
    assert set(BED_CONTACT) == set(PRINTED)


@pytest.mark.parametrize("part", PRINTED)
def test_committed_files_are_small_and_rest_on_the_bed(part):
    for ext in ("3mf", "step"):
        f = EXPORT / f"airq-{part}.{ext}"
        assert f.exists(), f
        assert f.stat().st_size <= LIMIT, f"{f.name} over the R8 limit"
    n, lo, _ = mesh_box(EXPORT / f"airq-{part}.3mf")
    assert n == 1
    zmin, bed, _ = mesh_areas(EXPORT / f"airq-{part}.3mf")
    assert abs(zmin) < TOL
    assert bed >= BED_CONTACT[part], f"{part} rests on only {bed:.1f} mm2 of flat bed contact (needs {BED_CONTACT[part]})"


@pytest.fixture(scope="module")
def design(cli, tmp_path_factory):
    """The saved design's bodies, and the printed parts' boxes after their turns (before the bed)."""
    import json
    import subprocess
    tmp = tmp_path_factory.mktemp("airq_exports")
    out = tmp / "design.json"
    subprocess.run([cli, "eval", str(ENCLOSURE / "airq.sc"), "--quiet", "--json-out", str(out)], check=True)
    bodies = {b["name"]: b for b in json.loads(out.read_text(encoding="utf-8"))["bodies"]}
    boxes = encbuild.print_boxes("airq", ENCLOSURE / "airq.sc", cli, tmp / "boxes.json")
    return bodies, boxes, tmp


def test_every_body_is_printed_or_bought(design):
    assert set(design[0]) == set(PRINTED) | set(BOUGHT)


@pytest.mark.parametrize("part", PRINTED)
def test_reopened_exports_match_the_design_body(cli, design, part):
    bodies, boxes, tmp = design
    body = bodies[part]
    dbox = body["bbox"]
    extents = sorted(hi - lo for lo, hi in zip(dbox["min"], dbox["max"]))
    turns = airq.PRINT_PARTS[part]["turns"]
    spec = airq.PRINT_PARTS[part]
    lift = -boxes[spec.get("ref", part)]["min"][2]
    want = boxes[part]
    for ext in ("3mf", "step"):
        got = encbuild.eval_bodies(EXPORT / f"airq-{part}.{ext}", cli, tmp / f"{part}.{ext}.json")
        assert len(got) == 1, f"{part}.{ext} reopens with {len(got)} bodies"
        (bb,) = got.values()
        for i in range(3):
            shift = lift if i == 2 else 0
            assert abs(bb["min"][i] - (want["min"][i] + shift)) < TOL, (part, ext, i)
            assert abs(bb["max"][i] - (want["max"][i] + shift)) < TOL, (part, ext, i)
        if all(deg % 90 == 0 for _, deg in turns):
            # quarter turns only permute the box: the file's box is the design body's box
            got_ext = sorted(hi - lo for lo, hi in zip(bb["min"], bb["max"]))
            assert all(abs(a - b) < TOL for a, b in zip(got_ext, extents)), (part, got_ext, extents)
    assert abs(want["volume"] - body["volume_mm3"]) < 1e-6 * body["volume_mm3"]


def test_build_writes_the_committed_exports(cli):
    r = encbuild.build("airq", cli, commit=False)
    assert len(r["exports"]) == 2 * len(PRINTED)
    for e in r["exports"]:
        if e["parts"] is not None:
            assert len(e["parts"]) == 1
        # final review M6: a fresh build writes the committed file byte for byte (as test_coupons.py does)
        assert e["committed"] is False and e["file"].read_bytes() == (EXPORT / e["file"].name).read_bytes(), e["file"].name


def test_file_prefix_comes_from_the_design():
    import airq_mini_a
    assert encbuild.part_of(airq, "export/airq-shell.3mf") == "shell"
    assert encbuild.part_of(airq_mini_a, "export/airq-mini-a-shell.3mf") == "shell"


# --- Task 9: no unsupported overhang in any export (print_rules), every bridge, level hole and cone named -------------

import numpy as np                                                          # noqa: E402

import print_rules as P                                                     # noqa: E402

S9 = airq.build()
V9 = S9.v
NAMED = airq.print_named(V9)
TOL_NAMED = 0.3
# a group smaller than this is a mesh sliver, not an area the printer lays (a quarter of a 0.4 line's square)
SLIVER_MM2 = 0.04
# per part, a design-frame fact that fixes its bed lift (the move along z after its turns): component, extreme, value
ANCHOR = {"base": (2, "min", "0"), "shell": (2, "max", "H"), "dot": None, "zone_wall": (0, "max", "inner_x - clr_remove")}


def _turns(part):
    r = np.eye(3)
    for axis, deg in airq.PRINT_PARTS[part]["turns"]:
        a = math.radians(deg)
        c, s_ = math.cos(a), math.sin(a)
        m = {"x": [[1, 0, 0], [0, c, -s_], [0, s_, c]], "y": [[c, 0, s_], [0, 1, 0], [-s_, 0, c]],
             "z": [[c, -s_, 0], [s_, c, 0], [0, 0, 1]]}[axis]
        r = np.array(m) @ r
    return r


def _lift(part):
    """The part's bed lift L (print = R design + L z), from its job's anchor on the committed mesh."""
    job = airq.PRINT_PARTS[part].get("ref", part)
    k, ext, expr = ANCHOR[job]
    r = _turns(job)
    vv, _ = P.read_3mf(EXPORT / f"airq-{job}.3mf")
    proj = vv @ r[:, k]
    return ((proj.max() if ext == "max" else proj.min()) - V9(expr)) / r[2, k]


def _to_design(part, pts):
    return (np.asarray(pts) - [0.0, 0.0, _lift(part)]) @ _turns(part)


def _slopes(vv, tt, tris):
    nz, _ = P._normals(vv, tt)
    return np.degrees(np.arccos(np.clip(-nz[tris], -1, 1)))      # from straight down: 90 - the face's slope


def _kind_ok(name, g, vv, tt):
    dx, dy, dz = (g["max"][i] - g["min"][i] for i in range(3))
    if name in airq.PRINT_BRIDGES:
        span = V9(airq.PRINT_BRIDGES[name])
        rnd = V9(airq.PRINT_BRIDGE_ROUNDS[name]) if name in airq.PRINT_BRIDGE_ROUNDS else 0.0
        return span <= 10.0 and min(dx, dy) <= span + TOL_NAMED and (g["flat"] or dz <= rnd + 0.05)
    if name in airq.PRINT_HOLES:
        d = V9(airq.PRINT_HOLES[name])
        return d <= airq.HOLE_LEVEL_MAX and dz <= d / 2 + 0.05 and min(dx, dy) <= d + 0.05
    if name in airq.PRINT_CONES:                  # a 45 deg cone: its facets within the tessellation's few degrees
        return 90.0 - _slopes(vv, tt, g["triangles"]).max() >= 45.0 - airq.CONE_TESSELLATION_DEG
    raise KeyError(name)


def test_every_named_print_feature_has_its_place():
    names = set(airq.PRINT_BRIDGES) | set(airq.PRINT_HOLES) | set(airq.PRINT_CONES)
    placed = {n for part in NAMED.values() for n, boxes in part.items() if boxes}
    assert names == placed
    assert all(V9(span) <= 10.0 for span in airq.PRINT_BRIDGES.values())
    assert all(V9(d) <= airq.HOLE_LEVEL_MAX for d in airq.PRINT_HOLES.values())


@pytest.mark.parametrize("part", PRINTED)
def test_no_unnamed_overhang(part):
    """Spec 'nothing needs support': every group of down-facing faces flatter than 45 deg in a part's print lies in a
    named bridge (flat, its span <= 10), a round hole on its side (its diameter <= HOLE_LEVEL_MAX) or a 45 deg cone."""
    vv, tt = P.read_3mf(EXPORT / f"airq-{part}.3mf")
    bad = []
    for g in P.overhangs(vv, tt):
        if g["area"] < SLIVER_MM2:
            continue
        d = _to_design(part, vv[tt[g["triangles"]]].reshape(-1, 3))
        lo, hi = d.min(axis=0), d.max(axis=0)
        hits = [n for n, boxes in NAMED.get(part, {}).items()
                if any(np.all(lo >= np.array(b[0]) - TOL_NAMED) and np.all(hi <= np.array(b[1]) + TOL_NAMED) for b in boxes)]
        if not any(_kind_ok(n, g, vv, tt) for n in hits):
            bad.append((round(g["area"], 2), [round(c, 2) for c in lo], [round(c, 2) for c in hi], g["flat"], hits))
    assert not bad, bad[:12]


def test_print_unsloped_is_empty():
    assert airq.PRINT_UNSLOPED == {}


def test_the_lift_anchors_fit_the_meshes():
    """The anchors' lifts put each mesh back where the design has it: the shell's top at H, its front at y 0 (the
    face's lip edge, rounded), the zone wall's left end at -(inner_x - clr_remove)."""
    d = _to_design("shell", P.read_3mf(EXPORT / "airq-shell.3mf")[0])
    assert d[:, 2].max() == pytest.approx(V9("H"), abs=0.01) and d[:, 2].min() == pytest.approx(V9("floor_t"), abs=0.01)
    d = _to_design("zone_wall", P.read_3mf(EXPORT / "airq-zone_wall.3mf")[0])
    assert d[:, 0].min() == pytest.approx(-V9("inner_x - clr_remove"), abs=0.01)
