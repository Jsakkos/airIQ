"""The airQ's holders, all grown from the base, and its air paths without seals (docs/superpowers/specs/
2026-12-20-airq-rework-design.md, "Holding the parts" and "Air without seals"; the lessons' rules 8-10).

- `sen66_cradle`: rigid feet, ribs a quarter of the module's height and more on both ends and the connector face
  (45 deg lead-ins on their tops), crush ribs squeezing in x (the base's layer plane), rigid port-face stops.
- `outlet_collar`: a block round the outlet on the plenum plate, its teardrop bore (a 45 deg roof to a short bridge)
  a small gap from the port face; `inlet_baffle`: a plate between the inlets and the collar, the same gap.
- `tongue_holder`: two rigid grooves the tongue slides forward into, 45 deg ceilings, crush ribs in x, lead-ins.
- `zone_wall_hold`: the zone wall is keyed by the standoffs' spigots and held down by the board over its pads.
- `board_hold`: pins at H1 and H2 with crush ribs (in the layer plane), 45 deg V-lips at the rear corners (the left
  on a post from the plenum plate through the zone wall, the right on the rear wall over the module's antenna strip).

Every function adds its own parameters. The tables (CRADLE_RIBS, PORT_STOPS, CRUSH, BOARD_HOLDERS, ZONE_WALL_KEYS)
name the features for the tests and the check."""
import math

import board_sources as B
import enclosure_common as C
import snapfit
from sclib import Script

BASE = "base"
ZW = "zone_wall"

CRADLE_RIBS = (
    # left end: crush ribs on the left rail's inner face
    {"name": "Cradle rib L1", "face": "left", "y": "sen_y0 + 3", "z1": "sen_z0 + cradle_h"},
    {"name": "Cradle rib L2", "face": "left", "y": "sen_y1 - 4", "z1": "sen_z0 + cradle_h"},
    # right end: free ribs with crush faces
    {"name": "Cradle rib R1", "face": "right", "y": "sen_y0 + 9", "z1": "sen_z0 + cradle_h"},
    {"name": "Cradle rib R2", "face": "right", "y": "sen_y1 - 4", "z1": "sen_z0 + cradle_h"},
    # connector face: set for the deepest module, left of the plug's cable and right of the plug
    {"name": "Cradle rib F1", "face": "front", "x0": "sen_x0 + 2", "x1": "sen_x0 + 2 + iwall",
     "y1": "sen_y0 - sen_d_tol - clr_align", "z1": "sen_z0 + cradle_h"},
    {"name": "Cradle rib F2", "face": "front", "x0": "sen_x1 - 4", "x1": "sen_x1 - 4 + iwall",
     "y1": "sen_y0 - sen_d_tol - clr_align", "z1": "sen_z0 + cradle_h"},
)
PORT_STOPS = ("Port stop L", "Port stop C", "Port stop E")
CRUSH = (
    {"name": "Cradle rib L1", "holds": "sen66", "axis": "x", "interference": "crush_i"},
    {"name": "Cradle rib L2", "holds": "sen66", "axis": "x", "interference": "crush_i"},
    {"name": "Cradle rib R1", "holds": "sen66", "axis": "x", "interference": "crush_i"},
    {"name": "Cradle rib R2", "holds": "sen66", "axis": "x", "interference": "crush_i"},
    {"name": "Tongue crush L", "holds": "tongue", "axis": "x", "interference": "crush_i"},
    {"name": "Tongue crush R", "holds": "tongue", "axis": "x", "interference": "crush_i"},
    {"name": "Board pin H1 crush", "holds": "board", "axis": "radial", "interference": "crush_i"},
    {"name": "Board pin H2 crush", "holds": "board", "axis": "radial", "interference": "crush_i"},
)
BOARD_HOLDERS = (
    {"name": "Board pin H1", "kind": "pin", "x": "h1_x", "y": "h1_y"},
    {"name": "Board pin H2", "kind": "pin", "x": "h2_x", "y": "h2_y"},
    {"name": "Board lip RL", "kind": "v-lip", "x": "board_x0", "y": "(plate_y0 + plate_y1) / 2"},
    {"name": "Board lip RR", "kind": "v-lip", "x": "(lip_rr_x0 + lip_rr_x1) / 2", "y": "ant_y1"},
    # the front-left end: no rigid part reaches it (the zone wall's slant, J3, D1-D4 and J7's FFC are there); the board's
    # stiffness and the pins hold it until the hood's locator (Task 6) is over it
    {"name": "Board front left", "kind": "stiffness", "edge": "front", "end": "left"},
)
ZONE_WALL_KEYS = ("Standoff H1 spigot", "Standoff H2 spigot", "Zone wall spigot seat H1", "Zone wall spigot seat H2",
                  "Zone wall pad H1", "Zone wall pad H2")


