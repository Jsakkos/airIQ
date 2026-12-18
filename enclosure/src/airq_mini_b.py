"""airq-mini-b: the airQ mini shape study's model B, the upright slab (docs/superpowers/specs/2026-12-17-mini-shape-study-design.md).

`shape_layout.layout_b` (b-down-side): the main board stands on edge (its plane y-z, front edge forward, the antenna
end down, its parts toward +x); the SEN66 stands beside its bare face, inlet end up, its ports to the left wall (a
4 mm plenum); the tongue lies flat over the SEN66, parts down, its VEML7700 0.45 behind the front wall. The form is
`shape_study`'s: a rounded block shelled from below on a base with a reveal; the hand snap on the left and right
walls (shell tabs, moved toward the rear so the left one keeps off the SEN66's outlet); two vertical clear PETG
windows on the front at the LEDs, the labels on their -x side; the flexure button on SW1, its beam along x under the
PM window; the intake hole field on the front, the outlet on the left wall and the rear; the USB-C opening on J1
(turned with the board); the light sensor's round window.

Holding: the board stands in two vertical channels in base ribs (board_t + 2 clr_align wide) that hold its front and
rear edges low, under its parts (a tall lip on the bare face, a low toe on the parts' face, a stop beyond each
edge), resting on their seats; the shell's top ribs stop clr_align over its top end, with prongs either side. The
SEN66 stands on two rails in a cradle of corner ribs (clr_align round it, its port face the datum; the port side's
ribs under the outlet port). The tongue rests on two base posts under its part-free front strip, caged by the
shell: stubs clr_align over its top and lips clr_align beyond its left, right and rear edges. The cables' spare
lies in the layout's bay over the board's top end, round J2's and J4's plugs (the check's `ko_bay`).

Every position comes from the layout (comment "shape_layout.layout_b") or from interface.yaml (the board), as
parameters; `placements` puts the references where the layout does. The check is `shape_study_check`.
"""
from __future__ import annotations

from pathlib import Path

import board_sources as B
import shape_layout as SL
import shape_study as SS
from sclib import Script

DESIGN = "airq-mini-b"
OUTPUT = "airq-mini-b.sc"
LAYOUT = SL.layout_b()
REF = Path(__file__).resolve().parents[1] / "reference"
LAY_NOTE = "shape_layout.layout_b"

# print orientation (encbuild.print_exports), as model A: the shell face down on the textured plate, the windows with
# it (their job is the shell's, kept in place), the base as built (its floor on the bed)
PRINT_PARTS = {
    "shell": {"turns": [("x", 90)]},
    "window_co2": {"turns": [("x", 90)], "ref": "shell"},
    "window_pm": {"turns": [("x", 90)], "ref": "shell"},
    "base": {"turns": []},
}
EXPORTS = [f"export/{DESIGN}-{part}.{ext}" for part in PRINT_PARTS for ext in ("3mf", "step")]

LABEL_OVERSHOOT = 0.1     # the built-in font's round glyphs pass the baseline and the cap height by 0.07 (measured)


def _r(x: float) -> float:
    return round(x, 4)


# --- parameters -----------------------------------------------------------------------------------

def _layout_params(s: Script) -> None:
    lay, p = LAYOUT, s.param
    p("W", _r(lay.W), f"{LAY_NOTE}: case width (x)")
    p("D", _r(lay.D), f"{LAY_NOTE}: case depth (y, front face to rear)")
    p("H", _r(lay.H), f"{LAY_NOTE}: case height (z, shelf to top)")
    m = B.MAIN
    p("board_w", m["outline"][0], "main board length along its X: vertical here (interface.yaml mechanical.main.outline)")
    p("board_d", m["outline"][1], "main board depth along y (interface.yaml mechanical.main.outline)")
    p("board_t", m["thickness"], "main board thickness, along x here (interface.yaml mechanical.main)")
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
    p("sen_z0", _r(lay.sen_at[2] - S["L"]), f"{LAY_NOTE}: SEN66 bottom (its outlet end), clr_align over the rim and the snap pads")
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
    p("snap_mid", _r(lay.snap_at), f"{LAY_NOTE}: the hand snap's centre along the side walls (toward the rear: its tabs end clr_remove short of the base's pocket, off the SEN66's outlet)")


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
    p("usb_chamfer", 0.4, "shape study B: the USB opening's outer chamfer, 0.1 inside the 0.5 the layout leaves between the opening's right edge and the rear's flat end (shape_layout.USB_CHAMFER)")


