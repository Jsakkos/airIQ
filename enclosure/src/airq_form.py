"""The airQ's form in mini B's language on the wedge (docs/superpowers/specs/2026-12-20-airq-rework-design.md, "Form"):
rounds, not chamfers, on every visible edge; plate-side rounds ending in a 45 deg facet; the crease's parting line a
lap; the button's dot a flush black inlay.

- `hood`: the shell as the intersection of a rounded block (plan corners `r_plan`, top edges `r_top`; its front runs on
  ahead of the face) and the wedge's envelope, whose face perimeter is plate-side in the hood's face-down print: the
  slope's side edges are bevelled 45 deg and rounded on the bevel's inner edge (`r_plan`, so each round turns 45 deg
  and ends in a `plate_facet` facet, as hood_base's "Plate bevels"), and the crease to the top is a 45 deg facet of
  `plate_facet` (the top leans 30 deg out of the vertical in that print, so a fuller round would hang) rounded
  `r_crease` into the top. Then hollowed and cut to the base's seam as before, with the side walls ending on the flats
  short of the base's corner wraps.
- `base_corners`: the base's lip and rear wall wrap round the four vertical corners (`r_plan` from the base's own
  rounded block), so every corner round lies on one part; its bottom perimeter gets a `reveal` 45 deg bevel (the
  plate's edge, hidden under the case).
- `crease_lap`: a step on the lip's top behind a thin outer edge, and a rib down from the face's lower edge into it:
  no straight line through the parting line.
- `window`: the screen window's plate-side edge, a facet and a round as the face's perimeter.
- `dot`: the button's dot (airq_face.orange_dot, renamed), matte black, flush with the face."""
import math

import airq_face as F
import airq_hold as H
import enclosure_common as C
import shape_study as SS
from sclib import Script

SQ2 = "sqrt(2)"


def form_params(s: Script) -> None:
    p = s.param
    p("r_plan", 3.0, "plan radius: the four vertical corners and the face's side edges. Not mini B's 6: the inside is packed "
      "to the walls (the panel pocket to the inner side wall behind the 1.0 bezel, the ESP32's antenna 0.6 from the rear "
      "wall, the zone wall to 0.2 of the side walls), so the inside corners stay sharp, and over a sharp corner a round "
      "leaves wall * sqrt(2) - r * (sqrt(2) - 1): 1.30 at 3, 0.06 at 6")
    p("r_top", 3.0, "the top's edges (to the rear and the sides): <= r_plan, as the top's round rolls on round the plan corners")
    p("r_crease", 4.0, "the crease between the face and the top: its round into the top, past the plate facet")
    p("plate_facet", 0.5, "the 45 deg facet every plate-side round ends in, at the plate (lesson 3: 0.4-0.6)")
    p("reveal", 0.6, "the base's bottom perimeter: a 45 deg bevel this high (mini B's reveal)")
    p("face_bevel", f"plate_facet + r_plan * (1 - {SQ2} / 2)", "derived: the face's side edges' 45 deg bevel, before its round")
    p("facet_deg", 45, "every plate facet's angle to the plate (the steepest a round may leave the plate at)", unit="deg")
    # the crease's facet turns (facet_deg - tilt_deg) into the top: the face turns 90 - tilt_deg, the facet takes facet_deg of it
    p("crease_l", "plate_facet * sqrt(2) + r_crease * tan((facet_deg - tilt_deg) / 2)", "derived: the crease facet's length, before its round into the top")
    p("crease_a", "crease_l * sin(facet_deg - tilt_deg) / cos_t", "derived: the crease facet's plate edge, down the face from the crease")
    p("crease_fy", "y_top - crease_a * sin_t + crease_l * cos(facet_deg - tilt_deg)", "derived: the crease facet's top edge, on the top plane (y)")
    p("form_over", 1.0, "the form's cutting bodies run this far past the case")
    p("wrap_d", "r_plan + 1", "the base's corner wraps' depth (y) from the front and the rear: the rounds and 1 of flat")
    p("rear_datum_h", "r_top - wall + 0.3", "the hood's rear datum strip: its depth below the top's inside, past the top round's inner arc")
    p("hood_wall_y0", "wrap_d + clr_remove", "derived: the hood's side walls' front end below the crease, behind the front wraps")
    p("seam_k", 0.36, "the front wraps' parting line leans back this much (y per z) down from the crease (20 deg): the side walls' "
      "front ends face down 50 deg in the hood's face-down print, not 30 (Task 9: nothing needs support)", unit="")
    p("hood_wall_yb", "hood_wall_y0 + (lip + crease_gap - floor_t) * seam_k", "derived: the side walls' front end at their foot")
    p("hood_wall_y1", "D - wrap_d - clr_remove", "derived: the hood's side walls' rear end, in front of the rear wraps (their datum)")


