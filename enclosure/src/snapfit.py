"""snapfit: the fastener-free variants' joints (airq-snap, airq-mini-snap).

Spec: docs/superpowers/specs/2026-12-15-fastener-free-enclosure-design.md. `airq.build(fastener_free=True)`
and `airq_mini.build(fastener_free=True)` skip every screw, insert and pilot; the functions here add
what replaces them:
- board pins: the standoffs' spigots go on up through the zone wall's hole and the board's
  mounting hole (they print vertical with the base) and locate the board;
- spring fingers: cantilevers under the shell's top wall, along x (the shell prints face down, so
  its layers run along x: the beams bend along their layers), each with a post down to the board
  round its mounting hole (a ring on the hole's 4.4 copper-free circle). With the shell latched
  they press the board, and through its pads the zone wall, down, as the screws clamped them;
- (Task 3, 4) the shell's latches, the lid's detents and the release key.

Spring sums: a cantilever with an end load, PETG (E_PETG). Every barb height and preload the
variant adds is listed in CHECK_ZEROS: the check design sets them to 0 (R9: faces touch, nothing
overlaps), as it does the gaskets' squeezes.
"""
from __future__ import annotations

from dataclasses import dataclass

from sclib import Script

E_PETG = 2000.0                  # MPa: PETG's flexural modulus (ASA about the same)
FRICTION_DEG = 17.0              # PETG on PETG, mu about 0.3: a draw face steeper than this does not lock
STRAIN_MAX = 0.02                # repeated-use strain limit for PETG / ASA beams
STACK = 0.2                      # the stack-up the fingers' force window must hold over (+-)

CHECK_ZEROS = ("finger_preload", "latch_preload", "rear_preload")


def strain(t: float, delta: float, L: float) -> float:
    """Peak bending strain of a cantilever of thickness t, deflected delta at length L."""
    return 1.5 * t * delta / L ** 2


def beam_k(b: float, t: float, L: float, E: float = E_PETG) -> float:
    """End stiffness (N/mm) of a rectangular cantilever b wide, t thick, L long: 3EI / L^3."""
    return 3 * E * (b * t ** 3 / 12) / L ** 3


@dataclass(frozen=True)
class Finger:
    """One spring finger. `side` +1: the beam's root is at +x of the hole, -1 at -x. `dy` moves the
    beam (not the post) along y, off the slope. f_min, f_max: its force window (N) over +-STACK."""
    side: int
    b: float
    t: float
    L: float
    f_min: float
    f_max: float
    dy: float = 0.0


HOLE_XY = {"H1": ("h1_x", "h1_y"), "H2": ("h2_x", "h2_y")}


def board_params(s: Script, fingers: dict[str, Finger]) -> None:
    p = s.param
    p("pin_d", "2.2 - 2 * clr_align", "board pin: the board's 2.2 mounting hole (interface.yaml) less clr_align a side")
    p("pin_above", 0.8, "board pin's top above the board's top face")
    p("finger_preload", 0.5, "spring fingers: their posts' tips stand this far into the board at rest (the check sets 0)")
    p("finger_gap", 0.9, "gap over each finger's beam under the top wall: room to rise preload + STACK + 0.2")
    p("finger_ring_od", 4.2, "finger post (ring) diameter: inside the hole's 4.4 copper-free circle (interface.yaml)")
    p("finger_ring_id", "pin_d + 2 * clr_remove", "finger ring's bore: clears the pin")
    p("finger_bore", "pin_above + finger_preload + 0.3", "finger ring's bore depth: over the pin's top")
    p("finger_root", 3.0, "finger root block's length along x")
    for hole, f in fingers.items():
        h = hole.lower()
        p(f"fing_{h}_b", f.b, f"finger {hole}: beam width along y")
        p(f"fing_{h}_t", f.t, f"finger {hole}: beam thickness along z")
        p(f"fing_{h}_l", f.L, f"finger {hole}: free length, root to the post's axis")
        p(f"fing_{h}_dy", f.dy, f"finger {hole}: the beam's centre behind the hole's (off the slope)")
        p(f"fing_{h}_fmin", f.f_min, f"finger {hole}: least force (N) at preload - {STACK}", unit="")
        p(f"fing_{h}_fmax", f.f_max, f"finger {hole}: most force (N) at preload + {STACK}", unit="")