def _holding_params(s: Script) -> None:
    p = s.param
    # windows: vertical bars at the LEDs' light centre, centred along z on each pair
    p("win_y_back", "led_y - lg_gap", "derived: the windows' back face, lg_gap in front of the LED faces")
    p("win_x0", "led_x - win_h / 2", "derived: the windows' left edge (centred on the LED light centre)")
    p("win_co2_z0", "board_z1 - led_co2_cx - win_len / 2", "derived: the CO2 window's lower end, centred on D1/D2")
    p("win_pm_z0", "board_z1 - led_pm_cx - win_len / 2", "derived: the PM2.5 window's lower end, centred on D3/D4")
    p("frame_m", 1.0, "shape study B: the light frame's margin round the windows (behind the face, to the windows' back)")
    # labels on the windows' -x side (the sizes shape_study.labels uses, set here as the positions need them)
    p("label_sub_h", 4.0, "the CO2 label's subscript 2: its cap height, 0.8 of the label's (strokes about 0.54 mm)")
    p("label_sub_drop", 1.0, "the subscript's baseline under the label's baseline")
    p("label_sub_gap", 0.4, "gap between the label's O and its subscript")
    p("label_co_w", "2.04 * label_h", "width of 'CO' in the built-in font (measured: 2.04 x the cap height)")
    p("label_sub_w", "0.664 * label_sub_h", "width of the subscript '2' in the built-in font (measured: 0.664 x its cap height)")
    p("label_pm_w", "4.03 * label_h", "width of 'PM2.5' in the built-in font (measured: 4.02 x the cap height)")
    p("lab_gap", 1.0, "shape study B: gap from a label's right end to its window")
    p("lab_co2_x", "win_x0 - lab_gap - (label_co_w + label_sub_gap + label_sub_w) / 2", "derived: the CO2 label's centre, left of its window")
    p("lab_pm_x", "win_x0 - lab_gap - label_pm_w / 2", "derived: the PM2.5 label's centre, left of its window")
    p("lab_co2_z", "win_co2_z0 + win_len / 2 - label_h / 2", "derived: the CO2 label's baseline, its cap height centred on its window")
    p("lab_pm_z", "win_pm_z0 + win_len / 2 - label_h / 2", "derived: the PM2.5 label's baseline, its cap height centred on its window")
    # the button: shape_study.face_flexure along x (SW1 sits under the PM window), the ring on the beam's free end
    p("flex_ring_d", 3.4, "shape study B: the button's debossed ring, outer diameter: inside the beam's free end (rod_d / 2 + 0.5 past SW1's axis)")
    # the light sensor's window
    veml = SL.tongue_local()["veml"]
    p("veml_along", veml[0], "VEML7700 window along the tongue's length (interface.yaml, shape_layout.tongue_local)")
    p("veml_up", veml[2], "VEML7700 window's centre under the tongue's top (shape_layout.tongue_local)")
    p("veml_d", SL.LSW_D, "the VEML7700's round window in the front (shape-study brief)")
    p("veml_x", "tongue_x0 + veml_along", "derived: the light window's x")
    p("veml_z", "tongue_top - veml_up", "derived: the light window's z")
    # the board's slots (base) and top ribs (shell)
    p("slot_t", 1.2, "board slots: lip, toe and stop thickness")
    p("slot_gap", "board_t + 2 * clr_align", "board slots: the channel's width (brief: 1.6 + 2 clr_align)")
    p("slot_grip", 4.0, "board slots: how far the lips and toes hold the edge, in from it")
    p("slot_h", 6.0, "board slots: the bare-face lip's and the stop's height over the board's lower end (under the light frame)")
    p("toe_h", 0.55, "board slots: the parts-face toe's height over the board's lower end: under SW1's body (STEP z 6.65) and the module (from X 59) less clr_align")
    p("slot_lx0", "board_x0 - clr_align - slot_t", "derived: the bare-face lip's outer face")
    p("slot_tx0", "board_x1 + clr_align", "derived: the parts-face toe's inner face")
    p("slot_y0", "wall + clr_snap", "derived: the front slot's front, on the base core's outer line (behind the shell's wall)")
    p("prong_d", 4.0, "top ribs: the prongs' reach down the board's faces")
    p("prong_fd", 1.0, "top ribs: the front prong on the parts face, over J3 (its top 1.4 under the board's end)")
    p("top_fy1", _r(SL.keepouts(LAYOUT)["plug_j2"][1] - SL._form()["clr_align"]), f"{LAY_NOTE}: the front top rib's rear, clr_align short of J2's plug room (and the bay)")
    p("top_ry0", _r(SL.keepouts(LAYOUT)["plug_j4"][4] + SL._form()["clr_align"]), f"{LAY_NOTE}: the rear top rib's front, clr_align past J4's plug room (and the bay)")
    # SEN66 cradle
    p("crib_t", 1.2, "SEN66 cradle ribs: thickness")
    p("crib_w", 3.0, "SEN66 cradle ribs: length along the module's edge")
    p("crib_h", 5.0, "SEN66 cradle ribs: height over the module's bottom")
    p("crib_ph", 4.0, "SEN66 cradle: the port side's ribs' height over the module's bottom (under the outlet port)")
    p("crib_px1", "sen_x0 - clr_align", "derived: the port side's ribs' inner face")
    p("crib_cx0", "sen_x0 + sen_d + sen_d_tol + clr_align", "derived: the connector side's ribs' inner face, clr_align beyond a 21.8 deep module (port face the datum)")
    p("crib_fy1", "sen_y0 - clr_align", "derived: the front ribs' inner face")
    p("crib_ry0", "sen_y1 + clr_align", "derived: the rear ribs' inner face")
    p("crib_pry1", "snap_mid - snap_len / 2 - clr_remove", "derived: the port side's rear rib ends clr_remove short of the left snap tab")
    p("rail_w", 2.0, "SEN66 seat rails: width")
    p("rail_in", 2.0, "SEN66 seat rails: inset from the module's faces (inside a 20.8 deep module)")
    # tongue posts (base) and cage (shell)
    p("tpost_w", 1.35, "tongue's left post: width, to the HDC3022 island's slot (tongue x 1.5) less clr_align")
    p("tpost_mx", 9.0, "tongue's mid post: from the tongue's left end (past the island's slot at 8.5)")
    p("tpost_mw", 2.5, "tongue's mid post: width (short of the VEML7700 at 14.95)")
    p("tpost_y0", "tongue_y0 + clr_align", "derived: the tongue posts' front")
    p("tpost_y1", "sen_y0 - clr_align", "derived: the tongue posts' rear, clr_align in front of the SEN66")
    p("tstub_w", 2.0, "tongue cage: the stubs over the tongue, square")
    p("tlip_t", 1.2, "tongue cage: the lips' thickness")
    p("roof_in", "H - wall + 0.3", "derived: into the shell's top wall (what hangs from it joins)")
    # slack bay (kept free: the check's ko_bay)
    bay = LAYOUT.slack_bay
    p("cable_gh_d", SL._gh_d(), "SEN66 cable (JST GH) bundle diameter (airq_mini; to confirm)")
    for i, (n, what) in enumerate((("bay_x0", "left"), ("bay_y0", "front"), ("bay_z0", "bottom (the board's top end)"),
                                   ("bay_x1", "right"), ("bay_y1", "rear"), ("bay_z1", "top"))):
        p(n, _r(bay[i]), f"{LAY_NOTE}: the slack bay over the board's top end, round J2's and J4's plugs: its {what}")
    p("open_min", SL.OPEN_MIN, "spec 'Air': every opening's lower edge at least this far over the shelf")


