"""airq-mini-a: the airQ mini shape study's model A, the soft block (docs/superpowers/specs/2026-12-17-mini-shape-study-design.md).

Today's mini arrangement (`shape_layout.layout_a`: the board flat on top, the SEN66 on the floor under it with its
ports to the rear, the tongue on edge at the left, the VEML7700 behind the front) in the form language of
`shape_study`: a rounded block shelled from below on a base with a reveal, the hand snap on the front and rear
walls (its tabs on the base: the board overhangs the front tab's place, so the shell carries nothing behind its
front wall), the intake hole field on the left wall (beside the tongue's passage and the SEN66's inlet end; Task 5b:
the front keeps only its windows, labels, light hole and button), the outlet on the rear and the right wall, each
field one whole hex block, two clear PETG windows for the LEDs, the flexure button on SW1, the USB-C opening on J1 and
the light sensor's round window.

Holding: the board rests on a standoff at H2 (a pin up through the hole) and is clamped by shell ribs over H1 and
H2 (clr_align over its top); H1 lies over the SEN66, so its pin hangs from the shell's rib. The SEN66 sits in a
cradle of corner ribs on the floor (clr_align round it, its port face the datum), the tongue in a channel of two
ribs with a stop behind it and a shell rib against its back face near the top (grown from the front wall, off the
left wall's intake). The slack bay is the floor in
front of the SEN66, kept free (the check's `ko_bay`).

Every position comes from the layout (comment "shape_layout.layout_a") or from interface.yaml (the board), as
parameters; `placements` puts the references where the layout does. The check is `shape_study_check`.
"""
from __future__ import annotations

from pathlib import Path

import board_sources as B
import shape_layout as SL
import shape_study as SS
from sclib import Script

DESIGN = "airq-mini-a"
OUTPUT = "airq-mini-a.sc"
LAYOUT = SL.layout_a()
REF = Path(__file__).resolve().parents[1] / "reference"
LAY_NOTE = "shape_layout.layout_a"

# print orientation (encbuild.print_exports): the shell face down on the textured plate, the windows with it (their
# job is the shell's, kept in place), the base as built (its floor on the bed)
PRINT_PARTS = {
    "shell": {"turns": [("x", 90)]},
    "window_co2": {"turns": [("x", 90)], "ref": "shell"},
    "window_pm": {"turns": [("x", 90)], "ref": "shell"},
    "base": {"turns": []},
}
EXPORTS = [f"export/{DESIGN}-{part}.{ext}" for part in PRINT_PARTS for ext in ("3mf", "step")]

LABEL_OVERSHOOT = SL.LABEL_OVERSHOOT     # the built-in font's round glyphs pass the baseline and the cap height by 0.07 (measured)


def _r(x: float) -> float:
    return round(x, 4)


# --- parameters -----------------------------------------------------------------------------------

