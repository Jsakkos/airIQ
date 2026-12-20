"""airq-mini-b: the airQ mini shape study's model B, the upright slab (docs/superpowers/specs/2026-12-17-mini-shape-study-design.md),
revision 1: the hood and the L-base (docs/superpowers/specs/2026-12-19-mini-b-revision-design.md).

`shape_layout_b1.layout_b1` (Task 1): `layout_b`'s poses (b-down-side) in a case 5 mm wider toward J1 and deep enough
that the side-angle USB-C plug's envelope ends flush with the back face. The main board stands on edge (its plane
y-z, front edge forward, the antenna end down, its parts toward +x); the SEN66 stands beside its bare face, inlet end
up, its ports to the left wall (a 4 mm plenum); the tongue lies flat over the SEN66, parts down, its VEML7700 0.45
behind the front wall.

The form is `hood_base`'s (Task 2): the hood (body `shell`: front, top, left and right walls, a return frame round the
back) and the L-shaped base (body `base`: foot, floor, rim and the back wall in the frame's grooves), r_plan 6 and
r_top 4, the plate-side rounds ending in 45 deg bevels. The hood prints front face down, the base floor down, and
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
bridge from a foot under the band to a head over it), the board's front stop grown from the wall. The front holes a
part, the tongue's fins or that stop face within clr_holes are cut blind (a blind_skin skin inside); only the open ones count. The SEN66 stands on two rails in a cradle
of corner ribs; the tongue clips into the hood and rides with it (the check's RIDES_WITH_SHELL), as before.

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
    # labels on the windows' -x side (label_h and label_sub_h are hood_base's: strokes >= 0.8)
    p("label_sub_drop", 1.0, "the subscript's baseline under the label's baseline")
    p("label_sub_gap", 0.4, "gap between the label's O and its subscript")
    p("label_co_w", "2.04 * label_h", "width of 'CO' in the built-in font (measured: 2.04 x the cap height)")
    p("label_sub_w", "0.664 * label_sub_h", "width of the subscript '2' in the built-in font (measured: 0.664 x its cap height)")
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
    p("crib_h", 5.0, "SEN66 cradle ribs: height over the module's bottom")
    p("crib_ph", 4.0, "SEN66 cradle: the port side's ribs' height over the module's bottom (under the outlet port)")
    p("crib_px1", "sen_x0 - clr_align", "derived: the port side's ribs' inner face")
    p("crib_cx0", "sen_x0 + sen_d + sen_d_tol + clr_align", "derived: the connector side's ribs' inner face, clr_align beyond a 21.8 deep module (port face the datum)")
    p("crib_fy1", "sen_y0 - clr_align", "derived: the front ribs' inner face")
    p("crib_ry0", "sen_y1 + clr_align", "derived: the rear ribs' inner face")
    p("crib_pry1", "sen_y1", "derived: the port side's rear rib ends at the module's rear (the left locking snap lies between the port side's ribs)")
    p("rail_w", 2.0, "SEN66 seat rails: width")
    p("rail_in", 2.0, "SEN66 seat rails: inset from the module's faces (inside a 20.8 deep module)")
    # the tongue's clip (shell)
    p("tongue_pcb0", "tongue_top - tongue_t", "derived: the tongue's PCB underside (its parts below)")
    p("tg_ledge", 1.4, "tongue clip: the left groove's ledge under the tongue's left end (its part-free strip, short of the HDC3022 island's slot at 1.5)")
    p("tg_ledge_t", 1.0, "tongue clip: the left ledge's and the hook's thickness")
    p("tg_mouth", 0.5, "tongue clip: lead-in on the left ledge's mouth (the tongue goes in tilted: the groove's height takes it over tg_ledge - tg_mouth)")
    p("tg_hook", 0.8, "tongue clip: the hook's reach under the tongue's right end (its part-free strip behind the VEML7700)")
    p("tg_clip_t", 1.2, "tongue clip: the clip fin's thickness (x; it flexes in x)")
    p("tg_clip_h", 2.4, "tongue clip: the clip fin's height (z), from the hook's underside")
    p("tg_hook_y0", "tongue_y1 - 3", "derived: the hook's front: 3 long at the fin's free end (the fin bends most at the hook's front)")
    p("tg_ramp", 0.8, "tongue clip: the hook's lead-in chamfer, the whole reach (the right end swings up past it)")
    p("tg_top_x0", "veml_x - veml_d / 2", "derived: the top fin's left face, over the light window")
    p("tg_top_x1", "veml_x + veml_d / 2", "derived: the top fin's right face")
    p("tg_top_y1", "tongue_y0 + 10", "derived: the top fin's rear end")
    p("tlip_t", 1.2, "tongue clip: the left groove's closed rear end (the +y stop), its thickness")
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
        (v("lab_co2_x") - co_w / 2, v("lab_co2_x") + co_w / 2, v("lab_co2_z - label_sub_drop") - LABEL_OVERSHOOT,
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


TONGUE_HOLD = ("Tongue rail left", "Tongue clip fin", "Tongue clip hook", "Tongue top fin")

# The hood prints front face down (+y up), the base floor down: nothing needs support (spec 'Parts and printing').
# Every feature hung from the hood's roof or side walls is grown from the front wall or sloped 45 deg (the old top
# ribs and prongs are gone: the base holds the board, the hood only locates its top front corner from the front
# wall); the base's features stand on its floor.
PRINT_UNSLOPED: dict = {}
# bridges (held at both ends, no cantilever), name -> span (an expression, <= 10 mm):
PRINT_BRIDGES = {
    # the left tongue groove's closed rear end, across the groove's height (hood)
    "Tongue groove left": "tongue_t + 2 * clr_align",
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


def _tongue_holding(s: Script) -> None:
    """The tongue's clip in the shell (it comes down with it), everything grown from the front wall (B prints
    front-face down): on the left a rail with a groove the tongue's left end slides into (ledge under with a lead-in
    on its mouth, rail over, back wall clr_align off its end, closed clr_align behind its rear edge); on the right a
    fin along y off its right edge (flexing in x) with a hook under its right end at the fin's free end (the right
    end swings up past the hook's lead-in); over its right part a top fin in the intake fields' gap. The front wall
    is the -y stop, clr_remove off its front edge."""
    v = s.v
    pcb0, z_hook = "tongue_pcb0 - clr_align", "tongue_pcb0 - clr_align - tg_ledge_t"
    _box(s, "Tongue rail left", "wall - 0.3", "wall - 0.3", z_hook, "tongue_x0 + tg_ledge", "tongue_y1 + clr_align + tlip_t", "roof_in", "shell")
    _box(s, "Tongue groove left", "tongue_x0 - clr_align", "wall", pcb0, "tongue_x0 + tg_ledge + 0.1", "tongue_y1 + clr_align",
         "tongue_top + clr_align", "shell", op="cut")
    s.chamfer("Tongue groove mouth", [[v("tongue_x0 + tg_ledge"), v("(wall + tongue_y1) / 2"), v(pcb0)]], "tg_mouth", body="shell")
    _box(s, "Tongue clip fin", "tongue_x1 + clr_align", "wall - 0.3", z_hook, "tongue_x1 + clr_align + tg_clip_t", "tongue_y1",
         f"{z_hook} + tg_clip_h", "shell")
    _box(s, "Tongue clip hook", "tongue_x1 - tg_hook", "tg_hook_y0", z_hook, "tongue_x1 + clr_align + 0.3", "tongue_y1", pcb0, "shell")
    # the hook's front sloped 45 degrees in plan (it grows out of the fin), then its lead-in under the tongue's edge
    s.chamfer("Tongue clip hook front", [[v("tongue_x1 - tg_hook"), v("tg_hook_y0"), v(f"({z_hook} + {pcb0}) / 2")]], "tg_hook", body="shell")
    s.chamfer("Tongue clip hook lead", [[v("tongue_x1 - tg_hook"), v("tongue_y1 - 0.5"), v(z_hook)]], "tg_ramp", body="shell")
    _box(s, "Tongue top fin", "tg_top_x0", "wall - 0.3", "tongue_top + clr_align", "tg_top_x1", "tg_top_y1", "roof_in", "shell")


def tongue_hold_specs(v) -> dict:
    """The tongue clip's stiffness at the tongue (N/mm) in each direction, PETG (snapfit.E_PETG), and its fit.
    +x the clip fin, a cantilever along y from the front wall (tg_clip_t thick, tg_clip_h high) loaded at the hook's
    middle (the tongue's edge bears along it: conservative); -x the groove's back wall in compression; +y the
    groove's closed rear end in compression; -y the front wall in compression (clr_remove off the tongue); +z the
    groove's ceiling and the top fin (both joined to the roof) in compression; -z the left ledge (a cantilever from
    the left wall) and the hook (the fin bent in z).
    The clip: the hook must clear the tongue's edge by tg_hook + clr_align, bending the fin most at the hook's front:
    `clip_strain` = 1.5 t d / L^2 there; `clip_lateral_n` the fin's lateral force at that deflection; `clip_push_n`
    the hand's push on the tongue's right end to drive it up the 45 degree ramp, mu = tan(snapfit.FRICTION_DEG).
    The insertion: the tongue goes in tilted `tilt_deg` (its right end under the hook's underside while its left end
    is in the groove), so the groove must be t / cos + (tg_ledge - tg_mouth) tan high (`groove_need`)."""
    E = snapfit.E_PETG
    mu = math.tan(math.radians(snapfit.FRICTION_DEG))
    t, h = v("tg_clip_t"), v("tg_clip_h")
    L_front = v("tg_hook_y0 - wall")
    L_mid = v("(tg_hook_y0 + tongue_y1) / 2 - wall")
    d = v("tg_hook + clr_align")
    k_fin = lambda L, I: 3 * E * I / L ** 3                    # noqa: E731
    k_x = k_fin(L_mid, h * t ** 3 / 12)
    lateral = k_fin(L_front, h * t ** 3 / 12) * d
    depth = v("tongue_y1 - tongue_y0")
    k_left = E * v("tongue_t") * depth / v("tongue_x0 - clr_align - (wall - 0.3)")
    k_rear = E * v("(tongue_t + 2 * clr_align) * (tg_ledge + clr_align)") / v("tlip_t")
    k_front = E * v("tongue_t * (tongue_x1 - tongue_x0)") / v("wall")
    roof = v("H - wall")
    k_up = E * (v("tg_ledge") * depth + v("(tg_top_x1 - tg_top_x0) * (tg_top_y1 - tongue_y0)")) / (roof - v("tongue_top + clr_align"))
    L_ledge = v("tongue_x0 + tg_ledge - tg_mouth - wall")
    k_ledge = k_fin(L_ledge, v("tongue_y1 + clr_align - wall") * v("tg_ledge_t") ** 3 / 12)
    k_hook = k_fin(L_mid, t * h ** 3 / 12)
    lift = v("tongue_top + clr_align - (tongue_pcb0 - clr_align - tg_ledge_t)")
    tilt = math.asin(lift / v("tongue_x1 - tongue_x0"))
    need = v("tongue_t") / math.cos(tilt) + v("tg_ledge - tg_mouth") * math.tan(tilt)
    groove = v("tongue_t + 2 * clr_align")
    return {"+x": k_x, "-x": k_left, "+y": k_rear, "-y": k_front, "+z": k_up, "-z": k_ledge + k_hook,
            "clip_strain": snapfit.strain(t, d, L_front), "clip_lateral_n": lateral,
            "clip_push_n": lateral * (1 + mu) / (1 - mu), "tilt_deg": math.degrees(tilt),
            "groove_need": need, "groove_margin": groove - need}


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


def build() -> Script:
    s = Script(DESIGN)
    SS.form_params(s, over={"r_plan": (SLB1.FORM["r_plan"], f"{LAY_NOTE}: plan radius (spec 'Form', mini B revision 1; shape_layout_b1.FORM)"),
                            "r_top": (SLB1.FORM["r_top"], f"{LAY_NOTE}: top-edge radius (spec 'Form', mini B revision 1; shape_layout_b1.FORM)")})
    HB.hood_params(s)
    HB.channel_params(s)
    _layout_params(s)
    _board_params(s)
    _holding_params(s)
    HB.grip_params(s)
    _band_params(s)
    _well_params(s)
    _lock_params(s)
    HB.hood_and_lbase(s, "W", "D", "H")
    # the light frame behind the face (the windows' surround and the divider between them), then the windows
    s.box("Light frame", ["win_x0 - frame_m", "wall - 0.3", "win_pm_z0 - frame_m"],
          ["win_h + 2 * frame_m", "win_y_back - wall + 0.3", "win_co2_z0 + win_len - win_pm_z0 + 2 * frame_m"], operation="join", targets=["shell"])
    _board_holding(s)
    _board_channel(s)
    _sen66_cradle(s)
    _tongue_holding(s)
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


RIDES_WITH_SHELL = ("ref_tongue",)          # the tongue clips into the shell and comes down with it


def rider_box(s: Script, ref: str) -> tuple:
    """The envelope of a part that rides with the shell (shape_study_check): the tongue with its parts."""
    if ref != "ref_tongue":
        raise ValueError(ref)
    return tuple(_r(c) for c in SL.part_boxes(LAYOUT)["tongue"])


def antenna_probe(s: Script) -> dict:
    import shape_study_check as C
    return C.box("cl_antenna", *SL.part_boxes(LAYOUT)["antenna"])