def turned(v, turns):
    """The vector v after the print turns [(axis, degrees), ...], applied in order (right-handed)."""
    x, y, z = v
    for axis, deg in turns:
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        if axis == "x":
            y, z = c * y - s * z, s * y + c * z
        elif axis == "y":
            x, z = c * x + s * z, -s * x + c * z
        else:
            x, y = c * x - s * y, s * x + c * y
    return (x, y, z)


def _xz(s: Script, name: str, y0: str, length: str, pts, operation="join", targets=(BASE,)):
    """An XZ profile (points (x, z) in the world) extruded along +y from y0 by `length`. SolidCraft's XZ sketch has its
    y axis along -z (coupons.py), so the points are given as (x, -z)."""
    with s.sketch(f"{name} profile", "XZ", offset=y0) as sk:
        sk.polyline([(x, f"-({z})") for x, z in pts])
    s.extrude(name, f"{name} profile", length, operation=operation, targets=list(targets))


def _yz(s: Script, name: str, x0: str, length: str, pts, operation="join", targets=(BASE,)):
    """A YZ profile (points (y, z)) extruded along +x from x0 by `length`."""
    with s.sketch(f"{name} profile", "YZ", offset=x0) as sk:
        sk.polyline(pts)
    s.extrude(name, f"{name} profile", length, operation=operation, targets=list(targets))


def sen66_cradle(s: Script) -> None:
    """The SEN66 stands on rigid feet (`sen_seat`, the retired foam's thickness, so sen_top is unchanged) in ribs
    `cradle_h` tall: two crush ribs on the left rail, two free ribs at the right end (both squeeze in x by `crush_i`),
    two ribs at the connector face set for the deepest module (sen_d_tol) clear of the plug and its cable. Every rib's
    module-facing top edge has a 45 deg lead-in (`rib_lead`; the left ribs' spans their whole stand-off)."""
    p = s.param
    p("sen_seat", "foam", "rigid feet under the SEN66: the retired foam's 1.0, so sen_top (C.add_sen66) holds")
    p("sen_z0", "floor_t + sen_seat", "derived: SEN66 bottom, on its feet")
    p("cradle_h", "max(0.25 * sen_up, 12.0)", "cradle ribs' height above the module's bottom (rule 9: >= a quarter of its 25.6)")
    p("rib_lead", 0.6, "45 deg lead-in on each cradle rib's module-facing top edge")
    p("crush_i", 0.15, "crush ribs' interference with the part they hold (squeezed within the base's layer plane)")
    p("rib_w", 1.0, "crush rib width along the module's face")
    p("foot_w", 2.0, "SEN66 feet: width (y) of each strip")
    for name, y in (("front", "sen_y0 + 1"), ("rear", "sen_y1 - 1 - foot_w")):
        s.box(f"Cradle foot {name}", ["sen_x0 + 1", y, "floor_t - 0.5"], ["sen_l - 2", "foot_w", "sen_seat + 0.5"],
              operation="join", targets=[BASE])
    z0, top = "floor_t - 0.5", "sen_z0 + cradle_h"
    for r in CRADLE_RIBS:
        if r["face"] == "left":            # from the rail's face (-tub_x) to crush_i into the module's end
            xi = "sen_x0 + crush_i"
            _xz(s, r["name"], f"{r['y']} - rib_w / 2", "rib_w",
                [("-tub_x - 0.1", z0), (xi, z0), (xi, f"{top} - (({xi}) + tub_x)"), ("-tub_x - 0.1", f"{top} + 0.1")])
        elif r["face"] == "right":
            xi, xo = "sen_x1 - crush_i", "sen_x1 + 3"
            _xz(s, r["name"], f"{r['y']} - iwall / 2", "iwall",
                [(xo, z0), (xi, z0), (xi, f"{top} - rib_lead"), (f"{xi} + rib_lead", top), (xo, top)])
        else:
            y1 = r["y1"]
            _yz(s, r["name"], r["x0"], "iwall",
                [(f"{y1} - 3", z0), (y1, z0), (y1, f"{top} - rib_lead"), (f"{y1} - rib_lead", top), (f"{y1} - 3", top)])


