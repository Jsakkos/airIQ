"""airq-mini-a: the airQ mini shape study's model A, the soft block (docs/superpowers/specs/2026-12-17-mini-shape-study-design.md),
revision 1: the hood and the L-base, built to the print lessons (docs/superpowers/specs/2026-12-20-mini-a-revision-design.md;
the lessons: docs/superpowers/specs/2026-12-20-enclosure-lessons.md; plan: docs/superpowers/plans/2026-12-20-mini-a-revision.md).

`shape_layout_a1.layout_a1`: A's poses (the board flat on top, its parts up and its LEDs at the front; the SEN66 on
the floor under it on its long edge, ports to the rear, inlet end left; the tongue on edge at the left, its VEML7700
at its front edge behind the light hole) in a case 4 mm wider to the right (the button's flexure on the front's
flat), deep enough that a down-angle USB-C plug's envelope ends flush with the back face, and tall enough that its
opening stays under the back-top round; the SEN66 moved forward so the plug's drop keeps 4.45 from its ports.

The form is `hood_base`'s with plain plate fillets (`hood_and_lbase(plate="fillet")`, owner 2026-12-20: "no 45 deg
facet, fillets alone are fine"): the hood (body `shell`: front, top, left and right walls, a return frame round the
back) and the L-shaped base (body `base`: foot, floor, rim and the back wall in the frame's grooves), r_plan 6 and
r_top 4. The hood prints front face down, the base floor down; nothing needs support except the plate fillets the
owner accepted (PRINT_UNSLOPED); PRINT_BRIDGES lists every bridge and its span. The front is quiet: two horizontal
clear PETG windows over the LEDs, the labels inlaid black under them (bodies `label_co2`, `label_pm`), the flexure
button over SW1 (its beam along z, centred on SW1, on the front's flat), the light sensor's round hole. The hole
bands (whole rows, `shape_layout_a1.band_centres`): the intake on the left side, the outlet on the right side and on
the base's back wall at the same rows. A locking snap low on each side wall, behind the tongue, under the bands' 10 mm
line, released through the base's floor: on the right B's (`hood_base.lock_snap`), on the left reversed (`_left_snap`:
J2's and J4's plugs stand where B's tab would come down, so the hood carries only a rigid catch and the base the
spring, a beam cut free of its rim), both with B's values.

Every position comes from the layout (comment "shape_layout_a1.layout_a1") or from interface.yaml (the board), as
parameters; `placements` puts the references where the layout does. The check is `shape_study_check`.
"""
from __future__ import annotations

import math
from pathlib import Path

import board_sources as B
import hood_base as HB
import shape_layout as SL
import shape_layout_a1 as SLA1
import shape_study as SS
import snapfit
from sclib import Script

DESIGN = "airq-mini-a"
OUTPUT = "airq-mini-a.sc"
LAYOUT = SLA1.layout_a1()
REF = Path(__file__).resolve().parents[1] / "reference"
LAY_NOTE = "shape_layout_a1.layout_a1"

# the bodies (shape_study_check reads these): the hood, the base, the windows and the label inlays; what comes down
# together with the hood
PARTS = ("shell", "base", "window_co2", "window_pm", "label_co2", "label_pm")
SHELL_PARTS = ("shell", "window_co2", "window_pm", "label_co2", "label_pm")

# print orientation (encbuild.print_exports): the hood face down on the textured plate, the windows and the label
# inlays with it (their job is the hood's, kept in place), the base as built (its floor on the bed)
PRINT_PARTS = {
    "shell": {"turns": [("x", 90)]},
    "window_co2": {"turns": [("x", 90)], "ref": "shell"},
    "window_pm": {"turns": [("x", 90)], "ref": "shell"},
    "label_co2": {"turns": [("x", 90)], "ref": "shell"},
    "label_pm": {"turns": [("x", 90)], "ref": "shell"},
    "base": {"turns": []},
}
EXPORTS = [f"export/{DESIGN}-{part}.{ext}" for part in PRINT_PARTS for ext in ("3mf", "step")]

LABEL_OVERSHOOT = SL.LABEL_OVERSHOOT     # the built-in font's round glyphs pass the baseline and the cap height by 0.07 (measured)
SIDES = ("left", "right")
OWNER_FILLETS = "owner 2026-12-20: plain fillets at the plate, no facet"

# The hood prints front face down (+y up), the base floor down. Every box joined to the hood starts in the front wall,
# is sloped 45 deg on its -y underside or is a bridge; every box joined to the base stands on its floor. The only
# undersides past 45 deg are the plate-side fillets the owner accepted and the right lock room's roof (name -> why):
PRINT_UNSLOPED = {
    "Shell plan fillet": f"{OWNER_FILLETS} (the front's vertical rounds at the plate; the back ones print upward)",
    "Shell top fillet": f"{OWNER_FILLETS} (the front-top round at the plate; the side and back rounds print upward)",
    "Shell face fillet": f"{OWNER_FILLETS} (the skirt's front edge at the reveal, bed_chamfer)",
    "Base plate fillet": f"{OWNER_FILLETS} (the base's bottom perimeter on the bed)",
    # not an owner fillet: the executor's call (final review), printed unsupported as the slice shows
    "Lock room right": "the right lock room's roof in the back frame, 37 deg from flat over 5 mm (a 45 deg roof left the frame's first layers a floating strip; Bambu Studio slices this one clean)",
}
# bridges (held at both ends, no cantilever), name -> span (an expression, <= 10 mm); build() adds each blind band
# hole's skin (a hole_d disc over the hole cut from the face)
PRINT_BRIDGES = {
    # each locking pad's lip over its catch pocket, along y between the pad's ends (base, floor down); on the left the
    # beam's lip over its pocket
    "Lock pocket left": "snap_len",
    "Lock pocket right": "snap_len",
}


def _r(x: float) -> float:
    return round(x, 4)


# --- parameters -----------------------------------------------------------------------------------

def _layout_params(s: Script) -> None:
    lay, p = LAYOUT, s.param
    p("W", _r(lay.W), f"{LAY_NOTE}: case width (x): layout_a's + GROW_W 4 to the right (the button's flexure on the flat)")
    p("D", _r(lay.D), f"{LAY_NOTE}: case depth (y, front face to back): J1's mouth + plug_out + clr_remove")
    p("H", _r(lay.H), f"{LAY_NOTE}: case height (z, shelf to top): J1's axis + plug_up + clr_remove + r_top")
    m = B.MAIN
    p("board_w", m["outline"][0], "main board width along x (interface.yaml mechanical.main.outline)")
    p("board_d", m["outline"][1], "main board depth along y (interface.yaml mechanical.main.outline)")
    p("board_t", m["thickness"], "main board thickness (interface.yaml mechanical.main)")
    p("board_x0", _r(lay.board_at[0]), f"{LAY_NOTE}: the board's left edge")
    p("board_y0", _r(lay.board_at[1] - m["outline"][1]), f"{LAY_NOTE}: the board's front edge (its STEP origin, the rear edge, less board_d)")
    p("board_z0", _r(lay.board_at[2]), f"{LAY_NOTE}: the board's underside")
    p("board_x1", "board_x0 + board_w", "derived: the board's right edge")
    p("board_y1", "board_y0 + board_d", "derived: the board's rear edge (J1's mouth)")
    p("board_z1", "board_z0 + board_t", "derived: the board's top (its parts face)")
    S = SL.SEN
    p("sen_l", S["L"], "SEN66 length (ref_sen66, the datasheet)")
    p("sen_up", S["W"], "SEN66 width, standing up here (ref_sen66)")
    p("sen_d", S["H"], "SEN66 depth, port face to connector face (ref_sen66)")
    p("sen_d_tol", SL.SEN_D_TOL, "SEN66 depth tolerance: the check takes 20.8 and 21.8 (spec, the port face the datum; shape_layout.SEN_D_TOL)")
    p("sen_x0", _r(lay.sen_at[0]), f"{LAY_NOTE}: SEN66 inlet end (left)")
    p("sen_y1", _r(lay.sen_at[1]), f"{LAY_NOTE}: SEN66 port face (rear, the datum): PORT_GAP 4.45 in front of the plug's drop")
    p("sen_z0", _r(lay.sen_at[2]), f"{LAY_NOTE}: SEN66 on the floor")
    p("sen_x1", "sen_x0 + sen_l", "derived: SEN66 outlet end (right)")
    p("sen_y0", "sen_y1 - sen_d", "derived: SEN66 connector face (front)")
    p("sen_top", "sen_z0 + sen_up", "derived: SEN66 top")
    tg = B.TONGUE
    p("tongue_w", tg["outline"][0], "tongue length, its long (VEML7700) edge: vertical here (interface.yaml)")
    p("tongue_dp", tg["outline"][1], "tongue depth along y (interface.yaml)")
    p("tongue_t", tg["thickness"], "tongue thickness (interface.yaml)")
    p("tongue_x0", _r(lay.tongue_at[0]), f"{LAY_NOTE}: the tongue's back face (no parts), 2.5 behind the left wall")
    p("tongue_y0", _r(lay.tongue_at[1]), f"{LAY_NOTE}: the tongue's front edge (VEML7700)")
    p("tongue_z0", _r(lay.tongue_at[2]), f"{LAY_NOTE}: the tongue's bottom, clr_align over the floor")
    p("tongue_x1", "tongue_x0 + tongue_t", "derived: the tongue's PCB parts face")
    p("tongue_y1", "tongue_y0 + tongue_dp", "derived: the tongue's rear edge (its Qwiic)")
    p("tongue_top", "tongue_z0 + tongue_w", "derived: the tongue's top edge")
    ant = SL.part_boxes(lay)["antenna"]
    p("ant_x0", _r(ant[0]), f"{LAY_NOTE}: the ESP32 module's antenna overhang, its left end (x)")
    p("ant_x1", _r(ant[3]), f"{LAY_NOTE}: the antenna overhang's right end (x)")
    p("ant_y1", _r(ant[4]), f"{LAY_NOTE}: the antenna overhang's rear end, past the board's rear edge (interface.yaml antenna.overhang)")
    p("ant_z1", _r(ant[5]), f"{LAY_NOTE}: the antenna overhang's top (the module over the board)")


