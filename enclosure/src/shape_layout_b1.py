"""Mini B revision 1's layout (docs/superpowers/specs/2026-12-19-mini-b-revision-design.md): today's B (`layout_b`) with
its board, SEN66 and tongue where they are, 5 mm wider toward J1 (+x), deep enough at the back for the side-angle plug's
envelope to end flush with the back face, a plug well and cable channel in the back wall, and two hole bands of whole
rows (intake on the front and right, outlet on the left and back) in place of today's carved fields.

Pure Python (no SolidCraft), imported by the revision's generators and their tests; `shape_layout` and `shape_study`
are read, not edited. The cable channel is cable_d + 2 clr_remove deep, flush with the back face, so it reaches past
the 1.8 mm wall's inner face: Task 4 thickens the back wall locally behind it. World frame as `shape_layout`: x right, y front (0) to rear (D), z up from the shelf; a box is
(x0, y0, z0, x1, y1, z1). A hole's place on a face is (u, z), u along x on the front and rear and along y on the
left and right.
"""
from __future__ import annotations

import math
from dataclasses import replace
from functools import lru_cache

import clearances as CL
import shape_layout as SL
import shape_study as SS
from sclib import Script

CLR_REMOVE = CL.CLR_REMOVE

FORM = {"r_plan": 6.0, "r_top": 4.0, "frame_lip": 1.0, "clr_holes": CLR_REMOVE + 0.5}
# the side-angle USB-C plug's envelope on J1's mouth (x across, y out of the mouth, z along the axis) and the cable
PLUG = {"plug_w": 7.5, "plug_out": 12.0, "plug_up": 7.0, "plug_down": 24.0, "cable_d": 4.5}
GROW_W = 5.0          # the owner's extra width, on +x toward J1
INTAKE_MIN, OUTLET_MIN = 155.0, 296.0    # the spec's open areas (mm2)
MAX_EXTRA_ROWS = 8    # the outlet may grow this many rows taller to reach OUTLET_MIN
EPS = 1e-9


@lru_cache(maxsize=1)
def _reveal() -> float:
    s = Script("shape-layout-b1 form")
    SS.form_params(s)
    return s.v("reveal")


def _hole() -> tuple[float, float, float]:
    """(hole_d, pitch, row pitch)."""
    f = SL._form()
    return f["hole_d"], f["hole_pitch"], f["hole_pitch"] * SS.ROW_K


# --- size, fixed openings ------------------------------------------------------------------------

def _board_y1(lay) -> float:
    """The board's rear edge: J1's mouth."""
    return SL.part_boxes(lay)["board"][4]


def _axis(lay) -> tuple[float, float]:
    """J1's axis: (x, z) (its y runs from the mouth, `_board_y1`)."""
    u = SL.place(lay.board_rot, lay.board_at, SL.usb_local(1.0, 1.0))
    return (u[0] + u[3]) / 2, (u[2] + u[5]) / 2


@lru_cache(maxsize=1)
def layout_b1():
    """Revision 1's layout: `layout_b`'s poses in a case W + 5 wide (toward J1) and deep enough that the plug envelope
    ends flush with the back face (D = the mouth + plug_out + clr_remove); the openings are the band pieces and
    `layout_b`'s windows, light window and USB-C opening (the last now on the new back face)."""
    b = SL.layout_b()
    D = _board_y1(b) + PLUG["plug_out"] + CLR_REMOVE
    # W: the owner's +5, or wider where the well's +x edge would leave the panel less than WEB to the frame
    well_x1 = _axis(b)[0] + PLUG["plug_w"] / 2 + CLR_REMOVE
    W = max(b.W + GROW_W, well_x1 + SL.WEB + FORM["frame_lip"] + FORM["r_plan"])
    fixed = []
    for k, face, bx in b.openings:
        if k in ("window_co2", "window_pm", "light"):
            fixed.append((k, face, bx))                           # on the front, y 0: unchanged
        elif k == "usb":
            u0, u1, z0, z1 = SL._face_uz(face, bx)
            fixed.append(SL._opening("usb", "rear", W, D, u0, u1, z0, z1))
    lay = replace(b, name="b1", W=W, D=D, r_plan=FORM["r_plan"], snap_sides=(), openings=tuple(fixed))
    pieces = []
    for kind, bs in bands(lay).items():
        pieces += [SL._opening(kind, face, W, D, *bb) for face, bb in bs]
    return replace(lay, openings=tuple(pieces) + tuple(fixed))


def _fixed(lay, *kinds):
    return [(k, f, bx) for k, f, bx in lay.openings if k in kinds]


# --- the back panel, the well, the cable ---------------------------------------------------------

def panel(lay) -> tuple[float, float, float, float]:
    """(x0, x1, z0, z1): the back wall's face inside the hood's frame."""
    lip = FORM["frame_lip"]
    return (FORM["r_plan"] + lip, lay.W - FORM["r_plan"] - lip, _reveal(), lay.H - FORM["r_top"] - lip)


def well_box(lay) -> SL.Box:
    """The plug envelope on J1's mouth, clr_remove larger on each side but the mouth's: y runs mouth to back face."""
    ax, az = _axis(lay)
    c, p = CLR_REMOVE, PLUG
    return (ax - p["plug_w"] / 2 - c, _board_y1(lay), az - p["plug_down"] - c,
            ax + p["plug_w"] / 2 + c, lay.D, az + p["plug_up"] + c)


