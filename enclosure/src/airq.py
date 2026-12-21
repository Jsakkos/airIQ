"""airq: the airQ enclosure with the e-ink screen, fastener-free (docs/superpowers/specs/2026-12-20-airq-rework-design.md).

The only airQ build since 2026-12-20: no screw, insert, foam, TPU or SFA40. The binding rules are the mini B prints'
lessons (docs/superpowers/specs/2026-12-20-enclosure-lessons.md).

Layout (README "Layout studies", "airQ enclosure"): the envelope is 95 x 55 x 51, a 15 mm vertical lower lip with the
30 deg screen face above it; the board lies horizontal above the standing SEN66 (port face to the rear, inlet end on
the user's right), the black zone wall between. The SEN66 blows straight back through the plenum plate into the
outlet plenum behind it and out of the rear band; its inlets draw from the sensor zone, fed by the intake band.

Shared construction: `enclosure_common` and `airq_face`, called only where their geometry stays and with the
arguments the retired `airq_mini` also uses (it is still the layout source `shape_layout` reads, so those functions
must not change). The base, its rails, the standoffs and the zone wall are built here (they differ from the mini's).

Bodies (printed): shell (the hood: face, top, sides; avocado), dot (the button's black inlay, co-printed with the
shell), base (floor, lip, rear wall, the sensor tub and every holder; avocado), zone_wall (black), light_guide
(clear), led_mask and gap_stop (light stops).
"""
from __future__ import annotations

from dataclasses import replace

import airq_face as F
import airq_form as A
import airq_hold as H
import board_sources as B
import enclosure_common as C
import layout_study as L
import ref_epd
import ref_fpc_adapter
import ref_sen66
from sclib import Script

zt = C.zt          # depth-t point on the slope (enclosure_common)
DESIGN = "airq"
OUTPUT = "airq.sc"
BASE = "base"      # the base's body name (the shared functions call theirs base_plate; the airQ builds its own)

# one export per printed body, each turned into its print orientation (README "Print and assembly guide (airQ)").
# Per part: `turns` are (axis, degrees) about the world origin, in order; `ref` names the body whose bottom sets the bed
# height (a part printed in the same job as another keeps their relative place). Only z is moved.
PRINT_PARTS = {
    "shell": {"turns": [("x", 120)]},                      # the 30 deg face down (tilt_deg from vertical)
    "dot": {"turns": [("x", 120)], "ref": "shell"},        # same job as the shell: the black inlay
    "base": {"turns": []},                                 # floor down, as designed
    "zone_wall": {"turns": [("y", 90)]},                   # standing on its right end
    "light_guide": {"turns": [("x", 30)]},                 # standing on its tongue, s up: the legs are columns (Task 7)
    "led_mask": {"turns": [("y", 90)]},                    # black, on its +x end: its profile on the plate
    "gap_stop": {"turns": [("y", 90)]},
    "adapter_keeper": {"turns": [("x", 120)]},             # black, on its pad face (the shell's turn: -t down)
}
EXPORTS = [f"export/airq-{part}.{ext}" for part in PRINT_PARTS for ext in ("3mf", "step")]

# R22: the study's lip layout, rounded: lip 15 fits D 55 (needs 54.62); the face needs H 50.1 in
# the study plus about 1 mm for the zone wall's ledge between the intake and the LED slot -> H 51
# 3b-1: the LED slot is 0.9 high and 0.3 higher (its lower edge): the wall under it must be >= 1.2 of opaque path to the crease
# Springs (Global Constraints: {part, axis (design frame), t, delta, L}); the hood's snaps join them (Task 6).
SPRINGS: dict[str, dict] = {}
# the hex bands as cut (airq_form.hole_bands, filled by build()): {kind: {"open", "blind", "area", "holes", ...}}
BANDS: dict[str, dict] = {}
# no slack bay inside: the USB-C cable stays outside the case, in the rear wall's channel; the cables inside are bought
# to their routes' lengths (README), so no spare length needs a place (spec 'USB-C and its cable')
SLACK_BAY = None
SLACK_BAY_REASON = ("none: the USB-C cable runs outside the case, down the rear wall's channel to the shelf, and the cables "
                    "inside are bought to their drawn routes' lengths, so no spare cable needs a place inside")
# Every bridge in a part's print, and its span (an expression, <= 10 mm), as mini B's.
PRINT_BRIDGES = {"outlet bore roof": "bore_bridge", "USB-C well roof": "well_bridge", "USB-C well floor": "D - wall - tower_y0",
                 "hood snap ledge": "ledge_span", "hood snap underside": "snap_bridge", "hood snap slot roof": "snap_bridge",
                 "dot recess floor": "dot_d", "zone wall post slot roof": "iwall + 2 * clr_align",
                 "plug room roof": "plug_room_z1 - plug_room_z0"}
# a bridge whose edge carries a visible round: the round's lower part hangs with the bridge (its height at most this)
PRINT_BRIDGE_ROUNDS = {"USB-C well roof": "usb_round"}
# Round holes whose axes lie level in their part's print, and their diameters (<= HOLE_LEVEL_MAX): each one's top is an
# arc the printer bridges, its chord the hole's diameter (as mini B's band holes in its walls)
HOLE_LEVEL_MAX = 3.5
PRINT_HOLES = {"intake front holes": "band_d", "intake side holes": "band_d", "outlet holes": "band_d", "exhaust holes": "band_d",
               "rail holes": "rail_hole_d", "light-sensor window": "lsw_d",
               "zone wall pin bores": "hole_d + 2 * crush_i + 2 * clr_align", "zone wall spigot seats": "spigot_d + 2 * clr_align"}