def outlet_collar(s: Script) -> None:
    """A block round the SEN66's outlet on the plenum plate's front face, from the floor to the zone wall's underside
    (the zone wall laps on it as on the plate), its front face `collar_gap` behind the port face; its bore
    (`collar_bore`, the old ring's 21.0) has a teardrop roof, 50 deg flanks to a `bore_bridge` flat, through the
    collar and the plate. Rigid stops stand proud of it to the port face's datum (sen_y1): either side of the bore and
    one just left of the inlets (out of their path), low."""
    p = s.param
    p("outlet_bore_d", "outlet_d + 0.5", "outlet bore: the port and 0.25 round it (the old ring's bore)")
    p("collar_bore", "outlet_bore_d", "collar bore (>= 21.0, 346 mm2: today's ring's area)")
    p("collar_wall", 1.2, "collar block's wall beside the bore")
    p("collar_od", "collar_bore + 2 * collar_wall", "derived: the collar block's width (x)")
    p("collar_gap", "clr_align", "collar's front face behind the port face (a small gap, no seal)")
    p("collar_y0", "sen_y1 + collar_gap", "derived: collar's front face")
    p("bore_bridge", 7.0, "bore roof's flat bridge (span, x)")
    p("bore_deg", 50, "bore roof's flanks from the horizontal (steeper than 45 deg, so the mesh check passes them)", unit="deg")
    p("bore_fx", "collar_bore / 2 * sin(bore_deg)", "derived: the flanks' tangent points on the circle: x from the centre")
    p("bore_fz", "collar_bore / 2 * cos(bore_deg)", "derived: the flanks' tangent points on the circle: z from the centre")
    p("bore_roof", "bore_fz + (bore_fx - bore_bridge / 2) * tan(bore_deg)", "derived: the roof's flat above the bore's centre")
    s.box("Outlet collar", ["outlet_x - collar_od / 2", "collar_y0", "floor_t - 0.5"],
          ["collar_od", "plate_y0 - collar_y0 + 0.5", "zw_z0 - floor_t + 0.5"], operation="join", targets=[BASE])
    s.cylinder("Outlet bore", ["outlet_x", "collar_y0 - 1", "outlet_z"], "collar_bore", "plate_y1 - collar_y0 + 2", axis="Y",
               operation="cut", targets=[BASE])
    _xz(s, "Outlet bore roof", "collar_y0 - 1", "plate_y1 - collar_y0 + 2",
        [("outlet_x - bore_fx", "outlet_z + bore_fz"), ("outlet_x - bore_bridge / 2", "outlet_z + bore_roof"),
         ("outlet_x + bore_bridge / 2", "outlet_z + bore_roof"), ("outlet_x + bore_fx", "outlet_z + bore_fz"),
         ("outlet_x", "outlet_z")], operation="cut")
    p("stop_w", 1.2, "port-face stops' width (x)")
    for name, x, z1 in (("Port stop L", "outlet_x - collar_od / 2", "zw_z0 - 1"),
                        ("Port stop C", "outlet_x + collar_od / 2 - stop_w", "zw_z0 - 1"),
                        ("Port stop E", "inlet_x0 - 1.0 - stop_w", "sen_z0 + 6")):
        s.box(name, [x, "sen_y1", "floor_t - 0.5"], ["stop_w", "plate_y0 - sen_y1 + 0.5", f"{z1} - floor_t + 0.5"],
              operation="join", targets=[BASE])


def inlet_baffle(s: Script) -> None:
    """A plate on the plenum plate between the collar and the inlets, from the floor to the zone wall's underside, its
    front edge `baffle_gap` from the port face: the inlets draw from the sensor zone, not from the outlet's air."""
    p = s.param
    p("baffle_gap", "clr_align", "inlet baffle's front edge behind the port face (a small gap, no wiper)")
    p("baffle_x0", "outlet_x + collar_od / 2 + 1.0", "inlet baffle's left face, right of the collar")
    s.box("Inlet baffle", ["baffle_x0", "sen_y1 + baffle_gap", "floor_t - 0.5"],
          ["iwall", "plate_y0 - sen_y1 - baffle_gap + 0.5", "zw_z0 - floor_t + 0.5"], operation="join", targets=[BASE])


