"""airq-mini-b: the airQ mini shape study's model B, the upright slab (docs/superpowers/specs/2026-12-17-mini-shape-study-design.md),
revision 1: the hood and the L-base (docs/superpowers/specs/2026-12-19-mini-b-revision-design.md); revision 2 (its
holds, docs/superpowers/specs/2026-12-20-mini-b-revision-2-design.md): the tongue slides into rigid grooves with crush
ribs, the hood locates the board's top rear corner too, the SEN66's cradle is taller, the front rim reads as a round
(a 0.6 facet at the plate). `airq_mini_b_holders` cuts the new holds out as a test print.

`shape_layout_b1.layout_b1` (Task 1): `layout_b`'s poses (b-down-side) in a case 5 mm wider toward J1 and deep enough
that the side-angle USB-C plug's envelope ends flush with the back face. The main board stands on edge (its plane
y-z, front edge forward, the antenna end down, its parts toward +x); the SEN66 stands beside its bare face, inlet end
up, its ports to the left wall (a 4 mm plenum); the tongue lies flat over the SEN66, parts down, its VEML7700 0.45
behind the front wall.

The form is `hood_base`'s (Task 2): the hood (body `shell`: front, top, left and right walls, a return frame round the
back) and the L-shaped base (body `base`: foot, floor, rim and the back wall in the frame's grooves), r_plan 6 and
r_top 4, the plate-side rounds ending in 45 deg bevels (B's plate_bevel 0.6). The hood prints front face down, the base floor down, and
nothing needs support (PRINT_UNSLOPED is empty; PRINT_BRIDGES lists every bridge and its span). Two vertical clear
PETG windows on the front at the LEDs, the labels inlaid (bodies `label_co2`, `label_pm`) WEB to their -x side; the
flexure button on SW1, its beam along x under the PM window, sealed by its shroud; the hole bands of Task 1 (intake
on the front and right walls, outlet on the left wall and the base's back wall), each hole through its wall's local
thickness; a locking snap low on each side wall (`hood_base.lock_snap`, its catch under the SEN66 on the left, below
the outlet band), released through the base's floor.

Holding: the base holds the board alone. It stands in the floor slots (lip, toe, stop, seat at each edge, as
before), gripped at its lower end (`hood_base.board_grip`, Task 4 fix 1: a sprung lip with the detent bump on the
bare face against a rigid wall on the parts face, in the strip between the ESP32 module's courtyard and R11's that no
part sweeps as the board goes in from above), and its rear edge in a back-wall guide from its seat to its top end
(`hood_base.board_guide`: the bare-face lip tied to its stop, no detent). The guide has no parts-face wall: J1 and the
module stand on the parts face up to the rear edge and come down through it, so everything of it stays x <=
board_x1 - clr_align, and the antenna's way in (its section from its lowest point up, clr_align round it) is cut
through the well block. The hood only locates the board's top front corner: a rib (`Board front locator`) with a
slot_gap slot over the board's thickness, clr_align off its front edge and its top end, 45 deg lead-ins on its prongs'
tips (prong_lead), its face clr_holes and a bridge's sag (loc_sag) behind the front wall across the intake band (a
bridge from a foot under the band to a head over it), the board's front stop grown from the wall; and (revision 2)
its top rear corner on its parts face (`Board rear locator`: an arm under the bay, out of a fin hung from the roof
right of J2's plug room, its fronts 45 deg, a prong_lead lead-in on the arm's tip), the base's back-wall guide on its
bare face. The front holes a part, the tongue's rails or that stop face within clr_holes are cut blind (a blind_skin
skin inside); only the open ones count. The SEN66 stands on two rails in a cradle of corner ribs (revision 2: crib_h
12 on its ends and connector side, the port side's low under the outlet). The tongue slides into the hood from its
open back, into grooves grown from the front wall, one crush rib in the right groove (`_tongue_holding`), and rides
with it (the check's RIDES_WITH_SHELL; the rib's bite is its `rider_bites`).

USB-C and cable (all on the base, so it lines up with J1): J1's opening in the back wall, the plug well (the plug
envelope from J1's mouth to the back face, clr_remove round it, its top a 45 deg roof with a bridge over the antenna's
way in), the cable channel from the well's bottom down the back face with lips leaving a cable_d - 0.4 mouth, and the
notch through the foot so the cable lies flat on the shelf.

Every position comes from the layout (comment "shape_layout_b1.layout_b1") or from interface.yaml (the board), as
parameters; `placements` puts the references where the layout does. The check is `shape_study_check`.
"""
from __future__ import annotations

import math
from pathlib import Path

import board_sources as B
import hood_base as HB
import shape_layout as SL
import shape_layout_b1 as SLB1
import shape_study as SS
import snapfit
from sclib import Script

DESIGN = "airq-mini-b"
OUTPUT = "airq-mini-b.sc"
LAYOUT = SLB1.layout_b1()
REF = Path(__file__).resolve().parents[1] / "reference"
LAY_NOTE = "shape_layout_b1.layout_b1"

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


def _r(x: float) -> float:
    return round(x, 4)


# --- parameters -----------------------------------------------------------------------------------

def _layout_params(s: Script) -> None:
    lay, p = LAYOUT, s.param
    p("W", _r(lay.W), f"{LAY_NOTE}: case width (x): layout_b's + 5 toward J1")
    p("D", _r(lay.D), f"{LAY_NOTE}: case depth (y, front face to back): J1's mouth + plug_out + clr_remove")
    p("H", _r(lay.H), f"{LAY_NOTE}: case height (z, shelf to top)")
    m = B.MAIN
    p("board_w", m["outline"][0], "main board length along its X: vertical here (interface.yaml mechanical.main.outline)")
    p("board_d", m["outline"][1], "main board depth along y (interface.yaml mechanical.main.outline)")
    p("board_x0", _r(lay.board_at[0]), f"{LAY_NOTE}: the board's bare face (its STEP z 0)")
    p("board_y0", _r(lay.board_at[1] - m["outline"][1]), f"{LAY_NOTE}: the board's front edge (its STEP origin, the rear edge, less board_d)")
    p("board_z0", _r(lay.board_at[2] - m["outline"][0]), f"{LAY_NOTE}: the board's lower end (its X = 60 end; the STEP origin, its top end, less board_w)")
    p("board_x1", "board_x0 + board_t", "derived: the board's parts face")
    p("board_y1", "board_y0 + board_d", "derived: the board's rear edge (J1's mouth)")
    p("board_z1", "board_z0 + board_w", "derived: the board's top end (its X = 0 end: J2 and J4)")
    S = SL.SEN
    p("sen_l", S["L"], "SEN66 length, standing up here (ref_sen66, the datasheet)")
    p("sen_w", S["W"], "SEN66 width, along y here (ref_sen66)")
    p("sen_d", S["H"], "SEN66 depth, port face to connector face, along x here (ref_sen66)")
    p("sen_d_tol", SL.SEN_D_TOL, "SEN66 depth tolerance: the check takes 20.8 and 21.8 (spec, the port face the datum; shape_layout.SEN_D_TOL)")
    p("sen_x0", _r(lay.sen_at[0]), f"{LAY_NOTE}: SEN66 port face (left, the datum)")
    p("sen_y0", _r(lay.sen_at[1]), f"{LAY_NOTE}: SEN66 front")
    p("sen_z0", _r(lay.sen_at[2] - S["L"]), f"{LAY_NOTE}: SEN66 bottom (its outlet end), clr_align over the rim")
    p("sen_x1", "sen_x0 + sen_d", "derived: SEN66 connector face")
    p("sen_y1", "sen_y0 + sen_w", "derived: SEN66 rear")
    p("sen_top", "sen_z0 + sen_l", "derived: SEN66 top (its inlet end)")
    p("sen_outlet_x", S["outlet_x"], "SEN66 outlet port centre from the inlet end (ref_sen66)")
    p("sen_outlet_y", S["outlet_y"], "SEN66 outlet port centre across the module (ref_sen66)")
    p("sen_out_d", S["outlet_d"], "SEN66 outlet port diameter (ref_sen66)")
    p("sen_out_y", "sen_y0 + sen_outlet_y", "derived: the outlet port's centre y on the port face")
    p("sen_out_z", "sen_top - sen_outlet_x", "derived: the outlet port's centre z (inlet end up)")
    tg = B.TONGUE
    p("tongue_w", tg["outline"][0], "tongue length along x (interface.yaml)")
    p("tongue_dp", tg["outline"][1], "tongue depth along y (interface.yaml)")
    p("tongue_t", tg["thickness"], "tongue thickness (interface.yaml)")
    p("tongue_x0", _r(lay.tongue_at[0]), f"{LAY_NOTE}: the tongue's left end (its STEP x 0)")
    p("tongue_y0", _r(lay.tongue_at[1]), f"{LAY_NOTE}: the tongue's front edge (VEML7700)")
    p("tongue_top", _r(lay.tongue_at[2]), f"{LAY_NOTE}: the tongue's top (its bare face; parts down)")
    p("tongue_x1", "tongue_x0 + tongue_w", "derived: the tongue's right end")
    p("tongue_y1", "tongue_y0 + tongue_dp", "derived: the tongue's rear edge (its Qwiic)")
    ant = SL.part_boxes(lay)["antenna"]
    p("ant_x0", _r(ant[0]), f"{LAY_NOTE}: the ESP32 module's antenna overhang, its face on the board's parts face (x)")
    p("ant_x1", _r(ant[3]), f"{LAY_NOTE}: the antenna overhang's far face (x), the module's height over the parts face")
    p("ant_y1", _r(ant[4]), f"{LAY_NOTE}: the antenna overhang's rear end, past the board's rear edge (interface.yaml antenna.overhang)")
    p("ant_z0", _r(ant[2]), f"{LAY_NOTE}: the antenna overhang's lowest point (the module's X = 59 end)")