def board_pins(s: Script, holes: tuple) -> None:
    """The pins on the standoffs (base_plate): from inside the spigot to pin_above over the board."""
    for hole in holes:
        x, y = HOLE_XY[hole]
        s.cylinder(f"Board pin {hole}", [x, y, "zw_z0 + spigot_h - 0.5"], "pin_d",
                   "board_z0 + board_t + pin_above - zw_z0 - spigot_h + 0.5", operation="join", targets=["base_plate"])


def fingers(s: Script, fingers: dict[str, Finger]) -> None:
    """The spring fingers, joined to the shell: root block on the top wall, beam along x, post to the board."""
    for hole, f in fingers.items():
        h = hole.lower()
        x, y = HOLE_XY[hole]
        zt = "H - wall - finger_gap"                       # the beam's top
        zb = f"{zt} - fing_{h}_t"                          # its underside
        y0 = f"{y} + fing_{h}_dy - fing_{h}_b / 2"
        xr = f"{x} + {f.side} * fing_{h}_l"                 # the root's face
        if f.side > 0:
            bx0, bx1 = f"{x} - finger_ring_od / 2", xr
            rx0, rx1 = xr, f"{xr} + finger_root"
        else:
            bx0, bx1 = xr, f"{x} + finger_ring_od / 2"
            rx0, rx1 = f"{xr} - finger_root", xr
        s.box(f"Finger {hole} root", [rx0, y0, zb], [f"({rx1}) - ({rx0})", f"fing_{h}_b", f"finger_gap + fing_{h}_t + 0.5"],
              operation="join", targets=["shell"])
        s.box(f"Finger {hole} beam", [bx0, y0, zb], [f"({bx1}) - ({bx0})", f"fing_{h}_b", f"fing_{h}_t"],
              operation="join", targets=["shell"])
        s.cylinder(f"Finger {hole} post", [x, y, "board_z0 + board_t - finger_preload"], "finger_ring_od",
                   f"({zb}) - board_z0 - board_t + finger_preload + 0.5", operation="join", targets=["shell"])
        s.cylinder(f"Finger {hole} bore", [x, y, "board_z0 + board_t - finger_preload - 0.5"], "finger_ring_id",
                   "finger_bore + 0.5", operation="cut", targets=["shell"])


def finger_specs(v) -> dict[str, dict]:
    """Per finger: its beam (b, t, L), preload, gap over it and force window, from the design's values."""
    out = {}
    for hole in HOLE_XY:
        h = hole.lower()
        try:
            b = v(f"fing_{h}_b")
        except KeyError:
            continue
        out[hole] = {"b": b, "t": v(f"fing_{h}_t"), "L": v(f"fing_{h}_l"), "preload": v("finger_preload"),
                     "gap": v("finger_gap"), "f_min": v(f"fing_{h}_fmin"), "f_max": v(f"fing_{h}_fmax")}
    return out


# --- the shell's latches (Task 3) ------------------------------------------------------------
#
# Front pair, in the boss pockets where the front bosses were: a beam hangs from a root block on the
# shell's side wall, flexing along y; its barb (toward +y) snaps under the ledge of a catch block on
# the floor and stays there, its top a draw face DRAW_DEG off square (self-locking: under the friction
# angle) so the beam, still deflected latch_preload at rest, keeps wedging the shell down onto the
# floor. The cavity under the ledge opens through the floor: the release key pushes the barb forward
# from below. Nothing stands below the bed.
# Rear, at rear-left in front of the rear wall: a beam along x from the left side wall (the shell's
# layers run along x), flexing along y; a barb at its tip rides down the rear wall's inner face and
# drops into a blind dimple. Its return face is RETURN_DEG: a detent that lets go when the shell is
# pulled up once the front pair is released.

DRAW_DEG = 15.0
RETURN_DEG = 45.0


@dataclass(frozen=True)
class RearLatch:
    """The rear latch's beam: L along x (free length from the side wall), t along y (it flexes), h along z."""
    L: float
    t: float
    h: float


