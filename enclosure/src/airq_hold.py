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