def _board_params(s: Script) -> None:
    m, p = B.MAIN, s.param
    chain = {d["ref"]: d["center_x"] for d in m["leds"]["chain"]}
    p("led_fy", m["leds"]["face_y"], "LED light faces from the board's rear edge (interface.yaml leds.face_y)")
    p("led_cz", m["leds"]["light_center_z"], "LED light centre above the board (interface.yaml leds)")
    p("led_y", "board_y1 - led_fy", "derived: the LED light faces' y")
    p("led_z", "board_z1 + led_cz", "derived: the LED light centre's z")
    p("led_co2_cx", (chain["D1"] + chain["D2"]) / 2, "CO2 half: midway between D1 and D2 (interface.yaml leds.chain)")
    p("led_pm_cx", (chain["D3"] + chain["D4"]) / 2, "PM2.5 half: midway between D3 and D4 (interface.yaml leds.chain)")
    btn = m["button"]
    p("sw_cx", btn["actuator_center_x"], "SW1 actuator x on the board (interface.yaml button)")
    p("sw_cz", btn["actuator_center_z"], "SW1 actuator centre above the board (interface.yaml button)")
    p("sw_x", "board_x0 + sw_cx", "derived: SW1 actuator x, the flexure's axis")
    p("sw_z", "board_z1 + sw_cz", "derived: SW1 actuator centre z")
    p("sw_travel", B.sw_travel(), "SW1 travel (interface.yaml button comment, board_sources)")
    p("sw_tip", f"board_y0 + board_d - {btn['actuator_tip_y']}", "SW1 actuator tip y at rest: 0.24 past the front edge (interface.yaml button)")
    p("y_pad", "sw_tip - flex_gap", "pad rod: its end face, flex_gap in front of the actuator's tip (airq_face.flex_params)")
    p("flex_stop", "board_y0 - y_pad", "hard stop: the rod's end bottoms on SW1's body face (flush with the board's front edge) after this travel (airq_face.flex_params)")
    p("flex_over", "flex_stop - flex_gap - sw_travel", "hard stop: the rod can still move this far after the switch bottoms: the switch's own stop takes the push (airq_face.flex_params)")
    p("sw_force", B.sw_force(), "SW1 operating force, N (interface.yaml button comment, board_sources)", unit="")
    usb = m["usb_c"]
    p("usb_cx", usb["center_x"], "USB-C centre on the board (interface.yaml usb_c)")
    p("usb_sh", usb["shell"][1], "USB-C shell height (interface.yaml usb_c)")
    p("usb_mouth", usb["mouth_y"], "USB-C mouth past the board's rear edge (interface.yaml usb_c.mouth_y)")
    p("usb_x", "board_x0 + usb_cx", "derived: J1's axis x")
    p("usb_z", "board_z1 + usb_sh / 2", "derived: J1's axis z")


def _face_params(s: Script) -> None:
    p = s.param
    # windows: horizontal bars at the LEDs' light centre, centred along x on each pair
    p("win_y_back", "led_y - lg_gap", "derived: the windows' back face, lg_gap in front of the LED faces")
    p("win_z0", "led_z - win_h / 2", "derived: the windows' lower edge (centred on the LED light centre)")
    p("win_co2_x0", "board_x0 + led_co2_cx - win_len / 2", "derived: the CO2 window's left edge, centred on D1/D2")
    p("win_pm_x0", "board_x0 + led_pm_cx - win_len / 2", "derived: the PM2.5 window's left edge, centred on D3/D4")
    p("frame_m", 1.0, "shape study A: the light frame's margin round the windows (behind the face, to the windows' back)")
    # the button: shape_study.face_flexure along z, the beam centred on SW1 (the case grew 4 to the right for it),
    # its slot flex_flat_m clear of where the plan fillet starts
    p("flex_w", 4.0, "shape study A: flexure beam width (at least 4.0, B's)")
    p("flex_slot", 0.5, "slots round the flexure beam (cut through its skin; shape_study.face_flexure)")
    p("flex_flat_m", 0.5, "shape study A: the flexure's slot at least this far from where the plan fillet starts")
    p("flex_bx0", "sw_x - flex_w / 2", "derived: the beam's left edge (the beam centred on SW1's axis)")
    p("flex_bx1", "sw_x + flex_w / 2", "derived: the beam's right edge")
    p("rod_d", 2.4, "pad rod diameter (the actuator is 2.0 wide; B's)")
    p("flex_ring_d", "flex_w - 0.8", "the button's debossed ring, outer diameter: 0.4 inside the beam's edges")
    p("flex_ring_x", "sw_x", "derived: the ring's centre, on SW1's axis (the beam's centre)")
    # labels under their windows (label_h and the subscript's sizes are hood_base's: strokes >= 0.8)
    p("label_sub_gap", 0.4, "gap between the label's O and its subscript")
    p("label_co_w", "2.04 * label_h", "width of 'CO' in the built-in font (measured: 2.04 x the cap height)")
    p("label_pm_w", "4.03 * label_h", "width of 'PM2.5' in the built-in font (measured: 4.02 x the cap height)")
    p("lab_gap", SL.LAB_GAP, "shape study A: gap from a label's cap height (its overshoot) to its window")
    p("lab_web", SL.WEB, "a label keeps WEB from the button's slot (shape_layout.WEB)")
    p("lab_z", "win_z0 - lab_gap - label_h", "derived: the labels' baseline")
    p("lab_co2_x", "win_co2_x0 + win_len / 2", "derived: the CO2 label's centre, under its window")
    p("lab_pm_x", "min(win_pm_x0 + win_len / 2, flex_bx0 - flex_slot - lab_web - label_pm_w / 2)",
      "derived: the PM2.5 label's centre, under its window, moved left to keep lab_web from the button's slot")
    # the light sensor's window
    veml = SL.tongue_local()["veml"]
    p("veml_along", veml[0], "VEML7700 window along the tongue's long edge (interface.yaml, shape_layout.tongue_local)")
    p("veml_up", veml[2], "VEML7700 window's face over the tongue's back face (shape_layout.tongue_local)")
    p("veml_d", SL.LSW_D, "the VEML7700's round window in the front (shape-study brief)")
    p("veml_x", "tongue_x0 + veml_up", "derived: the light window's x")
    p("veml_z", "tongue_z0 + veml_along", "derived: the light window's z")
    p("open_min", SL.OPEN_MIN, "spec 'Air': every opening's lower edge at least this far over the shelf")
    # slack bay (kept free: the check's ko_bay)
    bay = LAYOUT.slack_bay
    p("cable_gh_d", SL._gh_d(), "SEN66 cable (JST GH) bundle diameter (airq_mini; to confirm)")
    for i, (n, what) in enumerate((("bay_x0", "left"), ("bay_y0", "front"), ("bay_z0", "bottom (the floor)"),
                                   ("bay_x1", "right"), ("bay_y1", "rear (the cradle's front ribs)"), ("bay_z1", "top (the 10 mm rule)"))):
        p(n, _r(bay[i]), f"{LAY_NOTE}: the slack bay on the floor in front of the SEN66: its {what}")


def _band_params(s: Script) -> None:
    """Each band piece's extent (its holes' edges) as parameters `<kind>_<face>_{u0,u1,z0,z1}`."""
    out = []
    for kind, pieces in SLA1.bands(LAYOUT).items():
        for face, q in pieces:
            names = tuple(f"{kind}_{face}_{e}" for e in ("u0", "u1", "z0", "z1"))
            along = "x" if face in ("front", "rear") else "y"
            for n, val, what in zip(names, q, (f"{along} from", f"{along} to", "z from", "z to")):
                s.param(n, _r(val), f"{LAY_NOTE}: the {kind} band on the {face}, {what} (its holes' edges; shape_layout_a1.bands)")
            out.append((kind, face, names))
    s.hole_fields = out


def _lock_params(s: Script) -> None:
    p = s.param
    p("WEB", SL.WEB, "opaque face a hole keeps round a feature (shape_layout.WEB)")
    p("lock_web", 0.25, "locking tabs: their top this far more than WEB under the bands' 10 mm line")
    p("lock_z", "open_min - WEB - lock_web - snap_len + lock_h",
      "derived: the locking snaps' catch face: the tab's top (lock_z - lock_h + snap_len) WEB + lock_web under the bands' lowest hole edge")
    p("lock_front", "tongue_y1 + 1.5", "the tongue's rear groove (its walls and rib) ends here at most (the snaps start clr_remove behind it)")
    p("lock_at", "lock_front + clr_remove + (wall + lock_gap + 0.3) + (snap_arm + snap_len - 2 * clr_snap) / 2",
      "derived: the locking snaps' centre along the side walls: each tab's root web clr_remove behind the tongue's rear groove "
      "(the tab, its web and the base's notch need 19 mm; between the tongue and the board's rear corner there are 12)")
    # the left snap, reversed (_left_snap): its beam on the base, the catch on the hood's wall
    p("lock_at_l", "lock_front + clr_remove + (snap_arm + snap_len - 2 * clr_snap) / 2",
      "derived: the left snap's centre along y: its beam's root clr_remove behind the tongue's rear groove (the catch then "
      "comes down behind J4's plug room, test_left_catch_on_the_wall)")
    p("lock_slit", 0.6, "the left snap's beam: the slits round it through the floor (outside it, past its end), wide enough that a 0.4 nozzle leaves them open")
    p("lock_end", 1.2, "the left snap's beam: its length past the pocket (the pocket's lip, a bridge, held at both ends)")
    p("lock_lead", 0.4, "the hood's left wall: a 45 deg lead-in on its bottom inside edge over the beam (the wall comes down past the beam's top)")


BOARD_POSTS = ("FL", "FR", "RL", "RR")           # the base's corner guides (front/rear, left/right)
BOARD_CLAMPS = ("FL", "RL")                      # the hood's clamps over the bare top corners (FR has SW1, RR the module)


def _clamp_tip(x0: float, x1: float, z0: float) -> float:
    """The RL clamp's tip (y, a number): its -y face rises 45 deg from its underside z0 toward -y, so it passes every
    part in front of it whose courtyard (hood_base.board_courtyards) overlaps x0..x1 clr_align over the board's max
    part height (interface.yaml)."""
    bx0, by1, bz1 = LAYOUT.board_at[0], LAYOUT.board_at[1], LAYOUT.board_at[2] + B.MAIN["thickness"]
    top = bz1 + B.MAIN["max_part_height"]
    tip = by1 - 0.5
    for (X0, Y0), (X1, Y1) in HB.board_courtyards().values():
        if bx0 + X0 < x1 and x0 < bx0 + X1 and by1 - Y0 < by1 - 0.5:
            tip = max(tip, by1 - Y0 + SLA1.CLR_ALIGN + (top - z0))
    return tip