def latch_params(s: Script, rear: RearLatch, front_l: float = 14.0, front_t: float = 1.8) -> None:
    """`front_l`, `front_t`: the front beams' free length and thickness (the airQ's are shorter: its panel's
    pocket is just over their roots)."""
    import math
    p = s.param
    p("snap_over", 1.0, "cutting tools and the key's prongs start this far past a face, so cuts and joins are clean (model only)")
    p("latch_w", 3.5, "front latch beam's width along x")
    p("latch_t", front_t, "front latch beam's thickness along y (it flexes along y)")
    p("latch_side_gap", 0.8, "front latch beam to the shell's side wall's inner face: it must not join the wall")
    p("latch_y0", 2.9, "front latch beam's front face: room in front of it to swing latch_barb - clr_align forward, behind the lip's recess")
    p("latch_zb", 0.2, "front latch beam's foot above the bed (nothing below the base)")
    p("latch_barb", 1.2, "front latch barb's depth along +y (under the ledge)")
    p("latch_preload", 0.5, "front latch: the beam stays deflected this far at rest, wedging the shell down (the check sets 0)")
    p("latch_draw_tan", round(math.tan(math.radians(DRAW_DEG)), 6), f"front latch draw face: tan({DRAW_DEG:g} deg) off square, under the friction angle", unit="")
    p("latch_ledge_t", 1.0, "front latch catch ledge's thickness")
    p("latch_block_h", 1.5, "front latch catch block's height above the floor: the cavity under its ledge reaches into it")
    p("latch_l", front_l, "front latch beam's free length: from the ledge's underside up to its root block")
    p("latch_root_h", 2.0, "front latch root block's height")
    p("latch_key_w", 1.2, "room behind the front barb for the release key's prong")
    p("latch_x1", "inner_x - latch_side_gap", "derived: right front latch beam's outer face (the left one mirrors it)")
    p("latch_x0", "latch_x1 - latch_w", "derived: right front latch beam's inner face")
    p("latch_yb", "latch_y0 + latch_t", "derived: front latch beam's back face (the barb's root)")
    p("latch_zl", "floor_t + latch_block_h - latch_ledge_t", "derived: the catch ledge's underside")
    p("latch_yw", "latch_yb + clr_align", "derived: the catch ledge's front edge")
    p("latch_yr", "latch_yb + latch_barb + latch_key_w + clr_align", "derived: the cavity's back")
    p("latch_zr", "latch_zl + latch_l", "derived: front latch root block's underside")
    p("rear_l", rear.L, "rear latch beam's free length along x, from the left side wall")
    p("rear_t", rear.t, "rear latch beam's thickness along y (it flexes along y)")
    p("rear_h", rear.h, "rear latch beam's height along z")
    p("rear_barb", 1.2, "rear latch barb's depth along +y (1.0 into the rear wall, past its clr_remove gap)")
    p("rear_barb_w", 4.0, "rear latch barb's length along x, at the beam's tip")
    p("rear_flat", 0.4, "rear latch barb's flat tip height")
    p("rear_preload", 0.6, "rear latch: its beam stays deflected this far at rest, the barb pressed on the dimple's return face, so it holds its share of the fingers' push without creeping (the check sets 0)")
    p("rear_return_tan", round(math.tan(math.radians(RETURN_DEG)), 6), f"rear detent's return face: tan({RETURN_DEG:g} deg)", unit="")
    p("rear_depth", "wall - 0.6", "rear latch dimple's depth in the rear wall (blind: 0.6 of wall left)")
    p("rear_z0", "zw_z1 + 0.6", "derived: rear latch beam's underside, over the zone wall's top")
    p("rear_yb", "D - wall - clr_remove", "derived: rear latch beam's back face, clr_remove in front of the rear wall")
    p("rear_zt0", "rear_z0 + rear_h / 2 - rear_flat / 2", "derived: the barb's flat tip, bottom")
    p("rear_x1", "-inner_x + rear_l", "derived: rear latch beam's tip")


def _front(side: int) -> tuple[str, str]:
    """(x0, x1) of a front latch's beam: side +1 right, -1 left (mirrored)."""
    return ("latch_x0", "latch_x1") if side > 0 else ("-latch_x1", "-latch_x0")


