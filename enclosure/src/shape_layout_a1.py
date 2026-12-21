"""Mini A revision 1's layout (docs/superpowers/specs/2026-12-20-mini-a-revision-design.md): the shape study's A
(`shape_layout.layout_a`) with its board and tongue where they are, in a hood-and-L-base case 4 mm wider (to the
right, so the button's flexure stays on the front's flat beside the radius-6 round), deep enough that a down-angle
USB-C plug's envelope ends flush with the back face, and tall enough that the plug's opening stays under the
back-top round; the SEN66 moved forward so the plug's drop keeps PORT_GAP from its port face; two hole bands of whole
rows (intake on the left side only, the front quiet; outlet on the right side and the back).

The down-angle plug (owner, 2026-12-20): J1 lies flat, so the plug's head runs back from J1's mouth on its axis and
its drop turns down at the back, the cable leaving the drop's bottom. The envelope (`PLUG_A`) is the head, plug_w
across (x) and plug_up over and plug_head_dn under the axis, from the mouth to plug_out out (y), and the drop, the
same width, the last plug_t of plug_out, from the axis down to plug_down under it. The base's back wall ends
r_top + frame_lip under the top, below the head's top: the base rises there in a step round the head
(`step_box`), into a notch in the hood's frame (owner: "step the seam").

Pure Python (no SolidCraft), imported by the revision's generators and their tests; `shape_layout`, `shape_study`
and `shape_layout_b1` are read, not edited. World frame as `shape_layout`: x right, y front (0) to rear (D), z up from
the shelf; a box is (x0, y0, z0, x1, y1, z1); a hole's place on a face is (u, z), u along x on the front and rear and
along y on the left and right.
"""
from __future__ import annotations

import math
from dataclasses import replace
from functools import lru_cache

import clearances as CL
import shape_layout as SL
import shape_layout_b1 as SLB1
import shape_study as SS

CLR_REMOVE, CLR_ALIGN, WALL = CL.CLR_REMOVE, CL.CLR_ALIGN, CL.WALL

FORM = {"r_plan": 6.0, "r_top": 4.0, "frame_lip": 1.0, "clr_holes": CLR_REMOVE + 0.5}
# the down-angle USB-C plug's envelope on J1's mouth (a guess until a cable is bought; spec "USB-C and the cable")
PLUG_A = {"plug_w": 12.5, "plug_out": 12.0, "plug_t": 7.5, "plug_up": 3.5, "plug_head_dn": 3.5, "plug_down": 24.0,
          "cable_d": 4.5}
GROW_W = 4.0          # spec "Size": the case grows this much to the right (the button's flexure on the flat)
PORT_GAP = 4.45       # spec "SEN66 ports": the shape study's port-to-wall gap, kept in front of the SEN66's ports
INTAKE_MIN, OUTLET_MIN = 155.0, 296.0     # the study's open areas (mm2)
SEN_D_TOL, CRIB_T = 0.5, 1.2              # the SEN66's depth tolerance; the cradle's rib thickness (airq_mini_a)


def board_y1(lay) -> float:
    """The board's rear edge: J1's mouth."""
    return SL.part_boxes(lay)["board"][4]


def axis(lay) -> tuple[float, float]:
    """J1's axis (x, z); its y runs back from the mouth (`board_y1`)."""
    u = SL.place(lay.board_rot, lay.board_at, SL.usb_local(1.0, 1.0))
    return (u[0] + u[3]) / 2, (u[2] + u[5]) / 2


def _drop_y0(lay) -> float:
    return board_y1(lay) + PLUG_A["plug_out"] - PLUG_A["plug_t"] - CLR_REMOVE