def tongue_holder(s: Script) -> None:
    """Two rigid grooves on blocks grown from the floor take the tongue's ends (it slides forward into them, VEML7700
    first): a floor ledge under it, a 45 deg ceiling over its top corner (`clr_align` over it, so it can't lift
    without pressing the corner into the slope), a crush rib on each back wall (in x), a lead-in at each groove's open
    rear end. The right groove is closed at its front end (the stop); the left one stays off the VEML7700's corner."""
    p = s.param
    p("tongue_x0", "tongue_x1 - tongue_w", "derived: tongue's left end")
    p("tongue_e", 0.8, "tongue's ends in the grooves: engagement (x)")
    p("tongue_lead", 0.6, "45 deg lead-in at the grooves' open rear ends")
    p("groove_l", 6.0, "groove length (y)")
    p("tongue_run_y0", "wall + 4.4", "the tongue's Qwiic cable's run along the floor: its front edge (in front of the left groove)")
    p("tg_zf", "tongue_z0", "derived: groove floor (the tongue's underside)")
    p("tg_zt", "tongue_z0 + tongue_t", "derived: tongue's top")
    p("tg_slope", 1.2, "groove ceilings' rise per run toward the tongue (50 deg: steeper than 45, so the mesh check passes them)", unit="")
    p("tg_zc", "tg_zt + (tongue_e + clr_align) * tg_slope", "derived: the ceiling's tip underside, over the tongue's end")
    p("tg_ztop", "tg_zc + 1.0", "derived: groove blocks' top")
    for side, xe, sg, y0 in (("R", "tongue_x1", 1, "tongue_y0"), ("L", "tongue_x0", -1, "tongue_y0 + 3")):
        x = lambda d: f"{xe} + {sg} * ({d})"   # noqa: E731
        xi, xw, xo = x("-tongue_e"), x("clr_align"), x("2.5")
        _xz(s, f"Tongue groove {side}", y0, "groove_l",
            [(xi, "floor_t - 0.5"), (xo, "floor_t - 0.5"), (xo, "tg_ztop"), (xi, "tg_ztop"),
             (xi, "tg_zc"), (xw, "tg_zt"), (xw, "tg_zf"), (xi, "tg_zf")] if sg > 0 else
            [(xo, "floor_t - 0.5"), (xi, "floor_t - 0.5"), (xi, "tg_zf"), (xw, "tg_zf"), (xw, "tg_zt"),
             (xi, "tg_zc"), (xi, "tg_ztop"), (xo, "tg_ztop")])
        # crush rib on the back wall, at the groove's middle, over the tongue's thickness
        x_lo = x("-crush_i") if sg > 0 else xw         # from crush_i inside the tongue's end to the back wall
        s.box(f"Tongue crush {side}", [x_lo, f"{y0} + groove_l / 2 - rib_w / 2", "tg_zf"], ["clr_align + crush_i", "rib_w", "tongue_t"],
              operation="join", targets=[BASE])
        # the open rear end's lead-in: 45 deg flares on the ceiling and the floor
        ye = f"{y0} + groove_l"
        x_cut = f"{xi} - 0.05" if sg > 0 else xw       # ends at the back wall: no step into it
        _yz(s, f"Tongue groove {side} lead-in", x_cut, "tongue_e + clr_align + 0.05",
            [(f"{ye} + 0.1", "tg_zt - 0.01"), (f"{ye} + 0.1", "tg_zt + tongue_lead + 0.1"), (f"{ye} - tongue_lead", "tg_zt - 0.01")],
            operation="cut")
        _yz(s, f"Tongue groove {side} floor lead-in", x_cut, "tongue_e + clr_align + 0.05",
            [(f"{ye} + 0.1", "tg_zf + 0.01"), (f"{ye} - tongue_lead", "tg_zf + 0.01"), (f"{ye} + 0.1", "tg_zf - tongue_lead - 0.1")],
            operation="cut")
    s.box("Tongue stop", ["tongue_x1 - tongue_e", "tongue_y0 - clr_align - stop_w", "floor_t - 0.5"],
          ["tongue_e + 2.5", "stop_w", "tg_zt - floor_t + 0.5"], operation="join", targets=[BASE])     # under the intake's air


def zone_wall_hold(s: Script) -> None:
    """The zone wall's keys are the standoffs' spigots in its seats (x and y, clr_align); the board over its pads holds
    it down. Its ledge's front closes to clr_align from the lip's inner face (`ledge_y0`): the zone seal is gone."""
    s.param("ledge_y0", "wall + clr_align", "zone wall ledge's front face: clr_align behind the lip's inner face (no seal)")


