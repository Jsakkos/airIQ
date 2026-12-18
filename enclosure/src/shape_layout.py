"""Layouts for the airQ mini shape study (models A and B): where the main board, the sense tongue and the
SEN66 sit in each model, posed as the CAD generators will insert their reference STEP models.

Pure Python (no SolidCraft), so the fast tests and CI rerun it:

    uv run --with pyyaml python enclosure/src/shape_layout.py

World frame (both models, as `shape_study`): x right as the user sees it, y from the front face (y 0) to
the rear, z up from the shelf (z 0); the case is x 0..W, y 0..D, z 0..H. Each pose is a rotation (rows)
and a translation: world = rot . p + at, p in the reference's own frame (`ref_pcb`: the STEP frame of
interface.yaml `mechanical.<board>.step`; `ref_sen66`: x along the 55.2 length from the inlet end, y
across the 25.6 width, z from the port face to the connector face). `airq_check._rows(rot, at)` turns
one into the insert matrix.

- A (spec "Model A"): today's mini inside a vertical-faced block. The board lies flat on top, against the
  right wall; the SEN66 stands under it, ports to the rear (`airq_mini_check.placements`' pose); the
  tongue stands on edge in the passage left of the SEN66 (`airq_mini`). Owner 2026-12-17 (the slim
  option): W follows J2's plug room (its plug ends at the left wall), so A is about 68.5 wide; the SEN66
  stands clear of the base rim on the right and of the rear snap pad (port gap 4.45); the antenna strip
  is about 1.8 from the SEN66, accepted.
- B (spec "Model B"): the board stands on its plane (y-z), front edge forward; the SEN66 stands on the
  board's bare side, long axis vertical, inlet end up. Four candidates: antenna end up or down, the
  SEN66's ports to the rear or to its side wall. `layout_b` picks by the brief's rule (`hard_ok`, then the
  greatest `antenna_to_sen66`, then the least W x D x H, then the name). Owner 2026-12-17: the wider B for
  the antenna margin (ports to the side need the SEN66's plug and its bend between module and board).
  Mirror-pose resolution: a rigid board cannot have both "antenna end up" and "components toward +x"
  with its front edge forward (that pose is a mirror image, det -1). With the antenna end up the
  components face -x, so the SEN66, on the bare side, sits at +x and its "side wall" is the right wall;
  with the antenna end down the components face +x as the brief says.

Cables (`hard_ok`): each route plus CABLE_MARGIN must fit the cable chosen for it (the shortest on hand
that does), and the excess of both cables, in GH-equivalent length (by section), must fit the slack bay.
`Layout.r_plan` is the plan radius the layout allows (multiples of 0.5, at most the form's 6.0): the
generators use it in place of `form_params`' default.

The case's own features come from `shape_study` (Task 1), built for each layout's W x D x H and read
back from the emitted commands: the hand snap's tabs (shell) and pads (base) on two opposite walls, the
base's rim inside the skirt (`rim_h` high), the floor's top (z = wall). Parts keep `clr_remove` from the
shell (it lifts off over them) and `clr_align` from the base and from each other; plug rooms, the
cable bay and the USB plug are keep-outs (no overlap). Board numbers come from `board_sources`
(interface.yaml, R27), the SEN66's from `ref_sen66`, today's mini from `airq_mini`.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import lru_cache

import board_sources as B
import clearances as CL
import ref_sen66
import shape_study as SS
from sclib import Script

MAIN, TONGUE = B.MAIN, B.TONGUE
WALL, CLR_ALIGN, CLR_REMOVE = CL.WALL, CL.CLR_ALIGN, CL.CLR_REMOVE

PIPE = 1.0          # brief: the light pipe's length in front of the LED faces (plus lg_gap to the face's inner side)
PORT_GAP = 4.0      # brief: the SEN66's port face to the wall it looks at (the outlet field straight behind it)
PLUG_BEND = 10.0    # brief: route allowance per plug, for its bend
CABLE_MARGIN = 5.0  # coordinator 2026-12-17: a route plus this must fit its cable
R_PLAN_STEP, R_PLAN_MAX = 0.5, 6.0   # coordinator 2026-12-17: Layout.r_plan in 0.5 steps, at most the form's 6.0
PACKING = 0.5       # brief: a slack loop fills half of its bay
CABLES = {"gh": (100.0,), "qwiic": (50.0, 100.0)}   # owner: the cables on hand (mm)
OPEN_MIN = 10.0     # spec "Air": every opening's lower edge at least this far above the shelf
SEP_MIN = 20.0      # spec "Air": intake and outlet on different faces, at least this far apart
LSW_D = 2.0         # brief: the VEML7700's round window in the front
B_MAX_W, B_MAX_D, B_MAX_ASPECT = 46.0, 43.0, 2.0     # the B footprint test (owner 2026-12-17: wider B for antenna margin)

Box = tuple[float, float, float, float, float, float]
Vec = tuple[float, float, float]
Rot = tuple[tuple[int, int, int], ...]


# --- sources (read, not retyped) ----------------------------------------------------------------

@lru_cache(maxsize=1)
def _sen() -> dict:
    s = ref_sen66.build()
    keys = ("L", "W", "H", "outlet_x", "outlet_y", "outlet_d", "inlet_sq_x0", "inlet_sq_x1", "inlet_sq_y0",
            "inlet_sq_y1", "inlet_rd_x", "inlet_rd_y", "inlet_rd_d")
    return {k: s.v(k) for k in keys}


SEN = _sen()


@lru_cache(maxsize=1)
def _mini() -> dict:
    """Today's mini (`airq_mini`): its passage, the SEN66 plug's place, the tongue's offsets, the cables and the
    plug room."""
    import airq_mini
    v = airq_mini.build().v
    return {"passage": v("passage"),                       # the intake passage's width (Task 4a study 6.9)
            "sen_plug_x0": v("sen_plug_x0"), "sen_plug_x1": v("sen_plug_x1"),   # on the connector face, from the inlet end
            "sen_plug_h": v("sen_plug_h"),                 # its envelope across the module's width, centred
            "tongue_back": v("sen_x0 - tongue_x0"),        # the tongue's back face, left of the module's inlet end
            "tongue_dz": v("tongue_z0 - floor_t"),         # the tongue's bottom over the floor
            "gh_d": v("cable_gh_d"), "qw_d": v("cable_qw_d"),
            "plug_out": v("plug_out")}                     # a side-entry plug and its bend out of the mating face


@lru_cache(maxsize=1)
def _mini_rots() -> dict:
    """The rotations of `airq_mini_check.placements` (reference stem -> rows)."""
    import airq_mini_check as MC
    return {p["path"].stem: tuple(tuple(row[:3]) for row in p["matrix"]) for p in MC.placements()}


@lru_cache(maxsize=1)
def _form() -> dict:
    s = Script("shape-layout form")
    SS.form_params(s)
    return {k: s.v(k) for k in ("lg_gap", "r_plan", "wall", "clr_align", "clr_remove")}


def _plug_out() -> float:
    return _mini()["plug_out"]


def _gh_d() -> float:
    return _mini()["gh_d"]


def _qw_d() -> float:
    return _mini()["qw_d"]


def board_front_y() -> float:
    """y of the main board's front edge (the LED faces): the wall, the light pipe and lg_gap behind the face."""
    return WALL + PIPE + _form()["lg_gap"]