def hood(s: Script) -> None:
    """`shell`, replacing enclosure_common.shell for the airQ (no bosses). The rounded block and the sharp wedge are
    hollowed first; the face's rounds come after, from the rounded face envelope, so the offset never meets a facet
    narrower than its own shrink (a 0.7 facet shrinks 0.75 in a 1.8 offset) and the inside corners stay sharp."""
    v = s.v
    W, D, H = v("W"), v("D"), v("H")
    SS.rounded_block(s, "Hood", "-W / 2", "-(r_plan + 1)", 0, "W / 2", "D", "H", "shell")
    with s.sketch("Hood wedge profile", "YZ", offset="-W / 2 - form_over") as sk:
        sk.polyline([(0, "-form_over"), ("D + form_over", "-form_over"), ("D + form_over", "H + form_over"),
                     ("y_top + form_over * sin_t / cos_t", "H + form_over"), (0, "lip")])
    s.extrude("Hood wedge", "Hood wedge profile", "W + 2 * form_over", body="hood_wedge")
    s.combine("Hood wedge cut", "shell", ["hood_wedge"], "intersect")
    s.shell("Shell walls", [[0, D / 2, 0], [0, D, H / 2]], "wall")
    with s.sketch("Face envelope profile", "YZ", offset="-W / 2") as sk:
        sk.polyline([(0, "-form_over"), ("D + form_over", "-form_over"), ("D + form_over", "H"), ("crease_fy", "H"),
                     ("y_top - crease_a * sin_t", "H - crease_a * cos_t"), (0, "lip")])
    s.extrude("Face envelope", "Face envelope profile", "W", body="face_env")
    s_mid = (v("H") - v("lip")) / v("cos_t") / 2
    s.chamfer("Face plate bevel", [F.face_pt(s, -W / 2, s_mid), F.face_pt(s, W / 2, s_mid)], "face_bevel", body="face_env")
    fb = v("face_bevel")
    s.fillet("Face rim fillet", [F.face_pt(s, -W / 2, s_mid, fb), F.face_pt(s, W / 2, s_mid, fb)], "r_plan", body="face_env")
    s.fillet("Crease fillet", [[0.0, v("crease_fy"), H]], "r_crease", body="face_env")
    s.combine("Hood form", "shell", ["face_env"], "intersect")
    # the seam (R24, N1): the lip, the floor and the rear wall are the base's; the side walls end on the flats
    s.box("Lip to the base", ["-W / 2 - wall", "-wall", "-wall"], ["W + 2 * wall", "2 * wall + clr_remove", "lip + wall + crease_gap"],
          operation="cut", targets=["shell"])
    s.box("Crease seat", ["-inner_x", "wall - 0.1", "lip - wall"], ["2 * inner_x", "wall / cos_t - wall + 0.2 + crease_gap", "wall + crease_gap"],
          operation="cut", targets=["shell"])
    s.box("Floor seat", ["-W / 2 - wall", "-wall", "-wall"], ["W + 2 * wall", "D + 2 * wall", "floor_t + wall"], operation="cut",
          targets=["shell"])
    s.box("Rear wall seat", ["-W / 2 - wall", "D - wall", "-wall"], ["W + 2 * wall", "2 * wall", "H"], operation="cut",
          targets=["shell"])
    # the rear datum (N1): a strip under the top's rear round, its back on the base's rear wall, its underside 45 deg
    # facing down and forward (in the hood's face-down print it faces 75 deg from straight down); it fills the crescent
    # the top's inner round would leave hanging there
    with s.sketch("Rear datum profile", "YZ", offset="-(W / 2 - r_plan - 1)") as sk:
        sk.polyline([("D - wall", "H - wall + 0.5"), ("D - wall", "H - wall - rear_datum_h"),
                     ("D - wall - rear_datum_h - 0.5", "H - wall + 0.5")])
    s.extrude("Rear datum", "Rear datum profile", "2 * (W / 2 - r_plan - 1)", operation="join", targets=["shell"])
    # the corners' rounds are the base's: the hood keeps nothing within r_plan + 1 of a corner below the top
    for side, x0 in (("R", "W / 2 - r_plan - 1"), ("L", "-W / 2 - 1")):
        zt = "lip + crease_gap"                     # the seat's parting line leans back seam_k from the crease down
        with s.sketch(f"Front wrap seat {side} profile", "YZ", offset=x0) as sk:
            sk.polyline([("-form_over", "-form_over"), (f"hood_wall_y0 + ({zt} + form_over) * seam_k", "-form_over"),
                         ("hood_wall_y0", zt), ("-form_over", zt)])
        s.extrude(f"Front wrap seat {side}", f"Front wrap seat {side} profile", "r_plan + 2", operation="cut", targets=["shell"])
        s.box(f"Rear wrap seat {side}", [x0, "hood_wall_y1", "-form_over"], ["r_plan + 2", "D - hood_wall_y1 + form_over", "H - wall + form_over"],
              operation="cut", targets=["shell"])