def front_latches(s: Script) -> None:
    draw = "latch_draw_tan"
    for sd, side in (("R", 1), ("L", -1)):
        x0, x1 = _front(side)
        wall_x = "inner_x + 0.5" if side > 0 else "-inner_x - 0.5"
        rx0, rx1 = (x0, wall_x) if side > 0 else (wall_x, x1)
        # the shell: root block into the side wall, then the beam down to the floor, then the barb
        s.box(f"Front latch {sd} root", [rx0, "latch_y0", "latch_zr"], [f"({rx1}) - ({rx0})", "latch_t", "latch_root_h"],
              operation="join", targets=["shell"])
        s.box(f"Front latch {sd} beam", [x0, "latch_y0", "latch_zb"], [f"({x1}) - ({x0})", "latch_t", "latch_zr - latch_zb + 0.5"],
              operation="join", targets=["shell"])
        # the draw face passes the ledge's front edge (latch_yw, latch_zl) once the barb has sprung back to
        # latch_preload short of free: modelled free, it overlaps the ledge by latch_preload (0 in the check)
        def zdraw(y):
            return f"latch_zl - ({y} - latch_yw - latch_preload) * {draw}"
        with s.sketch(f"Front latch {sd} barb profile", "YZ", offset=x0) as sk:
            sk.polyline([("latch_yb - 0.3", "latch_zb"), ("latch_yb", "latch_zb"),
                         ("latch_yb + latch_barb", "latch_zb + latch_barb"),
                         ("latch_yb + latch_barb", zdraw("latch_yb + latch_barb")),
                         ("latch_yb - 0.3", zdraw("latch_yb - 0.3"))])
        s.extrude(f"Front latch {sd} barb", f"Front latch {sd} barb profile", f"({x1}) - ({x0})", operation="join", targets=["shell"])
        # the base: the catch block behind the beam, its ledge over the cavity, the cavity open through the floor
        if side > 0:
            bx0, bx1 = "bp_x0 + iwall - 0.5", "inner_x - clr_remove"
        else:
            bx0, bx1 = "-inner_x + clr_remove", "-bp_x0 - iwall + 0.5"
        s.box(f"Front latch {sd} catch", [bx0, "latch_yw", "floor_t - 0.5"],
              [f"({bx1}) - ({bx0})", "bp_y1 - iwall + 0.5 - latch_yw", "latch_zl + latch_ledge_t - floor_t + 0.5"],
              operation="join", targets=["base_plate"])
        s.box(f"Front latch {sd} recess", [f"{x0} - clr_align", "latch_y0 - latch_barb", "-snap_over"],
              [f"({x1}) - ({x0}) + 2 * clr_align", "latch_yr - latch_y0 + latch_barb", "latch_zl + snap_over"],
              operation="cut", targets=["base_plate"])


def rear_latch(s: Script) -> None:
    rt = "rear_return_tan"
    s.box("Rear latch beam", ["-inner_x - 0.5", "rear_yb - rear_t", "rear_z0"], ["rear_l + 0.5", "rear_t", "rear_h"],
          operation="join", targets=["shell"])
    # the barb: a 45 deg lead-in under, a flat tip, the return face over it (a detent)
    zt0, zt1 = "rear_zt0", "rear_zt0 + rear_flat"
    with s.sketch("Rear latch barb profile", "YZ", offset="rear_x1 - rear_barb_w") as sk:
        sk.polyline([("rear_yb - 0.3", f"{zt0} - rear_barb"), ("rear_yb", f"{zt0} - rear_barb"),
                     ("rear_yb + rear_barb", zt0), ("rear_yb + rear_barb", zt1),
                     ("rear_yb", f"{zt1} + rear_barb * {rt}"), ("rear_yb - 0.3", f"{zt1} + rear_barb * {rt}")])
    s.extrude("Rear latch barb", "Rear latch barb profile", "rear_barb_w", operation="join", targets=["shell"])
    # the dimple: its return face is the barb's, rear_preload lower (the barb, free, overlaps it; 0 in the check);
    # its lower face stands 0.3 under the barb's lead-in, so the barb bears only on the return face
    yf, yd = "D - wall - 0.5", "D - wall + rear_depth"

    def upper(y):
        return f"{zt1} + (rear_yb + rear_barb - ({y})) * {rt} - rear_preload * {rt}"

    def lower(y):
        return f"{zt0} - 0.3 - (rear_yb + rear_barb - ({y}))"
    with s.sketch("Rear latch dimple profile", "YZ", offset="rear_x1 - rear_barb_w - clr_remove") as sk:
        sk.polyline([(yf, lower(yf)), (yd, lower(yd)), (yd, upper(yd)), (yf, upper(yf))])
    s.extrude("Rear latch dimple", "Rear latch dimple profile", "rear_barb_w + 2 * clr_remove", operation="cut", targets=["base_plate"])


def _finger_force(v, hole: str, delta: float) -> float:
    h = hole.lower()
    return beam_k(v(f"fing_{h}_b"), v(f"fing_{h}_t"), v(f"fing_{h}_l")) * delta