@lru_cache(maxsize=1)
def _off_front_round(path, r):
    """A cable path whose last run (into J2, along y at the wall-side x) turns off its approach along x in the hood's
    front-left inner plan round (radius r_plan - wall about (r_plan, r_plan)): the turn moved back along y, the cable
    first running back at the approach's x, so the keep-out square (half-side r) round the turn stays inside the
    round. J2's run and the route's length are unchanged (layout_a's route was drawn for the first build's radius-3
    round)."""
    rp, ri = FORM["r_plan"], FORM["r_plan"] - WALL
    *head, a, k, end = path
    if not (abs(a[1] - k[1]) < 1e-9 and abs(k[0] - end[0]) < 1e-9 and k[1] - r < rp):
        return path
    dx = rp - (k[0] - r)
    y_t = rp + r - math.sqrt(max(0.0, ri * ri - dx * dx)) + 0.01 if dx <= ri + 1e-9 else None
    if y_t is None:
        raise ValueError(f"cable run at x {k[0]} lies outside the front round")
    if y_t <= k[1]:
        return path
    return (*head, a, (a[0], y_t, a[2]), (k[0], y_t, k[2]), end)


def layout_a1():
    """Revision 1's layout: A's board and tongue poses; W + GROW_W; D = the mouth + plug_out + clr_remove; H = J1's
    axis + plug_up + clr_remove + r_top; the SEN66 forward by what PORT_GAP needs, its GH route with it, the slack bay
    in front of its cradle; the openings the band pieces and A's windows, light hole and USB-C opening (on the new
    back face)."""
    a = SL.layout_a()
    W = a.W + GROW_W
    D = board_y1(a) + PLUG_A["plug_out"] + CLR_REMOVE
    H = axis(a)[1] + PLUG_A["plug_up"] + CLR_REMOVE + FORM["r_top"]
    port = SL.part_boxes(a)["sen66"][4]
    dy = max(0.0, PORT_GAP - (_drop_y0(a) - port))
    sen_at = (a.sen_at[0], a.sen_at[1] - dy, a.sen_at[2])
    paths = dict(a.paths)
    y_plug = paths["gh"][0][1]
    gh = tuple((p[0], p[1] - dy, p[2]) if abs(p[1] - y_plug) < 1e-9 else p for p in paths["gh"])
    gh = _off_front_round(gh, SL._gh_d() / 2)
    lay = replace(a, name="a1", W=W, D=D, H=H, sen_at=sen_at, r_plan=FORM["r_plan"], snap_sides=(), snap_tab="shell",
                  paths=(("gh", gh), ("qwiic", paths["qwiic"])),
                  routes=SL._routes(SL._manhattan(gh) + 2 * SL.PLUG_BEND, SL._manhattan(paths["qwiic"]) + 2 * SL.PLUG_BEND))
    parts = SL.part_boxes(lay)
    sen = parts["sen66"]
    bay = (a.slack_bay[0], 2 * WALL + CL.CLR_SNAP + CLR_ALIGN, a.slack_bay[2], a.slack_bay[3],
           sen[1] - SEN_D_TOL - CLR_ALIGN - CRIB_T, SL.OPEN_MIN)
    fixed = []
    for k, face, bx in a.openings:
        if k in ("window_co2", "window_pm", "light"):
            fixed.append((k, face, bx))                           # on the front, y 0: unchanged
        elif k == "usb":
            fixed.append(SL._opening("usb", "rear", W, D, *SL._face_uz(face, bx)))
    lay = replace(lay, slack_bay=bay, antenna_to_sen66=SL.box_gap(parts["antenna"], sen), openings=tuple(fixed))
    pieces = []
    for kind, bs in bands(lay).items():
        pieces += [SL._opening(kind, face, W, D, *bb) for face, bb in bs]
    return replace(lay, openings=tuple(pieces) + tuple(fixed))


# --- the back panel, the plug, the step, the cable -----------------------------------------------------

def panel(lay) -> tuple[float, float, float, float]:
    """(x0, x1, z0, z1): the back wall's face inside the hood's frame (as `hood_base.panel_exprs`)."""
    lip = FORM["frame_lip"]
    return (FORM["r_plan"] + lip, lay.W - FORM["r_plan"] - lip, SLB1._reveal(), lay.H - FORM["r_top"] - lip)