def base_corners(s: Script, base: str = "base") -> None:
    """The lip and the rear wall wrap round the base's corners, `wall` thick, `wrap_d` deep; then the base is cut to the
    case's outer surface: its plan corners (r_plan) with the bottom perimeter bevelled
    `reveal`, and the hood's rounded block (the top's rounds)."""
    for side, x0 in (("R", "W / 2 - wall"), ("L", "-W / 2")):
        with s.sketch(f"Front wrap {side} profile", "YZ", offset=x0) as sk:       # its rear face leans as the seat's
            sk.polyline([(0, 0), ("wrap_d + (lip + crease_gap) * seam_k", 0), ("wrap_d + crease_gap * seam_k", "lip"), (0, "lip")])
        s.extrude(f"Front wrap {side}", f"Front wrap {side} profile", "wall", operation="join", targets=[base])
        s.box(f"Rear wrap {side}", [x0, "D - wrap_d", 0], ["wall", "wrap_d", "H - wall - clr_remove"], operation="join", targets=[base])
    v = s.v
    W, D = v("W"), v("D")
    zm = v("H") / 2
    s.box("Base plan block", ["-W / 2", 0, 0], ["W", "D", "H"], body="base_env")
    s.fillet("Base plan front fillet", [[-W / 2, 0.0, zm], [W / 2, 0.0, zm]], "r_plan", body="base_env")
    s.fillet("Base plan rear fillet", [[-W / 2, D, zm], [W / 2, D, zm]], "r_plan", body="base_env")
    s.chamfer("Base bed bevel", [[0.0, 0.0, 0.0], [0.0, D, 0.0], [-W / 2, D / 2, 0.0], [W / 2, D / 2, 0.0]], "reveal", body="base_env")
    # the top's rounds: the hood's own block (its front runs on ahead, so its top rounds stop short of the base's front corners)
    SS.rounded_block(s, "Base form", "-W / 2", "-(r_plan + 1)", 0, "W / 2", "D", "H", "base_top")
    s.combine("Base form cut", base, ["base_env"], "intersect")           # one tool each: several intersect their union
    s.combine("Base top cut", base, ["base_top"], "intersect")


def crease_lap(s: Script) -> None:
    """The parting line over the lip: the lip's top keeps an outer edge `wall - lap_w` thick and steps down `lap_h`
    behind it; a rib from the face's lower edge hangs into the step, `crease_gap` from every face. The rib's front leans
    back `lap_tilt` toward its foot, so it needs no support in the hood's face-down print."""
    p = s.param
    p("lap_w", 1.0, "the lip's step: its width (y), behind the lip's outer edge (0.8 of the lip's wall stays outside it)")
    p("lap_h", 1.0, "the lip's step: its depth below the lip's top")
    p("lap_tilt", 20, "the lap rib's front face leans back this far from the vertical toward its foot (its print overhang)", unit="deg")
    p("lap_y0", "wall - lap_w", "derived: the step's front (the lip's outer edge's back face)")
    s.box("Crease step", ["-inner_x", "lap_y0", "lip - lap_h"], ["2 * inner_x", "lap_w + 0.5", "lap_h + 0.5"], operation="cut", targets=["base"])
    z0, z1 = "lip - lap_h + crease_gap", "lip + crease_gap"
    with s.sketch("Crease lap profile", "YZ", offset="-inner_x + clr_remove") as sk:
        sk.polyline([("lap_y0 + crease_gap", f"{z1} + 0.5"), ("wall", f"{z1} + 0.5"), ("wall", z0),
                     ("lap_y0 + crease_gap + (lap_h - crease_gap) * tan(lap_tilt)", z0), ("lap_y0 + crease_gap", z1)])
    s.extrude("Crease lap", "Crease lap profile", "2 * (inner_x - clr_remove)", operation="join", targets=["shell"])


def window(s: Script) -> None:
    """The screen window through the bezel (as airq_face.window), its plate-side edge a 45 deg bevel `win_bevel` and a
    round `win_r` on the bevel's inner edge, leaving a `plate_facet` facet at the plate."""
    p = s.param
    p("win_r", 0.5, "screen window: the round on its outer edge (past the plate facet)")
    p("win_bevel", f"plate_facet + win_r * (1 - {SQ2} / 2)", "derived: screen window: its 45 deg bevel before the round (<= bezel)")
    p("win_open_t", "win_bevel + win_r * (sqrt(2) - 1)", "derived: screen window: the depth where its straight wall starts, past the round")
    with s.sketch("Window outline", F.slope_plane(s), offset=F.toff("-1")) as sk:
        sk.rect("win_x0", F.ys("win_s0"), "win_x1", F.ys("win_s1"))
    s.extrude("Window", "Window outline", "bezel + 1 + 0.5", operation="cut", targets=["shell"], direction="negative")
    v = s.v
    xm, sm = (v("win_x0") + v("win_x1")) / 2, (v("win_s0") + v("win_s1")) / 2
    pick = lambda t: [F.face_pt(s, xm, v("win_s0"), t), F.face_pt(s, xm, v("win_s1"), t),      # noqa: E731
                      F.face_pt(s, v("win_x0"), sm, t), F.face_pt(s, v("win_x1"), sm, t)]
    s.chamfer("Window bevel", pick(0.0), "win_bevel", body="shell")
    s.fillet("Window round", pick(v("win_bevel")), "win_r", body="shell")