def _board_params(s: Script) -> None:
    m, p = B.MAIN, s.param
    chain = {d["ref"]: d["center_x"] for d in m["leds"]["chain"]}
    p("led_fy", m["leds"]["face_y"], "LED light faces from the board's rear edge (interface.yaml leds.face_y)")
    p("led_cz", m["leds"]["light_center_z"], "LED light centre over the board's parts face (interface.yaml leds)")
    p("led_y", "board_y1 - led_fy", "derived: the LED light faces' y")
    p("led_x", "board_x1 + led_cz", "derived: the LED light centre's x")
    p("led_co2_cx", (chain["D1"] + chain["D2"]) / 2, "CO2 half: midway between D1 and D2, along the board's X (interface.yaml leds.chain)")
    p("led_pm_cx", (chain["D3"] + chain["D4"]) / 2, "PM2.5 half: midway between D3 and D4, along the board's X (interface.yaml leds.chain)")
    btn = m["button"]
    p("sw_cx", btn["actuator_center_x"], "SW1 actuator along the board's X (interface.yaml button)")
    p("sw_cz", btn["actuator_center_z"], "SW1 actuator centre over the board's parts face (interface.yaml button)")
    p("sw_x", "board_x1 + sw_cz", "derived: SW1 actuator centre x")
    p("sw_z", "board_z1 - sw_cx", "derived: SW1 actuator centre z, the flexure's axis")
    p("sw_travel", B.sw_travel(), "SW1 travel (interface.yaml button comment, board_sources)")
    p("sw_tip", f"board_y0 + board_d - {btn['actuator_tip_y']}", "SW1 actuator tip y at rest: 0.24 past the front edge (interface.yaml button)")
    p("y_pad", "sw_tip - flex_gap", "pad rod: its end face, flex_gap in front of the actuator's tip (airq_face.flex_params)")
    p("flex_stop", "board_y0 - y_pad", "hard stop: the rod's end bottoms on SW1's body face (flush with the board's front edge) after this travel (airq_face.flex_params)")
    p("flex_over", "flex_stop - flex_gap - sw_travel", "hard stop: the rod can still move this far after the switch bottoms: the switch's own stop takes the push (airq_face.flex_params)")
    p("sw_force", B.sw_force(), "SW1 operating force, N (interface.yaml button comment, board_sources)", unit="")
    usb = m["usb_c"]
    p("usb_cx", usb["center_x"], "USB-C centre along the board's X (interface.yaml usb_c)")
    p("usb_sh", usb["shell"][1], "USB-C shell height (interface.yaml usb_c)")
    p("usb_x", "board_x1 + usb_sh / 2", "derived: J1's axis x")
    p("usb_z", "board_z1 - usb_cx", "derived: J1's axis z")


def _holding_params(s: Script) -> None:
    p = s.param
    # windows: vertical bars at the LEDs' light centre, centred along z on each pair
    p("win_y_back", "led_y - lg_gap", "derived: the windows' back face, lg_gap in front of the LED faces")
    p("win_x0", "led_x - win_h / 2", "derived: the windows' left edge (centred on the LED light centre)")
    p("win_co2_z0", "board_z1 - led_co2_cx - win_len / 2", "derived: the CO2 window's lower end, centred on D1/D2")
    p("win_pm_z0", "board_z1 - led_pm_cx - win_len / 2", "derived: the PM2.5 window's lower end, centred on D3/D4")
    p("frame_m", 1.0, "shape study B: the light frame's margin round the windows (behind the face, to the windows' back)")
    # labels on the windows' -x side (label_h and the subscript's label_sub_h, label_sub_off, label_sub_drop and
    # label_sub_w are hood_base's: strokes >= 0.8)
    p("label_sub_gap", 0.4, "gap between the label's O and its subscript")
    p("label_co_w", "2.04 * label_h", "width of 'CO' in the built-in font (measured: 2.04 x the cap height)")
    p("label_pm_w", "4.03 * label_h", "width of 'PM2.5' in the built-in font (measured: 4.02 x the cap height)")
    p("lab_gap", SL.WEB, "mini B revision 1: gap from a label's right end to its window, WEB (shape_layout.WEB; brief: each label >= WEB from its window)")
    p("lab_co2_x", "win_x0 - lab_gap - (label_co_w + label_sub_gap + label_sub_w) / 2", "derived: the CO2 label's centre, left of its window")
    p("lab_pm_x", "win_x0 - lab_gap - label_pm_w / 2", "derived: the PM2.5 label's centre, left of its window")
    p("lab_co2_z", "win_co2_z0 + win_len / 2 - label_h / 2", "derived: the CO2 label's baseline, its cap height centred on its window")
    p("lab_pm_z", "win_pm_z0 + win_len / 2 - label_h / 2", "derived: the PM2.5 label's baseline, its cap height centred on its window")
    # the button: shape_study.face_flexure along x (SW1 sits under the PM window), the ring on the beam's free end
    p("flex_w", 4.0, "shape study B: flexure beam width (as A's, at least 4.0): its slot's foot over the base rim")
    p("flex_slot", 0.5, "slots round the flexure beam (cut through its skin; shape_study.face_flexure)")
    p("rod_d", 2.4, "pad rod diameter (the actuator is 2.0 wide; shape_study.face_flexure's)")
    p("shroud_m", 0.5, "button shroud: the plate's margin round the beam's slot, sealed into the wall")
    p("flex_free", "flex_stop * (1 + 1.5 * (rod_d / 2 + 0.5) / flex_len)", "derived: the beam's largest excursion: its free end (rod_d / 2 + 0.5 past SW1's axis) with the rod at the hard stop flex_stop (a cantilever runs straight past its load: slope 1.5 d / L)")
    p("shroud_sag", 0.2, "button shroud: allowance for the plate's bridge sagging toward the beam (B prints front-face down)")
    p("shroud_y0", "flex_t + flex_free + clr_align + shroud_sag", "derived: the shroud plate's front: clr_align and the sag allowance behind the beam at its largest excursion")
    p("shroud_t", 0.4, "button shroud: the plate's thickness in front of the board's front slot (two 0.2 layers)")
    p("shroud_thick", 0.8, "button shroud: the plate's thickness either side of the board's front slot")
    p("shroud_hole_d", "rod_d + 2 * clr_remove", "button shroud: the rod's hole through the plate (review: rod_d + 2 clr_remove at most)")
    p("flex_ring_d", 3.4, "shape study B: the button's debossed ring, outer diameter: inside the beam's free end (rod_d / 2 + 0.5 past SW1's axis)")
    # the light sensor's window
    veml = SL.tongue_local()["veml"]
    p("veml_along", veml[0], "VEML7700 window along the tongue's length (interface.yaml, shape_layout.tongue_local)")
    p("veml_up", veml[2], "VEML7700 window's centre under the tongue's top (shape_layout.tongue_local)")
    p("veml_d", SL.LSW_D, "the VEML7700's round window in the front (shape-study brief)")
    p("veml_x", "tongue_x0 + veml_along", "derived: the light window's x")
    p("veml_z", "tongue_top - veml_up", "derived: the light window's z")
    # the board's floor slots (base; slot_t, slot_gap and slot_grip are hood_base.channel_params') and the hood's
    # front locator
    p("slot_h", 6.0, "board slots: the bare-face lip's and the stop's height over the board's lower end (under the light frame)")
    p("toe_h", 0.55, "board slots: the parts-face toe's height over the board's lower end: under SW1's body (STEP z 6.65) and the module (from X 59) less clr_align")
    p("slot_lx0", "board_x0 - clr_align - slot_t", "derived: the bare-face lip's outer face")
    p("slot_tx0", "board_x1 + clr_align", "derived: the parts-face toe's inner face")
    p("slot_y0", "shroud_y0 + shroud_t + clr_align", "derived: the front slot's front, clr_align behind the button shroud's plate (inside the base core's outer line, wall + clr_snap)")
    p("top_fx0", "slot_lx0 + 0.2", "derived: the front locator's outer face on the bare side")
    p("prong_d", 4.0, "front locator: its prong's reach down the board's bare face")
    p("prong_fd", 1.0, "front locator: its prong on the parts face, over J3 (its top 1.4 under the board's end)")
    p("board_bow", "0.0075 * board_w", "IPC-6012 class 2 (surface-mount boards): bow and twist at most 0.75 % of the length: the board's top end may stand this far off its place")
    p("prong_lead", 0.5, "front locator: 45 deg lead-in on each prong's tip toward the board (the first build's prong_chamfer; with clr_align it takes a board_bow bow: the hood closes blind)")
    p("top_fy1", _r(SL.keepouts(LAYOUT)["plug_j2"][1] - SL._form()["clr_align"]), f"{LAY_NOTE}: the front locator's rear, clr_align short of J2's plug room (and the bay)")
    # SEN66 cradle
    p("crib_t", 1.2, "SEN66 cradle ribs: thickness")
    p("crib_w", 3.0, "SEN66 cradle ribs: length along the module's edge")
    p("crib_h", 12.0, "mini B revision 2: SEN66 cradle ribs (the ends and the connector side): height over the module's bottom (5 before; spec: about 12)")
    p("crib_ph", 4.0, "SEN66 cradle: the port side's ribs' height over the module's bottom (under the outlet port)")
    p("crib_px1", "sen_x0 - clr_align", "derived: the port side's ribs' inner face")
    p("crib_cx0", "sen_x0 + sen_d + sen_d_tol + clr_align", "derived: the connector side's ribs' inner face, clr_align beyond a 21.8 deep module (port face the datum)")
    p("crib_fy1", "sen_y0 - clr_align", "derived: the front ribs' inner face")
    p("crib_ry0", "sen_y1 + clr_align", "derived: the rear ribs' inner face")
    p("crib_pry1", "sen_y1", "derived: the port side's rear rib ends at the module's rear (the left locking snap lies between the port side's ribs)")
    p("rail_w", 2.0, "SEN66 seat rails: width")
    p("rail_in", 2.0, "SEN66 seat rails: inset from the module's faces (inside a 20.8 deep module)")
    # the tongue's grooves (shell; mini B revision 2): it slides in from the hood's open back, its ends in rigid
    # grooves grown from the front wall, held by a crush rib in each, the front wall its -y stop
    tgi = B.TONGUE
    p("tongue_pcb0", "tongue_top - tongue_t", "derived: the tongue's PCB underside (its parts below)")
    p("tongue_slot_y0", min(q[1] for q in tgi["hdc3022"]["slot"]), "the HDC3022 island's slot: its front arm from the tongue's front edge (interface.yaml hdc3022.slot)")
    p("tongue_veml_x0", tgi["veml7700"]["body"][0][0], "the VEML7700's body: its left end along the tongue (interface.yaml veml7700.body)")
    p("tg_ledge", 1.4, "tongue grooves: the left groove's ledge under the tongue's left end (its part-free strip, short of the HDC3022 island's slot at 1.5)")
    p("tg_ledge_t", 1.0, "tongue grooves: the ledges' thickness (the left one and the front one)")
    p("tg_front_x1", "tongue_x0 + tongue_veml_x0 - 0.5", "derived: the front ledge's right end, 0.5 short of the VEML7700's body (its courtyard runs 0.25 past the body)")
    p("tg_front_y1", "tongue_y0 + tongue_slot_y0 - clr_align", "derived: the front ledge's rear, clr_align in front of the HDC3022 island's slot (every part behind it)")
    p("tg_tail", 1.0, "tongue grooves: the rails run on this far past the tongue's rear edge (their mouths, open at the back)")
    p("tg_y1", "tongue_y1 + tg_tail", "derived: the rails' rear end, the grooves' mouths")
    p("tg_lead", 0.5, "tongue grooves: 45 deg lead-ins round the mouths, where the tongue's front edge goes in")
    p("tg_rceil", 1.5, "tongue grooves: the right groove's ceiling over the tongue's right end (its top is bare); its left face short of the intake hole over it")
    p("tg_rwall_t", 0.9, "tongue grooves: the right groove's back wall, its thickness (x), clear of the intake hole beside it")
    p("tg_rib_i", 0.20, "tongue crush rib (fix round 1): interference of its land into the tongue seated with its left end on the back wall. "
      "A tongue TONGUE_THIN (0.1) narrower than nominal still takes 0.1 of real bite; tongue_hold_specs: hold >= 2 N at worst, "
      "push <= 25 N with a hard print, for any value 0.17-0.23 (the owner's range after the holder print)")
    p("tg_rib_w", 0.4, "tongue crush rib: its flat land's width (z) in its section; a 0.42 perimeter rounds a 90 deg point back about 0.09, "
      "a land prints true (its 135 deg corners round about 0.02)")
    p("tg_rib_l", 0.35, "tongue crush rib: its land's length from the tongue's front edge (y), the front of the rib in the front wall "
      "(it sets the hold against the push; 0.35 centres the owner's range on tg_rib_i 0.20)")
    p("tg_rib_rise", 1.0, "tongue crush rib: the lead-in ramp behind it, rise over run (45 deg: it faces up in the print; a shallower one "
      "only adds crushed contact, so force)", unit="")
    p("tg_rib_h", "2 * clr_align + tg_rib_i", "derived: the rib's height off its wall (the groove's two clearances and the interference)")
    p("tg_rib_rz", "tongue_pcb0 + tongue_t / 2", "derived: the rib's land centre z, the groove's mid-height (it meets the end face with the "
      "tongue on its ledge or against its ceiling)")
    p("tg_rib_y1", "tongue_y0 + tg_rib_l", "derived: the rib's land ends here (y)")
    p("tg_rib_y2", "tg_rib_y1 + tg_rib_h / tg_rib_rise", "derived: the rib's ramp ends at its wall here (y)")
    # the board's rear locator (shell; mini B revision 2): the board's top rear corner, on its parts face (the base's
    # back-wall guide holds its bare face), an arm grown out of a fin hung from the roof, clear of J2's and J4's plugs,
    # the bay and the cables
    p("rl_d", 4.0, "rear locator: its arm's reach down the board's parts face from its top end (as the front locator's prong_d)")
    p("rl_contact", 1.5, "rear locator: its face's length along the parts face forward of the board's rear edge (y)")
    p("rl_back", 2.0, "rear locator: the arm runs on this far past the board's rear edge")
    p("rl_t", 2.0, "rear locator: the fin's thickness (x)")
    p("rl_x0", "board_x1 + clr_align", "derived: the arm's face, clr_align off the board's parts face")
    p("rl_fx0", _r(SL.keepouts(LAYOUT)["plug_j2"][3] + SL._form()["clr_align"]), f"{LAY_NOTE}: the fin's left face, clr_align right of J2's plug room (the bay ends further left)")
    p("rl_z0", "board_z1 - rl_d", "derived: the arm's and the fin's bottom")
    p("rl_z1", "board_z1 - clr_align", "derived: the arm's top, clr_align under the board's top end and the bay")
    p("rl_y1", "board_y1 + rl_back", "derived: the arm's and the fin's rear")
    p("rl_ay0", "board_y1 - rl_contact", "derived: the arm's front at its face (45 deg in plan from there to the fin)")
    p("rl_yb", "rl_ay0 - (rl_fx0 + 0.1 - rl_x0)", "derived: the arm's front where it meets the fin; the fin is full depth from here")
    p("rl_ya", "rl_yb - (H - wall - rl_z0)", "derived: the fin's front at the roof: 45 deg down to its full depth at rl_yb")
    p("roof_in", "H - wall + 0.3", "derived: into the shell's top wall (what hangs from it joins)")
    # slack bay (kept free: the check's ko_bay)
    bay = LAYOUT.slack_bay
    p("cable_gh_d", SL._gh_d(), "SEN66 cable (JST GH) bundle diameter (airq_mini; to confirm)")
    for i, (n, what) in enumerate((("bay_x0", "left"), ("bay_y0", "front"), ("bay_z0", "bottom (the board's top end)"),
                                   ("bay_x1", "right"), ("bay_y1", "rear"), ("bay_z1", "top"))):
        p(n, _r(bay[i]), f"{LAY_NOTE}: the slack bay over the board's top end, round J2's and J4's plugs: its {what}")
    p("open_min", SL.OPEN_MIN, "spec 'Air': every opening's lower edge at least this far over the shelf")