def head_box(lay) -> SL.Box:
    """The plug's head on J1's mouth, clr_remove larger but on the mouth's side: y from the mouth to the back face."""
    x, z = axis(lay)
    c, p = CLR_REMOVE, PLUG_A
    return (x - p["plug_w"] / 2 - c, board_y1(lay), z - p["plug_head_dn"] - c,
            x + p["plug_w"] / 2 + c, lay.D, z + p["plug_up"] + c)


def drop_box(lay) -> SL.Box:
    """The plug's drop: the last plug_t of the envelope, from the axis down plug_down, clr_remove larger."""
    x, z = axis(lay)
    c, p = CLR_REMOVE, PLUG_A
    return (x - p["plug_w"] / 2 - c, _drop_y0(lay), z - p["plug_down"] - c, x + p["plug_w"] / 2 + c, lay.D, z)


def step_box(lay) -> SL.Box:
    """The base's step round the head, over the panel's top edge: a wall each side of the head, up to the head's top
    (the hood's frame is the head's ceiling); y the back wall's."""
    h = head_box(lay)
    return (h[0] - WALL, lay.D - WALL, panel(lay)[3], h[3] + WALL, lay.D, h[5])


def cable_path(lay) -> tuple[SL.Box, SL.Box]:
    """The cable's channel: cable_d + 2 clr_remove across and deep, flush with the back face, centred on J1's x, down
    from the drop's bottom to the shelf; then the notch through the foot so the cable lies flat."""
    x, _ = axis(lay)
    w = PLUG_A["cable_d"] + 2 * CLR_REMOVE
    x0, x1, y0 = x - w / 2, x + w / 2, lay.D - w
    return ((x0, y0, w, x1, lay.D, drop_box(lay)[2]), (x0, y0, 0.0, x1, lay.D, w))


# --- the hole bands --------------------------------------------------------------------------------

FACES = {"intake": ("left",), "outlet": ("right", "rear")}


def _rows(lay, kind: str) -> list[float]:
    if kind == "intake":
        ko = SL.keepouts(lay)
        return SLB1.band_rows(SL.OPEN_MIN, min(ko["plug_j2"][2], ko["plug_j4"][2]) - SL.WEB)
    oc = SL.apply(lay.sen_rot, lay.sen_at, SL.sen_local()["outlet"])
    return SLB1.band_rows(SL.OPEN_MIN, oc[2] + SL.SEN["outlet_d"] / 2)


def _flat(lay, face: str) -> tuple[float, float]:
    """The u range a band's holes lie in: the side flats between the plan rounds; the rear right of the step and the
    channel, WEB clear, to the panel's right edge."""
    if face == "rear":
        return max(step_box(lay)[3], cable_path(lay)[0][3]) + SL.WEB, panel(lay)[1]
    return FORM["r_plan"], lay.D - FORM["r_plan"]


def band_centres(lay) -> dict:
    """{"intake"/"outlet": [(face, [(u, z), ...]), ...]}: every hole's centre (before any is made blind)."""
    out = {}
    for kind, faces in FACES.items():
        rows = _rows(lay, kind)
        out[kind] = [(face, [(u, z) for k, z in enumerate(rows) for u in SLB1._row_holes(*_flat(lay, face), k)])
                     for face in faces]
    return out


def bands(lay) -> dict:
    """{"intake"/"outlet": [(face, (u0, u1, z0, z1)), ...]}: each piece's extent, the holes' edges."""
    r = SLB1._hole()[0] / 2
    return {k: [(f, (min(u for u, _ in hs) - r, max(u for u, _ in hs) + r,
                     min(z for _, z in hs) - r, max(z for _, z in hs) + r)) for f, hs in v]
            for k, v in band_centres(lay).items()}


def open_area_a1(lay, kind: str) -> float:
    """The open area (mm2) of a band's holes, all open."""
    return SS.field_area(sum(len(hs) for _, hs in band_centres(lay)[kind]), SLB1._hole()[0])