def dot(s: Script) -> None:
    """`dot`: the button's disc, flush with the face (its sketch on the face plane), `dot_depth` deep, matte black."""
    F.orange_dot(s)
    s.rename_body("orange_dot", "dot")


# --- the hex bands, the light window and the USB-C route (Task 8) -----------------------------------------------------
# Round holes on hex pitches, whole rows centred on their flat (spec "Holes"). The intake band runs along the lip (one
# row fits between the 10 mm line and the zone wall's ledge) and wraps onto the right side's flat at the same row
# heights, with more rows above. Behind the right side wall stands the base's right rail: it is drilled behind each
# side hole that opens into the sensor zone; a side hole with the zone wall's ledge or slant behind it (or the
# electronics zone in front of the slant) is cut blind, `blind_skin` left, so the pattern stays whole. Holes keep
# `band_web` off the light window, off the hood snaps' slots and off the face's side round. The outlet band is on the
# rear wall behind the plenum at `out_hole_pitch`, split either side of the USB-C plug's well and cable channel; the
# exhaust band is high on the rear wall right of the well.

SIDE_SNAPS = ("R1", "R2")      # the right side's hood snaps (airq_hold.SNAPS): the side band keeps band_web off their slots


def band_params(s: Script) -> None:
    p = s.param
    p("band_d", 2.2, "hex bands: hole diameter (mini B's)")
    p("band_pitch", 3.5, "hex bands: hole pitch, the intake and the exhaust (mini B's)")
    p("out_hole_pitch", 3.0, "outlet band: hole pitch (owner decision 4: about 49 % open against 36 % at 3.5)")
    p("band_web", 1.2, "hex bands: the face kept round a window, a hole, a snap's slot or a round (shape_layout.WEB)")
    p("blind_skin", 0.6, "a blind band hole's skin on the wall's inner face (three 0.2 layers): where the zone wall or a part faces it")
    p("clr_holes", "clr_remove + 0.5", "gap next to a wall with holes (mini B's)")
    p("band_apart", 20.0, "every intake hole this far (edge to edge) from every outlet hole (spec 'Holes')")
    p("rail_hole_d", "band_d + 2 * clr_remove", "the right rail's holes behind the side band's open holes (the shell's place, clr_remove round)")
    p("rail_cap", 0.4, "rail left over each rail hole, under the zone wall's profile (the zone wall rests on the rail)")
    p("in_z0", "grille_min_z", "intake band's field: its lowest hole edge, the 10 mm line")
    p("in_z1", "ledge_z0", "intake band's front field top: the zone wall's ledge behind the lip (one row fits)")
    p("in_f_x0", "-W / 2 + r_plan", "intake band's front field: the lip's flat between the corner rounds (left)")
    p("in_f_x1", "W / 2 - r_plan", "intake band's front field: right")
    p("in_s_y0", "hood_wall_y0 + band_web", "intake band's side field: band_web behind the parting line to the base's front wrap")
    p("in_s_y1", "D - band_apart - band_d / 2", "intake band's side field: its rear end, band_apart (edge to edge) in front of the rear wall's holes")
    p("in_s_z1", "zw_z0 - rail_cap", "intake band's side field top: under the zone wall's flat")
    p("flat_e", "face_bevel + r_plan * (sqrt(2) - 1)", "derived: the right side's flat ends this far from the face's sharp side edge (its bevel, then its round over 45 deg: r tan 22.5)")
    p("out_z0", "grille_min_z", "outlet band's field: the 10 mm line")
    p("out_z1", "zw_z0 - 2 * rib_d", "outlet band's field top: under the rear-wall rib's 45 deg underside")
    p("out_x0", "-tub_x", "outlet band's left half: from the left rail (the plenum's end)")
    p("out_xm0", "tower_x0 - band_web", "outlet band's left half: to band_web short of the USB-C well's tower")
    p("out_xm1", "tower_x1 + band_web", "outlet band's right half: from band_web past the tower")
    p("out_x1", "tub_x", "outlet band's right half: to the right rail")
    p("exh_x0", "well_x1 + band_web", "exhaust band's field: band_web right of the USB-C well's opening")
    p("exh_x1", "W / 2 - r_plan - band_web", "exhaust band's field: band_web inside the rear wall's flat")
    p("exh_z0", "H - wall - clr_remove - 12.0", "exhaust band's field: lower edge, high on the rear wall")
    p("exh_z1", "H - wall - clr_remove - 2.0", "exhaust band's field: upper edge")


