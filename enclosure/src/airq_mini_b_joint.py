"""airq-mini-b-joint: the mini B revision 1 joint test print (docs/superpowers/specs/2026-12-19-mini-b-revision-design.md,
"Joint test print"). The owner prints it (about 30 minutes, no support) on the calibrated filament before the 3-4 hour
print, to check the hood-to-base joint and the board's back-wall channel.

The pieces are cut from a full-size B case (`hood_base.hood_and_lbase` on `shape_layout_b1.layout_b1`'s W x D x H,
every size from `hood_base`'s param helpers, so both builds share one source): each body is intersected with its
piece's box and the bodies renamed `hood` and `base` (the exports `airq-mini-b-joint-hood.*` and `-base.*`).

- `hood`: a 22 mm high cut (over the skirt) of the hood's back-right corner, jt_d deep from the back face: the right
  side wall, the back round, the frame with its side groove, one locking snap (`hood_base.lock_snap`). It prints
  front face down, as the hood: the cut face at y = case_d - jt_d lies on the plate (the first part of the snap's
  45 deg root web is cut off with it, so the web starts on the plate).
- `base`: the matching corner of the L-base, from the cut at jt_base_x0 to the right side: floor and foot, rim,
  the back wall with its right edge tongue, the snap's pad, catch pocket and release slot, and jt_ch_len of the
  board's back-wall channel with its detent (`hood_base.board_channel`) at the board's place, which takes the real
  board's rear edge (its J2/J4 end goes in first: J1 stops it about 11.7 mm in). It prints floor down, as the base.

The snap's place along the wall and its height are model B's to choose (Task 4); here the tab ends where its pad keeps
clr_snap off the frame's 45 deg inside (the piece is only jt_d deep), at the height `hood_base`'s tests use. The
channel stands on the floor (its seat at the floor's top) rather than at the board's lower end in B.
"""
from __future__ import annotations

import hood_base as HB
import shape_layout_b1 as L1
import shape_study as SS
from sclib import Script

DESIGN = "airq-mini-b-joint"
OUTPUT = "airq-mini-b-joint.sc"
LAYOUT = L1.layout_b1()
LAY_NOTE = "shape_layout_b1.layout_b1"

# print orientation (encbuild.print_exports), as model B: the hood front face down, the base floor down
PRINT_PARTS = {"hood": {"turns": [("x", 90)]}, "base": {"turns": []}}
EXPORTS = [f"export/{DESIGN}-{part}.{ext}" for part in PRINT_PARTS for ext in ("3mf", "step")]


def _r(x: float) -> float:
    return round(x, 4)


def _params(s: Script) -> None:
    lay, p = LAYOUT, s.param
    p("case_w", _r(lay.W), f"{LAY_NOTE}: the full-size case's width (x), the hood's outer size")
    p("case_d", _r(lay.D), f"{LAY_NOTE}: the full-size case's depth (y), the hood's outer size")
    p("case_h", _r(lay.H), f"{LAY_NOTE}: the full-size case's height (z), the hood's outer size")
    p("board_x0", _r(lay.board_at[0]), f"{LAY_NOTE}: the board's bare face (as model B's)")
    p("board_y1", _r(lay.board_at[1]), f"{LAY_NOTE}: the board's rear edge, J1's mouth (as model B's)")
    p("jt_over", 1.0, "joint test: the piece boxes run this far past the case's faces (model only)")
    p("jt_w", 30.0, "joint test: the hood piece's width from the right side (spec 'Joint test print': about 30 minutes, the box <= 30 x 30 x 25)")
    p("jt_d", 30.0, "joint test: both pieces' depth from the back face (the snap, its pad and the frame)")
    p("jt_h", 22.0, "joint test: the hood piece's height over its skirt (brief: a 22 mm high cut); the base piece is cut at the same height")
    p("jt_ch_len", 15.0, "joint test: the board channel's length (brief: 15 mm of the back-wall channel)")
    p("jt_ch_z0", "wall", "joint test: the channel's seat, on the floor's top (B's is at the board's lower end)")
    p("jt_ch_z1", "jt_ch_z0 + jt_ch_len", "derived: the channel's top")
    p("jt_base_x0", "board_x0 - clr_align - slot_t - wall", "joint test: the base piece's left cut, a wall's width of floor beside the channel's sprung lip")
    p("jt_lock_z", "wall + rim_h / 2 + lock_h", "joint test: the snap catch's square face, at the height hood_base's tests use (B chooses its own)")
    # the tab's far end: its pad's far end (y_f + clr_snap + wall) clr_snap short of the frame's 45 deg inside at the
    # pad's face (x = case_w - o_pf); the frame's edge is the panel's grown by groove_play
    p("jt_lock_y1", "case_d - frame_t - (r_plan + frame_lip - groove_play - (2 * wall + lock_gap + clr_snap)) - clr_snap - (clr_snap + wall)",
      "joint test: the snap tab's far end, its pad clr_snap short of the frame's inside slope (the piece is only jt_d deep)")
    p("jt_lock_at", "jt_lock_y1 - (snap_arm + snap_len - 2 * clr_snap) / 2", "derived: the snap's centre along the side wall (lock_snap's at)")


def build() -> Script:
    s = Script(DESIGN)
    SS.form_params(s)
    HB.hood_params(s)
    HB.channel_params(s)
    _params(s)
    HB.hood_and_lbase(s, "case_w", "case_d", "case_h")
    HB.lock_snap(s, "right", "jt_lock_at", "jt_lock_z")
    HB.board_channel(s, "Joint board", "board_x0", "board_y1", "jt_ch_z0", "jt_ch_z1", "base")
    # the pieces: each body intersected with its box
    top = "reveal + jt_h"
    s.box("Joint hood piece", ["case_w - jt_w", "case_d - jt_d", "-jt_over"], ["jt_w + jt_over", "jt_d + jt_over", f"{top} + jt_over"],
          body="hood_piece")
    s.combine("Joint hood cut", "shell", ["hood_piece"], "intersect")
    s.rename_body("shell", "hood")
    s.box("Joint base piece", ["jt_base_x0", "case_d - jt_d", "-jt_over"],
          ["case_w + jt_over - jt_base_x0", "jt_d + jt_over", f"{top} + jt_over"], body="base_piece")
    s.combine("Joint base cut", "base", ["base_piece"], "intersect")
    return s