def latch_specs(v) -> dict[str, dict]:
    """The front and rear latches' numbers: beam (t, L), largest deflection, and their rules' values."""
    import math
    front = {"t": v("latch_t"), "L": v("latch_l"), "delta_max": v("latch_barb") - v("clr_align"),
             "draw_tan": v("latch_draw_tan"), "takeup": v("latch_preload") * v("latch_draw_tan"),
             "ledge_t": v("latch_ledge_t"), "engage": v("latch_barb") - v("clr_align") - v("latch_preload"),
             "x0": v("latch_x0") - v("clr_align"), "x1": v("latch_x1") + v("clr_align"),
             "y0": v("latch_y0") - (v("latch_barb") - v("clr_align")), "y1": v("latch_yr"), "zb": v("latch_zb")}
    delta = v("rear_barb") - v("clr_remove")
    k = beam_k(v("rear_h"), v("rear_t"), v("rear_l"))
    # the rear latch's share of the fingers' push at +STACK: the shell held at the front pair (y = latch_y0)
    # and the rear latch (y = rear_yb), each finger's force split by its lever
    yf, yr = v("latch_yb"), v("rear_yb")
    share = 0.0
    for hole in HOLE_XY:
        try:
            f = _finger_force(v, hole, v("finger_preload") + STACK)
        except KeyError:
            continue
        share += f * (v(HOLE_XY[hole][1]) - yf) / (yr - yf)
    lock = math.tan(math.radians(RETURN_DEG + FRICTION_DEG))
    # hold: what lifting the rear must overcome before the barb moves (the beam at rest, rear_preload);
    # release: the pull at the end of its way out (the beam at delta)
    rear = {"t": v("rear_t"), "L": v("rear_l"), "delta_max": delta,
            "hold_n": k * v("rear_preload") * lock, "release_n": k * delta * lock, "share_n": share,
            "return_deg": math.degrees(math.atan(v("rear_return_tan"))),
            "x1": v("rear_x1") + v("clr_remove"), "beam_z0": v("rear_z0"), "beam_z1": v("rear_z0") + v("rear_h"),
            "depth": v("rear_depth"),
            "dimple_z0": v("rear_zt0") - 0.3 - (v("rear_yb") + v("rear_barb") - (v("D") - v("wall") - 0.5))}
    return {"front": front, "rear": rear}


# --- the check design (Task 5): the shell's moved copies without their barbs ---------------------

BOSS_SWEEPS = ("sweep_boss_", "sweep_rear_boss")


def _trim(name: str, body: str, x0: str, x1: str, y0: str, y1: str, z0: str, z1: str, d: tuple) -> dict:
    dx, dy, dz = d
    return {"command": "solid.box", "params": {
        "name": name, "corner": [f"({x0}) + {dx}", f"({y0}) + {dy}", f"({z0}) + {dz}"],
        "length": f"({x1}) - ({x0})", "width": f"({y1}) - ({y0})", "height": f"({z1}) - ({z0})",
        "operation": "cut", "targets": [body]}}


def barb_trims(copies: list[tuple[str, tuple]]) -> list[dict]:
    """Cut the barbs off copies of the shell moved by (dx, dy, dz): a barb snapping over its catch is
    how a latch goes on, not a collision; the beams stay, so the copies still show their way clear.
    The barbs' own fit is checked at rest (preloads 0: they touch, nothing overlaps)."""
    out = []
    for body, d in copies:
        for sd, side in (("R", 1), ("L", -1)):
            x0, x1 = _front(side)
            out.append(_trim(f"{body} trim front {sd}", body, x0, x1, "latch_yb", "latch_yb + latch_barb + 0.5",
                             "latch_zb - 0.1", "latch_zr", d))
        out.append(_trim(f"{body} trim rear", body, "rear_x1 - rear_barb_w - 0.1", "rear_x1 + 0.1", "rear_yb",
                         "rear_yb + rear_barb + 0.5", "rear_z0", "rear_z0 + rear_h", d))
    return out


def variant_sweeps(sweeps: list[dict]) -> list[dict]:
    """The shell's way on for the variant: no boss columns (it has no bosses), its raised copies without barbs."""
    kept = [c for c in sweeps if not str(c["params"].get("body_name", "")).startswith(BOSS_SWEEPS)]
    ups = [(c["params"]["body_name"], tuple(c["params"]["translate"])) for c in kept
           if c["command"] == "solid.move" and c["params"]["body_name"].startswith("shell_up_")]
    return kept + barb_trims(ups)