def _hold_params(s: Script) -> None:
    """The board's hold (spec 'Holding the board'): four rigid corner guides from the base, each crush bump's size, and
    the hood's two clamps."""
    p, v = s.param, s.v
    ko = SL.keepouts(LAYOUT)
    p("board_t_tol", 0.16, "main board thickness tolerance, +-10 % (JLCPCB's for boards >= 1.0 mm; to confirm with the fab)")
    p("bp_out_tol", 0.1, "main board outline tolerance on its width and depth, +-0.1 (+-0.05 at each of two opposite bumps)")
    p("bp_ledge_z", "board_z0", "the corner guides' ledges: their tops, where the board rests (the layout's board_z0, clr_remove over the SEN66)")
    p("bp_ledge", 2.0, "the front ledges' reach in under the board's corners, in x")
    p("bp_lead", 1.0, "the guides' 45 deg lead-ins on their top inner edges (a board up to about 1 mm off its place is led in)")
    p("bp_top", "board_z1 + bp_lead + 1.0", "the guides' side and rear walls: their tops, a lead-in and 1.0 of straight face over the board")
    p("bp_front_x0", "wall + clr_holes", "FL: the guide's left face, clr_holes off the left wall (its intake holes stay open)")
    p("bp_front_y0", "wall + clr_snap", "FL, FR: the guides' fronts, at the base core's inset (the hood's front wall comes down past them)")
    p("bp_fl_y1", "tongue_y0 - clr_align", "FL: the guide's back, clr_align in front of the tongue's way down")
    p("bp_fr_y1", "board_y0 + 4.9", "FR: the guide's back (the GH cable's run and the slack bay stay behind and left of it)")
    p("bp_fr_x1", "board_x1 + clr_align + wall", "FR: the guide's right face, a wall's thickness outside the board's edge")
    p("bp_arm_o", "2 * wall + lock_gap + clr_snap", "RL, RR: the guides stay this far in from the side walls' outsides where the locking tabs come down")
    p("bp_snap_o", "2 * wall + lock_gap + max(release_t, lock_d + 2 * clr_snap) + 0.08",
      "RL, RR: and this far where the catches come down and the release slots open (the slots' inner edges, 0.08 to spare)")
    p("bp_side_y1", "lock_at - (snap_arm + snap_len - 2 * clr_snap) / 2 + snap_arm - 2 * clr_snap",
      "RL, RR: the side walls end clr_snap in front of the catches' sweep (the tab's catch from y_c, clr_snap round it)")
    p("bp_rear_y0", _r(ko["plug_j4"][4] + SLA1.CLR_ALIGN),
      f"{LAY_NOTE}: RL, RR: the guides' fronts, clr_align behind J4's plug room (shape_layout.keepouts plug_j4)")
    p("bp_rear_y1", "board_y1 + clr_align + wall", "RL, RR: the guides' backs: the rear walls a wall thick, clr_align behind the board's rear edge")
    # the crush bumps: a 90 deg tooth on each side wall, its peak at bp_rib_z, its underside 45 deg, its top an entry
    # ramp of rise bp_rib_rise; the board's edge crushes it in the layer plane (board_hold_specs)
    p("bp_rib_i", 0.12, "crush bumps: each one's bite into the board's edge at its peak (nominal board; +-bp_out_tol / 2)")
    p("bp_rib_rise", 0.3, "crush bumps: their entry ramps' rise per mm down (17 deg: the press stays under 30 N)")
    p("bp_rib_z", "bp_ledge_z + 0.5", "crush bumps: their peaks' height, so their crushed zones stay 0.2 inside the board's edge at its thinnest")
    p("bp_rib_y_fl", "(board_y0 + bp_fl_y1) / 2", "FL: its bump's place along y (the guide's part beside the board)")
    p("bp_rib_y_fr", "board_y0 + 2.4", "FR: its bump's place along y")
    p("bp_rib_y_r", "(bp_rear_y0 + bp_side_y1) / 2", "RL, RR: their bumps' place along y")
    # the hood's clamps, clr_align over the board's top (with the ledges they leave the board 2 clr_align of play,
    # so a board bowed up to 0.45 rests on its corners and is held without being forced flat)
    p("bc_z0", "board_z1 + 2 * clr_align", "the hood's board clamps: their undersides, 2 clr_align over the board's top at rest (a board board_t_tol thick still clears)")
    cy = HB.board_courtyards()["J3"]
    p("bc_fl_x1", f"board_x0 + {_r(cy[0][0])} - clr_align", "the FL clamp's right face, clr_align left of J3's courtyard (hood_base.board_courtyards)")
    p("bc_fl_y1", "board_y0 + 3.0", "the FL clamp's back (a fin from the front wall over the board's bare left strip)")
    p("bc_rl_x0", "sen_x0 - clr_align + clr_snap", "the RL clamp's left face, clr_snap right of the RL guide's rear wall (it comes down past it)")
    p("bc_rl_x1", "bc_rl_x0 + 4.5", "the RL clamp's right face")
    p("bc_rl_y1", "board_y1 + 0.9", "the RL clamp's back, past the board's rear edge (no guide there)")
    p("bc_rl_tip", _r(_clamp_tip(v("bc_rl_x0"), v("bc_rl_x1"), v("bc_z0"))),
      "derived: the RL clamp's tip; its -y face rises 45 deg from there, clr_align over the parts in front of it at the board's max part height")



def _tongue_courtyards() -> dict:
    """{ref: (X0, Y0, X1, Y1)}: the tongue's parts' courtyards in its frame (X along its 22 mm width from its bottom
    end, Y back from its front edge; hardware/src/tongue/layout.yaml and the footprints, as airq_mini_b.tongue_parts
    reads them)."""
    import yaml
    import airq_mini_b as MB
    lay = yaml.safe_load((B.REPO / "hardware" / "src" / "tongue" / "layout.yaml").read_text(encoding="utf-8"))["placement"]
    feet = {"U1": "WSON-8_L2.5-W2.5-P0.50_TI-DEJ", "U2": "LED-SMD_4P-L6.8-W2.4_VEML7700-TR",
            "J1": "CONN-SMD_4P-P1.00_SM04B-SRSS-TB-LF-SN"}
    out = {}
    for ref in ("U1", "U2", "C1", "C2", "J1"):
        at = lay[ref]["at"] if isinstance(lay[ref], dict) else lay[ref]
        x, y, rot = at
        (cx0, cy0), (cx1, cy1) = B.courtyard(feet[ref]) if ref in feet else MB.CAP_0402
        cx0, cy0, cx1, cy1 = {0: (cx0, cy0, cx1, cy1), 90: (cy0, -cx1, cy1, -cx0), 180: (-cx1, -cy1, -cx0, -cy0),
                              270: (-cy1, cx0, -cy0, cx1)}[round(rot) % 360]
        out[ref] = (x + cx0, y + cy0, x + cx1, y + cy1)
    return out


def _cradle_params(s: Script) -> None:
    """The SEN66's cradle (spec 'Holding the SEN66') and the tongue's grooves (spec 'Holding the tongue')."""
    p, v = s.param, s.v
    # the base's front corners, cut back inside the hood's inner plan round (_front_rounds)
    p("front_round_r", "(r_plan - wall - clr_snap + 0.02) / 0.991444861", "the front round cut's arc radius: its 15 deg chords 0.02 outside the core's round r_plan - wall - clr_snap (0.991444861 = cos 7.5 deg)")
    p("front_round_z0", "wall - 0.5", "the front round cut's bottom: over the foot (reveal), under the guides' feet (wall - 0.3)")
    p("crib_t", 1.2, "SEN66 cradle ribs: thickness")
    p("crib_w", 3.0, "SEN66 cradle ribs: length along the module's edge")
    p("crib_h", 12.0, "SEN66 cradle ribs (the connector face's ends, the left and right ends): height over the module's bottom (spec: about 12)")
    p("crib_rh", 2.5, "SEN66 cradle: the port face's ribs' height over the module's bottom (under its ports)")
    p("crib_fy1", "sen_y1 - sen_d - sen_d_tol - clr_align", "derived: the connector face's ribs' inner face, clr_align in front of a 21.8 deep module (port face the datum)")
    p("crib_ry0", "sen_y1 + clr_align", "derived: the port face's ribs' inner face")
    S_ = SL.SEN
    rd_x1 = v("sen_x0") + S_["inlet_rd_x"] + S_["inlet_rd_d"] / 2
    out_x0 = v("sen_x0") + S_["outlet_x"] - S_["outlet_d"] / 2
    p("crib_sq_x", _r(v("sen_x0") + (S_["inlet_sq_x0"] + S_["inlet_sq_x1"]) / 2), "the port face's rib under the square inlet: its centre (ref_sen66)")
    p("crib_mid_x", _r((rd_x1 + out_x0) / 2), "the port face's middle rib: midway between the round inlet and the outlet (ref_sen66)")
    # the tongue's grooves
    cy = _tongue_courtyards()
    p("tg_wall", 1.2, "tongue grooves: the parts-face cheeks' and the rear end wall's thickness")
    p("tg_grip", 3.0, "tongue grooves: the bare-face cheeks' reach along the tongue from its edge")
    p("tg_bare", 1.5, "tongue grooves: the parts-face cheeks' reach: the strip in front of the thermal slot and behind it, bare (layout.yaml)")
    p("tg_lead", 0.6, "tongue grooves: 45 deg lead-ins on the cheeks' and the rear wall's top inner edges")
    p("tg_front_z1", _r(min(v("tongue_z0") + cy["U2"][0] - v("clr_align"), v("veml_z - veml_d / 2 - veml_d"))),
      "derived: the front groove's top: clr_align under the VEML7700's courtyard and veml_d under the light window")
    p("tg_rear_z1", _r(v("tongue_z0") + cy["J1"][0] - v("clr_align")),
      "derived: the rear groove's top: clr_align under the Qwiic connector's courtyard (under its plug's room)")
    p("tg_rib_i", 0.15, "tongue grooves: each crush rib's bite into the tongue's back face, the tongue against the parts-face cheek")
    p("tg_rib_l", 0.1, "tongue grooves: the ribs' full-height band along z")
    p("tg_rib_rise", 0.27, "tongue grooves: the ribs' entry ramps' rise per mm down (15 deg, as model B's: the press stays under 15 N)")
    p("tg_rib_z", "tongue_z0 + 7.0", "tongue grooves: the ribs' peaks, on the bare back face (the front strip, and the rear strip behind the mounting hole)")
    p("tg_rib_yf", "tongue_y0 + 0.75", "the front groove's rib: along y, on the front strip before the thermal slot")
    p("tg_rib_yr", "tongue_y1 - 0.75", "the rear groove's rib: along y")



def _well_params(s: Script) -> None:
    """The down-angle plug's well, the seam's step and the cable's channel (spec 'USB-C and the cable';
    shape_layout_a1's head_box, drop_box, step_box and cable_path from the same numbers)."""
    p = s.param
    for k, what in (("plug_w", "the plug's width (x) on J1's axis"), ("plug_out", "its length out of J1's mouth (y)"),
                    ("plug_t", "its drop's thickness (y): the last plug_t of plug_out"),
                    ("plug_up", "its head's reach over J1's axis (z)"), ("plug_head_dn", "its head's reach under the axis (z)"),
                    ("plug_down", "its drop's reach under the axis (z): the cable leaves its bottom"),
                    ("cable_d", "the cable's diameter at most")):
        p(k, SLA1.PLUG_A[k], f"spec 'USB-C and the cable' (shape_layout_a1.PLUG_A, a guess until a cable is bought): {what}")
    p("head_x0", "usb_x - plug_w / 2 - clr_remove", "derived: the plug's head and drop, their left side, clr_remove off the plug (shape_layout_a1.head_box)")
    p("head_x1", "usb_x + plug_w / 2 + clr_remove", "derived: the head and drop's right side")
    p("head_z0", "usb_z - plug_head_dn - clr_remove", "derived: the head's bottom")
    p("head_z1", "usb_z + plug_up + clr_remove", "derived: the head's top (H - r_top: the step's top, the hood's notch over it the head's ceiling)")
    p("drop_y0", "board_y1 + plug_out - plug_t - clr_remove", "derived: the drop's front (shape_layout_a1.drop_box): PORT_GAP behind the SEN66's port face")
    p("drop_z0", "usb_z - plug_down - clr_remove", "derived: the drop's bottom (the cable channel starts here)")
    p("step_z0", "H - r_top - frame_lip", "derived: the back panel's top edge (hood_base.panel_exprs, case_h = H), where the step rises from")
    p("step_x0", "head_x0 - wall", "derived: the step's left post, wall wide beside the head (shape_layout_a1.step_box)")
    p("step_x1", "head_x1 + wall", "derived: the step's right post's right side")
    p("cab_w", "cable_d + 2 * clr_remove", "derived: the cable channel's width and depth (shape_layout_a1.cable_path)")
    p("cab_x0", "usb_x - cab_w / 2", "derived: the cable channel's left side, centred on J1's axis")
    p("cab_x1", "usb_x + cab_w / 2", "derived: the cable channel's right side")
    p("cab_y0", "D - cab_w", "derived: the cable channel's front, cab_w in from the back face")
    p("cable_mouth", "cable_d - 0.4", "spec 'USB-C and the cable': the lips leave the channel's mouth this wide (B's: the cable presses in past them)")
    p("cable_lip_t", 1.0, "cable lips: their thickness along y, at the back face (B's)")