# 45 deg cones: their mesh facets read up to this much flatter (the tessellation of a curved bevel; print_rules'
# ANGLE_TOL is for planes)
PRINT_CONES = {"base bed bevel corners": "reveal"}
CONE_TESSELLATION_DEG = 2.5
# nothing is left unsloped (Task 9)
PRINT_UNSLOPED: dict = {}
# Filaments (Global Constraints): avocado PETG Matte, matte black PETG, clear PETG; no white.
COLOURS = {"shell": "avocado", "dot": "black", "base": "avocado", "zone_wall": "black", "light_guide": "clear",
           "led_mask": "black", "gap_stop": "black", "adapter_keeper": "black"}
# Task 7: the light stops are black PETG prints of the foam's profiles (airq_face.foam_stops), stuck on the panel's
# back by the light guide's 0.2 adhesive pad as the foam was ("pad"), not grown from the zone wall: the FFC's layer C
# (x -16.7..14, behind the guide) comes down with the hood and goes up with it on the service lift through gap_stop's
# place, so gap_stop rides with the shell; led_mask goes the same way (on the zone wall it would need a post and
# would hang its +x end in the zone wall's print).
LIGHT_STOP_MODE = "pad"
LIGHT_STOPS = ("led_mask", "gap_stop")
# Chamfers on the shell or the base that are not visible edges, and why.
HIDDEN_CHAMFERS = {
    "Face plate bevel": "the 45 deg plate facet under the face's side rounds ('Face rim fillet'), at the plate (lesson 3)",
    "Window bevel": "the 45 deg plate facet under the window's round ('Window round'), at the plate (lesson 3)",
    "Base bed bevel": "the base's bottom perimeter on the plate (mini B's reveal), under the case",
}
MODEL = replace(L.AIRQ, lip=15.0, H=51.0, D=55.0, led_slot_h=0.9)

def print_named(v) -> dict[str, dict[str, list[tuple[list[float], list[float]]]]]:
    """{part: {name: [(min xyz, max xyz) in the design frame]}}: where each PRINT_BRIDGES, PRINT_HOLES and PRINT_CONES
    entry lies, from the same parameters as the features (the overhang check of the exports reads them)."""
    lay = A.band_layout(v)
    r, rr, D, wall, W = v("band_d") / 2, v("rail_hole_d") / 2, v("D"), v("wall"), v("W")

    def along_y(x, z, y0, y1, rad):
        return [x - rad, y0, z - rad], [x + rad, y1, z + rad]

    def along_x(y, z, x0, x1, rad):
        return [x0, y - rad, z - rad], [x1, y + rad, z + rad]

    def along_z(x, y, z0, z1, rad):
        return [x - rad, y - rad, z0], [x + rad, y + rad, z1]

    def flat(x0, y0, x1, y1, z):
        return [x0, y0, z], [x1, y1, z]

    def mirrored(box, side):
        (x0, y0, z0), (x1, y1, z1) = box
        return box if side == "R" else ([-x1, y0, z0], [-x0, y1, z1])

    snaps = H.SNAPS
    ledges, beams = [], []
    for sn in snaps:
        y = v(sn["y"])
        ledges.append(mirrored(flat(v("tub_x + rail_skin"), y - v("catch_dy0 + clr_snap"), v("tub_x + iwall"),
                                    y - v("catch_dy0 + clr_snap") + v("ledge_span"), v("snap_hold_z + lock_play")), sn["side"]))
        pts = [[float(v(e)) for e in H._snap_pt(sn["y"], s_, u)] for s_ in ("-slot_g", "snap_arm")
               for u in ("-snap_w / 2 - slot_g", "snap_w / 2 + slot_g")]
        beams.append(mirrored(([v("inner_x"), min(q[0] for q in pts), min(q[1] for q in pts)],
                               [W / 2, max(q[0] for q in pts), max(q[1] for q in pts)]), sn["side"]))
    sn_, cs_ = v("sin_t"), v("cos_t")
    fp = lambda x, sv, tt: [x, sv * sn_ + tt * cs_, v("lip") + sv * cs_ - tt * sn_]    # noqa: E731  (airq_face.face_pt)
    dot = [fp(v("sw_x") + dx, v("dot_s") + ds, tt) for dx in (-v("dot_d") / 2, v("dot_d") / 2)
           for ds in (-v("dot_d") / 2, v("dot_d") / 2) for tt in (-v("dot_depth") - 0.1, v("dot_depth") + 0.1)]
    yp = lambda tt, z: (v(tt) + (v(z) - v("lip")) * v("sin_t")) / v("cos_t")         # noqa: E731  (plug_room's)
    tb = "zw_tf + zone_t"
    plug = [yp(f"{tb} + 0.5", z) for z in ("plug_room_z0", "plug_room_z1")] + \
           [yp(f"{tb} - plug_room_d", z) for z in ("plug_room_z0", "plug_room_z1")]
    x_post = v("lip_rl_x1 - iwall - clr_align")
    corners = [([sx * (W / 2) - (v("r_plan") + 0.1 if sx > 0 else 0.0), y0, 0.0],
                [sx * (W / 2) + (0.0 if sx > 0 else v("r_plan") + 0.1), y1, v("reveal")])
               for sx in (1.0, -1.0) for y0, y1 in ((0.0, v("r_plan") + 0.1), (D - v("r_plan") - 0.1, D))]
    return {
        "base": {
            "intake front holes": [along_y(u, z, 0.0, wall, r) for u, z, _ in lay["intake front"]["holes"]],
            "outlet holes": [along_y(u, z, D - wall, D, r) for u, z, _ in lay["outlet"]["holes"]],
            "exhaust holes": [along_y(u, z, D - wall, D, r) for u, z, _ in lay["exhaust"]["holes"]],
            "rail holes": [along_x(y, z, v("tub_x - iwall / 2"), v("tub_x + 3 * iwall / 2"), rr)
                           for y, z, st in lay["intake side"]["holes"] if st == "open"],
            "light-sensor window": [along_y(v("lsw_x"), v("lsw_z"), 0.0, wall, v("lsw_d") / 2)],
            "USB-C well floor": [flat(v("tower_x0"), v("tower_y0"), v("tower_x1"), D, v("well_z0 - iwall"))],
            "USB-C well roof": [([v("well_x0"), D - wall, v("well_z1")], [v("well_x1"), D, v("well_z1 + well_rise")])],
            "outlet bore roof": [flat(v("outlet_x - bore_bridge / 2"), v("collar_y0"), v("outlet_x + bore_bridge / 2"), v("plate_y1"),
                                      v("outlet_z + bore_roof"))],
            "hood snap ledge": ledges,
            "base bed bevel corners": corners,
        },
        "shell": {
            "intake side holes": [along_x(y, z, v("inner_x"), W / 2, r) for y, z, _ in lay["intake side"]["holes"]],
            "hood snap underside": beams,
            "hood snap slot roof": beams,
            "dot recess floor": [([min(q[i] for q in dot) for i in range(3)], [max(q[i] for q in dot) for i in range(3)])],
        },
        "zone_wall": {
            "zone wall pin bores": [along_z(x, y, v("zw_z0 - 1"), v("board_z0 + 1"), v("hole_d + 2 * crush_i + 2 * clr_align") / 2)
                                    for x, y in ((v(a), v(b)) for _, (a, b) in C.HOLES)],
            "zone wall spigot seats": [along_z(x, y, v("zw_z0 - 1"), v("zw_z0 + spigot_h + clr_align"), v("spigot_d / 2 + clr_align"))
                                       for x, y in ((v(a), v(b)) for _, (a, b) in C.HOLES)],
            "zone wall post slot roof": [([x_post, v("plate_y0 - clr_align"), v("zw_z0")],
                                          [x_post, v("plate_y0 + iwall + clr_align"), v("zw_z1")])],
            "plug room roof": [([v("plug_x0 - 0.5"), min(plug), v("plug_room_z0")], [v("plug_x0 - 0.5"), max(plug), v("plug_room_z1")])],
        },
    }