# --- the case's features (shape_study, read back from its commands) -----------------------------

@lru_cache(maxsize=None)
def case_features(W: float, D: float, H: float, sides: tuple[str, ...]) -> dict:
    """The W x D x H case of `shape_study`: `shell` {side: box of the snap tab, its ledge and ridge},
    `base` {side: box of the snap pad}, `pocket` (x0, y0, x1, y1) the base rim's inner plan, `rim_top`,
    `floor` (the floor's top) and `usb` (the plug overmold's w, h)."""
    s = Script("shape-layout case")
    SS.form_params(s)
    SS.shell_and_base(s, W, D, H)
    SS.hand_snap(s, tuple(sides))
    SS.usb_opening(s, "case_w / 2", "case_h / 2")
    v = s.v
    boxes, lines, last = {}, {}, None
    for c in s.commands:
        p = c["params"]
        if c["command"] == "solid.box":
            x, y, z = (v(e) for e in p["corner"])
            boxes[p["name"]] = (x, y, z, x + v(p["length"]), y + v(p["width"]), z + v(p["height"]))
        elif c["command"] == "sketch.create":
            last = p["name"]
        elif c["command"] == "sketch.line" and last:
            lines[last] = [(v(a), v(b)) for a, b in p["points"]]
    shell, base = {}, {}
    for side in sides:
        tab, ledge = boxes[f"Snap tab {side}"], boxes[f"Snap ledge {side}"]
        pts = lines[f"Snap ridge {side} outline"]
        k = 0 if side in ("left", "right") else 1           # the ridge's sketch u is x (left, right) or y
        u = [q[0] for q in pts]
        ridge = list(tab)
        ridge[k], ridge[k + 3] = min(u), max(u)
        ridge[2], ridge[5] = min(q[1] for q in pts), max(q[1] for q in pts)
        shell[side] = _union(tab, ledge, tuple(ridge))
        base[side] = boxes[f"Snap pad {side}"]
    pk, core = boxes["Base pocket block"], boxes["Base core block"]
    return {"shell": shell, "base": base, "pocket": (pk[0], pk[1], pk[3], pk[4]), "rim_top": core[5],
            "floor": pk[2], "usb": (v("usb_w"), v("usb_h")), "r_plan": v("r_plan")}


@lru_cache(maxsize=1)
def snap_reach() -> dict:
    """How far the case's features reach in from a wall's outer face (any size): `shell` (the snap tab and
    ridge), `pad` (the base's snap pad), `rim` (the base rim's inner face); and their tops."""
    f = case_features(60.0, 40.0, 40.0, ("left", "right"))
    sh, pd = f["shell"]["left"], f["base"]["left"]
    return {"shell": sh[3], "shell_z": (sh[2], sh[5]), "pad": pd[3], "pad_top": pd[5], "rim": f["pocket"][0],
            "rim_top": f["rim_top"], "floor": f["floor"]}


# --- boxes ----------------------------------------------------------------------------------------

def _union(*bs: Box) -> Box:
    return (min(b[0] for b in bs), min(b[1] for b in bs), min(b[2] for b in bs),
            max(b[3] for b in bs), max(b[4] for b in bs), max(b[5] for b in bs))


def apply(rot: Rot, at: Vec, p) -> Vec:
    """A point of a reference's frame in the world."""
    return tuple(sum(rot[i][j] * p[j] for j in range(3)) + at[i] for i in range(3))


def place(rot: Rot, at: Vec, box: Box) -> Box:
    """An axis-aligned box of a reference's frame in the world (exact for the 90 degree poses here)."""
    pts = [apply(rot, at, (x, y, z)) for x in (box[0], box[3]) for y in (box[1], box[4]) for z in (box[2], box[5])]
    return (min(p[0] for p in pts), min(p[1] for p in pts), min(p[2] for p in pts),
            max(p[0] for p in pts), max(p[1] for p in pts), max(p[2] for p in pts))