def usb_params(s: Script) -> None:
    """The up/down-angle plug's envelope (pointing down, owner decision 5), its well and the cable's channel."""
    p = s.param
    p("usb_plug_w", 12.5, "a straight USB-C plug's overmold width (typical, to confirm): it still plugs in through the well")
    p("usb_plug_h", 7.0, "a straight USB-C plug's overmold height (typical, to confirm)")
    p("plug_w", 12.5, "the up/down-angle plug's body: its width (x) on J1's axis, at most (buying limit, README)")
    p("plug_out", 8.0, "the angled plug's body: its depth out of J1's mouth (y); a deeper one stands proud of the back face")
    p("plug_up", 4.0, "the angled plug's body: its reach over J1's axis (z), at most")
    p("plug_down", 17.0, "the angled plug's body: its reach under J1's axis (z) to the cable's exit, at most")
    p("cable_d", 4.5, "the USB-C cable's diameter at most (the channel's lips hold a cable over chan_mouth)")
    p("well_x0", "usb_x - plug_w / 2 - clr_remove", "derived: the plug well's left side, clr_remove off the plug")
    p("well_x1", "usb_x + plug_w / 2 + clr_remove", "derived: the plug well's right side")
    p("well_y0", "board_y0 + board_d - clr_remove", "derived: the plug well's front: clr_remove in front of J1's mouth (the board's rear edge)")
    p("well_z0", "usb_z - plug_down - clr_remove", "derived: the plug well's floor (the cable's channel starts here)")
    p("well_z1", "usb_z + plug_up + clr_remove", "derived: the plug well's top in the rear wall (its roof springs from here)")
    p("well_bridge", 8.0, "the well's roof in the rear wall: a bridge this wide between 45 deg shoulders")
    p("well_rise", "(well_x1 - well_x0 - well_bridge) / 2", "derived: the roof's 45 deg shoulders rise this far")
    p("tower_x0", "well_x0 - iwall", "derived: the well's tower (its walls through the plenum to the zone wall): left face")
    p("tower_x1", "well_x1 + iwall", "derived: the tower's right face")
    p("tower_y0", "well_y0 - iwall", "derived: the tower's front face")
    p("chan_w", "cable_d + 2 * clr_remove", "derived: the cable channel's width and depth (flush with the back face)")
    p("chan_x0", "usb_x - chan_w / 2", "derived: the cable channel's left side, on J1's axis")
    p("chan_x1", "usb_x + chan_w / 2", "derived: the cable channel's right side")
    p("chan_y0", "D - chan_w", "derived: the cable channel's front")
    p("chan_mouth", "cable_d - 0.4", "the channel's lips leave its mouth this wide (each lip one 0.4 line, mini B's): the cable presses in past them")
    p("chan_lip_t", 1.0, "the channel's lips: their thickness along y, at the back face")
    p("notch_k", 1.2, "the zone wall notch's left side: its run per rise (50 deg in the zone wall's print)", unit="")
    p("usb_round", 0.5, "the well's opening: the round on its outer edge (a visible edge: lesson 4)")


def _seg_dist(p, a, b) -> float:
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def _poly_dist(p, poly) -> float:
    """Distance from p to a convex polygon (0 inside)."""
    n = len(poly)
    cross = [(poly[(i + 1) % n][0] - poly[i][0]) * (p[1] - poly[i][1]) - (poly[(i + 1) % n][1] - poly[i][1]) * (p[0] - poly[i][0])
             for i in range(n)]
    if all(c >= 0 for c in cross) or all(c <= 0 for c in cross):
        return 0.0
    return min(_seg_dist(p, poly[i], poly[(i + 1) % n]) for i in range(n))


def _rows(u0: float, u1: float, zs: list[float], pitch: float, d: float, parity0: int = 0) -> list[list[float]]:
    """Each row's u positions at `pitch`, odd rows (counted from parity0) offset pitch / 2, every hole inside [u0, u1],
    the whole pattern centred on [u0, u1]."""
    r = d / 2
    rows = []
    for k, _ in enumerate(zs):
        u, row = u0 + r + (pitch / 2 if (k + parity0) % 2 else 0.0), []
        while u <= u1 - r + 1e-9:
            row.append(u)
            u += pitch
        rows.append(row)
    flat = [u for row in rows for u in row]
    shift = (u0 + u1) / 2 - (min(flat) + max(flat)) / 2 if flat else 0.0
    return [[u + shift for u in row] for row in rows]