def _layout_params(s: Script) -> None:
    lay, p = LAYOUT, s.param
    p("W", _r(lay.W), f"{LAY_NOTE}: case width (x)")
    p("D", _r(lay.D), f"{LAY_NOTE}: case depth (y, front face to rear)")
    p("H", _r(lay.H), f"{LAY_NOTE}: case height (z, shelf to top)")
    m = B.MAIN
    p("board_w", m["outline"][0], "main board width along x (interface.yaml mechanical.main.outline)")
    p("board_d", m["outline"][1], "main board depth along y (interface.yaml mechanical.main.outline)")
    p("board_t", m["thickness"], "main board thickness (interface.yaml mechanical.main)")
    p("board_x0", _r(lay.board_at[0]), f"{LAY_NOTE}: the board's left edge")
    p("board_y0", _r(lay.board_at[1] - m["outline"][1]), f"{LAY_NOTE}: the board's front edge (its STEP origin, the rear edge, less board_d)")
    p("board_z0", _r(lay.board_at[2]), f"{LAY_NOTE}: the board's underside")
    p("board_y1", "board_y0 + board_d", "derived: the board's rear edge (J1's mouth)")
    S = SL.SEN
    p("sen_l", S["L"], "SEN66 length (ref_sen66, the datasheet)")
    p("sen_up", S["W"], "SEN66 width, standing up here (ref_sen66)")
    p("sen_d", S["H"], "SEN66 depth, port face to connector face (ref_sen66)")
    p("sen_d_tol", 0.5, "SEN66 depth tolerance: the check takes 20.8 and 21.8 (spec, the port face the datum)")
    p("sen_x0", _r(lay.sen_at[0]), f"{LAY_NOTE}: SEN66 inlet end (left)")
    p("sen_y1", _r(lay.sen_at[1]), f"{LAY_NOTE}: SEN66 port face (rear, the datum)")
    p("sen_z0", _r(lay.sen_at[2]), f"{LAY_NOTE}: SEN66 on the floor")
    p("sen_x1", "sen_x0 + sen_l", "derived: SEN66 outlet end (right)")
    p("sen_y0", "sen_y1 - sen_d", "derived: SEN66 connector face (front)")
    p("sen_top", "sen_z0 + sen_up", "derived: SEN66 top")
    tg = B.TONGUE
    p("tongue_w", tg["outline"][0], "tongue length, its long (VEML7700) edge: vertical here (interface.yaml)")
    p("tongue_dp", tg["outline"][1], "tongue depth along y (interface.yaml)")
    p("tongue_t", tg["thickness"], "tongue thickness (interface.yaml)")
    p("tongue_x0", _r(lay.tongue_at[0]), f"{LAY_NOTE}: the tongue's back face (no parts)")
    p("tongue_y0", _r(lay.tongue_at[1]), f"{LAY_NOTE}: the tongue's front edge (VEML7700)")
    p("tongue_z0", _r(lay.tongue_at[2]), f"{LAY_NOTE}: the tongue's bottom, clr_align over the floor")
    p("tongue_top", "tongue_z0 + tongue_w", "derived: the tongue's top edge")


def _board_params(s: Script) -> None:
    m, p = B.MAIN, s.param
    chain = {d["ref"]: d["center_x"] for d in m["leds"]["chain"]}
    p("led_fy", m["leds"]["face_y"], "LED light faces from the board's rear edge (interface.yaml leds.face_y)")
    p("led_cz", m["leds"]["light_center_z"], "LED light centre above the board (interface.yaml leds)")
    p("led_y", "board_y1 - led_fy", "derived: the LED light faces' y")
    p("led_z", "board_z0 + board_t + led_cz", "derived: the LED light centre's z")
    p("led_co2_cx", (chain["D1"] + chain["D2"]) / 2, "CO2 half: midway between D1 and D2 (interface.yaml leds.chain)")
    p("led_pm_cx", (chain["D3"] + chain["D4"]) / 2, "PM2.5 half: midway between D3 and D4 (interface.yaml leds.chain)")
    btn = m["button"]
    p("sw_cx", btn["actuator_center_x"], "SW1 actuator x on the board (interface.yaml button)")
    p("sw_cz", btn["actuator_center_z"], "SW1 actuator centre above the board (interface.yaml button)")
    p("sw_x", "board_x0 + sw_cx", "derived: SW1 actuator x, the flexure's axis")
    p("sw_z", "board_z0 + board_t + sw_cz", "derived: SW1 actuator centre z")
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
    p("usb_z", "board_z0 + board_t + usb_sh / 2", "derived: J1's axis z")
    mh = m["mounting_holes"]
    p("board_hole_d", mh["diameter"], "main board mounting holes (interface.yaml mounting_holes)")
    p("board_hole_clear", mh["clear_diameter"], "main board holes' part-free circle (interface.yaml mounting_holes)")
    for i, hole in enumerate(("h1", "h2")):
        hx, hy = mh["centers"][i]
        p(f"{hole}_hx", hx, f"{hole.upper()} x on the board (interface.yaml mounting_holes)")
        p(f"{hole}_hy", hy, f"{hole.upper()} y from the board's rear edge (interface.yaml mounting_holes)")
        p(f"{hole}_x", f"board_x0 + {hole}_hx", f"derived: {hole.upper()}'s x")
        p(f"{hole}_y", f"board_y1 - {hole}_hy", f"derived: {hole.upper()}'s y")