def board_hold(s: Script) -> None:
    """Pins from the standoffs' spigots up through the zone wall's pads and the board's H1 and H2 (`pin_d`), each with
    two crush ribs from the spigot's top (no overhang) over the board's thickness (H1's in x, H2's in y: in the layer plane), a stepped tip. Two rigid
    45 deg V-lips hold the rear corners down with `lip_gap_r` (clr_align and the board's bow) of play: the left on a
    post from the plenum plate beside the board's left edge (behind J4's plug), the right on the rear wall over the
    module's antenna strip, which overhangs the board's rear edge (plastic only there: interface.yaml antenna). The
    board goes in tilted, its rear corners into the V's, and swings down onto the pins."""
    p = s.param
    holes = B.MAIN["mounting_holes"]
    ant = B.MAIN["antenna"]
    p("hole_d", holes["diameter"], "board mounting hole diameter (interface.yaml)")
    p("pin_d", "hole_d - 2 * clr_align", "board pins' diameter")
    p("pin_top", "board_z0 + board_t + 0.6", "board pins' top: through the board, the last 0.4 stepped in as a lead-in")
    p("pin_tip", 0.5, "board pins' stepped tip (0.3 narrower each side): their lead-in into the holes")
    p("pin_rib_w", 0.6, "board pins' crush ribs: width")
    p("pin_rib_r", "sqrt(hole_d * hole_d / 4 - pin_rib_w * pin_rib_w / 4)", "derived: the ribs' flat tips reach the hole's wall at their corners (at crush_i 0)")
    p("board_bow", 0.45, "the board's bow the holders take (lesson 8)")
    p("lip_gap_r", "clr_align + board_bow", "the rear V-lips' play over the part they hold: clr_align and the bow")
    p("lip_grip", 0.5, "the V-lips' reach past the edge they hold")
    p("lip_t", 1.2, "the V-lips' thickness over their slope")
    for name, (x, y) in C.HOLES:
        s.cylinder(f"Board pin {name}", [x, y, "zw_z0"], "pin_d", "pin_top - 0.4 - zw_z0", operation="join", targets=[BASE])
        s.cylinder(f"Board pin {name} tip", [x, y, "pin_top - pin_tip"], "pin_d - 0.6", "pin_tip", operation="join", targets=[BASE])
        for sgn, tag in ((1, "+"), (-1, "-")):
            if name == "H1":
                org = [f"{x} + ({sgn}) * (pin_d / 2 - 0.1)" if sgn > 0 else f"{x} - pin_rib_r - crush_i", f"{y} - pin_rib_w / 2",
                       "zw_z0 + spigot_h - 0.1"]
                size = ["pin_rib_r + crush_i - pin_d / 2 + 0.1", "pin_rib_w", "board_z0 + board_t - zw_z0 - spigot_h + 0.1"]
            else:
                org = [f"{x} - pin_rib_w / 2", f"{y} + pin_d / 2 - 0.1" if sgn > 0 else f"{y} - pin_rib_r - crush_i", "zw_z0 + spigot_h - 0.1"]
                size = ["pin_rib_w", "pin_rib_r + crush_i - pin_d / 2 + 0.1", "board_z0 + board_t - zw_z0 - spigot_h + 0.1"]
            s.box(f"Board pin {name} crush {tag}", org, size, operation="join", targets=[BASE])
        s.cylinder(f"Zone wall pin bore {name}", [x, y, "zw_z0 - 1"], "hole_d + 2 * crush_i + 2 * clr_align", "board_z0 - zw_z0 + 2",
                   operation="cut", targets=[ZW])
    # rear-left: a post from the plenum plate's top beside the board's left edge, its V-lip over the edge (XZ profile)
    p("lip_rl_x1", "board_x0 - clr_align", "derived: the rear-left post's face, beside the board's left edge")
    p("lip_rl_z", "board_z0 + board_t + lip_gap_r - clr_align", "derived: the rear-left V's lowest point, at the post's face")
    _xz(s, "Board lip RL", "plate_y0", "iwall",
        [("lip_rl_x1 - iwall", "zw_z0 - 0.5"), ("lip_rl_x1", "zw_z0 - 0.5"), ("lip_rl_x1", "lip_rl_z"),
         ("board_x0 + lip_grip", "lip_rl_z + clr_align + lip_grip"), ("board_x0 + lip_grip", "lip_rl_z + clr_align + lip_grip + lip_t"),
         ("lip_rl_x1 - iwall", "lip_rl_z + clr_align + lip_grip + lip_t")])
    s.box("Zone wall post slot RL", ["lip_rl_x1 - iwall - clr_align", "plate_y0 - clr_align", "zw_z0 - 1"],
          ["iwall + 2 * clr_align", "iwall + 2 * clr_align", "zone_t + 2"], operation="cut", targets=[ZW])
    # rear-right: the rear wall's V-lip over the antenna strip's rear edge (YZ profile)
    p("ant_y1", f"board_y0 + board_d + {ant['overhang']}", "derived: the module's antenna strip's rear edge (interface.yaml)")
    p("ant_top", "board_z0 + board_t + 0.8", "the antenna strip's top: the module's 0.8 PCB on the board (ESP32-C6-WROOM-1); to confirm")
    p("lip_rr_x0", "board_x0 + board_w - 7.0", "rear-right V-lip's left end, over the antenna strip")
    p("lip_rr_x1", f"board_x0 + {ant['module_body'][1][0]} - 0.3", "rear-right V-lip's right end, inside the module's end")
    p("lip_rr_z", "ant_top + lip_gap_r - (D - wall - ant_y1)", "derived: the rear-right V's lowest point, at the rear wall")
    yw = "D - wall"
    _yz(s, "Board lip RR", "lip_rr_x0", "lip_rr_x1 - lip_rr_x0",
        [(f"{yw} + 0.5", "lip_rr_z"), (yw, "lip_rr_z"), ("ant_y1 - lip_grip", f"lip_rr_z + {yw} - ant_y1 + lip_grip"),
         ("ant_y1 - lip_grip", f"lip_rr_z + {yw} - ant_y1 + lip_grip + lip_t"), (f"{yw} + 0.5", f"lip_rr_z + {yw} - ant_y1 + lip_grip + lip_t")])