def _row_zs(z0: float, z1: float, pitch: float, d: float) -> list[float]:
    """Row heights at pitch * sqrt(3) / 2 from z0 + d / 2, as many whole rows as fit under z1, centred on [z0, z1]."""
    rp, r = pitch * SS.ROW_K, d / 2
    n = int((z1 - z0 - d) / rp + 1e-9) + 1
    lo = z0 + r + ((z1 - z0) - ((n - 1) * rp + d)) / 2
    return [lo + k * rp for k in range(n)]


def snap_slot_polys(v) -> dict:
    """{snap: the (y, z) quad round its slots and beam} for the right side's snaps."""
    hw, L, g = v("snap_w") / 2, v("snap_arm"), v("slot_g")
    st, ct, z0 = v("sin_t"), v("cos_t"), v("snap_z0")
    out = {}
    for q in H.SNAPS:
        tag = f"{q['side']}{q['n']}"
        if tag in SIDE_SNAPS:
            y = v(q["y"])
            pt = lambda s_, u: (y + s_ * st + u * ct, z0 + s_ * ct - u * st)        # noqa: E731  airq_hold._snap_pt
            out[tag] = [pt(-g, -hw - g), pt(L, -hw - g), pt(L, hw), pt(-g, hw)]
    return out


def rail_top(v) -> list[tuple[float, float]]:
    """The right rail's top (y, z): the zone wall's underside profile (airq.rails)."""
    return [(v("wall") - 0.5, v("ledge_z0")), (v(C.yb("ledge_z0")), v("ledge_z0")), (v(C.yb("zw_z0")), v("zw_z0")),
            (v("D - wall") + 0.5, v("zw_z0"))]


def _under_rail_top(v, y: float, z: float, top) -> float:
    """How far (y, z) lies under the rail's top profile (negative over it)."""
    zt = next((a[1] + (b[1] - a[1]) * (y - a[0]) / (b[0] - a[0]) for a, b in zip(top, top[1:]) if a[0] <= y <= b[0]), None)
    if zt is None or z >= zt:
        return -1.0
    return min(_seg_dist((y, z), a, b) for a, b in zip(top, top[1:]))


RAIL_AIR = 0.3      # free air a rail hole opens into, inside the rail, at its circle's nearest point (the check probes it)


def behind_rail(v) -> list[tuple[float, float, float, float]]:
    """(y0, z0, y1, z1): what stands within RAIL_AIR of the right rail's inner face, in the side's (y, z) plane: each
    standoff's chord there, its post from the floor to the zone wall, its collar and the cone under it (at the collar's
    radius: the cone is narrower). A side hole whose rail hole meets one is blind (Task 9: H2's post stands in the rail)."""
    out, edge = [], v("tub_x") - RAIL_AIR
    for _, (xn, yn) in C.HOLES:
        x, y = v(xn), v(yn)
        for rad, z0 in ((v("standoff_d") / 2, v("floor_t")), (v("standoff_d / 2 + collar_w"), v("zw_z0 - collar_h - collar_w * collar_cone"))):
            if x + rad > edge:
                c = math.sqrt(rad * rad - max(edge - x, 0.0) ** 2)
                out.append((y - c, z0, y + c, v("zw_z0")))
    return out


def _box_dist(p, b) -> float:
    (y, z), (y0, z0, y1, z1) = p, b
    return math.hypot(max(y0 - y, 0.0, y - y1), max(z0 - z, 0.0, z - z1))


