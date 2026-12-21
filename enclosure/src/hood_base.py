"""Mini B revision 1's form helpers (docs/superpowers/specs/2026-12-19-mini-b-revision-design.md, "Parts and
printing", "Form", "Joint", "Labels"): the hood (front, top, left and right walls) with a return frame round the back,
the L-shaped base (floor and back wall) whose back wall runs in the frame's grooves, the plate bevels, a locking snap,
inlaid labels and the band holes. `shape_study` and `shape_layout_b1` are imported, not edited (model A does not change).

Frame as `shape_study`: x right, y from the front face (0) to the back face (D), z up from the shelf. The hood prints
front face down (its "up" in print is +y: anything facing -y inside the hood is an underside); the base prints floor
down (+z up). Every overhang is >= 45 deg or a bridge <= 10 mm held at both ends.

The back seam. The base's back wall (`wall` thick, its face flush with the hood's back face at y = D) fills the panel
(`panel_exprs`, Task 1's `panel`). The hood's back is cut open over the panel grown by `groove_play`; what is left is
the frame: the back rounds and `frame_lip` - `groove_play` of flat. The frame is `frame_t` deep at its edge (from the
back face in), and its inside is a 45 deg slope down to the side walls and the roof, so it prints face down. Each side
of the frame and the top return carry a groove (`groove_profile`): `groove_d + groove_play` deep past the frame's
edge, `groove_w` wide at its mouth, `groove_lip` behind the back face, its roof at 45 deg (the roof is an underside in
the hood's print). The back wall's side and top edges carry tongues (`tongue_profile`): the groove less
`groove_play` all round, reaching `groove_d` past the frame's edge; behind the wall they stand proud of its inner
face as a rib whose underside is 45 deg (the top tongue's underside in the base's print). The side grooves are open
at the bottom: the hood slides down onto the base, the side tongues run up the side grooves and the top tongue enters
the top groove at the end of the travel.

Plate bevels. The hood's front perimeter: the front edges of a box are chamfered (45 deg) and the round put on the
chamfer's inner edge, so each round turns through 45 deg and ends in a 45 deg facet `plate_bevel` high at the plate
(the chamfer is `plate_bevel + r * (1 - sqrt(2) / 2)`, r the round's radius). SolidCraft's fillets fail at the front
top corners on one body, so the front is a separate envelope (`hood_env`) intersected with the rounded block, whose own
front rounds lie ahead of the face. The base's foot is only `reveal` thick: its bottom perimeter takes
min(plate_bevel, bed_chamfer); under the back wall, where the reveal would be a flat overhang in the base's print, the
reveal is a 45 deg bevel instead.

The locking snap (`lock_snap`): a cantilever on the hood's side wall, rooted at its front end (so it grows up from its
root in the hood's print), `snap_arm` long along y, `wall` thick, `snap_len` high, an air gap `lock_gap` from the wall.
Past the arm a catch `snap_len - 2 clr_snap` long stands `lock_d + clr_snap` proud of the tab's inner face: square on
top (the hold), a 45 deg lead-in below. It seats in a pocket in a pad on the base (the rim is notched where the tab
passes, as `shape_study.hand_snap`); the pocket is `snap_len` long and closed at both ends, so its ceiling is a
snap_len bridge in the base's print. snap_len is 6 (mini B revision 1, Task 4: model B's left snap lies under the
SEN66 and below the outlet band's 10 mm line; the hold is still 144 N). A slot `release_w` x `release_t` through the base's floor under the catch takes a 2-3 mm
flat screwdriver, which pushes on the lead-in and cams the tab out of its catch. The slot lies under the catch's
near end, where it binds: the tab bends less there than under the blade (`lock_snap_specs` checks the blade's travel
clears it).

The board's back-wall channel (`board_channel`, spec "Holding the parts"): a rib grown from the back wall's inside
forward to a stop behind the board's rear edge, a parts-face wall `slot_gap` from the bare-face lip, and the lip
sprung: a vertical cantilever rooted at the channel's seat whose bump takes up the channel's play and bends it
`detent_h`, so the board is gripped, not just guided (`detent_specs`: strain, press, hold, push). Everything stands on
a pedestal from the floor, walls vertical and the bump's underside 45 deg, for the base's floor-down print. Model B
(Task 4) builds it without the parts-face wall or the detent, as a plain guide (`board_guide`), and grips the board at
its lower end instead (`board_grip`, Task 4 fix 1: a lip with no reaction wall bends nothing): the same sprung lip and
bump on the bare face, the rigid wall on the parts face in the one strip the board's parts leave free there
(`grip_params`, from the parts' courtyards: `board_courtyards`).

The band holes (`band_holes`) are cut through the wall's local thickness: where a side wall's band reaches the back
frame's 45 deg inside slope, and where the rear band passes behind the back wall's edge tongue rib, the cylinder
starts (or runs) past that material, so every hole opens through.
"""
from __future__ import annotations

import math

import board_sources as BS
import shape_study as SS
import snapfit
from sclib import Param, Script, evaluate, num
from shape_layout_b1 import FORM

TAU_PETG = 20.0        # MPa: a conservative shear strength for printed PETG (bulk tensile about 50 MPa, shear about
#                        0.6 of it; halved again for layer lines and voids)
STROKE_K = 0.135       # the built-in font's stroke per unit of cap height (measured: "I" at 6.0 is 0.813 wide, K 0.1356)
STROKE_MIN = 0.8       # two 0.4 mm lines (spec "Labels")
STROKE_K_THIN = 0.107  # the built-in font's thinnest strokes per unit of cap height: the "2"'s bottom bar (0.652 at 6.0,
#                        0.1086) and its top arch (0.107), measured (tests/enclosure/test_hood_base.py, subscript)
SQ2 = "sqrt(2)"


# --- parameters -------------------------------------------------------------------------------

def _set(s: Script, name: str, value, comment: str, unit: str = "mm") -> None:
    """Add a parameter, or give one an earlier helper (`shape_study.form_params`) defined a new value and comment. A
    value can change only before any feature exists; every parameter's value is evaluated again afterwards."""
    if name not in s.params:
        s.param(name, value, comment, unit=unit)
        return
    if s.features:
        raise RuntimeError(f"{name}: a parameter can be given a new value only before the first feature")
    expression = value if isinstance(value, str) else f"{num(float(value))} {unit}".strip()
    for c in s.commands:
        if c["command"] == "parameters.add" and c["params"]["name"] == name:
            c["params"]["expression"] = expression
            c["params"]["comment"] = comment
    s.params[name] = Param(name, expression, 0.0, unit, comment)
    values: dict[str, float] = {}
    for n, p in s.params.items():
        if p.unit == "deg":
            values[n] = math.radians(p.value)
            continue
        p.value = evaluate(p.expression, values)
        values[n] = p.value