def box_gap(a: Box, b: Box) -> float:
    """Euclidean distance between two boxes (0 where they touch or overlap)."""
    return math.sqrt(sum(max(0.0, a[i] - b[i + 3], b[i] - a[i + 3]) ** 2 for i in range(3)))


def overlaps(a: Box, b: Box, eps: float = 1e-9) -> bool:
    return all(a[i] < b[i + 3] - eps and b[i] < a[i + 3] - eps for i in range(3))


def _vol(b: Box) -> float:
    return max(0.0, b[3] - b[0]) * max(0.0, b[4] - b[1]) * max(0.0, b[5] - b[2])


def _manhattan(path) -> float:
    return sum(sum(abs(b[i] - a[i]) for i in range(3)) for a, b in zip(path, path[1:]))


# --- the references' boxes in their own frames ----------------------------------------------------

def _conn_local(key: str) -> dict:
    """A side-entry connector on the main board's -X edge (STEP frame): body, plug room, plug end."""
    c = MAIN[key]
    if c["edge"] != "-X":
        raise ValueError(f"{key}: expected on the -X edge, got {c['edge']}")
    (x0, y0), (x1, y1) = c["body"]
    t, h, face = MAIN["thickness"], B.connector_h(key), c["mating_face_x"]
    out = face - _plug_out()
    return {"body": (x0, -y1, t, x1, -y0, t + h), "plug": (out, -y1, t, face, -y0, t + h),
            "end": (out, -(y0 + y1) / 2, t + h / 2), "face": face}


def board_local() -> dict:
    """The main board's boxes in its STEP frame (x = X, y = -Y, z = Z + 1.6; the front edge at y -30)."""
    L, Dp = MAIN["outline"]
    t, hp = MAIN["thickness"], MAIN["max_part_height"]
    (ax0, ay0), (ax1, _) = MAIN["antenna"]["module_body"]
    return {"board": (0.0, -Dp, 0.0, L, 0.0, t),
            "board_parts": (0.0, -Dp, t, L, 0.0, t + hp),                    # every part under the tallest (J2)
            "antenna": (ax0, 0.0, t, ax1, -ay0, t + B.module_h())}           # the strip past the rear edge


def bay_local(bare_ext: float = 0.0) -> Box:
    """The cable bay past the board's X = 0 end (STEP frame): J2's and J4's plugs (plug room, then a GH-cable
    bend) across their y span, from `bare_ext` under the bare face to the tallest part's top."""
    j2, j4 = _conn_local("j_sen66"), _conn_local("j_qwiic_aux")
    x0 = min(j2["face"], j4["face"]) - _plug_out() - _gh_d()
    return (x0, min(j2["plug"][1], j4["plug"][1]), -bare_ext, 0.0, max(j2["plug"][4], j4["plug"][4]),
            MAIN["thickness"] + MAIN["max_part_height"])


def usb_local(w: float, h: float) -> Box:
    """The USB-C plug's overmold, w x h, on J1's axis from the board's rear edge out past the case."""
    u = MAIN["usb_c"]
    zc = MAIN["thickness"] + u["shell"][1] / 2
    return (u["center_x"] - w / 2, -u["mouth_y"], zc - h / 2, u["center_x"] + w / 2, 30.0, zc + h / 2)


def sen_local() -> dict:
    """The SEN66 (ref_sen66 frame): body, plug room on the connector face, plug end, port centres."""
    S, m = SEN, _mini()
    yc = S["W"] / 2
    plug = (m["sen_plug_x0"], yc - m["sen_plug_h"] / 2, S["H"], m["sen_plug_x1"], yc + m["sen_plug_h"] / 2, S["H"] + _plug_out())
    return {"body": (0.0, 0.0, 0.0, S["L"], S["W"], S["H"]), "plug": plug,
            "end": ((plug[0] + plug[3]) / 2, yc, plug[5]),
            "inlets": (((S["inlet_sq_x0"] + S["inlet_sq_x1"]) / 2, (S["inlet_sq_y0"] + S["inlet_sq_y1"]) / 2, 0.0),
                       (S["inlet_rd_x"], S["inlet_rd_y"], 0.0)),
            "outlet": (S["outlet_x"], S["outlet_y"], 0.0)}


def tongue_local() -> dict:
    """The tongue (STEP frame: x = X, y = -Y, front edge at y 0): body, its Qwiic plug room and plug end (the
    plug enters from the rear edge), the VEML7700's window centre."""
    w, d = TONGUE["outline"]
    t, hp = TONGUE["thickness"], TONGUE["max_part_height"]
    q = TONGUE["qwiic"]
    if q["cable_entry"] != "+Y":
        raise ValueError("tongue Qwiic: expected cable entry +Y")
    (qx0, _), (qx1, _) = q["body"]
    qh, my = B.connector_h("qwiic", board="tongue"), q["mating_face_y"]
    vx, vy, vz = TONGUE["veml7700"]["window_center"]
    return {"body": (0.0, -d, 0.0, w, 0.0, t + hp),
            "plug": (qx0, -my - _plug_out(), t, qx1, -my, t + qh),
            "end": (q["center_x"], -my - _plug_out(), t + qh / 2),
            "veml": (vx, -vy, t + vz)}


# --- the layout -----------------------------------------------------------------------------------