# --- hcho_lid detents (airQ) and the release key (Task 4) ---------------------------------------
#
# The lid's two former screw posts become split pins: two legs (a slot along y between them, so they
# flex along x) with a barb each, down through the SFA40's hole into a blind socket in the floor, the
# barbs in an undercut groove. 45 deg faces both ways: a detent the lid pulls off by hand (it is only
# reached with the shell off). The floor stays closed under the sockets: the HCHO pocket is sealed.


def lid_params(s: Script) -> None:
    p = s.param
    p("lid_pin_d", "sfa_hole_d - 2 * clr_align", "lid split pin: the SFA40's hole less clr_align a side")
    p("lid_slot_w", 0.8, "lid split pin's slot between its legs")
    p("lid_slot_up", 2.0, "lid split pin's slot reaches this far up into the post, over the SFA40's top")
    p("lid_barb", 0.4, "lid split pin's barbs: radial depth past the pin")
    p("lid_barb_w", 1.6, "lid split pin's barbs: width along y")
    p("socket_depth", "floor_t - 0.6", "lid pin's blind socket depth: 0.6 of floor left under it (the HCHO pocket stays sealed)")
    p("lid_pin_z0", "floor_t - socket_depth + 0.05", "derived: the lid pin's foot, 0.05 over the socket's floor")
    p("lid_barb_zc", "lid_pin_z0 + lid_barb + 0.05", "derived: the lid pin barbs' tip, middle height")


def _barb_profile(xc: str, sign: int, r: str, barb: str, zc: str) -> list[tuple[str, str]]:
    """A barb's (x, -z) outline for an XZ sketch: a 45 deg lead-in under a 0.1 flat tip, a 45 deg return
    over it; on the +x side of the axis at xc (sign +1) or the -x side (-1)."""
    def x(d):
        return f"{xc} + {sign} * ({d})"
    return [(x(f"{r} - 0.4"), f"-({zc} - {barb} - 0.05)"), (x(r), f"-({zc} - {barb} - 0.05)"),
            (x(f"{r} + {barb}"), f"-({zc} - 0.05)"), (x(f"{r} + {barb}"), f"-({zc} + 0.05)"),
            (x(r), f"-({zc} + 0.05 + {barb})"), (x(f"{r} - 0.4"), f"-({zc} + 0.05 + {barb})")]


def _groove_profile(xc: str, sign: int, r: str, barb: str, zc: str) -> list[tuple[str, str]]:
    """The socket's undercut, (x, -z): clr_align round the barb's lead-in and tip; its upper face is the
    barb's return face (they touch: the detent)."""
    def x(d):
        return f"{xc} + {sign} * ({d})"
    top = f"{zc} + 0.05"
    return [(x(f"{r} - 0.1"), f"-(lid_pin_z0 - 0.05)"), (x(f"{r} + {barb} + clr_align"), f"-(lid_pin_z0 - 0.05)"),
            (x(f"{r} + {barb} + clr_align"), f"-({top} - clr_align)"), (x(f"{r} - 0.1"), f"-({top} + {barb} + 0.1)")]


def lid_pins(s: Script, holes: list[tuple[int, str, str]]) -> None:
    """`holes`: (number, x, y) of the lid's former screw posts (airq.SFA_SCREWS)."""
    r = "lid_pin_d / 2"
    for i, x, y in holes:
        s.cylinder(f"Lid pin {i}", [x, y, "lid_pin_z0"], "lid_pin_d", "floor_t + sfa_bt - lid_pin_z0 + 0.5",
                   operation="join", targets=["hcho_lid"])
        for sd, sign in (("R", 1), ("L", -1)):
            with s.sketch(f"Lid pin {i} barb {sd} profile", "XZ", offset=f"{y} - lid_barb_w / 2") as sk:
                sk.polyline(_barb_profile(x, sign, r, "lid_barb", "lid_barb_zc"))
            s.extrude(f"Lid pin {i} barb {sd}", f"Lid pin {i} barb {sd} profile", "lid_barb_w", operation="join", targets=["hcho_lid"])
        s.box(f"Lid pin {i} slot", [f"{x} - lid_slot_w / 2", f"{y} - lid_pin_d", "lid_pin_z0 - 0.5"],
              ["lid_slot_w", "2 * lid_pin_d", "floor_t + sfa_bt + lid_slot_up - lid_pin_z0 + 0.5"], operation="cut", targets=["hcho_lid"])
        s.cylinder(f"Lid socket {i}", [x, y, "floor_t - socket_depth"], "lid_pin_d + 2 * clr_align", "socket_depth + 0.5",
                   operation="cut", targets=["base_plate"])
        for sd, sign in (("R", 1), ("L", -1)):
            with s.sketch(f"Lid socket {i} groove {sd} profile", "XZ", offset=f"{y} - lid_barb_w / 2 - clr_align") as sk:
                sk.polyline(_groove_profile(x, sign, r, "lid_barb", "lid_barb_zc"))
            s.extrude(f"Lid socket {i} groove {sd}", f"Lid socket {i} groove {sd} profile", "lid_barb_w + 2 * clr_align",
                      operation="cut", targets=["base_plate"])