def board_corner_lift(v) -> float:
    """The front-left corner's rise, with the rear-right corner held down, when the board turns about the line through
    its pins until its rear-right corner lands on the zone wall (zone_gap under it): the rigid bound short of the
    pins' friction."""
    h1, h2 = (v("h1_x"), v("h1_y")), (v("h2_x"), v("h2_y"))
    fl = (v("board_x0"), v("board_y0"))
    rr = (v("board_x0 + board_w"), v("board_y0 + board_d"))
    dx, dy = h2[0] - h1[0], h2[1] - h1[1]
    n = (-dy / math.hypot(dx, dy), dx / math.hypot(dx, dy))
    d = lambda q: abs((q[0] - h1[0]) * n[0] + (q[1] - h1[1]) * n[1])   # noqa: E731
    return v("zone_gap") * d(fl) / d(rr)


# --- The hood's lock snaps and its location (Task 6) ------------------------------------------------------------------
# Each snap is a beam cut out of a side wall by a U of slots, running along the face's slope (horizontal in the hood's
# face-down print, so it bends within the layers) and flexing in x. In that print the beam's upper-front long edge faces
# the plate: its slot's roof is the beam's underside, so the tip stays joined to the wall for its first web_h of print
# height (a web the builder breaks with one push before the first fit) and the underside prints as a bridge from the
# root to the web. The catch at the tip (the beam's low end) is shaped in the beam's frame: its ends square to the slope,
# its hold face level, its entry face a 45 deg lead-in, its print-down side bevelled 45 deg. It seats under a ledge cut in
# the rail, and a closed pocket in the rail, open only to the base's underside, takes a 2-3 mm flat screwdriver that
# pushes up on the lead-in and cams the catch free.

SNAPS = [{"side": side, "n": n, "y": f"snap_y{n}"} for side in ("L", "R") for n in (1, 2)]


def _snap_pt(y: str, s_: str, u: str) -> tuple[str, str]:
    """World (y, z) of the point s along the beam (from its tip, up the slope) and u across it (toward +w, back and
    down), for the snap whose tip end is centred at (y, snap_z0)."""
    return f"{y} + ({s_}) * sin_t + ({u}) * cos_t", f"snap_z0 + ({s_}) * cos_t - ({u}) * sin_t"


def snap_params(s: Script) -> None:
    p = s.param
    p("snap_arm", 9.5, "hood snap: the beam's length along the slope, root to tip (strain 1.5 wall lock_d / L^2 = 1.94 %; with slot_g its underside's print bridge is 10)")
    p("snap_w", 4.0, "hood snap: the beam's width across, in the side wall")
    p("slot_g", 0.5, "hood snap: the slots that free the beam")
    p("web_h", 0.3, "hood snap: the print web at the tip (the beam's first print layers stay joined there; broken before use)")
    p("lock_d", 0.65, "hood snap: the catch stands this far inside the side wall's inner face (it holds by lock_d - clr_remove)")
    p("lock_h", 1.0, "hood snap: the catch's straight face below its hold face, before the 45 deg lead-in")
    p("lock_play", "clr_align", "hood snap: the ledge stands this far over the catch's hold face with the hood down")
    p("snap_z0", 12.0, "hood snap: the tip end's centre height (its lowest slot clears grille_min_z)")
    p("snap_hold_z", "snap_z0 + snap_w / 2 * sin_t + 1.5", "hood snap: the catch's hold face (level)")
    p("snap_y1", 20.0, "hood snap 1: the tip end's centre, y (the rail is zw_z0 high here)")
    p("snap_y2", 40.0, "hood snap 2: the tip end's centre, y (clear of the plenum plate)")
    p("catch_s0", "(snap_hold_z - snap_z0 - snap_w / 2 * sin_t) / cos_t", "derived: the hold face's front end, along the beam")
    p("catch_s1", "(snap_hold_z - snap_z0 + snap_w / 2 * sin_t) / cos_t", "derived: the hold face's rear end, along the beam")
    p("catch_dy0", "snap_w / 2 * cos_t", "derived: the catch's front, in front of the tip's centre (y)")
    p("catch_dy1", "catch_s1 * sin_t + snap_w / 2 * cos_t", "derived: the catch's rear, behind the tip's centre (y)")
    p("ledge_span", "catch_dy0 + catch_dy1 + 2 * clr_snap", "derived: the rail's ledge over the catch: its bridge (y)")
    p("snap_bridge", "snap_arm + slot_g", "derived: the beam's underside in the print: its bridge, root to the tip's web")
    p("release_w", 3.2, "release pocket: along y (a 2-3 mm flat screwdriver's blade)")
    p("rail_skin", 0.6, "release pocket: the rail's skin left inside it (the sensor zone's tub stays closed)")
    p("release_t", "inner_x - tub_x - rail_skin", "derived: release pocket across, x (from the rail's skin to the side wall's inner face)")
    p("release_dy", "(catch_s0 + catch_s1) / 2 * sin_t", "derived: the release pocket's centre behind the tip's centre (the hold face's middle)")


