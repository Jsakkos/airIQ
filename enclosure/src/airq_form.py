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
import airq_face as F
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
        s.box(f"Front wrap seat {side}", [x0, "-form_over", "-form_over"], ["r_plan + 2", "hood_wall_y0 + form_over", "lip + crease_gap + form_over"],
              operation="cut", targets=["shell"])
        s.box(f"Rear wrap seat {side}", [x0, "hood_wall_y1", "-form_over"], ["r_plan + 2", "D - hood_wall_y1 + form_over", "H - wall + form_over"],
              operation="cut", targets=["shell"])


def base_corners(s: Script, base: str = "base") -> None:
    """The lip and the rear wall wrap round the base's corners, `wall` thick, `wrap_d` deep; then the base is cut to the
    case's outer surface: its plan corners (r_plan) with the bottom perimeter bevelled
    `reveal`, and the hood's rounded block (the top's rounds)."""
    for side, x0 in (("R", "W / 2 - wall"), ("L", "-W / 2")):
        s.box(f"Front wrap {side}", [x0, 0, 0], ["wall", "wrap_d", "lip"], operation="join", targets=[base])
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