def build() -> Script:
    """The design (fastener-free: the only airQ build)."""
    m = MODEL
    s = Script(DESIGN)
    p = s.param
    C.add_envelope(s, m)
    A.form_params(s)
    r = L._refs()
    sen = ref_sen66.build().v
    epd = ref_epd.build().v
    ad = ref_fpc_adapter.build().v
    main = B.MAIN

    # --- front face (Task 3b cuts these; 3a fixes them) ----------------------------------
    p("bezel", m.bezel, f"window lip in front of the panel ({C.LS})")
    p("panel_l", r["panel_l"], "panel length (ref_epd)")
    p("panel_w", r["panel_w"], "panel width, up the slope (ref_epd)")
    p("panel_t", r["panel_t"], "panel thickness (ref_epd, R16)")
    p("block_out", r["block_out"], "hatched block past the tail end (ref_epd; to confirm)")
    p("va_far", r["va_far"], "view area to the panel's far end (ref_epd va_far)")
    p("va_w", r["va_w"], "view area length (ref_epd va_w)")
    p("guide_t", m.guide_t, f"light guide thickness between the LED faces and the panel ({C.LS}, R20)")
    p("gd_pad", m.guide_pad, "light guide: the adhesive pad's gap between the panel's back and the guide's front (the pad that holds the guide, led_mask and gap_stop fills it): a bought thickness, not a fit, so it does not follow clr_remove (R57)")
    p("led_f0", 16.5, "LED slot lower edge, along the front (f): its inner edge above the ledge; 16.5 (3a: 16.2) leaves 1.2 of face wall between the slot and the crease (3b-1, light_paths)")
    p("led_h_slot", m.led_slot_h, "LED slot height on the face")
    p("led_len", 30.0, "LED line length (plan)")
    p("face_bar", 0.95, "the face's bar between the LED slot and the panel pocket, along the slope (R57: fixed, so the pocket's clr_remove does not thin it)")
    p("panel_s0", "led_f0 + led_h_slot + face_bar + clr_remove - lip", "panel's lower edge, up the slope from the crease (face_bar + the pocket's clr_remove; 3b-1: 0.25 lower than 3a so the panel's top keeps >= clr_remove under the top wall)")
    p("panel_x0", "-inner_x + clr_remove + block_out", "panel's tail end (user's left), the hatched block at the wall")
    p("window_xc", "panel_x0 + panel_l - va_far - va_w / 2", "view-area centre x: the LED line centres on it")

    # --- SEN66, zone wall, board, standoffs ---------------------------------------------------
    C.add_sen66(s, m)
    C.add_zone_and_board(s, m, "bezel + panel_t + gd_pad + guide_t + clr_remove",
                         "inner_x - board_clr - board_w")
    C.add_standoffs(s)
    p("sen_x0", "-tub_x + clr_remove", "SEN66 outlet end (left), beside the left rail")
    p("sen_x1", "sen_x0 + sen_l", "SEN66 inlet end (right)")
    p("sen_y0", f"{C.yb('sen_top')} + clr_remove",
      "SEN66 connector face (front): its top front edge clr_remove behind the zone wall's slant")
    p("sen_y1", "sen_y0 + sen_d", "SEN66 port face (rear)")
    C.add_sen66_ports(s, sen)

    # --- outlet plenum (R25) ---------------------------------------------------------------
    p("port_gap", 3.0, "port face to the plenum plate: the inlets' air path (R25: 3.0 x 26.9 = 80.7 >= 77.3)")
    p("plate_y0", "sen_y1 + port_gap", "derived: plenum plate front face (the baffle in front of the outlet grille)")
    p("plate_y1", "plate_y0 + iwall", "derived: plenum plate back face; the plenum runs from here to the rear wall")
    p("sen_d_tol", 0.5, "SEN66 depth tolerance, +- (datasheet Fig. 8: 21.3 +-0.5)")

    # --- tongue (Task 4 holds it in the base's grooves; here its place, as before: front right, VEML7700 to the lip) ---
    hole = B.TONGUE["mounting_hole"]
    veml = B.TONGUE["veml7700"]["window_center"]
    p("tongue_w", B.TONGUE["outline"][0], "tongue width (interface.yaml)")
    p("tongue_dp", B.TONGUE["outline"][1], "tongue depth (interface.yaml)")
    p("tongue_t", B.TONGUE["thickness"], "tongue thickness (interface.yaml)")
    p("tongue_parts_h", B.TONGUE["max_part_height"], "tongue's tallest part (interface.yaml)")
    p("tongue_hole_x", hole["center"][0], "tongue hole X (interface.yaml)")
    p("tongue_hole_y", hole["center"][1], "tongue hole Y (interface.yaml)")
    p("tongue_hole_d", hole["diameter"], "tongue hole diameter (interface.yaml)")
    p("veml_x", veml[0], "VEML7700 window centre X on the tongue (interface.yaml)")
    p("veml_z", veml[2], "VEML7700 window centre above the tongue's top face (interface.yaml)")
    p("tongue_gap", 4.6, "air between the lip and the tongue's front edge: the intake in front of it stays open (M4)")
    p("tongue_x1", "tub_x - 9.15", "tongue's right end (it lies turned 180 deg): where the retired HCHO lid put it, so the light window stays (Task 4 holds it)")
    p("tongue_y0", "wall + tongue_gap", "tongue's front edge (VEML7700 window toward the lip)")
    p("tongue_z0", "floor_t + 6.19", "tongue's bottom: where the retired HCHO lid put it (Task 4 holds it)")

    # --- face positions on SW1, the LEDs, J7, USB-C, the tongue, the adapter (Task 3b) -------
    btn, usb, fpc = main["button"], main["usb_c"], main["fpc"]
    j7_w, _, _ = B.j7_body()
    p("sw_cx", btn["actuator_center_x"], "SW1 actuator x on the board (interface.yaml button)")
    p("sw_cz", btn["actuator_center_z"], "SW1 actuator centre above the board (interface.yaml button)")
    p("sw_x", "board_x0 + sw_cx", "SW1 actuator x: the dot and flexure axis")
    p("sw_z", "board_z0 + board_t + sw_cz", "SW1 actuator centre z")
    p("dot_f", "lip + (sw_z - lip) / cos_t", "dot centre along the front (f), on SW1's horizontal push axis")
    p("dot_d", 4.0, "orange dot diameter (top right, right of the panel pocket)")
    p("led_cz", main["leds"]["light_center_z"], "LED light centre above the board (interface.yaml leds)")
    p("led_z", "board_z0 + board_t + led_cz", "LED light centre z")
    p("j7_cx", fpc["center_x"], "J7 centre on the board (interface.yaml fpc)")
    p("j7_w", j7_w, "J7 body width (interface.yaml fpc comment, board_sources)")
    p("j7_x0", "board_x0 + j7_cx - j7_w / 2", "J7 mouth left end")
    p("j7_x1", "board_x0 + j7_cx + j7_w / 2", "J7 mouth right end")
    p("usb_cx", usb["center_x"], "USB-C centre on the board (interface.yaml usb_c)")
    p("usb_sw", usb["shell"][0], "USB-C shell width (interface.yaml usb_c)")
    p("usb_sh", usb["shell"][1], "USB-C shell height (interface.yaml usb_c)")
    p("usb_x", "board_x0 + usb_cx", "USB-C centre x")
    p("usb_z", "board_z0 + board_t + usb_sh / 2", "USB-C centre z")
    p("usb_well", "D - wall - (board_y0 + board_d)", "USB-C mouth inside the rear wall's inner face: the plug's well depth")
    p("tail_off", epd("tail_offset"), "panel tail centre off the short end's centre (ref_epd)")
    p("fold_end", epd("fold_low") - epd("fold_out"), "folded tail's stiffened end from the panel's tail end (ref_epd fold_low - fold_out)")
    p("tail_fold_d", epd("tail_t") + epd("contact_t") - epd("fold_z"), "folded tail's depth behind the panel (ref_epd)")
    p("ad_l", ad("pcb_l"), "FPC adapter length along its signal path (ref_fpc_adapter; placeholder)")
    p("ad_h", ad("pcb_t") + ad("zif_h"), "FPC adapter height (ref_fpc_adapter pcb_t + zif_h; placeholder)")
    p("adapter_x", "panel_x0 + fold_end + ad_l / 2", "FPC adapter centre x: its tail ZIF at the folded tail's stiffened end")
    p("adapter_s", "panel_s0 + panel_w / 2 - tail_off", "FPC adapter centre up the slope: on the tail's centre line")
    p("adapter_t", "bezel + panel_t + tail_fold_d + 0.2 + ad_h", "FPC adapter's back face depth (folded tail, 0.2 air, the adapter)")
    p("ffc_len", 73.0, "FFC length bought: 24-pin 0.5 mm FFC, 73 mm nominal, a custom length (the jog takes 70.8 ... 75.1 at 3.5 inserted, so no common stock length (50, 60, 70, 80, 100) fits; to confirm with the vendor). The fold jig takes it at both ends of its +-1 mm tolerance and of the insertion's +-0.5 (R49): the seated route (centre line) + 2 x 3.5 inserted fills it (airq_face.ffc_params, 3b-1)")
    p("lsw_x", "tongue_x1 - veml_x", "light-sensor window x: the tongue's VEML7700 window (tongue turned 180 deg)")
    p("lsw_z", "tongue_z0 + tongue_t + veml_z", "light-sensor window z: the VEML7700 window centre")
    p("lsw_d", 2.5, "light-sensor window diameter (on the lip, in the intake band in place of the holes round it)")
    F.window_params(s)
    F.ffc_params(s)
    F.ffc_derived_params(s)
    adapter_keeper_params(s)
    F.guide_params(s)
    guide_print_params(s)
    F.flex_params(s)
    cable_params(s)
    drawer_params(s)
    # --- bodies ------------------------------------------------------------------------------
    A.hood(s)
    C.panel_pocket(s)
    A.window(s)
    F.led_slot(s)
    F.flexure(s)
    base(s)
    rails(s)
    standoffs(s)
    plenum(s)
    H.sen66_cradle(s)
    H.outlet_collar(s)
    H.inlet_baffle(s)
    H.tongue_holder(s)
    side_clearance(s)
    H.side_lips(s)
    A.base_corners(s)
    A.crease_lap(s)
    H.hood_snaps(s)
    SPRINGS.update(H.springs(s.v))
    H.zone_wall_hold(s)
    zone_wall(s)
    H.board_hold(s)
    zone_drawer(s)
    plug_room(s)
    light_guide(s)
    light_stops(s)
    adapter_keeper(s)
    A.dot(s)
    # the hex bands, the light window and the angled USB-C plug's well and cable channel (Task 8)
    A.usb_params(s)
    A.band_params(s)
    A.usb_route(s)
    BANDS.clear()
    BANDS.update(A.hole_bands(s))
    A.light_window(s)
    return s


