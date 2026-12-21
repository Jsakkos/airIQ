"""airq-mini-a-holders: mini A revision 1's holder test print (docs/superpowers/specs/2026-12-20-mini-a-revision-design.md,
"Deliverables": a holder test print). The owner prints it (one plate, about 50 minutes, no support) before the full
case, to try A's new holds on the real parts: the board's corner on its guide, the tongue in its grooves, the SEN66
in its taller cradle, and A's reversed left snap (its click, hold and release) by hand.

The pieces are cut from a full-size A case built with A's own parameters (`airq_mini_a.params`) and A's own feature
functions (the same calls, so both builds share one source): `hood_base.hood_and_lbase` (plate "fillet"), then A's
board holding, SEN66 cradle, tongue grooves, front-corner cuts and left snap (no holes, windows, labels, right snap or
well). Each piece is the base (or the hood) intersected with its box, printed as the part it comes from:

- `post`: the base's rear-left board corner, hd_m round the RL guide (its column, web, side and rear walls, the
  ledge its column's top, the crush bump, the lead-ins), from the left snap's flex slot on its left. The real board's rear-left corner goes in from above.
- `tongue`: the floor round both tongue grooves (their cheeks, the rear end wall, the FL guide's back face that ends
  the front groove, both crush ribs, the lead-ins), hd_m round them, cut over the front groove's top. The real tongue
  slides in from above.
- `cradle`: the front-right corner of the SEN66 cradle (the connector face's right rib and the right end's rib, full
  height), hd_cm round them. The real SEN66 drops in from above.
- `snap_base`: the left snap's beam (`airq_mini_a._left_snap`) with its U slot, pocket and release face, hd_m of
  floor round it (in front of its root, behind its end slit, inside its flex room), floor down.
- `snap_hood`: the hood's left wall round the catch (the catch, the wall's lead-in, hd_m along the catch), from
  under the hood's bottom to WEB under the bands, front face down as the hood. Stood on the base piece's foot beside
  the beam and pushed down, it clicks in; a blade up the slot under the beam frees it.

The snap pieces are cut round the left wall, where the tongue piece and the post piece are cut too: the slicer lays
every piece out side by side, so the pieces' boxes may overlap in the case.

The hood is built (the base's frame clearance needs it) and dropped: the post piece's box is cut by it first (the
hood's RL clamp reaches into that box; nothing else of the hood does), which consumes it; the snap's hood strip is cut from it before that.
"""
from __future__ import annotations

import airq_mini_a as M
import hood_base as HB
from sclib import Script

DESIGN = "airq-mini-a-holders"
OUTPUT = "airq-mini-a-holders.sc"
LAYOUT = M.LAYOUT

# print orientation (encbuild.print_exports): every piece floor down, as the base; the snap's hood strip front face
# down, as the hood
PRINT_PARTS = {"snap_hood": {"turns": [("x", 90)]}, "snap_base": {"turns": []}, "post": {"turns": []},
               "tongue": {"turns": []}, "cradle": {"turns": []}}
EXPORTS = [f"export/{DESIGN}-{part}.{ext}" for part in PRINT_PARTS for ext in ("3mf", "step")]