@dataclass(frozen=True)
class Layout:
    """One model's inside. Poses map each reference's own frame to the world (rows of a rotation, det +1, and a
    translation). `routes`: cable length needed (mm) per cable ("gh", "qwiic"; Manhattan along the planned
    path plus PLUG_BEND per plug), and the cable on hand that covers it ("gh_cable", "qwiic_cable"; inf: none).
    `slack_bay`: the box (x0, y0, z0, x1, y1, z1) for the cables' spare loops. `openings`: (kind, face,
    box on the outer surface). `paths`: the planned routes' points. `r_plan`: the plan radius the layout
    allows (`plan_radius_max` rounded down to R_PLAN_STEP, at most R_PLAN_MAX)."""
    name: str
    W: float
    D: float
    H: float
    board_rot: Rot
    board_at: Vec
    sen_rot: Rot
    sen_at: Vec
    tongue_rot: Rot
    tongue_at: Vec
    intake_face: str
    outlet_face: str
    antenna_to_sen66: float
    routes: dict
    slack_bay: Box
    snap_sides: tuple = ()
    openings: tuple = ()
    paths: tuple = ()
    r_plan: float = 0.0


def part_boxes(lay: Layout) -> dict:
    """The rigid parts in the world: the board, its parts' envelope and antenna strip, the SEN66, the tongue."""
    out = {k: place(lay.board_rot, lay.board_at, b) for k, b in board_local().items()}
    out["sen66"] = place(lay.sen_rot, lay.sen_at, sen_local()["body"])
    out["tongue"] = place(lay.tongue_rot, lay.tongue_at, tongue_local()["body"])
    return out


def keepouts(lay: Layout) -> dict:
    """The plug rooms (J2, J4, the SEN66's, the tongue's), the cable bay and the USB plug, in the world; and
    `snap_<side>`, the strip of each snap wall the hand snap takes (from the wall's outer face to the tab, ridge
    and pad, over the pad's width and from the pad's foot to the ledge's top): no hole field there."""
    br, ba = lay.board_rot, lay.board_at
    f = case_features(lay.W, lay.D, lay.H, lay.snap_sides)
    out = {"plug_j2": place(br, ba, _conn_local("j_sen66")["plug"]),
           "plug_j4": place(br, ba, _conn_local("j_qwiic_aux")["plug"]),
           "plug_sen66": place(lay.sen_rot, lay.sen_at, sen_local()["plug"]),
           "plug_tongue": place(lay.tongue_rot, lay.tongue_at, tongue_local()["plug"]),
           "bay": lay.slack_bay,
           "usb_plug": place(br, ba, usb_local(*f["usb"]))}
    out.update(snap_strips(lay))
    return out


def snap_strips(lay: Layout) -> dict:
    """`snap_<side>`: the hand snap's strip on each snap wall (see `keepouts`)."""
    f = case_features(lay.W, lay.D, lay.H, lay.snap_sides)
    out = {}
    for side in lay.snap_sides:
        b = list(_union(f["shell"][side], f["base"][side]))
        k, outer = {"left": (0, 0.0), "right": (0, lay.W), "front": (1, 0.0), "rear": (1, lay.D)}[side]
        if outer == 0.0:
            b[k] = 0.0
        else:
            b[k + 3] = outer
        out[f"snap_{side}"] = tuple(b)
    return out


def _routes(gh: float, qw: float) -> dict:
    """The routes, and for each the shortest cable on hand that takes it with CABLE_MARGIN to spare (inf: none)."""
    def cable(k, need):
        return min((c for c in CABLES[k] if c >= need + CABLE_MARGIN - 1e-9), default=math.inf)
    return {"gh": gh, "qwiic": qw, "gh_cable": cable("gh", gh), "qwiic_cable": cable("qwiic", qw)}


def _opening(kind: str, face: str, W: float, D: float, u0: float, u1: float, z0: float, z1: float) -> tuple:
    """An opening on a face: u along x (front, rear) or y (left, right)."""
    plane = {"front": 0.0, "rear": D, "left": 0.0, "right": W}[face]
    if face in ("front", "rear"):
        return kind, face, (u0, plane, z0, u1, plane, z1)
    return kind, face, (plane, u0, z0, plane, u1, z1)