# --- the face's own features and the hole fields ------------------------------------------------------------

def _flex_span(v) -> tuple[float, float, float, float]:
    """The button's U slot on the front (x0, x1, z0, z1): shape_study.face_flexure along x."""
    return (v("sw_x - flex_len"), v("sw_x + rod_d / 2 + 0.5 + flex_slot"),
            v("sw_z - flex_w / 2 - flex_slot"), v("sw_z + flex_w / 2 + flex_slot"))


def face_features(s: Script) -> dict:
    """{face: [(u0, u1, z0, z1)]}: what a hole field there keeps WEB clear of, as numbers: on the front the windows,
    the light window, the labels and the flexure; on the rear the USB-C opening."""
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
    rear = [(v("usb_x") - w / 2, v("usb_x") + w / 2, v("usb_z") - h / 2, v("usb_z") + h / 2)]
    return {"front": front, "rear": rear}


def _field_pieces(s: Script) -> list[tuple[str, str, tuple]]:
    """(kind, face, (u0, u1, z0, z1)) numbers: the layout's intake and outlet pieces, carved round the face's own
    features (`face_features`, the layout knows only the openings and the snap strips)."""
    feats = face_features(s)
    out = []
    for kind, face, b in LAYOUT.openings:
        if kind not in ("intake", "outlet"):
            continue
        for q in SL.carve(SL._face_uz(face, b), feats.get(face, [])):
            out.append((kind, face, q))
    return out