def _band_params(s: Script) -> None:
    """Each band piece's extent (its holes' edges) as parameters `<kind>_<face>_{u0,u1,z0,z1}`, and the hole counts."""
    out = []
    for kind, pieces in SLB1.bands(LAYOUT).items():
        for face, q in pieces:
            names = tuple(f"{kind}_{face}_{e}" for e in ("u0", "u1", "z0", "z1"))
            along = "x" if face in ("front", "rear") else "y"
            for n, val, what in zip(names, q, (f"{along} from", f"{along} to", "z from", "z to")):
                s.param(n, _r(val), f"{LAY_NOTE}: the {kind} band on the {face}, {what} (its holes' edges; shape_layout_b1.bands)")
            out.append((kind, face, names))
    s.hole_fields = out
    p = s.param
    # the hood's front locator (Task 4 fix 1): its face clr_holes behind the front wall across the intake band, a
    # bridge in the hood's print between a foot under the band and a head over it, both grown from the front wall
    p("loc_sag", "shroud_sag", "front locator: allowance for its bridge (loc_head_z0 - loc_foot_z1) sagging toward the front wall in the hood's face-down print (the button shroud's rule, shroud_sag)")
    p("loc_y0", "wall + clr_holes + loc_sag", "derived: the front locator's front face across the band: clr_holes behind the wall once its bridge sags loc_sag (the band's holes stay open)")
    p("loc_foot_z1", "intake_front_z0 - 0.2", "derived: the locator's foot's top, 0.2 under the band's lowest holes")
    p("loc_foot_z0", "loc_foot_z1 - 1.0", "derived: the locator's foot's bottom (1.0 high: the bridge's abutment; over the CO2 window's recess)")
    p("loc_head_z0", "intake_front_z1 + 0.5", "derived: the locator's head's bottom, 0.5 over the band's highest holes")


def _well_params(s: Script) -> None:
    """The plug well, the cable channel and the antenna's way in (spec 'USB-C and cable'; Task 1's well_box and
    cable_path from the same numbers), and the board's back-wall channel's heights."""
    p = s.param
    for k, what in (("plug_w", "the side-angle plug body's width (x) on J1's axis"), ("plug_out", "its length out of J1's mouth (y)"),
                    ("plug_up", "its reach over J1's axis (z)"), ("plug_down", "its reach under J1's axis (z): the cable leaves its bottom"),
                    ("cable_d", "the cable's diameter at most")):
        p(k, SLB1.PLUG[k], f"spec 'USB-C and cable' (shape_layout_b1.PLUG): {what}")
    p("well_x0", "usb_x - plug_w / 2 - clr_remove", "derived: the plug well's left side, clr_remove off the plug (shape_layout_b1.well_box)")
    p("well_x1", "usb_x + plug_w / 2 + clr_remove", "derived: the plug well's right side")
    p("well_z0", "usb_z - plug_down - clr_remove", "derived: the plug well's bottom (the cable channel starts here)")
    p("well_z1", "usb_z + plug_up + clr_remove", "derived: the plug well's top (its roof springs from here)")
    p("cab_w", "cable_d + 2 * clr_remove", "derived: the cable channel's width and depth (shape_layout_b1.cable_path)")
    p("cab_x0", "usb_x - cab_w / 2", "derived: the cable channel's left side, centred on J1's axis")
    p("cab_x1", "usb_x + cab_w / 2", "derived: the cable channel's right side")
    p("cab_y0", "D - cab_w", "derived: the cable channel's front, cab_w in from the back face")
    p("cable_mouth", "cable_d - 0.4", "spec 'USB-C and cable': the lips leave the channel's mouth this wide (the cable presses in past them)")
    p("cable_lip_t", 1.0, "cable lips: their thickness along y, at the back face")
    p("col_x0", "ant_x0 - clr_align", "derived: the antenna's way in through the well block, clr_align round its section (left)")
    p("col_x1", "ant_x1 + clr_align", "derived: the antenna's way in (right)")
    p("col_y1", "ant_y1 + clr_align", "derived: the antenna's way in (rear)")
    p("col_z0", "ant_z0 - clr_align", "derived: the antenna's way in, from under its lowest point")
    p("well_rise", "max(col_x0 - well_x0, well_x1 - col_x1)", "derived: the well roof's 45 deg slopes rise this far from its side walls (to the antenna's way in)")
    p("blk_x0", "outlet_rear_u1 + clr_remove", "derived: the well block's left face, clr_remove off the rear outlet band (spec)")
    p("blk_x1", "W - r_plan - frame_lip", "derived: the well block's right face, the back panel's edge (clr_snap inside the hood's frame)")
    p("blk_y0", "board_y1 + clr_align", "derived: the well block's front, clr_align behind the board's rear edge (the stop)")
    p("blk_z1", "well_z1 + well_rise + slot_t", "derived: the well block's top, slot_t over its roof")
    p("ch_z1", "board_z1", "derived: the back-wall guide's top, the board's top end")