def layout_a() -> Layout:
    """Model A: today's mini arrangement in a vertical-faced block (the brief), widened for J2's and J4's plug
    room and with the SEN66 clear of the base rim and the rear snap pad (owner 2026-12-17)."""
    L, Dp = MAIN["outline"]
    t, hp = MAIN["thickness"], MAIN["max_part_height"]
    over = -MAIN["antenna"]["module_body"][0][1]
    S, m, R = SEN, _mini(), snap_reach()
    w, cA, cR, gh = WALL, CLR_ALIGN, CLR_REMOVE, _gh_d()
    # the board against the right wall, J2's and J4's plug rooms ending at the left wall's inner face
    bx0 = w + _plug_out() - min(_conn_local(k)["face"] for k in ("j_sen66", "j_qwiic_aux"))
    W = bx0 + L + cR + w
    if W - 2 * w < S["L"] + m["passage"] + 2 * cR:
        raise ValueError("A: the SEN66 and today's passage do not fit beside the plug rooms")
    yf = board_front_y()
    D = Dp + over + (yf - w) + cR + 2 * w                 # board 36 + 1.3 + clr_remove + 2 wall (brief)
    floor = R["floor"]
    bz0 = floor + S["W"] + cR                              # the SEN66 standing on the floor, clr_remove under the board
    H = bz0 + t + hp + cR + w
    rots = _mini_rots()
    board_rot, board_at = rots["airq-main"], (bx0, yf + Dp, bz0)
    # the SEN66 clr_align inside the base rim on the right (the rest of the width widens the passage), its port
    # face clr_align in front of the rear snap pad (the outlet field straight behind it); ports rear, inlet end left
    sx0 = W - R["rim"] - cA - S["L"]
    sen_rot, sen_at = rots["sen66"], (sx0, D - R["pad"] - cA, floor)
    ty0 = R["rim"] + cA + gh + cA                          # the GH cable rises in front of it, inside the base rim
    tongue_rot, tongue_at = rots["airq-tongue"], (sx0 - m["tongue_back"], ty0, floor + m["tongue_dz"])
    lay = Layout("a", W, D, H, board_rot, board_at, sen_rot, sen_at, tongue_rot, tongue_at, "front", "rear",
                 0.0, {}, (0.0,) * 6, snap_sides=("front", "rear"))
    parts, f = part_boxes(lay), case_features(W, D, H, ("front", "rear"))
    sen = parts["sen66"]
    # the slack bay: along the floor in front of the SEN66, under the intake field, behind the rim and the pads
    y0 = max([f["pocket"][1] + cA] + [b[4] + cA for b in f["base"].values()
                                       if b[1] < D / 2 and b[0] < sen[3] and sen[0] < b[3]])
    bay = (max(sen[0], f["pocket"][0]), y0, floor, min(sen[3], f["pocket"][2]), sen[1] - cA, OPEN_MIN)
    # GH: from the plug across the module's front at the plug's height, up the passage in front of the tongue, to J2
    ps = apply(sen_rot, sen_at, sen_local()["end"])
    pj = apply(board_rot, board_at, _conn_local("j_sen66")["end"])
    x_up, y_up = f["pocket"][0] + cA + gh / 2, ty0 - cA - gh / 2
    gh_path = (ps, (x_up, ps[1], ps[2]), (x_up, y_up, ps[2]), (x_up, y_up, pj[2]), (pj[0], y_up, pj[2]), pj)
    # Qwiic: from the tongue's plug straight up beside the board's left edge, to J4
    pt = apply(tongue_rot, tongue_at, tongue_local()["end"])
    p4 = apply(board_rot, board_at, _conn_local("j_qwiic_aux")["end"])
    qw_path = (pt, (pt[0], pt[1], p4[2]), (p4[0], pt[1], p4[2]), p4)
    return _finish(lay, bay, gh_path, qw_path, intake=("front", "x", f["r_plan"], W - f["r_plan"], OPEN_MIN, bz0 - 3.0),
                   outlet_face="rear")


def _finish(lay: Layout, bay: Box, gh_path, qw_path, intake: tuple, outlet_face: str) -> Layout:
    """Fill in the derived fields: antenna distance, routes, openings (intake field given as (face, axis, u0, u1,
    z0, z1); the outlet field straight off the SEN66's outlet on `outlet_face`; the light-sensor window and the
    USB-C opening)."""
    W, D, H = lay.W, lay.D, lay.H
    parts, f = part_boxes(lay), case_features(W, D, H, lay.snap_sides)
    sl = sen_local()
    oc = apply(lay.sen_rot, lay.sen_at, sl["outlet"])
    r = SEN["outlet_d"] / 2
    ou = (oc[0] - r, oc[0] + r) if outlet_face in ("front", "rear") else (oc[1] - r, oc[1] + r)
    vm = apply(lay.tongue_rot, lay.tongue_at, tongue_local()["veml"])
    # the USB-C opening: the overmold's section on J1's axis (turned with the board), clr_remove all round
    ub = place(lay.board_rot, lay.board_at, usb_local(*(s + 2 * CLR_REMOVE for s in f["usb"])))
    face, _, u0, u1, z0, z1 = intake
    outlet = _opening("outlet", outlet_face, W, D, ou[0], ou[1], max(OPEN_MIN, oc[2] - r), oc[2] + r)
    # the intake field starts as low as the 20 mm rule allows (from z0 up), when it lies above the outlet field
    ob = outlet[2]
    if z0 >= ob[5]:
        ib = _opening("intake", face, W, D, u0, u1, z0, z1)[2]
        h = box_gap(ib[:2] + (0.0,) + ib[3:5] + (0.0,), ob[:2] + (0.0,) + ob[3:5] + (0.0,))
        z0 = max(z0, ob[5] + math.sqrt(max(0.0, SEP_MIN ** 2 - h ** 2)))
    openings = (_opening("intake", face, W, D, u0, u1, z0, z1),
                outlet,
                _opening("light", "front", W, D, vm[0] - LSW_D / 2, vm[0] + LSW_D / 2, vm[2] - LSW_D / 2, vm[2] + LSW_D / 2),
                _opening("usb", "rear", W, D, ub[0], ub[3], ub[2], ub[5]))
    routes = _routes(_manhattan(gh_path) + 2 * PLUG_BEND, _manhattan(qw_path) + 2 * PLUG_BEND)
    out = Layout(lay.name, W, D, H, lay.board_rot, lay.board_at, lay.sen_rot, lay.sen_at, lay.tongue_rot,
                 lay.tongue_at, face, outlet_face, box_gap(parts["antenna"], parts["sen66"]), routes, bay,
                 lay.snap_sides, openings, (("gh", gh_path), ("qwiic", qw_path)))
    r = math.floor(min(plan_radius_max(out), R_PLAN_MAX) / R_PLAN_STEP + 1e-9) * R_PLAN_STEP
    return replace(out, r_plan=r)


