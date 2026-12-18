"""The airQ mini shape study's shared form language (models A and B).

One look for both models: a rounded block (vertical edges `r_plan`, top edges `r_top`) shelled from below,
a base that closes it with a `reveal` shadow line, a hand snap (no tools: a cantilever tab on each of two opposite
walls with a 45 degree ridge at its free end; `hand_snap` tab_on "shell", model B: the tab hangs inside the shell's
wall and its ridge seats in a groove of the base; tab_on "base", model A: the tab stands up from the base's rim and
its ridge seats in a groove in the shell's wall), hex-packed hole fields for the airflow, clear PETG windows for the
light, and a flexure button in the face wall. Both generators (`airq_mini_a`, `airq_mini_b`) import this module; it holds no positions,
every helper takes parameter expressions.

Frame: the front face is the plane y = 0 (outward normal -y), x runs right, z up from the shelf, the
body runs back to y = D. Printed face down on the bed (the face is the bed side).

Spec: docs/superpowers/specs (airQ mini shape study). The arithmetic helpers are pure; the geometry
helpers add features to a `sclib.Script`.
"""
from __future__ import annotations

import math

import clearances
import snapfit
from sclib import Script

ROW_K = math.sqrt(3.0) / 2.0          # hex packing: row spacing = pitch * ROW_K
WIN_GAP_MIN = 2.0                      # the divider between the two windows stays opaque (mm)