def cable_path(lay) -> tuple[SL.Box, ...]:
    """The ⌀cable_d channel: down the back face from the well's bottom to the shelf, then the notch through the foot
    (the channel is cable_d + 2 clr_remove across, flush with the back face, centred on J1's axis)."""
    ax, _ = _axis(lay)
    w = PLUG["cable_d"] + 2 * CLR_REMOVE
    x0, x1, y0 = ax - w / 2, ax + w / 2, lay.D - w
    return ((x0, y0, w, x1, lay.D, well_box(lay)[2]),      # down the back face
            (x0, y0, 0.0, x1, lay.D, w))                   # out through the foot, flat on the shelf


# --- the hole bands --------------------------------------------------------------------------------

def band_rows(z0: float, z1: float) -> list[float]:
    """Hole-centre heights of the whole hex rows inside z0..z1."""
    d, _, rp = _hole()
    out, z = [], z0 + d / 2
    while z + d / 2 <= z1 + 1e-7:
        out.append(z)
        z += rp
    return out


def _row_holes(lo: float, hi: float, k: int) -> list[float]:
    """Hole centres along u of row k (0 lowest) on the flat lo..hi: floor((len - d) / pitch) + 1 on even rows, one fewer
    on odd rows, centred."""
    d, p, _ = _hole()
    n = int((hi - lo - d) / p + EPS) + 1
    m = n if k % 2 == 0 else n - 1
    c = (lo + hi) / 2
    return [c + (i - (m - 1) / 2) * p for i in range(m)]


def _flat(lay, kind: str, face: str) -> tuple[float, float]:
    """The u range a band's holes lie in on a face: between the plan rounds (the rear's outlet: the panel's left, WEB
    clear of the well)."""
    n = lay.W if face in ("front", "rear") else lay.D
    lo, hi = lay.r_plan, n - lay.r_plan
    if face == "rear":
        lo, hi = panel(lay)[0], well_box(lay)[0] - SL.WEB
    return lo, hi


def _rows_of(lay, kind: str, extra: int = 0) -> list[float]:
    d, _, rp = _hole()
    if kind == "intake":
        top = max(b[5] for _, _, b in _fixed(lay, "window_co2", "window_pm"))
        return band_rows(top + SL.WEB, lay.H - FORM["r_top"])
    oc = SL.apply(lay.sen_rot, lay.sen_at, SL.sen_local()["outlet"])
    return band_rows(SL.OPEN_MIN, oc[2] + SL.SEN["outlet_d"] / 2 + extra * rp)


FACES = {"intake": ("front", "right"), "outlet": ("left", "rear")}


def _centres(lay, kind: str, extra: int = 0) -> list[tuple[str, list[tuple[float, float]]]]:
    rows = _rows_of(lay, kind, extra)
    d = _hole()[0]
    out = []
    for face in FACES[kind]:
        lo, hi = _flat(lay, kind, face)
        obst = SL.face_obstacles(lay, face)
        hs = []
        for k, z in enumerate(rows):
            for u in _row_holes(lo, hi, k):
                if all(math.hypot(max(o[0] - u, 0.0, u - o[1]), max(o[2] - z, 0.0, z - o[3])) >= d / 2 + SL.WEB - 1e-9
                       for o in obst):
                    hs.append((u, z))
        out.append((face, hs))
    return out


def _count(pieces) -> int:
    return sum(len(hs) for _, hs in pieces)


def _sep_ok(lay, ins, outs) -> bool:
    pt = lambda f, u, z: (lambda p: p + p)(_world(lay, f, u, z))
    return min(SL.box_gap(pt(f, u, z), pt(g, v, y)) for f, hs in ins for u, z in hs
               for g, hv in outs for v, y in hv) >= SL.SEP_MIN


def _world(lay, face: str, u: float, z: float) -> tuple[float, float, float]:
    return {"front": (u, 0.0, z), "rear": (u, lay.D, z), "left": (0.0, u, z), "right": (lay.W, u, z)}[face]


def _band_centres(lay) -> dict:
    ins = _centres(lay, "intake")
    best = _centres(lay, "outlet")
    for extra in range(1, MAX_EXTRA_ROWS + 1):         # an outlet short of its area grows taller, the 20 mm rule held
        if SS.field_area(_count(best), _hole()[0]) >= OUTLET_MIN:
            break
        more = _centres(lay, "outlet", extra)
        if not _sep_ok(lay, ins, more):
            break
        best = more
    return {"intake": ins, "outlet": best}


def band_centres(lay) -> dict:
    """{"intake"/"outlet": [(face, [(u, z), ...]), ...]}: every hole's centre; holes within WEB of an opening or a
    label on their face (the light window's neighbours) are dropped."""
    return {k: [(f, list(hs)) for f, hs in v] for k, v in _band_centres(lay).items()}


def bands(lay) -> dict:
    """{"intake"/"outlet": [(face, (u0, u1, z0, z1)), ...]}: each piece's extent, the holes' edges."""
    r = _hole()[0] / 2
    return {k: [(f, (min(u for u, _ in hs) - r, max(u for u, _ in hs) + r,
                     min(z for _, z in hs) - r, max(z for _, z in hs) + r)) for f, hs in v]
            for k, v in _band_centres(lay).items()}


def open_area_b1(lay, kind: str) -> float:
    """The open area (mm2) of a band's holes."""
    return SS.field_area(_count(_band_centres(lay)[kind]), _hole()[0])