def params(s: Script) -> None:
    """Every parameter A's build reads, before its first feature (the holder test print takes them all)."""
    SS.form_params(s, over={"r_plan": (SLA1.FORM["r_plan"], f"{LAY_NOTE}: plan radius (spec 'Form': B's; shape_layout_a1.FORM)"),
                            "r_top": (SLA1.FORM["r_top"], f"{LAY_NOTE}: top-edge radius (spec 'Form': B's; shape_layout_a1.FORM)")})
    HB.hood_params(s)
    _layout_params(s)
    _board_params(s)
    _face_params(s)
    _band_params(s)
    _lock_params(s)
    _hold_params(s)
    _cradle_params(s)
    _well_params(s)


# --- the face's own features and the hole bands ------------------------------------------------------------

def _flex_span(v) -> tuple[float, float, float, float]:
    """The button's U slot on the front (x0, x1, z0, z1): shape_study.face_flexure along z."""
    return (v("flex_bx0 - flex_slot"), v("flex_bx1 + flex_slot"), v("sw_z - flex_len"), v("sw_z + rod_d / 2 + 0.5 + flex_slot"))


def face_features(s: Script) -> dict:
    """{face: [(u0, u1, z0, z1)]}: what a hole keeps WEB clear of, as numbers: on the front the windows, the light
    window, the labels and the flexure (the front has no holes: the check's record of the quiet face)."""
    v = s.v
    co_w = v("label_co_w + label_sub_gap + label_sub_w")
    z_lo, z_hi = v("lab_z") - LABEL_OVERSHOOT, v("lab_z + label_h") + LABEL_OVERSHOOT
    front = [
        (v("win_co2_x0"), v("win_co2_x0 + win_len"), v("win_z0"), v("win_z0 + win_h")),
        (v("win_pm_x0"), v("win_pm_x0 + win_len"), v("win_z0"), v("win_z0 + win_h")),
        (v("veml_x - veml_d / 2"), v("veml_x + veml_d / 2"), v("veml_z - veml_d / 2"), v("veml_z + veml_d / 2")),
        (v("lab_co2_x") - co_w / 2, v("lab_co2_x") + co_w / 2, v("lab_z - label_sub_drop - label_sub_off") - LABEL_OVERSHOOT, z_hi),
        (v("lab_pm_x - label_pm_w / 2"), v("lab_pm_x + label_pm_w / 2"), z_lo, z_hi),
        _flex_span(v),
    ]
    return {"front": front}


def fields(s: Script) -> list[tuple[str, str, tuple[str, str, str, str]]]:
    """(kind, face, (u0, u1, z0, z1)) of every band piece the build cuts, as parameter names."""
    return s.hole_fields


FACING_PARTS = ("board", "board_parts", "antenna", "sen66", "tongue")     # shape_layout.part_boxes: the rigid parts


def _joined(s: Script) -> list[tuple[float, ...]]:
    """Every box (numbers) a solid.box joins to the hood or the base, and the boxes the holding features register
    (`s.held`: their sketched solids' extents)."""
    out = list(getattr(s, "held", []))
    for c in s.commands:
        q = c["params"]
        if c["command"] == "solid.box" and q.get("operation") == "join" and q.get("targets") in (["shell"], ["base"]):
            x, y, z = (s.v(e) for e in q["corner"])
            out.append((x, y, z, x + s.v(q["length"]), y + s.v(q["width"]), z + s.v(q["height"])))
    return out


def facing_boxes(s: Script, face: str) -> list[tuple[float, ...]]:
    """What stands inside the wall `face` within clr_holes of its inner face (numbers): the rigid parts and the
    model's own boxes (posts, grooves, ribs), not those within the wall itself."""
    v = s.v
    w, c = v("wall"), v("wall + clr_holes") - 1e-9
    W, D = v("case_w"), v("case_d")
    near = {"left": lambda b: b[0] < c and b[3] > w, "right": lambda b: b[3] > W - c and b[0] < W - w,
            "rear": lambda b: b[4] > D - c and b[1] < D - w, "front": lambda b: b[1] < c and b[4] > w}[face]
    boxes = [SL.part_boxes(LAYOUT)[n] for n in FACING_PARTS] + _joined(s)
    return [b for b in boxes if near(b)]


def _uz(face: str, b: tuple[float, ...]) -> tuple[float, float, float, float]:
    """A box's projection on a face: (u0, u1, z0, z1)."""
    return (b[1], b[4], b[2], b[5]) if face in ("left", "right") else (b[0], b[3], b[2], b[5])


def blind_holes(s: Script, face: str, hs: list[tuple[float, float]]) -> list[int]:
    """The holes (indexes) on `face` whose circle meets the projection of a facing box: cut blind."""
    r = s.v("hole_d") / 2
    near = [_uz(face, b) for b in facing_boxes(s, face)]
    return [i for i, (u, z) in enumerate(hs)
            if any(math.hypot(max(b[0] - u, 0.0, u - b[1]), max(b[2] - z, 0.0, z - b[3])) < r for b in near)]


def _band_holes(s: Script) -> None:
    """The layout's band holes, hole for hole (`hood_base.band_holes`, through each wall's local thickness): the rear
    piece through the base's back wall, the sides through the hood. The holes a part or a holding feature faces within
    clr_holes are cut blind (a blind_skin skin on the inner face; each skin a hole_d bridge in the hood's print): the
    counts `in_holes` and `out_holes` are the open holes'."""
    count = {"intake": 0, "outlet": 0}
    for kind, pieces in SLA1.band_centres(LAYOUT).items():
        for face, hs in pieces:
            target = "base" if face == "rear" else "shell"
            tag = f"{kind.capitalize()} {face}"
            blind = blind_holes(s, face, hs)
            count[kind] += HB.band_holes(s, tag, face, hs, target, at={"rear": "case_d", "right": "case_w"}.get(face),
                                         origin=(f"{kind}_{face}_u0", f"{kind}_{face}_z0"), blind=blind)
            PRINT_BRIDGES.update({f"{tag} hole {i + 1}": "hole_d" for i in blind})
    s.param("in_holes", count["intake"], "derived: the intake's open holes (shape_layout_a1.band_centres less the blind ones)", unit="")
    s.param("out_holes", count["outlet"], "derived: the outlet's open holes (shape_layout_a1.band_centres less the blind ones)", unit="")


# --- build ----------------------------------------------------------------------------------------

def _box(s: Script, name: str, x0, y0, z0, x1, y1, z1, target: str, op: str = "join") -> None:
    """A box between two corners (expressions), joined (or `op`) to `target`."""
    s.box(name, [x0, y0, z0], [f"({x1}) - ({x0})", f"({y1}) - ({y0})", f"({z1}) - ({z0})"], operation=op, targets=[target])


# the front round cut's arc: 6 chords over 90 deg, its points on front_round_r (cos and sin as numbers: SolidCraft's
# trigonometry takes degrees, the generator's evaluator radians)
_ARC = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(270, 179, -15)]


def _front_rounds(s: Script) -> None:
    """The base's front corners cut back inside the hood's inner plan round less clr_snap, as the base's core is: the
    FL and FR guides' columns and the tongue's front groove stand in the corners, and the hood's inside is round there
    (radius r_plan - wall about each front round's axis). The cut is the corner outside 6 chords whose ends lie on
    front_round_r (the chords stay 0.02 off the core's round, so the cut never meets it), from front_round_z0 (over
    the foot, under the guides' feet in the floor) to over the guides' tops."""
    for side, cx, sg in (("left", "r_plan", 1), ("right", "W - r_plan", -1)):
        edge = "-cut_over" if sg == 1 else "W + cut_over"
        arc = [(f"({cx}) + ({sg}) * front_round_r * ({c:.9f})", f"r_plan + front_round_r * ({sn:.9f})") for c, sn in _ARC]
        pts = [(edge, "-cut_over"), (cx, "-cut_over"), *arc, (edge, "r_plan")]
        with s.sketch(f"Base front round {side} outline", "XY", offset="front_round_z0") as sk:
            sk.polyline(pts)
        s.extrude(f"Base front round {side}", f"Base front round {side} outline", "bp_top + 1 - front_round_z0",
                  operation="cut", targets=["base"])


def _lock_rooms(s: Script) -> None:
    """A pocket behind the right locking tab in the hood's back frame (the left snap has no tab). A's frame returns run
    in to the panel's edge (about 5 mm), so their 45 deg slope (hood_base._frame) reaches the side wall at y D -
    frame_t - (panel x0 - groove_play - wall), over the tab's free end and its flex room. The pocket clears the flex
    room and clr_snap over the tab's end out past the catch, from under the hood's bottom to clr_snap over the tab.
    Its roof (an underside in the hood's face-down print) runs straight from clr_snap over the tab's end at the wall up
    to the frame's lip at its opening edge (D - frame_t), about 37 deg from flat, and the pocket goes on past that edge into the
    opening. A roof at the frame's own 45 deg stopped short of the slope and left each layer of the frame's front over
    the pocket a strip held at one end (Bambu Studio: "floating cantilever")."""
    xf0, xf1, _, _ = HB._frame_extent()
    lip = "case_d - frame_t"
    for side in ("right",):
        g = HB._lock(side, "lock_at", "lock_z")
        pos = lambda o: HB._pos(g, o)                                   # noqa: E731
        yf = g["y_f"]
        edge = xf0 if side == "left" else f"case_w - ({xf1})"          # the lip's opening edge, in from the outside
        far = f"({edge}) + 1"
        pts = [(pos("wall"), f"({yf}) - 2"), (pos(g["o_to"]), f"({yf}) - 2"), (pos(g["o_to"]), yf), (pos(far), yf),
               (pos(far), lip), (pos(edge), lip), (pos("wall"), f"({yf}) + clr_snap")]
        # from under the hood's bottom: on the way on the frame under the tab passes the tab's room too
        with s.sketch(f"Lock room {side} outline", "XY", offset="-cut_over") as sk:
            sk.polyline(pts)
        s.extrude(f"Lock room {side}", f"Lock room {side} outline", f"({g['z_t']}) + snap_len + clr_snap + cut_over",
                  operation="cut", targets=["shell"])


def left_beam(s: Script | None = None) -> dict:
    """The left snap's expressions (`hood_base._lock`'s on the left at lock_at_l): y_r the beam's root, y_c..y_f the
    catch, y_e the beam's end; x_out the beam's outer face (clr_snap in from the wall), x_in its inner face (wall
    thick), x_room its flex room's inner edge (lock_gap in), x_slit the outer slit's outer edge (lock_slit out);
    z_t..z the catch, hc its depth, clen its length."""
    g = HB._lock("left", "lock_at_l", "lock_z")
    b = {k: g[k] for k in ("y_r", "y_c", "y_f", "z_t", "z", "hc", "clen")}
    b.update(x_out="wall + clr_snap", x_slit="wall + clr_snap - lock_slit", x_in="2 * wall + clr_snap",
             x_room="2 * wall + clr_snap + lock_gap", y_e=f"({g['y_f']}) + clr_snap + lock_end", z_top="wall + rim_h")
    return b