def _lock_params(s: Script) -> None:
    p = s.param
    p("lock_z", "sen_z0 - clr_align - clr_snap - lock_h",
      "derived: the locking snaps' catch face: their pads (lock_h + clr_snap over it) clr_align under the SEN66 (the left one under the module)")
    p("lock_at", "sen_y0 + crib_w + clr_remove + (wall + lock_gap + 0.3) + (snap_arm + snap_len - 2 * clr_snap) / 2",
      "derived: the locking snaps' centre along the side walls: the left tab's root web clr_remove behind the cradle's front port-side rib")


# --- the face's own features and the hole bands ------------------------------------------------------------

def _flex_span(v) -> tuple[float, float, float, float]:
    """The button's U slot on the front (x0, x1, z0, z1): shape_study.face_flexure along x."""
    return (v("sw_x - flex_len"), v("sw_x + rod_d / 2 + 0.5 + flex_slot"),
            v("sw_z - flex_w / 2 - flex_slot"), v("sw_z + flex_w / 2 + flex_slot"))


def face_features(s: Script) -> dict:
    """{face: [(u0, u1, z0, z1)]}: what a hole keeps WEB clear of, as numbers: on the front the windows, the light
    window, the labels and the flexure; on the back face the USB-C opening, the plug well and the cable channel."""
    v = s.v
    co_w = v("label_co_w + label_sub_gap + label_sub_w")
    front = [
        (v("win_x0"), v("win_x0 + win_h"), v("win_co2_z0"), v("win_co2_z0 + win_len")),
        (v("win_x0"), v("win_x0 + win_h"), v("win_pm_z0"), v("win_pm_z0 + win_len")),
        (v("veml_x - veml_d / 2"), v("veml_x + veml_d / 2"), v("veml_z - veml_d / 2"), v("veml_z + veml_d / 2")),
        (v("lab_co2_x") - co_w / 2, v("lab_co2_x") + co_w / 2, v("lab_co2_z - label_sub_drop - label_sub_off") - LABEL_OVERSHOOT,
         v("lab_co2_z + label_h") + LABEL_OVERSHOOT),
        (v("lab_pm_x - label_pm_w / 2"), v("lab_pm_x + label_pm_w / 2"), v("lab_pm_z") - LABEL_OVERSHOOT,
         v("lab_pm_z + label_h") + LABEL_OVERSHOOT),
        _flex_span(v),
    ]
    w, h = v("usb_h + 2 * clr_remove"), v("usb_w + 2 * clr_remove")         # turned with the board
    rear = [(v("usb_x") - w / 2, v("usb_x") + w / 2, v("usb_z") - h / 2, v("usb_z") + h / 2),
            (v("well_x0"), v("well_x1"), v("well_z0"), v("well_z1 + well_rise")),
            (v("cab_x0"), v("cab_x1"), 0.0, v("well_z0"))]
    return {"front": front, "rear": rear}


def _field_pieces(s: Script) -> list[tuple[str, str, tuple]]:
    """(kind, face, (u0, u1, z0, z1)) numbers: Task 1's band pieces (shape_layout_b1.bands), the holes' extent."""
    return [(kind, face, q) for kind, pieces in SLB1.bands(LAYOUT).items() for face, q in pieces]


def fields(s: Script) -> list[tuple[str, str, tuple[str, str, str, str]]]:
    """(kind, face, (u0, u1, z0, z1)) of every band piece the build cuts, as parameter names."""
    return s.hole_fields


FACING_PARTS = ("board", "board_parts", "antenna", "sen66", "tongue")     # shape_layout.part_boxes: the rigid parts


def facing_boxes(s: Script) -> list[tuple[float, ...]]:
    """What stands behind the front wall within clr_holes of its inner face (numbers): the rigid parts and the
    hood's own boxes joined to it (the tongue's fins, grown from the wall)."""
    lim = s.v("wall + clr_holes") - 1e-9
    boxes = [SL.part_boxes(LAYOUT)[n] for n in FACING_PARTS]
    for c in s.commands:
        q = c["params"]
        if c["command"] == "solid.box" and q.get("operation") == "join" and q.get("targets") == ["shell"]:
            x, y, z = (s.v(e) for e in q["corner"])
            boxes.append((x, y, z, x + s.v(q["length"]), y + s.v(q["width"]), z + s.v(q["height"])))
    return [b for b in boxes if b[1] < lim and b[4] > s.v("wall")]


def blind_holes(s: Script, hs: list[tuple[float, float]]) -> list[int]:
    """The front holes (indexes) whose circle meets the x-z projection of a facing box: cut blind (Task 4 fix 1)."""
    r = s.v("hole_d") / 2
    near = facing_boxes(s)
    return [i for i, (x, z) in enumerate(hs)
            if any(math.hypot(max(b[0] - x, 0.0, x - b[3]), max(b[2] - z, 0.0, z - b[5])) < r for b in near)]


def _band_holes(s: Script) -> None:
    """Task 1's band holes, hole for hole (`hood_base.band_holes`, through each wall's local thickness): the rear
    piece through the base's back wall, the others through the hood. On the front, the holes a part or the tongue's
    fins face within clr_holes are cut blind (a blind_skin skin on the inner face; each skin a hole_d bridge in the
    hood's print, PRINT_BRIDGES): the counts `in_holes` and `out_holes` are the open holes'."""
    count = {"intake": 0, "outlet": 0}
    for kind, pieces in SLB1.band_centres(LAYOUT).items():
        for face, hs in pieces:
            target = "base" if face == "rear" else "shell"
            tag = f"{kind.capitalize()} {face}"
            blind = blind_holes(s, hs) if face == "front" else []
            count[kind] += HB.band_holes(s, tag, face, hs, target, at={"rear": "case_d", "right": "case_w"}.get(face),
                                         origin=(f"{kind}_{face}_u0", f"{kind}_{face}_z0"), blind=blind)
            PRINT_BRIDGES.update({f"{tag} hole {i + 1}": "hole_d" for i in blind})
    s.param("in_holes", count["intake"], "derived: the intake's open holes (shape_layout_b1.band_centres less the blind ones)", unit="")
    s.param("out_holes", count["outlet"], "derived: the outlet's open holes (shape_layout_b1.band_centres)", unit="")


# --- build ----------------------------------------------------------------------------------------

def _box(s: Script, name: str, x0, y0, z0, x1, y1, z1, target: str, op: str = "join") -> None:
    """A box between two corners (expressions), joined (or `op`) to `target`."""
    s.box(name, [x0, y0, z0], [f"({x1}) - ({x0})", f"({y1}) - ({y0})", f"({z1}) - ({z0})"], operation=op, targets=[target])


def _board_holding(s: Script) -> None:
    """The board's two floor slots (base) and the hood's front locator over its top front corner."""
    f0 = "wall - 0.3"                                      # into the floor
    lip_top, toe_top = "board_z0 + slot_h", "board_z0 + toe_h"
    stop_x1 = "board_x1 - clr_align"                       # the stops stay under the board's thickness (SW1, the module)
    for end, y0, y1 in (("front", "slot_y0", "board_y0 + slot_grip"), ("rear", "board_y1 - slot_grip", "board_y1 + clr_align + slot_t")):
        _box(s, f"Board slot {end} seat", "slot_lx0", y0, f0, "slot_tx0 + slot_t", y1, "board_z0", "base")
        _box(s, f"Board slot {end} lip", "slot_lx0", y0, f0, "board_x0 - clr_align", y1, lip_top, "base")
        ty0, ty1 = ("board_y0", y1) if end == "front" else (y0, "board_y1")
        _box(s, f"Board slot {end} toe", "slot_tx0", ty0, f0, "slot_tx0 + slot_t", ty1, toe_top, "base")
        sy0, sy1 = ("slot_y0", "board_y0 - clr_align") if end == "front" else ("board_y1 + clr_align", y1)
        _box(s, f"Board slot {end} stop", "slot_lx0", sy0, f0, stop_x1, sy1, lip_top, "base")
    # the hood's front locator over the board's top end clr_align, a slot slot_gap wide over its thickness from clr_align
    # in front of its front edge, prongs prong_d down the bare face and prong_fd down the parts face (over J3). Its face
    # stands clr_holes and its bridge's sag behind the front wall across the intake band (the holes there stay open):
    # in the hood's face-down print a bridge from a foot under the band to a head over it, both grown from the front
    # wall. The board's front stop, in front of the slot over its width, is grown from the front wall too (the holes it
    # faces are cut blind, _band_holes), so it is not the bridge's first layers
    lx0, lx1 = "top_fx0", "slot_tx0 + slot_t"
    _box(s, "Board front locator foot", lx0, "wall - 0.3", "loc_foot_z0", lx1, "loc_y0 + 0.1", "loc_foot_z1", "shell")
    _box(s, "Board front locator head", lx0, "wall - 0.3", "loc_head_z0", lx1, "loc_y0 + 0.1", "roof_in", "shell")
    _box(s, "Board front locator", lx0, "loc_y0", "board_z1 - prong_d", lx1, "top_fy1", "roof_in", "shell")
    _box(s, "Board front locator stop", "board_x0 - clr_align", "wall - 0.3", "board_z1 - prong_d", "slot_tx0", "board_y0 - clr_align",
         "board_z1 + clr_align", "shell")
    _box(s, "Board front locator slot", "board_x0 - clr_align", "board_y0 - clr_align", "board_z1 - prong_d - 1", "slot_tx0",
         "top_fy1 + 1", "board_z1 + clr_align", "shell", op="cut")
    _box(s, "Board front locator parts", "slot_tx0", "board_y0 - clr_align", "board_z1 - prong_d - 1", "slot_tx0 + slot_t + 1",
         "top_fy1 + 1", "board_z1 - prong_fd", "shell", op="cut")
    # the prongs' tips: a 45 deg lead-in on the edge toward the board, along y (a vertical face in the face-down print)
    v, ym = s.v, s.v("(board_y0 + top_fy1) / 2")
    s.chamfer("Board front locator lead bare", [[v("board_x0 - clr_align"), ym, v("board_z1 - prong_d")]], "prong_lead", body="shell")
    s.chamfer("Board front locator lead parts", [[v("slot_tx0"), ym, v("board_z1 - prong_fd")]], "prong_lead", body="shell")