def hood_params(s: Script) -> None:
    """The revision's form sizes, after `shape_study.form_params` (whose r_top, label_depth and label_h they replace)."""
    p = SS._ensure
    _set(s, "r_top", FORM["r_top"], "mini B revision 1: top-edge radius, also on the back's top edge (spec 'Form'); shape_layout_b1.FORM")
    p(s, "frame_lip", FORM["frame_lip"], "mini B revision 1: the hood's back frame returns this far past the back rounds (shape_layout_b1.FORM)")
    p(s, "groove_d", 1.2, "mini B revision 1: the back wall's edge tongues reach this far past the frame's edge into its grooves")
    p(s, "groove_play", "clr_snap", "mini B revision 1: play round a tongue in its groove (a sliding fit, clearances.py clr_snap)")
    p(s, "groove_lip", 0.8, "mini B revision 1: the frame's outer lip between its back face and a groove's mouth (two 0.4 lines)")
    p(s, "groove_w", 2.4, "mini B revision 1: a groove's width at its mouth, across the frame (the tongue's is groove_w - 2 groove_play)")
    p(s, "frame_t", "2 * groove_lip + groove_w", "mini B revision 1: the frame's depth at its edge: the lip, the groove, and as much again behind it")
    p(s, "plate_bevel", 1.0, "mini B revision 1: the 45 deg facet a plate-side round ends in, its height above the plate (spec 'Form')")
    p(s, "corner_blend", 0.8, "mini B revision 1: blend on the hood's front top corner where the side-top and front-top rounds meet in a mitre (SMLib's largest there is 0.83)")
    p(s, "corner_blend_2", 0.5, "mini B revision 1: blend where the side-top round meets the front plan round at the same corner (SMLib's largest there is 0.58)")
    p(s, "cut_over", 1.0, "mini B revision 1: cutting tools and envelopes start this far outside a face (model only)")
    p(s, "blind_skin", 0.6, "mini B revision 1 (Task 4 fix 1): skin a blind band hole leaves on the wall's inner face (three 0.2 layers), where a part faces the hole within clr_holes")
    p(s, "clr_holes", "clr_remove + 0.5", "mini B revision 1: gap next to a wall with holes (clr_remove plus 0.5 for the holes' printed roughness; spec 'Holding the parts')")
    _set(s, "label_depth", 0.6, "mini B revision 1: label inlay depth, three 0.2 mm layers from the face (spec 'Labels')")
    _set(s, "label_h", 6.0, "mini B revision 1: label cap height, so the built-in font's strokes are >= 0.8 (hood_base.STROKE_K 0.135: ceil(0.8 / K, 0.1))")
    _set(s, "label_sub_h", "0.6 * label_h", "mini B revision 1 (owner: a real subscript): the CO2 label's subscript '2', its text height; thickened by label_sub_off its visible cap height is about 0.67 of the label's")
    p(s, "label_sub_off", 0.22, "mini B revision 1: the subscript's outline offset outward, so its thinnest strokes are >= 0.8: (STROKE_MIN 0.8 - STROKE_K_THIN 0.107 x label_sub_h 3.6) / 2 = 0.21, and 0.01 to spare (measured 0.83, test_subscript_stroke_measured)")
    _set(s, "label_sub_drop", "0.35 * label_h", "mini B revision 1: the subscript's baseline under the label's baseline (a typographic subscript: 0.3-0.4 of the cap height)")
    _set(s, "label_sub_w", "0.664 * label_sub_h + 2 * label_sub_off", "the subscript's visible width: the built-in font's '2' (measured: 0.664 x its height) and its offset outline each side")
    _set(s, "snap_len", 6.0, "mini B revision 1 (Task 4): locking snap's height (z) and catch length: model B's left snap lies under the SEN66 and its tab below the outlet band's 10 mm line; hold TAU_PETG x 6 x lock_h = 144 N")
    p(s, "lock_d", 0.45, "mini B revision 1: locking snap's catch depth past the pad's face (the tab's deflection to pass it); Task 4 fix 1: 0.45 so model B's left catch (o_ti + lock_d + clr_snap) passes the SEN66's port-side ribs clr_align off on the way down")
    p(s, "lock_h", 1.2, "mini B revision 1: locking snap's catch height at its root and the pocket's lip above it (the sheared height of the hold)")
    p(s, "lock_gap", "clr_remove + lock_d * (1 + 1.5 * (snap_len - 2 * clr_snap) / snap_arm)",
      "mini B revision 1: air between a locking tab and its wall: the catch's far end deflects lock_d plus the slope at its near end times its length (1.5 lock_d / snap_arm per mm), plus clr_remove")
    p(s, "release_w", 3.2, "mini B revision 1: release slot length through the base's floor (a 2-3 mm flat screwdriver)")
    p(s, "release_t", 1.2, "mini B revision 1: release slot width through the base's floor")


def lock_snap_specs(v) -> dict:
    """The locking snap's numbers (`v` evaluates parameter expressions): a PETG cantilever snap_len wide (z), wall thick,
    snap_arm long to the catch. strain = 1.5 t lock_d / L^2; hold (the pocket's lip, or the catch's root, sheared)
    = TAU_PETG * snap_len * lock_h; push (assembly, both sides together) = `shape_study.hand_snap_specs`' release
    formula with lock_d: 2 k lock_d (1 + mu) / (1 - mu), k = 3 E I / L^3, I = b t^3 / 12."""
    b, L, t, d = v("snap_len"), v("snap_arm"), v("wall"), v("lock_d")
    k = 3.0 * snapfit.E_PETG * (b * t ** 3 / 12.0) / L ** 3
    mu = math.tan(math.radians(snapfit.FRICTION_DEG))
    out = {"arm": L, "strain": 1.5 * t * d / L ** 2, "k_n_per_mm": k, "hold_n": TAU_PETG * b * v("lock_h"),
           "push_n": 2.0 * k * d * (1.0 + mu) / (1.0 - mu)}
    out.update(release_specs(v))
    return out


def release_specs(v) -> dict:
    """Release through the floor slot: the blade pushes up on the catch's 45 deg lead-in at the slot's middle (a from
    the tab's root) and keeps contact while the tab there moves less than hc = lock_d + clr_snap (the lead-in's run).
    A cantilever loaded at a bends at x <= a by delta(x) = delta(a) x^2 (3a - x) / (2 a^3); beyond a by
    delta(a) (3x - a) / (2a). The catch stands proud of the pad's face by min(x - L - clr_snap, lock_d) at x from the
    root (its near end tapered at 45 deg from L), so the blade must give delta(a) >= that / the bend ratio at every x;
    the worst is where the full depth begins, x = L + hc. release_ok: that is under hc; the far end's travel then
    must fit in lock_gap (the flex room) and the root strain stay under STRAIN_MAX."""
    L, t, d, cs = v("snap_arm"), v("wall"), v("lock_d"), v("clr_snap")
    hc, clen = d + cs, v("snap_len") - 2 * cs
    a = L + hc + v("release_w") / 2

    def ratio(x):
        return x * x * (3 * a - x) / (2 * a ** 3) if x <= a else (3 * x - a) / (2 * a)

    xs = [L + cs + i * (clen - cs) / 400 for i in range(1, 401)] + [L + hc]     # and the full depth's start exactly
    need = max(min(x - L - cs, d) / ratio(x) for x in xs)
    far = need * ratio(L + clen)
    return {"release_at": a, "release_d": need, "release_room": hc, "release_margin": hc - need,
            "release_far_d": far, "release_strain": 1.5 * t * need / a ** 2,
            "release_ok": need < hc and far <= v("lock_gap") and 1.5 * t * need / a ** 2 <= snapfit.STRAIN_MAX}


def channel_params(s: Script) -> None:
    """The board's back-wall channel (spec 'Holding the parts', board): sizes as model B's floor slots, and the sprung
    lip's detent (`board_channel`, `detent_specs`)."""
    p = SS._ensure
    p(s, "board_t", BS.MAIN["thickness"], "main board thickness (interface.yaml mechanical.main)")
    p(s, "board_t_tol", 0.16, "main board thickness tolerance, +-10 % (JLCPCB's for boards >= 1.0 mm; to confirm with the fab)")
    p(s, "slot_t", 1.2, "board slots: lip, toe and stop thickness")
    p(s, "slot_gap", "board_t + 2 * clr_align", "board slots: the channel's width (brief: 1.6 + 2 clr_align)")
    p(s, "slot_grip", 4.0, "board slots: how far the lips and toes hold the edge, in from it")
    p(s, "detent_h", 0.3, "board channel detent: the sprung lip's deflection with a nominal board in (the grip's bite); the bump stands detent_h + slot_gap - board_t proud of the lip, the channel's play taken up")
    p(s, "detent_arm", 7.0, "board channel detent: the sprung lip's length from its root (the channel's seat) to the bump; strain 1.5 slot_t (detent_h + board_t_tol) / detent_arm^2 <= snapfit.STRAIN_MAX (hood_base.detent_specs)")
    p(s, "detent_w", 3.0, "board channel detent: the sprung lip's width along the board's edge strip (y), inside slot_grip")
    p(s, "detent_slit", 0.6, "board channel detent: the gap between the sprung lip and the channel's stop, wide enough that a 0.4 nozzle leaves it open")