def _left_snap(s: Script) -> None:
    """The left locking snap, reversed (J2's and J4's plugs, plugged in from the left before the hood goes on, stand
    where B's tab would come down). The hood: B's catch (square top, 45 deg lead-in below, its -y end tapered) on its
    wall's inside, and a 45 deg lead-in on the wall's bottom inside edge over the beam. The base: its rim and floor
    over the snap cut free as a beam along y (a U slot through the floor: lock_slit outside it through the foot,
    lock_slit past its end, lock_gap inside it, its flex room), rooted at y_r, standing on the bed, wall thick, so it
    flexes in x in the floor-down base's layers; B's pocket in its outer face (its lip a bridge, PRINT_BRIDGES); the
    release a 45 deg face on its outer bottom edge under the pocket (hc run, release_w long from y_c + hc, where
    hood_base.release_specs pushes), reached through the outer slit. Numbers: left_snap_specs."""
    b = left_beam(s)
    yr, yc, yf, ye, zt, zc, hc = (b[k] for k in ("y_r", "y_c", "y_f", "y_e", "z_t", "z", "hc"))
    xs, xo, xi, xr = (b[k] for k in ("x_slit", "x_out", "x_in", "x_room"))
    # the hood: the catch, as hood_base.lock_snap's on its tab, here on the wall
    with s.sketch("Lock catch left outline", SS._XZ, offset=f"-({yc})") as sk:
        sk.polyline([("wall - 0.3", zt), ("wall - 0.3", zc), (f"wall + {hc}", zc), (f"wall + {hc}", f"({zt}) + {hc}"), ("wall", zt)])
    s.extrude("Lock catch left", "Lock catch left outline", b["clen"], operation="join", targets=["shell"], direction="negative")
    with s.sketch("Lock catch left taper outline", "XY", offset=f"({zt}) - 0.1") as sk:
        sk.polyline([("wall", f"({yc}) - 0.1"), ("wall", yc), (f"wall + {hc} + 0.1", f"({yc}) + {hc} + 0.1"),
                     (f"wall + {hc} + 0.1", f"({yc}) - 0.1")])
    s.extrude("Lock catch left taper", "Lock catch left taper outline", "lock_h + 0.2", operation="cut", targets=["shell"])
    with s.sketch("Lock lead-in left outline", SS._XZ, offset=f"-({yr})") as sk:
        sk.polyline([("wall + 0.1", "reveal - 0.1"), ("wall + 0.1", "reveal + lock_lead + 0.1"), ("wall - lock_lead - 0.1", "reveal - 0.1")])
    s.extrude("Lock lead-in left", "Lock lead-in left outline", f"({ye}) - ({yr})", operation="cut", targets=["shell"],
              direction="negative")
    # the base: the beam cut free, its pocket, its release face
    with s.sketch("Lock beam left outline", "XY", offset="-cut_over") as sk:
        sk.polyline([(xs, yr), (xo, yr), (xo, ye), (xi, ye), (xi, yr), (xr, yr), (xr, f"({ye}) + lock_slit"),
                     (xs, f"({ye}) + lock_slit")])
    s.extrude("Lock beam left", "Lock beam left outline", "wall + rim_h + 1 + cut_over", operation="cut", targets=["base"])
    s.box("Lock pocket left", [f"({xo}) - 0.1", f"({yc}) - clr_snap", f"({zt}) - clr_snap"],
          ["lock_d + clr_snap + 0.1", f"({yf}) - ({yc}) + 2 * clr_snap", f"({zc}) - ({zt}) + 2 * clr_snap"],
          operation="cut", targets=["base"])
    with s.sketch("Lock release left outline", SS._XZ, offset=f"-(({yc}) + {hc})") as sk:
        # the 45 deg face x + z = xo + hc, overcut clr_snap below the floor and past each end (inside the slit)
        sk.polyline([(f"({xo}) - clr_snap", "-clr_snap"), (f"({xo}) + {hc} + clr_snap", "-clr_snap"),
                     (f"({xo}) - clr_snap", f"{hc} + clr_snap")])
    s.extrude("Lock release left", "Lock release left outline", "release_w", operation="cut", targets=["base"],
              direction="negative")


def left_snap_specs(v) -> dict:
    """The left snap's numbers (`v` evaluates parameter expressions): a PETG cantilever (the beam) b = the rim's height
    (z), wall thick (x), snap_arm from its root to the catch; strain = 1.5 t lock_d / L^2; hold = TAU_PETG over the
    catch's root (clen x lock_h) or the beam's lip over the pocket (snap_len x its height), the smaller; push (this
    side alone, over the catch's 45 deg lead-in) = k lock_d (1 + mu) / (1 - mu), k = 3 E I / L^3, I = b t^3 / 12; the
    release `hood_base.release_specs`' (the same arm, thickness, catch and slot: the blade pushes the beam's 45 deg
    face, hc run, where B's pushes the catch's)."""
    b, L, t, d = v("wall + rim_h"), v("snap_arm"), v("wall"), v("lock_d")
    k = 3.0 * snapfit.E_PETG * (b * t ** 3 / 12.0) / L ** 3
    mu = math.tan(math.radians(snapfit.FRICTION_DEG))
    lip = v("wall + rim_h - lock_z - clr_snap")
    out = {"arm": L, "b": b, "strain": 1.5 * t * d / L ** 2, "k_n_per_mm": k,
           "hold_n": HB.TAU_PETG * min(v("snap_len - 2 * clr_snap") * v("lock_h"), v("snap_len") * lip),
           "push_n": k * d * (1.0 + mu) / (1.0 - mu)}
    out.update(HB.release_specs(v))
    return out


def _face(s: Script) -> None:
    """The light frame behind the face (the windows' surround and the divider between them, grown from the front
    wall), the windows, the button, the labels and the light sensor's window."""
    _box(s, "Light frame", "win_co2_x0 - frame_m", "wall - 0.3", "win_z0 - frame_m", "win_pm_x0 + win_len + frame_m", "win_y_back",
         "win_z0 + win_h + frame_m", "shell")
    SS.clear_window(s, "co2", "win_co2_x0", "win_z0", "win_len", "win_h", "win_y_back", vertical=False)
    SS.clear_window(s, "pm", "win_pm_x0", "win_z0", "win_len", "win_h", "win_y_back", vertical=False)
    SS.face_flexure(s, "sw_x", "sw_z", "y_pad", bx0="flex_bx0", bx1="flex_bx1", ring_x="flex_ring_x")
    HB.inlay_labels(s, [("CO2", "lab_co2_x", "lab_z"), ("PM2.5", "lab_pm_x", "lab_z")])
    s.cylinder("VEML window", ["veml_x", "-wall / 2", "veml_z"], "veml_d", "wall + 1", axis="Y", operation="cut", targets=["shell"])


# --- holding the board -----------------------------------------------------------------------------------

def _tooth(s: Script, name: str, x_face: str, sg: int, yc: str, zc: str, pr: str, rise: str, band: str | None = None) -> None:
    """A crush tooth on a face x = x_face, pointing sg (+1: +x): a 90 deg tooth sketched in XY (the base's layers) and
    extruded along z, its tip pr off the face from zc (over `band` more, if any), its underside 45 deg and its top an
    entry ramp of rise `rise`; joined to the base. Its extent goes to s.hold[name] and s.held."""
    v = s.v
    top_c = zc if band is None else f"{zc} + {band}"
    z_lo, z_hi = f"{zc} - {pr} - 0.1", f"{top_c} + {pr} / {rise} + 0.1"
    xb, xt = f"({x_face}) - ({sg}) * 0.1", f"({x_face}) + ({sg}) * {pr}"
    tag = name.replace(" ", "_").lower()
    with s.sketch(f"{name} outline", "XY", offset=z_lo) as sk:
        sk.polyline([(xb, f"({yc}) - {pr} - 0.1"), (xt, yc), (xb, f"({yc}) + {pr} + 0.1")])
    s.extrude(name, f"{name} outline", f"({z_hi}) - ({z_lo})", body=tag)
    # its profile along z: a V notch (with a flat `band` at its apex) in a rectangle (x, z), the tooth kept inside
    xa, xf = f"({x_face}) - ({sg}) * 0.2", f"({x_face}) + ({sg}) * ({pr} + 0.2)"
    top, bot = f"{top_c} + ({pr} + 0.2) / {rise} + 0.5", f"{zc} - {pr} - 0.7"
    apex = [(xt, zc)] if band is None else [(xt, zc), (xt, top_c)]
    with s.sketch(f"{name} profile", SS._XZ, offset=f"-(({yc}) - {pr} - 0.2)") as sk:
        sk.polyline([(xa, top), (xf, top), (xf, bot), (xa, bot), (xa, f"{zc} - {pr} - 0.2"), *apex,
                     (xa, f"{top_c} + ({pr} + 0.2) / {rise}")])
    s.extrude(f"{name} shape", f"{name} profile", f"2 * ({pr} + 0.2)", operation="cut", targets=[tag], direction="negative")
    s.combine(f"{name} join", "base", [tag], "join")
    p = v(pr)
    x, y = v(x_face), v(yc)
    xs = sorted((x - sg * 0.1, x + sg * p))
    s.hold[name] = (xs[0], y - p - 0.1, v(zc) - p, xs[1], y + p + 0.1, v(top_c) + p / v(rise))
    s.held.append(s.hold[name])


def _bump(s: Script, c: str, x_face: str, sg: int, yc: str) -> None:
    """The crush bump on corner c's side wall (board_hold_specs): its tip clr_align + bp_rib_i off the face at
    bp_rib_z, its entry ramp's rise bp_rib_rise."""
    _tooth(s, f"Board bump {c}", x_face, sg, yc, "bp_rib_z", "(clr_align + bp_rib_i)", "bp_rib_rise")


def _post(s: Script, name: str, x0, y0, z0, x1, y1, z1) -> None:
    _box(s, name, x0, y0, z0, x1, y1, z1, "base")
    v = s.v
    s.hold[name] = (v(x0), v(y0), v(z0), v(x1), v(y1), v(z1))


def _front_ledge(s: Script, c: str, x_face: str, x_tip: str, y0: str, y1: str) -> None:
    """A front guide's ledge: from its column's face x_face (0.1 into it) out under the board to x_tip, its top at
    bp_ledge_z and its underside 45 deg (the base prints floor down), along y0..y1."""
    v = s.v
    sg = 1 if v(x_tip) > v(x_face) else -1
    xin = f"({x_face}) - ({sg}) * 0.1"
    drop = f"abs(({x_tip}) - ({xin}))"
    with s.sketch(f"Board ledge {c} section", SS._XZ, offset=f"-({y0})") as sk:
        sk.polyline([(xin, f"bp_ledge_z - {drop}"), (x_tip, "bp_ledge_z"), (xin, "bp_ledge_z")])
    s.extrude(f"Board ledge {c}", f"Board ledge {c} section", f"({y1}) - ({y0})", operation="join", targets=["base"], direction="negative")
    xs = sorted((v(xin), v(x_tip)))
    s.hold[f"Board ledge {c}"] = (xs[0], v(y0), v(f"bp_ledge_z - {drop}"), xs[1], v(y1), v("bp_ledge_z"))
    s.held.append(s.hold[f"Board ledge {c}"])


