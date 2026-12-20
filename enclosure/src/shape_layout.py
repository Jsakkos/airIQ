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
  stands clear of the base rim on the right and, at the rear, clr_align in front of where a shell-tab snap's
  pad would reach (`snap_reach` "pad", 6.1 in from the outer face; A's own snap is a base tab, whose ridge and
  flex room end 1.9 behind the module's port face) (port gap 4.45); the antenna strip
  is about 1.8 from the SEN66, accepted. The tongue's front edge stands clr_align inside the base rim (the
  VEML7700 2.45 behind the wall's inner face: the rim keeps it there); the GH cable rises up the module's
  front, crosses over the tongue under the board and rises past the board's left edge to J2. The intake is on
  the left wall (controller ruling, Task 5b: the front keeps only its windows, labels, light hole and button), beside
  the tongue's passage and the SEN66's inlet end; the outlet on the rear and the right wall.
- B (spec "Model B"): the board stands on its plane (y-z), front edge forward; the SEN66 stands on the
  board's bare side, long axis vertical, inlet end up. Four candidates: antenna end up or down, the
  SEN66's ports to the rear or to its side wall. `layout_b` picks by the brief's rule (`hard_ok`, then the
  greatest `antenna_to_sen66`, then the least W x D x H, then the name). Owner 2026-12-17: the wider B for
  the antenna margin (ports to the side need the SEN66's plug and its bend between module and board).
  Mirror-pose resolution: a rigid board cannot have both "antenna end up" and "components toward +x"
  with its front edge forward (that pose is a mirror image, det -1). With the antenna end up the
  components face -x, so the SEN66, on the bare side, sits at +x and its "side wall" is the right wall;
  with the antenna end down the components face +x as the brief says. The tongue's front edge stands
  clr_remove behind the front wall (the VEML7700 clr_align + lg_gap behind its inner face), its corner on
  the flat of the wall for the plan radius the rest of the layout allows.

Cables (`hard_ok`): each route plus CABLE_MARGIN must fit the cable chosen for it (the shortest on hand
that does), and the excess of both cables, in GH-equivalent length (by section), must fit the slack bay.
No planned path enters a rigid part (`path_hits`). `Layout.r_plan` is the plan radius the layout allows
(multiples of 0.5, at most R_PLAN_MAX, the form's r_plan): the generators use it in place of
`form_params`' default. The intake and outlet hole fields are carved round the face openings (both light
windows, their labels, the VEML7700's hole, the USB-C opening) and the snap strips, WEB clear (`carve`), and each
piece left is filled with one whole hex block, at least BLOCK_MIN rows by BLOCK_MIN columns, all a field's blocks on
one face on one lattice (`whole_blocks`, Task 5b): a field may be several blocks (`openings_of`); `open_area` counts
their holes.

The case's own features come from `shape_study` (Task 1), built for each layout's W x D x H and read
back from the emitted commands: the hand snap's tabs (shell) and pads (base) on two opposite walls, the
base's rim inside the skirt (`rim_h` high), the floor's top (z = wall). Parts keep `clr_remove` from the
shell (it lifts off over them) and `clr_align` from the base and from each other; plug rooms, the
cable bay and the USB plug are keep-outs (no overlap); the snap strips and the face openings are keep-outs
for the hole fields. Board numbers come from `board_sources`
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
SEN_D_TOL = 0.5     # spec: the SEN66 20.8 to 21.8 deep (its port face the datum): its plug's end moves this far
USB_CHAMFER = 0.5   # shape_study.usb_opening: the chamfer round the USB-C opening's outer edge (on the flat too)
USB_FLAT_MARGIN = 0.1   # Task 4 review: B's USB-C chamfer this far inside the rear's flat end (the full 0.5 fits)
R_PLAN_B = 3.0      # owner 2026-12-17: B's plan radius about 3 to 3.5 (B side ports: the case keeps at least this)
PLUG_BEND = 10.0    # brief: route allowance per plug, for its bend
CABLE_MARGIN = 5.0  # coordinator 2026-12-17: a route plus this must fit its cable
R_PLAN_STEP = 0.5  # coordinator 2026-12-17: Layout.r_plan in 0.5 steps, at most R_PLAN_MAX (the form's r_plan, below)
PACKING = 0.5       # brief: a slack loop fills half of its bay
CABLES = {"gh": (100.0,), "qwiic": (50.0, 100.0)}   # owner: the cables on hand (mm)
OPEN_MIN = 10.0     # spec "Air": every opening's lower edge at least this far above the shelf
SEP_MIN = 20.0      # spec "Air": intake and outlet on different faces, at least this far apart
SEP_EPS = 0.05      # Task 3: margin over SEP_MIN where a field is placed at the rule (the check measures it in floats)
LSW_D = 2.0         # brief: the VEML7700's round window in the front
WEB = 1.2           # opaque face a hole field keeps round a window, a hole, a label or a snap strip (airq_mini: 1.2 under its band)
LAB_GAP = 1.0       # shape study: a label's gap to its window (the models' lab_gap)
LABEL_OVERSHOOT = 0.1   # the built-in font's round glyphs pass the baseline and the cap height by 0.07 (measured)
BLOCK_MIN = 3       # Task 5b: a hole field piece is a whole hex block of at least this many rows and long-row holes
BLOCK_SLACK = 0.002     # Task 5b: a block's box past its holes' extent (the models' 4-decimal parameters keep every hole)
PHASE_STEPS = 350   # Task 5b: the lattice phases `whole_blocks` tries across one pitch (0.01 apart)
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
    return {k: s.v(k) for k in ("lg_gap", "r_plan", "r_top", "wall", "clr_align", "clr_remove", "hole_d", "hole_pitch",
                                "win_len", "win_h", "snap_len")}


@lru_cache(maxsize=1)
def _label_sizes() -> dict:
    """The labels' sizes (`shape_study.label_params`, the models' own)."""
    s = Script("shape-layout labels")
    SS.form_params(s)
    SS.label_params(s)
    return {k: s.v(k) for k in ("label_h", "label_sub_drop", "label_sub_gap", "label_co_w", "label_sub_w", "label_pm_w")}


R_PLAN_MAX = _form()["r_plan"]      # the form's plan radius: Layout.r_plan is at most this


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
def case_features(W: float, D: float, H: float, sides: tuple[str, ...], tab_on: str = "shell", at: float | None = None) -> dict:
    """The W x D x H case of `shape_study` (the snap centred `at` along its walls, None: their middle, as
    `Layout.snap_at`): `shell` {side: box of the snap tab, its ledge and ridge; tab_on
    "base": of the groove in the wall}, `base` {side: box of the snap pad; tab_on "base": of the tab, its ridge
    and the air it flexes into}, `pocket` (x0, y0, x1, y1) the base rim's inner plan, `rim_top`, `floor` (the
    floor's top) and `usb` (the plug overmold's w, h)."""
    s = Script("shape-layout case")
    SS.form_params(s)
    SS.shell_and_base(s, W, D, H)
    SS.hand_snap(s, tuple(sides), tab_on=tab_on, at=at)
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
        if tab_on == "base":
            tab = boxes[f"Snap tab {side}"]
            k = 0 if side in ("left", "right") else 1
            prof = {}
            for part in ("ridge", "groove"):
                pts = lines[f"Snap {part} {side} outline"]
                b = list(tab)
                b[k], b[k + 3] = min(q[0] for q in pts), max(q[0] for q in pts)
                b[2], b[5] = min(q[1] for q in pts), max(q[1] for q in pts)
                prof[part] = tuple(b)
            room = tuple(v(e) for e in SS.snap_flex_room(s, side, at))
            shell[side] = prof["groove"]
            base[side] = _union(tab, prof["ridge"], room)
            continue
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


def windows_local() -> dict:
    """The two light windows (STEP frame), `window_co2` over D1/D2 and `window_pm` over D3/D4: win_len along
    the front edge, centred on the pair, win_h across the board at the LEDs' light centre, on the front edge's
    plane (interface.yaml leds; shape_study win_len, win_h)."""
    leds = MAIN["leds"]
    if leds["faces"] != "+Y":
        raise ValueError("LEDs: expected to face the front edge (+Y)")
    chain = {d["ref"]: d["center_x"] for d in leds["chain"]}
    y, zc = -leds["face_y"], MAIN["thickness"] + leds["light_center_z"]
    f = _form()
    out = {}
    for half, (a, b) in (("window_co2", ("D1", "D2")), ("window_pm", ("D3", "D4"))):
        xc = (chain[a] + chain[b]) / 2
        out[half] = (xc - f["win_len"] / 2, y, zc - f["win_h"] / 2, xc + f["win_len"] / 2, y, zc + f["win_h"] / 2)
    return out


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
    snap_tab: str = "shell"      # shape_study.hand_snap's tab_on (A: "base", controller ruling Task 3)
    snap_at: float | None = None  # the snap's centre along its walls (None: their middle; B, Task 4: toward the rear)
    tab_parts_h: float | None = None  # the board's parts' height beside the snap tabs (None: max_part_height; B, Task 4)


def _case(lay: Layout) -> dict:
    """The layout's case features (`case_features` for its size, snap walls, tab side and snap centre)."""
    return case_features(lay.W, lay.D, lay.H, lay.snap_sides, lay.snap_tab, lay.snap_at)


def part_boxes(lay: Layout) -> dict:
    """The rigid parts in the world: the board, its parts' envelope and antenna strip, the SEN66, the tongue."""
    out = {k: place(lay.board_rot, lay.board_at, b) for k, b in board_local().items()}
    out["sen66"] = place(lay.sen_rot, lay.sen_at, sen_local()["body"])
    out["tongue"] = place(lay.tongue_rot, lay.tongue_at, tongue_local()["body"])
    return out


FACE_KINDS = ("window_co2", "window_pm", "light", "usb")    # the openings a hole field keeps WEB clear of


def label_boxes(lay: Layout) -> dict:
    """{`label_co2`, `label_pm`: (kind, face, box)}: each light window's label on the face, as the models deboss it
    (`shape_study.labels`): under a horizontal window (A) centred on it, LAB_GAP below; beside a vertical one (B) on
    its -u side, LAB_GAP away, its cap height centred on it. The CO2 label's subscript drops label_sub_drop; the box is
    LABEL_OVERSHOOT larger above and below (the font's round glyphs). A keep-out for the hole fields (Task 5b)."""
    L = _label_sizes()
    h, ov = L["label_h"], LABEL_OVERSHOOT
    out = {}
    for k, fc, b in lay.openings:
        if k not in ("window_co2", "window_pm"):
            continue
        half = k[len("window_"):]
        w = L["label_co_w"] + L["label_sub_gap"] + L["label_sub_w"] if half == "co2" else L["label_pm_w"]
        drop = L["label_sub_drop"] if half == "co2" else 0.0
        u0, u1, z0, z1 = _face_uz(fc, b)
        if u1 - u0 >= z1 - z0:
            base, c = z0 - LAB_GAP - h, (u0 + u1) / 2
            box = (c - w / 2, c + w / 2, base - drop - ov, base + h + ov)
        else:
            base = (z0 + z1) / 2 - h / 2
            box = (u0 - LAB_GAP - w, u0 - LAB_GAP, base - drop - ov, base + h + ov)
        out[f"label_{half}"] = _opening(f"label_{half}", fc, lay.W, lay.D, *box)
    return out


def keepouts(lay: Layout) -> dict:
    """The plug rooms (J2, J4, the SEN66's, the tongue's), the cable bay and the USB plug, in the world;
    `snap_<side>`, the strip of each snap wall the hand snap takes (from the wall's outer face to the tab, ridge
    and pad, over the pad's width and from the pad's foot to the ledge's top); and `face_<kind>`, each light
    window, the VEML7700's hole, the USB-C opening and each window's label (`face_label_<half>`) on the outer face.
    No hole field on the strips or within WEB of a face opening or a label (`_finish` carves them out)."""
    br, ba = lay.board_rot, lay.board_at
    f = _case(lay)
    out = {"plug_j2": place(br, ba, _conn_local("j_sen66")["plug"]),
           "plug_j4": place(br, ba, _conn_local("j_qwiic_aux")["plug"]),
           "plug_sen66": place(lay.sen_rot, lay.sen_at, sen_local()["plug"]),
           "plug_tongue": place(lay.tongue_rot, lay.tongue_at, tongue_local()["plug"]),
           "bay": lay.slack_bay,
           "usb_plug": place(br, ba, usb_local(*f["usb"]))}
    out.update(snap_strips(lay))
    out.update({f"face_{k}": b for k, _, b in lay.openings if k in FACE_KINDS})
    out.update({f"face_{k}": b for k, (_, _, b) in label_boxes(lay).items()})
    return out


def snap_strips(lay: Layout) -> dict:
    """`snap_<side>`: the hand snap's strip on each snap wall (see `keepouts`)."""
    f = _case(lay)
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


def _face_uz(face: str, b: Box) -> tuple:
    """A box's span on a face: (u0, u1, z0, z1), u along x (front, rear) or y (left, right)."""
    k = 0 if face in ("front", "rear") else 1
    return b[k], b[k + 3], b[2], b[5]


def _holes(u_len: float, v_len: float) -> int:
    f = _form()
    return len(SS.hex_grid(u_len, v_len, f["hole_d"], f["hole_pitch"])) if u_len > 0 and v_len > 0 else 0


def carve(field: tuple, obstacles: list) -> list:
    """A hole field (u0, u1, z0, z1) less the obstacles (each grown by WEB), as rectangles that hold at least
    one hole: for each obstacle the pieces left and right of it (full height) and below and above it (its width,
    less the holes' web where they meet a side piece, so neighbouring pieces' holes keep the field's web; the
    width of a side piece too narrow for a hole as well)."""
    f = _form()
    web_holes = f["hole_pitch"] - f["hole_d"]
    pieces = [field]
    for o in obstacles:
        ou0, ou1, oz0, oz1 = o[0] - WEB, o[1] + WEB, o[2] - WEB, o[3] + WEB
        nxt = []
        for p in pieces:
            u0, u1, z0, z1 = p
            if not (ou0 < u1 and u0 < ou1 and oz0 < z1 and z0 < oz1):
                nxt.append(p)
                continue
            left, right = (u0, ou0, z0, z1), (ou1, u1, z0, z1)
            keep_l, keep_r = _holes(ou0 - u0, z1 - z0) > 0, _holes(u1 - ou1, z1 - z0) > 0
            m0 = max(u0, ou0 + web_holes) if keep_l else u0
            m1 = min(u1, ou1 - web_holes) if keep_r else u1
            for q, keep in ((left, keep_l), (right, keep_r), ((m0, m1, z0, oz0), None), ((m0, m1, oz1, z1), None)):
                if keep is None:
                    keep = _holes(q[1] - q[0], q[3] - q[2]) > 0
                if keep:
                    nxt.append(q)
        pieces = nxt
    return pieces


def _block_in(q: tuple, lu: float, lz: float):
    """The best whole block in the region q (u0, u1, z0, z1) on the lattice whose row 0, column 0 hole has its box's
    corner at (lu, lz) (odd rows offset pitch / 2): ((-holes, off-centre, first row), box) or None. A block is R rows
    (R >= BLOCK_MIN) of C and C - 1 holes in turn (C >= BLOCK_MIN), the short rows centred between the long ones, its
    box the holes' extent plus BLOCK_SLACK: as many holes as fit, then centred in the region's width (the starts the
    lattice gives), then the lowest first row."""
    f = _form()
    d, p = f["hole_d"], f["hole_pitch"]
    rp = p * SS.ROW_K
    u0, u1, z0, z1 = q
    best = None
    i = max(0, math.ceil((z0 - lz) / rp - 1e-9))
    while lz + i * rp + d + (BLOCK_MIN - 1) * rp + BLOCK_SLACK <= z1 + 1e-9:
        bz0 = lz + i * rp
        rows = int((z1 - bz0 - d - BLOCK_SLACK) / rp + 1e-9) + 1
        start = lu + (p / 2 if i % 2 else 0.0)
        a = start + math.ceil((u0 - start) / p - 1e-9) * p
        cols = int((u1 - a - d - BLOCK_SLACK) / p + 1e-9) + 1
        if cols >= BLOCK_MIN:
            w = d + (cols - 1) * p + BLOCK_SLACK
            c = (u0 + u1) / 2
            bu0 = min((a + m * p for m in range(int((u1 - a - w) / p + 1e-9) + 1)), key=lambda x: abs(x + w / 2 - c))
            n = (rows + 1) // 2 * cols + rows // 2 * (cols - 1)
            key = (-n, abs(bu0 + w / 2 - c), i)
            if best is None or key < best[0]:
                best = (key, (bu0, bu0 + w, bz0, bz0 + d + (rows - 1) * rp + BLOCK_SLACK))
        i += 1
    return best


def whole_blocks(regions: list, z_base: float) -> list:
    """Task 5b: one whole hex block in each region (`_block_in`; a region too small for one gets none), every block on
    one lattice (the same pitch phase) whose rows start at `z_base` (the field's lowest edge: the 10 mm or the 20 mm
    rule). The phase along u is the one, of PHASE_STEPS across a pitch, with the most holes, then the blocks nearest
    their regions' centres, then the first."""
    if not regions:
        return []
    p = _form()["hole_pitch"]
    lo = min(q[0] for q in regions)
    best = None
    for k in range(PHASE_STEPS):
        got = [g for g in (_block_in(q, lo + k * p / PHASE_STEPS, z_base) for q in regions) if g]
        key = (sum(g[0][0] for g in got), round(sum(g[0][1] for g in got), 6), k)
        if best is None or key < best[0]:
            best = (key, [g[1] for g in got])
    return best[1]


def face_obstacles(lay: Layout, face: str) -> list:
    """The spans (u0, u1, z0, z1) a hole field on `face` must keep WEB clear of: the face openings there, the windows'
    labels and the snap strip of that wall."""
    out = [_face_uz(face, b) for k, fc, b in lay.openings if k in FACE_KINDS and fc == face]
    out += [_face_uz(face, b) for _, fc, b in label_boxes(lay).values() if fc == face]
    strip = snap_strips(lay).get(f"snap_{face}")
    if strip is not None:
        out.append(_face_uz(face, strip))
    return out


def open_area(lay: Layout, kind: str) -> float:
    """The open area (mm2) of a hole field's pieces (`kind` "intake" or "outlet"), hex-packed hole_d holes."""
    n = sum(_holes(b[1] - b[0], b[3] - b[2]) for b in (_face_uz(fc, ob) for k, fc, ob in lay.openings if k == kind))
    return SS.field_area(n, _form()["hole_d"])


def _opening(kind: str, face: str, W: float, D: float, u0: float, u1: float, z0: float, z1: float) -> tuple:
    """An opening on a face: u along x (front, rear) or y (left, right)."""
    plane = {"front": 0.0, "rear": D, "left": 0.0, "right": W}[face]
    if face in ("front", "rear"):
        return kind, face, (u0, plane, z0, u1, plane, z1)
    return kind, face, (plane, u0, z0, plane, u1, z1)


def layout_a() -> Layout:
    """Model A: today's mini arrangement in a vertical-faced block (the brief), widened for J2's and J4's plug
    room and with the SEN66 clear of the base rim and, at the rear, of a shell-tab snap pad's reach (A's snap is a
    base tab, which that reach also clears; owner 2026-12-17)."""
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
    # face clr_align in front of a shell-tab snap pad's reach (snap_reach "pad"; A's rear base tab, its ridge and
    # its flex room end behind that) with the outlet field straight behind it; ports rear, inlet end left
    sx0 = W - R["rim"] - cA - S["L"]
    sen_rot, sen_at = rots["sen66"], (sx0, D - R["pad"] - cA, floor)
    ty0 = R["rim"] + cA                                    # its front edge (the VEML7700) at the base rim's inner face
    tongue_rot, tongue_at = rots["airq-tongue"], (sx0 - m["tongue_back"], ty0, floor + m["tongue_dz"])
    lay = Layout("a", W, D, H, board_rot, board_at, sen_rot, sen_at, tongue_rot, tongue_at, "left", "rear",
                 0.0, {}, (0.0,) * 6, snap_sides=("front", "rear"), snap_tab="base")
    parts, f = part_boxes(lay), case_features(W, D, H, ("front", "rear"), "base")
    sen = parts["sen66"]
    # the slack bay: along the floor in front of the SEN66, under the 10 mm rule, behind the rim and the base's front
    # snap tab (f["base"]: tab_on "base" gives the tabs, their ridges and flex room)
    y0 = max([f["pocket"][1] + cA] + [b[4] + cA for b in f["base"].values()
                                       if b[1] < D / 2 and b[0] < sen[3] and sen[0] < b[3]])
    bay = (max(sen[0], f["pocket"][0]), y0, floor, min(sen[3], f["pocket"][2]), sen[1] - cA, OPEN_MIN)
    # GH: from the plug up the module's front to just under the board, left over the tongue, up past the board's
    # left edge, to J2
    ps = apply(sen_rot, sen_at, sen_local()["end"])
    pj = apply(board_rot, board_at, _conn_local("j_sen66")["end"])
    z_h, x_up = bz0 - cA - gh / 2, bx0 - cA - gh / 2
    if z_h < parts["tongue"][5] + cA + gh / 2:
        raise ValueError("A: no room for the GH cable between the tongue and the board")
    # J2's and J4's plug rooms end at the left wall's inner face: the cable's centre runs its radius inside
    # (Task 3: a centre line on the wall's face put half the cable in the wall)
    x_j2 = pj[0] + gh / 2
    gh_path = (ps, (ps[0], ps[1], z_h), (x_up, ps[1], z_h), (x_up, ps[1], pj[2]), (x_j2, ps[1], pj[2]), (x_j2, pj[1], pj[2]))
    # Qwiic: from the tongue's plug left to beside the board's left edge, up, to J4
    pt = apply(tongue_rot, tongue_at, tongue_local()["end"])
    p4 = apply(board_rot, board_at, _conn_local("j_qwiic_aux")["end"])
    x_q, x_j4 = bx0 - cA - _qw_d() / 2, p4[0] + _qw_d() / 2
    qw_path = (pt, (x_q, pt[1], pt[2]), (x_q, pt[1], p4[2]), (x_j4, pt[1], p4[2]), (x_j4, p4[1], p4[2]))
    # the intake over the flat of the left wall (between the plan fillets, Task 3: this first pass spans it inside the
    # form's r_plan, f["r_plan"], only to find the plan radius the layout allows, r; the return below spans it inside
    # r), z from the 10 mm rule to 3 under the board: controller ruling, Task 5b (the front's labels, light hole, button
    # and snap strip left no room for whole blocks; the spec allows the sides): beside the tongue's passage and the
    # SEN66's inlet end, the front quiet
    r = _finish(lay, bay, gh_path, qw_path, intake=("left", "y", f["r_plan"], D - f["r_plan"], OPEN_MIN, bz0 - 3.0),
                outlet_face="rear").r_plan
    # Task 3 (the spec's outlet >= 296 mm2; straight off the outlet port gives 106): the outlet over the rear wall's
    # outlet half (from midway between the inlets' and the outlet port's edges, so no outlet hole lies behind the
    # inlets) and over the right wall's flat (Task 5b: with the intake on the left wall the 20 mm rule no longer
    # holds it back from the front), z from the 10 mm rule to WEB under the top fillet
    sl = sen_local()
    x_in = max(apply(sen_rot, sen_at, (S["inlet_sq_x1"], 0.0, 0.0))[0],
               apply(sen_rot, sen_at, (S["inlet_rd_x"] + S["inlet_rd_d"] / 2, 0.0, 0.0))[0])
    x_out = apply(sen_rot, sen_at, (sl["outlet"][0] - S["outlet_d"] / 2, 0.0, 0.0))[0]
    z_top = H - _form()["r_top"] - WEB
    outlets = (("rear", (x_in + x_out) / 2, W - r, OPEN_MIN, z_top), ("right", r, D - r, OPEN_MIN, z_top))
    return _finish(lay, bay, gh_path, qw_path, intake=("left", "y", r, D - r, OPEN_MIN, bz0 - 3.0),
                   outlet_face="rear", outlets=outlets)


def _finish(lay: Layout, bay: Box, gh_path, qw_path, intake: tuple, outlet_face: str, outlets: tuple | None = None) -> Layout:
    """Fill in the derived fields: antenna distance, routes, openings (the light windows, the light-sensor hole,
    the USB-C opening; the intake field given as (face, axis, u0, u1, z0, z1), the outlet field straight off the
    SEN66's outlet on `outlet_face`, or the fields `outlets` gives ((face, u0, u1, z0, z1), ...), each carved round
    the face openings, the labels and the snap strip on its face and each piece filled with a whole block
    (`whole_blocks`), so one kind may have several pieces)."""
    W, D, H = lay.W, lay.D, lay.H
    parts, f = part_boxes(lay), _case(lay)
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
    wins = tuple(_opening(k, "front", W, D, *(lambda q: (q[0], q[3], q[2], q[5]))(place(lay.board_rot, lay.board_at, b)))
                 for k, b in windows_local().items())         # on the front face, in front of the LEDs
    fixed = wins + (_opening("light", "front", W, D, vm[0] - LSW_D / 2, vm[0] + LSW_D / 2, vm[2] - LSW_D / 2,
                             vm[2] + LSW_D / 2),
                    _opening("usb", "rear", W, D, ub[0], ub[3], ub[2], ub[5]))
    routes = _routes(_manhattan(gh_path) + 2 * PLUG_BEND, _manhattan(qw_path) + 2 * PLUG_BEND)
    out = Layout(lay.name, W, D, H, lay.board_rot, lay.board_at, lay.sen_rot, lay.sen_at, lay.tongue_rot,
                 lay.tongue_at, face, outlet_face, box_gap(parts["antenna"], parts["sen66"]), routes, bay,
                 lay.snap_sides, fixed, (("gh", gh_path), ("qwiic", qw_path)), snap_tab=lay.snap_tab, snap_at=lay.snap_at,
                 tab_parts_h=lay.tab_parts_h)
    fields = []
    outs = (("outlet", outlet_face, _face_uz(outlet_face, outlet[2])),) if outlets is None else \
        tuple(("outlet", fc, tuple(q)) for fc, *q in outlets)
    for kind, fc, b in (("intake", face, (u0, u1, z0, z1)),) + outs:
        blocks = whole_blocks(carve(b, face_obstacles(out, fc)), b[2])
        fields += [_opening(kind, fc, W, D, *q) for q in blocks]
    out = replace(out, openings=tuple(fields) + fixed)
    return replace(out, r_plan=r_plan_of(plan_radius_max(out)))


def r_plan_of(r_max: float) -> float:
    """A plan radius limit rounded down to R_PLAN_STEP, at most R_PLAN_MAX."""
    return math.floor(min(r_max, R_PLAN_MAX) / R_PLAN_STEP + 1e-9) * R_PLAN_STEP


def _b(up: bool, ports: str, tongue_u: float | None = None) -> Layout:
    """One B candidate. u runs from the SEN66's side wall (its outer face, u 0) toward the board's components:
    x = u with the antenna end down (components +x), x = W - u with it up (components -x). The tongue's front
    edge sits clr_remove behind the front wall; its end nearest the side wall at u `tongue_u`. None: the
    plan radius the rest of the layout allows (r_plan_of, without the tongue), so its front corner stays on
    the flat of the front wall, past the plan fillet's tangent (at least wall + clr_remove)."""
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
        # Task 4: the cable's run beside the plug holds with the deepest module (its plug SEN_D_TOL further on),
        # clr_align from the board's bare face
        bare = sen_u1 + SEN_D_TOL + plug + gh + cA
        bare_ext = SEN_D_TOL + plug + gh
    else:
        raise ValueError(f"ports {ports!r}")
    parts_u = bare + t + hp
    tab_h = None
    if up or ports == "rear":
        W = parts_u + side_clear
    else:
        # Task 4: beside the snap tabs (the case's lowest skirt_free + rim) stand the antenna end's parts, the module
        # and SW1 (board_sources.module_h, sw_body_h), lower than the tallest (J2, J4, at the board's top end, where
        # the wall has no tab); and the USB-C opening with its chamfer stays USB_FLAT_MARGIN + R_PLAN_B inside the
        # rear's corner
        tab_h = max(B.module_h(), B.sw_body_h())
        usb_h = case_features(60.0, 40.0, 40.0, ("left", "right"))["usb"][1]          # the opening: J1 turned, 6.5 across
        usb_u1 = bare + t + MAIN["usb_c"]["shell"][1] / 2 + usb_h / 2 + cR
        W = max(parts_u + w + cR, bare + t + tab_h + side_clear, usb_u1 + USB_CHAMFER + USB_FLAT_MARGIN + R_PLAN_B)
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
    if tongue_u is None:
        prov = _b(up, ports, w + cR)
        return _b(up, ports, max(w + cR, r_plan_of(plan_radius_max(prov, skip=("tongue", "plug_tongue", "light")))))
    # tongue: flat over the SEN66 on its side, front edge (VEML7700) forward, clr_remove behind the front wall, its
    # X (to the Qwiic) toward the board, over the module's inlet end by clr_remove + clr_align (as airq_mini's
    # tongue beside it)
    tz0, ty0, tu0 = sen_top + cR + cA, w + cR, tongue_u
    if up:                                   # STEP x -> -x, y -> -y, z -> +z: parts up
        tongue_rot, tongue_at = ((-1, 0, 0), (0, -1, 0), (0, 0, 1)), (X(tu0), ty0, tz0)
    else:                                    # STEP x -> +x, y -> -y, z -> -z: parts down
        tongue_rot = ((1, 0, 0), (0, -1, 0), (0, 0, -1))
        tongue_at = (X(tu0), ty0, tz0 + TONGUE["thickness"] + TONGUE["max_part_height"])
    side = "right" if up else "left"
    name = f"b-{'up' if up else 'down'}-{ports}"
    lay = Layout(name, W, D, H, board_rot, board_at, sen_rot, sen_at, tongue_rot, tongue_at, "", "", 0.0, {},
                 (0.0,) * 6, snap_sides=("left", "right"), tab_parts_h=tab_h)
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
    first = _finish(lay, bay, gh_path, qw_path, intake, out_face)
    if ports == "rear":
        return first
    return _b_side_fields(first, bay, gh_path, qw_path, X, sen_u1, side, up)


def _b_side_fields(lay: Layout, bay: Box, gh_path, qw_path, X, sen_u1: float, side: str, up: bool) -> Layout:
    """Task 4 (the SEN66's ports to a side wall), with the layout's own r_plan: the snap moves toward the rear (its
    tabs end clr_remove short of the base's pocket, inside the rear rim), so the side wall's tab keeps off the
    outlet port; the open areas grow
    to the spec's minimums (controller ruling 3). The outlet on the side wall straight off the port and on the rear
    behind the module, both from the 10 mm rule to the port's top; the intake over the front from the flat's start on
    the SEN66's side to WEB short of the light windows, from the 20 mm rule over the side outlet (measured through
    the walls, as shape_study_check's probes, plus SEP_EPS) to WEB under the top fillet."""
    W, D, H, r, w = lay.W, lay.D, lay.H, lay.r_plan, _form()["wall"]
    snapped = replace(lay, snap_at=D - snap_reach()["rim"] - CLR_REMOVE - _form()["snap_len"] / 2)
    # the shell's tabs come down past the bay: it ends clr_remove short of their columns (the check's sweep)
    for wall_side, tb in _case(snapped)["shell"].items():
        if tb[1] - CLR_REMOVE < bay[4] and bay[1] < tb[4] + CLR_REMOVE:
            if wall_side == "right":
                bay = (*bay[:3], min(bay[3], tb[0] - CLR_REMOVE), *bay[4:])
            else:
                bay = (max(bay[0], tb[3] + CLR_REMOVE), *bay[1:])
    oc = apply(lay.sen_rot, lay.sen_at, sen_local()["outlet"])
    z_out = oc[2] + SEN["outlet_d"] / 2
    outlets = ((side, r, D - r, OPEN_MIN, z_out), ("rear", *sorted((X(r), X(sen_u1))), OPEN_MIN, z_out))
    wins = [place(lay.board_rot, lay.board_at, b) for b in windows_local().values()]
    if up:                                    # the windows on the -x side of the SEN66's half
        u0, u1 = max(b[3] for b in wins) + WEB, X(r)
    else:
        u0, u1 = X(r), min(b[0] for b in wins) - WEB
    z0 = z_out + math.sqrt(SEP_MIN ** 2 - 2 * max(r - w, 0.0) ** 2) + SEP_EPS
    intake = ("front", "x", u0, u1, z0, H - _form()["r_top"] - WEB)
    out = _finish(snapped, bay, gh_path, qw_path, intake, side, outlets=outlets)
    if out.r_plan != r:
        raise ValueError(f"{lay.name}: r_plan moved from {r} to {out.r_plan} with the fields")
    return out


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
    """The first opening of a kind (a carved field's first piece; `openings_of` gives them all)."""
    return next(o[2] for o in lay.openings if o[0] == kind)


def openings_of(lay: Layout, kind: str) -> list:
    return [o[2] for o in lay.openings if o[0] == kind]


CONNECTS = {"gh": ("sen66", "board"), "qwiic": ("tongue", "board")}   # the parts (RIGID groups) a cable joins


def _seg(a: Vec, b: Vec, r: float = 0.0) -> Box:
    return tuple(min(a[i], b[i]) - r for i in range(3)) + tuple(max(a[i], b[i]) + r for i in range(3))


def path_hits(lay: Layout) -> list[str]:
    """The planned cable paths' segments that enter a rigid part: the centre line enters none, and the cable
    (its diameter round the line) none but the two parts it joins."""
    parts, out = part_boxes(lay), []
    for name, path in lay.paths:
        r = {"gh": _gh_d(), "qwiic": _qw_d()}[name] / 2
        for a, b in zip(path, path[1:]):
            for k, pb in parts.items():
                if overlaps(_seg(a, b), pb) or (RIGID[k] not in CONNECTS[name] and overlaps(_seg(a, b, r), pb)):
                    out.append(f"{name} path {tuple(round(x, 2) for x in a)} -> {tuple(round(x, 2) for x in b)} enters {k}")
    return out


def veml_behind_wall(lay: Layout) -> float:
    """How far the VEML7700's face (its window centre's y) sits behind the front wall's inner face."""
    return apply(lay.tongue_rot, lay.tongue_at, tongue_local()["veml"])[1] - WALL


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


def plan_radius_max(lay: Layout, skip: tuple = ()) -> float:
    """The largest plan radius (r_plan, on the shell's vertical edges) that keeps every part and keep-out
    clr_remove inside the shell's rounded inner corners (inner radius r_plan - wall), and the USB-C opening,
    the light windows and the light-sensor hole on the flat of their faces (between the plan fillets). `skip`:
    part, keep-out and opening kind names left out."""
    boxes = ([b for k, b in part_boxes(lay).items() if k not in skip]
             + [b for k, b in _checked_keepouts(lay).items() if k != "usb_plug" and k not in skip])
    flat = []
    for kind, face, b in lay.openings:
        if kind in FACE_KINDS and kind not in skip:
            k, span = (0, lay.W) if face in ("front", "rear") else (1, lay.D)
            flat.append(min(b[k], span - b[k + 3]) - (USB_CHAMFER if kind == "usb" else 0.0))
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
    f = _case(lay)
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
        if name == "board_parts" and lay.tab_parts_h is not None:     # beside the tabs, the parts there (Task 4)
            L, Dp = MAIN["outline"]
            t = MAIN["thickness"]
            b = place(lay.board_rot, lay.board_at, (0.0, -Dp, t, L, 0.0, t + lay.tab_parts_h))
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
    ins, outs = openings_of(lay, "intake"), openings_of(lay, "outlet")
    if not ins or not outs:
        out.append(f"hole fields: {len(ins)} intake and {len(outs)} outlet pieces")
    else:
        sep = min(box_gap(a, b) for a in ins for b in outs)
        if sep < SEP_MIN - 1e-9:
            out.append(f"intake to outlet {sep:.2f} < {SEP_MIN}")
    for kind, fc, b in lay.openings:
        if kind in ("intake", "outlet"):
            u0, u1, z0, z1 = _face_uz(fc, b)
            for o in face_obstacles(lay, fc):
                if u0 < o[1] + WEB - 1e-9 and o[0] - WEB < u1 - 1e-9 and z0 < o[3] + WEB - 1e-9 and o[2] - WEB < z1 - 1e-9:
                    out.append(f"{kind} piece on {fc} within {WEB} of an opening or a snap strip")
    out.extend(path_hits(lay))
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
    """The keep-outs parts must clear (the snap strips are the case's own, checked as its features; the face
    openings are the hole fields' to clear)."""
    return {k: b for k, b in keepouts(lay).items() if not k.startswith(("snap_", "face_"))}


def hard_ok(lay: Layout) -> bool:
    return not violations(lay)


# --- report -----------------------------------------------------------------------------------------

def _row(lay: Layout) -> str:
    rt = lay.routes
    return (f"{lay.name:12s} {lay.W:6.2f} x {lay.D:6.2f} x {lay.H:6.2f}  vol {lay.W * lay.D * lay.H / 1000:6.1f} cm3  "
            f"antenna {lay.antenna_to_sen66:5.2f}  gh {rt['gh']:5.1f}/{rt['gh_cable']:.0f}  qwiic {rt['qwiic']:5.1f}/"
            f"{rt['qwiic_cable']:.0f}  slack {slack_needed(lay):5.1f} (bay {slack_capacity(lay):5.1f})  "
            f"in {lay.intake_face} {open_area(lay, 'intake'):5.1f}/out {lay.outlet_face} {open_area(lay, 'outlet'):5.1f} mm2  "
            f"lowest {lowest_opening_z(lay):5.2f}  veml {veml_behind_wall(lay):4.2f}  "
            f"r_plan {lay.r_plan:.1f} (max {plan_radius_max(lay):4.2f})  hard_ok {hard_ok(lay)}"
            + (f"  footprint_ok {footprint_ok(lay)}" if lay.name.startswith("b") else ""))


def report() -> str:
    lines = ["name         W x D x H (outer, mm), antenna strip to SEN66 (mm), routes need/cable (mm), slack (GH-equiv mm), "
             "open area (mm2), lowest opening, VEML7700 behind the wall (mm), plan radius, constraints"]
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