def catch_profile(v, side: str) -> list[tuple[float, float]]:
    """The catch's section (x, z): the hold face's inner and outer ends, the straight face's foot, the lead-in's foot on
    the side wall's inner face."""
    sg = 1.0 if side == "R" else -1.0
    xi, xw = sg * (v("inner_x") - v("lock_d")), sg * v("inner_x")
    zh = v("snap_hold_z")
    return [(xw, zh), (xi, zh), (xi, zh - v("lock_h")), (xw, zh - v("lock_h") - v("lock_d"))]


def release_pockets(v) -> list[tuple[float, float, float, float, float, float]]:
    """Each snap's release pocket (x0, y0, z0, x1, y1, z1), in SNAPS order."""
    out = []
    for sn in SNAPS:
        sg = 1.0 if sn["side"] == "R" else -1.0
        yc = v(sn["y"]) + v("release_dy")
        xa, xb = sg * (v("tub_x") + v("rail_skin")), sg * v("inner_x")
        out.append((min(xa, xb), yc - v("release_w") / 2, -v("form_over"), max(xa, xb), yc + v("release_w") / 2,
                    v("snap_hold_z + lock_play")))
    return out


def snap_specs(v) -> dict:
    """hood_base.lock_snap_specs' sums for this beam (reproduced: that file stays as it is): a PETG cantilever snap_w
    wide, wall thick, snap_arm long, deflected d = lock_d (the catch's full stand, past the ledge's edge by
    clr_remove: enough to free it). strain = 1.5 t d / L^2; hold = TAU_PETG * hold face length * (lock_d - clr_remove)
    (the catch's engaged lip sheared); push = 2 k d (1 + mu) / (1 - mu) per snap, k = 3 E I / L^3, I = b t^3 / 12.
    Released through its pocket: the blade lifts the lead-in, which moves the tip out by the lead-in's run, lock_d."""
    import hood_base
    b, L, t, d = v("snap_w"), v("snap_arm"), v("wall"), v("lock_d")
    k = 3.0 * snapfit.E_PETG * (b * t ** 3 / 12.0) / L ** 3
    mu = math.tan(math.radians(snapfit.FRICTION_DEG))
    strain = 1.5 * t * d / L ** 2
    hold_len = (v("catch_s1") - v("catch_s0")) * v("sin_t") + v("snap_w") * v("cos_t")   # the level hold face's length
    return {"strain": strain, "k_n_per_mm": k, "hold_N": hood_base.TAU_PETG * hold_len * v("lock_d - clr_remove"),
            "push_N": 2.0 * k * d * (1.0 + mu) / (1.0 - mu), "release_travel": d, "release_strain": strain,
            "release_ok": strain <= snapfit.STRAIN_MAX and v("lock_d") > v("lock_d - clr_remove")}


