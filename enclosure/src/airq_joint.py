"""airq-joint: the airQ's joint test print (docs/superpowers/plans/2026-12-20-airq-rework.md, Task 10). Print it on the
calibrated filament before the full airQ, to try its riskiest joint: the hood's lock snap, which bends within the layers
and is released from below, and the board's crush pin beside it.

Both pieces are cut from the full airQ (`airq.build()`, so every size is the airQ's): each body is intersected with
its piece's region and renamed, and the airQ's other bodies are removed.

- `hood`: the right side wall round snap R1 (`airq_hold.hood_snaps`): the beam, its slots and print web, the catch
  with its lead-in and bevel, the side intake holes beside it, and the wall's foot down to the side lip. The region is
  a slab along the beam: s (along the beam from its tip, up the slope) from below the foot to jt_m past the root, u
  (across it, back and down) from jt_bed under the slot under the beam to jt_top over the slot over it. Turned about x
  by 120 deg as the hood prints, s lies along the bed and u points up: the slab stands on its u = jt_u0 face, the beam
  in the layers, as in the hood. A foot plate (jt_foot_w out from the wall's outer face, jt_foot_t thick) on that face
  keeps the 1.8 mm slab standing; it stays outside the base piece when the pieces are fitted.
- `base`: the matching corner of the base, floor down: the floor, the right rail with the snap's ledge and its release
  pocket through the floor, the side lip, the rail holes, and standoff H2 with its collar, the zone wall's spigot and
  the board's crush pin H2 (H2 stands against the rail beside the snap).

The plan's third piece, the board's front hook, has no part to try: Task 4 ruled there is no sprung front hook (the
board's front is held by its stiffness and the pins), so the crush pin rides on the base piece instead.

Try: click the hood piece down over the base piece (its foot between the rail and the side lip), pull to feel the hold,
release it with a 2-3 mm screwdriver up through the pocket in the floor; press the real board's H2 hole onto the pin.
"""
from __future__ import annotations

import airq
import airq_form as A
from sclib import Script

DESIGN = "airq-joint"
OUTPUT = "airq-joint.sc"
SNAP = {"side": "R", "n": 1, "y": "snap_y1"}      # the snap the hood piece carries (airq_hold.SNAPS)

# print orientation (encbuild.print_exports), as the airQ's: the hood turned about x by 120 deg, the base floor down
PRINT_PARTS = {"hood": {"turns": [("x", 120)]}, "base": {"turns": []}}
EXPORTS = [f"export/{DESIGN}-{part}.{ext}" for part in PRINT_PARTS for ext in ("3mf", "step")]
COLOURS = {"hood": "avocado", "base": "avocado"}


def _params(s: Script) -> None:
    p = s.param
    p("jt_m", 1.5, "joint test: the hood piece runs this far past the beam's root along it")
    p("jt_bed", 1.2, "joint test: the hood piece's wall under the slot under the beam, to its bed face (u)")
    p("jt_top", 4.0, "joint test: the hood piece's wall over the slot over the beam (u)")
    p("jt_u0", "-(snap_w / 2 + slot_g + jt_bed)", "derived: the hood piece's bed face, across the beam (u)")
    p("jt_u1", "snap_w / 2 + slot_g + jt_top", "derived: the hood piece's top face in its print (u)")
    p("jt_s0", "(floor_t - form_over - snap_z0 + jt_u0 * sin_t) / cos_t",
      "derived: the hood piece's low end along the beam: under the wall's foot (z floor_t) at every u")
    p("jt_s1", "snap_arm + jt_m", "derived: the hood piece's high end along the beam")
    p("jt_x0", "inner_x - lock_d - 1", "joint test: the hood piece's inner cut (x), inside the catch")
    p("jt_foot_w", 6.0, "joint test: the hood piece's foot plate, out from the side wall's outer face (x)")
    p("jt_foot_t", 0.8, "joint test: the foot plate's thickness on the bed (u; two layers of lines)")
    p("jt_foot_in", 0.2, "joint test: the foot plate's overlap into the side wall (x), so it joins")
    p("jt_bx0", "h2_x - standoff_d / 2 - collar_w - jt_m", "joint test: the base piece's inner cut (x), past H2's collar")
    p("jt_by0", "snap_y1 - 11", "joint test: the base piece's front cut (y), in front of the hood piece's foot")
    p("jt_by1", "snap_y1 + 11", "joint test: the base piece's rear cut (y), behind H2 and the hood piece")
    p("jt_rail_fill", 2.0, "joint test: the rail is solid this far in from each y cut (test_base_rail_is_solid_at_its_cuts)")