def lid_specs(v) -> dict:
    import math
    r, bore = v("lid_pin_d") / 2, v("lid_pin_d") / 2 + v("clr_align")
    delta = r + v("lid_barb") - bore                            # each leg's swing to pass the SFA40's hole and the bore
    t = (v("lid_pin_d") - v("lid_slot_w")) / 2
    L = v("floor_t + sfa_bt + lid_slot_up") - v("lid_barb_zc")
    b = 0.8 * v("lid_pin_d")                                    # a leg's width along y (a half round less the slot)
    pull = 2 * beam_k(b, t, L) * delta * math.tan(math.radians(45 + FRICTION_DEG))
    return {"t": t, "L": L, "delta": delta, "pull_n": pull, "socket_floor": v("floor_t - socket_depth")}


# The release key: a bar under the base with a prong into each front latch's cavity, behind the barb.
# Pushed up until the bar meets the floor (its stop), each prong's 45 deg face drives its barb's lead-in
# forward by key_push past where the barb rests, off the ledge. Modelled at that working position; it
# prints bar down, prongs up.


def key_params(s: Script) -> None:
    p = s.param
    p("key_push", "latch_barb - clr_align - latch_preload + 0.2", "release key: drives each barb this far forward from its rest (its engagement + 0.2)")
    p("key_t", 3.0, "release key bar's thickness")
    p("key_end", 4.0, "release key bar past each prong (a grip)")
    p("key_y0", "latch_y0 - latch_barb - 2.0", "release key bar's front edge")
    p("key_y1", "latch_yr + 3.0", "release key bar's back edge")
    p("key_top", "latch_zl - 0.2", "release key prongs' top, under the ledge")


def release_key(s: Script) -> None:
    s.box("Release key bar", ["-latch_x1 - key_end", "key_y0", "-key_t"], ["2 * (latch_x1 + key_end)", "key_y1 - key_y0", "key_t"],
          body="release_key")
    # the barb's lead-in at rest (sprung back latch_preload short of free), driven key_push further forward
    y_at = "latch_yb - latch_preload - key_push - latch_zb"        # the face's y at z = 0 (45 deg: y - z constant)
    for sd, side in (("R", 1), ("L", -1)):
        x0, x1 = _front(side)
        with s.sketch(f"Release key prong {sd} profile", "YZ", offset=f"{x0} + 0.1") as sk:
            sk.polyline([(y_at, "-snap_over / 2"), ("latch_yr - clr_align", "-snap_over / 2"), ("latch_yr - clr_align", "key_top"),
                         (f"{y_at} + key_top", "key_top")])
        s.extrude(f"Release key prong {sd}", f"Release key prong {sd} profile", f"({x1}) - ({x0}) - 0.2", operation="join",
                  targets=["release_key"])


def key_pairs(names: list[str]) -> list[list[str]]:
    """The key is modelled at work, its prongs driving the barbs (and their beams) forward: in the check
    it may share volume with the shell and its raised copies (its reach is key_specs' arithmetic)."""
    return [["release_key", n] for n in ["shell", *[n for n in names if n.startswith("shell_up_")]]]


def key_specs(v) -> dict:
    y_at = v("latch_yb - latch_preload - key_push - latch_zb")
    return {"push": v("key_push"), "prong_top": v("key_top"), "prong_back": v("latch_yr - clr_align"),
            "prong_front": y_at, "prong_x": (v("latch_x0") + v("latch_x1")) / 2}
