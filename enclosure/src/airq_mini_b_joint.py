"""airq-mini-b-joint: the mini B revision 1 joint test print (docs/superpowers/specs/2026-12-19-mini-b-revision-design.md,
"Joint test print"). The owner prints it (Bambu Studio's estimate: 37 minutes for the hood piece's plate and 31 for the
base piece's and the grip's, 1 h 8 min; no support) on the calibrated filament before the 3-4 hour print, to check
the hood-to-base joint and the board's hold.

The pieces are cut from a full-size B case (`hood_base.hood_and_lbase` on `shape_layout_b1.layout_b1`'s W x D x H,
every size from `hood_base`'s param helpers, so both builds share one source): each body is intersected with its
piece's box and the bodies renamed `hood` and `base`, with a third body `grip` (the exports `airq-mini-b-joint-hood.*`,
`-base.*` and `-grip.*`).

- `hood`: a 22 mm high cut (over the skirt) of the hood's back-right corner, jt_d deep from the back face: the right
  side wall, the back round, the frame with its side groove, one locking snap (`hood_base.lock_snap`). It prints
  front face down, as the hood: the cut face at y = case_d - jt_d lies on the plate (the first part of the snap's
  45 deg root web is cut off with it, so the web starts on the plate).
- `base`: the matching corner of the L-base, from the cut at jt_base_x0 to the right side: floor and foot, rim,
  the back wall with its right edge tongue, the snap's pad, catch pocket and release slot, and jt_ch_len of model B's
  back-wall guide (`hood_base.board_guide`, the same call) at the board's place and height, which takes the real
  board's rear edge. It prints floor down, as the base.
- `grip`: model B's board grip (`hood_base.board_grip`, the same call and place: the sprung lip and detent on the
  bare face, the reaction wall on the parts face) on a coupon of the floor jt_grip_m round it, in front of the base
  piece; the real board's lower end pressed down into it tries the bite. It prints floor down.

The snap's place along the wall and its height are model B's to choose (Task 4); here the tab ends where its pad keeps
clr_snap off the frame's 45 deg inside (the piece is only jt_d deep), at the height `hood_base`'s tests use.
"""
from __future__ import annotations

import board_sources as BS
import hood_base as HB
import shape_layout_b1 as L1
import shape_study as SS
from sclib import Script

DESIGN = "airq-mini-b-joint"
OUTPUT = "airq-mini-b-joint.sc"
LAYOUT = L1.layout_b1()
LAY_NOTE = "shape_layout_b1.layout_b1"

# print orientation (encbuild.print_exports), as model B: the hood front face down, the base floor down
PRINT_PARTS = {"hood": {"turns": [("x", 90)]}, "base": {"turns": []}, "grip": {"turns": []}}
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
    p("board_z0", _r(lay.board_at[2] - BS.MAIN["outline"][0]), f"{LAY_NOTE}: the board's lower end, the grip's and the guide's seat (as model B's)")
    p("jt_over", 1.0, "joint test: the piece boxes run this far past the case's faces (model only)")
    p("jt_w", 30.0, "joint test: the hood piece's width from the right side (spec 'Joint test print': about 30 minutes, the box <= 30 x 30 x 25)")
    p("jt_d", 30.0, "joint test: both pieces' depth from the back face (the snap, its pad and the frame)")
    p("jt_h", 22.0, "joint test: the hood piece's height over its skirt (brief: a 22 mm high cut); the base piece is cut at the same height")
    p("jt_ch_len", 15.0, "joint test: the back-wall guide's length over the board's seat (brief: 15 mm of the back-wall channel)")
    p("jt_ch_z1", "board_z0 + jt_ch_len", "derived: the guide's top (B's runs to the board's top end)")
    p("jt_grip_m", 2.0, "joint test: the grip coupon's floor round the grip (model B's floor under it); 2 keeps it in front of the base piece (y from case_d - jt_d)")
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
    HB.grip_params(s)
    HB.hood_and_lbase(s, "case_w", "case_d", "case_h")
    HB.lock_snap(s, "right", "jt_lock_at", "jt_lock_z")
    # model B's hold on the board, by the same calls (Task 4 fix 1): the back-wall guide in the base's corner, and the
    # grip on a coupon of B's floor (body `grip`: B's grip lies 20 mm in front of the corner piece)
    HB.board_guide(s, "Board guide", "board_x0", "board_y1", "board_z0", "jt_ch_z1", "base")
    g = HB._grip("board_x0", "board_z0")
    s.box("Joint grip floor", [f"({g['x_lip0']}) - jt_grip_m", "grip_y0 - jt_grip_m", 0],
          [f"({g['x_wall1']}) - ({g['x_lip0']}) + 2 * jt_grip_m", "grip_w + 2 * jt_grip_m", "wall"], body="grip")
    HB.board_grip(s, "Board grip", "board_x0", "board_z0", "grip")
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