def _b(up: bool, ports: str) -> Layout:
    """One B candidate. u runs from the SEN66's side wall (its outer face, u 0) toward the board's components:
    x = u with the antenna end down (components +x), x = W - u with it up (components -x)."""
    L, Dp = MAIN["outline"]
    t, hp = MAIN["thickness"], MAIN["max_part_height"]
    over = -MAIN["antenna"]["module_body"][0][1]
    S, R = SEN, snap_reach()
    w, cA, cR, gh, plug = WALL, CLR_ALIGN, CLR_REMOVE, _gh_d(), _plug_out()
    side_clear = R["shell"] + cR            # the first u clear of the snap tabs (both side walls)
    z_low = max(R["rim_top"], R["pad_top"]) + cA     # parts stand over the base rim and the snap pads
    if ports == "rear":                      # SEN66 25.6 across, clr_align from the board's bare face
        sen_u0 = side_clear
        sen_u1 = sen_u0 + S["W"]
        bare = sen_u1 + cA
        bare_ext = 0.0
    elif ports == "side":                    # SEN66 21.3 across, its plug and the cable's bend toward the board
        sen_u0 = w + PORT_GAP
        if sen_u0 < side_clear:
            raise ValueError("port gap inside the snap tab")
        sen_u1 = sen_u0 + S["H"]
        bare = sen_u1 + plug + gh
        bare_ext = plug + gh - cA
    else:
        raise ValueError(f"ports {ports!r}")
    parts_u = bare + t + hp
    W = parts_u + side_clear
    yf = board_front_y()
    D = yf + Dp + over + cR + w
    bay_len = -bay_local()[0]               # the bay's reach past the board's X = 0 edge
    zb = z_low + bay_len if up else z_low   # the board's lowest edge: X = 0 (antenna up) or X = 60 (down)
    H = zb + L + (0.0 if up else bay_len) + cR + w

    def X(u: float) -> float:
        return W - u if up else u

    # board: X vertical, front edge forward (STEP y -> +y); components (STEP z) toward +x (down) or -x (up)
    if up:
        board_rot, board_at = ((0, 0, -1), (0, 1, 0), (1, 0, 0)), (X(bare), yf + Dp, zb)
    else:
        board_rot, board_at = ((0, 0, 1), (0, 1, 0), (-1, 0, 0)), (X(bare), yf + Dp, zb + L)
    sen_top = z_low + S["L"]                 # inlet end up: module x -> -z
    if ports == "rear":                      # ports +y, module y -> +x, z -> -y
        sen_rot = ((0, 1, 0), (0, 0, -1), (-1, 0, 0))
        sen_at = (min(X(sen_u0), X(sen_u1)), D - w - PORT_GAP, sen_top)
    elif up:                                 # ports +x (the right wall): module z -> -x, y -> -y
        sen_rot = ((0, 0, -1), (0, -1, 0), (-1, 0, 0))
        sen_at = (X(sen_u0), w + PORT_GAP + S["W"], sen_top)
    else:                                    # ports -x (the left wall): module z -> +x, y -> +y
        sen_rot = ((0, 0, 1), (0, 1, 0), (-1, 0, 0))
        sen_at = (X(sen_u0), w + PORT_GAP, sen_top)
    # (ports to the side: the module stands PORT_GAP behind the front wall too, an intake plenum in front of it)
    # tongue: flat over the SEN66 on its side, front edge (VEML7700) forward, its X (to the Qwiic) toward the board
    # over the module's inlet end by clr_remove + clr_align (as airq_mini's tongue beside it), its front edge on the
    # plan fillet's tangent (y = r_plan), so its front corner stays out of the rounded corner
    tz0, ty0, tu0 = sen_top + cR + cA, _form()["r_plan"], w + cR
    if up:                                   # STEP x -> -x, y -> -y, z -> +z: parts up
        tongue_rot, tongue_at = ((-1, 0, 0), (0, -1, 0), (0, 0, 1)), (X(tu0), ty0, tz0)
    else:                                    # STEP x -> +x, y -> -y, z -> -z: parts down
        tongue_rot = ((1, 0, 0), (0, -1, 0), (0, 0, -1))
        tongue_at = (X(tu0), ty0, tz0 + TONGUE["thickness"] + TONGUE["max_part_height"])
    side = "right" if up else "left"
    name = f"b-{'up' if up else 'down'}-{ports}"
    lay = Layout(name, W, D, H, board_rot, board_at, sen_rot, sen_at, tongue_rot, tongue_at, "", "", 0.0, {},
                 (0.0,) * 6, snap_sides=("left", "right"))
    bay = place(board_rot, board_at, bay_local(bare_ext))
    parts, f = part_boxes(lay), case_features(W, D, H, ("left", "right"))
    tg = parts["tongue"]
    # routes: down (or up) the corridor beside the board's bare face (in front of the SEN66 with the ports to the
    # rear, the plug gap with them to the side), past the board's X = 0 edge into the bay, to the plug
    cx = X(bare - cA - gh / 2)
    ps = apply(sen_rot, sen_at, sen_local()["end"])
    pj = apply(board_rot, board_at, _conn_local("j_sen66")["end"])
    gh_path = (ps, (cx, ps[1], ps[2]), (cx, ps[1], pj[2]), (pj[0], ps[1], pj[2]), pj)
    pt = apply(tongue_rot, tongue_at, tongue_local()["end"])
    p4 = apply(board_rot, board_at, _conn_local("j_qwiic_aux")["end"])
    if up:                                   # J4 low: down the same corridor
        cy = ps[1] if ports == "rear" else pt[1]
        qw_path = (pt, (cx, pt[1], pt[2]), (cx, cy, pt[2]), (cx, cy, p4[2]), (p4[0], cy, p4[2]), p4)
    else:                                    # J4 just over the board's top edge
        qw_path = (pt, (pt[0], pt[1], p4[2]), (p4[0], pt[1], p4[2]), p4)
    r = f["r_plan"]
    z_in = (sen_top - S["L"] / 2, tg[5])     # the intake: the module's upper half and the tongue
    if ports == "rear":
        intake = (side, "y", r, D / 2, *z_in)            # the side wall's upper front
        out_face = "rear"
    else:
        intake = ("front", "x", *sorted((X(r), X(W / 2))), *z_in)   # the front's SEN66 half
        out_face = side
    return _finish(lay, bay, gh_path, qw_path, intake, out_face)