def detent_specs(v, width: str = "detent_w") -> dict:
    """The board channel's sprung lip (`v` evaluates parameter expressions): a PETG cantilever detent_w wide (y),
    slot_t thick (x), detent_arm from its root to the bump, k = 3 E I / L^3, I = b t^3 / 12. The bump takes up the
    channel's play and deflects the lip d = detent_h with a nominal board in (detent_h + board_t_tol with a thick
    one, detent_h - board_t_tol with a thin one). strain = 1.5 t d / L^2; press = k d; hold (the board sliding out
    with the base tilted or shaken) = 2 mu press, friction on the bump and on the parts-face wall; push (the board
    going in over the 45 deg lead-in) = press ((1 + mu) / (1 - mu) + mu), the lead-in plus the wall's friction."""
    b, L, t = v(width), v("detent_arm"), v("slot_t")
    d, tol = v("detent_h"), v("board_t_tol")
    k = 3.0 * snapfit.E_PETG * (b * t ** 3 / 12.0) / L ** 3
    mu = math.tan(math.radians(snapfit.FRICTION_DEG))
    push = (1.0 + mu) / (1.0 - mu) + mu
    return {"arm": L, "k_n_per_mm": k, "bump": v("detent_h + slot_gap - board_t"),
            "strain": 1.5 * t * d / L ** 2, "strain_max": 1.5 * t * (d + tol) / L ** 2,
            "press_n": k * d, "hold_n": 2.0 * mu * k * d, "hold_min_n": 2.0 * mu * k * max(d - tol, 0.0),
            "push_n": k * d * push, "push_max_n": k * (d + tol) * push}


# --- the board's grip at its lower end (mini B revision 1, Task 4 fix 1) -------------------------------

# KiCad's stock footprints on the main board (hardware/src/main/*.yaml `footprint:`): their F.CrtYd half sizes
# (x, y) in the footprint's frame, from KiCad 8's Resistor_SMD / Capacitor_SMD / Connector_PinHeader libraries
STOCK_CRTYD = {
    "R_0402_1005Metric": ((-0.93, -0.47), (0.93, 0.47)),
    "C_0402_1005Metric": ((-0.91, -0.46), (0.91, 0.46)),
    "R_0603_1608Metric": ((-1.48, -0.73), (1.48, 0.73)),
    "C_0603_1608Metric": ((-1.48, -0.73), (1.48, 0.73)),
    "C_0805_2012Metric": ((-1.70, -0.98), (1.70, 0.98)),
    "PinHeader_1x06_P2.54mm_Vertical": ((-1.8, -1.8), (1.8, 14.5)),
}
HOLES = ("MountingHole_2.2mm_M2",)          # NPTH holes, nothing on the face: not parts