def hood_snaps(s: Script) -> None:
    """The snaps in the shell's side walls, the catches, and the ledges and release pockets in the base's rails."""
    snap_params(s)
    v = s.v
    hw, L, g = "snap_w / 2", "snap_arm", "slot_g"
    for sn in SNAPS:
        side, Y = sn["side"], sn["y"]
        tag = f"Hood snap {side}{sn['n']}"
        xo = "inner_x - 0.1" if side == "R" else "-W / 2 - 0.1"          # through the side wall, toward +x
        P = lambda s_, u: _snap_pt(Y, s_, u)                                # noqa: E731
        with s.sketch(f"{tag} slot profile", "YZ", offset=xo) as sk:       # the top slot and the tip's, short of the web
            sk.polyline([P(f"-{g}", f"-{hw} + web_h"), P("0", f"-{hw} + web_h"), P("0", hw), P(L, hw),
                         P(L, f"{hw} + {g}"), P(f"-{g}", f"{hw} + {g}")])
        s.extrude(f"{tag} slot", f"{tag} slot profile", "wall + 0.2", operation="cut", targets=["shell"])
        with s.sketch(f"{tag} under slot profile", "YZ", offset=xo) as sk:  # the slot under the beam in the print
            sk.polyline([P(f"-{g}", f"-{hw} - {g}"), P(L, f"-{hw} - {g}"), P(L, f"-{hw}"), P(f"-{g}", f"-{hw}")])
        s.extrude(f"{tag} under slot", f"{tag} under slot profile", "wall + 0.2", operation="cut", targets=["shell"])
        # the catch: the beam's end below the hold face, standing lock_d inside the wall
        xc = "inner_x - lock_d" if side == "R" else "-inner_x - 0.1"
        with s.sketch(f"{tag} catch profile", "YZ", offset=xc) as sk:
            sk.polyline([P("0", f"-{hw}"), P("0", hw), P("catch_s1", hw), P("catch_s0", f"-{hw}")])
        s.extrude(f"{tag} catch", f"{tag} catch profile", "lock_d + 0.1", operation="join", targets=["shell"])
        sg = "" if side == "R" else "-"
        lo = "snap_z0 - snap_w - 1"
        pts = [(f"{sg}(inner_x - lock_d - 0.1)", "snap_hold_z - lock_h + 0.1"), (f"{sg}inner_x", "snap_hold_z - lock_h - lock_d"),
               (f"{sg}inner_x", lo), (f"{sg}(inner_x - lock_d - 0.1)", lo)]
        _xz(s, f"{tag} lead-in", f"{Y} - catch_dy0 - 1", "catch_dy0 + catch_dy1 + 2", pts, operation="cut", targets=("shell",))
        # the catch's print-down side (its upper front edge), bevelled 45 deg in the plane square to the beam
        plane = {"origin": [0, 0, 0], "x_dir": [1, 0, 0], "y_dir": [0, v("cos_t"), -v("sin_t")]}
        u0 = f"{Y} * cos_t - snap_z0 * sin_t - {hw}"                        # the beam's upper front edge, in the plane's y
        xw = "inner_x" if side == "R" else "-inner_x"
        xi = "inner_x - lock_d - 0.1" if side == "R" else "-inner_x + lock_d + 0.1"
        with s.sketch(f"{tag} catch bevel profile", plane, offset=f"{Y} * sin_t + snap_z0 * cos_t - 1") as sk:
            sk.polyline([(xw, u0), (xi, f"{u0} + lock_d + 0.1"), (xi, f"{u0} - 1"), (xw, f"{u0} - 1")])
        s.extrude(f"{tag} catch bevel", f"{tag} catch bevel profile", "catch_s1 + 2", operation="cut", targets=["shell"])
        # the base: the ledge (a notch in the rail's outer face over the catch) and the release pocket under it
        xn = "inner_x - lock_d - clr_snap" if side == "R" else "-(tub_x + iwall) - 0.1"
        s.box(f"{tag} ledge", [xn, f"{Y} - catch_dy0 - clr_snap", "snap_hold_z - lock_h - lock_d - clr_snap"],
              ["tub_x + iwall + 0.1 - (inner_x - lock_d - clr_snap)", "ledge_span", "lock_h + lock_d + clr_snap + lock_play"],
              operation="cut", targets=[BASE])
        xr = "tub_x + rail_skin" if side == "R" else "-inner_x"
        s.box(f"{tag} release pocket", [xr, f"{Y} + release_dy - release_w / 2", "-form_over"],
              ["release_t", "release_w", "snap_hold_z + lock_play + form_over"], operation="cut", targets=[BASE])


def springs(v) -> dict[str, dict]:
    """SPRINGS entries for the snaps: part, the beam's axis (design frame), t, deflection, L."""
    return {f"hood snap {sn['side']}{sn['n']}": {"part": "shell", "axis": (0.0, v("sin_t"), v("cos_t")), "flex": (1.0, 0.0, 0.0),
                                                   "t": v("wall"), "delta": v("lock_d"), "L": v("snap_arm")} for sn in SNAPS}


def side_lips(s: Script) -> None:
    """The side walls' feet: each sits between the rail (inside, clr_remove) and an outer lip on the base's floor edge
    (outside, clr_remove), the wall's foot rebated on its outer face to hood_foot_t. Rigid: the joint takes racking
    without the snaps."""
    p = s.param
    p("side_lip_h", 1.2, "the base's outer lip under each side wall: its height over the floor")
    p("side_lip_t", 0.8, "the base's outer lip: its thickness (two lines)")
    p("hood_foot_t", "wall - side_lip_t - clr_remove", "derived: the side wall's foot inside the lip")
    for side, xl, xr in (("R", "W / 2 - side_lip_t", "inner_x + hood_foot_t"), ("L", "-W / 2", "-W / 2 - form_over")):
        s.box(f"Side lip {side}", [xl, "wrap_d", "floor_t - 0.5"], ["side_lip_t", "D - 2 * wrap_d", "side_lip_h + 0.5"],
              operation="join", targets=[BASE])
        s.box(f"Hood foot rebate {side}", [xr, "hood_wall_y0 - form_over", "floor_t - form_over"],
              ["W / 2 + form_over - inner_x - hood_foot_t", "hood_wall_y1 - hood_wall_y0 + 2 * form_over", "side_lip_h + clr_remove + form_over"],
              operation="cut", targets=["shell"])