def fields(s: Script) -> list[tuple[str, str, tuple[str, str, str, str]]]:
    """(kind, face, (u0, u1, z0, z1)) of every hole field the build cuts, as parameter names."""
    return s.hole_fields


def _hole_fields(s: Script) -> None:
    tags = {"intake": "in", "outlet": "out"}
    count = {"intake": 0, "outlet": 0}
    out = []
    for kind, face, q in _field_pieces(s):
        i = sum(1 for k, _, _ in out if k == kind) + 1
        t = f"{tags[kind]}{i}"
        names = tuple(f"{t}_{e}" for e in ("u0", "u1", "z0", "z1"))
        along = "x" if face in ("front", "rear") else "y"
        for n, val, what in zip(names, q, (f"{along} from", f"{along} to", "z from", "z to")):
            s.param(n, _r(val), f"{LAY_NOTE}: {kind} field {i} on the {face}, {what} (carved round the labels and the flexure, WEB)")
        at = {"rear": "case_d", "right": "case_w"}.get(face)
        count[kind] += SS.hole_field(s, f"{kind.capitalize()} {i}", face, *names, target="shell", at=at)
        out.append((kind, face, names))
    s.hole_fields = out
    s.param("in_holes", count["intake"], "derived: intake hole count (the fields' hex grids)", unit="")
    s.param("out_holes", count["outlet"], "derived: outlet hole count (the fields' hex grids)", unit="")


# --- build ----------------------------------------------------------------------------------------

def _box(s: Script, name: str, x0, y0, z0, x1, y1, z1, target: str) -> None:
    """A joined box between two corners (expressions)."""
    s.box(name, [x0, y0, z0], [f"({x1}) - ({x0})", f"({y1}) - ({y0})", f"({z1}) - ({z0})"], operation="join", targets=[target])