def _board_holding(s: Script) -> None:
    """The base's four corner guides (spec 'Holding the board'). FL: a block clr_holes off the left wall in front of
    the tongue's way down (the VEML7700's light passes right of it), its ledge out under the corner at 45 deg; FR: a
    block outside the right edge, its ledge in under the corner. RL, RR: a block under the corner from the floor to the
    ledge, as far out as the locking tabs' and catches' way down and the release slots allow, the side wall (from the
    floor where the catch is not) clr_align off the edge, and the rear wall clr_align behind the rear edge (RR's under
    the module's overhang, clr_align under it). Each side wall carries a crush bump; the side walls' and RL's rear
    wall's top inner edges have bp_lead lead-ins. The hood's clamps: FL a fin from the front wall over the board's bare
    left strip, RL a fin from the roof over the bare rear-left corner, its -y face 45 deg."""
    v = s.v
    f0, xl, xr = "wall - 0.3", "board_x0 - clr_align", "board_x1 + clr_align"
    # FL
    _post(s, "Board post FL side", "bp_front_x0", "bp_front_y0", f0, xl, "bp_fl_y1", "bp_top")
    _front_ledge(s, "FL", xl, "board_x0 + bp_ledge", "bp_front_y0", "bp_fl_y1")
    # FR
    _post(s, "Board post FR side", xr, "bp_front_y0", f0, "bp_fr_x1", "bp_fr_y1", "bp_top")
    _front_ledge(s, "FR", xr, "board_x1 - bp_ledge", "bp_front_y0", "bp_fr_y1")
    # RL, RR
    for c, sg in (("RL", 1), ("RR", -1)):
        if sg == 1:
            snap, arm, sen, edge = "bp_snap_o", "bp_arm_o", "sen_x0 - clr_align", xl
            xa0, xa1, xw0, xw1, xs0, xs1 = snap, sen, arm, sen, arm, edge
        else:
            snap, arm, sen, edge = "case_w - bp_snap_o", "case_w - bp_arm_o", "sen_x1 + clr_align", xr
            xa0, xa1, xw0, xw1, xs0, xs1 = sen, snap, sen, arm, edge, arm
        _post(s, f"Board post {c}", xa0, "bp_rear_y0", f0, xa1, "bp_rear_y1", "bp_ledge_z")
        _post(s, f"Board post {c} web", xw0, "bp_rear_y0", f0, xw1, "bp_side_y1", "bp_ledge_z")
        _post(s, f"Board post {c} side", xs0, "bp_rear_y0", "bp_ledge_z", xs1, "bp_side_y1", "bp_top")
        _post(s, f"Board post {c} rear", xa0, "board_y1 + clr_align", "bp_ledge_z", xa1, "bp_rear_y1",
              "bp_top" if sg == 1 else "board_z1 - clr_align")
    # the lead-ins on the side walls' top inner edges and on RL's rear wall
    for c, x, y0, y1 in (("FL", xl, "bp_front_y0", "bp_fl_y1"), ("FR", xr, "bp_front_y0", "bp_fr_y1"),
                         ("RL", xl, "bp_rear_y0", "bp_side_y1"), ("RR", xr, "bp_rear_y0", "bp_side_y1")):
        s.chamfer(f"Board post {c} lead", [[v(x), v(f"({y0} + {y1}) / 2"), v("bp_top")]], "bp_lead", body="base")
    s.chamfer("Board post RL rear lead", [[v("(bp_snap_o + sen_x0 - clr_align) / 2"), v("board_y1 + clr_align"), v("bp_top")]],
              "bp_lead", body="base")
    # the crush bumps
    _bump(s, "FL", xl, 1, "bp_rib_y_fl")
    _bump(s, "FR", xr, -1, "bp_rib_y_fr")
    _bump(s, "RL", xl, 1, "bp_rib_y_r")
    _bump(s, "RR", xr, -1, "bp_rib_y_r")
    # the hood's clamps
    roof = "H - wall + 0.3"
    _box(s, "Board clamp FL", "board_x0", "wall - 0.3", "bc_z0", "bc_fl_x1", "bc_fl_y1", roof, "shell")
    s.hold["Board clamp FL"] = (v("board_x0"), v("wall - 0.3"), v("bc_z0"), v("bc_fl_x1"), v("bc_fl_y1"), v(roof))
    with s.sketch("Board clamp RL section", "YZ", offset="bc_rl_x0") as sk:
        sk.polyline([("bc_rl_tip", "bc_z0"), ("bc_rl_y1", "bc_z0"), ("bc_rl_y1", roof), (f"bc_rl_tip - ({roof} - bc_z0)", roof)])
    s.extrude("Board clamp RL", "Board clamp RL section", "bc_rl_x1 - bc_rl_x0", operation="join", targets=["shell"])
    s.hold["Board clamp RL"] = (v("bc_rl_x0"), v(f"bc_rl_tip - ({roof} - bc_z0)"), v("bc_z0"), v("bc_rl_x1"), v("bc_rl_y1"), v(roof))


def _sen66_cradle(s: Script) -> None:
    """The SEN66's cradle on the floor (spec 'Holding the SEN66'): crib_h ribs at the connector face's two ends
    (clr_align before a 21.8 module, outside the GH plug's room), on the right end near the front and on the left end
    behind the tongue's rear groove (the RL and RR guides stop both ends at the back); low crib_rh ribs behind the port
    face, under the square inlet, between the round inlet and the outlet, and under the outlet's right end."""
    f0, top, low = "wall - 0.3", "sen_z0 + crib_h", "sen_z0 + crib_rh"
    fy0 = "crib_fy1 - crib_t"
    _post(s, "Cradle conn left", "sen_x0", fy0, f0, "sen_x0 + crib_w", "crib_fy1", top)
    _post(s, "Cradle conn right", "sen_x1 - crib_w", fy0, f0, "sen_x1", "crib_fy1", top)
    _post(s, "Cradle end right", "sen_x1 + clr_align", "sen_y1 - sen_d + sen_d_tol", f0, "sen_x1 + clr_align + crib_t",
          "sen_y1 - sen_d + sen_d_tol + crib_w", top)
    _post(s, "Cradle end left", "sen_x0 - clr_align - crib_t", "tongue_y1 + clr_align + tg_wall", f0, "sen_x0 - clr_align",
          "tongue_y1 + clr_align + tg_wall + crib_w", top)
    ry1 = "crib_ry0 + crib_t"
    _post(s, "Cradle port inlet", "crib_sq_x - crib_w / 2", "crib_ry0", f0, "crib_sq_x + crib_w / 2", ry1, low)
    _post(s, "Cradle port mid", "crib_mid_x - crib_w / 2", "crib_ry0", f0, "crib_mid_x + crib_w / 2", ry1, low)
    _post(s, "Cradle port right", "sen_x1 - crib_w", "crib_ry0", f0, "sen_x1", ry1, low)


def _lead(s: Script, name: str, along: str, edge: str, sg: int, z_top: str, a0: str, a1: str) -> None:
    """A 45 deg lead-in, tg_lead deep, on the top edge at (edge, z_top) of base material lying on the sg side of
    `edge` (an x if the edge runs along y, a y if it runs along x): a wedge sketched across the edge and cut along it
    from a0 to a1."""
    d = "tg_lead"
    u = lambda k: f"({edge}) + ({sg}) * ({k})"      # noqa: E731
    pts = [(u("-0.1"), f"{z_top} - {d} - 0.1"), (u(f"{d} + 0.1"), f"{z_top} + 0.1"), (u("-0.1"), f"{z_top} + 0.1")]
    if along == "y":
        with s.sketch(f"{name} outline", SS._XZ, offset=f"-({a0})") as sk:
            sk.polyline(pts)
        s.extrude(name, f"{name} outline", f"({a1}) - ({a0})", operation="cut", targets=["base"], direction="negative")
    else:
        with s.sketch(f"{name} outline", "YZ", offset=a0) as sk:
            sk.polyline(pts)
        s.extrude(name, f"{name} outline", f"({a1}) - ({a0})", operation="cut", targets=["base"])


def _tongue_holding(s: Script) -> None:
    """The tongue's two rigid grooves on the base (spec 'Holding the tongue'): round its front and rear edges from
    the floor (its stop), tongue_t + 2 clr_align wide: a bare-face cheek tg_grip along it, a parts-face cheek on the
    bare strip tg_bare deep; the front one's end the FL guide's back face, the rear one's a wall clr_align behind its
    rear edge. The front groove ends under the VEML7700's courtyard and veml_d under the light window, the rear one
    under the Qwiic connector. A crush rib on each bare-face cheek presses the tongue on its parts-face cheek (+x)."""
    v = s.v
    f0, xl0, xl1 = "wall - 0.3", "bp_front_x0", "tongue_x0 - clr_align"
    xr0, xr1 = "tongue_x1 + clr_align", "tongue_x1 + clr_align + tg_wall"
    for g, ya, yb, z1, ra, rb in (
            ("front", "bp_fl_y1", "tongue_y0 + tg_grip", "tg_front_z1", "bp_fl_y1", "tongue_y0 + tg_bare - clr_align"),
            ("rear", "tongue_y1 - tg_grip", "tongue_y1 + clr_align", "tg_rear_z1", "tongue_y1 - tg_bare + clr_align", "tongue_y1 + clr_align")):
        _post(s, f"Tongue groove {g} left", xl0, ya, f0, xl1, yb, z1)
        _post(s, f"Tongue groove {g} right", xr0, ra, f0, xr1, rb, z1)
    _post(s, "Tongue groove rear end", xl0, "tongue_y1 + clr_align", f0, xr1, "tongue_y1 + clr_align + tg_wall", "tg_rear_z1")
    # the lead-ins: a 45 deg wedge, tg_lead deep, along each top inner edge over that edge's own length (SMLib's
    # chamfer fails where the edges meet at the cheeks' ends, against the FL guide and the rear wall)
    for g, ya, yb, z1, ra, rb in (
            ("front", "bp_fl_y1", "tongue_y0 + tg_grip", "tg_front_z1", "bp_fl_y1", "tongue_y0 + tg_bare - clr_align"),
            ("rear", "tongue_y1 - tg_grip", "tongue_y1 + clr_align", "tg_rear_z1", "tongue_y1 - tg_bare + clr_align", "tongue_y1 + clr_align")):
        _lead(s, f"Tongue groove {g} left lead", "y", xl1, -1, z1, ya, yb)
        _lead(s, f"Tongue groove {g} right lead", "y", xr0, 1, z1, ra, rb)
    _lead(s, "Tongue groove rear end lead", "x", "tongue_y1 + clr_align", 1, "tg_rear_z1", xl1, xr0)
    # the tongue's way through the base's rim: the rim's pocket round (radius r_plan - 2 wall - clr_snap) at the front
    # left corner crosses the tongue's front foot; cut between the cheeks, from the floor to over the rim
    _box(s, "Tongue way", xl1, "tongue_y0 - clr_align", "wall", xr0, "tongue_y1 + clr_align", "wall + rim_h + 0.5", "base", "cut")
    pr = "(2 * clr_align + tg_rib_i)"
    _tooth(s, "Tongue rib front", xl1, 1, "tg_rib_yf", "tg_rib_z", pr, "tg_rib_rise", band="tg_rib_l")
    _tooth(s, "Tongue rib rear", xl1, 1, "tg_rib_yr", "tg_rib_z", pr, "tg_rib_rise", band="tg_rib_l")