def _board_channel(s: Script) -> None:
    """The base's hold on the board (spec 'Holding the parts'; Task 4 fix 1): the grip at its lower end
    (`hood_base.board_grip`: the sprung lip and its detent on the bare face against a rigid wall on the parts face, in
    the strip the module and R11 leave free), which holds the board with the hood off, and the back-wall guide on its
    rear edge from its seat to its top end (`hood_base.board_guide`: the bare-face lip tied to its stop, no detent:
    no parts-face wall can stand there, J1 and the module come down through it), nothing of it past board_x1 -
    clr_align (the antenna's way in)."""
    HB.board_guide(s, "Board guide", "board_x0", "board_y1", "board_z0", "ch_z1", "base")
    HB.board_grip(s, "Board grip", "board_x0", "board_z0", "base")


def _well(s: Script) -> None:
    """The well block behind the board's rear edge, from the floor, joined to the back wall: then J1's opening, the
    plug well (the envelope, clr_remove round it, through to the back face and to the board's edge), its roof (45 deg
    from the side walls, a bridge over the antenna's way in), the antenna's way in, the cable channel from the well's
    bottom down the back face and the notch through the foot, and the channel's lips."""
    _box(s, "Plug well block", "blk_x0", "blk_y0", "wall - 0.3", "blk_x1", "case_d - wall + 0.3", "blk_z1", "base")
    HB.usb_opening(s, "usb_x", "usb_z", target="base", turned=True)
    _box(s, "Plug well", "well_x0", "board_y1", "well_z0", "well_x1", "case_d + cut_over", "well_z1", "base", op="cut")
    with s.sketch("Plug well roof outline", SS._XZ, offset="-(board_y1)") as sk:
        sk.polyline([("well_x0", "well_z1 - 0.1"), ("well_x0", "well_z1"), ("well_x0 + well_rise", "well_z1 + well_rise"),
                     ("well_x1 - well_rise", "well_z1 + well_rise"), ("well_x1", "well_z1"), ("well_x1", "well_z1 - 0.1")])
    s.extrude("Plug well roof", "Plug well roof outline", "case_d + cut_over - board_y1", operation="cut", targets=["base"],
              direction="negative")
    _box(s, "Antenna column", "col_x0", "board_y1", "col_z0", "col_x1", "col_y1", "blk_z1 + 1", "base", op="cut")
    _box(s, "Cable channel", "cab_x0", "cab_y0", "cab_w", "cab_x1", "case_d + cut_over", "well_z0 + 0.1", "base", op="cut")
    _box(s, "Cable notch", "cab_x0", "cab_y0", "-cut_over", "cab_x1", "case_d + cut_over", "cab_w + 0.01", "base", op="cut")
    lip = "(cab_w - cable_mouth) / 2"
    _box(s, "Cable lip left", "cab_x0", "case_d - cable_lip_t", 0, f"cab_x0 + {lip}", "case_d", "well_z0", "base")
    _box(s, "Cable lip right", f"cab_x1 - {lip}", "case_d - cable_lip_t", 0, "cab_x1", "case_d", "well_z0", "base")


def _sen66_cradle(s: Script) -> None:
    """Two seat rails under the module and L corner ribs round it (the port side's low, under the outlet port)."""
    f0 = "wall - 0.3"
    ry0, ry1 = "sen_y0 + rail_in", "sen_y1 - rail_in"
    _box(s, "Cradle rail port", "sen_x0 + rail_in", ry0, f0, "sen_x0 + rail_in + rail_w", ry1, "sen_z0", "base")
    _box(s, "Cradle rail conn", "sen_x1 - sen_d_tol - rail_in - rail_w", ry0, f0, "sen_x1 - sen_d_tol - rail_in", ry1, "sen_z0", "base")
    top, ptop = "sen_z0 + crib_h", "sen_z0 + crib_ph"
    # the side legs, against the port face and the connector face
    _box(s, "Cradle port front", "crib_px1 - crib_t", "sen_y0", f0, "crib_px1", "sen_y0 + crib_w", ptop, "base")
    _box(s, "Cradle port rear", "crib_px1 - crib_t", "crib_pry1 - crib_w", f0, "crib_px1", "crib_pry1", ptop, "base")
    _box(s, "Cradle conn front", "crib_cx0", "sen_y0", f0, "crib_cx0 + crib_t", "sen_y0 + crib_w", top, "base")
    _box(s, "Cradle conn rear", "crib_cx0", "sen_y1 - crib_w", f0, "crib_cx0 + crib_t", "sen_y1", top, "base")
    # the end legs, against the front and the rear (inside the shortest module's depth)
    cx = ("sen_x0", "sen_x0 + crib_w"), ("sen_x0 + sen_d - sen_d_tol - crib_w", "sen_x0 + sen_d - sen_d_tol")
    for end, y0, y1 in (("front", "crib_fy1 - crib_t", "crib_fy1"), ("rear", "crib_ry0", "crib_ry0 + crib_t")):
        for side, (x0, x1) in zip(("port", "conn"), cx):
            _box(s, f"Cradle end {end} {side}", x0, y0, f0, x1, y1, top, "base")


TONGUE_HOLD = ("Tongue rail left", "Tongue rail right", "Tongue ledge front", "Tongue stop left", "Tongue stop right",
               "Tongue rib right")

# The hood prints front face down (+y up), the base floor down: nothing needs support (spec 'Parts and printing').
# Every feature hung from the hood's roof or side walls is grown from the front wall or sloped 45 deg (the old top
# ribs and prongs are gone: the base holds the board; the hood locates its top front corner from the front wall and
# its top rear corner from a fin hung from the roof, its front 45 deg); the base's features stand on its floor.
PRINT_UNSLOPED: dict = {}
# bridges (held at both ends, no cantilever), name -> span (an expression, <= 10 mm):
PRINT_BRIDGES = {
    # the button shroud's plate over the beam's pocket, its sag allowed for in shroud_y0 (hood)
    "Button shroud": "flex_w + 2 * flex_slot",
    # each locking pad's lip over its catch pocket, along y between the pad's ends (base, floor down)
    "Lock pocket left": "snap_len",
    "Lock pocket right": "snap_len",
    # the plug well's roof: 45 deg from its side walls, then flat across the antenna's way in (base); behind the
    # antenna (y > col_y1) the flat is held by the slopes' material on both sides
    "Plug well roof": "col_x1 - col_x0",
    # the board's front locator: its face clr_holes and loc_sag behind the front wall, from the foot under the intake
    # band to the head over it (both grown from the wall); its front stop is grown from the wall
    "Board front locator": "loc_head_z0 - loc_foot_z1",
    # build() adds each blind band hole's skin: a hole_d disc over the hole cut from the face (the plate side)
}


def _xz(s: Script, name: str, pts, y0: str, y1: str) -> None:
    """A section in the x-z plane (the hood's print layers) at y0, joined to the shell along +y to y1."""
    with s.sketch(f"{name} section", SS._XZ, offset=f"-({y0})") as sk:
        sk.polyline(pts)
    s.extrude(name, f"{name} section", f"({y1}) - ({y0})", operation="join", targets=["shell"], direction="negative")


def _tongue_holding(s: Script) -> None:
    """The tongue's grooves in the shell (mini B revision 2; it rides with the shell): no part flexes. It slides in
    from the hood's open back (+y to -y) until its front edge meets two stops on the front wall, clr_remove proud of
    it (fix round 1: the place the layout, the hold model and the check all use); everything is grown from the front
    wall (B prints front face down) and the rails are tied to the roof. Left: a back wall, a ledge under the left end
    (its part-free strip) and a ceiling over it, clr_align off each. Right: a ceiling over the bare top's right end and
    a back wall clr_align off its end face; no ledge (the VEML7700, on the front edge, sweeps the whole right end as it
    slides in), and its stop above the VEML7700. Under the front edge a ledge in front of every part, as far as the
    VEML7700. One crush rib (fix round 1), in the right groove by the front wall, squeezing in the layer plane: it
    presses the right end face toward the left back wall (x), its section a trapezoid with a flat land tg_rib_w wide
    (a printed point rounds off), tg_rib_i into the seated tongue, 45 deg flanks, its rear a ramp of rise tg_rib_rise.
    Both grooves open at the back, with tg_lead lead-ins round their mouths."""
    v = s.v
    ledge, z_led, ceil = "tongue_pcb0 - clr_align", "tongue_pcb0 - clr_align - tg_ledge_t", "tongue_top + clr_align"
    _box(s, "Tongue rail left", "wall - 0.3", "wall - 0.3", z_led, "tongue_x0 + tg_ledge", "tg_y1", "roof_in", "shell")
    _box(s, "Tongue groove left", "tongue_x0 - clr_align", "wall", ledge, "tongue_x0 + tg_ledge + 0.1", "tg_y1 + 1", ceil, "shell", op="cut")
    _box(s, "Tongue rail right", "tongue_x1 - tg_rceil", "wall - 0.3", ledge, "tongue_x1 + clr_align + tg_rwall_t", "tg_y1", "roof_in", "shell")
    _box(s, "Tongue groove right", "tongue_x1 - tg_rceil - 0.1", "wall", f"{ledge} - 0.1", "tongue_x1 + clr_align", "tg_y1 + 1", ceil,
         "shell", op="cut")
    _box(s, "Tongue ledge front", "wall - 0.3", "wall - 0.3", z_led, "tg_front_x1", "tg_front_y1", ledge, "shell")
    # the stops: the left one across the left groove's section, the right one above the parts (clr_align over the PCB's
    # underside), both from inside the front wall to tongue_y0
    _box(s, "Tongue stop left", "tongue_x0 - clr_align", "wall - 0.3", ledge, "tongue_x0 + tg_ledge", "tongue_y0", ceil, "shell")
    _box(s, "Tongue stop right", "tongue_x1 - tg_rceil", "wall - 0.3", "tongue_pcb0 + clr_align", "tongue_x1 + clr_align", "tongue_y0", ceil,
         "shell")
    # the mouths' lead-ins: on the left the ledge's, the ceiling's and the back wall's rear edges, on the right the
    # ceiling's and the back wall's (each a 45 deg facet facing up in the print)
    ym = v("tg_y1")
    s.chamfer("Tongue entry left", [[v("tongue_x0 + tg_ledge / 2"), ym, v(ledge)], [v("tongue_x0 + tg_ledge / 2"), ym, v(ceil)],
                                    [v("tongue_x0 - clr_align"), ym, v(f"({ledge} + {ceil}) / 2")]], "tg_lead", body="shell")
    s.chamfer("Tongue entry right", [[v("tongue_x1 - tg_rceil / 2"), ym, v(ceil)], [v("tongue_x1 + clr_align"), ym, v(f"({ledge} + {ceil}) / 2")]],
              "tg_lead", body="shell")
    # the crush rib: a trapezoid, its land tg_rib_h off the wall, its flanks 45 deg to a base 0.1 into the wall, from
    # inside the front wall to its ramp's end
    xw, lo, hi = "tongue_x1 + clr_align", "tg_rib_rz - tg_rib_w / 2", "tg_rib_rz + tg_rib_w / 2"
    _xz(s, "Tongue rib right", [(f"{xw} + 0.1", f"{lo} - tg_rib_h - 0.1"), (f"{xw} - tg_rib_h", lo), (f"{xw} - tg_rib_h", hi),
                                (f"{xw} + 0.1", f"{hi} + tg_rib_h + 0.1")], "wall - 0.3", "tg_rib_y2")
    # its ramp: behind tg_rib_y1 the land runs back to the wall at tg_rib_y2 (rise tg_rib_rise), across its whole height
    with s.sketch("Tongue rib right ramp outline", "XY", offset=f"{lo} - tg_rib_h - 0.2") as sk:
        sk.polyline([(f"{xw} - tg_rib_h - 0.1", "tg_rib_y1"), (f"{xw} - tg_rib_h", "tg_rib_y1"), (xw, "tg_rib_y2"),
                     (f"{xw} - tg_rib_h - 0.1", "tg_rib_y2 + 0.3")])
    s.extrude("Tongue rib right ramp", "Tongue rib right ramp outline", "tg_rib_w + 2 * tg_rib_h + 0.4", operation="cut", targets=["shell"])


