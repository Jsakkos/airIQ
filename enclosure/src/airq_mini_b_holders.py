"""airq-mini-b-holders: mini B revision 2's holder test print (docs/superpowers/specs/2026-12-20-mini-b-revision-2-design.md,
goal 5). The owner prints it (about 30-45 minutes, one plate, no support) before the full case, to try the new holds
on the real parts: the tongue in its grooves, the board's top rear corner on the rear locator, the SEN66 in its
taller cradle.

The pieces are cut from a full-size B case built with B's own parameters (`airq_mini_b.params`) and B's own feature
functions (the same calls, so both builds share one source): `hood_base.hood_and_lbase`, then B's tongue grooves,
rear locator and SEN66 cradle (no holes, windows, labels or snaps). Each piece is the case's body intersected with
its box:

- `tongue`: the hood's front-left top corner, hd_tg_* round the tongue's grooves: the front wall (its plate), the left
  wall, the roof, both rails, the stops, the crush rib and the front ledge, open at the back as in the hood. It prints
  front face down, as the hood. The real tongue slides in from the back.
- `roof`: the hood's top-right, hd_rf_* round the board's rear locator (the fin from the roof, the arm), the right
  wall and its top round, cut at the front (that cut face lies on the plate: the fin's 45 deg front starts above
  it) and behind the arm. It prints with the hood's turn, cut face down, with a brim (slicer).
- `cradle`: the base's floor round the SEN66 cradle (its rails and every rib), hd_cr_* round them. It prints floor
  down, as the base. The real SEN66 drops in from above.
"""
from __future__ import annotations

import airq_mini_b as M
import hood_base as HB
from sclib import Script

DESIGN = "airq-mini-b-holders"
OUTPUT = "airq-mini-b-holders.sc"
LAYOUT = M.LAYOUT

# print orientation (encbuild.print_exports), as model B: the hood's pieces front face down, the base's floor down
PRINT_PARTS = {"tongue": {"turns": [("x", 90)]}, "roof": {"turns": [("x", 90)]}, "cradle": {"turns": []}}
EXPORTS = [f"export/{DESIGN}-{part}.{ext}" for part in PRINT_PARTS for ext in ("3mf", "step")]


def _params(s: Script) -> None:
    p = s.param
    p("hd_over", 1.0, "holder test: the piece boxes run this far past the case's faces (model only)")
    p("hd_m", 2.0, "holder test: each piece's margin round the features it holds")
    p("hd_tg_x1", "tongue_x1 + clr_align + tg_rwall_t + hd_m", "derived: the tongue piece's right cut, hd_m past the right rail")
    p("hd_tg_y1", "tg_y1 + hd_m", "derived: the tongue piece's rear cut, hd_m behind the grooves' mouths")
    p("hd_tg_z0", "tongue_pcb0 - clr_align - tg_ledge_t - hd_m", "derived: the tongue piece's lower cut, hd_m under the ledges")
    p("hd_rf_x0", "rl_x0 - hd_m", "derived: the roof piece's left cut, hd_m left of the rear locator's face")
    p("hd_rf_y0", "rl_ya - hd_m", "derived: the roof piece's front cut, hd_m in front of the fin's line at the roof (the plate)")
    p("hd_rf_y1", "rl_y1 + hd_m", "derived: the roof piece's rear cut, hd_m behind the arm")
    p("hd_rf_z0", "rl_z0 - hd_m", "derived: the roof piece's lower cut, hd_m under the arm")
    p("hd_cm", 1.0, "holder test: the cradle piece's floor margin behind and right of its ribs")
    p("hd_cr_x0", "2 * wall + clr_snap + 0.1", "derived: the cradle piece's left cut, just inside the base's rim (hood_base._base: wall + clr_snap, then wall)")
    p("hd_cr_y0", "2 * wall + clr_snap + 0.1", "derived: the cradle piece's front cut, just inside the base's rim")
    p("hd_cr_x1", "crib_cx0 + crib_t + hd_cm", "derived: the cradle piece's right cut, hd_cm right of the connector side's ribs")
    p("hd_cr_y1", "crib_ry0 + crib_t + hd_cm", "derived: the cradle piece's rear cut, hd_cm behind the rear ribs")
    p("hd_cr_z1", "sen_z0 + crib_h + 0.5", "derived: the cradle piece's top, over the tall ribs")


def build() -> Script:
    s = Script(DESIGN)
    M.params(s)
    _params(s)
    HB.hood_and_lbase(s, "W", "D", "H")
    M._sen66_cradle(s)
    M._tongue_holding(s)
    M._board_rear_locator(s)
    # the pieces: each a box intersected with the case's body (the hood kept for the second hood piece)
    s.box("Holders tongue piece", ["-hd_over", "-hd_over", "hd_tg_z0"], ["hd_tg_x1 + hd_over", "hd_tg_y1 + hd_over", "H + hd_over - hd_tg_z0"],
          body="tongue")
    s._feature("solid.combine", "Holders tongue cut", {"target": "tongue", "tools": ["shell"], "operation": "intersect",
                                                       "keep_tools": True})
    s.box("Holders roof piece", ["hd_rf_x0", "hd_rf_y0", "hd_rf_z0"], ["W + hd_over - hd_rf_x0", "hd_rf_y1 - hd_rf_y0", "H + hd_over - hd_rf_z0"],
          body="roof")
    s.combine("Holders roof cut", "roof", ["shell"], "intersect")
    s.box("Holders cradle piece", ["hd_cr_x0", "hd_cr_y0", "-hd_over"], ["hd_cr_x1 - hd_cr_x0", "hd_cr_y1 - hd_cr_y0", "hd_cr_z1 + hd_over"],
          body="cradle")
    s.combine("Holders cradle cut", "cradle", ["base"], "intersect")
    return s
