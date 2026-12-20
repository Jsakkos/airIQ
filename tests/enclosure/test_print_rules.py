"""print_rules: the mesh checker for unsupported overhangs (docs/superpowers/specs/2026-12-20-enclosure-lessons.md:
nothing needs support; an overhang is >= 45 deg from horizontal or a named bridge <= 10 mm). Synthetic meshes only."""
import math
import zipfile

import numpy as np
import pytest

import print_rules as P


def box(x0, y0, z0, x1, y1, z1):
    """A closed box, outward-wound triangles, its own 8 vertices."""
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    q = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]   # -z +z -y +y -x +x
    t = [tri for a, b, c, d in q for tri in ((a, b, c), (a, c, d))]
    return np.array(v, float), np.array(t, int)


def merge(*meshes):
    vs, ts, n = [], [], 0
    for v, t in meshes:
        vs.append(v)
        ts.append(t + n)
        n += len(v)
    return np.vstack(vs), np.vstack(ts)


def extrude(profile, a0, a1, axis="y"):
    """A prism: `profile` counter-clockwise in its plane ((x, z) for axis "y", (y, z) for axis "x"; right, then up),
    extruded from a0 to a1 along the axis; side faces wound outward. The end caps are fans: vertical, so their
    shape never matters to a down-facing check."""
    n = len(profile)
    pt = (lambda u, w, a: (u, a, w)) if axis == "y" else (lambda u, w, a: (a, u, w))
    v = [pt(u, w, a) for a in (a0, a1) for u, w in profile]
    t = []
    for i in range(1, n - 1):
        t += [(0, i, i + 1), (n, n + i + 1, n + i)]
    for i in range(n):
        j = (i + 1) % n
        t += [(i, n + i, n + j), (i, n + j, j)]
    v, t = np.array(v, float), np.array(t, int)
    if axis == "x":                                  # (y, z) right-handed about +x is mirrored: flip the winding
        t = t[:, ::-1]
    return v, t


def tee(x0=0.0):
    """A 20 x 4 bar 4 thick on two 4 x 4 posts 10 tall: one ceiling 12 x 4 at z 10."""
    return extrude([(x0, 0), (x0 + 4, 0), (x0 + 4, 10), (x0 + 16, 10), (x0 + 16, 0), (x0 + 20, 0), (x0 + 20, 14), (x0, 14)], 0, 4)


def wedge(deg, length=10.0, h0=5.0):
    """A post on the bed (y 5..10) with a ledge toward -y whose underside rises `deg` from horizontal, from the
    post (y 5, z h0) out to the tip (y 0)."""
    run = 5.0
    rise = run * math.tan(math.radians(deg))
    top = h0 + rise + 2.0
    return extrude([(run, 0), (run + 5, 0), (run + 5, top), (0, top), (0, h0 + rise), (run, h0)], 0, length, axis="x")


def test_cube_on_bed_has_no_overhang():
    v, t = box(0, 0, 0, 10, 10, 10)
    assert P.overhangs(v, t) == []


def test_t_shape_ceiling_is_one_group():
    v, t = tee()
    g = P.overhangs(v, t)
    assert len(g) == 1
    assert g[0]["area"] == pytest.approx(12 * 4)
    assert g[0]["min"][0] == pytest.approx(4) and g[0]["max"][0] == pytest.approx(16)
    assert g[0]["z"] == pytest.approx(10)
    assert P.bridge_ok(g[0], span_max=4.0) and not P.bridge_ok(g[0], span_max=3.9)


def test_45_degree_face_passes_44_fails():
    v, t = wedge(45.0)
    assert P.overhangs(v, t, max_deg=45.0) == []
    v, t = wedge(44.0)
    g = P.overhangs(v, t, max_deg=45.0)
    assert len(g) == 1 and g[0]["area"] == pytest.approx(10 * 5 / math.cos(math.radians(44)), rel=1e-6)
    assert not P.bridge_ok(g[0])                                # sloped: not a flat bridge


def test_a_45_degree_facet_off_by_its_tessellation_passes():
    """An exported 45 deg plate facet comes out 44.9996 deg (float rounding in the mesh): it is a 45 deg face."""
    v, t = wedge(44.999)
    assert P.overhangs(v, t, max_deg=45.0) == []
    v, t = wedge(44.9)
    assert len(P.overhangs(v, t, max_deg=45.0)) == 1


def test_unnamed_filters_named_bridges():
    v, t = merge(tee(), tee(30.0))
    g = P.overhangs(v, t)
    assert len(g) == 2
    named = {"left bridge": ([4, 0, 10], [16, 4, 10])}
    rest = P.unnamed(g, named)
    assert len(rest) == 1 and rest[0]["min"][0] == pytest.approx(34)


def test_read_3mf_applies_the_build_transform(tmp_path):
    v, t = box(0, 0, 0, 1, 2, 3)
    verts = "".join(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x, y, z in v)
    tris = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t)
    model = ('<?xml version="1.0"?><model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>'
             f'<object id="1" type="model"><mesh><vertices>{verts}</vertices><triangles>{tris}</triangles></mesh></object>'
             '</resources><build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 10 20 30"/></build></model>')
    p = tmp_path / "m.3mf"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("3D/3dmodel.model", model)
    rv, rt = P.read_3mf(p)
    assert rv.shape == (8, 3) and rt.shape == (12, 3)
    assert rv.min(axis=0).tolist() == [10, 20, 30] and rv.max(axis=0).tolist() == [11, 22, 33]