def tongue_parts(s: Script) -> dict:
    """The tongue's parts (its underside, parts down in B) as world boxes (numbers): each part's courtyard from the
    tongue's layout (hardware/src/tongue/layout.yaml) and its footprint (hardware/kicad/lib; the 0402 capacitors'
    KiCad C_0402_1005Metric courtyard, CAP_0402), max_part_height deep under the PCB (interface.yaml)."""
    import yaml
    v = s.v
    lay = yaml.safe_load((B.REPO / "hardware" / "src" / "tongue" / "layout.yaml").read_text(encoding="utf-8"))["placement"]
    feet = {"U1": "WSON-8_L2.5-W2.5-P0.50_TI-DEJ", "U2": "LED-SMD_4P-L6.8-W2.4_VEML7700-TR",
            "J1": "CONN-SMD_4P-P1.00_SM04B-SRSS-TB-LF-SN"}
    x0, y0, z1 = v("tongue_x0"), v("tongue_y0"), v("tongue_pcb0")
    z0 = z1 - B.TONGUE["max_part_height"]
    out = {}
    for ref in ("U1", "U2", "C1", "C2", "J1"):
        at = lay[ref]["at"] if isinstance(lay[ref], dict) else lay[ref]
        x, y, rot = at
        (cx0, cy0), (cx1, cy1) = B.courtyard(feet[ref]) if ref in feet else CAP_0402
        # turned counter-clockwise as KiCad shows it (+y down): (x, y) -> (x cos + y sin, -x sin + y cos)
        cx0, cy0, cx1, cy1 = {0: (cx0, cy0, cx1, cy1), 90: (cy0, -cx1, cy1, -cx0), 180: (-cx1, -cy1, -cx0, -cy0),
                              270: (-cy1, cx0, -cy0, cx1)}[round(rot) % 360]
        out[ref] = (x0 + x + cx0, y0 + y + cy0, z0, x0 + x + cx1, y0 + y + cy1, z1)
    return out


CAP_0402 = ((-0.91, -0.46), (0.91, 0.46))     # KiCad Capacitor_SMD:C_0402_1005Metric's courtyard (hardware/src/tongue/sense.yaml)

# The crush rib's land: PETG's compressive yield, soft (aged, warm, a weak print), nominal and hard (MPa; printed PETG
# yields at about 30-55 in compression, so the crushed land carries that over its contact and no more: past it the land
# crushes), and the share of the fresh force left after stress relaxation (PETG at room temperature over months: about
# half, conservative). TONGUE_THIN: how far under nominal a tongue may be in the rib's squeeze direction (its width,
# routed): the worst hold is taken there.
RIB_SIGMA = (30.0, 40.0, 55.0)
RIB_RELAX = 0.5
TONGUE_THIN = 0.1


def tongue_hold_specs(v) -> dict:
    """The tongue's hold in its grooves (mini B revision 2, fix round 1), PETG. The crush rib's land, tg_rib_w wide with
    45 deg flanks, crushed c by the tongue's end face: its contact is (w + 2c) wide over tg_rib_l and over its ramp's
    crushed part, c / rise long (the ramp cuts the tooth back, so it is wider there and meets the face just as wide),
    and its force N = sigma x contact at the yield sigma (RIB_SIGMA). The hold against a pull
    out of the back (the Qwiic's cable) is friction at the rib and at the left back wall it presses the tongue on:
    2 mu N, mu = tan(snapfit.FRICTION_DEG); `hold_n` fresh at the nominal yield and bite, `hold_min_n` at the soft
    yield, RIB_RELAX of it, in a tongue TONGUE_THIN narrow (bite `bite_thin`). The push by hand, once the land is fully
    under the tongue: it crushes the land's section ahead, sigma (w c + c^2), and slides both faces, 2 mu N; `push_n`
    nominal, `push_max_n` at the hard yield (nominal tongue), `push_wide_n` at the hard yield in a tongue TONGUE_THIN
    wide (for information). And the holding's stiffness at the tongue (N/mm): +x the right back wall, a tg_rwall_t
    strip below the right ceiling's block, a cantilever from it to the rib's land over the groove's length (the front
    wall's hold on its front edge left out); -x the left back wall in compression; -y the stops (the front wall's) in
    compression; +z the two ceilings in compression; -z the left ledge (a cantilever from the left wall) and the front
    ledge (one from the front wall). +y is the rib's hold. `rib_give`: how far the strip under the rib (over the rib's
    length) and the left back wall give under n_rib, against the interference."""
    E = snapfit.E_PETG
    mu = math.tan(math.radians(snapfit.FRICTION_DEG))
    i, w, L, rise = v("tg_rib_i"), v("tg_rib_w"), v("tg_rib_l"), v("tg_rib_rise")
    front = lambda c: w * c + c * c                                 # noqa: E731  the land's crushed section
    contact = lambda c: (w + 2 * c) * (L + c / rise)                # noqa: E731
    lo, nom, hi = RIB_SIGMA
    n_nom = nom * contact(i)
    k_fin = lambda L_, I: 3 * E * I / L_ ** 3                       # noqa: E731
    depth = v("tg_y1 - wall")
    arm = v("tongue_top + clr_align - tg_rib_rz")          # the strip's root (the ceiling's underside) to the land
    k_x = k_fin(arm, depth * v("tg_rwall_t") ** 3 / 12)
    k_strip_rib = k_fin(arm, v("tg_rib_y2 - wall") * v("tg_rwall_t") ** 3 / 12)
    k_left = E * v("tongue_t") * v("tongue_dp") / v("tongue_x0 - clr_align - (wall - 0.3)")
    k_front = E * v("tongue_t * (tg_ledge + clr_align + tg_rceil)") / v("tongue_y0 - (wall - 0.3)")
    k_up = E * v("(tg_ledge + clr_align + tg_rceil) * tongue_dp") / v("H - wall - (tongue_top + clr_align)")
    k_ledge = k_fin(v("tongue_x0 + tg_ledge - wall"), depth * v("tg_ledge_t") ** 3 / 12)
    k_front_ledge = k_fin(v("tg_front_y1 - wall"), v("tg_front_x1 - wall") * v("tg_ledge_t") ** 3 / 12)
    return {"interference": i, "bite_thin": i - TONGUE_THIN, "n_rib": n_nom,
            "hold_n": 2 * mu * n_nom, "hold_min_n": 2 * mu * lo * contact(i - TONGUE_THIN) * RIB_RELAX,
            "push_n": nom * front(i) + 2 * mu * n_nom, "push_max_n": hi * (front(i) + 2 * mu * contact(i)),
            "push_wide_n": hi * (front(i + TONGUE_THIN) + 2 * mu * contact(i + TONGUE_THIN)),
            "+x": k_x, "-x": k_left, "-y": k_front, "+z": k_up, "-z": k_ledge + k_front_ledge,
            "rib_give": n_nom * (1 / k_strip_rib + 1 / k_left)}


def _board_rear_locator(s: Script) -> None:
    """The board's top rear corner on its parts face (mini B revision 2; the base's back-wall guide holds its bare
    face up to its top end): a fin hung from the roof right of J2's plug room (its front 45 deg from the roof down to
    its full depth, so it prints face down unsupported), and an arm out of it at the board's top end, under the bay,
    its front 45 deg in plan from the fin to its face clr_align off the parts face rl_contact forward of the rear edge
    (clear of J4 and its plug), with a prong_lead lead-in on its tip's edge toward the board."""
    with s.sketch("Board rear locator fin outline", "YZ", offset="rl_fx0") as sk:
        sk.polyline([("rl_ya", "roof_in"), ("rl_y1", "roof_in"), ("rl_y1", "rl_z0"), ("rl_yb", "rl_z0"), ("rl_ya", "H - wall")])
    s.extrude("Board rear locator fin", "Board rear locator fin outline", "rl_t", operation="join", targets=["shell"])
    with s.sketch("Board rear locator arm outline", "XY", offset="rl_z0") as sk:
        sk.polyline([("rl_x0", "rl_ay0"), ("rl_fx0 + 0.1", "rl_yb"), ("rl_fx0 + 0.1", "rl_y1"), ("rl_x0", "rl_y1")])
    s.extrude("Board rear locator arm", "Board rear locator arm outline", "rl_z1 - rl_z0", operation="join", targets=["shell"])
    v = s.v
    s.chamfer("Board rear locator lead", [[v("rl_x0"), v("(board_y1 + rl_y1) / 2"), v("rl_z0")]], "prong_lead", body="shell")