# --- the base, built here (enclosure_common's base functions emit `base_plate` and the retired mini's boss pockets) ---

def base(s: Script) -> None:
    """`base`: the whole footprint's floor, the full-width front lip and the full-width rear wall (a U printed floor
    down, R24), with the rib on the rear wall's inner face that seats the zone wall over the outlet plenum."""
    s.param("rib_d", 1.6, "rib on the rear wall's inner face: the zone wall's seat over the outlet plenum (a lap)")
    s.box("Floor", ["-W / 2", 0, 0], ["W", "D", "floor_t"], body=BASE)
    s.box("Front lip", ["-W / 2", 0, 0], ["W", "wall", "lip"], operation="join", targets=[BASE])
    s.box("Rear wall", ["-W / 2", "D - wall", 0], ["W", "wall", "H - wall - clr_remove"], operation="join", targets=[BASE])
    # its underside slopes 45 deg back into the wall (Task 9: no ledge hangs in the floor-down print)
    H._yz(s, "Rear wall rib", "-tub_x - 0.5", "2 * tub_x + 1",
          [("D - wall - rib_d", "zw_z0"), ("D - wall - rib_d", "zw_z0 - rib_d"), ("D - wall + 0.5", "zw_z0 - 2 * rib_d - 0.5"),
           ("D - wall + 0.5", "zw_z0")])