def candidates_b() -> list[Layout]:
    """B's four candidates: {antenna end up, down} x {SEN66 ports to the rear, to its side wall}."""
    return [_b(up, ports) for up in (True, False) for ports in ("rear", "side")]


def layout_b() -> Layout:
    """The brief's rule: of the candidates meeting every hard constraint, the greatest antenna distance; ties by
    the least W x D x H, then by the name."""
    ok = [c for c in candidates_b() if hard_ok(c)]
    if not ok:
        raise ValueError("no B candidate meets the hard constraints:\n" + report())
    return min(ok, key=rule_key)


def rule_key(c: Layout) -> tuple:
    """layout_b's order (smallest first): the greatest antenna distance, the least volume, the name."""
    return (-round(c.antenna_to_sen66, 9), round(c.W * c.D * c.H, 6), c.name)


# --- measures and the hard constraints --------------------------------------------------------------

def _sen_pts(lay: Layout, key: str):
    pts = sen_local()[key]
    return [apply(lay.sen_rot, lay.sen_at, p) for p in (pts if key == "inlets" else (pts,))]


def inlet_z(lay: Layout) -> float:
    """The SEN66's inlets' height: the mean of the two inlet centres."""
    pts = _sen_pts(lay, "inlets")
    return sum(p[2] for p in pts) / len(pts)


def outlet_z(lay: Layout) -> float:
    """The SEN66's outlet centre's height."""
    return _sen_pts(lay, "outlet")[0][2]


def lowest_opening_z(lay: Layout) -> float:
    return min(o[2][2] for o in lay.openings)


def opening(lay: Layout, kind: str) -> Box:
    return next(o[2] for o in lay.openings if o[0] == kind)


def slack_capacity(lay: Layout) -> float:
    """mm of GH cable (its diameter) the slack bay holds as a loop: volume / cable section x PACKING."""
    return _vol(lay.slack_bay) / (math.pi * (_gh_d() / 2) ** 2) * PACKING


def slack_needed(lay: Layout) -> float:
    """Both cables' excess (chosen cable - route), as GH-equivalent length: the Qwiic's scaled by its section."""
    rt = lay.routes
    return (rt["gh_cable"] - rt["gh"]) + (rt["qwiic_cable"] - rt["qwiic"]) * (_qw_d() / _gh_d()) ** 2


def footprint_ok(lay: Layout) -> bool:
    """The B footprint test's limits (not one of the brief's hard constraints)."""
    return lay.W <= B_MAX_W and lay.D <= B_MAX_D and lay.H / min(lay.W, lay.D) <= B_MAX_ASPECT


def plan_radius_max(lay: Layout) -> float:
    """The largest plan radius (r_plan, on the shell's vertical edges) that keeps every part and keep-out
    clr_remove inside the shell's rounded inner corners (inner radius r_plan - wall), and the USB-C opening
    and the light-sensor window on the flat of their faces (between the plan fillets)."""
    boxes = list(part_boxes(lay).values()) + [b for k, b in _checked_keepouts(lay).items() if k != "usb_plug"]
    flat = []
    for kind, face, b in lay.openings:
        if kind in ("usb", "light"):
            k, span = (0, lay.W) if face in ("front", "rear") else (1, lay.D)
            flat.append(min(b[k], span - b[k + 3]))
    best = min([30.0] + flat) - WALL           # inner radius
    for b in boxes:
        for x in (b[0], b[3]):
            for y in (b[1], b[4]):
                a = min(x - WALL, lay.W - WALL - x)     # the corner's distances to the two inner faces
                c = min(y - WALL, lay.D - WALL - y)
                # inner radius ri is fine while ri <= max(a, c) (the corner is past a fillet's tangent), or while
                # (ri - a)^2 + (ri - c)^2 <= (ri - clr)^2, up to that quadratic's larger root
                k = a + c - CLR_REMOVE
                disc = k * k - (a * a + c * c - CLR_REMOVE ** 2)
                best = min(best, max(a, c, k + math.sqrt(disc) if disc >= 0 else -math.inf))
    return round(best + WALL, 6)


RIGID = {"board": "board", "board_parts": "board", "antenna": "board", "sen66": "sen66", "tongue": "tongue"}
OWNER = {"plug_j2": "board", "plug_j4": "board", "plug_sen66": "sen66", "plug_tongue": "tongue", "bay": "board",
         "usb_plug": "board"}