def _holding_params(s: Script) -> None:
    p = s.param
    # windows
    p("win_y_back", "led_y - lg_gap", "derived: the windows' back face, lg_gap in front of the LED faces")
    p("win_z0", "led_z - win_h / 2", "derived: the windows' lower edge (centred on the LED light centre)")
    p("win_co2_x0", "board_x0 + led_co2_cx - win_len / 2", "derived: the CO2 window's left edge, centred on D1/D2")
    p("win_pm_x0", "board_x0 + led_pm_cx - win_len / 2", "derived: the PM2.5 window's left edge, centred on D3/D4")
    p("frame_m", 1.0, "shape study A: the light frame's margin round the windows (behind the face, to the windows' back)")
    p("lab_gap", SL.LAB_GAP, "shape study A: gap from a label's cap height to its window")
    p("lab_z", "win_z0 - lab_gap - label_h", "derived: the labels' baseline")
    p("lab_co2_x", "win_co2_x0 + win_len / 2", "derived: the CO2 label's centre, under its window")
    p("lab_pm_x", "win_pm_x0 + win_len / 2", "derived: the PM2.5 label's centre, under its window")
    p("label_pm_w", "4.03 * label_h", "width of 'PM2.5' in the built-in font (measured: 4.02 x the cap height)")
    # the flexure on the face's flat (controller ruling, Task 3): SW1 is 2.0 from the plan fillet's start, so the beam
    # is narrowed and set left of SW1's axis, its slot flex_flat_m clear of the fillet; the rod stays on the axis
    p("flex_w", 4.0, "shape study A: flexure beam width, narrowed from the coupon's 4.9 (controller ruling: at least 4.0) to stay on the face's flat")
    p("flex_slot", 0.5, "slots round the flexure beam (cut through its skin; shape_study.face_flexure)")
    p("flex_flat_m", 0.5, "shape study A: the flexure's slot at least this far from where the plan fillet starts (controller ruling)")
    p("flex_bx1", "W - r_plan - flex_flat_m - flex_slot", "derived: the beam's right edge, its slot flex_flat_m inside the flat")
    p("flex_bx0", "flex_bx1 - flex_w", "derived: the beam's left edge")
    p("rod_d", "2 * (flex_bx1 - sw_x)", "pad rod diameter: on SW1's axis and on the beam (2.0, the actuator's width)")
    p("flex_ring_d", "flex_w - 0.8", "the button's debossed ring, outer diameter: on the narrowed beam, 0.4 inside its edges")
    p("flex_ring_x", "(flex_bx0 + flex_bx1) / 2", "derived: the ring's centre, on the beam's centre")
    # the light sensor's window
    veml = SL.tongue_local()["veml"]
    p("veml_along", veml[0], "VEML7700 window along the tongue's long edge (interface.yaml, shape_layout.tongue_local)")
    p("veml_up", veml[2], "VEML7700 window's face over the tongue's back face (shape_layout.tongue_local)")
    p("veml_d", SL.LSW_D, "the VEML7700's round window in the front (shape-study brief)")
    p("veml_x", "tongue_x0 + veml_up", "derived: the light window's x")
    p("veml_z", "tongue_z0 + veml_along", "derived: the light window's z")
    # board pins, standoff and clamp ribs
    p("pin_d", "board_hole_d - 2 * clr_align", "board pins: in the 2.2 holes with clr_align (snapfit.board_params)")
    p("pin_above", 0.8, "board pin's end over the board's top, H2 (snapfit.board_params)")
    p("pin_chamfer", 0.3, "board pins' lead-in chamfer")
    p("standoff_d", "board_hole_clear - clr_remove", "H2's standoff: inside the hole's part-free circle")
    p("clamp_w", 3.0, "clamp ribs over H1 and H2: square, inside the holes' part-free circles")
    p("clamp_drop", "H - wall - (board_z0 + board_t + clr_align)", "derived: the clamp ribs' drop from the roof to their stop")
    p("clamp_lean", "clamp_drop - 0.1", "H2's clamp rib: its front a 45 degree chamfer this deep (A prints face down: the rib grows from the roof with no support); its foot on H2's centre line, all but 0.1 of the drop, over SW1")
    # SEN66 cradle
    p("crib_t", 1.2, "SEN66 cradle ribs: thickness")
    p("crib_w", 3.0, "SEN66 cradle ribs: length along the module's edge")
    p("crib_h", 5.0, "SEN66 cradle ribs: height over the floor (front and left)")
    p("crib_rh", 2.5, "SEN66 cradle: the rear ribs' height, under the square inlet (2.8 over the module's bottom)")
    p("crib_y1", "sen_y0 - sen_d_tol - clr_align", "derived: front ribs' back face, clr_align in front of a 21.8 deep module (port face the datum)")
    p("crib_y0", "crib_y1 - crib_t", "derived: front ribs' front face")
    p("crib_ry0", "sen_y1 + clr_align", "derived: rear ribs' front face, clr_align behind the port face")
    p("crib_lx1", "sen_x0 - clr_align", "derived: left ribs' inner face, clr_align left of the module")
    # tongue channel
    p("tch_t", 1.2, "tongue channel ribs: thickness")
    p("tch_h", 1.5, "tongue channel ribs: height over the floor (under the HDC3022's island, STEP x 1.5)")
    p("tch_gap", "tongue_t + 2 * clr_align", "tongue channel: the gap between its ribs")
    p("tch_x0", "tongue_x0 - clr_align", "derived: the channel's left rib's inner face")
    p("tip_len", 2.9, "shell rib against the tongue's back face: length along y (in front of the GH cable's riser)")
    p("tip_h", 3.0, "shell rib against the tongue's back face: height, down from the tongue's top")
    p("tip_gap", 0.5, "shell rib against the tongue's back face: off the left wall's inner face by this, clear of the intake's hole cuts (0.1 past the face; Task 5b), grown from the front wall")
    # slack bay (kept free: the check's ko_bay)
    bay = LAYOUT.slack_bay
    p("cable_gh_d", SL._gh_d(), "SEN66 cable (JST GH) bundle diameter (airq_mini; to confirm)")
    p("bay_x0", "sen_x0", "slack bay: from the SEN66's left end")
    p("bay_x1", "h2_x - standoff_d / 2 - clr_align", "slack bay: to H2's standoff")
    p("bay_y0", _r(bay[1]), f"{LAY_NOTE}: slack bay's front (behind the front snap pad)")
    p("bay_y1", "crib_y0", "slack bay: to the cradle's front ribs")
    p("bay_z0", "wall", "slack bay: on the floor")
    p("bay_z1", _r(bay[5]), f"{LAY_NOTE}: slack bay's top, the 10 mm rule (the hole fields' lowest edge)")


