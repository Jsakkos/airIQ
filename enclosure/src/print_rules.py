"""print_rules: unsupported overhangs on an exported mesh, in its print orientation (the 3MF as exported: z up from
the bed). The rule is the mini B prints' (docs/superpowers/specs/2026-12-20-enclosure-lessons.md): nothing needs
support; every down-facing surface is at least `max_deg` (45) from horizontal, or a named bridge: flat and at most
10 mm across.

    read_3mf(path)                      -> (vertices N x 3, triangles M x 3), every object merged, build transforms applied
    overhangs(v, t, max_deg, bed_tol)   -> the connected groups of too-flat down-facing triangles off the bed
    bridge_ok(group, span_max)          -> the group is flat and its shorter horizontal side is at most span_max
    unnamed(groups, bridges, tol)       -> the groups inside no named bridge box (grown by tol)

Triangles are grouped by shared vertex positions (rounded to 1e-4 mm), so a mesh that repeats its vertices per face
groups the same as one that shares them.
"""
from __future__ import annotations

import math
import re
import zipfile
from pathlib import Path

import numpy as np

_OBJECT = re.compile(rb'<object id="(\d+)"[^>]*>(.*?)</object>', re.S)
_VERT = re.compile(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"')
_TRI = re.compile(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"')
_ITEM = re.compile(rb'<item objectid="(\d+)"([^>]*)/?>')
_TRANSFORM = re.compile(rb'transform="([^"]+)"')
FLAT_NZ = -0.999                  # a down-facing triangle this close to straight down is flat (a bridge's ceiling)


ANGLE_TOL = 0.01      # deg: an exported 45 deg facet comes out 44.9996 (the mesh's float rounding); a face this near max_deg is at it


def read_3mf(path: str | Path) -> tuple[np.ndarray, np.ndarray]:
    """Every mesh object in the 3MF's model, each moved by its build item's transform (3MF row-vector form:
    m00 m01 m02 m10 m11 m12 m20 m21 m22 m30 m31 m32), merged into one vertex and one triangle array."""
    with zipfile.ZipFile(path) as z:
        model = z.read("3D/3dmodel.model")
    items = {}
    for oid, attrs in _ITEM.findall(model):
        m = _TRANSFORM.search(attrs)
        items[oid] = [float(x) for x in m.group(1).split()] if m else None
    vs, ts, n = [], [], 0
    for oid, body in _OBJECT.findall(model):
        if b"<mesh>" not in body:
            continue
        v = np.array([[float(c) for c in m.groups()] for m in _VERT.finditer(body)], float)
        t = np.array([[int(c) for c in m.groups()] for m in _TRI.finditer(body)], int)
        tr = items.get(oid)
        if tr:
            rot = np.array(tr[:9]).reshape(3, 3)
            v = v @ rot + np.array(tr[9:12])
        vs.append(v)
        ts.append(t + n)
        n += len(v)
    return np.vstack(vs), np.vstack(ts)


def _normals(v: np.ndarray, t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    cr = np.cross(b - a, c - a)
    ln = np.linalg.norm(cr, axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        nz = np.where(ln > 0, cr[:, 2] / ln, 0.0)
    return nz, ln / 2


def _groups(v: np.ndarray, t: np.ndarray, sel: np.ndarray) -> list[np.ndarray]:
    """Connected groups (shared vertex positions) among the triangles `sel` (indices into t)."""
    key = np.round(v / 1e-4).astype(np.int64)
    _, vid = np.unique(key, axis=0, return_inverse=True)
    vid = vid.reshape(-1)
    parent = list(range(len(sel)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    owner = {}
    for k, ti in enumerate(sel):
        for p in vid[t[ti]]:
            j = owner.setdefault(int(p), k)
            if j != k:
                ra, rb = find(j), find(k)
                if ra != rb:
                    parent[rb] = ra
    out = {}
    for k in range(len(sel)):
        out.setdefault(find(k), []).append(sel[k])
    return [np.array(g) for g in out.values()]


def overhangs(verts: np.ndarray, tris: np.ndarray, max_deg: float = 45.0, bed_tol: float = 0.05) -> list[dict]:
    """The groups of down-facing triangles flatter than `max_deg` from horizontal (normal z < -cos(max_deg)), off the
    bed (a triangle wholly within bed_tol of the lowest z rests on it). Each: {"area", "min", "max", "z" (the
    area-weighted mean height), "flat" (every triangle within FLAT_NZ of straight down), "triangles"}."""
    v, t = np.asarray(verts, float), np.asarray(tris, int)
    nz, area = _normals(v, t)
    zmin = v[:, 2].min()
    on_bed = v[t][:, :, 2].max(axis=1) <= zmin + bed_tol
    sel = np.nonzero((nz < -math.cos(math.radians(max_deg - ANGLE_TOL))) & ~on_bed & (area > 1e-12))[0]
    out = []
    for g in _groups(v, t, sel):
        pts = v[t[g]].reshape(-1, 3)
        a = area[g]
        cz = v[t[g]][:, :, 2].mean(axis=1)
        out.append({"area": float(a.sum()), "min": pts.min(axis=0).tolist(), "max": pts.max(axis=0).tolist(),
                    "z": float((a * cz).sum() / a.sum()), "flat": bool((nz[g] < FLAT_NZ).all()), "triangles": g})
    out.sort(key=lambda d: -d["area"])
    return out


def bridge_ok(group: dict, span_max: float = 10.0) -> bool:
    """A bridge the printer can span: flat, and the shorter side of its horizontal extent at most span_max."""
    dx = group["max"][0] - group["min"][0]
    dy = group["max"][1] - group["min"][1]
    return group["flat"] and min(dx, dy) <= span_max + 1e-9


def unnamed(groups: list[dict], bridges: dict[str, tuple[list, list]], tol: float = 0.3) -> list[dict]:
    """The groups that lie inside none of the named bridge boxes ({name: (min xyz, max xyz)}), each grown by tol."""
    def inside(g, lo, hi):
        return all(lo[i] - tol <= g["min"][i] and g["max"][i] <= hi[i] + tol for i in range(3))
    return [g for g in groups if not any(inside(g, lo, hi) for lo, hi in bridges.values())]


def report(path: str | Path, bridges: dict | None = None, max_deg: float = 45.0) -> list[dict]:
    """The unnamed overhang groups of an exported part, largest first (rounded for printing)."""
    v, t = read_3mf(path)
    gs = unnamed(overhangs(v, t, max_deg), bridges or {})
    return [{k: (round(x, 2) if isinstance(x, float) else [round(c, 2) for c in x] if k in ("min", "max") else x)
             for k, x in g.items() if k != "triangles"} for g in gs]


if __name__ == "__main__":
    import sys
    for p in sys.argv[1:]:
        print(p, report(p))