def cone(s: Script, name: str, x: str, y: str, pts, target: str) -> None:
    """A ring revolved about the vertical axis through (x, y): its section `pts` ((r, z) from the axis, expressions),
    joined to `target`. SolidCraft's XZ sketch has its y axis along -z (airq_hold._xz)."""
    with s.sketch(f"{name} profile", "XZ", offset=y) as sk:
        sk.polyline([(f"{x} + {r}", f"-({z})") for r, z in pts])
    if "full_turn" not in s.params:
        s.param("full_turn", 360, "a revolved ring's sweep: all the way round", unit="deg")
    s.revolve(name, f"{name} profile", [x, y, 0], [0, 0, 1], "full_turn", operation="join", targets=[target])


def rails(s: Script) -> None:
    """The sensor zone's side walls (`Side rail L/R`), under the zone wall's profile from the lip's inner face to the
    rear wall, inside the shell's side walls; the zone wall rests on them (a lap). With no front bosses there are no
    boss pockets: the rails run to the lip."""
    pts = [("wall - 0.5", "floor_t - 0.5"), ("D - wall + 0.5", "floor_t - 0.5"), ("D - wall + 0.5", "zw_z0"),
           (C.yb("zw_z0"), "zw_z0"), (C.yb("ledge_z0"), "ledge_z0"), ("wall - 0.5", "ledge_z0")]
    for side, off in (("R", "tub_x"), ("L", "-tub_x - iwall")):
        with s.sketch(f"Side rail {side} profile", "YZ", offset=off) as sk:
            sk.polyline(pts)
        s.extrude(f"Side rail {side}", f"Side rail {side} profile", "iwall", operation="join", targets=[BASE])