# --- the face's own features and the hole fields ------------------------------------------------------------

def face_features(s: Script) -> dict:
    """{face: [(u0, u1, z0, z1)]}: what a hole field there keeps WEB clear of, as numbers: on the front the windows,
    the light window, the labels and the flexure; on the rear the USB-C opening."""
    v = s.v
    co_x = v("lab_co2_x - (label_sub_gap + label_sub_w) / 2")
    z_lo, z_hi = v("lab_z") - LABEL_OVERSHOOT, v("lab_z + label_h") + LABEL_OVERSHOOT
    front = [
        (v("win_co2_x0"), v("win_co2_x0 + win_len"), v("win_z0"), v("win_z0 + win_h")),
        (v("win_pm_x0"), v("win_pm_x0 + win_len"), v("win_z0"), v("win_z0 + win_h")),
        (v("veml_x - veml_d / 2"), v("veml_x + veml_d / 2"), v("veml_z - veml_d / 2"), v("veml_z + veml_d / 2")),
        (co_x - v("label_co_w") / 2, co_x + v("label_co_w / 2 + label_sub_gap + label_sub_w"), v("lab_z - label_sub_drop") - LABEL_OVERSHOOT, z_hi),
        (v("lab_pm_x - label_pm_w / 2"), v("lab_pm_x + label_pm_w / 2"), z_lo, z_hi),
        (v("flex_bx0 - flex_slot"), v("flex_bx1 + flex_slot"), v("sw_z - flex_len"), v("sw_z + rod_d / 2 + 0.5 + flex_slot")),
    ]
    rear = [(v("usb_x - usb_w / 2 - clr_remove"), v("usb_x + usb_w / 2 + clr_remove"), v("usb_z - usb_h / 2 - clr_remove"),
             v("usb_z + usb_h / 2 + clr_remove"))]
    return {"front": front, "rear": rear}