def _board_holding(s: Script) -> None:
    """The board's two slots (base) and its top ribs (shell)."""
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
    z_rib = "board_z1 + clr_align"
    for end, y0, y1, fd in (("front", "board_y0", "top_fy1", "prong_fd"), ("rear", "top_ry0", "board_y1", "prong_d")):
        _box(s, f"Board top rib {end}", "slot_lx0", y0, z_rib, "slot_tx0 + slot_t", y1, "roof_in", "shell")
        _box(s, f"Board top prong {end} bare", "slot_lx0", y0, "board_z1 - prong_d", "board_x0 - clr_align", y1, f"{z_rib} + 0.3", "shell")
        _box(s, f"Board top prong {end} parts", "slot_tx0", y0, f"board_z1 - {fd}", "slot_tx0 + slot_t", y1, f"{z_rib} + 0.3", "shell")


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


def _tongue_holding(s: Script) -> None:
    """Two base posts under the tongue's part-free front strip; the shell's stubs over it and lips round it."""
    f0, pcb0 = "wall - 0.3", "tongue_top - tongue_t"
    _box(s, "Tongue post left", "tongue_x0", "tpost_y0", f0, "tongue_x0 + tpost_w", "tpost_y1", pcb0, "base")
    _box(s, "Tongue post mid", "tongue_x0 + tpost_mx", "tpost_y0", f0, "tongue_x0 + tpost_mx + tpost_mw", "tpost_y1", pcb0, "base")
    z0 = "tongue_top + clr_align"
    for i, (dx, dy) in enumerate(((2.0, 1.0), (12.0, 1.0), (6.0, 9.0)), 1):
        x0, y0 = f"tongue_x0 + tstub_w * {dx / 2:g}", f"tongue_y0 + tstub_w * {dy / 2:g}"
        _box(s, f"Tongue stub {i}", x0, y0, z0, f"{x0} + tstub_w", f"{y0} + tstub_w", "roof_in", "shell")
    ly0, ly1 = "tongue_y0 + 2 * tstub_w", "tongue_y0 + 3.5 * tstub_w"
    _box(s, "Tongue lip left", "tongue_x0 - clr_align - tlip_t", ly0, pcb0, "tongue_x0 - clr_align", ly1, "roof_in", "shell")
    _box(s, "Tongue lip right", "tongue_x1 + clr_align", ly0, pcb0, "tongue_x1 + clr_align + tlip_t", ly1, "roof_in", "shell")
    _box(s, "Tongue lip rear", "tongue_x0 + 1.5 * tstub_w", "tongue_y1 + clr_align", pcb0, "tongue_x0 + 5 * tstub_w",
         "tongue_y1 + clr_align + tlip_t", "roof_in", "shell")


def build() -> Script:
    s = Script(DESIGN)
    SS.form_params(s, over={"r_plan": (LAYOUT.r_plan, f"{LAY_NOTE}: largest that keeps the USB-C opening and the tongue on the flats")})
    _layout_params(s)
    _board_params(s)
    _holding_params(s)
    SS.shell_and_base(s, "W", "D", "H")
    # the light frame behind the face (the windows' surround and the divider between them), then the windows
    s.box("Light frame", ["win_x0 - frame_m", "wall - 0.3", "win_pm_z0 - frame_m"],
          ["win_h + 2 * frame_m", "win_y_back - wall + 0.3", "win_co2_z0 + win_len - win_pm_z0 + 2 * frame_m"], operation="join", targets=["shell"])
    _board_holding(s)
    _sen66_cradle(s)
    _tongue_holding(s)
    SS.clear_window(s, "co2", "win_x0", "win_co2_z0", "win_len", "win_h", "win_y_back", vertical=True)
    SS.clear_window(s, "pm", "win_x0", "win_pm_z0", "win_len", "win_h", "win_y_back", vertical=True)
    SS.face_flexure(s, "sw_x", "sw_z", "y_pad", along="x")
    SS.labels(s, [("CO2", "lab_co2_x", "lab_co2_z"), ("PM2.5", "lab_pm_x", "lab_pm_z")])
    SS.usb_opening(s, "usb_x", "usb_z", turned=True)
    s.cylinder("VEML window", ["veml_x", "-wall / 2", "veml_z"], "veml_d", "wall + 1", axis="Y", operation="cut", targets=["shell"])
    SS.hand_snap(s, LAYOUT.snap_sides, tab_on=LAYOUT.snap_tab, at="snap_mid")
    _hole_fields(s)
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
# each plug keep-out mates with a connector of one reference (it may meet that one)
PLUG_REFS = {"ko_plug_j2": "ref_main", "ko_plug_j4": "ref_main", "ko_usb_plug": "ref_main", "ko_plug_sen66": "ref_sen66",
             "ko_plug_tongue": "ref_tongue"}


