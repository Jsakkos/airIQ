"""airq-joint (enclosure/src/airq_joint.py): the airQ's joint test print, cut from the full airQ: the hood's side wall
round lock snap R1, and the base's corner with its ledge, release pocket, side lip and standoff H2's crush pin. The fast
tests read the command script; the export tests read the committed meshes."""
import math

import numpy as np
import pytest

import airq
import airq_form as A
import airq_hold as AH
import airq_joint as J
import encbuild
import print_rules as P
from sclib import ENCLOSURE
from test_airq_exports import NAMED, SLIVER_MM2, TOL_NAMED, _kind_ok, _turns

S = J.build()
V = S.v
SA = airq.build()
VA = SA.v
EXPORT = ENCLOSURE / "export"
VOLUME_MAX = 6000.0          # mm3, both pieces: well under an hour on the P1S


def _features(s):
    return {c["params"]["name"]: c for c in s.commands if c["command"] != "parameters.add" and "name" in c["params"]}


def test_joint_is_registered():
    assert encbuild.DESIGNS["airq-joint"] == "airq_joint"
    assert J.EXPORTS == [f"export/airq-joint-{p}.{e}" for p in ("hood", "base") for e in ("3mf", "step")]
    assert set(J.COLOURS) == set(J.PRINT_PARTS)


def test_joint_uses_airq_values():
    """Every parameter the airQ has, the joint has with the same value (it is the airQ's script, cut)."""
    assert S.commands[0]["params"]["name"] == "airq-joint"
    assert set(SA.params) < set(S.params)
    for name in SA.params:
        assert V(name) == pytest.approx(VA(name)), name


def test_joint_bodies():
    """Two printed pieces, each the airQ's body cut by its region; the plan's hook piece has no part (Task 4: no hook)."""
    assert set(J.PRINT_PARTS) == {"hood", "base"}
    assert J.PRINT_PARTS["hood"]["turns"] == airq.PRINT_PARTS["shell"]["turns"]
    assert J.PRINT_PARTS["base"]["turns"] == airq.PRINT_PARTS["base"]["turns"]
    f = _features(S)
    assert f["Joint hood cut"]["params"]["operation"] == "intersect" and f["Joint hood cut"]["params"]["target"] == "shell"
    assert f["Joint base cut"]["params"]["operation"] == "intersect" and f["Joint base cut"]["params"]["target"] == "base"
    assert S.bodies == ["hood", "base"]
    removed = [c for c in S.commands if c["command"] == "solid.remove"]
    assert [b for c in removed for b in c["params"]["bodies"]] == [b for b in airq.build().bodies if b not in ("shell", "base")]


def _su(y, z):
    """(s, u) of a world (y, z) in snap R1's beam frame."""
    dy, dz = y - V("snap_y1"), z - V("snap_z0")
    return dy * V("sin_t") + dz * V("cos_t"), dy * V("cos_t") - dz * V("sin_t")


def test_hood_piece_holds_the_snap_and_the_foot():
    """The slab holds the beam's slots and web, the catch and the lead-in, with jt_bed under the under-slot, and reaches
    under the wall's foot all along it; its x cut is inside the catch."""
    s0, s1, u0, u1 = V("jt_s0"), V("jt_s1"), V("jt_u0"), V("jt_u1")
    hw, g = V("snap_w") / 2, V("slot_g")
    assert s0 < -g and s1 >= V("snap_arm") + 1.0
    assert u0 == pytest.approx(-(hw + g) - V("jt_bed")) and u1 >= hw + g + 2.0
    assert V("jt_bed") >= 1.0                                         # the bed face is wall, not the slot
    # the lead-in's box (y from Y - catch_dy0 - 1, z from snap_z0 - snap_w - 1 to the hold face) lies in the slab
    for y in (V("snap_y1 - catch_dy0"), V("snap_y1 + catch_dy1")):
        for z in (V("snap_hold_z - lock_h - lock_d"), V("snap_hold_z")):
            s_, u = _su(y, z)
            assert s0 <= s_ <= s1 and u0 <= u <= u1, (y, z)
    # under the foot at both faces: z floor_t - form_over is below the slab's low end at every u
    for u in (u0, u1):
        assert V("snap_z0") + s0 * V("cos_t") - u * V("sin_t") <= V("floor_t") + 1e-9
    assert V("jt_x0") < V("inner_x - lock_d")
    # the slab stays clear of snap R2 and of the wall's front seam
    ys = [y for y, _ in J.hood_region(V)]
    assert max(ys) < V("snap_y2") - V("snap_w") and min(ys) > V("hood_wall_yb")


def test_base_piece_holds_the_ledge_the_pocket_and_h2():
    """The base piece's box holds the snap's ledge, its release pocket, the side lip under the hood piece's foot and
    standoff H2 with its collar."""
    x0, y0, y1 = V("jt_bx0"), V("jt_by0"), V("jt_by1")
    pocket = AH.release_pockets(VA)[2]                                  # R1
    assert x0 <= pocket[0] and y0 <= pocket[1] and pocket[4] <= y1
    assert y0 <= V("snap_y1 - catch_dy0 - clr_snap") and V("snap_y1 - catch_dy0 - clr_snap + ledge_span") <= y1
    rc = V("standoff_d / 2 + collar_w")
    assert x0 <= V("h2_x") - rc and y0 <= V("h2_y") - rc and V("h2_y") + rc <= y1
    # the hood piece's foot (its wall at z floor_t) lies over the base piece in y
    foot_y = [V("snap_y1") + s_ * V("sin_t") + u * V("cos_t") for u in (V("jt_u0"), V("jt_u1"))
              for s_ in [(V("floor_t - snap_z0") + u * V("sin_t")) / V("cos_t")]]
    assert y0 <= min(foot_y) and max(foot_y) <= y1