def button_shroud_specs(v) -> dict:
    """The shroud plate's clearance to the beam (its front at shroud_y0, a bridge that may sag shroud_sag toward
    it): at the rod and at the beam's free end, at the switch bottoming (flex_gap + sw_travel at the rod) and at the
    hard stop (flex_stop), sag taken off; and the leak, the ring round the rod in its hole."""
    lf = 1 + 1.5 * v("(rod_d / 2 + 0.5) / flex_len")
    face = v("shroud_y0 - shroud_sag - flex_t")
    out = {}
    for tag, d in (("bottom", v("flex_gap + sw_travel")), ("stop", v("flex_stop"))):
        out[f"rod_{tag}"] = face - d
        out[f"free_{tag}"] = face - d * lf
    out["leak_mm2"] = math.pi / 4 * (v("shroud_hole_d") ** 2 - v("rod_d") ** 2)
    return out


def _button_shroud(s: Script) -> None:
    """The button's slot sealed from the inside: a plate over the beam's U slot (shroud_m round it, joined into the
    wall), its front shroud_y0 (clr_align and a bridge's sag behind the beam at its largest excursion), shroud_t
    thick in front of the board's front slot and shroud_thick either side, with the rod through a hole shroud_hole_d
    across (the rod rejoined whole through it)."""
    x0, x1, z0, z1 = "sw_x - flex_len", "sw_x + rod_d / 2 + 0.5 + flex_slot", "sw_z - flex_w / 2 - flex_slot", "sw_z + flex_w / 2 + flex_slot"
    X0, X1, Z0, Z1 = f"{x0} - shroud_m", f"{x1} + shroud_m", f"{z0} - shroud_m", f"{z1} + shroud_m"
    _box(s, "Button shroud", X0, "shroud_y0", Z0, X1, "shroud_y0 + shroud_t", Z1, "shell")
    for side, a, b in (("left", X0, "slot_lx0 - clr_align"), ("right", "board_x1", X1)):
        _box(s, f"Button shroud thick {side}", a, "shroud_y0 + shroud_t - 0.1", "board_z0 + clr_align", b, "shroud_y0 + shroud_thick", Z1, "shell")
    # the hole: a disc cut through the plate and on past the rod's tip (no piece of the rod left loose), then the
    # rod rejoined whole from its root in the beam (as face_flexure's "Pad rod")
    s.cylinder("Button shroud rod hole", ["sw_x", "shroud_y0 - 0.1", "sw_z"], "shroud_hole_d", "y_pad + 0.1 - (shroud_y0 - 0.1)",
               axis="Y", operation="cut", targets=["shell"])
    s.cylinder("Pad rod rejoined", ["sw_x", "flex_t - 0.3", "sw_z"], "rod_d", "(y_pad) - (flex_t - 0.3)", axis="Y",
               operation="join", targets=["shell"])


def params(s: Script) -> None:
    """Every parameter B's build reads, before its first feature (the holder test print takes them all)."""
    SS.form_params(s, over={"r_plan": (SLB1.FORM["r_plan"], f"{LAY_NOTE}: plan radius (spec 'Form', mini B revision 1; shape_layout_b1.FORM)"),
                            "r_top": (SLB1.FORM["r_top"], f"{LAY_NOTE}: top-edge radius (spec 'Form', mini B revision 1; shape_layout_b1.FORM)")})
    HB.hood_params(s)
    HB._set(s, "plate_bevel", 0.6, "mini B revision 2: the 45 deg facet a front round ends in, 0.6 high at the plate "
            "(spec 'Front rim': 0.4-0.6, 1.0 before), so the rim reads as a round; the shell's offset shortens it by "
            "wall tan(22.5 deg) inside, so below 0.53 the shell fails (0.5 did); hood_base's 1.0 stays for the others")
    HB.channel_params(s)
    _layout_params(s)
    _board_params(s)
    _holding_params(s)
    HB.grip_params(s)
    _band_params(s)
    _well_params(s)
    _lock_params(s)


def build() -> Script:
    s = Script(DESIGN)
    params(s)
    HB.hood_and_lbase(s, "W", "D", "H")
    # the light frame behind the face (the windows' surround and the divider between them), then the windows
    s.box("Light frame", ["win_x0 - frame_m", "wall - 0.3", "win_pm_z0 - frame_m"],
          ["win_h + 2 * frame_m", "win_y_back - wall + 0.3", "win_co2_z0 + win_len - win_pm_z0 + 2 * frame_m"], operation="join", targets=["shell"])
    _board_holding(s)
    _board_channel(s)
    _sen66_cradle(s)
    _tongue_holding(s)
    _board_rear_locator(s)
    SS.clear_window(s, "co2", "win_x0", "win_co2_z0", "win_len", "win_h", "win_y_back", vertical=True)
    SS.clear_window(s, "pm", "win_x0", "win_pm_z0", "win_len", "win_h", "win_y_back", vertical=True)
    SS.face_flexure(s, "sw_x", "sw_z", "y_pad", along="x")
    _button_shroud(s)
    HB.inlay_labels(s, [("CO2", "lab_co2_x", "lab_co2_z"), ("PM2.5", "lab_pm_x", "lab_pm_z")])
    s.cylinder("VEML window", ["veml_x", "-wall / 2", "veml_z"], "veml_d", "wall + 1", axis="Y", operation="cut", targets=["shell"])
    for side in SIDES:
        HB.lock_snap(s, side, "lock_at", "lock_z")
    _band_holes(s)
    _well(s)                    # last: its cuts (the antenna's way in) come after every join that reaches them
    return s


# --- the check's inputs (shape_study_check) ----------------------------------------------------------

def _rows(rot, t):
    return [[*rot[i], t[i]] for i in range(3)]


def placements(s: Script | None = None) -> list[dict]:
    """insert_design steps for the references, posed as the layout poses them (rigid, det +1), by the parameters."""
    lay = LAYOUT
    return [
        {"path": REF / "sen66.sc", "matrix": _rows(lay.sen_rot, ["sen_x0", "sen_y0", "sen_top"])},
        {"path": REF / "airq-tongue.sc", "matrix": _rows(lay.tongue_rot, ["tongue_x0", "tongue_y0", "tongue_top"])},
        {"path": REF / "airq-main.sc", "matrix": _rows(lay.board_rot, ["board_x0", "board_y1", "board_z1"])},
    ]


REFS = ("ref_sen66", "ref_tongue", "ref_main")
# each plug keep-out mates with a connector of one reference (it may meet that one). Not ko_plug_side: the side-angle
# plug's envelope starts at J1's mouth and stays out of J1 (its face touches), so the check holds it to ref_main too
PLUG_REFS = {"ko_plug_j2": "ref_main", "ko_plug_j4": "ref_main", "ko_usb_plug": "ref_main", "ko_plug_sen66": "ref_sen66",
             "ko_plug_tongue": "ref_tongue"}


def keepouts(s: Script) -> list[dict]:
    """The plugs' rooms (shape_layout.keepouts) and the cables' runs (shape_layout's paths, a square of the cable's
    diameter round each segment, past its ends by the radius), plus the slack bay, as `ko_*` boxes; and the USB-C
    cable's: the side-angle plug's envelope in its well (`ko_plug_side`: the well less clr_remove round it, out to
    the back face) and the cable's run down the channel and through the notch (`ko_cable_<i>`: Task 1's cable_path,
    in front of the lips, and `ko_cable_<i>_mouth` between them: the lips keep cable_d - 0.4 of the mouth)."""
    import shape_study_check as C
    ko = SL.keepouts(LAYOUT)
    out = [C.box(f"ko_{k}", *ko[k]) for k in ("plug_j2", "plug_j4", "plug_sen66", "plug_tongue")]
    out.append(C.box("ko_usb_plug", *ko["usb_plug"]))
    d = {"gh": SL._gh_d(), "qwiic": SL._qw_d()}
    for name, pts in LAYOUT.paths:
        r = d[name] / 2
        for i, (a, b) in enumerate(zip(pts, pts[1:]), 1):
            lo = [min(a[k], b[k]) - r for k in range(3)]
            hi = [max(a[k], b[k]) + r for k in range(3)]
            out.append(C.box(f"ko_{name}_{i}", *lo, *hi))
    out.append(C.box("ko_bay", "bay_x0", "bay_y0", "bay_z0", "bay_x1", "bay_y1", "bay_z1"))
    out.append(C.box("ko_plug_side", "well_x0 + clr_remove", "board_y1", "well_z0 + clr_remove", "well_x1 - clr_remove", "case_d",
                     "well_z1 - clr_remove"))
    lip = "(cab_w - cable_mouth) / 2"
    for i, b in enumerate(SLB1.cable_path(LAYOUT), 1):
        out.append(C.box(f"ko_cable_{i}", b[0], b[1], b[2], b[3], "case_d - cable_lip_t", b[5]))
        out.append(C.box(f"ko_cable_{i}_mouth", f"cab_x0 + {lip}", "case_d - cable_lip_t", b[2], f"cab_x1 - {lip}", "case_d", b[5]))
    return out


def flex_probes(s: Script) -> list[dict]:
    """The locking tabs' flex rooms (`hood_base.lock_flex_room`) as probe boxes `flex_left`, `flex_right`: the check
    keeps every body out of them."""
    import shape_study_check as C
    return [C.box(f"flex_{side}", *HB.lock_flex_room(s, side, "lock_at", "lock_z")) for side in SIDES]