def keepouts(s: Script) -> list[dict]:
    """The plugs' rooms (shape_layout.keepouts) and the cables' runs (shape_layout's paths, a square of the cable's
    diameter round each segment, past its ends by the radius), plus the slack bay, as `ko_*` boxes."""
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
    return out


def opening_probes(s: Script) -> list[tuple[dict, str, str | None, str]]:
    """(probe, kind, expected open area expression or None, depth expression) per opening: a box over the opening
    through `depth` of the wall (op_intake_<i>, op_outlet_<i>, op_usb, op_veml). Open area = (volume - overlap with
    the shell) / depth. The hole fields' expected area is the hole count's (the tests); the USB-C and light windows'
    is their section."""
    import shape_study_check as C
    out = []
    for kind, face, (u0, u1, z0, z1) in fields(s):
        i = sum(1 for _, k, _, _ in out if k == kind) + 1
        x0, y0, x1, y1 = {"front": (u0, 0, u1, "wall"), "rear": (u0, "case_d - wall", u1, "case_d"),
                          "left": (0, u0, "wall", u1), "right": ("case_w - wall", u0, "case_w", u1)}[face]
        out.append((C.box(f"op_{kind}_{i}", x0, y0, z0, x1, y1, z1), kind, None, "wall"))
    w, h = "(usb_h + 2 * clr_remove)", "(usb_w + 2 * clr_remove)"          # turned with the board
    # the USB probe through the straight part of the wall (the chamfer's depth left out)
    out.append((C.box("op_usb", f"usb_x - {w} / 2 - 0.5", "case_d - wall", f"usb_z - {h} / 2 - 0.5", f"usb_x + {w} / 2 + 0.5",
                      "case_d - usb_chamfer - 0.05", f"usb_z + {h} / 2 + 0.5"), "usb", f"{w} * {h}", "wall - usb_chamfer - 0.05"))
    out.append((C.box("op_veml", "veml_x - veml_d / 2 - 0.5", 0, "veml_z - veml_d / 2 - 0.5", "veml_x + veml_d / 2 + 0.5", "wall",
                      "veml_z + veml_d / 2 + 0.5"), "veml", "3.141592653589793 * veml_d * veml_d / 4", "wall"))
    return out


def low_probes(s: Script) -> list[dict]:
    """Nothing opens below the 10 mm rule: a slab over each wall's thickness, from over the bed chamfer at the
    skirt's foot to open_min, on the walls' flats (r_plan in from the corners). The front's slab is split round the
    button's U slot (SW1's axis is under 10: the one cut there, not an air opening)."""
    import shape_study_check as C
    z0, z1 = "reveal + bed_chamfer", "open_min"
    fx0, fx1 = "sw_x - flex_len", "sw_x + rod_d / 2 + 0.5 + flex_slot"
    return [C.box("low_front_l", "r_plan", 0, z0, fx0, "wall", z1),
            C.box("low_front_r", fx1, 0, z0, "case_w - r_plan", "wall", z1),
            C.box("low_rear", "r_plan", "case_d - wall", z0, "case_w - r_plan", "case_d", z1),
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


def antenna_probe(s: Script) -> dict:
    import shape_study_check as C
    return C.box("cl_antenna", *SL.part_boxes(LAYOUT)["antenna"])