# sketch planes: normal -y (outward from the front face) and +x
_XZ = {"origin": [0, 0, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}
_YZ = {"origin": [0, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}


# --- arithmetic (no SolidCraft) --------------------------------------------------------------

def hex_grid(u_len: float, v_len: float, d: float = 2.2, pitch: float = 3.5) -> list[tuple[float, float]]:
    """Hole centres (u, v) from the field's min corner, hex-packed: odd rows offset pitch / 2, rows pitch *
    sqrt(3)/2 apart, every hole of diameter `d` wholly inside the u_len x v_len field."""
    r, row_pitch = d / 2.0, pitch * ROW_K
    eps = 1e-9
    pts: list[tuple[float, float]] = []
    row = 0
    while r + row * row_pitch <= v_len - r + eps:
        v = r + row * row_pitch
        u = r + (pitch / 2.0 if row % 2 else 0.0)
        while u <= u_len - r + eps:
            pts.append((u, v))
            u += pitch
        row += 1
    return pts


def field_area(n: int, d: float = 2.2) -> float:
    """Open area of n holes of diameter d (mm2)."""
    return n * math.pi * d * d / 4.0


def hand_snap_specs(v) -> dict:
    """The hand snap's numbers, the same for both `hand_snap` cases: each ridge sits at the free end of a cantilever
    tab (width snap_len, load arm snap_arm, thickness wall, PETG) that hangs inside the shell's wall (tab_on "shell")
    or stands up from the base's rim (tab_on "base"); `v` evaluates parameter expressions (`Script.v`). strain = 1.5 t d / L^2,
    k = 3 E I / L^3 with I = b t^3 / 12, release (both sides together) = 2 k d (tan 45 + mu) / (1 - mu tan 45)
    with mu = tan(FRICTION_DEG); hold equals release (symmetric 45 degree flanks)."""
    b, L, t, d = v("snap_len"), v("snap_arm"), v("wall"), v("snap_bump")
    k = 3.0 * snapfit.E_PETG * (b * t ** 3 / 12.0) / L ** 3
    mu = math.tan(math.radians(snapfit.FRICTION_DEG))
    release = 2.0 * k * d * (1.0 + mu) / (1.0 - mu)
    return {"arm": L, "strain": 1.5 * t * d / L ** 2, "k_n_per_mm": k, "hold_n": release, "release_n": release}


def flexure_specs(v) -> dict:
    """The face flexure's numbers (airq_face.flex_params' arithmetic, for any beam width): the beam a PETG
    cantilever flex_w x flex_t x flex_len, k = 3 E I / L^3 with I = flex_w flex_t^3 / 12; the push to bottom SW1
    is the beam's flex_gap + sw_travel deflection plus the switch's force; `over` the rod's travel left after it
    (flex_stop - flex_gap - sw_travel)."""
    k = 3.0 * snapfit.E_PETG * (v("flex_w") * v("flex_t") ** 3 / 12.0) / v("flex_len") ** 3
    stroke = v("flex_gap") + v("sw_travel")
    return {"k_n_per_mm": k, "stroke": stroke, "push_n": k * stroke + v("sw_force"),
            "over": v("flex_stop") - v("flex_gap") - v("sw_travel")}


def divider_ok(v) -> bool:
    """The avocado between the two windows' nearest edges stays opaque: win_gap >= 2.0 mm."""
    return v("win_gap") >= WIN_GAP_MIN


# --- parameters -------------------------------------------------------------------------------

def form_params(s: Script, over: dict | None = None) -> None:
    """The clearances plus the form language's sizes. `over` {name: (value, comment)} replaces a size a model
    sets for itself (A: the layout's r_plan)."""
    clearances.add_params(s)
    over = over or {}

    def p(name, value, comment, **kw):
        value, comment = over.get(name, (value, comment))
        s.param(name, value, comment, **kw)
    p("r_plan", 6.0, "shape study: radius on the four vertical edges (the family's rounded plan)")
    p("r_top", 2.0, "shape study: radius on the top edges")
    p("bed_chamfer", 0.5, "shape study: chamfer on the edges that lie on the print bed (stops elephant's foot)")
    p("reveal", 0.6, "shape study: the base's inset from the shell, and the skirt's stand-off above z 0: the shadow line")
    p("rim_h", 4.0, "shape study: the base's upstanding rim, inside the skirt")
    p("snap_len", 10.0, "shape study: hand snap ridge length (the skirt strip's width)")
    p("snap_bump", 0.25, "shape study: hand snap interference with the rim (the strip's deflection)")
    p("skirt_free", 10.0, "shape study: hand snap tab's free length above the ridge")
    p("snap_arm", "skirt_free", "shape study: hand snap load arm, from the tab's root to the ridge's centre (the L of hand_snap_specs; the geometry uses the same parameter)")
    p("hole_d", 2.2, "shape study: airflow hole diameter (prints as a round hole on a 0.4 nozzle)")
    p("hole_pitch", 3.5, "shape study: airflow hole pitch, hex-packed")
    p("win_h", 2.5, "shape study: light window height (the guide's thickness)")
    p("win_len", 20.5, "shape study: light window length")
    p("win_gap", 6.8, "shape study: opaque divider between the CO2 and PM windows (at least 2.0)")
    p("lg_gap", "clr_remove + 0.1", "shape study: light guide's clearance in its pocket (lifts off, plus 0.1)")
    p("label_h", 5.0, "shape study: label cap height (strokes stay above the 0.4 nozzle's limit)")
    p("label_depth", 0.4, "shape study: label deboss depth")


def _ensure(s: Script, name: str, value, comment: str, unit: str = "mm") -> None:
    """Add a parameter a helper needs unless the model already defines it."""
    if name not in s.params:
        s.param(name, value, comment, unit=unit)


# --- geometry -----------------------------------------------------------------------------------

def rounded_block(s: Script, tag: str, x0, y0, z0, x1, y1, z1, body: str,
                  r: str | None = "r_plan", r_top: str | None = "r_top") -> None:
    """A box with `r` on its four vertical edges and `r_top` on its top edges (None skips one)."""
    s.box(f"{tag} block", [x0, y0, z0], [f"({x1}) - ({x0})", f"({y1}) - ({y0})", f"({z1}) - ({z0})"], body=body)
    X0, Y0, Z0, X1, Y1, Z1 = (s.v(e) for e in (x0, y0, z0, x1, y1, z1))
    xm, ym, zm = (X0 + X1) / 2, (Y0 + Y1) / 2, (Z0 + Z1) / 2
    if r:
        s.fillet(f"{tag} plan fillet", [[X0, Y0, zm], [X1, Y0, zm], [X0, Y1, zm], [X1, Y1, zm]], r, body=body)
    if r_top:
        s.fillet(f"{tag} top fillet", [[xm, Y0, Z1], [xm, Y1, Z1], [X0, ym, Z1], [X1, ym, Z1]], r_top, body=body)


def shell_and_base(s: Script, W, D, H) -> None:
    """Bodies `shell` and `base` for a W x D x H case (x 0..W, y 0..D, z 0..H). The shell is shelled to `wall`,
    open at the bottom, its skirt ending `reveal` above z 0. The base is a floor `wall` thick (a foot slab
    `reveal` thick inset `reveal`, on which the skirt rests, and a core inside the skirt) with a hollow rim
    `rim_h` high standing inside the skirt, inset by `wall + clr_snap`. The edges on the print bed are
    chamfered `bed_chamfer`: the base's bottom edges and the shell's face outline (face down)."""
    _ensure(s, "case_w", W, "shape study: case width (x), the shell's outer size")
    _ensure(s, "case_d", D, "shape study: case depth (y), the shell's outer size")
    _ensure(s, "case_h", H, "shape study: case height (z), the shell's outer size")
    w, d, h = s.v("case_w"), s.v("case_d"), s.v("case_h")
    rv = s.v("reveal")
    rounded_block(s, "Shell", 0, 0, 0, "case_w", "case_d", "case_h", "shell")
    s.shell("Shell hollow", [[w / 2, d / 2, 0.0]], "wall")
    s.box("Shell skirt trim", ["-wall", "-wall", "-wall"], ["case_w + 2 * wall", "case_d + 2 * wall", "reveal + wall"], operation="cut", targets=["shell"])
    # the face's outline blends tangentially into the plan and top fillets (nothing to chamfer there): the one
    # real edge is the skirt's outer lower edge along the face
    s.chamfer("Shell face chamfer", [[w / 2, 0.0, rv]], "bed_chamfer", body="shell")
    # base: foot slab, core, hollow rim
    ins = "wall + clr_snap"
    pk = f"({ins}) + wall"

    def offset_r(inset):
        # the plan radius offset inward by `inset`: a sharp corner once the offset passes the radius (Task 3: A's
        # r_plan 3.0 is under the pocket's 3.85 inset)
        r = f"r_plan - ({inset})"
        return r if s.v(r) > 0 else None

    rounded_block(s, "Base foot", "reveal", "reveal", 0, "case_w - reveal", "case_d - reveal", "reveal", "base", r=offset_r("reveal"), r_top=None)
    rounded_block(s, "Base core", ins, ins, "reveal", f"case_w - ({ins})", f"case_d - ({ins})", "wall + rim_h", "base_core", r=offset_r(ins), r_top=None)
    rounded_block(s, "Base pocket", pk, pk, "wall", f"case_w - ({pk})", f"case_d - ({pk})", "wall + rim_h + 1", "base_pocket",
                  r=offset_r(pk), r_top=None)
    s.combine("Base rim hollow", "base_core", ["base_pocket"], "cut")
    s.combine("Base join", "base", ["base_core"], "join")
    s.chamfer("Base bed chamfer", [[w / 2, s.v("reveal"), 0.0], [w / 2, d - s.v("reveal"), 0.0],
                                   [s.v("reveal"), d / 2, 0.0], [w - s.v("reveal"), d / 2, 0.0]], "bed_chamfer", body="base")


def _field_axes(face: str, at: str | None):
    """(u axis, v axis, cylinder axis, wall-plane expression) of a wall: front y=0 (u x, v z), rear y=at,
    left x=0 (u y, v z), right x=at."""
    if face in ("front", "rear"):
        axis, u, v = "Y", "x", "z"
    elif face in ("left", "right"):
        axis, u, v = "X", "y", "z"
    else:
        raise ValueError(f"unknown face {face!r}")
    if face in ("rear", "right") and not at:
        raise ValueError(f"{face} needs `at`, the wall's outer plane (y or x)")
    return u, v, axis, (at if face in ("rear", "right") else "0")


def hole_field(s: Script, tag: str, face: str, u0, u1, v0, v1, target: str, at: str | None = None) -> int:
    """Hex-packed `hole_d` holes cut through the wall `face` ("front", "rear", "left", "right") of `target`,
    in the field u0..u1 x v0..v1 (u runs along x on front/rear, along y on left/right; v is z). `at` is the
    outer plane of a rear (y) or right (x) wall. The count is fixed when the script is built; positions are
    expressions. Returns the number of holes."""
    ukey, _, axis, plane = _field_axes(face, at)
    pts = hex_grid(s.v(u1) - s.v(u0), s.v(v1) - s.v(v0), s.v("hole_d"), s.v("hole_pitch"))
    rear = face in ("rear", "right")
    start = f"({plane}) - wall - 0.5" if rear else "-wall / 2"      # through the wall, 0.5 (rear) or 0.1 past its inner face
    for i, (du, dv) in enumerate(pts):
        u, v = f"({u0}) + {du:.4f}", f"({v0}) + {dv:.4f}"
        base = [u, start, v] if axis == "Y" else [start, u, v]
        s.cylinder(f"{tag} hole {i + 1}", base, "hole_d", "wall + 1", axis=axis, operation="cut", targets=[target])
    return len(pts)


def clear_window(s: Script, half: str, u0, v0, u_len, v_len, y_back, vertical: bool) -> None:
    """Body `window_<half>` ("co2" or "pm"): a prism from the face's outer plane (y 0) back to `y_back`, cut
    from `shell` and filled again by the body (touching, as `airq_face.orange_dot`). (u0, v0) is the min
    corner (x, z); u_len is the long side: along x, or along z when `vertical`; v_len the short side."""
    if half not in ("co2", "pm"):
        raise ValueError(f"unknown half {half!r}")
    dx, dz = (v_len, u_len) if vertical else (u_len, v_len)
    name = f"Window {half}"
    with s.sketch(f"{name} outline", _XZ, offset=0) as sk:
        sk.rect(u0, v0, f"({u0}) + ({dx})", f"({v0}) + ({dz})")
    s.extrude(f"{name} recess", f"{name} outline", y_back, operation="cut", targets=["shell"], direction="negative")
    s.extrude(name, f"{name} outline", y_back, body=f"window_{half}", direction="negative")


def face_flexure(s: Script, sw_x, sw_z, y_pad, bx0=None, bx1=None, ring_x=None, along: str = "z") -> None:
    """`airq_face.flexure`'s beam, U slot and rod on the vertical face wall: a beam of the wall's skin (`flex_t`
    thick, `flex_w` wide), its root `flex_len` below SW1's axis and its free end just past it (the rod's
    radius and 0.5 more, to carry the rod), cut free by a U slot, the wall's inner part cut away over it. A rod
    along +y from the beam to `y_pad` (the actuator's tip - `flex_gap`). No dot: a debossed ring on the face
    marks the button. `bx0`, `bx1`: the beam's edges when it is not centred on SW1's axis (a model keeps it on the
    face's flat); the rod stays on the axis and must lie on the beam. `ring_x`: the ring's centre (default SW1's
    axis; a model with an offset beam centres it on the beam). `along` "x" (Task 4, model B: SW1 sits under a vertical
    light window): the beam runs along x instead, its root `flex_len` left (-x) of SW1's axis, its free end just
    right of it, `flex_w` wide in z and centred on SW1's axis (`bx0`, `bx1` unused)."""
    _ensure(s, "flex_w", 4.9, "flexure beam width (the coupon's 1.0 x 4.9 x 12 cantilever, clearances.py flex_t comment)")
    _ensure(s, "flex_slot", 0.5, "slots round the flexure beam (cut through its skin)")
    _ensure(s, "rod_d", 2.4, "pad rod diameter (the actuator is 2.0 wide)")
    _ensure(s, "flex_ring_d", 4.0, "shape study: the button's debossed ring, outer diameter")
    _ensure(s, "flex_ring_w", 0.4, "shape study: the button's debossed ring, groove width")
    _ensure(s, "flex_ring_depth", 0.3, "shape study: the button's debossed ring, depth")
    if along == "x":
        x0, x1 = f"({sw_x}) - flex_len", f"({sw_x}) + rod_d / 2 + 0.5"
        bz0, bz1 = f"({sw_z}) - flex_w / 2", f"({sw_z}) + flex_w / 2"
        if s.v(f"({sw_z}) - rod_d / 2") < s.v(bz0) - 1e-9 or s.v(f"({sw_z}) + rod_d / 2") > s.v(bz1) + 1e-9:
            raise ValueError("face_flexure: the rod is not on the beam")
        sz0, sz1, xt = f"({bz0}) - flex_slot", f"({bz1}) + flex_slot", f"({x1}) + flex_slot"
        rect = (x0, sz0, xt, sz1)
        pts = [(x0, sz0), (x0, bz0), (x1, bz0), (x1, bz1), (x0, bz1), (x0, sz1), (xt, sz1), (xt, sz0)]
    elif along == "z":
        bx0 = bx0 or f"({sw_x}) - flex_w / 2"
        bx1 = bx1 or f"({sw_x}) + flex_w / 2"
        if s.v(f"({sw_x}) - rod_d / 2") < s.v(bx0) - 1e-9 or s.v(f"({sw_x}) + rod_d / 2") > s.v(bx1) + 1e-9:
            raise ValueError("face_flexure: the rod is not on the beam")
        z0, z1 = f"({sw_z}) - flex_len", f"({sw_z}) + rod_d / 2 + 0.5"
        sx0, sx1, zt = f"({bx0}) - flex_slot", f"({bx1}) + flex_slot", f"({z1}) + flex_slot"
        rect = (sx0, z0, sx1, zt)
        pts = [(sx0, z0), (bx0, z0), (bx0, z1), (bx1, z1), (bx1, z0), (sx1, z0), (sx1, zt), (sx0, zt)]
    else:
        raise ValueError(f"face_flexure: along {along!r}")
    with s.sketch("Flex thin outline", _XZ, offset="-flex_t") as sk:
        sk.rect(*rect)
    s.extrude("Flex thin", "Flex thin outline", "wall - flex_t + 0.3", operation="cut", targets=["shell"], direction="negative")
    with s.sketch("Flex slot outline", _XZ, offset="flex_slot") as sk:
        sk.polyline(pts)
    s.extrude("Flex slot", "Flex slot outline", "flex_slot + flex_t + 0.2", operation="cut", targets=["shell"], direction="negative")
    s.cylinder("Pad rod", [sw_x, "flex_t - 0.3", sw_z], "rod_d", f"({y_pad}) - (flex_t - 0.3)", axis="Y", operation="join", targets=["shell"])
    ring_x = ring_x or sw_x
    s.cylinder("Flex ring recess", [ring_x, "-flex_ring_depth", sw_z], "flex_ring_d", "2 * flex_ring_depth", axis="Y", operation="cut", targets=["shell"])
    s.cylinder("Flex ring island", [ring_x, 0, sw_z], "flex_ring_d - 2 * flex_ring_w", "flex_ring_depth + 0.1", axis="Y", operation="join", targets=["shell"])


def label_params(s: Script) -> None:
    """The labels' sizes (`labels`), unless the model already defines them: the CO2 label's subscript and the
    built-in font's measured widths of "CO", "2" and "PM2.5" (shape_layout.label_boxes reads them here too)."""
    _ensure(s, "label_sub_h", 4.0, "the CO2 label's subscript 2: its cap height, 0.8 of the label's (strokes about 0.54 mm)")
    _ensure(s, "label_sub_drop", 1.0, "the subscript's baseline under the label's baseline")
    _ensure(s, "label_sub_gap", 0.4, "gap between the label's O and its subscript")
    _ensure(s, "label_co_w", "2.04 * label_h", "width of 'CO' in the built-in font (measured: 2.04 x the cap height)")
    _ensure(s, "label_sub_w", "0.664 * label_sub_h", "width of the subscript '2' in the built-in font (measured: 0.664 x its cap height)")
    _ensure(s, "label_pm_w", "4.03 * label_h", "width of 'PM2.5' in the built-in font (measured: 4.02 x the cap height)")


def labels(s: Script, items: list[tuple[str, str, str]]) -> None:
    """Debossed text on the face, `label_h` tall, `label_depth` deep. Each item is (text, x, z): the text
    centred on x, baseline at z. "CO2" is "CO" plus a smaller "2" set down, as `airq_mini_face` does it."""
    label_params(s)
    with s.sketch("Labels outline", _XZ, offset=0) as sk:
        for text, x, z in items:
            if text in ("CO2", "CO\u2082"):
                co_x = f"({x}) - (label_sub_gap + label_sub_w) / 2"
                sub_x = f"({co_x}) + label_co_w / 2 + label_sub_gap + label_sub_w / 2"
                sk.text("CO", (co_x, z), "label_h")
                sk.text("2", (sub_x, f"({z}) - label_sub_drop"), "label_sub_h")
            else:
                sk.text(text, (x, z), "label_h")
    s.extrude("Labels deboss", "Labels outline", "label_depth", operation="cut", targets=["shell"], direction="negative")


def hand_snap(s: Script, sides: tuple[str, str], tab_on: str = "shell", at=None) -> None:
    """The hand snap on each named wall ("left", "right", "front", "rear"). `tab_on` "shell" (the default): a free
    internal tab on the shell, as
    `hand_snap_specs` models it. The tab is `snap_len` wide, `wall` thick and `snap_arm` (skirt_free) from its root to the ridge's centre, hangs down inside the
    skirt with an air gap `snap_gap` (clr_remove + snap_bump, room for its deflection) to the outer wall, and is
    rooted on a ledge on the wall's inside, so the outer face stays clean. Its 45/45 ridge, `clr_snap + snap_bump`
    high, centred at the rim's mid height, engages a groove in a pad on the base: the rim is notched where the tab
    passes and the pad stands in the notch, its face `clr_snap` from the ridge's root. The groove is `snap_bump +
    snap_seat` deep and half high, so the seated ridge has `snap_seat` of play (the hold is unchanged: the tab still
    deflects snap_bump to pass the pad's face).

    `tab_on` "base" (controller ruling, Task 3: nothing of the shell behind the wall, so the shell comes down past a
    board that overhangs the snap): the same cantilever stands up from the base, rooted on the rim's top, in line
    with the rim (`clr_snap` inside the skirt), its free end `snap_arm` above the root carrying the ridge on its
    outer face; the ridge engages a groove (`snap_bump + snap_seat` deep, half high) in the wall's inner face. The
    tab flexes inward as the wall rides over the ridge: `snap_flex_room` is the air it needs. No pad, no notch, the
    skirt unslotted.

    `at`: the snap's centre along its walls (an expression; default the wall's middle). Task 4: model B moves it
    toward the rear so the side wall's tab keeps off the SEN66's outlet."""
    if tab_on not in ("shell", "base"):
        raise ValueError(f"unknown tab_on {tab_on!r}")
    _ensure(s, "snap_gap", "clr_remove + snap_bump", "shape study: air gap between a snap tab and the outer wall (clr_remove, plus the tab's deflection)")
    _ensure(s, "snap_seat", 0.1, "shape study: the snap groove's allowance round the seated ridge (Task 1 review: no zero-clearance seat)")
    zc = "wall + rim_h / 2"
    b, h, e = "(snap_bump + snap_seat)", "(clr_snap + snap_bump)", "0.3"
    o_tab = "wall + snap_gap"                            # the tab's outer face, measured inward from the wall's outside
    o_ti = "2 * wall + snap_gap"                         # the tab's inner face
    o_pad = f"({o_ti}) + clr_snap"                       # the pad's face
    z_bot = f"({zc}) - {h}"                              # the tab's free end: the ridge's lower foot
    z_top = f"({zc}) + snap_arm"                         # the tab's root, snap_arm above the ridge's centre
    wid = "snap_len + 2 * clr_remove"                    # notch and pad width
    for side in sides:
        if tab_on == "base":
            _base_tab(s, side, zc, b, h, e, at)
            continue
        if side in ("left", "right"):
            plane, mid, c0 = _XZ, "case_d / 2", "0" if side == "left" else "case_w"
        elif side in ("front", "rear"):
            plane, mid, c0 = _YZ, "case_w / 2", "0" if side == "front" else "case_d"
        else:
            raise ValueError(f"unknown side {side!r}")
        mid = mid if at is None else at
        sg = 1 if side in ("left", "front") else -1
        along = "x" if side in ("front", "rear") else "y"

        def pos(o):
            return f"({c0}) + ({sg}) * ({o})"

        def prism(name, o0, o1, a_len, z0, z1, op, target, z_len=None):
            corner, size = _tab_box(along, c0, sg, mid, o0, o1, a_len, z0, z_len or f"({z1}) - ({z0})")
            s.box(name, corner, size, operation=op, targets=[target])

        # the tab and its ledge, joined to the shell wall
        prism(f"Snap ledge {side}", f"wall - {e}", o_ti, "snap_len", z_top, f"({z_top}) + wall", "join", "shell")
        prism(f"Snap tab {side}", o_tab, o_ti, "snap_len", z_bot, None, "join", "shell", z_len=f"snap_arm + {h}")
        # the ridge on the tab's inner face
        off = f"-(({mid}) - snap_len / 2)" if plane is _XZ else f"({mid}) - snap_len / 2"
        ridge = [(pos(f"({o_ti}) - {e}"), f"({zc}) - {h}"), (pos(o_ti), f"({zc}) - {h}"), (pos(f"({o_ti}) + {h}"), zc),
                 (pos(o_ti), f"({zc}) + {h}"), (pos(f"({o_ti}) - {e}"), f"({zc}) + {h}")]
        sdir = "positive" if plane is _YZ else "negative"
        with s.sketch(f"Snap ridge {side} outline", plane, offset=off) as sk:
            sk.polyline(ridge)
        s.extrude(f"Snap ridge {side}", f"Snap ridge {side} outline", "snap_len", operation="join", targets=["shell"], direction=sdir)
        # the base: notch the rim where the tab passes, stand the pad in it, cut the groove
        prism(f"Snap notch {side}", "wall", f"2 * wall + clr_snap + 0.1", wid, "wall", "wall + rim_h + 1", "cut", "base")
        prism(f"Snap pad {side}", o_pad, f"({o_pad}) + wall", wid, "wall - 0.3", "wall + rim_h", "join", "base")
        groove = [(pos(f"({o_pad}) - {e}"), f"({zc}) - {b}"), (pos(o_pad), f"({zc}) - {b}"), (pos(f"({o_pad}) + {b}"), zc),
                  (pos(o_pad), f"({zc}) + {b}"), (pos(f"({o_pad}) - {e}"), f"({zc}) + {b}")]
        with s.sketch(f"Snap groove {side} outline", plane, offset=off) as sk:
            sk.polyline(groove)
        s.extrude(f"Snap groove {side}", f"Snap groove {side} outline", "snap_len", operation="cut", targets=["base"], direction=sdir)


def _side_frame(side: str, at=None):
    """(sketch plane, along-the-wall centre (`at`, default the wall's middle), the wall's outer plane, inward sign,
    along axis) of a snap wall."""
    if side in ("left", "right"):
        plane, mid, c0 = _XZ, "case_d / 2", "0" if side == "left" else "case_w"
    elif side in ("front", "rear"):
        plane, mid, c0 = _YZ, "case_w / 2", "0" if side == "front" else "case_d"
    else:
        raise ValueError(f"unknown side {side!r}")
    mid = mid if at is None else at
    return plane, mid, c0, (1 if side in ("left", "front") else -1), ("x" if side in ("front", "rear") else "y")


SNAP_ROOT = "wall + rim_h"                   # tab_on "base": the tab's root, the rim's top


def _base_tab(s: Script, side: str, zc0, b, h, e, at=None) -> None:
    """`hand_snap`'s tab_on "base" on one wall: tab and ridge on the base, the groove in the shell."""
    plane, mid, c0, sg, along = _side_frame(side, at)
    zc = f"{SNAP_ROOT} + snap_arm"                       # the ridge's centre, snap_arm over the root
    o_to, o_ti = "wall + clr_snap", "2 * wall + clr_snap"   # the tab's outer and inner faces (the rim's)

    def pos(o):
        return f"({c0}) + ({sg}) * ({o})"

    corner, size = _tab_box(along, c0, sg, mid, o_to, o_ti, "snap_len", f"{SNAP_ROOT} - {e}", f"snap_arm + {h} + {e}")
    s.box(f"Snap tab {side}", corner, size, operation="join", targets=["base"])
    off = f"-(({mid}) - snap_len / 2)" if plane is _XZ else f"({mid}) - snap_len / 2"
    sdir = "positive" if plane is _YZ else "negative"
    ridge = [(pos(f"({o_to}) + {e}"), f"({zc}) - {h}"), (pos(o_to), f"({zc}) - {h}"), (pos(f"({o_to}) - {h}"), zc),
             (pos(o_to), f"({zc}) + {h}"), (pos(f"({o_to}) + {e}"), f"({zc}) + {h}")]
    with s.sketch(f"Snap ridge {side} outline", plane, offset=off) as sk:
        sk.polyline(ridge)
    s.extrude(f"Snap ridge {side}", f"Snap ridge {side} outline", "snap_len", operation="join", targets=["base"], direction=sdir)
    groove = [(pos(f"wall + {e}"), f"({zc}) - {b}"), (pos("wall"), f"({zc}) - {b}"), (pos(f"wall - {b}"), zc),
              (pos("wall"), f"({zc}) + {b}"), (pos(f"wall + {e}"), f"({zc}) + {b}")]
    with s.sketch(f"Snap groove {side} outline", plane, offset=off) as sk:
        sk.polyline(groove)
    s.extrude(f"Snap groove {side}", f"Snap groove {side} outline", "snap_len", operation="cut", targets=["shell"], direction=sdir)


def snap_flex_room(s: Script, side: str, at=None) -> tuple[str, ...]:
    """tab_on "base": the air (x0, y0, z0, x1, y1, z1, expressions) a base tab needs on its inner side to flex
    inward as the wall rides over its ridge: `snap_bump + clr_snap` deep, the tab's width, from its root to its top."""
    _, mid, c0, sg, along = _side_frame(side, at)
    o0, o1 = "2 * wall + clr_snap", "2 * wall + 2 * clr_snap + snap_bump"
    corner, size = _tab_box(along, c0, sg, mid, o0, o1, "snap_len", SNAP_ROOT, "snap_arm + clr_snap + snap_bump")
    return (*corner, *(f"({c}) + ({d})" for c, d in zip(corner, size)))


def _tab_box(along, c0, sg, mid, o0, o1, a_len, z0, z_len):
    """(corner, size) of a box between inward offsets o0..o1 from the wall's outside at `c0` (direction sg), centred
    on `mid` along the wall, from z0 up by z_len."""
    lo = f"({c0}) + ({o0})" if sg == 1 else f"({c0}) - ({o1})"
    al = f"({mid}) - ({a_len}) / 2"
    thick = f"({o1}) - ({o0})"
    if along == "y":
        return [lo, al, z0], [thick, a_len, z_len]
    return [al, lo, z0], [a_len, thick, z_len]


def usb_opening(s: Script, x, z, turned: bool = False) -> None:
    """J1's opening through the rear wall of `shell`: (12.1 + 2 clr_remove) x (6.5 + 2 clr_remove), centred on
    (x, z), with a 0.5 chamfer round its outer edge. `turned` (Task 4, model B: the board stands on edge): the 12.1
    runs along z, the 6.5 along x."""
    _ensure(s, "usb_w", 12.1, "J1 USB-C receptacle width (shape-study brief); the opening adds clr_remove per side")
    _ensure(s, "usb_h", 6.5, "J1 USB-C receptacle height (shape-study brief); the opening adds clr_remove per side")
    _ensure(s, "usb_chamfer", 0.5, "shape study: chamfer round the USB opening's outer edge")
    w, h = "usb_w + 2 * clr_remove", "usb_h + 2 * clr_remove"
    if turned:
        w, h = h, w
    s.box("USB opening", [f"({x}) - ({w}) / 2", "case_d - wall - 0.5", f"({z}) - ({h}) / 2"], [w, "wall + 1", h], operation="cut", targets=["shell"])
    X, Z, D = s.v(x), s.v(z), s.v("case_d")
    hw, hh = s.v(w) / 2, s.v(h) / 2
    s.chamfer("USB opening chamfer", [[X - hw, D, Z], [X + hw, D, Z], [X, D, Z - hh], [X, D, Z + hh]], "usb_chamfer", body="shell")