def standoffs(s: Script) -> None:
    """The board's standoffs at H1 and H2: posts from the floor to the zone wall's underside, each with a collar and a
    spigot that seat the zone wall (N5). H1 merges with the plenum plate, which braces it."""
    s.param("collar_cone", "sqrt(2)", "the cone under each collar: its rise per run (55 deg): the collar's underside does not hang", unit="")
    for name, (x, y) in C.HOLES:
        s.cylinder(f"Standoff {name}", [x, y, "floor_t - 0.5"], "standoff_d", "zw_z0 - floor_t + 0.5", operation="join", targets=[BASE])
        s.cylinder(f"Standoff {name} collar", [x, y, "zw_z0 - collar_h"], "standoff_d + 2 * collar_w", "collar_h", operation="join",
                   targets=[BASE])
        # under the collar a cone collar_cone steep back to the post (Task 9: the collar's underside is not a ring hanging)
        zc = "zw_z0 - collar_h"
        cone(s, f"Standoff {name} collar cone", x, y, [("standoff_d / 2 - 0.3", f"{zc} - collar_w * collar_cone"),
             ("standoff_d / 2", f"{zc} - collar_w * collar_cone"), ("standoff_d / 2 + collar_w", zc),
             ("standoff_d / 2 + collar_w", f"{zc} + 0.1"), ("standoff_d / 2 - 0.3", f"{zc} + 0.1")], BASE)
        s.cylinder(f"Standoff {name} spigot", [x, y, "zw_z0 - 0.5"], "spigot_d", "spigot_h + 0.5", operation="join", targets=[BASE])


def plenum(s: Script) -> None:
    """The outlet plenum's plate (the baffle in front of the rear band) between the rails, from the floor to the zone
    wall, which rests on its top edge and on the rear-wall rib."""
    s.box("Plenum plate", ["-tub_x - 0.5", "plate_y0", "floor_t - 0.5"], ["2 * tub_x + 1", "iwall", "zw_z0 - floor_t + 0.5"],
          operation="join", targets=[BASE])


def side_clearance(s: Script) -> None:
    """Nothing of the base may stand outside the rails behind the lip: the shell's side walls come down there (I1)."""
    for side, x0 in (("R", "tub_x + iwall"), ("L", "-W / 2 - 1")):
        s.box(f"Side clearance {side}", [x0, "wall", "floor_t"], ["W / 2 + 1 - tub_x - iwall", "D - 2 * wall", "H"],
              operation="cut", targets=[BASE])


def zone_wall(s: Script) -> None:
    """`zone_wall` (black): the wall between the sensor zone (low) and the electronics zone (high): a ledge behind the
    lip, a slanted part parallel to the slope at depth zw_tf behind the panel, the light guide and the adapter, and a
    flat part over the SEN66 back to the rear wall. It rests on the tub (rails, plate, rear-wall rib, standoff
    collars) and on the standoffs' spigots, and carries pads up to the board at H1 and H2."""
    s.param("zw_frustum_k", 1.2, "the pads' frustum side: its run per rise (40 deg from the pad's face, 50 deg in the zone wall's print)", unit="")
    with s.sketch("Zone wall profile", "YZ", offset="-inner_x + clr_remove") as sk:
        sk.polyline([("ledge_y0", "ledge_z0"), (C.yb("ledge_z0"), "ledge_z0"), (C.yb("zw_z0"), "zw_z0"),
                     ("D - wall - clr_remove", "zw_z0"), ("D - wall - clr_remove", "zw_z1"), (C.yf("zw_z1"), "zw_z1"),
                     (C.yf("ledge_z1"), "ledge_z1"), ("ledge_y0", "ledge_z1")])
    s.extrude("Zone wall", "Zone wall profile", "2 * (inner_x - clr_remove)", body="zone_wall")
    for name, (x, y) in C.HOLES:
        # a frustum, zw_frustum_k flatter than 45 deg: in the zone wall's print (on its end) its side faces 50 deg down at most
        cone(s, f"Zone wall pad {name}", x, y, [("standoff_d / 4", "zw_z1 - 0.5"), ("standoff_d / 2 + (board_z0 - zw_z1) * zw_frustum_k", "zw_z1 - 0.5"),
             ("standoff_d / 2 + (board_z0 - zw_z1) * zw_frustum_k", "zw_z1"), ("standoff_d / 2", "board_z0"), ("standoff_d / 4", "board_z0")], "zone_wall")
        s.cylinder(f"Zone wall spigot seat {name}", [x, y, "zw_z0 - 1"], "spigot_d + 2 * clr_align", "spigot_h + clr_align + 1",
                   operation="cut", targets=["zone_wall"])


def adapter_keeper_params(s: Script) -> None:
    """The adapter keeper's place (airq_face.adapter_holder_params' names, so the checks read the same):
    a block over the adapter board's upper edge, along its whole length, from the panel's back to past the board's
    front."""
    ad = ref_fpc_adapter.build().v
    p = s.param
    p("ad_w", ad("pcb_w"), "FPC adapter board across the slope (ref_fpc_adapter pcb_w; placeholder)")
    p("hold_w", 3.0, "adapter keeper: its height up the slope")
    p("hold_t0", "bezel + panel_t + gd_pad", "adapter keeper: its front face, on the panel's back by the light guide's adhesive pad (gd_pad)")
    p("hold_t1", "adapter_t - 0.4", "adapter keeper: its back face, past the board's front face (the board stops on it), 0.65 in front of the zone wall's depth")
    p("hold_s0", "adapter_s + ad_w / 2 + clr_remove", "adapter keeper: its lower face, clr_remove over the board's upper edge")
    p("hold_s1", "hold_s0 + hold_w", "adapter keeper: its upper face")
    p("hold_x0", "adapter_x - ad_l / 2", "adapter keeper: its left end, at the board's left end")
    p("hold_x1", "adapter_x + ad_l / 2", "adapter keeper: its right end, at the board's right end")