def _field_pieces(s: Script) -> list[tuple[str, str, tuple]]:
    """(kind, face, (u0, u1, z0, z1)) numbers: the layout's intake and outlet blocks (whole hex blocks carved round
    the openings, the labels and the snap strips: shape_layout.whole_blocks), each WEB clear of the face's own
    features too (`face_features`: the flexure besides what the layout knows), or the build stops."""
    feats = face_features(s)
    out = []
    for kind, face, b in LAYOUT.openings:
        if kind not in ("intake", "outlet"):
            continue
        q = SL._face_uz(face, b)
        if SL.carve(q, feats.get(face, [])) != [q]:
            raise ValueError(f"{kind} block on the {face} {q} within {SL.WEB} of a face feature")
        out.append((kind, face, q))
    return out


def fields(s: Script) -> list[tuple[str, str, tuple[str, str, str, str]]]:
    """(kind, face, (u0, u1, z0, z1)) of every hole field the build cuts, as parameter names."""
    return s.hole_fields


def _hole_fields(s: Script) -> None:
    pieces = _field_pieces(s)
    tags = {"intake": "in", "outlet": "out"}
    count = {"intake": 0, "outlet": 0}
    out = []
    for kind, face, q in pieces:
        i = sum(1 for k, _, _ in out if k == kind) + 1
        t = f"{tags[kind]}{i}"
        names = tuple(f"{t}_{e}" for e in ("u0", "u1", "z0", "z1"))
        along = "x" if face in ("front", "rear") else "y"
        for n, val, what in zip(names, q, (f"{along} from", f"{along} to", "z from", "z to")):
            s.param(n, _r(val), f"{LAY_NOTE}: {kind} field {i} on the {face}, {what} (a whole hex block, WEB clear of the openings, the labels and the snap strip)")
        at = {"rear": "case_d", "right": "case_w"}.get(face)
        count[kind] += SS.hole_field(s, f"{kind.capitalize()} {i}", face, *names, target="shell", at=at)
        out.append((kind, face, names))
    s.hole_fields = out
    s.param("in_holes", count["intake"], "derived: intake hole count (the fields' hex grids)", unit="")
    s.param("out_holes", count["outlet"], "derived: outlet hole count (the fields' hex grids)", unit="")


# --- build ----------------------------------------------------------------------------------------