def _well(s: Script) -> None:
    """The plug's well and the seam's step (spec 'USB-C and the cable'), after every join it cuts through. On the
    base: the top tongue cut away over the notch's width (the posts take its place); a well block from the floor round
    the drop, from the drop's front (PORT_GAP behind the SEN66's ports, the head's front part hangs free behind the
    board) to the back wall, up to the panel's top; the step's posts, wall wide beside the head over the back wall's
    thickness, from the floor to the head's top; the head's cut (from J1's mouth) and the drop's (opening the block's
    front) through to the back face; no ceiling. On the hood: the notch, step_box grown by groove_play across and over,
    through the frame and its 45 deg slope over the head: its roof the head's ceiling (a vertical face in the hood's
    print). Then the cable's channel down the back face from the drop's bottom, the notch through the foot, the lips."""
    f0, gp = "wall - 0.3", "groove_play"
    _box(s, "Seam tongue cut", f"step_x0 - {gp}", "case_d - groove_lip - groove_w - 1", "step_z0", f"step_x1 + {gp}",
         "case_d + cut_over", "step_z0 + groove_d + 3 * groove_play + 1", "base", op="cut")
    _box(s, "Plug well block", "step_x0", "drop_y0", f0, "step_x1", "case_d - wall + 0.3", "step_z0", "base")
    _box(s, "Step post left", "step_x0", "case_d - wall", f0, "head_x0", "case_d", "head_z1", "base")
    _box(s, "Step post right", "head_x1", "case_d - wall", f0, "step_x1", "case_d", "head_z1", "base")
    _box(s, "Plug head", "head_x0", "board_y1", "head_z0", "head_x1", "case_d + cut_over", "head_z1", "base", op="cut")
    _box(s, "Plug drop", "head_x0", "drop_y0 - cut_over", "drop_z0", "head_x1", "case_d + cut_over", "usb_z + 0.1", "base", op="cut")
    _box(s, "Frame step notch", f"step_x0 - {gp}", "case_d - frame_t - 2", f"step_z0 - 1", f"step_x1 + {gp}",
         "case_d + cut_over", f"head_z1 + {gp}", "shell", op="cut")
    _box(s, "Cable channel", "cab_x0", "cab_y0", "cab_w", "cab_x1", "case_d + cut_over", "drop_z0 + 0.1", "base", op="cut")
    _box(s, "Cable notch", "cab_x0", "cab_y0", "-cut_over", "cab_x1", "case_d + cut_over", "cab_w + 0.01", "base", op="cut")
    lip = "(cab_w - cable_mouth) / 2"
    _box(s, "Cable lip left", "cab_x0", "case_d - cable_lip_t", 0, f"cab_x0 + {lip}", "case_d", "drop_z0", "base")
    _box(s, "Cable lip right", f"cab_x1 - {lip}", "case_d - cable_lip_t", 0, "cab_x1", "case_d", "drop_z0", "base")


def tongue_parts(s: Script) -> dict:
    """The tongue's parts as world boxes (numbers): each courtyard (_tongue_courtyards) on the parts face (+x),
    max_part_height deep (interface.yaml), the tongue's X up from its bottom and its Y back from its front edge."""
    v = s.v
    x1, y0, z0 = v("tongue_x1"), v("tongue_y0"), v("tongue_z0")
    h = B.TONGUE["max_part_height"]
    return {r: (x1, y0 + Y0, z0 + X0, x1 + h, y0 + Y1, z0 + X1) for r, (X0, Y0, X1, Y1) in _tongue_courtyards().items()}


def tongue_hold_specs_a(v) -> dict:
    """The tongue's hold in its grooves, by airq_mini_b's rib model (tongue_hold_specs): each rib's crushed land at
    the yield, N = sigma (2 i L + i^2 / r + i^2) (its band L, its entry ramp of rise r, its 45 deg underside), the
    tongue pressed on its parts-face cheek: the hold 2 mu sum(N) (the rib and the cheek), `hold_min_n` aged at the low
    yield; the press sum(N) (ramp + mu) at the high yield, at the tongue's nominal thickness, as B's. The ribs bite its
    back face, so its thickness tolerance (board_t_tol, a PCB as the board) moves the bite as much: i_min, i_max, the
    aged hold of the thinnest (`hold_thin_n`) and the press of the thickest (`push_thick_n`). No rib size holds both
    ends of +-0.16 in a rigid groove; the builder measures the tongue and sets tg_rib_i (README)."""
    import airq_mini_b as MB
    import snapfit
    mu = math.tan(math.radians(snapfit.FRICTION_DEG))
    i, L, r = v("tg_rib_i"), v("tg_rib_l"), v("tg_rib_rise")
    lo, nom, hi = MB.RIB_SIGMA
    land = 2 * i * L + i * i / r + i * i
    a = math.atan(r)
    ramp = (math.sin(a) + mu * math.cos(a)) / (math.cos(a) - mu * math.sin(a))
    n = 2
    tol = v("board_t_tol")
    lnd = lambda b: 2 * b * L + b * b / r + b * b if b > 0 else 0.0     # noqa: E731
    return {"interference": i, "ribs": n, "n_rib": nom * land, "ramp_deg": math.degrees(a),
            "i_min": i - tol, "i_max": i + tol, "hold_thin_n": 2 * mu * n * lo * lnd(i - tol) * MB.RIB_RELAX,
            "push_thick_n": n * hi * lnd(i + tol) * (ramp + mu),
            "hold_n": 2 * mu * n * nom * land, "hold_min_n": 2 * mu * n * lo * land * MB.RIB_RELAX,
            "push_n": n * nom * land * (ramp + mu), "push_max_n": n * hi * land * (ramp + mu)}


def hold_boxes(s: Script) -> dict:
    """{name: (x0, y0, z0, x1, y1, z1)} numbers: every piece of the parts' holding as built (the board's guides,
    ledges, bumps and clamps, the SEN66's cradle, the tongue's grooves and ribs)."""
    return dict(s.hold)


def board_hold_boxes(s: Script) -> dict:
    """The board's hold's pieces (the guides' blocks, ledges and bumps on the base, the clamps on the hood)."""
    return {n: b for n, b in s.hold.items() if n.startswith("Board ")}


def bump_zone(v, i: float) -> tuple[float, float]:
    """(z0, z1): where a crush bump with bite i crushes the board's edge: from its 45 deg underside's i below its peak
    to its entry ramp's i / bp_rib_rise above."""
    return v("bp_rib_z") - i, v("bp_rib_z") + i / v("bp_rib_rise")


def board_hold_specs(v) -> dict:
    """The board's hold in its guides, PETG, by airq_mini_b's rib model (tongue_hold_specs: the crushed land at the
    yield RIB_SIGMA, the aged share RIB_RELAX). Each bump is a 90 deg tooth whose bite tapers from i at its peak to 0
    at its underside (45 deg) and up its entry ramp (rise r), so its crushed land is a pyramid's: N = sigma (i^2 / r
    + i^2). The board's width +-bp_out_tol takes +-bp_out_tol / 2 at each of two opposite bumps: i from i_min to
    i_max. The bumps press the board's edges against each other: the hold against a pull straight up is the
    friction at all four, mu sum(N); `hold_n` fresh at the nominal bite and yield, `hold_min_n` aged at i_min and the
    low yield. The press at its peak, the edge up the entry ramps with all of N on: sum(N) (ramp + mu), ramp = (sin a
    + mu cos a) / (cos a - mu sin a), a = atan(r); `push_n` nominal, `push_max_n` at i_max and the high yield."""
    import airq_mini_b as MB
    import snapfit
    mu = math.tan(math.radians(snapfit.FRICTION_DEG))
    i, tol, r = v("bp_rib_i"), v("bp_out_tol") / 2, v("bp_rib_rise")
    lo, nom, hi = MB.RIB_SIGMA
    land = lambda b: b * b / r + b * b                 # noqa: E731
    a = math.atan(r)
    ramp = (math.sin(a) + mu * math.cos(a)) / (math.cos(a) - mu * math.sin(a))
    n = len(BOARD_POSTS)
    return {"interference": i, "i_min": i - tol, "i_max": i + tol, "n_rib": nom * land(i), "ribs": n,
            "ramp_deg": math.degrees(a), "sigma": MB.RIB_SIGMA, "relax": MB.RIB_RELAX,
            "hold_n": mu * n * nom * land(i), "hold_min_n": mu * n * lo * land(i - tol) * MB.RIB_RELAX,
            "push_n": n * nom * land(i) * (ramp + mu), "push_max_n": n * hi * land(i + tol) * (ramp + mu)}


def build() -> Script:
    s = Script(DESIGN)
    params(s)
    s.held, s.hold = [], {}
    HB.hood_and_lbase(s, "W", "D", "H", plate="fillet")
    _face(s)
    HB.lock_snap(s, "right", "lock_at", "lock_z")
    _left_snap(s)
    _lock_rooms(s)
    _board_holding(s)
    _sen66_cradle(s)
    _tongue_holding(s)
    _front_rounds(s)
    _band_holes(s)
    _well(s)
    return s


# --- the check's inputs (shape_study_check) ----------------------------------------------------------

def _rows(rot, t):
    return [[*rot[i], t[i]] for i in range(3)]


def placements(s: Script | None = None) -> list[dict]:
    """insert_design steps for the references, posed as the layout poses them (rigid, det +1), by the parameters."""
    lay = LAYOUT
    return [
        {"path": REF / "sen66.sc", "matrix": _rows(lay.sen_rot, ["sen_x0", "sen_y1", "sen_z0"])},
        {"path": REF / "airq-tongue.sc", "matrix": _rows(lay.tongue_rot, ["tongue_x0", "tongue_y0", "tongue_z0"])},
        {"path": REF / "airq-main.sc", "matrix": _rows(lay.board_rot, ["board_x0", "board_y1", "board_z0"])},
    ]


REFS = ("ref_sen66", "ref_tongue", "ref_main")
# each plug keep-out mates with a connector of one reference (it may meet that one)
PLUG_REFS = {"ko_plug_j2": "ref_main", "ko_plug_j4": "ref_main", "ko_usb_plug": "ref_main", "ko_usb_drop": "ref_main",
             "ko_plug_sen66": "ref_sen66", "ko_plug_tongue": "ref_tongue"}