def adapter_keeper(s: Script) -> None:
    """`adapter_keeper` (black PETG, Task 7): the block that stops the FPC adapter sliding up the slope and turning,
    stuck on the panel's back by the guide's adhesive pad over the board's upper edge (clr_remove), along its whole
    length (the ZIF and the tail locate the board in x and hold it down the slope). It replaces the shell's holder
    arm, which hung free over the panel's pocket in the hood's face-down print: nothing printed can reach that place
    from the face (the pocket runs from the left side wall to x 38.3) or from the zone wall (the board comes down
    with the hood past it). It prints on its pad face."""
    with s.sketch("Adapter keeper outline", F.slope_plane(s), offset=F.toff("hold_t0")) as sk:
        sk.rect("hold_x0", F.ys("hold_s0"), "hold_x1", F.ys("hold_s1"))
    s.extrude("Adapter keeper", "Adapter keeper outline", "hold_t1 - hold_t0", body="adapter_keeper", direction="negative")


def light_stops(s: Script) -> None:
    """`led_mask` (R45, over D3 and D4) and `gap_stop` (R50, between the D1 and D2 feet): black PETG prints of the
    retired foam's profiles (airq_face.foam_stops, unchanged: the light checks keep their geometry), stuck on the
    panel's back by the guide's adhesive pad, gd_clr from the LED faces and the feet (LIGHT_STOP_MODE). Each is a
    prism along x and prints on its end."""
    for body, feature in (("led_mask", "LED mask"), ("gap_stop", "Gap stop")):
        pts, x0, x1 = F.foam_stops()[body]
        with s.sketch(f"{feature} profile", "YZ", offset=x0) as sk:
            sk.polyline([F.yz(sv, tv) for sv, tv in pts])
        s.extrude(feature, f"{feature} profile", f"({x1}) - ({x0})", body=body)


def guide_print_params(s: Script) -> None:
    p = s.param
    p("gd_sk", "gd_sc - (gd_tc - gd_t1)", "light guide foot: its back ends in a 45 deg facet down to the leg's back face here (s up in the print: no ledge to hang)")
    p("gd_tk", "gd_t0 + 0.1 - (gd_sg - led_s0 - gd_tg)", "light guide tongue: its square lower face (the print's bed) ends here, a 45 deg corner up to the bar's bottom facet")


GUIDE_PIECES = [("Guide tongue", "tongue", "led_x0 + gd_tg", "led_x1 - gd_tg"), ("Guide low", "low", "led_x0 + gd_tg", "led_x1 - gd_tg"),
                ("Guide leg 1", "leg", "gd_l1x0", "gd_la_x1"), ("Guide leg 2", "leg", "gd_lb_x0", "gd_l1x1")]


def guide_profile_pts() -> dict:
    """airq_face.guide_profile_pts for the guide printed standing on its tongue (Task 7): the tongue's lower face
    square to the slope (the print's bed) with a 45 deg corner to the bar's bottom facet, and each foot's back ended
    in a 45 deg facet, not a ledge; otherwise the same (the edges' order and so the trace's face kinds too)."""
    tr, tl = "led_s1 - gd_tg", "led_s0 + gd_tg"
    return {
        "tongue": [(tl, "gd_rec"), (tr, "gd_rec"), (tr, "gd_t0 + 0.1"), ("gd_sg", "gd_t0 + 0.1"), (tl, "gd_tk")],
        "low": [("gd_sg", "gd_t0"), ("gd_s_up", "gd_t0"), ("gd_s_up", "gd_t1"), ("gd_s0", "gd_t1")],
        "leg": [("gd_s_up - 0.1", "gd_t0"), ("gd_sf", "gd_t0"), ("gd_sb", "gd_tb"), ("gd_sc", "gd_tc"), ("gd_sk", "gd_t1"),
                ("gd_s_up - 0.1", "gd_t1")],
    }


def light_guide(s: Script) -> None:
    """`light_guide` (clear PETG): airq_face.light_guide's optics, printed with no support standing on its tongue
    (PRINT_PARTS): see guide_profile_pts."""
    pc = guide_profile_pts()
    for i, (name, key, x0, x1) in enumerate(GUIDE_PIECES):
        with s.sketch(f"{name} profile", "YZ", offset=x0) as sk:
            sk.polyline([F.yz(sv, tv) for sv, tv in pc[key]])
        if i == 0:
            s.extrude(name, f"{name} profile", f"({x1}) - ({x0})", body="light_guide")
        else:
            s.extrude(name, f"{name} profile", f"({x1}) - ({x0})", operation="join", targets=["light_guide"])


def cable_params(s: Script) -> None:
    """The cables and plug envelopes the routes use (I2), to confirm against the cables bought.
    A plug is taken no larger than the receptacle body it enters (interface.yaml)."""
    p = s.param
    j4, j2 = B.MAIN["j_qwiic_aux"]["body"], B.MAIN["j_sen66"]["body"]
    p("cable_gh_d", 3.0, "SEN66 cable (JST GH, 6 wires) bundle diameter; to confirm")
    p("cable_qw_d", 2.4, "Qwiic cable diameter; to confirm")
    p("qw_plug_w", j4[1][1] - j4[0][1], "Qwiic plug (JST SH 4) width envelope: J4's body width (interface.yaml); to confirm")
    p("qw_plug_t", max(B.connector_h("j_qwiic_aux"), B.connector_h("qwiic", board="tongue")),
      "Qwiic plug thickness envelope: the taller Qwiic body (interface.yaml comments); to confirm")
    p("gh_plug_w", j2[1][1] - j2[0][1], "SEN66 plug (JST GH 6) width envelope: J2's body width (interface.yaml); to confirm")
    p("gh_plug_t", B.connector_h("j_sen66"), "SEN66 plug thickness envelope: J2's body height (interface.yaml); to confirm")