def _params(s: Script) -> None:
    p = s.param
    p("hd_over", 1.0, "holder test: the piece boxes run this far under the bed and over the tops (model only)")
    p("hd_m", 2.0, "holder test: the post's and the tongue piece's floor margin round the features they hold")
    p("hd_cm", 1.0, "holder test: the cradle piece's floor margin round its ribs (B's)")
    p("hd_po_x0", "bp_arm_o - lock_gap / 2", "derived: the post piece's left cut, in the left snap's flex slot (no floor between "
      "the beam and the RL guide's web, so the piece starts at the web and takes no sliver of the beam)")
    p("hd_po_x1", "bc_rl_x0 - clr_snap + hd_m", "derived: the post piece's right cut, hd_m right of the RL column (sen_x0 - clr_align)")
    p("hd_po_y0", "bp_rear_y0 - hd_m", "derived: the post piece's front cut, hd_m in front of the RL guide")
    p("hd_po_y1", "bp_rear_y1 + hd_m", "derived: the post piece's rear cut, hd_m behind the RL guide's rear wall")
    p("hd_po_z1", "bp_top + hd_over", "derived: the post piece's top, over the RL guide's side wall")
    p("hd_tg_x0", "bp_front_x0 - hd_m", "derived: the tongue piece's left cut, hd_m left of the grooves")
    p("hd_tg_x1", "tongue_x1 + clr_align + tg_wall + hd_m", "derived: the tongue piece's right cut, hd_m right of the parts-face cheeks")
    p("hd_tg_y0", "bp_front_y0 - hd_m", "derived: the tongue piece's front cut, hd_m in front of the FL guide that ends the front groove")
    p("hd_tg_y1", "tongue_y1 + clr_align + tg_wall + hd_m", "derived: the tongue piece's rear cut, hd_m behind the rear groove's end wall")
    p("hd_tg_z1", "tg_front_z1 + hd_over", "derived: the tongue piece's top, over the front groove (the FL guide cut there)")
    p("hd_cr_x0", "sen_x1 - crib_w - hd_cm", "derived: the cradle piece's left cut, hd_cm left of the connector face's right rib")
    p("hd_cr_x1", "sen_x1 + clr_align + crib_t + hd_cm", "derived: the cradle piece's right cut, hd_cm right of the right end's rib")
    p("hd_cr_y0", "crib_fy1 - crib_t - hd_cm", "derived: the cradle piece's front cut, hd_cm in front of the connector face's rib (clear of the FR guide)")
    p("hd_cr_y1", "sen_y1 - sen_d + sen_d_tol + crib_w + hd_cm", "derived: the cradle piece's rear cut, hd_cm behind the right end's rib")
    p("hd_cr_z1", "sen_z0 + crib_h + hd_over", "derived: the cradle piece's top, over the tall ribs")
    b = M.left_beam()
    p("hd_sb_x1", f"({b['x_room']}) + hd_m", "derived: the snap base piece's right cut, hd_m inside the beam's flex room")
    p("hd_sb_y0", f"({b['y_r']}) - hd_m", "derived: the snap base piece's front cut, hd_m in front of the beam's root")
    p("hd_sb_y1", f"({b['y_e']}) + lock_slit + hd_m", "derived: the snap base piece's rear cut, hd_m behind the beam's end slit")
    p("hd_sb_z1", f"({b['z_top']}) + hd_over", "derived: the snap base piece's top, over the beam")
    p("hd_sh_x1", f"wall + {b['hc']} + hd_m", "derived: the snap hood piece's right cut, hd_m inside the catch")
    p("hd_sh_y0", f"({b['y_c']}) - hd_m", "derived: the snap hood piece's front cut (on the plate), hd_m in front of the catch")
    p("hd_sh_y1", f"({b['y_f']}) + hd_m", "derived: the snap hood piece's rear cut, hd_m behind the catch")
    p("hd_sh_z1", "open_min - WEB", "derived: the snap hood piece's top, WEB under the bands' lowest hole edge")


def _piece(s: Script, part: str, x0: str, y0: str, z1: str, x1: str, y1: str) -> None:
    s.box(f"Holders {part} piece", [x0, y0, "-hd_over"], [f"({x1}) - ({x0})", f"({y1}) - ({y0})", f"({z1}) + hd_over"], body=part)


def build() -> Script:
    s = Script(DESIGN)
    M.params(s)
    _params(s)
    s.held, s.hold = [], {}
    HB.hood_and_lbase(s, "W", "D", "H", plate="fillet")
    M._board_holding(s)
    M._sen66_cradle(s)
    M._tongue_holding(s)
    M._front_rounds(s)
    M._left_snap(s)
    _piece(s, "snap_hood", "-hd_over", "hd_sh_y0", "hd_sh_z1", "hd_sh_x1", "hd_sh_y1")
    s._feature("solid.combine", "Holders snap_hood cut", {"target": "snap_hood", "tools": ["shell"], "operation": "intersect",
                                                          "keep_tools": True})
    _piece(s, "snap_base", "-hd_over", "hd_sb_y0", "hd_sb_z1", "hd_sb_x1", "hd_sb_y1")
    s._feature("solid.combine", "Holders snap_base cut", {"target": "snap_base", "tools": ["base"], "operation": "intersect",
                                                          "keep_tools": True})
    _piece(s, "post", "hd_po_x0", "hd_po_y0", "hd_po_z1", "hd_po_x1", "hd_po_y1")
    s.combine("Holders drop the hood", "post", ["shell"], "cut")
    s._feature("solid.combine", "Holders post cut", {"target": "post", "tools": ["base"], "operation": "intersect",
                                                     "keep_tools": True})
    _piece(s, "tongue", "hd_tg_x0", "hd_tg_y0", "hd_tg_z1", "hd_tg_x1", "hd_tg_y1")
    s._feature("solid.combine", "Holders tongue cut", {"target": "tongue", "tools": ["base"], "operation": "intersect",
                                                       "keep_tools": True})
    _piece(s, "cradle", "hd_cr_x0", "hd_cr_y0", "hd_cr_z1", "hd_cr_x1", "hd_cr_y1")
    s.combine("Holders cradle cut", "cradle", ["base"], "intersect")
    return s