def keepouts(s: Script) -> list[dict]:
    """The plugs' rooms (shape_layout.keepouts; J1's down-angle plug as its head and its drop,
    shape_layout_a1.head_box and drop_box, clr_remove in from their cuts) and the cables' runs (shape_layout's paths, a
    square of the cable's diameter round each segment, past its ends by the radius), plus the slack bay, as `ko_*`."""
    import shape_study_check as C
    ko = SL.keepouts(LAYOUT)
    out = [C.box(f"ko_{k}", *ko[k]) for k in ("plug_j2", "plug_j4", "plug_sen66", "plug_tongue")]
    c = SLA1.CLR_REMOVE
    for name, b in (("ko_usb_plug", SLA1.head_box(LAYOUT)), ("ko_usb_drop", SLA1.drop_box(LAYOUT))):
        out.append(C.box(name, b[0] + c, b[1] + 0.01, b[2] + c, b[3] - c, b[4] - c, b[5] - c))
    d = {"gh": SL._gh_d(), "qwiic": SL._qw_d()}
    for name, pts in LAYOUT.paths:
        r = d[name] / 2
        for i, (a, b) in enumerate(zip(pts, pts[1:]), 1):
            lo = [min(a[k], b[k]) - r for k in range(3)]
            hi = [max(a[k], b[k]) + r for k in range(3)]
            out.append(C.box(f"ko_{name}_{i}", *lo, *hi))
    out.append(C.box("ko_bay", "bay_x0", "bay_y0", "bay_z0", "bay_x1", "bay_y1", "bay_z1"))
    # the USB-C cable's run (B's): down the channel and through the notch in front of the lips, and between them the
    # mouth the lips leave
    lip = "(cab_w - cable_mouth) / 2"
    for i, b in enumerate(SLA1.cable_path(LAYOUT), 1):
        out.append(C.box(f"ko_cable_{i}", b[0], b[1], b[2], b[3], "case_d - cable_lip_t", b[5]))
        out.append(C.box(f"ko_cable_{i}_mouth", f"cab_x0 + {lip}", "case_d - cable_lip_t", b[2], f"cab_x1 - {lip}", "case_d", b[5]))
    return out


def snap_rides(s: Script) -> tuple[list[tuple[float, ...]], float]:
    """Where the locking catches ride over the base on the hood's way on (numbers): the left catch over the beam's lip
    (from the beam's outer face to the catch's inner face, along the catch), the right over its pad (as
    airq_mini_b's: from the catch's inner face to the pad's back, along the catch); both from the floor to the beam's
    top (the check reports one box round both sides: each of its corners must fall in a region); the most a raised
    hood may overlap the base there, per side lock_d over the catch's height and lead-in along snap_len."""
    v = s.v
    z0, z1 = v("wall - 0.3"), v("wall + rim_h") + 0.01
    b = left_beam(s)
    g = HB._lock("right", "lock_at", "lock_z")
    o0, o1 = v(g["o_ti"]) - 0.01, v(f"({g['o_pf']}) + wall")
    regions = [(v(b["x_out"]) - 0.01, v(b["y_c"]) - 0.01, z0, v(f"wall + {b['hc']}") + 0.01, v(b["y_f"]) + 0.01, z1),
               (v("case_w") - o1, v(g["y_c"]) - 0.01, z0, v("case_w") - o0, v(g["y_f"]) + 0.01, z1)]
    return regions, len(SIDES) * v("snap_len * lock_d * (lock_h + lock_d + clr_snap)")


def flex_probes(s: Script) -> list[dict]:
    """The locking springs' flex rooms as probe boxes, kept clear of every body: `flex_left` the beam's (lock_gap less
    clr_remove inside it, along it, from the bed to its top), `flex_right` the right tab's
    (`hood_base.lock_flex_room`)."""
    import shape_study_check as C
    b = left_beam(s)
    return [C.box("flex_left", b["x_in"], b["y_r"], 0.0, f"({b['x_room']}) - clr_remove", b["y_e"], b["z_top"]),
            C.box("flex_right", *HB.lock_flex_room(s, "right", "lock_at", "lock_z"))]


OPENINGS_IN = ("shell", "base")       # the openings are in the hood and in the base (the rear band, USB-C)


def opening_probes(s: Script) -> list[tuple[dict, str, str | None, str]]:
    """(probe, kind, expected open area expression or None, depth expression) per opening: a box over each band
    piece through `depth` of its wall (op_intake_<i>, op_outlet_<i>) and the light window (op_veml). Open area =
    (volume - overlap with the walls) / depth."""
    import shape_study_check as C
    out = []
    for kind, face, (u0, u1, z0, z1) in fields(s):
        i = sum(1 for _, k, _, _ in out if k == kind) + 1
        x0, y0, x1, y1 = {"front": (u0, 0, u1, "wall"), "rear": (u0, "case_d - wall", u1, "case_d"),
                          "left": (0, u0, "wall", u1), "right": ("case_w - wall", u0, "case_w", u1)}[face]
        out.append((C.box(f"op_{kind}_{i}", x0, y0, z0, x1, y1, z1), kind, None, "wall"))
    # the plug's way out through the back (spec 'USB-C and the cable'): the head's and the drop's section through the
    # base's back wall, up to the hood's notch's roof (groove_play over the head's top); 0.5 round it at the sides,
    # where the step's posts stand (open over their tops to the notch's roof: groove_play); from the 10 mm line (under
    # it the low slabs take the drop)
    out.append((C.box("op_usb", "head_x0 - 0.5", "case_d - wall", "open_min", "head_x1 + 0.5", "case_d", "head_z1 + groove_play + 0.5"),
                "usb", "(head_x1 - head_x0) * (head_z1 + groove_play - open_min) + 2 * 0.5 * groove_play", "wall"))
    out.append((C.box("op_veml", "veml_x - veml_d / 2 - 0.5", 0, "veml_z - veml_d / 2 - 0.5", "veml_x + veml_d / 2 + 0.5", "wall",
                      "veml_z + veml_d / 2 + 0.5"), "veml", "3.141592653589793 * veml_d * veml_d / 4", "wall"))
    return out


def low_probes(s: Script) -> list:
    """Nothing opens below the 10 mm rule: a slab over each wall's thickness, from over the skirt's foot to open_min,
    on the walls' flats (r_plan in from the corners). The back's (B's pattern) start over the back wall's foot bevel
    (2 reveal): the U seam's slab each side by name (`low_rear_seam_<l|r>`: the assembly joint, not a vent), the
    wall either side of the well, the plug's drop from its bottom to open_min (its room, all open: its section the
    expected area), and under it the cable's mouth between the lips (cable_mouth over the slab's height) with the wall
    either side of the channel."""
    import shape_study_check as C
    z0, z1 = "reveal + bed_chamfer", "open_min"
    r0, (px0, px1, _, _) = "2 * reveal", HB.panel_exprs()
    rear = "case_d - wall"
    cable = C.box("low_rear_cable", "cab_x0", "case_d - cable_lip_t + 0.05", r0, "cab_x1", "case_d - 0.05", "drop_z0")
    drop = C.box("low_rear_drop", "head_x0", rear, "drop_z0", "head_x1", "case_d", z1)
    return [C.box("low_front", "r_plan", 0, z0, "case_w - r_plan", "wall", z1),
            C.box("low_rear_seam_l", "r_plan", rear, r0, f"{px0} + 0.5", "case_d", z1),
            C.box("low_rear_l", f"{px0} + 0.5", rear, r0, "head_x0", "case_d", z1),
            C.box("low_rear_drop_l", "head_x0", rear, r0, "cab_x0", "case_d", "drop_z0"),
            (cable, f"cable_mouth * (drop_z0 - {r0})", "cable_lip_t - 0.1"),
            C.box("low_rear_drop_r", "cab_x1", rear, r0, "head_x1", "case_d", "drop_z0"),
            (drop, f"(head_x1 - head_x0) * ({z1} - drop_z0)", "wall"),
            C.box("low_rear_r", "head_x1", rear, r0, f"{px1} - 0.5", "case_d", z1),
            C.box("low_rear_seam_r", f"{px1} - 0.5", rear, r0, "case_w - r_plan", "case_d", z1),
            C.box("low_left", 0, "r_plan", z0, "wall", "case_d - r_plan", z1),
            C.box("low_right", "case_w - wall", "r_plan", z0, "case_w", "case_d - r_plan", z1)]


def board_column(s: Script) -> list[dict]:
    """The board's way in: its outline from where it rests to over the case."""
    import shape_study_check as C
    return [C.box("board_in", "board_x0", "board_y0", "board_z0", "board_x1", "board_y1", "case_h + 5")]



def board_bites(s: Script) -> tuple[list[tuple[float, ...]], float]:
    """Where the board (going in, or at rest) may meet the base by design (shape_study_check): its four crush bumps.
    The run reports one box for the board and the base, so one region round all four bumps' teeth, and the bound for
    them all: each tooth's part inside the board's outline at the nominal bite i, four times (`tooth_bite`)."""
    v = s.v
    boxes = [v_ for n, v_ in s.hold.items() if n.startswith("Board bump")]
    hull = (*(min(b[k] for b in boxes) for k in range(3)), *(max(b[k + 3] for b in boxes) for k in range(3)))
    return [hull], len(boxes) * tooth_bite(v("bp_rib_i"), v("bp_rib_rise"))


def tooth_bite(b: float, rise: float, band: float = 0.0) -> float:
    """The volume of a `_tooth` past a face it bites b into. Its XY flanks (90 deg) meet at the full tip while the z
    profile cuts the tip back by d, so the section past the face is b^2 - d^2 (not (b - d)^2): over the entry ramp
    (d = rise t, t up to b / rise) 2 b^3 / (3 rise), over the 45 deg underside 2 b^3 / 3, over a flat band b^2 each mm.
    (The first full check measured the board's four bumps at 0.020 mm3: this, not the b^3 / 3 first written.)"""
    return b * b * band + 2 * b ** 3 / 3 * (1 / rise + 1)


def rest_bites(s: Script) -> dict:
    """Where the base bites a part at rest by design (shape_study_check's rest_grip): the tongue's two crush ribs in
    its nominal place (the layout's: centred in its grooves, so each tooth reaches clr_align + tg_rib_i into it). The
    run reports one box for the base and the tongue, so one region round both teeth, and the bound for both: each
    tooth's part past the tongue's face (`tooth_bite`, b = clr_align + tg_rib_i its bite, over its band tg_rib_l)."""
    v = s.v
    teeth = [b for n, b in s.hold.items() if n.startswith("Tongue rib")]
    hull = (*(min(b[k] for b in teeth) for k in range(3)), *(max(b[k + 3] for b in teeth) for k in range(3)))
    per = tooth_bite(v("clr_align + tg_rib_i"), v("tg_rib_rise"), v("tg_rib_l"))
    return {"ref_tongue": ([hull], len(teeth) * per)}

def extremes(s: Script) -> list[dict]:
    """The SEN66 at the ends of its depth tolerance, its port face the datum: the body 21.8 and 20.8 deep and the plug
    with the 21.8 module's connector face (the layout's plug room moved forward sen_d_tol)."""
    import shape_study_check as C
    ko = SL.keepouts(LAYOUT)["plug_sen66"]
    out = []
    for tag, dy in (("max", "+ sen_d_tol"), ("min", "- sen_d_tol")):
        out.append(C.box(f"ext_{tag}_body", "sen_x0", f"sen_y1 - (sen_d {dy})", "sen_z0 + 0.01", "sen_x1", "sen_y1", "sen_top"))
    out.append(C.box("ext_max_plug", ko[0], f"{ko[1]} - sen_d_tol", ko[2], ko[3], f"{ko[4]} - sen_d_tol", ko[5]))
    return out


def antenna_probe(s: Script) -> dict:
    import shape_study_check as C
    return C.box("cl_antenna", *SL.part_boxes(LAYOUT)["antenna"])