def plug_room(s: Script) -> None:
    """Review round 3, B2: a shallow pocket in the slant's underside over the SEN66's plug and its
    cable's bend, so the plug of a 21.8 deep module (its connector face sen_d_tol further forward,
    the port face on the ring) still clears the zone wall by clr_remove. The slant keeps
    zone_t - plug_room_d there."""
    p = s.param
    p("plug_room_d", 0.6, "pocket depth into the slant's underside over the SEN66's plug (B2)")
    p("plug_room_z0", "sen_top - sen_up / 2 - 0.3", "pocket's lower edge (on the slant's underside)")
    p("plug_room_z1", "sen_top - sen_up / 2 + 3.2", "pocket's upper edge, over the plug's envelope")
    tb = "zw_tf + zone_t"
    y = lambda tt, z: f"(({tt}) + ({z} - lip) * sin_t) / cos_t"     # noqa: E731
    pts = [(y(f"{tb} + 0.5", "plug_room_z0"), "plug_room_z0"), (y(f"{tb} + 0.5", "plug_room_z1"), "plug_room_z1"),
           (y(f"{tb} - plug_room_d", "plug_room_z1"), "plug_room_z1"), (y(f"{tb} - plug_room_d", "plug_room_z0"), "plug_room_z0")]
    with s.sketch("Plug room profile", "YZ", offset="plug_x0 - 0.5") as sk:
        sk.polyline(pts)
    s.extrude("Plug room", "Plug room profile", "plug_x1 - plug_x0 + 1", operation="cut", targets=["zone_wall"])


def drawer_params(s: Script) -> None:
    """The zone wall's cable drawer and the cables' line through it (zone_drawer)."""
    p = s.param
    p("drawer_margin", 0.6, "slant left in front of the drawer notch, behind the ledge")
    p("drawer_gap", 0.3, "air round the cables in the drawer notch (no grommet)")
    p("drawer_lead", 0.8, "45 deg lead-in at the notch's open left end, on both faces")
    p("pt_x0", "-tub_x + 0.3", "cables' riser left end (inside the left rail)")
    p("gh_x", "pt_x0 + cable_gh_d / 2", "SEN66 cable through the drawer: x")
    p("qw_x", "gh_x + cable_gh_d / 2 + 0.8 + cable_qw_d / 2", "J4 Qwiic cable through the drawer: x")
    p("pt_x1", "qw_x + cable_qw_d / 2 + drawer_gap", "drawer notch's closed end (right)")
    p("strip_x1", "adapter_x - ad_l / 2 - clr_align", "cables' strip behind the folded tail: right end, left of the adapter")
    p("pt_y0", f"{C.yb('ledge_z0')} + drawer_margin", "drawer notch's front face, in the slant behind the ledge")
    p("pt_y1", "pt_y0 + cable_gh_d + 2 * drawer_gap", "drawer notch's rear face: drawer_gap round the SEN66 cable")
    p("pt_yh", "(pt_y0 + pt_y1) / 2", "derived: the cables' line")
    p("pt_z0", f"{zt('pt_yh - cable_gh_d / 2', 'zw_tf + zone_t')} - 1.0", "cables' riser top, under the notch")
    p("pt_z1", "ledge_z1 + 10.5", "cables' strip bottom, over the notch")


def zone_drawer(s: Script) -> None:
    """The cable pass-through in the zone wall's slant at the left (I2), for the SEN66 cable (J2) and the tongue's
    Qwiic cable (to J4): a notch open to the zone wall's left end, so the cables are laid in from the side with both
    plugs on and no plug passes it. No grommet: the cables lie in it with drawer_gap round them; its mouth has a
    45 deg lead-in on both faces."""
    tf, tb = "zw_tf", "zw_tf + zone_t"
    x0 = "-inner_x + clr_remove - 1"
    s.box("Drawer notch", [x0, "pt_y0", f"{zt('pt_y0', tb)} - 0.5"], [f"pt_x1 - ({x0})", "pt_y1 - pt_y0",
          f"{zt('pt_y1', tf)} - ({zt('pt_y0', tb)}) + 1"], operation="cut", targets=["zone_wall"])
    xm = "-inner_x + clr_remove"
    z0, z1 = f"{zt('pt_y0 - drawer_lead', tb)} - 0.5", f"{zt('pt_y1 + drawer_lead', tf)} + 0.5"
    with s.sketch("Drawer lead-in profile", "XY", offset=z0) as sk:
        sk.polyline([(f"{xm} - 0.1", "pt_y0 + 0.01"), (f"{xm} + drawer_lead", "pt_y0 + 0.01"), (f"{xm} - 0.1", "pt_y0 - drawer_lead - 0.1")])
        sk.polyline([(f"{xm} - 0.1", "pt_y1 - 0.01"), (f"{xm} - 0.1", "pt_y1 + drawer_lead + 0.1"), (f"{xm} + drawer_lead", "pt_y1 - 0.01")])
    s.extrude("Drawer lead-in", "Drawer lead-in profile", f"{z1} - ({z0})", operation="cut", targets=["zone_wall"])