def snap_rides(s: Script) -> tuple[list[tuple[float, ...]], float]:
    """Where the locking catches ride over their pads on the hood's way on (shape_study_check; the joint test's
    region and bound): per side (numbers) the catch's length over the pad, from the catch's inner face to the pad's
    back, from the floor to the pad's top; and the most a raised hood may overlap the base there, per side the catch's
    lock_d bite over its height and lead-in along snap_len."""
    v = s.v
    regions = []
    for side in SIDES:
        g = HB._lock(side, "lock_at", "lock_z")
        o0, o1 = v(g["o_ti"]) - 0.01, v(f"({g['o_pf']}) + wall")
        x0, x1 = (o0, o1) if side == "left" else (v("case_w") - o1, v("case_w") - o0)
        regions.append((x0, v(g["y_c"]) - 0.01, v("wall - 0.3"), x1, v(g["y_f"]) + 0.01, v("lock_z + clr_snap + lock_h") + 0.01))
    return regions, len(SIDES) * v("snap_len * lock_d * (lock_h + lock_d + clr_snap)")


def board_bites(s: Script) -> tuple[list[tuple[float, ...]], float]:
    """Where the board (going in, or at rest) may meet the base (shape_study_check): the grip's bump in the nominal
    board, centred in the grip's slot_gap. It reaches detent_h plus the board's play to the wall into its bare face
    (the joint's test puts the board against the wall: detent_h), over the grip's width, so a 45 deg ridge of at most
    that bite squared times grip_w. (x0, y0, z0, x1, y1, z1) numbers per bite, and the bound per bite."""
    v = s.v
    c = HB._grip("board_x0", "board_z0")
    bite = v(c["bump_h"]) - v("clr_align")
    zb = v(c["z_bump"])
    return [(v("board_x0"), v("grip_y0"), zb - bite, v("board_x0") + bite, v("grip_y1"), zb + bite)], bite * bite * v("grip_w")


OPENINGS_IN = ("shell", "base")       # the openings are in the hood and in the base (the rear band, USB-C, the back's slabs)


def opening_probes(s: Script) -> list[tuple[dict, str, str | None, str]]:
    """(probe, kind, expected open area expression or None, depth expression) per opening: a box over the opening
    through `depth` of the wall (op_intake_<i>, op_outlet_<i>, op_usb, op_veml). Open area = (volume - overlap with
    the hood and the base, OPENINGS_IN) / depth. The hole fields' expected area is the hole count's (the tests); the
    USB-C and light windows' is their section. The front's probe spans only the wall's inner blind_skin, which the
    blind holes keep: it counts the open holes (in_holes)."""
    import shape_study_check as C
    out = []
    for kind, face, (u0, u1, z0, z1) in fields(s):
        i = sum(1 for _, k, _, _ in out if k == kind) + 1
        x0, y0, x1, y1 = {"front": (u0, "wall - blind_skin", u1, "wall"), "rear": (u0, "case_d - wall", u1, "case_d"),
                          "left": (0, u0, "wall", u1), "right": ("case_w - wall", u0, "case_w", u1)}[face]
        depth = "blind_skin" if face == "front" else "wall"
        out.append((C.box(f"op_{kind}_{i}", x0, y0, z0, x1, y1, z1), kind, None, depth))
    # J1's opening lies inside the plug well, which opens through the back face (spec 'USB-C and cable'): the opening
    # at the back is the well's mouth, its section and its roof's (a trapezoid well_rise high, 45 deg sides). The probe:
    # 0.5 round it except below (the cable channel's mouth starts there), through the wall's depth as before
    out.append((C.box("op_usb", "well_x0 - 0.5", "case_d - wall", "well_z0", "well_x1 + 0.5", "case_d - usb_chamfer - 0.05",
                      "well_z1 + well_rise + 0.5"), "usb",
                "(well_x1 - well_x0) * (well_z1 - well_z0) + (well_x1 - well_x0 - well_rise) * well_rise", "wall - usb_chamfer - 0.05"))
    out.append((C.box("op_veml", "veml_x - veml_d / 2 - 0.5", 0, "veml_z - veml_d / 2 - 0.5", "veml_x + veml_d / 2 + 0.5", "wall",
                      "veml_z + veml_d / 2 + 0.5"), "veml", "3.141592653589793 * veml_d * veml_d / 4", "wall"))
    return out


def low_probes(s: Script) -> list:
    """Nothing opens below the 10 mm rule: a slab over each wall's thickness, from over the bed chamfer at the
    skirt's foot to open_min, on the walls' flats (r_plan in from the corners). Over the button's U slot (SW1's axis
    is under 10) the front's slab is the wall under the slot and a layer through the shroud's plate (behind the wall)
    from there up over its rod hole: open in it only that hole's ring round the rod (its expected area, the check's
    gate). The back's slabs start over the back wall's foot bevel (2 reveal). They are split at the cable's channel:
    between them a layer through the lips' depth over the channel's width, open in it only the mouth the lips leave
    (the cable's route, the notch through the foot under it; its expected area cable_mouth over the slab's height).
    The back's U seam (groove_play between the hood's frame and the back wall, through the tongue and groove) has a
    slab of its own each side, `low_rear_seam_<l|r>`, so the check names it: the assembly joint, not a vent,
    exempt by name and capped in the tests (controller ruling, Task 5)."""
    import shape_study_check as C
    z0, z1 = "reveal + bed_chamfer", "open_min"
    fx0, fx1 = "sw_x - flex_len", "sw_x + rod_d / 2 + 0.5 + flex_slot"
    ring = "3.141592653589793 / 4 * (shroud_hole_d * shroud_hole_d - rod_d * rod_d)"
    sz0 = "sw_z - flex_w / 2 - flex_slot"
    under = C.box("low_front_under", fx0, 0, z0, fx1, "wall", sz0)
    seal = C.box("low_front_seal", fx0, "shroud_y0 + 0.05", f"{sz0} - shroud_m", fx1, "shroud_y0 + shroud_t - 0.05", "sw_z + shroud_hole_d / 2 + 0.1")
    # the back: over the back wall's foot (a 45 deg reveal up to 2 reveal, hood_base._back_wall); each side's seam (the
    # frame's edge, groove_play, the panel's edge) in a slab of its own, 0.5 into the panel
    r0, (px0, px1, _, _) = "2 * reveal", HB.panel_exprs()
    cable = C.box("low_rear_cable", "cab_x0", "case_d - cable_lip_t + 0.05", r0, "cab_x1", "case_d - 0.05", z1)
    return [C.box("low_front_l", "r_plan", 0, z0, fx0, "wall", z1),
            under, (seal, ring, "shroud_t - 0.1"),
            C.box("low_front_r", fx1, 0, z0, "case_w - r_plan", "wall", z1),
            C.box("low_rear_seam_l", "r_plan", "case_d - wall", r0, f"{px0} + 0.5", "case_d", z1),
            C.box("low_rear_l", f"{px0} + 0.5", "case_d - wall", r0, "cab_x0", "case_d", z1),
            (cable, f"cable_mouth * ({z1} - {r0})", "cable_lip_t - 0.1"),
            C.box("low_rear_r", "cab_x1", "case_d - wall", r0, f"{px1} - 0.5", "case_d", z1),
            C.box("low_rear_seam_r", f"{px1} - 0.5", "case_d - wall", r0, "case_w - r_plan", "case_d", z1),
            C.box("low_left", 0, "r_plan", z0, "wall", "case_d - r_plan", z1),
            C.box("low_right", "case_w - wall", "r_plan", z0, "case_w", "case_d - r_plan", z1)]


def board_column(s: Script) -> list[dict]:
    """The board's way in: its section (thickness x depth) from where it rests, on the slots' seats, to over the case
    (it slides down its channels; no pins through its holes here)."""
    import shape_study_check as C
    return [C.box("board_in", "board_x0", "board_y0", "board_z0", "board_x1", "board_y1", "case_h + 5")]


def extremes(s: Script) -> list[dict]:
    """The SEN66 at the ends of its depth tolerance, its port face the datum (depth runs along +x here): the body
    21.8 and 20.8 deep and the plug with the 21.8 module's connector face (the layout's plug room moved sen_d_tol)."""
    import shape_study_check as C
    ko = SL.keepouts(LAYOUT)["plug_sen66"]
    out = []
    for tag, dx in (("max", "+ sen_d_tol"), ("min", "- sen_d_tol")):
        out.append(C.box(f"ext_{tag}_body", "sen_x0", "sen_y0", "sen_z0 + 0.01", f"sen_x0 + sen_d {dx}", "sen_y1", "sen_top"))
    out.append(C.box("ext_max_plug", f"{ko[0]} + sen_d_tol", ko[1], ko[2], f"{ko[3]} + sen_d_tol", ko[4], ko[5]))
    return out


RIDES_WITH_SHELL = ("ref_tongue",)          # the tongue sits in the shell's grooves and comes down with it


def rider_box(s: Script, ref: str) -> tuple:
    """The envelope of a part that rides with the shell (shape_study_check): the tongue with its parts."""
    if ref != "ref_tongue":
        raise ValueError(ref)
    return tuple(_r(c) for c in SL.part_boxes(LAYOUT)["tongue"])


def rider_bites(s: Script) -> tuple[list[tuple[float, ...]], float]:
    """Where the shell may meet the tongue at rest by design (shape_study_check): its crush rib's land in the nominal
    tongue (the layout's, clr_align off every face), d = clr_align + tg_rib_i deep into its right end face. Its region
    (x0, y0, z0, x1, y1, z1) as numbers, and the bound: the crushed trapezoid's section (w d + d^2) over tg_rib_l, and
    over the ramp, where the tooth is cut back by d - u and so widened by 2 (d - u) at a bite u, ((w + 2d) u - u^2)
    integrated: ((w + 2d) d^2 / 2 - d^3 / 3) / rise."""
    v = s.v
    d, w, rise = v("clr_align + tg_rib_i"), v("tg_rib_w"), v("tg_rib_rise")
    y0, y1 = v("tongue_y0"), v("tg_rib_y1") + d / rise
    z0, z1 = v("tg_rib_rz") - w / 2 - d, v("tg_rib_rz") + w / 2 + d
    region = (v("tongue_x1") - d, y0, z0, v("tongue_x1"), y1, z1)
    bound = (w * d + d * d) * v("tg_rib_y1 - tongue_y0") + ((w + 2 * d) * d * d / 2 - d ** 3 / 3) / rise
    return [region], bound


def antenna_probe(s: Script) -> dict:
    import shape_study_check as C
    return C.box("cl_antenna", *SL.part_boxes(LAYOUT)["antenna"])