def _stock_footprints() -> dict:
    import yaml
    out = {}
    for f in sorted(BS.LAYOUT_MAIN.glob("*.yaml")):
        if f.name == "layout.yaml":
            continue
        for ref, part in ((yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("parts") or {}).items():
            if isinstance(part, dict) and part.get("footprint"):
                out[ref] = part["footprint"].split(":", 1)[1]
    return out


def board_courtyards() -> dict:
    """{ref: ((X0, Y0), (X1, Y1))}: every main-board part's courtyard in the board's frame (interface.yaml: X along
    the board from its J2/J4 end, Y from its rear edge (J1) to its front edge), from layout.yaml: the airq library's
    footprints by `board_sources.layout_part`, KiCad's stock ones by STOCK_CRTYD (turned by the placement's
    rotation, multiples of 90 deg). The mounting holes (HOLES) are left out."""
    stock = _stock_footprints()
    out = {}
    for ref, at in BS._placements().items():
        fp = stock.get(ref)
        if fp in HOLES:
            continue
        if fp is None:
            out[ref] = BS.layout_part(ref)["box"]
            continue
        a = at["at"] if isinstance(at, dict) else at
        x, y, rot = a
        (cx0, cy0), (cx1, cy1) = STOCK_CRTYD[fp]
        r = round(rot) % 360
        pts = [(cx0, cy0), (cx1, cy1)]
        pts = {0: pts, 90: [(cy0, -cx1), (cy1, -cx0)], 180: [(-cx1, -cy1), (-cx0, -cy0)], 270: [(-cy1, cx0), (-cy0, cx1)]}[r]
        (px0, py0), (px1, py1) = pts
        out[ref] = ((x + min(px0, px1), y + min(py0, py1)), (x + max(px0, px1), y + max(py0, py1)))
    return out


def grip_params(s: Script) -> None:
    """The grip's strip on the board's lower end: between the ESP32 module's courtyard (U3, toward the rear edge) and
    R11's (toward the front), clr_align off each; the only strip of the lower end the parts leave free across the
    board (`board_courtyards`; the floor slots hold the edges). World y = board_y1 - Y. And the grip's wall."""
    cy = board_courtyards()
    u3, r11 = cy["U3"], cy["R11"]
    p = SS._ensure
    p(s, "grip_y0", f"board_y1 - ({r11[0][1]} - clr_align)",
      f"mini B revision 1 (Task 4 fix 1): the board grip's front side, clr_align behind R11's courtyard (layout.yaml R11, 0402, Y {r11[0][1]:.2f})")
    p(s, "grip_y1", f"board_y1 - ({u3[1][1]} + clr_align)",
      f"mini B revision 1 (Task 4 fix 1): the board grip's rear side, clr_align in front of the ESP32 module's courtyard (layout.yaml U3, Y {u3[1][1]:.2f})")
    p(s, "grip_w", "grip_y1 - grip_y0", "derived: the grip's sprung lip's and wall's width along y")
    p(s, "grip_wall_t", 3.0, "mini B revision 1 (Task 4 fix 1): the grip's parts-face wall thickness (x): 12 x stiffer than the sprung lip over its height, so the lip takes the bump's deflection")


def _grip(x0: str, z0: str) -> dict:
    """The grip's expressions: x0 the board's bare face, z0 its lower end (the seat, the lip's root)."""
    c = {"z0": z0}
    c["x_lip1"] = f"({x0}) - clr_align"
    c["x_lip0"] = f"({c['x_lip1']}) - slot_t"
    c["x_wall0"] = f"({c['x_lip1']}) + slot_gap"            # clr_align off the board's parts face
    c["x_wall1"] = f"({c['x_wall0']}) + grip_wall_t"
    c["z_bump"] = f"({z0}) + detent_arm"
    c["bump_h"] = "(detent_h + slot_gap - board_t)"
    c["z_top"] = f"({c['z_bump']}) + {c['bump_h']}"
    return c


def board_grip(s: Script, tag: str, x0: str, z0: str, target: str) -> dict:
    """The board's grip at its lower end on `target` (mini B revision 1, Task 4 fix 1), over the strip grip_y0..grip_y1
    (`grip_params`): a pedestal from the floor to the seat z0 (the board's lower end rests on it), on it a sprung lip
    on the board's bare face (slot_t thick, rooted at z0) with the detent bump detent_arm up, and facing it across
    slot_gap a rigid wall on the parts face from the floor to the bump's top: with the board in, the bump bends the
    lip detent_h against the wall (`detent_specs(v, "grip_w")`), so the base holds the board with the hood off. Walls
    vertical and the bump's underside 45 deg (floor-down print). Returns `_grip`'s expressions."""
    c = _grip(x0, z0)
    y0, y1 = "grip_y0", "grip_y1"
    xl0, xl1, xw0, xw1, zt = c["x_lip0"], c["x_lip1"], c["x_wall0"], c["x_wall1"], c["z_top"]
    s.box(f"{tag} pedestal", [xl0, y0, "wall - 0.3"], [f"({xw1}) - ({xl0})", "grip_w", f"({z0}) - (wall - 0.3)"],
          operation="join", targets=[target])
    s.box(f"{tag} wall", [xw0, y0, "wall - 0.3"], [f"({xw1}) - ({xw0})", "grip_w", f"({zt}) - (wall - 0.3)"],
          operation="join", targets=[target])
    with s.sketch(f"{tag} lip outline", "XY", offset=z0) as sk:
        sk.rect(xl0, y0, xl1, y1)
    s.extrude(f"{tag} lip", f"{tag} lip outline", f"({zt}) - ({z0})", operation="join", targets=[target])
    zb, hb = c["z_bump"], c["bump_h"]
    with s.sketch(f"{tag} detent outline", SS._XZ, offset=f"-({y0})") as sk:
        sk.polyline([(f"({xl1}) - 0.3", f"({zb}) - {hb}"), (xl1, f"({zb}) - {hb}"), (f"({xl1}) + {hb}", zb),
                     (xl1, f"({zb}) + {hb}"), (f"({xl1}) - 0.3", f"({zb}) + {hb}")])
    s.extrude(f"{tag} detent", f"{tag} detent outline", "grip_w", operation="join", targets=[target], direction="negative")
    return c


def board_guide(s: Script, tag: str, x0: str, y_edge: str, z0: str, z1: str, target: str) -> dict:
    """The back-wall guide on the board's rear edge (Task 4 fix 1: no detent; the grip holds the board): `board_channel`
    without the parts-face wall or the detent, from the seat z0 to z1, and a web over the lip's slit tying the lip to
    its stop over its height (a guide, not a spring)."""
    c = board_channel(s, tag, x0, y_edge, z0, z1, target, parts_wall=False, detent=False)
    s.box(f"{tag} web", [c["x_lip0"], c["y_lip1"], "wall - 0.3"],
          [f"({c['x_lip1']}) - ({c['x_lip0']})", f"({c['y_stop']}) + 0.3 - ({c['y_lip1']})", f"({z1}) - (wall - 0.3)"],
          operation="join", targets=[target])
    return c


def label_size_ok(v) -> bool:
    """Every stroke of the labels is at least 0.8 mm: CO and PM2.5's stems at label_h, and the subscript's thinnest
    strokes at its own height with its outline offset label_sub_off each side."""
    return (STROKE_K * v("label_h") >= STROKE_MIN - 1e-9
            and STROKE_K_THIN * v("label_sub_h") + 2 * v("label_sub_off") >= STROKE_MIN - 1e-9)


def subscript_sketch(sk, text: str, x: str, z: str) -> None:
    """The subscript in an open sketch of its own: `text` centred on x, its baseline at z (expressions), label_sub_h
    high, its outline offset label_sub_off outward (its strokes >= STROKE_MIN), so the sketch has two profiles, the
    glyph and the ring round it: extrude both (profiles [0, 1]). Its curves are the sketch's first, so the outline's
    chain begins at "l1" (the built-in font's "2" and "I" both begin with a line)."""
    v = sk.s.v
    sk.text(text, (x, z), "label_sub_h")
    sk.offset("l1", "label_sub_off", (v(x) - v("label_sub_h"), v(z) - v("label_sub_h")))


# --- profiles (s outward from the panel's edge, d in from the back face) ----------------------------

def panel_exprs() -> tuple[str, str, str, str]:
    """(x0, x1, z0, z1): the back wall's face inside the frame, as expressions (Task 1's `panel`)."""
    return "r_plan + frame_lip", "case_w - r_plan - frame_lip", "reveal", "case_h - r_top - frame_lip"


def _groove() -> list[tuple[str, str]]:
    """A groove in the frame: its roof at 45 deg from the mouth (s = groove_play, d = groove_lip) to its bottom
    groove_d + groove_play further out; begun at s 0, inside the opening."""
    return [("0", "groove_lip - groove_play"),
            ("2 * groove_play + groove_d", "groove_lip + groove_play + groove_d"),
            ("2 * groove_play + groove_d", "groove_lip + groove_w"),
            ("0", "groove_lip + groove_w")]


_ROOF = f"groove_lip - groove_play + groove_play * {SQ2}"     # the tongue's roof at s 0: groove_play (normal) inside the groove's


def _tongue() -> list[tuple[str, str]]:
    """A tongue on the back wall's edge: the groove less groove_play all round, from inside the wall (s < 0) to
    groove_d past the frame's edge; behind the wall (d > wall) a rib whose underside is 45 deg."""
    t1 = "groove_lip + groove_w - groove_play"
    return [("-groove_play", f"{_ROOF} - groove_play"),
            ("groove_play + groove_d", f"{_ROOF} + groove_play + groove_d"),
            ("groove_play + groove_d", t1),
            (f"{t1} - 2 * wall", t1),
            ("-wall", "wall"),
            ("-wall", f"{_ROOF} - groove_play")]


def groove_profile(v) -> list[tuple[float, float]]:
    return [(v(a), v(b)) for a, b in _groove()]


def tongue_profile(v) -> list[tuple[float, float]]:
    return [(v(a), v(b)) for a, b in _tongue()]


def _side(prof, x_edge: str, sign: int):
    """Profile (s, d) to world (x, y) on a side of the panel: x = edge - s (left, sign -1) or edge + s (right)."""
    op = "-" if sign < 0 else "+"
    return [(f"({x_edge}) {op} ({a})", f"case_d - ({b})") for a, b in prof]


def _top(prof, z_edge: str):
    """Profile (s, d) to (y, z) above the panel's top edge."""
    return [(f"case_d - ({b})", f"({z_edge}) + ({a})") for a, b in prof]


# --- the hood and the L-base ------------------------------------------------------------------------

PLATES = ("bevel", "fillet")


def hood_and_lbase(s: Script, W, D, H, plate: str = "bevel") -> None:
    """Bodies `shell` (the hood) and `base` (foot, floor, rim and back wall) for a W x D x H case. `plate`: "bevel"
    (B: each plate-side round ends in a 45 deg facet plate_bevel high) or "fillet" (mini A revision, owner
    2026-12-20: "no 45 deg facet, fillets alone are fine": plain quarter rounds at the plate, the front corners as
    the back ones, the skirt's front edge and the base's bottom perimeter filleted bed_chamfer)."""
    if plate not in PLATES:
        raise ValueError(f"plate: {plate!r} is not one of {PLATES}")
    SS._ensure(s, "case_w", W, "mini B revision 1: case width (x), the hood's outer size")
    SS._ensure(s, "case_d", D, "mini B revision 1: case depth (y), the hood's outer size")
    SS._ensure(s, "case_h", H, "mini B revision 1: case height (z), the hood's outer size")
    _hood(s, plate)
    _frame(s)
    _base(s, plate)
    s.combine("Frame join", "shell", ["frame_fill"], "join")
    _grooves(s)
    _back_wall(s)


def _hood(s: Script, plate: str = "bevel") -> None:
    w, d, h = s.v("case_w"), s.v("case_d"), s.v("case_h")
    if plate == "fillet":
        # plain rounds: the block from the face, its front corners as its back ones (plan rounds, then the top rounds
        # round the whole top as one chain); no envelope and no corner blends (probe 2026-12-20: with plain rounds
        # the envelope's front-top round meets the side-top round tangentially, nothing for a blend to round)
        SS.rounded_block(s, "Shell", 0, 0, 0, "case_w", "case_d", "case_h", "shell")
    else:
        # the rounded block, run on ahead of the face so its front rounds lie outside it; the front comes from the
        # envelope
        SS.rounded_block(s, "Shell", 0, "-(r_plan + 1)", 0, "case_w", "case_d", "case_h", "shell")
        s.box("Hood bevel envelope", [0, 0, "-cut_over"], ["case_w", "case_d + 1", "case_h + 1"], body="hood_env")
        cs, ct = f"plate_bevel + r_plan * (1 - {SQ2} / 2)", f"plate_bevel + r_top * (1 - {SQ2} / 2)"
        s.chamfer("Hood plate bevel", [[0.0, 0.0, h / 2], [w, 0.0, h / 2]], cs, body="hood_env")
        s.chamfer("Hood plate bevel top", [[w / 2, 0.0, h]], ct, body="hood_env")
        s.fillet("Hood front plan fillet", [[0.0, s.v(cs), h / 2], [w, s.v(cs), h / 2]], "r_plan", body="hood_env")
        s.fillet("Hood front top fillet", [[w / 2, s.v(ct), h]], "r_top", body="hood_env")
        rt, rp = s.v("r_top"), s.v("r_plan")
        yc_top = s.v(ct) - rt + rt * math.sqrt(2)     # the front-top round's axis (y): its chamfer face's tangent point
        yc_plan = s.v(cs) - rp + rp * math.sqrt(2)    # the front plan round's axis (y)
        s.combine("Hood bevel", "shell", ["hood_env"], "intersect")
    s.shell("Shell hollow", [[w / 2, d / 2, 0.0]], "wall")
    s.box("Shell skirt trim", ["-wall", "-wall", "-wall"], ["case_w + 2 * wall", "case_d + 2 * wall", "reveal + wall"],
          operation="cut", targets=["shell"])
    if plate == "fillet":
        s.fillet("Shell face fillet", [[w / 2, 0.0, s.v("reveal")]], "bed_chamfer", body="shell")
    else:
        s.chamfer("Shell face chamfer", [[w / 2, 0.0, s.v("reveal")]], "bed_chamfer", body="shell")
        _corner_blends(s, yc_top, yc_plan)       # after the shell: its offset collapses on blends thinner than the wall


def _corner_blends(s: Script, yc_top: float, yc_plan: float) -> None:
    """Soften the two ridges at each front top corner. The block's side-top round (r_top, along y) meets the
    envelope's front-top round (r_top, along x) in a mitre, and the front plan round (r_plan, along z) in a second
    ridge; their dihedral grows from 0 (tangent, at their far ends) to about 60 deg where they meet. SMLib cannot
    build the three rounds and the facets as one blend (every order fails), so each ridge gets the largest blend it
    takes. Picks: a point on each ridge, from the rounds' axes (yc_top: the front-top round's axis y, at z = h - r_top;
    yc_plan: the front plan round's, at x = r_plan)."""
    w, h, rt, rp = s.v("case_w"), s.v("case_h"), s.v("r_top"), s.v("r_plan")
    t = 1.2                                           # on the mitre: the rounds' common angle from the horizontal
    mitre = (rt - rt * math.cos(t), yc_top - rt * math.cos(t), h - rt + rt * math.sin(t))
    dz = 0.465 * rt                                   # on the second ridge, partway up the side-top round
    x2 = rt - math.sqrt(rt ** 2 - dz ** 2)
    ridge = (x2, yc_plan - math.sqrt(rp ** 2 - (x2 - rp) ** 2), h - rt + dz)
    both = lambda p: [[p[0], p[1], p[2]], [w - p[0], p[1], p[2]]]   # noqa: E731
    s._feature("solid.fillet", "Hood corner blend", {"edges": both(mitre), "radius": "corner_blend",
                                                     "tangent_chain": False, "body": "shell"})
    s.fillet("Hood corner blend 2", both(ridge), "corner_blend_2", body="shell")


def _frame_extent() -> tuple[str, str, str, str]:
    """(left frame edge x, right frame edge x, top frame edge z, the 45 deg run that takes the slope past every inside
    face)."""
    x0, x1, _, z1 = panel_exprs()
    xf0, xf1, zf = f"({x0}) - groove_play", f"({x1}) + groove_play", f"({z1}) + groove_play"
    run = f"(max({xf0}, case_h - ({zf})) - wall / 2 + 1)"
    return xf0, xf1, zf, run


def _frame(s: Script) -> None:
    """Body `frame_fill`: the frame's material inside the hood's wall (from the wall's mid-plane in), less the opening
    and the 45 deg slopes; joined to the shell after the base's core is cleared round it. The back opening is cut
    through the shell too."""
    w, d, h = s.v("case_w"), s.v("case_d"), s.v("case_h")
    xf0, xf1, zf, run = _frame_extent()
    dmax = f"frame_t + {run}"
    s.box("Frame fill block", ["wall / 2", f"case_d - ({dmax})", "reveal"],
          ["case_w - wall", f"({dmax}) - wall / 2", "case_h - reveal - wall / 2"], body="frame_fill")
    Y1, Z1, X0, X1 = d - s.v("wall / 2"), h - s.v("wall / 2"), s.v("wall / 2"), w - s.v("wall / 2")
    s.fillet("Frame fill plan fillet", [[X0, Y1, h / 2], [X1, Y1, h / 2]], "r_plan - wall / 2", body="frame_fill")
    ym = d - s.v(dmax) / 2
    s.fillet("Frame fill top fillet", [[w / 2, Y1, Z1], [X0, ym, Z1], [X1, ym, Z1]], "r_top - wall / 2", body="frame_fill")
    # the opening: the panel grown by groove_play, through the back wall and the frame's depth
    s.box("Back opening", [xf0, "case_d - frame_t - 1", "-cut_over"], [f"({xf1}) - ({xf0})", "frame_t + 2", f"({zf}) + cut_over"],
          operation="cut", targets=["shell", "frame_fill"])
    # the 45 deg slopes: past frame_t the opening grows by as much as it goes deeper (a frustum), sides, top, corners
    ft, deep = "case_d - frame_t", f"case_d - ({dmax})"
    sides = [(xf0, ft), (xf1, ft), (f"({xf1}) + {run}", deep), (f"({xf0}) - {run}", deep)]
    top = [(ft, zf), (deep, f"({zf}) + {run}"), (deep, "-cut_over"), (ft, "-cut_over")]
    with s.sketch("Frame side outline", "XY", offset="-cut_over") as sk:
        sk.polyline(sides)
    s.extrude("Frame side slope", "Frame side outline", f"({zf}) + cut_over", operation="cut", targets=["frame_fill"])
    with s.sketch("Frame top outline", "YZ", offset=xf0) as sk:
        sk.polyline(top)
    s.extrude("Frame top slope", "Frame top outline", f"({xf1}) - ({xf0})", operation="cut", targets=["frame_fill"])
    # the corners (outside the opening's width, above its top): both slopes at once
    with s.sketch("Frame corner side outline", "XY", offset=zf) as sk:
        sk.polyline(sides)
    s.extrude("Frame corner", "Frame corner side outline", f"case_h + 1 - ({zf})", body="frame_corner")
    with s.sketch("Frame corner top outline", "YZ", offset="-cut_over") as sk:
        sk.polyline(top)
    s.extrude("Frame corner top", "Frame corner top outline", "case_w + 2 * cut_over", operation="intersect", targets=["frame_corner"])
    s.combine("Frame corner cut", "frame_fill", ["frame_corner"], "cut")


def _base(s: Script, plate: str = "bevel") -> None:
    """The base's foot, floor and hollow rim (as `shape_study.shell_and_base`), its core cleared round the frame by
    clr_snap, and its bottom perimeter bevelled (plate "fillet": filleted)."""
    w, d = s.v("case_w"), s.v("case_d")
    rv = s.v("reveal")
    ins = "wall + clr_snap"
    pk = f"({ins}) + wall"

    def offset_r(inset):
        r = f"r_plan - ({inset})"
        return r if s.v(r) > 0 else None

    SS.rounded_block(s, "Base foot", "reveal", "reveal", 0, "case_w - reveal", "case_d - reveal", "reveal", "base",
                     r=offset_r("reveal"), r_top=None)
    SS.rounded_block(s, "Base core", ins, ins, "reveal", f"case_w - ({ins})", f"case_d - ({ins})", "wall + rim_h", "base_core",
                     r=offset_r(ins), r_top=None)
    SS.rounded_block(s, "Base pocket", pk, pk, "wall", f"case_w - ({pk})", f"case_d - ({pk})", "wall + rim_h + 1", "base_pocket",
                     r=offset_r(pk), r_top=None)
    s.combine("Base rim hollow", "base_core", ["base_pocket"], "cut")
    # clear the core and rim round the hood's frame (its fill reaches in at the back corners)
    s._feature("solid.combine", "Base frame clearance", {"target": "base_core", "tools": ["frame_fill"], "operation": "cut",
                                                         "keep_tools": True, "offset": "clr_snap"})
    s.combine("Base join", "base", ["base_core"], "join")
    # inside the panel no hood material lies behind the core (the back is open there), so the floor and rim run on
    # into the back wall: the wall is fused to them over the panel's width, not hung on the foot alone. The clr_snap
    # inset stays only outside the panel, where the hood's frame is. The bridge reaches wall / 2 into the wall.
    x0, x1, _, _ = panel_exprs()
    s.box("Base back bridge", [x0, f"case_d - ({ins}) - 0.1", "reveal"],
          [f"({x1}) - ({x0})", f"({ins}) + 0.1 - wall / 2", "wall + rim_h - reveal"], operation="join", targets=["base"])
    edges = [[w / 2, rv, 0.0], [w / 2, d - rv, 0.0], [rv, d / 2, 0.0], [w - rv, d / 2, 0.0]]
    if plate == "fillet":
        s.fillet("Base plate fillet", edges, "min(bed_chamfer, reveal)", body="base")
    else:
        s.chamfer("Base plate bevel", edges, "min(plate_bevel, bed_chamfer)", body="base")


def _grooves(s: Script) -> None:
    x0, x1, _, z1 = panel_exprs()
    g = _groove()
    with s.sketch("Groove side outline", "XY", offset="-cut_over") as sk:
        sk.polyline(_side(g, x0, -1))
        sk.polyline(_side(g, x1, 1))
    s.extrude("Groove side", "Groove side outline", f"({z1}) + 3 * groove_play + groove_d + cut_over", operation="cut", targets=["shell"])
    reach = "2 * groove_play + groove_d"
    with s.sketch("Groove top outline", "YZ", offset=f"({x0}) - ({reach})") as sk:
        sk.polyline(_top(g, z1))
    s.extrude("Groove top", "Groove top outline", f"({x1}) - ({x0}) + 2 * ({reach})", operation="cut", targets=["shell"])


def _back_wall(s: Script) -> None:
    """The base's back wall: `wall` thick over the panel, its face at y = D, its foot a 45 deg reveal over the base's
    foot; the side and top tongues."""
    x0, x1, z0, z1 = panel_exprs()
    with s.sketch("Base back wall outline", "YZ", offset=x0) as sk:
        sk.polyline([("case_d - wall", z0), ("case_d - reveal", z0), ("case_d", f"2 * ({z0})"), ("case_d", z1), ("case_d - wall", z1)])
    s.extrude("Base back wall", "Base back wall outline", f"({x1}) - ({x0})", operation="join", targets=["base"])
    t = _tongue()
    with s.sketch("Tongue side outline", "XY", offset=z0) as sk:
        sk.polyline(_side(t, x0, -1))
        sk.polyline(_side(t, x1, 1))
    s.extrude("Tongue side", "Tongue side outline", f"({z1}) - ({z0})", operation="join", targets=["base"])
    with s.sketch("Tongue top outline", "YZ", offset=x0) as sk:
        sk.polyline(_top(t, z1))
    s.extrude("Tongue top", "Tongue top outline", f"({x1}) - ({x0})", operation="join", targets=["base"])


# --- the locking snap --------------------------------------------------------------------------------

def _lock(side: str, at: str, z: str) -> dict:
    """The snap's expressions on one side wall: inward offsets o from the wall's outside, y along it, z up."""
    if side not in ("left", "right"):
        raise ValueError(f"lock_snap: unknown side {side!r} (left or right)")
    c0, sg = ("0", 1) if side == "left" else ("case_w", -1)
    g = {"c0": c0, "sg": sg}
    g["o_to"], g["o_ti"] = "wall + lock_gap", "2 * wall + lock_gap"
    g["o_pf"] = f"({g['o_ti']}) + clr_snap"
    g["hc"] = "(lock_d + clr_snap)"
    g["clen"] = "(snap_len - 2 * clr_snap)"
    tlen = f"(snap_arm + {g['clen']})"
    g["y_r"] = f"({at}) - {tlen} / 2"
    g["y_c"] = f"({g['y_r']}) + snap_arm"
    g["y_f"] = f"({g['y_r']}) + {tlen}"
    g["w45"] = f"({g['o_ti']}) - wall + 0.3"
    g["z_t"] = f"({z}) - lock_h"
    g["z"] = f"({z})"
    return g


def _pos(g, o: str) -> str:
    return f"({g['c0']}) + ({g['sg']}) * ({o})"


def _obox(g, o0, o1, y0, y1, z0, z1):
    """(corner, size) of a box between inward offsets o0..o1, y0..y1, z0..z1."""
    lo = f"({g['c0']}) + ({o0})" if g["sg"] == 1 else f"({g['c0']}) - ({o1})"
    return [lo, y0, z0], [f"({o1}) - ({o0})", f"({y1}) - ({y0})", f"({z1}) - ({z0})"]


def lock_snap(s: Script, side: str, at: str, z: str) -> None:
    """The locking snap on the hood's `side` ("left" or "right") wall, centred `at` along y, the catch's square face at
    height `z` (all expressions); its pad, pocket and release slot on the base."""
    g = _lock(side, at, z)
    pos = lambda o: _pos(g, o)                                           # noqa: E731
    # the tab and its root web (the web's underside 45 deg, from the wall), joined to the shell
    with s.sketch(f"Lock tab {side} outline", "XY", offset=g["z_t"]) as sk:
        sk.polyline([(pos("wall - 0.3"), f"({g['y_r']}) - ({g['w45']})"), (pos(g["o_ti"]), g["y_r"]), (pos(g["o_ti"]), g["y_f"]),
                     (pos(g["o_to"]), g["y_f"]), (pos(g["o_to"]), g["y_r"]), (pos("wall - 0.3"), g["y_r"])])
    s.extrude(f"Lock tab {side}", f"Lock tab {side} outline", "snap_len", operation="join", targets=["shell"])
    # the catch: square on top, 45 deg lead-in below, on the tab's inner face past the arm
    zt, zc, oti, hc = g["z_t"], g["z"], g["o_ti"], g["hc"]
    with s.sketch(f"Lock catch {side} outline", SS._XZ, offset=f"-({g['y_c']})") as sk:
        sk.polyline([(pos(f"({oti}) - 0.3"), zt), (pos(f"({oti}) - 0.3"), zc), (pos(f"({oti}) + {hc}"), zc),
                     (pos(f"({oti}) + {hc}"), f"({zt}) + {hc}"), (pos(oti), zt)])
    s.extrude(f"Lock catch {side}", f"Lock catch {side} outline", g["clen"], operation="join", targets=["shell"], direction="negative")
    # its front end (an underside in the hood's print) at 45 deg
    yc = g["y_c"]
    with s.sketch(f"Lock catch {side} taper outline", "XY", offset=f"({zt}) - 0.1") as sk:
        sk.polyline([(pos(oti), f"({yc}) - 0.1"), (pos(oti), yc), (pos(f"({oti}) + {hc} + 0.1"), f"({yc}) + {hc} + 0.1"),
                     (pos(f"({oti}) + {hc} + 0.1"), f"({yc}) - 0.1")])
    s.extrude(f"Lock catch {side} taper", f"Lock catch {side} taper outline", "lock_h + 0.2", operation="cut", targets=["shell"])
    # the base: notch the rim where the tab passes, the pad with its pocket, the release slot
    opf, yf = g["o_pf"], g["y_f"]
    c, sz = _obox(g, "wall", opf, f"({g['y_r']}) - ({g['w45']}) - clr_remove", f"({yf}) + clr_remove", "wall", "wall + rim_h + 1")
    s.box(f"Lock notch {side}", c, sz, operation="cut", targets=["base"])
    c, sz = _obox(g, opf, f"({opf}) + wall", f"({yc}) - clr_snap - wall", f"({yf}) + clr_snap + wall", "wall - 0.3",
                  f"{zc} + clr_snap + lock_h")
    s.box(f"Lock pad {side}", c, sz, operation="join", targets=["base"])
    c, sz = _obox(g, f"({opf}) - 0.1", f"({opf}) + lock_d + clr_snap", f"({yc}) - clr_snap", f"({yf}) + clr_snap",
                  f"({zt}) - clr_snap", f"{zc} + clr_snap")
    s.box(f"Lock pocket {side}", c, sz, operation="cut", targets=["base"])
    # under the catch's near end: the full-depth catch begins hc past y_c (its 45 deg taper); the slot begins there,
    # so the blade pushes as near the binding point as it can (lock_snap_specs' release check)
    ym = f"({yc}) + {hc} + release_w / 2"
    c, sz = _obox(g, oti, f"({oti}) + release_t", f"({ym}) - release_w / 2", f"({ym}) + release_w / 2", "-cut_over",
                  f"({zt}) - clr_snap + 0.1")
    s.box(f"Lock release {side}", c, sz, operation="cut", targets=["base"])


def lock_flex_room(s: Script, side: str, at: str, z: str) -> tuple[str, ...]:
    """The air (x0, y0, z0, x1, y1, z1, expressions) the tab flexes into: between its outer face and the wall, its
    length and height."""
    g = _lock(side, at, z)
    c, sz = _obox(g, "wall", g["o_to"], g["y_r"], g["y_f"], g["z_t"], f"({g['z_t']}) + snap_len")
    return (*c, *(f"({a}) + ({b})" for a, b in zip(c, sz)))


# --- the board's back-wall channel --------------------------------------------------------------------

def _channel(x0: str, y_edge: str, z0: str, z1: str, parts_wall: bool) -> dict:
    """The channel's expressions: x across the board (x0 its bare face, thickness board_t along +x), y along it (y_edge
    its rear edge), z0 the seat (the board's lower end, the lip's root), z1 the channel's top."""
    c = {"z0": z0, "z1": z1}
    c["x_lip1"] = f"({x0}) - clr_align"                     # the lip's face toward the board
    c["x_lip0"] = f"({c['x_lip1']}) - slot_t"
    c["x_wall0"] = f"({c['x_lip1']}) + slot_gap"            # the parts-face wall's inner face
    c["x_wall1"] = f"({c['x_wall0']}) + slot_t"
    # without the parts-face wall the stop stays under the board's thickness (whatever lies on the parts face)
    c["x_stop1"] = c["x_wall1"] if parts_wall else f"({x0}) + board_t - clr_align"
    c["y_stop"] = f"({y_edge}) + clr_align"
    c["y_lip1"] = f"({c['y_stop']}) - detent_slit"
    c["y_lip0"] = f"({c['y_lip1']}) - detent_w"
    c["y_wall0"] = f"({y_edge}) - slot_grip"
    c["y_root"] = "case_d - wall + 0.3"                     # into the back wall
    c["z_bump"] = f"({z0}) + detent_arm"
    c["bump_h"] = "(detent_h + slot_gap - board_t)"
    return c


def board_channel(s: Script, tag: str, x0: str, y_edge: str, z0: str, z1: str, target: str,
                  parts_wall: bool = True, pedestal: bool = True, detent: bool = True) -> dict:
    """The board's back-wall channel on `target` (the base), taking its rear edge (spec 'Holding the parts'): a rib
    from the back wall's inside forward to a stop clr_align behind the edge, a parts-face wall slot_gap from the lip
    (`parts_wall`; off where the parts face is taken at the edge), and on the bare face a sprung lip: a vertical
    cantilever detent_w wide over the board's edge strip, rooted at the seat z0, detent_slit short of the stop, its
    bump detent_arm up. The bump is a ridge across the lip, its faces 45 deg both ways (the board's end rides in over
    the upper one, out over the lower); with the board in it takes up the channel's play and bends the lip
    detent_h, so the board is gripped between it and the parts-face wall (`detent_specs`). Everything stands on a
    pedestal from the floor to the seat (on which the board's lower end rests), so the base's floor-down print needs
    no support: walls vertical, the bump's underside 45 deg. `pedestal` False: no pedestal (the model stands the lip
    and the stop on what it built below them); `detent` False: no bump (a guide). Returns `_channel`'s expressions."""
    c = _channel(x0, y_edge, z0, z1, parts_wall)
    if s.v(z0) <= s.v("wall - 0.3") or (detent and s.v(f"{c['z_bump']} + {c['bump_h']}") > s.v(z1) + 1e-9):
        raise ValueError(f"{tag}: the channel needs its seat above the floor and room for the bump below its top")
    xl0, xl1, xw0, xw1, xs1 = c["x_lip0"], c["x_lip1"], c["x_wall0"], c["x_wall1"], c["x_stop1"]
    ys, yl0, yl1, yw0, yr = c["y_stop"], c["y_lip0"], c["y_lip1"], c["y_wall0"], c["y_root"]
    x_end = xw1 if parts_wall else xs1
    y_front = f"min({yl0}, {yw0})" if parts_wall else yl0
    if pedestal:
        s.box(f"{tag} pedestal", [xl0, y_front, "wall - 0.3"], [f"({x_end}) - ({xl0})", f"({yr}) - ({y_front})", f"({z0}) - (wall - 0.3)"],
              operation="join", targets=[target])
    with s.sketch(f"{tag} channel outline", "XY", offset=z0) as sk:
        if parts_wall:
            sk.polyline([(xl1, ys), (xw0, ys), (xw0, yw0), (xw1, yw0), (xw1, yr), (xl1, yr)])
        else:
            sk.rect(xl1, ys, xs1, yr)
    s.extrude(f"{tag} channel", f"{tag} channel outline", f"({z1}) - ({z0})", operation="join", targets=[target])
    with s.sketch(f"{tag} lip outline", "XY", offset=z0) as sk:
        sk.rect(xl0, yl0, xl1, yl1)
    s.extrude(f"{tag} lip", f"{tag} lip outline", f"({z1}) - ({z0})", operation="join", targets=[target])
    if not detent:
        return c
    zb, hb = c["z_bump"], c["bump_h"]
    with s.sketch(f"{tag} detent outline", SS._XZ, offset=f"-({yl0})") as sk:
        sk.polyline([(f"({xl1}) - 0.3", f"({zb}) - {hb}"), (xl1, f"({zb}) - {hb}"), (f"({xl1}) + {hb}", zb),
                     (xl1, f"({zb}) + {hb}"), (f"({xl1}) - 0.3", f"({zb}) + {hb}")])
    s.extrude(f"{tag} detent", f"{tag} detent outline", "detent_w", operation="join", targets=[target], direction="negative")
    return c


# --- labels and holes ---------------------------------------------------------------------------------

def inlay_labels(s: Script, items: list[tuple[str, str, str]]) -> None:
    """Flush inlays on the face: each item (text, x, z) as `shape_study.labels` ("CO2" is "CO" with a subscript "2",
    "PM2.5" as written), `label_depth` deep. Its own sketch is cut from `shell` and filled by body `label_co2` or
    `label_pm` (touching, as `shape_study.clear_window`), one body each."""
    SS.label_params(s)
    for text, x, z in items:
        if text in ("CO2", "CO₂"):
            half = "co2"
        elif text == "PM2.5":
            half = "pm"
        else:
            raise ValueError(f"inlay_labels: no body for {text!r} (CO2 or PM2.5)")
        name = f"Label {half}"
        co_x = f"({x}) - (label_sub_gap + label_sub_w) / 2"
        with s.sketch(f"{name} outline", SS._XZ, offset=0) as sk:
            if half == "co2":
                sk.text("CO", (co_x, z), "label_h")
            else:
                sk.text(text, (x, z), "label_h")
        s.extrude(f"{name} recess", f"{name} outline", "label_depth", operation="cut", targets=["shell"], direction="negative")
        # one body per label: a new extrude makes a body of each glyph, but a join keeps disjoint pieces in one body,
        # so the body is begun from one profile and every profile joined into it
        s.extrude(f"{name} seed", f"{name} outline", "label_depth", body=f"label_{half}", direction="negative", profiles=[0])
        s.extrude(name, f"{name} outline", "label_depth", operation="join", targets=[f"label_{half}"], direction="negative",
                  touching="one_body")
        if half == "co2":
            # the owner's real subscript: smaller, set down, its outline thickened (subscript_sketch), label_sub_gap
            # from the O to its outline; both its profiles cut and joined (the glyph and the ring round it)
            sub_x = f"({co_x}) + label_co_w / 2 + label_sub_gap + label_sub_w / 2"
            with s.sketch(f"{name} sub outline", SS._XZ, offset=0) as sk:
                subscript_sketch(sk, "2", sub_x, f"({z}) - label_sub_drop")
            s.extrude(f"{name} sub recess", f"{name} sub outline", "label_depth", operation="cut", targets=["shell"],
                      direction="negative", profiles=[0, 1])
            s.extrude(f"{name} sub", f"{name} sub outline", "label_depth", operation="join", targets=[f"label_{half}"],
                      direction="negative", profiles=[0, 1], touching="one_body")


def _thick(s: Script, face: str, u: str, target: str) -> str | None:
    """Where the wall is thicker than `wall` at a hole (u, an expression), the depth of material from the wall's outer
    plane in to the inside, as an expression; else None. The hood's side walls: the back frame's 45 deg inside slope
    (`_frame`: past frame_t it narrows the opening by as much as it goes deeper) at the hole's rear edge, u +
    hole_d / 2. The base's back wall: its edge tongue's rib behind the wall (`_tongue`, groove_lip + groove_w -
    groove_play from the back face) within wall + hole_d / 2 of the panel's side edges."""
    if target == "shell" and face in ("left", "right"):
        xf0, xf1, _, _ = _frame_extent()
        edge = xf0 if face == "left" else f"case_w - ({xf1})"
        d = f"({edge}) - (case_d - frame_t - ({u}) - hole_d / 2)"
        return d if s.v(d) > s.v("wall") else None
    if target == "base" and face == "rear":
        x0, x1, _, _ = panel_exprs()
        uu = s.v(u)
        if uu - s.v("hole_d / 2") < s.v(f"({x0}) + wall") or uu + s.v("hole_d / 2") > s.v(f"({x1}) - wall"):
            return "groove_lip + groove_w - groove_play"
    return None


def band_holes(s: Script, tag: str, face: str, centres: list[tuple[float, float]], target: str, at=None,
               origin: tuple[str, str] | None = None, blind=()) -> int:
    """`hole_d` holes through the wall `face` ("front", "rear", "left", "right") of `target` at the given centres (u,
    z): Task 1's `band_centres` (u along x on front and rear, along y on left and right), written to 4 decimals. `at`:
    the outer plane of a rear (y) or right (x) wall. Cut as `shape_study.hole_field` cuts them, `wall + 1` long, or
    through the local thickness where the wall is thicker (`_thick`), the centring kept. `origin` (u0, z0): parameter
    expressions the centres are written from, `(u0) + du` as `shape_study.hole_field` writes them, so the holes follow
    the piece's parameters. `blind`: the indexes of holes cut blind from the outside, a `blind_skin` skin left on the
    inner face (the pattern stays whole outside; Task 4 fix 1: holes facing a part within clr_holes). Returns the
    count of holes cut through."""
    _, _, axis, plane = SS._field_axes(face, at)
    rear = face in ("rear", "right")
    for i, (u, z) in enumerate(centres):
        if origin is None:
            uu, zz = f"{u:.4f}", f"{z:.4f}"
        else:
            uu, zz = (f"({o}) + {c - s.v(o):.4f}" for o, c in zip(origin, (u, z)))
        deep = _thick(s, face, uu, target)
        if rear:
            start = f"({plane}) - wall - 0.5" if deep is None else f"({plane}) - ({deep}) - 0.5"
        else:
            start = "-wall / 2"
        height = "wall + 1" if deep is None else (f"({deep}) + 1" if rear else f"({deep}) + wall / 2 + 0.5")
        if i in blind:
            if deep is not None or rear:
                raise ValueError(f"{tag} hole {i + 1}: blind holes only through a plain front or left wall")
            height = "wall / 2 + wall - blind_skin"
        base = [uu, start, zz] if axis == "Y" else [start, uu, zz]
        s.cylinder(f"{tag} hole {i + 1}", base, "hole_d", height, axis=axis, operation="cut", targets=[target])
    return len(centres) - len(blind)


def usb_opening(s: Script, x, z, target: str, turned: bool = False) -> None:
    """J1's opening through the back wall of `target` (mini B revision 1: the base, which holds the board), as
    `shape_study.usb_opening` cuts it from the shell: (12.1 + 2 clr_remove) x (6.5 + 2 clr_remove), centred on (x, z),
    a usb_chamfer round its outer edge; `turned`: the 12.1 along z, the 6.5 along x."""
    SS._ensure(s, "usb_w", 12.1, "J1 USB-C receptacle width (shape-study brief); the opening adds clr_remove per side")
    SS._ensure(s, "usb_h", 6.5, "J1 USB-C receptacle height (shape-study brief); the opening adds clr_remove per side")
    SS._ensure(s, "usb_chamfer", 0.5, "shape study: chamfer round the USB opening's outer edge")
    w, h = "usb_w + 2 * clr_remove", "usb_h + 2 * clr_remove"
    if turned:
        w, h = h, w
    s.box("USB opening", [f"({x}) - ({w}) / 2", "case_d - wall - 0.5", f"({z}) - ({h}) / 2"], [w, "wall + 1", h],
          operation="cut", targets=[target])
    X, Z, D = s.v(x), s.v(z), s.v("case_d")
    hw, hh = s.v(w) / 2, s.v(h) / 2
    s.chamfer("USB opening chamfer", [[X - hw, D, Z], [X + hw, D, Z], [X, D, Z - hh], [X, D, Z + hh]], "usb_chamfer", body=target)