def _holding(s: Script) -> None:
    """The board's standoff, pins and clamp ribs, the SEN66 cradle, the tongue channel and its rib."""
    v = s.v
    # board: a standoff and pin up through H2 (in front of the SEN66); H1 is over the SEN66, its pin hangs from the shell
    s.cylinder("Board standoff H2", ["h2_x", "h2_y", "wall - 0.3"], "standoff_d", "board_z0 - wall + 0.3", operation="join", targets=["base"])
    s.cylinder("Board pin H2", ["h2_x", "h2_y", "board_z0 - 0.3"], "pin_d", "board_t + pin_above + 0.3", operation="join", targets=["base"])
    s.chamfer("Board pin H2 lead", [[v("h2_x + pin_d / 2"), v("h2_y"), v("board_z0 + board_t + pin_above")]], "pin_chamfer", body="base")
    z_clamp = "board_z0 + board_t + clr_align"
    # H1's rib is held from the bed through the open bottom (a tree support); H2's stands over the button, out of the
    # trees' reach, so its front is a 45 degree chamfer from the roof (A prints face down, +y up) down to its stop:
    # the rib is clamp_lean longer in front, and the chamfer takes it off again, leaving the stop from H2's centre line
    for hole in ("H1", "H2"):
        h = hole.lower()
        front = f"{h}_y - clamp_w / 2" if hole == "H1" else "h2_y - clamp_lean"
        s.box(f"Clamp rib {hole}", [f"{h}_x - clamp_w / 2", front, z_clamp],
              ["clamp_w", f"{h}_y + clamp_w / 2 - ({front})", f"case_h - wall + 0.3 - ({z_clamp})"], operation="join", targets=["shell"])
    s.chamfer("Clamp rib H2 lean", [[v("h2_x"), v("h2_y - clamp_lean"), v(z_clamp)]], "clamp_lean", body="shell")
    s.cylinder("Clamp bore H2", ["h2_x", "h2_y", "board_z0 + board_t"], "pin_d + 2 * clr_remove", "pin_above + clr_remove + clr_align",
               operation="cut", targets=["shell"])
    s.cylinder("Board pin H1", ["h1_x", "h1_y", "board_z0"], "pin_d", "board_t + clr_align + 0.3", operation="join", targets=["shell"])
    s.chamfer("Board pin H1 lead", [[v("h1_x + pin_d / 2"), v("h1_y"), v("board_z0")]], "pin_chamfer", body="shell")
    # SEN66 cradle: front ribs at the corners, rear ribs (into the rim) under the inlet and beside the outlet, the left side's
    # legs; the right side is the rim's, clr_align away
    rim_in = "2 * wall + clr_snap"                      # the rim's inner face, inset from the outside
    s.box("Cradle front left", ["sen_x0", "crib_y0", "wall - 0.3"], ["crib_w", "crib_t", "crib_h + 0.3"], operation="join", targets=["base"])
    s.box("Cradle front right", ["sen_x1 - crib_w", "crib_y0", "wall - 0.3"], ["crib_w", "crib_t", "crib_h + 0.3"], operation="join", targets=["base"])
    rear_len = f"case_d - ({rim_in}) + 0.3 - crib_ry0"
    s.box("Cradle rear left", ["crib_lx1 - crib_t", "crib_ry0", "wall - 0.3"], ["crib_t + clr_align + crib_w", rear_len, "crib_rh + 0.3"],
          operation="join", targets=["base"])
    s.box("Cradle rear right", ["sen_x1 - crib_w", "crib_ry0", "wall - 0.3"], ["crib_w", rear_len, "crib_rh + 0.3"], operation="join", targets=["base"])
    s.box("Cradle left rear", ["crib_lx1 - crib_t", "sen_y1 - crib_w", "wall - 0.3"], ["crib_t", "crib_w + clr_align", "crib_h + 0.3"],
          operation="join", targets=["base"])
    lf0 = "tongue_y0 + tongue_dp + 2 * clr_align + crib_t"     # behind the tongue's stop
    s.box("Cradle left front", ["crib_lx1 - crib_t", lf0, "wall - 0.3"], ["crib_t", "crib_w", "crib_h + 0.3"], operation="join", targets=["base"])
    # tongue: a channel of two ribs round its bottom edge, a stop behind it, a shell rib against its back face at the top
    x_l0 = f"({rim_in}) - 0.3"
    s.box("Tongue rib left", [x_l0, "tongue_y0", "wall - 0.3"], [f"tch_x0 - ({x_l0})", "tongue_dp", "tch_h + 0.3"], operation="join", targets=["base"])
    s.box("Tongue rib right", ["tch_x0 + tch_gap", "tongue_y0", "wall - 0.3"], ["tch_t", "tongue_dp", "tch_h + 0.3"], operation="join", targets=["base"])
    s.box("Tongue stop", [x_l0, "tongue_y0 + tongue_dp + clr_align", "wall - 0.3"], [f"tch_x0 + tch_gap + tch_t - ({x_l0})", "crib_t", "tch_h + 0.3"],
          operation="join", targets=["base"])
    # the tip rib stands off the left wall (the intake's holes there) and grows from the front wall (A prints face down)
    s.box("Tongue tip rib", ["wall + tip_gap", "wall - 0.3", "tongue_top - tip_h"], ["tch_x0 - wall - tip_gap", "tongue_y0 + tip_len - wall + 0.3", "tip_h"],
          operation="join", targets=["shell"])


