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

CHECK_ZEROS = ("finger_preload",)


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