def test_base_rail_is_solid_at_its_cuts():
    """The rail's holes (rail_hole_d on a 1.75 stagger) leave, at any y cut, either a hole cut with its centre in the
    piece (a strip of rail that starts in the air) or a strip at most 0.45 wide between the cut face and the next hole,
    which Bambu Studio drops from the layer it compares against (narrower than a line) and so reports the rail above
    as floating. The joint's rail is solid for jt_rail_fill from each cut, over every rail hole there, under the rail's
    top (the zone wall's underside); the holes it fills are not what the joint tries."""
    r = V("rail_hole_d") / 2
    holes = [(u, z) for u, z, st in A.band_layout(VA)["intake side"]["holes"] if st == "open"]
    fills = {c["params"]["name"]: c["params"] for c in S.commands if c["command"] == "solid.box"
             and c["params"].get("name", "").startswith("Joint rail fill")}
    assert sorted(fills) == ["Joint rail fill front", "Joint rail fill rear"]
    top = A.rail_top(VA)
    for name, (y0, y1) in (("Joint rail fill front", (V("jt_by0"), V("jt_by0 + jt_rail_fill"))),
                           ("Joint rail fill rear", (V("jt_by1 - jt_rail_fill"), V("jt_by1")))):
        b = fills[name]
        (x, y, z), (dx, dy, dz) = [S.v(e) for e in b["corner"]], [S.v(b[k]) for k in ("length", "width", "height")]
        assert (x, x + dx) == (V("tub_x"), V("tub_x + iwall")) and (round(y, 6), round(y + dy, 6)) == (round(y0, 6), round(y1, 6))
        near = [zz for u, zz in holes if y0 - r < u < y1 + r]
        assert near and z <= min(near) - r - 0.2 and max(near) + r + 0.2 <= z + dz
        assert all(A._under_rail_top(VA, yy, z + dz, top) >= 0 for yy in (y0, y1)), name


def _lift(part):
    """The bed lift: the hood's lowest point in print is its bed face u = jt_u0 (R x = (u + Y cos_t - z0 sin_t) along
    z for the 120 deg turn about x); the base's is its floor at z 0."""
    if part == "base":
        return 0.0
    return -(V("jt_u0") + V("snap_y1 * cos_t - snap_z0 * sin_t"))


def _to_design(part, pts):
    return (np.asarray(pts) - [0.0, 0.0, _lift(part)]) @ _turns({"hood": "shell", "base": "base"}[part])


@pytest.mark.parametrize("part", list(J.PRINT_PARTS))
def test_joint_exports_rest_where_the_design_says(part):
    vv, _ = P.read_3mf(EXPORT / f"airq-joint-{part}.3mf")
    d = _to_design(part, vv)
    if part == "hood":
        su = np.array([_su(y, z) for y, z in d[:, 1:3]])
        assert su[:, 1].min() == pytest.approx(V("jt_u0"), abs=0.01)
        assert d[:, 0].max() == pytest.approx(V("W / 2 + jt_foot_w"), abs=0.01)
    else:
        assert d[:, 2].min() == pytest.approx(0.0, abs=0.01)
        assert d[:, 0].min() == pytest.approx(V("jt_bx0"), abs=0.01) and d[:, 0].max() == pytest.approx(V("W / 2"), abs=0.01)


@pytest.mark.parametrize("part", list(J.PRINT_PARTS))
def test_joint_prints_without_support(part):
    """Every overhang in each piece's print is one the airQ names (bridges, level holes, 45 deg cones), in the airQ's
    part it was cut from."""
    vv, tt = P.read_3mf(EXPORT / f"airq-joint-{part}.3mf")
    named = NAMED[{"hood": "shell", "base": "base"}[part]]
    bad = []
    for g in P.overhangs(vv, tt):
        if g["area"] < SLIVER_MM2:
            continue
        d = _to_design(part, vv[tt[g["triangles"]]].reshape(-1, 3))
        lo, hi = d.min(axis=0), d.max(axis=0)
        hits = [n for n, boxes in named.items()
                if any(np.all(lo >= np.array(b[0]) - TOL_NAMED) and np.all(hi <= np.array(b[1]) + TOL_NAMED) for b in boxes)]
        if not any(_kind_ok(n, g, vv, tt) for n in hits):
            bad.append((round(g["area"], 2), [round(c, 2) for c in lo], [round(c, 2) for c in hi], g["flat"], hits))
    assert not bad, bad[:12]


def test_joint_is_small():
    """Both pieces together under VOLUME_MAX: the joint test is a short print."""
    total = 0.0
    for part in J.PRINT_PARTS:
        vv, tt = P.read_3mf(EXPORT / f"airq-joint-{part}.3mf")
        a, b, c = vv[tt[:, 0]], vv[tt[:, 1]], vv[tt[:, 2]]
        total += abs(np.einsum("ij,ij->i", a, np.cross(b, c)).sum()) / 6.0
    assert 500.0 < total < VOLUME_MAX, total
    assert math.isfinite(total)