def build() -> Script:
    s = Script(DESIGN)
    SS.form_params(s, over={"r_plan": (LAYOUT.r_plan, f"{LAY_NOTE}: largest that clears the board corners")})
    _layout_params(s)
    _board_params(s)
    _holding_params(s)
    SS.shell_and_base(s, "W", "D", "H")
    # the light frame behind the face (the windows' surround and the divider between them), then the windows
    s.box("Light frame", ["win_co2_x0 - frame_m", "wall - 0.3", "win_z0 - frame_m"],
          ["win_pm_x0 + win_len - win_co2_x0 + 2 * frame_m", "win_y_back - wall + 0.3", "win_h + 2 * frame_m"], operation="join", targets=["shell"])
    _holding(s)
    SS.clear_window(s, "co2", "win_co2_x0", "win_z0", "win_len", "win_h", "win_y_back", vertical=False)
    SS.clear_window(s, "pm", "win_pm_x0", "win_z0", "win_len", "win_h", "win_y_back", vertical=False)
    SS.face_flexure(s, "sw_x", "sw_z", "y_pad", bx0="flex_bx0", bx1="flex_bx1", ring_x="flex_ring_x")
    SS.labels(s, [("CO2", "lab_co2_x", "lab_z"), ("PM2.5", "lab_pm_x", "lab_z")])
    SS.usb_opening(s, "usb_x", "usb_z")
    # J1's plug overmold reaches in to the mouth over the top wall's inner face: pocket the wall's underside there
    w, h = "usb_w + 2 * clr_remove", "usb_h + 2 * clr_remove"
    s.box("USB pocket", [f"usb_x - ({w}) / 2", "board_y1 - usb_mouth - clr_remove", f"usb_z - ({h}) / 2"],
          [w, "case_d - wall + 0.3 - (board_y1 - usb_mouth - clr_remove)", h], operation="cut", targets=["shell"])
    s.cylinder("VEML window", ["veml_x", "-wall / 2", "veml_z"], "veml_d", "wall + 1", axis="Y", operation="cut", targets=["shell"])
    SS.hand_snap(s, LAYOUT.snap_sides, tab_on=LAYOUT.snap_tab)
    _hole_fields(s)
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
    w, h = "(usb_w + 2 * clr_remove)", "(usb_h + 2 * clr_remove)"
    # the USB probe through the straight part of the wall (the chamfer's depth left out)
    out.append((C.box("op_usb", f"usb_x - {w} / 2 - 0.5", "case_d - wall", f"usb_z - {h} / 2 - 0.5", f"usb_x + {w} / 2 + 0.5",
                      "case_d - usb_chamfer - 0.05", f"usb_z + {h} / 2 + 0.5"), "usb", f"{w} * {h}", "wall - usb_chamfer - 0.05"))
    out.append((C.box("op_veml", "veml_x - veml_d / 2 - 0.5", 0, "veml_z - veml_d / 2 - 0.5", "veml_x + veml_d / 2 + 0.5", "wall",
                      "veml_z + veml_d / 2 + 0.5"), "veml", "3.141592653589793 * veml_d * veml_d / 4", "wall"))
    return out


def low_probes(s: Script) -> list[dict]:
    """Nothing opens below the 10 mm rule: a slab over each wall's thickness, from over the bed chamfer at the
    skirt's foot to bay_z1 (the 10 mm rule, the hole fields' lowest edge), on the walls' flats (r_plan in from the corners)."""
    import shape_study_check as C
    z0, z1 = "reveal + bed_chamfer", "bay_z1"
    return [C.box("low_front", "r_plan", 0, z0, "case_w - r_plan", "wall", z1),
            C.box("low_rear", "r_plan", "case_d - wall", z0, "case_w - r_plan", "case_d", z1),
            C.box("low_left", 0, "r_plan", z0, "wall", "case_d - r_plan", z1),
            C.box("low_right", "case_w - wall", "r_plan", z0, "case_w", "case_d - r_plan", z1)]


def board_column(s: Script) -> list[dict]:
    """The board's way in: its outline from where it rests to over the case, less its mounting holes."""
    import shape_study_check as C
    out = [C.box("board_in", "board_x0", "board_y0", "board_z0", "board_x0 + board_w", "board_y1", "case_h + 5")]
    for h in ("h1", "h2"):
        out.append({"command": "solid.cylinder", "params": {"name": f"board_in_{h}", "base": [f"{h}_x", f"{h}_y", "board_z0 - 1"],
                                                            "diameter": "board_hole_d", "height": "case_h + 7 - board_z0",
                                                            "axis": "Z", "operation": "cut", "targets": ["board_in"]}})
    return out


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