def violations(lay: Layout) -> list[str]:
    """Every hard constraint the layout breaks, with its numbers (empty: hard_ok)."""
    out: list[str] = []
    W, D, H = lay.W, lay.D, lay.H
    f = case_features(W, D, H, lay.snap_sides)
    parts, kos = part_boxes(lay), _checked_keepouts(lay)
    inner = (WALL, WALL, f["floor"], W - WALL, D - WALL, H - WALL)
    px0, py0, px1, py1 = f["pocket"]
    for name, b in list(parts.items()) + list(kos.items()):
        req = CLR_REMOVE if name in RIGID else 0.0
        base_req = CLR_ALIGN if name in RIGID else 0.0
        if name != "usb_plug":
            # inside the shell (a part may rest on the floor), plug rooms included (the brief's "plug room")
            for i, ax in enumerate("xyz"):
                lo_need = inner[i] + (req if i < 2 else 0.0)
                if b[i] < lo_need - 1e-9:
                    out.append(f"{name}: {ax} {b[i]:.2f} < {lo_need:.2f} (wall)")
                if b[i + 3] > inner[i + 3] - req + 1e-9:
                    out.append(f"{name}: {ax} {b[i + 3]:.2f} > {inner[i + 3] - req:.2f} (wall)")
            # under the rim's top: inside the base rim's pocket
            if b[2] < f["rim_top"] - 1e-9:
                for v, lim, sgn, ax in ((b[0], px0, 1, "x"), (b[3], px1, -1, "x"), (b[1], py0, 1, "y"), (b[4], py1, -1, "y")):
                    if sgn * (v - lim) < base_req - 1e-9:
                        out.append(f"{name}: in the base rim ({ax} {v:.2f}, rim face {lim:.2f}, needs {base_req:.2f})")
        for side, sb in f["shell"].items():
            g = box_gap(b, sb)
            if overlaps(b, sb) or g < req - 1e-9:
                out.append(f"{name}: snap tab {side} gap {g:.2f} < {req:.2f}" + (" (overlap)" if overlaps(b, sb) else ""))
        for side, pb in f["base"].items():
            g = box_gap(b, pb)
            if overlaps(b, pb) or g < base_req - 1e-9:
                out.append(f"{name}: snap pad {side} gap {g:.2f} < {base_req:.2f}" + (" (overlap)" if overlaps(b, pb) else ""))
    names = list(parts)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if RIGID[a] != RIGID[b]:
                g = box_gap(parts[a], parts[b])
                if overlaps(parts[a], parts[b]) or g < CLR_ALIGN - 1e-9:
                    out.append(f"{a} - {b}: gap {g:.2f} < {CLR_ALIGN:.2f}")
    for k, kb in kos.items():
        for a, ab in parts.items():
            if RIGID[a] != OWNER[k] and overlaps(kb, ab):
                out.append(f"{k} overlaps {a}")
    kn = list(kos)
    for i, a in enumerate(kn):
        for b in kn[i + 1:]:
            if {a, b} <= {"bay", "plug_j2", "plug_j4"}:
                continue                       # the bay holds J2's and J4's plugs
            if overlaps(kos[a], kos[b]):
                out.append(f"{a} overlaps {b}")
    # air
    lo = lowest_opening_z(lay)
    if lo < OPEN_MIN - 1e-9:
        out.append(f"lowest opening z {lo:.2f} < {OPEN_MIN}")
    if lay.intake_face == lay.outlet_face:
        out.append("intake and outlet on the same face")
    sep = box_gap(opening(lay, "intake"), opening(lay, "outlet"))
    if sep < SEP_MIN - 1e-9:
        out.append(f"intake to outlet {sep:.2f} < {SEP_MIN}")
    if lay.sen_rot[2][0] != 0 and inlet_z(lay) <= outlet_z(lay):
        out.append(f"inlets z {inlet_z(lay):.2f} not above the outlet z {outlet_z(lay):.2f}")
    # cables
    for k in ("gh", "qwiic"):
        if math.isinf(lay.routes[f"{k}_cable"]):
            out.append(f"{k} route {lay.routes[k]:.1f} + {CABLE_MARGIN} > {max(CABLES[k])} (the longest on hand)")
    need = slack_needed(lay)
    if math.isfinite(need) and need > slack_capacity(lay) + 1e-9:
        out.append(f"slack {need:.1f} (GH-equivalent) > bay {slack_capacity(lay):.1f}")
    return out


def _checked_keepouts(lay: Layout) -> dict:
    """The keep-outs parts must clear (the snap strips are the case's own, checked as its features)."""
    return {k: b for k, b in keepouts(lay).items() if not k.startswith("snap_")}


def hard_ok(lay: Layout) -> bool:
    return not violations(lay)


# --- report -----------------------------------------------------------------------------------------

def _row(lay: Layout) -> str:
    rt = lay.routes
    return (f"{lay.name:12s} {lay.W:6.2f} x {lay.D:6.2f} x {lay.H:6.2f}  vol {lay.W * lay.D * lay.H / 1000:6.1f} cm3  "
            f"antenna {lay.antenna_to_sen66:5.2f}  gh {rt['gh']:5.1f}/{rt['gh_cable']:.0f}  qwiic {rt['qwiic']:5.1f}/"
            f"{rt['qwiic_cable']:.0f}  slack {slack_needed(lay):5.1f} (bay {slack_capacity(lay):5.1f})  "
            f"in {lay.intake_face}/out {lay.outlet_face}  lowest {lowest_opening_z(lay):5.2f}  "
            f"r_plan {lay.r_plan:.1f} (max {plan_radius_max(lay):4.2f})  hard_ok {hard_ok(lay)}"
            + (f"  footprint_ok {footprint_ok(lay)}" if lay.name.startswith("b") else ""))


def report() -> str:
    lines = ["name         W x D x H (outer, mm), antenna strip to SEN66 (mm), routes need/cable (mm), slack (GH-equiv mm), "
             "openings, plan radius, constraints"]
    a, cands = layout_a(), candidates_b()
    for lay in [a] + cands:
        lines.append(_row(lay))
        for v in violations(lay):
            lines.append(f"    - {v}")
    ok = [c for c in cands if hard_ok(c)]
    if ok:
        best = min(ok, key=rule_key)
        lines.append(f"layout_b (rule: hard_ok, max antenna, then min volume, then name): {best.name}")
    else:
        lines.append("layout_b: no candidate meets the hard constraints")
    return "\n".join(lines)


if __name__ == "__main__":
    print(report())