def band_layout(v) -> dict:
    """Every band's holes as numbers: {band: {"face", "holes": [(u, z, state)]}} with state "open" or "blind", u along
    x on the front and the rear, along y on the right side; the omitted holes are left out."""
    d, r, web = v("band_d"), v("band_d") / 2, v("band_web")
    pitch, rp = v("band_pitch"), v("band_pitch") * SS.ROW_K
    # the front: one centred row under the ledge; the light window replaces the holes round it
    zf = _row_zs(v("in_z0"), v("in_z1"), pitch, d)
    lsw = (v("lsw_x"), v("lsw_z"), v("lsw_d") / 2)
    front = [(u, z, "open") for z, row in zip(zf, _rows(v("in_f_x0"), v("in_f_x1"), zf, pitch, d)) for u in row
             if math.hypot(u - lsw[0], z - lsw[1]) >= lsw[2] + web + r - 1e-9]
    # the right side: the front's rows and on up the same lattice, centred on the side's flat
    zs = [zf[0] + k * rp for k in range(int((v("in_s_z1") - zf[0] - r) / rp + 1e-9) + 1)]
    polys = list(snap_slot_polys(v).values())
    seam = ((v("hood_wall_yb"), v("floor_t")), (v("hood_wall_y0"), v("lip + crease_gap")))    # the front wraps' parting line
    top, rr, cap = rail_top(v), v("rail_hole_d") / 2, v("rail_cap")
    behind = behind_rail(v)
    st, ct, lip = v("sin_t"), v("cos_t"), v("lip")
    side = []
    for z, row in zip(zs, _rows(v("in_s_y0"), v("in_s_y1"), zs, pitch, d)):
        for y in row:
            if any(_poly_dist((y, z), q) < web + r - 1e-9 for q in polys) or _seg_dist((y, z), *seam) < web + r - 1e-9:
                continue
            if y * ct - (z - lip) * st < v("flat_e") + web + r - 1e-9:      # off the flat: the face's side round
                continue
            clear = _under_rail_top(v, y, z, top) >= rr + cap - 1e-9 and all(_box_dist((y, z), b) >= rr for b in behind)
            side.append((y, z, "open" if clear else "blind"))
    # the rear: the outlet band either side of the well's tower, the exhaust band high, right of the well
    po = v("out_hole_pitch")
    zo = _row_zs(v("out_z0"), v("out_z1"), po, d)
    outlet = [(u, z, "open") for x0, x1 in ((v("out_x0"), v("out_xm0")), (v("out_xm1"), v("out_x1")))
              for z, row in zip(zo, _rows(x0, x1, zo, po, d)) for u in row]
    ze = _row_zs(v("exh_z0"), v("exh_z1"), pitch, d)
    exhaust = [(u, z, "open") for z, row in zip(ze, _rows(v("exh_x0"), v("exh_x1"), ze, pitch, d)) for u in row]
    return {"intake front": {"face": "front", "holes": front}, "intake side": {"face": "right", "holes": side},
            "outlet": {"face": "rear", "holes": outlet}, "exhaust": {"face": "rear", "holes": exhaust}}


def band_counts(v, layout: dict | None = None) -> dict:
    """{"intake" | "outlet" | "exhaust": {"open", "blind", "area" (the open holes'), ...}}; the outlet's with its
    shortfall against R18's 660.1."""
    lay = layout or band_layout(v)
    hole = SS.field_area(1, v("band_d"))
    out = {}
    for kind, pieces in (("intake", ("intake front", "intake side")), ("outlet", ("outlet",)), ("exhaust", ("exhaust",))):
        hs = [h for p in pieces for h in lay[p]["holes"]]
        n_open = sum(1 for h in hs if h[2] == "open")
        out[kind] = {"open": n_open, "blind": len(hs) - n_open, "area": n_open * hole}
    # R18's intake is every opening into the sensor zone: the band's open holes and the light-sensor window (its free
    # line to the VEML7700 is air: the check's air_lsw)
    out["intake"]["window"] = math.pi / 4 * v("lsw_d") ** 2
    out["intake"]["open_area"] = out["intake"]["area"] + out["intake"]["window"]
    out["outlet"]["target"] = 660.1
    out["outlet"]["shortfall"] = max(0.0, 660.1 - out["outlet"]["area"])
    return out


def _at(v, origin: str, x: float) -> str:
    """x written from a parameter expression, so the hole follows the field it belongs to."""
    return f"({origin}) + {x - v(origin):.4f}"


BAND_ORIGIN = {"intake front": ("in_f_x0", "in_z0"), "intake side": ("in_s_y0", "in_z0"), "outlet": ("out_x0", "out_z0"),
               "exhaust": ("exh_x0", "exh_z0")}


def hole_bands(s: Script, base: str = "base", shell: str = "shell") -> dict:
    """Cut every band (`band_layout`): the front's and the rear's through the base's lip and rear wall, the side's
    through the shell's right wall, blind ones from the outside to `blind_skin` of the inner face; the right rail
    drilled behind each open side hole. Returns `band_counts` with each band's holes (as `airq.BANDS`)."""
    v = s.v
    lay = band_layout(v)
    for band, piece in lay.items():
        ou, oz = BAND_ORIGIN[band]
        tag = band.capitalize()
        for i, (u, z, state) in enumerate(piece["holes"]):
            uu, zz = _at(v, ou, u), _at(v, oz, z)
            name = f"{tag} hole {i + 1}"
            if piece["face"] == "front":
                y0, h = ("-wall / 2", "wall + wall / 2 - blind_skin") if state == "blind" else ("-wall / 2", "2 * wall")
                s.cylinder(name, [uu, y0, zz], "band_d", h, axis="Y", operation="cut", targets=[base])
            elif piece["face"] == "rear":
                s.cylinder(name, [uu, "D - wall - wall / 2", zz], "band_d", "2 * wall", axis="Y", operation="cut", targets=[base])
            else:
                x0, h = ("inner_x + blind_skin", "wall - blind_skin + wall / 2") if state == "blind" else ("inner_x - wall / 2", "2 * wall")
                s.cylinder(name, [x0, uu, zz], "band_d", h, axis="X", operation="cut", targets=[shell])
                if state == "open":
                    s.cylinder(f"Rail hole {i + 1}", ["tub_x - iwall / 2", uu, zz], "rail_hole_d", "2 * iwall", axis="X",
                               operation="cut", targets=[base])
    counts = band_counts(v, lay)
    for kind, pieces in (("intake", ("intake front", "intake side")), ("outlet", ("outlet",)), ("exhaust", ("exhaust",))):
        counts[kind]["holes"] = {p: lay[p]["holes"] for p in pieces}
    return counts