def rail_fills(s: Script) -> None:
    """The rail solid for jt_rail_fill from each of the base piece's y cuts. Every y cut through the rail's holes
    (rail_hole_d on a 1.75 stagger) leaves either a hole cut with its centre in the piece, a strip of rail that starts
    in the air, or a strip at most 0.45 wide between the cut face and the next hole, which Bambu Studio drops from the
    layer it compares against (narrower than a line) and so reports the rail above it as floating. Each fill spans the
    rail's width and every rail hole within reach of it, 0.3 over and under (numbers from airq_form.band_layout), and
    stays under the rail's top."""
    v, rr = s.v, s.v("rail_hole_d") / 2
    holes = [(u, z) for u, z, st in A.band_layout(v)["intake side"]["holes"] if st == "open"]
    for name, y0, y1 in (("front", "jt_by0", "jt_by0 + jt_rail_fill"), ("rear", "jt_by1 - jt_rail_fill", "jt_by1")):
        near = [z for u, z in holes if v(y0) - rr < u < v(y1) + rr]
        z0, z1 = min(near) - rr - 0.3, max(near) + rr + 0.3
        s.param(f"jt_fill_{name}_z0", round(z0, 3), f"derived: the {name} rail fill's bottom, 0.3 under the rail holes it fills")
        s.param(f"jt_fill_{name}_h", round(z1 - z0, 3), f"derived: the {name} rail fill's height, 0.3 over them")
        s.box(f"Joint rail fill {name}", ["tub_x", y0, f"jt_fill_{name}_z0"], ["iwall", "jt_rail_fill", f"jt_fill_{name}_h"],
              operation="join", targets=["base"])


def _su(s_: str, u: str) -> tuple[str, str]:
    """World (y, z) of the point s along snap R1's beam (from its tip, up the slope) and u across it (back and down)."""
    y = SNAP["y"]
    return f"{y} + ({s_}) * sin_t + ({u}) * cos_t", f"snap_z0 + ({s_}) * cos_t - ({u}) * sin_t"


def hood_region(v) -> list[tuple[float, float]]:
    """The hood piece's (y, z) corners as numbers, in sketch order (the test checks the snap lies inside)."""
    return [tuple(v(e) for e in _su(a, b)) for a, b in (("jt_s0", "jt_u0"), ("jt_s1", "jt_u0"), ("jt_s1", "jt_u1"),
                                                        ("jt_s0", "jt_u1"))]


def build() -> Script:
    s = airq.build()
    s.design = DESIGN
    s.commands[0]["params"]["name"] = DESIGN
    _params(s)
    # the hood piece: a slab along snap R1's beam, through the side wall
    with s.sketch("Joint hood piece profile", "YZ", offset="jt_x0") as sk:
        sk.polyline([_su(a, b) for a, b in (("jt_s0", "jt_u0"), ("jt_s1", "jt_u0"), ("jt_s1", "jt_u1"), ("jt_s0", "jt_u1"))])
    s.extrude("Joint hood piece", "Joint hood piece profile", "W / 2 + form_over - jt_x0", body="hood_piece")
    s.combine("Joint hood cut", "shell", ["hood_piece"], "intersect")
    s.rename_body("shell", "hood")
    with s.sketch("Joint hood foot profile", "YZ", offset="W / 2 - jt_foot_in") as sk:
        sk.polyline([_su(a, b) for a, b in (("jt_s0", "jt_u0"), ("jt_s1", "jt_u0"), ("jt_s1", "jt_u0 + jt_foot_t"),
                                            ("jt_s0", "jt_u0 + jt_foot_t"))])
    s.extrude("Joint hood foot", "Joint hood foot profile", "jt_foot_in + jt_foot_w", operation="join", targets=["hood"])
    # the base piece: the corner round the rail, from H2's collar out
    s.box("Joint base piece", ["jt_bx0", "jt_by0", "-form_over"], ["W / 2 + form_over - jt_bx0", "jt_by1 - jt_by0", "H + 2 * form_over"],
          body="base_piece")
    s.combine("Joint base cut", "base", ["base_piece"], "intersect")
    rail_fills(s)
    # the airQ's other bodies are not part of the joint: removed (SolidCraft's Remove feature)
    rest = [b for b in s.bodies if b not in PRINT_PARTS]
    s._feature("solid.remove", "Joint other bodies removed", {"bodies": rest})
    s.bodies = [b for b in s.bodies if b in PRINT_PARTS]
    return s
