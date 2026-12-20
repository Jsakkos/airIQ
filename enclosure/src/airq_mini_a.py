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
the base's back wall at the same rows. A locking snap low on each side wall (`hood_base.lock_snap`, B's values),
behind the tongue, under the bands' 10 mm line, released through the base's floor.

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
# undersides past 45 deg are the plate-side fillets the owner accepted (name -> why):
PRINT_UNSLOPED = {
    "Shell plan fillet": f"{OWNER_FILLETS} (the front's vertical rounds at the plate; the back ones print upward)",
    "Shell top fillet": f"{OWNER_FILLETS} (the front-top round at the plate; the side and back rounds print upward)",
    "Shell face fillet": f"{OWNER_FILLETS} (the skirt's front edge at the reveal, bed_chamfer)",
    "Base plate fillet": f"{OWNER_FILLETS} (the base's bottom perimeter on the bed)",
}
# bridges (held at both ends, no cantilever), name -> span (an expression, <= 10 mm); build() adds each blind band
# hole's skin (a hole_d disc over the hole cut from the face)
PRINT_BRIDGES = {
    # each locking pad's lip over its catch pocket, along y between the pad's ends (base, floor down)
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


def build() -> Script:
    s = Script(DESIGN)
    params(s)
    s.held = []
    HB.hood_and_lbase(s, "W", "D", "H", plate="fillet")
    _face(s)
    for side in SIDES:
        HB.lock_snap(s, side, "lock_at", "lock_z")
    _band_holes(s)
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
    return out


def flex_probes(s: Script) -> list[dict]:
    """The locking tabs' flex rooms (`hood_base.lock_flex_room`) as probe boxes `flex_left`, `flex_right`: the check
    keeps every body out of them."""
    import shape_study_check as C
    return [C.box(f"flex_{side}", *HB.lock_flex_room(s, side, "lock_at", "lock_z")) for side in SIDES]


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
    out.append((C.box("op_veml", "veml_x - veml_d / 2 - 0.5", 0, "veml_z - veml_d / 2 - 0.5", "veml_x + veml_d / 2 + 0.5", "wall",
                      "veml_z + veml_d / 2 + 0.5"), "veml", "3.141592653589793 * veml_d * veml_d / 4", "wall"))
    return out


def low_probes(s: Script) -> list[dict]:
    """Nothing opens below the 10 mm rule: a slab over each wall's thickness, from over the skirt's foot to
    open_min, on the walls' flats (r_plan in from the corners)."""
    import shape_study_check as C
    z0, z1 = "reveal + bed_chamfer", "open_min"
    return [C.box("low_front", "r_plan", 0, z0, "case_w - r_plan", "wall", z1),
            C.box("low_rear", "r_plan", "case_d - wall", z0, "case_w - r_plan", "case_d", z1),
            C.box("low_left", 0, "r_plan", z0, "wall", "case_d - r_plan", z1),
            C.box("low_right", "case_w - wall", "r_plan", z0, "case_w", "case_d - r_plan", z1)]


def board_column(s: Script) -> list[dict]:
    """The board's way in: its outline from where it rests to over the case."""
    import shape_study_check as C
    return [C.box("board_in", "board_x0", "board_y0", "board_z0", "board_x1", "board_y1", "case_h + 5")]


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