def light_window(s: Script, base: str = "base") -> None:
    """The light-sensor window: a round hole through the lip in front of the tongue's VEML7700, in the intake band in
    place of the holes round it (band_layout keeps band_web off it)."""
    s.cylinder("Light-sensor window", ["lsw_x", "-wall / 2", "lsw_z"], "lsw_d", "2 * wall", axis="Y", operation="cut", targets=[base])


def usb_route(s: Script, base: str = "base", zone_wall: str = "zone_wall") -> None:
    """The angled plug's well: a tower from the plenum's floor to the zone wall (its walls `iwall`) round the plug's
    envelope, open through the rear wall (the opening's top a `well_bridge` bridge between 45 deg shoulders), the zone
    wall notched over it; under the well's floor the cable's channel, flush with the back face, down to the base's
    lower edge and through the floor's edge (the notch through the reveal), its lips at the back face leaving
    `chan_mouth`. A straight plug passes the same well out of the back. The opening's outer edge is rounded."""
    s.box("USB-C well tower", ["tower_x0", "tower_y0", "well_z0 - iwall"], ["tower_x1 - tower_x0", "D - wall - tower_y0 + wall / 2",
          "zw_z0 - well_z0 + iwall"], operation="join", targets=[base])
    s.box("USB-C channel tower", ["chan_x0 - iwall", "chan_y0 - iwall", "floor_t - wall / 2"],
          ["chan_w + 2 * iwall", "chan_w + iwall - wall / 2", "well_z0 - iwall - floor_t + wall"], operation="join", targets=[base])
    s.box("USB-C well", ["well_x0", "well_y0", "well_z0"], ["well_x1 - well_x0", "D - well_y0 + wall", "well_z1 - well_z0"],
          operation="cut", targets=[base])
    H._xz(s, "USB-C well roof", "D - wall - wall / 2", "2 * wall",
          [("well_x0", "well_z1 - wall / 2"), ("well_x0", "well_z1"), ("well_x0 + well_rise", "well_z1 + well_rise"),
           ("well_x1 - well_rise", "well_z1 + well_rise"), ("well_x1", "well_z1"), ("well_x1", "well_z1 - wall / 2")],
          operation="cut", targets=(base,))
    s.box("USB-C channel", ["chan_x0", "chan_y0", "-wall"], ["chan_w", "chan_w + wall", "well_z0 + wall + wall / 2"],
          operation="cut", targets=[base])
    lip = "(chan_w - chan_mouth) / 2"
    for side, x0 in (("left", "chan_x0"), ("right", f"chan_x1 - {lip}")):
        # from the bed, its back on the bed bevel's line (Task 9: no lip hangs over the bevel)
        H._yz(s, f"USB-C channel lip {side}", x0, lip, [("D - chan_lip_t", 0), ("D - reveal", 0), ("D", "reveal"), ("D", "well_z0"),
                                                        ("D - chan_lip_t", "well_z0")], operation="join", targets=(base,))
    s.box("USB-C well notch", ["well_x0", "well_y0", "zw_z0 - wall"], ["well_x1 - well_x0", "D - well_y0", "zw_z1 - zw_z0 + 2 * wall"],
          operation="cut", targets=[zone_wall])
    # the notch's left side faces +x: the zone wall's print (on its right end) would hang it level; bevelled notch_k
    # back from the bottom face up, it faces 50 deg down there; the tower's left wall still meets the underside
    H._xz(s, "USB-C well notch bevel", "well_y0", "D - well_y0 + wall",
          [("well_x0", "zw_z0"), ("well_x0", "zw_z1 + wall / 2"), ("well_x0 - notch_k * (zw_z1 + wall / 2 - zw_z0)", "zw_z1 + wall / 2")],
          operation="cut", targets=(zone_wall,))
    v = s.v
    D, x0, x1, z0, z1, rise = v("D"), v("well_x0"), v("well_x1"), v("well_z0"), v("well_z1"), v("well_rise")
    picks = [[x0, D, (z0 + z1) / 2], [x1, D, (z0 + z1) / 2], [x0 + rise / 2, D, z1 + rise / 2], [x1 - rise / 2, D, z1 + rise / 2],
             [(x0 + x1) / 2, D, z1 + rise], [(x0 + v("chan_x0")) / 2, D, z0], [(x1 + v("chan_x1")) / 2, D, z0]]
    s.fillet("USB-C well round", picks, "usb_round", body=base)
