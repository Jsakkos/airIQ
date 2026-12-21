"""The airQ check design: enclosure/airq.sc with every reference part placed (Task 3a; fastener-free, without the
SFA40, foam or TPU since the 2026-12-20 rework, docs/superpowers/specs/2026-12-20-airq-rework-design.md).

`check_script()` returns a command script for `solidcraft-cli run --in enclosure/airq.sc`. It:
- inserts the six references at their places in the layout. ref_main goes only here (R8: it
  adds 5.5 MB);
- adds the check bodies, all placed by the design's parameters:
  - `ko_*` keep-outs: the plugs (the SEN66's JST-GH, the tongue's Qwiic, J4's and J2's) and the
    cables' routes (review I2: routing room);
  - `air_*` probes: one free section per internal air path (R25). A probe that touches but does
    not overlap anything proves its section is free air; the section is the probe's size;
  - `shell_up_*`: the shell's insertion path along -z (review I1): copies of the shell raised in
    steps, with copies of what rides in it (`guide_up_*`, `mask_up_*`, `stop_up_*`: SHELL_RIDERS);
- runs the interference check (R9: touching is fine, shared volume is not);
- measures the bodies (the probes' sections);
- saves enclosure/.build/airq-check.sc.

The placement matrices are rigid and proper (det +1). Their translations are parameter
expressions, so the references follow the design's parameters. `distances()` gives the
distances the placements answer, from the generator's values and the boards' sources. Run it all
with `uv run --with pyyaml python enclosure/src/airq_check.py --run`, or through
tests/enclosure/test_airq.py.
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import airq
import airq_face as F
import airq_form as A
import airq_hold as H
import board_sources as B
import enclosure_common as C
import encbuild
import ref_epd
import ref_sen66
from sclib import ENCLOSURE

REF = ENCLOSURE / "reference"
CHECK_SC = encbuild.BUILD_DIR / "airq-check.sc"
REFS = ("ref_sen66", "ref_epd", "ref_fpc_adapter", "ref_tongue", "ref_main")
SHELL_BORNE = ("ref_epd", "ref_fpc_adapter")     # the panel and the adapter are in the shell and come down with it
SWEEP_DZ = (1, 2, 4, 8, 16, 32)                  # the shell's raised copies (mm along +z)
SHELL_RIDERS = (("light_guide", "guide"), ("led_mask", "mask"), ("gap_stop", "stop"), ("adapter_keeper", "keeper"))   # bodies that come down with the shell: copies <tag>_up_<dz>
# every squeeze and preload still in the design: 0 in the check (R9: faces touch)
SQUEEZES = ("seal_squeeze", "crease_squeeze", "crush_i")   # crush ribs touch at 0 (airq_hold.CRUSH)


def _rows(rot, t):
    """A 3x4 matrix from a 3x3 rotation (rows) and a translation of expressions."""
    return [[*rot[i], t[i]] for i in range(3)]


def placements(s=None) -> list[dict]:
    """insert_design steps for the references, placed by the design's parameters."""
    s = s or airq.build()
    c, sn = s.v("cos_t"), s.v("sin_t")
    slope = lambda sx, tx: (f"({sx}) * sin_t + ({tx}) * cos_t", f"lip + ({sx}) * cos_t - ({tx}) * sin_t")  # noqa: E731
    epd_y, epd_z = slope("panel_s0", "bezel + panel_t")
    ad_y, ad_z = slope("adapter_s", "adapter_t")
    return [
        # SEN66, ports to the rear: module x -> -x (inlet end right), module z (port face -> connector) -> -y,
        # module y -> -z (square inlet high)
        {"path": REF / "sen66.sc", "matrix": _rows([[-1, 0, 0], [0, 0, -1], [0, -1, 0]], ["sen_x1", "sen_y1", "sen_top"])},
        # panel: x -> +x (tail end left), y -> up the slope, z -> the slope's outward normal; tail folded
        {"path": REF / "epd-2.9.sc", "configuration": "folded",
         "matrix": _rows([[1, 0, 0], [0, sn, -c], [0, c, sn]], ["panel_x0", epd_y, epd_z])},
        # adapter: its y (signal path) -> +x, its z (ZIFs) -> toward the panel, x -> down the slope
        {"path": REF / "fpc-adapter.sc", "matrix": _rows([[0, 1, 0], [-sn, 0, -c], [-c, 0, sn]], ["adapter_x", ad_y, ad_z])},
        # tongue: turned 180 deg about z, its front edge (VEML7700) toward the lip
        {"path": REF / "airq-tongue.sc", "matrix": _rows([[-1, 0, 0], [0, -1, 0], [0, 0, 1]], ["tongue_x1", "tongue_y0", "tongue_z0"])},
        # main board: STEP frame as it lies (front edge at STEP y -30)
        {"path": REF / "airq-main.sc", "matrix": _rows([[1, 0, 0], [0, 1, 0], [0, 0, 1]], ["board_x0", "board_y0 + board_d", "board_z0"])},
    ]


# --- check bodies (all from the design's parameters) -----------------------------------------
# board-side positions read from interface.yaml (R27), as expressions over the design's names
J2 = B.MAIN["j_sen66"]["body"]
J4 = B.MAIN["j_qwiic_aux"]["body"]
TQ = B.TONGUE["qwiic"]
TQH = B.connector_h("qwiic", board="tongue")
_SEN = ref_sen66.build().v
_EPD = ref_epd.build().v


def _box(name, x0, y0, z0, x1, y1, z1):
    return {"command": "solid.box", "params": {"name": name, "body_name": name, "corner": [x0, y0, z0],
                                               "length": f"({x1}) - ({x0})", "width": f"({y1}) - ({y0})",
                                               "height": f"({z1}) - ({z0})", "operation": "new"}}


def _cyl(name, base, d, h, axis="Z"):
    return {"command": "solid.cylinder", "params": {"name": name, "body_name": name, "base": base, "diameter": d,
                                                    "height": h, "axis": axis, "operation": "new"}}


def keepouts(s) -> list[dict]:
    """The plugs and the cables' routes (I2). The SEN66's connector position and mating direction
    and the plugs' sizes are to confirm: the keep-outs are envelopes, 5 mm plugs out of the
    connector faces with the cable's bend in front."""
    t = lambda tt, z: f"({tt} + ({z} - lip) * sin_t) / cos_t"     # noqa: E731  y at depth tt behind the slope, height z
    mid = "sen_top - sen_up / 2"
    run0, run1 = "pt_yh - cable_gh_d / 2", "pt_yh + cable_gh_d / 2"      # the cables' line through the drawer
    b = []
    # SEN66 plug on its connector face (front), the cable's bend down, the run left, the riser
    b.append(_box("ko_sen66_plug", "plug_x0", "sen_y0 - 6.0", f"{mid} - 2.5", "plug_x1", "sen_y0", f"{mid} + 2.5"))
    b.append(_box("ko_sen66_bend", "plug_x0", "sen_y0 - 6.94", "floor_t", "plug_x1", "sen_y0 - 6.0", f"{mid} + 0.7"))
    b.append(_box("ko_sen66_bend_low", "plug_x0", run0, "floor_t", "plug_x1", "sen_y0 - 6.94", "ledge_z0 + 0.2"))
    b.append(_box("ko_cable_run", "pt_x0", run0, "floor_t", "plug_x0", run1, "floor_t + 3.0"))
    b.append(_box("ko_cable_riser", "pt_x0", run0, "floor_t + 3.0", "qw_x + cable_qw_d / 2", run1, "pt_z0"))
    # through the zone wall's drawer, up the strip behind the folded tail, over the zone wall to J2 and J4
    b.append(_cyl("ko_cable_gh", ["gh_x", "pt_yh", "pt_z0"], "cable_gh_d", "pt_z1 - pt_z0"))
    b.append(_cyl("ko_cable_qwiic", ["qw_x", "pt_yh", "pt_z0"], "cable_qw_d", "pt_z1 - pt_z0"))
    b.append({"command": "sketch.create", "params": {"name": "ko_strip_profile", "plane": "YZ", "offset": "pt_x0"}})
    b.append({"command": "sketch.line", "params": {"closed": True, "points": [
        [t("4.2", "pt_z1"), "pt_z1"], [t("6.9", "pt_z1"), "pt_z1"], [t("6.9", "zw_z1 + 0.5"), "zw_z1 + 0.5"],
        ["board_y0 + board_d - " + str(J4[0][1]), "zw_z1 + 0.5"], ["board_y0 + board_d - " + str(J4[0][1]), "zw_z1 + 2.6"],
        [t("4.2", "zw_z1 + 2.6"), "zw_z1 + 2.6"]]}})
    b += [{"command": "sketch.solve", "params": {}}, {"command": "sketch.finish", "params": {}}]
    b.append({"command": "solid.extrude", "params": {"name": "ko_strip", "body_name": "ko_strip", "sketch": "ko_strip_profile",
                                                     "distance": "strip_x1 - pt_x0", "operation": "new"}})
    bx = "board_x0"
    fy = "board_y0 + board_d"
    b.append(_box("ko_route", "strip_x1", t("6.9", "zw_z1 + 2.6") + " + 0.2", "zw_z1 + 0.5",
                  f"{bx} + {J2[0][0]} - 5.0", f"{fy} - {J4[0][1]}", "zw_z1 + 2.6"))
    b.append(_box("ko_j2_plug", f"{bx} + {J2[0][0]} - 5.0", f"{fy} - {J2[1][1]}", "board_z0 + board_t",
                  f"{bx} + {J2[0][0]}", f"{fy} - {J2[0][1]}", f"board_z0 + board_t + {B.connector_h('j_sen66')}"))
    b.append(_box("ko_j4_plug", f"{bx} + {J4[0][0]} - 5.0", f"{fy} - {J4[1][1]}", "board_z0 + board_t",
                  f"{bx} + {J4[0][0]}", f"{fy} - {J4[0][1]}", f"board_z0 + board_t + {B.connector_h('j_qwiic_aux')}"))
    tq_x = f"tongue_x1 - {TQ['center_x']}"
    b.append(_box("ko_tongue_plug", f"{tq_x} - 3.0", f"tongue_y0 + {TQ['mating_face_y']}", "tongue_z0 + tongue_t",
                  f"{tq_x} + 3.0", f"tongue_y0 + {TQ['mating_face_y']} + 4.5", f"tongue_z0 + tongue_t + {TQH}"))
    # the tongue's Qwiic cable to J4: down behind the tongue, forward under it, left along the floor in front of the
    # SEN66's cable and the left groove, then into the drawer's riser with the SEN66's cable
    qe, qw = f"tongue_y0 + {TQ['mating_face_y']} + 4.5", "cable_qw_d / 2 + 0.3"
    b.append(_box("ko_tongue_drop", f"{tq_x} - {qw}", qe, "floor_t", f"{tq_x} + {qw}", f"{qe} + 3.0", f"tongue_z0 + tongue_t + {TQH}"))
    b.append(_box("ko_tongue_under", f"{tq_x} - {qw}", "tongue_run_y0", "floor_t", f"{tq_x} + {qw}", f"{qe} + 3.0",
                  "floor_t + cable_qw_d + 0.2"))
    b.append(_box("ko_tongue_run", f"qw_x - {qw}", "tongue_run_y0", "floor_t", f"{tq_x} + {qw}", "tongue_run_y0 + cable_qw_d + 0.6",
                  "floor_t + cable_qw_d + 0.2"))
    b.append(_box("ko_tongue_jog", f"qw_x - {qw}", "tongue_run_y0", "floor_t", f"qw_x + {qw}", run1, "floor_t + 3.0"))
    return b


# I2: every closed opening a plug must pass, as (probe, the part with the opening, plug width,
# plug thickness, the opening's centre and the axis the plug moves along): none since the SFA40's lid
# went. The zone wall's drawer takes its cables from the side: no plug passes it, OPEN_EDGES below.
PLUG_PASSES = ()
OPEN_EDGES = (   # (probe, part, its region: x0, y0, z0, x1, y1, z1) from the cable's place out past the part's edge
    ("edge_drawer", "zone_wall", ("-inner_x - 1", "pt_y0", "ledge_z0", "qw_x", "pt_y1", "zw_z1 + 1")),
)


def plug_probes(s) -> list[dict]:
    """I2: each plug's section (its width along x, its thickness along y), swept along the axis it
    moves through its opening, from below the part to above it; and each open edge's free way
    out (the cable's place to past the part's edge). None of them may meet its part."""
    out = []
    for name, _, w, th, (cx, cy), _axis in PLUG_PASSES:
        out.append(_box(name, f"{cx} - {w} / 2", f"{cy} - {th} / 2", "lid_z0 - 2", f"{cx} + {w} / 2", f"{cy} + {th} / 2", "lid_z0 + lid_t + 2"))
    for name, _, (x0, y0, z0, x1, y1, z1) in OPEN_EDGES:
        out.append(_box(name, x0, y0, z0, x1, y1, z1))
    return out


AIR = {   # probe -> (path, R25 minimum, the probe's face that is the section: "x", "y" or "z")
    "air_intake_gap": ("intake: the gap behind the port face to the inlets", 77.3, "x"),
    "air_intake_front": ("intake: the sensor zone in front of the SEN66", 77.3, "x"),
    "air_outlet_ring": ("outlet: the bore through the plenum plate", 330.1, "y"),
    "air_outlet_under_well": ("outlet: the plenum past the USB-C well's tower, under its floor", None, "x"),
    "air_outlet_by_well": ("outlet: the plenum past the USB-C well's tower, in front of it", None, "x"),
    "air_outlet_mid": ("outlet: the plenum between the ring and H1", None, "x"),
    "air_outlet_mid_top": ("outlet: the plenum between the ring and H1, in front of the rib and its underside", None, "x"),
    "air_tongue_left": ("intake (M4): the band's holes in front of the tongue, out to the left", None, "x"),
    "air_tongue_right": ("intake (M4): the band's holes in front of the tongue, out to the right", None, "x"),
    # 3b-2: the air in front of every opening is free (interference 0 against every reference)
    "air_intake_band": ("intake band (front): the free air behind its row, to the tongue's front edge", None, "y"),
    "air_lsw": ("light-sensor window: the free line to the VEML7700's front edge", None, "y"),
    "air_outlet_band_l": ("outlet band, left half: the free air behind its holes, in the plenum", None, "y"),
    "air_outlet_band_r": ("outlet band, right half: the free air behind its holes, in the plenum", None, "y"),
    "air_exhaust_band": ("exhaust band: the free air behind its holes", None, "y"),
    "air_usb_axis": ("USB-C: the plug's shell, from inside the rear wall out along J1's axis", None, "y"),
}


def air_probes(s) -> list[dict]:
    """The free sections of the internal air paths (R25), from the parameters. Each must touch
    and not overlap anything; its section is its face in the flow."""
    tl = "tongue_x1 - tongue_w"
    return [
        _box("air_intake_gap", "inlet_x0", "sen_y1", "floor_t", "sen_x1", "plate_y0", "zw_z0"),
        _box("air_intake_front", "plug_x1 + 1.5", "wall + 0.1", "floor_t + 3.8", "plug_x1 + 2.0",
             "sen_y0 - sen_d_tol - clr_align - iwall", "ledge_z0"),
        _cyl("air_outlet_ring", ["outlet_x", "plate_y0", "outlet_z"], "outlet_bore_d", "iwall", axis="Y"),
        _box("air_outlet_under_well", "usb_x - 0.2", "plate_y1", "floor_t", "usb_x + 0.2", "chan_y0 - iwall", "well_z0 - iwall"),
        _box("air_outlet_by_well", "usb_x - 0.2", "plate_y1", "well_z0 - iwall", "usb_x + 0.2", "tower_y0", "zw_z0"),
        # split where the rear-wall rib's 45 deg underside meets the wall (y D - wall, z zw_z0 - 2 rib_d): under it
        # to the wall, over it in front of the rib's face
        _box("air_outlet_mid", "outlet_x + outlet_bore_d / 2 + 0.5", "plate_y1", "floor_t", "outlet_x + outlet_bore_d / 2 + 0.9",
             "D - wall", "zw_z0 - 2 * rib_d"),
        _box("air_outlet_mid_top", "outlet_x + outlet_bore_d / 2 + 0.5", "plate_y1", "zw_z0 - 2 * rib_d", "outlet_x + outlet_bore_d / 2 + 0.9",
             "D - wall - rib_d", "zw_z0"),
        _box("air_tongue_left", f"{tl} - 0.5", "wall", "tongue_z0 + tongue_t", tl, "tongue_y0", "ledge_z0"),
        _box("air_tongue_right", "tongue_x1", "wall", "tongue_z0 + tongue_t", "tongue_x1 + 0.5", "tongue_y0", "ledge_z0"),
        _box("air_intake_band", "in_f_x0 + band_web", "wall", "in_z0", "in_f_x1 - band_web", "tongue_y0", "in_z1 - rail_cap"),
        _cyl("air_lsw", ["lsw_x", "wall", "lsw_z"], "lsw_d", "tongue_y0 - wall", axis="Y"),
        _box("air_outlet_band_l", "out_x0", "D - wall - 3.0", "out_z0", "out_xm0", "D - wall", "out_z1"),
        _box("air_outlet_band_r", "out_xm1", "D - wall - 3.0", "out_z0", "out_x1", "D - wall", "out_z1"),
        _box("air_exhaust_band", "exh_x0", "D - wall - 3.0", "exh_z0", "exh_x1", "D - wall", "exh_z1"),
        _box("air_usb_axis", "usb_x - usb_sw / 2", "D - wall - 1.0", "usb_z - usb_sh / 2", "usb_x + usb_sw / 2", "D + 5.0", "usb_z + usb_sh / 2"),
    ]


# --- the openings (Task 3b-2): open area, lower edge and fit, measured on the cut geometry ----------------


def _volume(c, s) -> float:
    """Volume of a probe box or cylinder from its parameters."""
    v = s.v
    q = c["params"]
    if c["command"] == "solid.box":
        return v(q["length"]) * v(q["width"]) * v(q["height"])
    return math.pi / 4 * v(q["diameter"]) ** 2 * v(q["height"])


def opening_probes(s) -> list[tuple[dict, str, str, float]]:
    """(probe, part, band, the overlap expected (mm3)) per band hole, and the light-sensor window's. An open hole's
    probe (0.05 inside its edge, from outside its wall through it, and through the right rail's hole behind a side
    hole and airq_form.RAIL_AIR of air inside the rail) meets nothing; a blind hole's (over its skin's depth, 0.05 in from each face) meets its whole volume. They
    overlap their parts by design, so they run apart from the main interference check."""
    v = s.v
    out = []
    d = "band_d - 0.1"
    vol = lambda h: math.pi * (v("band_d") / 2 - 0.05) ** 2 * h       # noqa: E731
    for band, piece in A.band_layout(v).items():
        ou, oz = A.BAND_ORIGIN[band]
        tag = "op_" + band.replace(" ", "_")
        for i, (u, z, state) in enumerate(piece["holes"]):
            uu, zz = A._at(v, ou, u), A._at(v, oz, z)
            n = f"{tag}_{i + 1}"
            if piece["face"] == "front":
                part = "base"
                c = (_cyl(n, [uu, "-0.05", zz], d, "wall + 0.1", axis="Y") if state == "open" else
                     _cyl(n, [uu, "wall - blind_skin + 0.05", zz], d, "blind_skin - 0.1", axis="Y"))
            elif piece["face"] == "rear":
                part = "base"
                c = _cyl(n, [uu, "D - wall - 0.05", zz], d, "wall + 0.1", axis="Y")
            else:
                part = "shell"
                c = (_cyl(n, [f"tub_x - {A.RAIL_AIR}", uu, zz], d, f"W / 2 - tub_x + {A.RAIL_AIR} + 0.05", axis="X") if state == "open" else
                     _cyl(n, ["inner_x + 0.05", uu, zz], d, "blind_skin - 0.1", axis="X"))
            out.append((c, part, band, 0.0 if state == "open" else vol(v("blind_skin") - 0.1)))
    out.append((_cyl("op_lsw", ["lsw_x", "-0.05", "lsw_z"], "lsw_d - 0.1", "wall + 0.1", axis="Y"), "base", "window", 0.0))
    return out


def usb_probes(s) -> list[dict]:
    """The USB-C route's fit, each meeting nothing: `usb_in` the straight plug's overmold (usb_plug_w x usb_plug_h, on
    J1's axis) out through the rear wall, `well_in` the angled plug's envelope (plug_w, plug_out from J1's mouth,
    plug_up and plug_down) through the tower and the zone wall's notch, `chan_in` the cable (cable_d) down its channel
    from the well's floor to the bed, behind the lips."""
    return [
        _box("usb_in", "usb_x - usb_plug_w / 2", "D - wall - 0.05", "usb_z - usb_plug_h / 2", "usb_x + usb_plug_w / 2", "D + 0.05",
             "usb_z + usb_plug_h / 2"),
        _box("well_in", "usb_x - plug_w / 2", "board_y0 + board_d", "usb_z - plug_down", "usb_x + plug_w / 2",
             "board_y0 + board_d + plug_out", "usb_z + plug_up"),
        _cyl("chan_in", ["usb_x", "chan_y0 + chan_w / 2", "0.05"], "cable_d", "well_z0 - 0.1", axis="Z"),
    ]


def usb_expect(s) -> dict:
    """The material each USB probe should meet (mm3): none."""
    return {"usb_in": 0.0, "well_in": 0.0, "chan_in": 0.0}


def low_probes(s) -> list[dict]:
    """Nothing opens below grille_min_z: a box under the line over each wall's face must be all
    material. The lip and the rear wall are the base's (between the corners' rounds, over the bed bevel); the
    right side is the rail's inner skin (the base's; the snaps' release pockets lie outside it), the shell's wall
    between the base's corner wraps (its foot inside the base's side lip, its full thickness over the lip) and the
    lip, and the wraps themselves past their rounds (the seams between them are parting lines, clr_remove wide)."""
    z = "grille_min_z"
    return [_box("low_lip", "-W / 2 + r_plan", "0", "reveal", "W / 2 - r_plan", "wall", z),
            _box("low_rear_l", "-W / 2 + r_plan", "D - wall", "reveal", "chan_x0 - iwall", "D", z),
            _box("low_rear_r", "chan_x1 + iwall", "D - wall", "reveal", "W / 2 - r_plan", "D", z),
            # the cable's channel is outside air: the channel tower's walls close it from the inside
            _box("low_chan_f", "chan_x0 - iwall", "chan_y0 - iwall", "floor_t", "chan_x1 + iwall", "chan_y0", z),
            _box("low_chan_l", "chan_x0 - iwall", "chan_y0", "reveal", "chan_x0", "D", z),
            _box("low_chan_r", "chan_x1", "chan_y0", "reveal", "chan_x1 + iwall", "D", z),
            _box("low_rail", "tub_x", "wall", "0", "tub_x + rail_skin", "D - wall", z),
            _box("low_side", "inner_x", "hood_wall_yb", "floor_t", "inner_x + hood_foot_t", "hood_wall_y1", z),
            _box("low_side_up", "inner_x", "hood_wall_yb", "floor_t + side_lip_h + clr_remove", "W / 2", "hood_wall_y1", z),
            _box("low_side_lip", "W / 2 - side_lip_t", "hood_wall_y0", "floor_t", "W / 2", "hood_wall_y1", "floor_t + side_lip_h"),
            _box("low_wrap_f", "inner_x", "r_plan", "reveal", "W / 2", "wrap_d", z),
            _box("low_wrap_r", "inner_x", "D - wrap_d", "reveal", "W / 2", "D - r_plan", z)]


LOW_PARTS = {"low_lip": "base", "low_rear_l": "base", "low_rear_r": "base", "low_chan_f": "base", "low_chan_l": "base",
             "low_chan_r": "base", "low_rail": "base", "low_side": "shell", "low_side_up": "shell",
             "low_side_lip": "base",
             "low_wrap_f": "base", "low_wrap_r": "base"}


def opening_run_bodies(s) -> list[str]:
    names = [c["params"]["body_name"] for c, *_ in opening_probes(s)]
    return names + [c["params"]["body_name"] for c in usb_probes(s) + low_probes(s)]


def clear_probes(s) -> list[dict]:
    """R12 and the tongue's distances on the geometry (`inspect.clearance`): the antenna strip, the
    USB plug's overmold as probe solids from the boards' sources, against the SEN66's body; and the
    tongue's envelope against U3 and U2."""
    m = B.MAIN
    x0, z_top = "board_x0", "board_z0 + board_t"
    mod = m["antenna"]["module_body"]
    mh = B.module_h()
    (ux0, uy0), (ux1, uy1) = B.layout_part("U2")["box"]
    dev_y = lambda yy: f"(board_y0 + board_d - {yy})"          # noqa: E731
    b = [
        _box("cl_antenna", f"{x0} + {mod[0][0]}", dev_y(mod[0][1]), z_top, f"{x0} + {mod[1][0]}", dev_y(0), f"{z_top} + {mh}"),
        _box("cl_u3", f"{x0} + {mod[0][0]}", dev_y(mod[1][1]), z_top, f"{x0} + {mod[1][0]}", dev_y(mod[0][1]), f"{z_top} + {mh}"),
        _box("cl_u2", f"{x0} + {ux0}", dev_y(uy1), z_top, f"{x0} + {ux1}", dev_y(uy0), f"{z_top} + {m['max_part_height']}"),
        _box("cl_tongue", "tongue_x1 - tongue_w", "tongue_y0", "tongue_z0", "tongue_x1", "tongue_y0 + tongue_dp",
             "tongue_z0 + tongue_t + tongue_parts_h"),
        _box("cl_usb_plug", "usb_x - usb_plug_w / 2", dev_y(0), "usb_z - usb_plug_h / 2", "usb_x + usb_plug_w / 2", "D + 20.0",
             "usb_z + usb_plug_h / 2"),
    ]
    return b


CLEAR_PAIRS = {   # distance label -> (the probes, the bodies they are measured against)
    "antenna_to_sen66": (("cl_antenna",), ("sen66_body",)),
    "antenna_to_usb_plug": (("cl_antenna",), ("cl_usb_plug",)),
    "tongue_to_u3": (("cl_tongue",), ("cl_u3",)),
    "tongue_to_u2": (("cl_tongue",), ("cl_u2",)),
}


def sweeps(s, riders: tuple = SHELL_RIDERS) -> list[dict]:
    """The shell's way on (I1): it is lowered along -z onto the assembled base: the whole shell is copied
    at raised steps, with the parts that ride in it (SHELL_RIDERS: the light guide, `led_mask`, `gap_stop`)."""
    b = []
    for dz in SWEEP_DZ:
        b.append({"command": "solid.move", "params": {"name": f"shell_up_{dz}", "bodies": ["shell"], "translate": [0, 0, dz],
                                                      "copy": True, "body_name": f"shell_up_{dz}"}})
        # 3b-1: the light guide and the two foam stops ride in the shell (stuck on the panel): their raised copies must
        # clear the base, the board and the cables too
        for body, tag in riders:
            b.append({"command": "solid.move", "params": {"name": f"{tag}_up_{dz}", "bodies": [body], "translate": [0, 0, dz],
                                                          "copy": True, "body_name": f"{tag}_up_{dz}"}})
    return b


def catch_trims(s) -> list[dict]:
    """Cut the snaps' catches off the shell's raised copies (as snapfit.barb_trims does the mini's barbs): a catch
    camming over the rail and the zone wall on its 45 deg lead-in is how the hood goes on, not a collision; the beams
    stay in their walls, so the copies still show the way clear. The catches' fit is checked at rest."""
    out = []
    for dz in SWEEP_DZ:
        body = f"shell_up_{dz}"
        for sn in H.SNAPS:
            x0, x1 = ("inner_x - lock_d - 0.2", "inner_x") if sn["side"] == "R" else ("-inner_x", "-inner_x + lock_d + 0.2")
            Y = sn["y"]
            out.append({"command": "solid.box", "params": {
                "name": f"{body} trim catch {sn['side']}{sn['n']}", "corner": [x0, f"{Y} - catch_dy0 - 0.5", f"snap_z0 - snap_w + {dz}"],
                "length": f"({x1}) - ({x0})", "width": "catch_dy0 + catch_dy1 + 1", "height": "snap_hold_z + 0.2 - (snap_z0 - snap_w)",
                "operation": "cut", "targets": [body]}})
    return out


NUDGE = 0.05            # review N1: the shell nudged this far each way (less than clr_remove)
NUDGES = {"shell_nx_m": (-NUDGE, 0, 0), "shell_nx_p": (NUDGE, 0, 0), "shell_ny_m": (0, -NUDGE, 0),
          "shell_ny_p": (0, NUDGE, 0), "shell_nz_m": (0, 0, -NUDGE), "shell_nz_p": (0, 0, NUDGE)}
NUDGE_PARTS = ("base", "zone_wall")
# the shell's datums: only these nudges may meet the base, and only on these faces (N1)
NUDGE_DATUMS = {"shell_ny_p": ("y", "D - wall"), "shell_nz_m": ("z", "floor_t")}


def nudges(s) -> list[dict]:
    """Review N1: copies of the shell moved NUDGE along +-x, +-y, +-z. The shell is seated on two
    datums, the floor (z) and the rear wall's front face (y); everywhere else it keeps clr_remove
    from the base, so only the copy pushed into a datum may meet the base, and only on that face."""
    return [{"command": "solid.move", "params": {"name": n, "bodies": ["shell"], "translate": list(t), "copy": True,
                                                 "body_name": n}} for n, t in NUDGES.items()]


# --- the shell face (Task 3b-1): probes in the face frame (x, s up the slope, t into the case) ----------
FACE_PARTS = ("shell", "dot", "adapter_keeper")          # parts the face probes are checked against (3b-1 adds the others as they appear)


def sbox(s, name: str, x0: str, x1: str, s0: str, s1: str, t0: str, t1: str, join_to: str | None = None) -> list[dict]:
    """A new body `name` (or, with `join_to`, a piece joined to that body): the box x0..x1, s0..s1,
    t0..t1 in the face frame (sketch on the slope plane t0 deep, extruded to t1). Every bound is an
    expression over the design's parameters."""
    y0, y1 = F.ys(s0), F.ys(s1)
    sk = f"{name}_sk"
    ex = {"name": name if not join_to else f"{join_to}_{name}", "sketch": sk, "distance": f"({t1}) - ({t0})", "direction": "negative"}
    ex.update({"operation": "join", "targets": [join_to]} if join_to else {"body_name": name, "operation": "new"})
    return [
        {"command": "sketch.create", "params": {"name": sk, "plane": F.slope_plane(s), "offset": F.toff(t0)}},
        {"command": "sketch.line", "params": {"closed": True, "points": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]}},
        {"command": "sketch.solve", "params": {}}, {"command": "sketch.finish", "params": {}},
        {"command": "solid.extrude", "params": ex}]


def spoly(s, name: str, pts: list[tuple[str, str]], t0: str, t1: str, join_to: str | None = None) -> list[dict]:
    """Like `sbox` for a polygon: points (x, s) in the face frame, expressions."""
    sk = f"{name}_sk"
    ex = {"name": name if not join_to else f"{join_to}_{name}", "sketch": sk, "distance": f"({t1}) - ({t0})", "direction": "negative"}
    ex.update({"operation": "join", "targets": [join_to]} if join_to else {"body_name": name, "operation": "new"})
    return [
        {"command": "sketch.create", "params": {"name": sk, "plane": F.slope_plane(s), "offset": F.toff(t0)}},
        {"command": "sketch.line", "params": {"closed": True, "points": [[x, F.ys(sv)] for x, sv in pts]}},
        {"command": "sketch.solve", "params": {}}, {"command": "sketch.finish", "params": {}},
        {"command": "solid.extrude", "params": ex}]


def ffc_pieces(s) -> list[tuple[str, list[tuple[str, str]], str, float]]:
    """The FFC keep-out's pieces: (name, polygon (x, s) in the face frame, layer, volume): the four
    layers, each cut by its crease lines (45 degrees across the ribbon), so the folds' triangles are
    where the ribbon is. The layers touch (a fold has no air), so the pieces do not overlap; the bend
    over to J7 is `ffc_bend`."""
    v = s.v
    w, th = v("ffc_w"), v("ffc_t")
    h = "ffc_w / 2"
    x1, x3, sa, sc = "ffc_x_c1", "ffc_xc", "adapter_s", "ffc_s_c3"
    pieces = {
        "a": ([("ffc_x_m", f"{sa} - {h}"), (f"{x1} + {h}", f"{sa} - {h}"), (f"{x1} - {h}", f"{sa} + {h}"), ("ffc_x_m", f"{sa} + {h}")], "ffc_t_a"),
        "b": ([(f"{x1} - {h}", f"{sa} + {h}"), (f"{x1} + {h}", f"{sa} - {h}"), (f"{x1} + {h}", f"{sc} - {h}"), (f"{x1} - {h}", f"{sc} + {h}")], "ffc_t_b"),
        "c": ([(f"{x1} + {h}", f"{sc} - {h}"), (f"{x3} - {h}", f"{sc} - {h}"), (f"{x3} + {h}", f"{sc} + {h}"), (f"{x1} - {h}", f"{sc} + {h}")], "ffc_t_c"),
        "d": ([(f"{x3} - {h}", f"{sc} - {h}"), (f"{x3} + {h}", f"{sc} + {h}"), (f"{x3} + {h}", "ffc_s_b0"), (f"{x3} - {h}", "ffc_s_b0")], "ffc_t_d")}
    out = []
    for k, (pts, layer) in pieces.items():
        xy = [(v(x), v(y)) for x, y in pts]
        area = 0.5 * abs(sum(xy[i][0] * xy[(i + 1) % len(xy)][1] - xy[(i + 1) % len(xy)][0] * xy[i][1] for i in range(len(xy))))
        out.append((k, pts, layer, area * th))
    return out


def ffc_folds(s) -> list[dict]:
    """The folds of the FFC keep-out, found from its pieces' outlines and depths (not from how many there are):
    wherever two pieces of the ribbon share an edge in the face's (x, s) plane but lie at different depths, the
    ribbon turns over on that edge, folded flat (a crease). Returns one {pieces, crease: its two end points (x, s),
    angle: the crease to x (deg), dt: the depth step} per fold, in route order."""
    v = s.v
    pcs = [(k, [(v(x), v(y)) for x, y in pts], v(layer)) for k, pts, layer, _ in ffc_pieces(s)]
    out = []
    for i, (ka, pa, ta) in enumerate(pcs):
        for kb, pb, tb in pcs[i + 1:]:
            shared = [p for p in pa if any(math.dist(p, q) < 1e-6 for q in pb)]
            if len(shared) == 2 and abs(ta - tb) > 1e-6:
                (x0, s0), (x1, s1) = shared
                ang = math.degrees(math.atan2(abs(s1 - s0), abs(x1 - x0)))
                out.append({"pieces": (ka, kb), "crease": shared, "angle": ang, "dt": tb - ta})
    return out


def ffc_bend(s) -> tuple[list[list[float]], float]:
    """The bend over to J7 as a closed polygon in (y, z) (the ribbon's section along its centre line,
    thickness ffc_t) and its area."""
    v = s.v
    g = F.ffc_geometry(v, v("ffc_s_c3"))
    pts = F.ffc_path(v, g)
    h = v("ffc_t") / 2
    left = [[y - h * math.sin(a), z + h * math.cos(a)] for y, z, a in pts]
    right = [[y + h * math.sin(a), z - h * math.cos(a)] for y, z, a in pts]
    poly = left + right[::-1]
    area = 0.5 * abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly))))
    return poly, area


def ffc_body(s) -> list[dict]:
    """`ref_ffc`: the FFC keep-out, one body (12.5 x 0.3, bends of centre-line radius ffc_r), from
    the adapter's mouth to J7's mouth."""
    cmds = []
    for i, (k, pts, layer, _) in enumerate(ffc_pieces(s)):
        cmds += spoly(s, "ref_ffc" if i == 0 else f"ffc_{k}", pts, f"{layer} - ffc_t / 2", f"{layer} + ffc_t / 2", join_to=None if i == 0 else "ref_ffc")
    poly, _ = ffc_bend(s)
    cmds += [{"command": "sketch.create", "params": {"name": "ffc_bend_sk", "plane": "YZ", "offset": "ffc_xc - ffc_w / 2"}},
             {"command": "sketch.line", "params": {"closed": True, "points": [[round(y, 5), round(z, 5)] for y, z in poly]}},
             {"command": "sketch.solve", "params": {}}, {"command": "sketch.finish", "params": {}},
             {"command": "solid.extrude", "params": {"name": "ffc_bend", "sketch": "ffc_bend_sk", "distance": "ffc_w",
                                                     "operation": "join", "targets": ["ref_ffc"]}}]
    return cmds


def ffc_volume(s) -> float:
    return sum(p[3] for p in ffc_pieces(s)) + ffc_bend(s)[1] * s.v("ffc_w")


def face_probes(s) -> list[dict]:
    """Probes over the window and the pocket: the shell may overlap them only where the face's
    solid (3b-1: window, panel pocket, hatched block's room)."""
    b = []
    # window: open over the active area; solid in a 1 mm ring round it (to the chamfer's depth);
    # the chamfer shows as the ring's missing volume
    b += sbox(s, "fp_win_open", "win_x0", "win_x1", "win_s0", "win_s1", "0", "bezel")
    b += sbox(s, "fp_win_ring", "win_x0 - 1", "win_x1 + 1", "win_s0 - 1", "win_s1 + 1", "win_open_t + 0.05", "bezel")
    b += sbox(s, "fp_win_cham", "win_x0 - 1", "win_x1 + 1", "win_s0 - 1", "win_s1 + 1", "0", "win_open_t")
    # pocket: the panel's envelope with clr_remove all round, and the hatched block's room
    b += sbox(s, "fp_pocket", "panel_x0 - block_out - clr_remove", "panel_x0 + panel_l + clr_remove",
              "panel_s0 - clr_remove", "panel_s0 + panel_w + clr_remove", "bezel", "bezel + panel_t")
    b += sbox(s, "fp_block", "panel_x0 - block_out", "panel_x0",
              f"panel_s0 + panel_w - {_EPD('block_y1')}", f"panel_s0 + panel_w - {_EPD('block_y0')}", "bezel", "bezel + panel_t")
    # adapter holder: clr_remove over the board's upper edge, the arm's lower face 0.05 in
    b += sbox(s, "fp_hold", "adapter_x - ad_l / 2", "adapter_x + ad_l / 2", "adapter_s + ad_w / 2", "hold_s0 + 0.05", "hold_t0", "hold_t1")
    # 3b-1 feature 4: the flexure's beam, its hard stop and the pad rod's end
    b += sbox(s, "fp_beam", "flex_x0 + 0.5", "flex_x1 - 0.5", "flex_s0 + 1", "flex_s0 + 2", "0", "wall + 0.3")
    b.append(_box("fp_pad_end", "sw_x - 0.5", "y_pad - 0.1", "sw_z - 0.5", "sw_x + 0.5", "y_pad", "sw_z + 0.5"))
    b.append(_box("fp_pad_gap", "sw_x - 0.5", "y_pad", "sw_z - 0.5", "sw_x + 0.5", "sw_tip", "sw_z + 0.5"))
    return b


def face_pairs(s) -> list[list[str]]:
    """The face probes' own pairs (excluded from the check: probes may overlap each other)."""
    names = [c["params"]["body_name"] for c in face_probes(s) if c["params"].get("body_name")]
    return [[a, c] for i, a in enumerate(names) for c in names[i + 1:]]


def face_volumes(face: dict) -> dict:
    """{(probe, part): overlap volume} from the face run."""
    out = {}
    for p in face["interferences"]:
        a, b = (p["a"], p["b"]) if p["a"].startswith("fp_") else (p["b"], p["a"])
        out[(a, b)] = out.get((a, b), 0.0) + p["volume_mm3"]
    return out


# --- light paths (3b-1 feature 3): the guide's light against the crease, the light sensor and U4 -------
def _clip_len(p, q, poly) -> float:
    """Length of the segment p->q inside the simple polygon `poly` (list of (y, z))."""
    ts = [0.0, 1.0]
    (py, pz), (qy, qz) = p, q
    dy, dz = qy - py, qz - pz
    n = len(poly)
    for i in range(n):
        (ay, az), (by, bz) = poly[i], poly[(i + 1) % n]
        ey, ez = by - ay, bz - az
        den = dy * ez - dz * ey
        if abs(den) < 1e-12:
            continue
        t = ((ay - py) * ez - (az - pz) * ey) / den
        u = ((ay - py) * dz - (az - pz) * dy) / den
        if 0 <= t <= 1 and 0 <= u <= 1:
            ts.append(t)
    ts = sorted(set(ts))

    def inside(y, z):
        c = False
        for i in range(n):
            (ay, az), (by, bz) = poly[i], poly[(i + 1) % n]
            if (az > z) != (bz > z) and y < ay + (z - az) * (by - ay) / (bz - az):
                c = not c
        return c
    total = 0.0
    for a, b in zip(ts, ts[1:]):
        m = (a + b) / 2
        if inside(py + dy * m, pz + dz * m):
            total += (b - a) * math.hypot(dy, dz)
    return total


def _opaque_len(p, q, polys) -> float:
    """Length of p->q inside any of the (non-overlapping) opaque polygons."""
    return sum(_clip_len(p, q, poly) for poly in polys)


def section_polys(s) -> dict:
    """The opaque parts in the section at the light sensor's x (the sensor is under the line's
    right end), as (y, z) polygons: what a ray from the guide to the sensor, to the lip's window or
    to the crease's open end must cross."""
    v = s.v
    sn, c, lip = v("sin_t"), v("cos_t"), v("lip")
    yz = lambda sv, tv: (sv * sn + tv * c, lip + sv * c - tv * sn)   # noqa: E731
    box = lambda y0, y1, z0, z1: [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]   # noqa: E731
    w, hz, dz = v("wall"), v("lsw_z"), v("lsw_d") / 2
    zw = [(v("ledge_y0"), v("ledge_z0")), (v(C.yb("ledge_z0")), v("ledge_z0")), (v(C.yb("zw_z0")), v("zw_z0")),
          (v("D - wall - clr_remove"), v("zw_z0")), (v("D - wall - clr_remove"), v("zw_z1")), (v(C.yf("zw_z1")), v("zw_z1")),
          (v(C.yf("ledge_z1")), v("ledge_z1")), (v("ledge_y0"), v("ledge_z1"))]
    z_bot = lip + v("crease_gap")                                      # the shell's lowest plane
    s_slot0, s_slot1 = v("led_s0"), v("led_s1")
    y_out = (z_bot - lip) / c * sn                                     # the outer face at z_bot
    low_out = yz(s_slot0, 0.0)
    t_cut = (low_out[1] - z_bot) / sn                                  # along the slot's lower face down to z_bot
    return {
        "lip_low": box(0, w, 0, hz - dz),
        "lip_high": [(0, hz + dz), (w, hz + dz), (w, lip - v("lap_h")), (v("lap_y0"), lip - v("lap_h")), (v("lap_y0"), lip), (0, lip)],
        "crease_lap": [(v("lap_y0 + crease_gap"), z_bot), (w, z_bot), (w, v("lip - lap_h + crease_gap")),
                       (v("lap_y0 + crease_gap + (lap_h - crease_gap) * tan(lap_tilt)"), v("lip - lap_h + crease_gap"))],
        "zone_wall": zw,
        "face_below_slot": [(y_out, z_bot), low_out, yz(s_slot0, t_cut)],
        "face_bar": [yz(s_slot1, 0.0), yz(v("panel_s0 - clr_remove"), 0.0), yz(v("panel_s0 - clr_remove"), w), yz(s_slot1, w)],
    }


def guide_outline(s) -> list[tuple[float, float]]:
    """The guide's cross-section as one simple polygon in (s, t): tongue, bar and leg joined
    (the build's `airq.guide_profile_pts` pieces, as they overlap: the bar's bottom facet meets the tongue's back
    0.1 above the bar's front)."""
    v = s.v
    return [(v("led_s0") + v("gd_tg"), v("gd_rec")), (v("led_s1") - v("gd_tg"), v("gd_rec")),
            (v("led_s1") - v("gd_tg"), v("gd_t0")), (v("gd_sf"), v("gd_t0")), (v("gd_sb"), v("gd_tb")),
            (v("gd_sc"), v("gd_tc")), (v("gd_sk"), v("gd_t1")), (v("gd_s0"), v("gd_t1")), (v("gd_sg") + 0.1, v("gd_t0") + 0.1),
            (v("gd_sg"), v("gd_t0") + 0.1), (v("led_s0") + v("gd_tg"), v("gd_tk"))]


def guide_surface_points(s, n: int = 12) -> list[tuple[float, float]]:
    """Sample points (y, z) on the light guide's surfaces in the section, except the exit face (the
    light is meant to leave there, outside): every edge of `guide_outline` but the first."""
    v = s.v
    sn, c, lip = v("sin_t"), v("cos_t"), v("lip")
    yz = lambda sv, tv: (sv * sn + tv * c, lip + sv * c - tv * sn)   # noqa: E731
    poly = guide_outline(s)
    pts = []
    for i in range(1, len(poly)):                                    # edge 0 is the exit face
        (a0, b0), (a1, b1) = poly[i], poly[(i + 1) % len(poly)]
        for j in range(n + 1):
            f = j / n
            pts.append(yz(a0 + (a1 - a0) * f, b0 + (b1 - b0) * f))
    return pts


CRIT_DEG = 39.6                  # PETG (n 1.57) against air, the critical angle
N_PETG = 1.57
N_PAD = 1.47                     # the acrylic adhesive pad on the bar's front (it frustrates TIR under asin(1.47 / 1.57))


def guide_prisms(s) -> list[dict]:
    """The guide's pieces as built (`airq.GUIDE_PIECES`): {name, poly: (s, t) profile, x: (x0, x1),
    kinds: {edge index: face name}, sign: the profile's winding}. The profile's edge i runs from point i to
    point i + 1."""
    v = s.v
    pc = airq.guide_profile_pts()
    kinds = {"tongue": {0: "exit"}, "low": {0: "bar_front", 3: "bottom_facet"}, "leg": {1: "foot_facet", 2: "entry"}}
    names = {"Guide tongue": "tongue", "Guide low": "bar", "Guide leg 1": "D1 foot", "Guide leg 2": "D2 foot"}
    out = []
    for n, k, x0, x1 in airq.GUIDE_PIECES:
        poly = [(v(a), v(b)) for a, b in pc[k]]
        area2 = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
        out.append({"name": names[n], "poly": poly, "x": (v(x0), v(x1)), "kinds": kinds[k], "sign": 1 if area2 > 0 else -1})
    return out


def _in_prisms(prisms, P) -> bool:
    return any(p["x"][0] <= P[0] <= p["x"][1] and _inside(p["poly"], P[1], P[2]) for p in prisms)


def _fresnel_t(cos_i: float, n1: float, n2: float) -> float:
    """Unpolarised Fresnel transmittance from n1 into n2 at incidence cos_i (0 past the critical angle)."""
    sin_t = n1 / n2 * math.sqrt(max(0.0, 1 - cos_i * cos_i))
    if sin_t >= 1:
        return 0.0
    cos_t = math.sqrt(1 - sin_t * sin_t)
    rs = ((n1 * cos_i - n2 * cos_t) / (n1 * cos_i + n2 * cos_t)) ** 2
    rp = ((n1 * cos_t - n2 * cos_i) / (n1 * cos_t + n2 * cos_i)) ** 2
    return 1 - (rs + rp) / 2


def _next_exit(prisms, P, D):
    """The nearest point where the ray P + l D (face frame x, s, t) leaves the union of the prisms:
    (l, outward unit normal, face name), or None."""
    cands = []
    for p in prisms:
        poly, (xa, xb) = p["poly"], p["x"]
        n = len(poly)
        for i in range(n):
            (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
            ex, ey = bx - ax, by - ay
            den = D[1] * ey - D[2] * ex
            if abs(den) < 1e-14:
                continue
            lam = ((ax - P[1]) * ey - (ay - P[2]) * ex) / den
            u = ((ax - P[1]) * D[2] - (ay - P[2]) * D[1]) / den
            if lam > 1e-9 and -1e-9 <= u <= 1 + 1e-9 and xa - 1e-9 <= P[0] + lam * D[0] <= xb + 1e-9:
                ln = math.hypot(ex, ey)
                cands.append((lam, (0.0, p["sign"] * ey / ln, -p["sign"] * ex / ln), p["kinds"].get(i, p["name"] + " side")))
        for xe, nx in ((xa, -1.0), (xb, 1.0)):
            if abs(D[0]) > 1e-14:
                lam = (xe - P[0]) / D[0]
                if lam > 1e-9 and _inside(poly, P[1] + lam * D[1], P[2] + lam * D[2]):
                    cands.append((lam, (nx, 0.0, 0.0), p["name"] + " end"))
    for lam, nrm, kind in sorted(cands, key=lambda q: q[0]):
        if not _in_prisms(prisms, [P[k] + (lam + 1e-6) * D[k] for k in range(3)]):
            return lam, nrm, kind
    return None


def guide_delivery(s, pad: bool = False, n_rays: int = 20000, seed: int = 1, max_bounce: int = 200) -> dict:
    """R48 (analytic: a 3-D Monte Carlo ray trace in Python, not a print): the light guide as built (the four
    prisms of `guide_prisms`) with every face bare: PETG (n 1.57) against air, total internal reflection where
    the incidence is at least the critical angle (39.6 deg), else the ray leaves the guide. Per LED (D1, D2):
    `n_rays` Lambertian rays from its 4 x 2 light face cross the gd_clr air gap; those that meet its foot's
    entry face refract in (Snell; the Fresnel transmittance is the ray's weight) and are followed, reflection by
    reflection, until they leave. A ray leaving through the tongue's front face (the exit) is delivered, times
    the exit's Fresnel transmittance; one leaving anywhere else is lost (its partial reflection is dropped:
    conservative). With `pad`, the 0.2 adhesive pad (n 1.47) on the bar's front behind the panel (s >= panel_s0,
    worst case: the pad over all of it) takes every ray that meets it under asin(1.47 / 1.57).
    Returns {leds: {D1, D2: {fraction of the LED's emission delivered, rays entered, rays delivered}}, lit_x: the
    lowest and highest x a delivered ray leaves at, lit_x90: the x span of the middle 90 % of them, bins: delivered
    rays in 10 equal bins over the exit's length, exit_x: the exit's x range, min_reflections: the fewest
    reflections of any delivered ray, lost: where the others went}."""
    import random
    v = s.v
    rng = random.Random(seed)
    sn, c, lip = v("sin_t"), v("cos_t"), v("lip")
    crit, pad_crit = math.radians(CRIT_DEG), math.asin(N_PAD / N_PETG)
    prisms = guide_prisms(s)
    by_name = {p["name"]: p for p in prisms}
    ye, yf, zc, hh, hw = v("gd_y_e"), v("board_y0"), v("led_z"), v("led_face_h") / 2, v("led_face_w") / 2
    leg = by_name["D1 foot"]["poly"]
    win_z = sorted(lip + sv * c - tv * sn for sv, tv in leg[2:4])            # the entry face's z extent (edge 2)
    x_lo, x_hi = by_name["tongue"]["x"]
    out_leds, xs, lost, min_ref = {}, [], {}, None
    for i in (1, 2):
        cx = v(f"led_d{i}_x")
        foot = by_name[f"D{i} foot"]
        w_sum, entered, hits = 0.0, 0, 0
        for _ in range(n_rays):
            r1, r2 = rng.random(), rng.random()                             # Lambertian about -y
            ph, sr = 2 * math.pi * r1, math.sqrt(r2)
            d = (sr * math.cos(ph), -math.sqrt(1 - r2), sr * math.sin(ph))
            p0 = (cx + rng.uniform(-hw, hw), yf, zc + rng.uniform(-hh, hh))
            k = (ye - yf) / d[1]
            q = (p0[0] + k * d[0], ye, p0[2] + k * d[2])
            if not (foot["x"][0] <= q[0] <= foot["x"][1] and win_z[0] <= q[2] <= win_z[1]):
                lost["missed the entry face"] = lost.get("missed the entry face", 0) + 1
                continue
            entered += 1
            w = _fresnel_t(-d[1], 1.0, N_PETG)
            dx, dz = d[0] / N_PETG, d[2] / N_PETG                            # Snell across the plane y = gd_y_e
            dw = (dx, -math.sqrt(max(0.0, 1 - dx * dx - dz * dz)), dz)
            D = [dw[0], dw[1] * sn + dw[2] * c, dw[1] * c - dw[2] * sn]
            P = [q[0] + 1e-6 * D[0], q[1] * sn + (q[2] - lip) * c + 1e-6 * D[1], q[1] * c - (q[2] - lip) * sn + 1e-6 * D[2]]
            fate = "max reflections"
            for nref in range(max_bounce):
                h = _next_exit(prisms, P, D)
                if h is None:
                    fate = "no exit found"
                    break
                lam, nrm, kind = h
                P = [P[k] + lam * D[k] for k in range(3)]
                cosi = sum(D[k] * nrm[k] for k in range(3))
                inc = math.acos(max(-1.0, min(1.0, cosi)))
                if pad and kind == "bar_front" and P[1] >= v("panel_s0") and inc < pad_crit:
                    fate = "into the adhesive pad"
                    break
                if inc < crit:
                    if kind == "exit":
                        fate = "delivered"
                        w_sum += w * _fresnel_t(cosi, N_PETG, 1.0)
                        hits += 1
                        xs.append(P[0])
                        min_ref = nref if min_ref is None else min(min_ref, nref)
                    else:
                        fate = "left through " + kind
                    break
                D = [D[k] - 2 * cosi * nrm[k] for k in range(3)]
                P = [P[k] + 1e-7 * D[k] for k in range(3)]
            if fate != "delivered":
                lost[fate] = lost.get(fate, 0) + 1
        out_leds[f"D{i}"] = {"fraction": w_sum / n_rays, "entered": entered, "delivered": hits}
    bins = [0] * 10
    for x in xs:
        bins[min(9, int((x - x_lo) / (x_hi - x_lo) * 10))] += 1
    xs.sort()
    span90 = (xs[int(0.05 * (len(xs) - 1))], xs[int(0.95 * (len(xs) - 1))]) if xs else None
    return {"leds": out_leds, "lit_x": (xs[0], xs[-1]) if xs else None, "lit_x90": span90, "bins": bins, "exit_x": (x_lo, x_hi),
            "min_reflections": min_ref, "lost": dict(sorted(lost.items())), "pad": pad, "rays_per_led": n_rays}


def light_paths(s) -> dict:
    """The least opaque length (mm) along any straight line from the guide's surfaces (not its exit
    face) to: the light sensor (the VEML7700's window, behind the lip), the lip's window hole
    (outside) and the crease's open end (the parting line's front, behind which the hood's lap rib hangs into the lip's step). In the section at the sensor's x; lines at other x are longer.
    Returns {target: (length, (source, target point))}."""
    v = s.v
    polys = list(section_polys(s).values())
    src = guide_surface_points(s) + [(v("board_y0"), v("led_z") + v("led_face_h") * (k / 4 - 0.5)) for k in range(5)]   # + the LED faces
    hz, dz = v("lsw_z"), v("lsw_d") / 2
    lip, cr = v("lip"), v("crease_gap")
    targets = {
        "sensor": [(v("tongue_y0") + 0.25, hz)],
        "lip_window": [(0.0, hz + dz * k / 4) for k in range(-4, 5)],
        "crease_front": [(v("crease_y0") + 0.005, lip + z) for z in (0.01, cr / 2, cr - 0.01)],
    }
    out = {}
    for name, ts in targets.items():
        best = (1e9, None)
        for p in src:
            for q in ts:
                ln = _opaque_len(p, q, polys)
                if ln < best[0]:
                    best = (ln, (p, q))
        out[name] = best
    return out


def ms5611_sight(s, stops: bool = True) -> dict:
    """R13 / R50 (arithmetic: exact straight lines against the opaque obstacles, not a SolidCraft ray trace):
    `unblocked` counts the straight lines to the MS5611's port (U4) that nothing opaque stops (0 is the pass).
    - LED faces (all four): each emits into -y only and U4 is behind them, so no line in the hemisphere.
    - The guide's entry faces (each foot's entry plane in front of D1 and D2, its whole area).
    - Every exposed face of the guide's four prisms whose outward half-space holds U4, the side and end faces
      included, sampled at fine x (`guide_surface_sight`).
    The obstacles (`sight_obstacles`) are the zone wall, the four LED bodies, the board, `led_mask` over D3 and D4,
    and `gap_stop` over the gap between the D1 and D2 feet (R50: without it, lines from the D2 foot's tail-side face
    pass between D1 and D2 to U4; `stops=False` leaves it out to show that)."""
    v = s.v
    sn, c, lip = v("sin_t"), v("cos_t"), v("lip")
    tgt = u4_port(s)
    obst = sight_obstacles(s, stops)
    w, hh, yf, zc = v("led_face_w"), v("led_face_h"), v("board_y0"), v("led_z")
    prisms = {p["name"]: p for p in guide_prisms(s)}
    n = 6
    count = {"led_faces": 0, "entry_windows": 0}
    un = {"led_faces": 0, "entry_windows": 0}
    for i in range(1, 5):
        cx = v(f"led_d{i}_x")
        for a in range(n + 1):
            for b in range(n + 1):
                p = (cx - w / 2 + w * a / n, yf, zc - hh / 2 + hh * b / n)
                count["led_faces"] += 1
                # a LED face emits into -y only: U4 is behind it, so only lines in that hemisphere count
                if tgt[1] - p[1] <= 0 and not _sight_blocked(s, obst, p, tgt):
                    un["led_faces"] += 1
    for i in (1, 2):                                                 # D3, D4: behind led_mask
        foot = prisms[f"D{i} foot"]
        (s0, t0), (s1, t1) = foot["poly"][2], foot["poly"][3]        # the entry face (edge 2)
        x0, x1 = foot["x"]
        for a in range(n + 1):
            for b in range(n + 1):
                sv, tv = s0 + (s1 - s0) * b / n, t0 + (t1 - t0) * b / n
                p = (x0 + (x1 - x0) * a / n, sv * sn + tv * c, lip + sv * c - tv * sn)
                count["entry_windows"] += 1
                if not _sight_blocked(s, obst, p, tgt):
                    un["entry_windows"] += 1
    surf = guide_surface_sight(s, stops=stops)
    count["guide_faces"], un["guide_faces"] = surf["all"][0], surf["all"][1]
    return {"target": tgt, "samples": count, "unblocked": un, "faces": surf}


def _inside(poly, y, z) -> bool:
    c = False
    for i in range(len(poly)):
        (ay, az), (by, bz) = poly[i], poly[(i + 1) % len(poly)]
        if (az > z) != (bz > z) and y < ay + (z - az) * (by - ay) / (bz - az):
            c = not c
    return c


def _seg_box(p, q, lo, hi) -> bool:
    """Does the segment p -> q pass through the inside of the box lo .. hi (more than touch it)?"""
    t0, t1 = 0.0, 1.0
    for k in range(3):
        d = q[k] - p[k]
        if abs(d) < 1e-12:
            if p[k] <= lo[k] + 1e-9 or p[k] >= hi[k] - 1e-9:
                return False
            continue
        a, b = (lo[k] - p[k]) / d, (hi[k] - p[k]) / d
        t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
    return t0 < t1 - 1e-9


def _seg_prism(s, p, q, poly, xa, xb) -> bool:
    """Does the segment p -> q (world) pass through the prism of the face-frame profile `poly` ((s, t)) from x xa
    to xb (more than touch it)?"""
    v = s.v
    sn, c, lip = v("sin_t"), v("cos_t"), v("lip")
    d = q[0] - p[0]
    if abs(d) < 1e-12:
        if not xa < p[0] < xb:
            return False
        t0, t1 = 0.0, 1.0
    else:
        a, b = (xa - p[0]) / d, (xb - p[0]) / d
        t0, t1 = max(0.0, min(a, b)), min(1.0, max(a, b))
    if t0 >= t1 - 1e-9:
        return False

    def st(f):
        y, z = p[1] + (q[1] - p[1]) * f, p[2] + (q[2] - p[2]) * f
        return y * sn + (z - lip) * c, y * c - (z - lip) * sn
    return _clip_len(st(t0), st(t1), poly) > 1e-6


def u4_port(s) -> tuple[float, float, float]:
    """The MS5611's (U4's) port: over its centre on the board, 1.0 above the board's top (the package's height,
    datasheet; the port is in its lid)."""
    v = s.v
    u4 = B.layout_part("U4")["center"]
    return v("board_x0") + u4[0], v("board_y0") + v("board_d") - u4[1], v("board_z0") + v("board_t") + 1.0


def sight_obstacles(s, stops: bool = True) -> list[tuple]:
    """R13's opaque obstacles between the guide and U4: ("poly", (y, z) polygon) for the zone wall's section (it
    runs the whole width); ("box", lo, hi) for the four LED bodies and the board; ("prism", (s, t) profile, x0, x1)
    for the black foam `led_mask` and, with `stops`, `gap_stop` (`airq_face.foam_stops`)."""
    v = s.v
    zw = [(v("ledge_y0"), v("ledge_z0")), (v(C.yb("ledge_z0")), v("ledge_z0")), (v(C.yb("zw_z0")), v("zw_z0")),
          (v("D - wall - clr_remove"), v("zw_z0")), (v("D - wall - clr_remove"), v("zw_z1")), (v(C.yf("zw_z1")), v("zw_z1")),
          (v(C.yf("ledge_z1")), v("ledge_z1")), (v("ledge_y0"), v("ledge_z1"))]
    w, hh, dep = v("led_face_w"), v("led_face_h"), B.led_body_d()
    yf, zc = v("board_y0"), v("led_z")
    out = [("poly", zw)]
    out += [("box", (v(f"led_d{i}_x") - w / 2, yf, zc - hh / 2), (v(f"led_d{i}_x") + w / 2, yf + dep, zc + hh / 2)) for i in range(1, 5)]
    out.append(("box", (v("board_x0"), yf, v("board_z0")), (v("board_x0") + v("board_w"), yf + v("board_d"), v("board_z0") + v("board_t"))))
    for name, (pts, x0, x1) in F.foam_stops().items():
        if stops or name != "gap_stop":
            out.append(("prism", [(v(a), v(b)) for a, b in pts], v(x0), v(x1)))
    return out


def _sight_blocked(s, obst, p, q) -> bool:
    for o in obst:
        if o[0] == "poly" and _clip_len((p[1], p[2]), (q[1], q[2]), o[1]) > 1e-6:
            return True
        if o[0] == "box" and _seg_box(p, q, o[1], o[2]):
            return True
        if o[0] == "prism" and _seg_prism(s, p, q, o[1], o[2], o[3]):
            return True
    return False


def guide_surface_sight(s, dx: float = 0.25, n_edge: int = 40, n_side: int = 60, stops: bool = True) -> dict:
    """R13 / R50 (arithmetic, not a SolidCraft ray trace): every exposed face of the guide's four prisms as built
    (`guide_prisms`: tongue, bar, D1 foot, D2 foot), the side and end faces included. Each profile face is sampled
    at n_edge + 1 points along its edge and at every `dx` (or finer) along its x range; each prism's two end faces
    (at x0 and x1) on an (n_side + 1)^2 grid inside its profile. A sample counts if it is exposed (just outside it,
    along the face's normal, there is no guide) and U4's port is in the face's outward half-space; its straight line
    to the port is unblocked if it passes through none of `sight_obstacles` (with `stops` False, `gap_stop` is left
    out). Returns {face: [samples, unblocked, first unblocked (x, s, t)]}, with the totals under "all"."""
    v = s.v
    sn, c, lip = v("sin_t"), v("cos_t"), v("lip")
    tgt = u4_port(s)
    obst = sight_obstacles(s, stops)
    prisms = guide_prisms(s)
    res: dict[str, list] = {}

    def sample(face, x, sv, tv, n3):
        if _in_prisms(prisms, (x + n3[0] * 2e-3, sv + n3[1] * 2e-3, tv + n3[2] * 2e-3)):
            return                                                  # inside the guide there: not an exposed face
        p = (x, sv * sn + tv * c, lip + sv * c - tv * sn)
        nw = (n3[0], n3[1] * sn + n3[2] * c, n3[1] * c - n3[2] * sn)
        if sum((tgt[k] - p[k]) * nw[k] for k in range(3)) <= 0:
            return                                                  # U4 is behind the face
        r = res.setdefault(face, [0, 0, None])
        r[0] += 1
        if not _sight_blocked(s, obst, p, tgt):
            r[1] += 1
            r[2] = r[2] or (round(x, 3), round(sv, 3), round(tv, 3))
    for pr in prisms:
        poly, (xa, xb) = pr["poly"], pr["x"]
        n = len(poly)
        nx = max(1, math.ceil((xb - xa) / dx))
        for i in range(n):
            (s0, t0), (s1, t1) = poly[i], poly[(i + 1) % n]
            ln = math.hypot(s1 - s0, t1 - t0)
            nst = (pr["sign"] * (t1 - t0) / ln, -pr["sign"] * (s1 - s0) / ln)
            name = f"{pr['name']} {pr['kinds'].get(i, 'face ' + str(i))}"
            for j in range(n_edge + 1):
                f = j / n_edge
                for k in range(nx + 1):
                    sample(name, xa + (xb - xa) * k / nx, s0 + (s1 - s0) * f, t0 + (t1 - t0) * f, (0.0, nst[0], nst[1]))
        ss, ts = [q[0] for q in poly], [q[1] for q in poly]
        for xe, sx in ((xa, -1.0), (xb, 1.0)):
            for i in range(n_side + 1):
                for j in range(n_side + 1):
                    sv = min(ss) + (max(ss) - min(ss)) * i / n_side
                    tv = min(ts) + (max(ts) - min(ts)) * j / n_side
                    if _inside(poly, sv, tv):
                        sample(f"{pr['name']} end x {xe:.2f}", xe, sv, tv, (sx, 0.0, 0.0))
    res["all"] = [sum(r[0] for r in res.values()), sum(r[1] for r in res.values()), None]
    return res


def mask_leak(s, n_rays: int = 100000, seed: int = 3) -> dict:
    """R50 (analytic, a Monte Carlo of straight rays): the share of D3's and D4's Lambertian emission that crosses
    the gd_clr air gap and passes `led_mask`'s edges instead of meeting its back face (the plane y = gd_y_e), by
    where it leaves: past the tail-side (-x) or far (+x) edge, over the top or under the bottom. That light goes
    into the case at grazing angles, away from U4 (the faces emit into -y). Returns {D3, D4: {total, -x, +x, up,
    down}} as fractions of the LED's emission."""
    import random
    v = s.v
    rng = random.Random(seed)
    sn, c, lip = v("sin_t"), v("cos_t"), v("lip")
    pts, x0, x1 = F.foam_stops()["led_mask"]
    mx0, mx1 = v(x0), v(x1)
    mz0, mz1 = sorted(lip + v(a) * c - v(b) * sn for a, b in pts[1:3])       # the back face's z (its edge 1 -> 2)
    ye, yf, zc, hh, hw = v("gd_y_e"), v("board_y0"), v("led_z"), v("led_face_h") / 2, v("led_face_w") / 2
    out = {}
    for i in (3, 4):
        cx = v(f"led_d{i}_x")
        n = {"-x": 0, "+x": 0, "up": 0, "down": 0}
        for _ in range(n_rays):
            r1, r2 = rng.random(), rng.random()
            ph, sr = 2 * math.pi * r1, math.sqrt(r2)
            d = (sr * math.cos(ph), -math.sqrt(1 - r2), sr * math.sin(ph))
            p = (cx + rng.uniform(-hw, hw), yf, zc + rng.uniform(-hh, hh))
            k = (ye - yf) / d[1]
            x, z = p[0] + k * d[0], p[2] + k * d[2]
            if mx0 <= x <= mx1 and mz0 <= z <= mz1:
                continue
            n["up" if z > mz1 else "down" if z < mz0 else "-x" if x < mx0 else "+x"] += 1
        out[f"D{i}"] = {"total": sum(n.values()) / n_rays, **{k: q / n_rays for k, q in n.items()}}
    return out


OPENING_AIR = ("air_intake_band", "air_lsw", "air_outlet_band_l", "air_outlet_band_r", "air_exhaust_band", "air_usb_axis")


def check_bodies(s) -> list[str]:
    names = []
    for c in keepouts(s) + air_probes(s) + sweeps(s):
        n = c["params"].get("body_name")
        if n:
            names.append(n)
    return names


def exclusions(names: list[str], refs: tuple = REFS, riders: tuple = SHELL_RIDERS, shell_parts: tuple = ("shell", "dot"),
               borne: tuple = SHELL_BORNE, opening_air: tuple = None) -> list[list[str]]:
    """Pairs that may overlap: each reference's own STEP bodies (pins in housings), keep-outs
    with each other (the routes join), and the shell's sweep with the shell and what it carries.
    The defaults are the airQ's; the mini passes its own references, riders and parts."""
    opening_air = OPENING_AIR if opening_air is None else opening_air
    out = [[f"{n}:1", f"{n}:1"] for n in refs]
    ko = [n for n in names if n.startswith("ko_")]
    out += [[a, b] for i, a in enumerate(ko) for b in ko[i + 1:]]
    sw = [n for n in names if n.startswith(("sweep_", "shell_up_") + tuple(f"{tag}_up_" for _, tag in riders))]
    out += [[a, b] for i, a in enumerate(sw) for b in sw[i + 1:]]
    out += [[a, p] for a in sw for p in shell_parts + tuple(body for body, _ in riders)]
    out += [[a, f"{r}:1"] for a in sw for r in borne]
    # 3b-2: the free-air probes in front of the openings share air with the paths' probes
    op = [n for n in names if n in opening_air]
    out += [[a, b] for a in op for b in names if b.startswith("air_") and a != b]
    return out


def opening_pairs(names: list[str]) -> list[list[str]]:
    """The openings run's probe pairs that may share volume: the 10 mm line's slabs (they meet at their edges and the
    corners), and the straight plug's overmold with the angled plug's envelope (both in the well). The band holes'
    probes are band_web apart and meet nothing of each other, so they need no pairs (SolidCraft takes 10000 at most)."""
    low = [n for n in names if n.startswith("low_")]
    out = [[a, b] for i, a in enumerate(low) for b in low[i + 1:]]
    return out + [["usb_in", "well_in"]]


def check_script(save: Path = CHECK_SC, budget_s: float = 900) -> dict:
    s = airq.build()
    steps = []
    for pl in placements(s):
        params = {"path": str(pl["path"]), "matrix": pl["matrix"]}
        if "configuration" in pl:
            params["configuration"] = pl["configuration"]
        steps.append({"command": "component.insert_design", "params": params})
    steps.append({"command": "parameters.change", "params": {"changes": {n: "0 mm" for n in SQUEEZES}}})
    steps += keepouts(s) + air_probes(s) + sweeps(s) + catch_trims(s) + ffc_body(s)
    names = check_bodies(s)
    mark = {"interference": len(steps)}
    steps.append({"command": "inspect.interference", "params": {"budget_s": budget_s, "exclude_pairs": exclusions(names)}})
    mark["measure"] = len(steps)
    steps.append({"command": "inspect.measure", "params": {"summary": True}})
    # N1: the shell nudged each way meets the base only on its datums
    steps += nudges(s)
    mark["nudge"] = len(steps)
    steps.append({"command": "inspect.interference", "params": {
        "budget_s": 120, "bodies": [*NUDGES, *NUDGE_PARTS],
        "exclude_pairs": [[a, b] for i, a in enumerate(NUDGES) for b in list(NUDGES)[i + 1:]]}})
    # I2: each open edge's way out
    plugs = plug_probes(s)
    steps += plugs
    mark["plugs"] = len(steps)
    pairs = [(n, part) for n, part, *_ in PLUG_PASSES] + [(n, part) for n, part, _ in OPEN_EDGES]
    names_p = [n for n, _ in pairs]
    steps.append({"command": "inspect.interference", "params": {
        "budget_s": 120, "bodies": [*names_p, *sorted({part for _, part in pairs})],
        "exclude_pairs": [[a, b] for i, a in enumerate(names_p) for b in names_p[i + 1:]]
        + [[n, part] for n in names_p for _, part in pairs if (n, part) not in pairs]}})
    # 3b-1: the shell's face (window, pocket, ...) against its probes
    fprobes = face_probes(s)
    steps += fprobes
    names_f = [c["params"]["body_name"] for c in fprobes if c["params"].get("body_name")]
    mark["face"] = len(steps)
    steps.append({"command": "inspect.interference", "params": {
        "budget_s": 120, "bodies": [*names_f, *FACE_PARTS], "exclude_pairs": face_pairs(s)}})
    # 3b-2: the openings' open area, lower edge and fit (probes that overlap the base by design)
    oprobes = [c for c, *_ in opening_probes(s)] + usb_probes(s) + low_probes(s)
    steps += oprobes
    names_o = opening_run_bodies(s)
    mark["openings"] = len(steps)
    steps.append({"command": "inspect.interference", "params": {
        "budget_s": 300, "bodies": [*names_o, "base", "shell", "zone_wall"],
        "exclude_pairs": opening_pairs(names_o) + [["base", "shell"], ["base", "zone_wall"], ["shell", "zone_wall"]]}})
    # 3b-2: R12, the tongue's distances and the grilles' separation as exact distances between solids
    steps += clear_probes(s)
    mark["clearance"] = len(steps)
    for probes, against in CLEAR_PAIRS.values():
        steps.append({"command": "inspect.clearance", "params": {"bodies": list(probes), "against": list(against), "clearance": 200}})
    steps.append({"command": "file.save", "params": {"path": str(save), "cache": False}})
    return {"commands": steps, "mark": mark}


def run_commands(commands: list[dict], stem: str, design: Path, cli: str | None = None) -> list:
    """Run a check script on a design (`--in`): enclosure/.build/<stem>.json; return the step results."""
    cli = cli or encbuild.cli_path()
    encbuild.BUILD_DIR.mkdir(parents=True, exist_ok=True)
    script = encbuild.BUILD_DIR / f"{stem}.json"
    script.write_text(json.dumps({"commands": commands}, indent=1), encoding="utf-8")
    out = encbuild.BUILD_DIR / f"{stem}.results.json"
    out.unlink(missing_ok=True)
    proc = subprocess.run([cli, "run", str(script), "--in", str(design), "--results", "--quiet",
                           "--json-out", str(out)], capture_output=True, text=True)
    res = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    if proc.returncode != 0 or not isinstance(res, list):
        raise RuntimeError(f"check run failed: {res if isinstance(res, dict) else proc.stderr or proc.stdout}")
    return res


def run(cli: str | None = None) -> dict:
    """Build the check design and return {inserted, interference, measure, nudge, plugs, face, openings, clearance}."""
    sc = check_script()
    res = run_commands(sc["commands"], "airq-check", ENCLOSURE / airq.OUTPUT, cli)
    m = sc["mark"]
    return {"inserted": res[:len(REFS)], "interference": res[m["interference"]], "measure": res[m["measure"]],
            "nudge": res[m["nudge"]], "plugs": res[m["plugs"]], "face": res[m["face"]], "openings": res[m["openings"]],
            "clearance": {k: _near(res[m["clearance"] + i]) for i, k in enumerate(CLEAR_PAIRS)}}


def _near(res: dict) -> float:
    """The least distance in an `inspect.clearance` result (inf when nothing is within the search)."""
    return min([p["distance_mm"] for p in res["near"]] + [math.inf])


def opening_areas(s, res: dict) -> dict:
    """{band: {"open": holes whose probe met nothing, "blind": holes whose probe met its skin, "faults": [probe]},
    "window": ...} from the openings run, with "area" (the open holes' area)."""
    got = {}
    for p in res["interferences"]:
        a, b = (p["a"], p["b"]) if p["a"].startswith(("op_", "usb_", "well_", "chan_", "low_")) else (p["b"], p["a"])
        got[(a, b)] = got.get((a, b), 0.0) + p["volume_mm3"]
    out = {}
    for c, part, band, want in opening_probes(s):
        n = c["params"]["body_name"]
        q = out.setdefault(band, {"open": 0, "blind": 0, "faults": []})
        met = sum(x for (a, _), x in got.items() if a == n)
        if want == 0.0 and met < 1e-6:
            q["open"] += 1
        elif want > 0.0 and abs(got.get((n, part), 0.0) - want) <= 0.01 * want and abs(met - want) <= 0.01 * want:
            q["blind"] += 1
        else:
            q["faults"].append((n, met, want))
    hole = math.pi * s.v("band_d") ** 2 / 4
    for q in out.values():
        q["area"] = q["open"] * hole
    return out


def nudge_faults(nudge: dict, s=None) -> list[str]:
    """N1: the nudged shells' contacts that are not on a datum face (none when the shell has its
    clearances): a nudge other than into a datum that meets anything, or a datum nudge that
    meets the base anywhere but on that face."""
    s = s or airq.build()
    out = []
    for p in nudge["interferences"]:
        a, b = (p["a"], p["b"]) if p["a"] in NUDGES else (p["b"], p["a"])
        lo, hi = p["bbox"]["min"], p["bbox"]["max"]
        datum = NUDGE_DATUMS.get(a)
        if datum is None or b != "base":
            out.append(f"{a} meets {b} at {[round(c, 2) for c in lo]}..{[round(c, 2) for c in hi]}")
            continue
        k = "xyz".index(datum[0])
        face = s.v(datum[1])
        step = NUDGES[a][k]                       # the overlap lies between the face and the face + step
        f0, f1 = sorted((face, face + step))
        if not (f0 - 1e-3 <= lo[k] and hi[k] <= f1 + 1e-3):
            out.append(f"{a} meets the base off its datum: {datum[0]} {lo[k]:.3f}..{hi[k]:.3f}")
    return out


def sections(measure: dict, air: dict = None) -> dict:
    """Each air probe's section (mm2) from its measured box: the face named in AIR (the ring's is
    its circle, pi d^2 / 4 from its measured width)."""
    boxes = {b["name"]: b["bbox"] for b in measure["bodies"]}
    out = {}
    for name, (_, _, face) in (AIR if air is None else air).items():
        lo, hi = boxes[name]["min"], boxes[name]["max"]
        dx, dy, dz = (hi[i] - lo[i] for i in range(3))
        if name == "air_outlet_ring":
            out[name] = math.pi * dx * dx / 4
        else:
            out[name] = {"x": dy * dz, "y": dx * dz, "z": dx * dy}[face]
    return out


BRANCHES = {   # plenum branch -> (its probes, the x it is cut at)
    "between the bore and H1": (("air_outlet_mid", "air_outlet_mid_top"), "outlet_x + outlet_bore_d / 2 + 0.5"),
    "past the USB-C well": (("air_outlet_under_well", "air_outlet_by_well"), "usb_x"),
}
# the branch past the USB-C well's tower (owner decision 5: the plug's well stands in the plenum) carries less than its
# share of the outlet band: it is reported, as the band's shortfall is (decision 4), and the band's effective area (the
# rest of the band, plus this branch's section where it is smaller than its holes) must stay over the mini's 296
REPORTED_BRANCHES = ("past the USB-C well",)


def branch_need(s, x_expr: str, port: float = 330.1, side: str = "right") -> float:
    """The outlet port area a plenum branch serves: the port's area times the share of the outlet band's holes to the
    right of x (the airQ: its port is at the left). The holes are alike, so the share is their count."""
    v = s.v
    x = v(x_expr)
    hs = A.band_layout(v)["outlet"]["holes"]
    k = sum(1 for u, _, _ in hs if (u >= x if side == "right" else u <= x))
    return port * k / len(hs)


def effective_outlet(s, measured: dict) -> float:
    """The outlet band's open area as the air reaches it: the holes the reported branches do not feed, plus each
    reported branch's section or its holes' area, whichever is smaller."""
    v = s.v
    hole = math.pi * v("band_d") ** 2 / 4
    hs = A.band_layout(v)["outlet"]["holes"]
    total = len(hs) * hole
    for name in REPORTED_BRANCHES:
        probes, x = BRANCHES[name]
        fed = sum(1 for u, _, _ in hs if u >= v(x)) * hole
        total -= fed - min(fed, sum(measured[p] for p in probes))
    return total


def branches(s, measured: dict) -> dict:
    """{branch: (section measured, area it serves)} for the outlet plenum (R25)."""
    return {name: (sum(measured[p] for p in probes), branch_need(s, x)) for name, (probes, x) in BRANCHES.items()}


def touch_volumes(touch: dict, pairs: tuple) -> dict:
    """{(a, b): overlap volume} for the pairs that must touch (the retired mini's check uses it)."""
    got = {frozenset((p["a"], p["b"])): p["volume_mm3"] for p in touch["interferences"]}
    return {pair: got.get(frozenset(pair), 0.0) for pair in pairs}


# --- distances the layout answers (arithmetic from the parameters and the boards' sources) ---------

def _box_gap(a, b) -> float:
    return math.sqrt(sum(max(0.0, lo2 - hi1, lo1 - hi2) ** 2 for (lo1, hi1), (lo2, hi2) in zip(a, b)))


def distances(s=None) -> dict:
    """The distances 3a's placements answer, from the design's values, interface.yaml and
    layout.yaml (U2: its footprint's courtyard)."""
    s = s or airq.build()
    v = s.v
    m = B.MAIN
    x0, y_front, z_top = v("board_x0"), v("board_y0"), v("board_z0") + v("board_t")
    dev = lambda X, Y: (x0 + X, y_front + v("board_d") - Y)       # noqa: E731  layout (X, Y) -> device (x, y)
    mod = m["antenna"]["module_body"]
    mh = B.module_h()
    ant = ((x0 + mod[0][0], x0 + mod[1][0]), tuple(sorted((dev(0, 0)[1], dev(0, mod[0][1])[1]))), (z_top, z_top + mh))
    u3 = ((x0 + mod[0][0], x0 + mod[1][0]), tuple(sorted((dev(0, mod[0][1])[1], dev(0, mod[1][1])[1]))), (z_top, z_top + mh))
    (ux0, uy0), (ux1, uy1) = B.layout_part("U2")["box"]
    u2 = ((x0 + ux0, x0 + ux1), tuple(sorted((dev(0, uy0)[1], dev(0, uy1)[1]))), (z_top, z_top + m["max_part_height"]))
    sen = ((v("sen_x0"), v("sen_x1")), (v("sen_y0"), v("sen_y1")), (v("sen_top") - v("sen_up"), v("sen_top")))
    tx1, ty0, tz0 = v("tongue_x1"), v("tongue_y0"), v("tongue_z0")
    tongue = ((tx1 - v("tongue_w"), tx1), (ty0, ty0 + v("tongue_dp")), (tz0, tz0 + v("tongue_t") + v("tongue_parts_h")))
    usb_x = v("usb_x")
    plug = ((usb_x - v("usb_plug_w") / 2, usb_x + v("usb_plug_w") / 2), (dev(0, 0)[1], v("D") + 20.0),
            (v("usb_z") - v("usb_plug_h") / 2, v("usb_z") + v("usb_plug_h") / 2))   # the overmold out the rear (typical, to confirm)
    h1 = (v("h1_x"), v("h1_y"))
    usb_len = B.usb_len()
    j1 = ((usb_x - v("usb_sw") / 2, usb_x + v("usb_sw") / 2), tuple(sorted((dev(0, 0)[1], dev(0, usb_len)[1]))))
    h1_to_j1_edge = math.hypot(max(0.0, j1[0][0] - h1[0], h1[0] - j1[0][1]), max(0.0, j1[1][0] - h1[1], h1[1] - j1[1][1]))
    return {
        "antenna_to_sen66": _box_gap(ant, sen),
        "antenna_to_usb_plug": _box_gap(ant, plug),
        "tongue_to_u3": _box_gap(tongue, u3),
        "tongue_to_u2": _box_gap(tongue, u2),
        "h1_to_usb_c_shell": h1_to_j1_edge,
        "h1_to_usb_c_centre": math.hypot(h1[0] - usb_x, h1[1] - dev(0, usb_len / 2)[1]),
        "h1_free_above_plenum": v("board_z0") - v("zw_z0"),
        "antenna_end_to_rear_wall": (v("D") - v("wall")) - dev(0, mod[0][1])[1],
        "outlet_open_mm2": A.band_counts(v)["outlet"]["area"],
        "outlet_lower_edge_z": min(z for _, z, _ in A.band_layout(v)["outlet"]["holes"]) - v("band_d") / 2,
        "intake_open_mm2": intake_open(s),
        "intake_to_outlet": bands_apart(s),
    }


def intake_open(s) -> float:
    """Open area of the intake as cut: the band's open holes (the blind ones keep their skin) and the light window."""
    return A.band_counts(s.v)["intake"]["open_area"]


def leak_paths(s) -> dict[str, float]:
    """The sensor zone's leak paths with no seals (Task 9), each one's section (mm2): the gap between the outlet collar's
    face and the SEN66's port face round the bore, the inlet baffle's front gap, the cable drawer's free section (the
    notch less the two cables), and the zone wall's laps (its ends at the side walls, its rear edge on the rib, its
    ledge's front at the lip), clearance times length. The last two start under the 10 mm line, the rule's known
    exceptions (final review I1): each release pocket opens through the floor into the clr_remove gap between the rail
    and the side wall (the side intake's path on the right), its section the floor's slot or the gap either side of
    it, whichever is less; each of the four wrap seams is clr_remove wide from the floor to the 10 mm line."""
    v = s.v
    gap = v("inner_x - tub_x - iwall")
    pocket = min(v("release_t * release_w"), 2 * gap * v("snap_hold_z + lock_play - floor_t"))
    zw_l = 2 * v("inner_x - clr_remove")
    ends = 2 * v("clr_remove") * (v("D - wall - clr_remove") - v("ledge_y0"))
    return {
        "outlet collar gap": math.pi * v("collar_bore") * v("collar_gap"),
        "inlet baffle gap": v("baffle_gap") * v("zw_z0 - floor_t"),
        "drawer notch": v("(pt_x1 + inner_x - clr_remove) * (pt_y1 - pt_y0)") - math.pi / 4 * (v("cable_gh_d") ** 2 + v("cable_qw_d") ** 2),
        "zone wall laps": ends + v("clr_remove") * zw_l + v("clr_align") * zw_l,
        "release pockets": len(H.SNAPS) * pocket,
        "wrap seams": 4 * v("clr_remove * (grille_min_z - floor_t)"),
    }


def bands_apart(s) -> float:
    """The least distance, edge to edge, from an intake hole (the lip's at y 0, the right side's at x W / 2) to an
    outlet hole (the rear wall's at y D)."""
    v = s.v
    lay = A.band_layout(v)
    intake = [(u, 0.0, z) for u, z, _ in lay["intake front"]["holes"]] + [(v("W / 2"), y, z) for y, z, _ in lay["intake side"]["holes"]]
    outlet = [(u, v("D"), z) for u, z, _ in lay["outlet"]["holes"]]
    return min(math.dist(a, b) for a in intake for b in outlet) - v("band_d")


if __name__ == "__main__":
    d = distances()
    print(json.dumps({k: round(x, 2) for k, x in d.items()}, indent=1))
    if "--run" in sys.argv:
        r = run()
        i = r["interference"]
        print("interference: count", i["count"], "checked", i["checked"], "unchecked", len(i["unchecked"]),
              "pairs", i["pairs_candidate"], i["pairs_intersected"], "excluded", i["pairs_excluded"])
        for pair in i["interferences"][:40]:
            print("  ", pair["a"], "|", pair["b"], round(pair["volume_mm3"], 3), [round(c, 2) for c in pair["center"]])
        for u in i["unchecked"][:10]:
            print("  unchecked", u)
        print("sections:", {k: round(x, 1) for k, x in sections(r["measure"]).items()})
        print("outlet branches (section, serves):", {k: (round(a, 1), round(b, 1)) for k, (a, b) in branches(airq.build(), sections(r["measure"])).items()})
        print("nudge (N1):", [(p["a"], p["b"], round(p["volume_mm3"], 3), [round(c, 3) for c in p["bbox"]["min"]],
                               [round(c, 3) for c in p["bbox"]["max"]]) for p in r["nudge"]["interferences"]],
              "faults:", nudge_faults(r["nudge"]) or "none")
        print("plugs and open edges (I2):", [(p["a"], p["b"], round(p["volume_mm3"], 3)) for p in r["plugs"]["interferences"]] or "clear",
              "checked", r["plugs"]["checked"])
        s = airq.build()
        o = r["openings"]
        print("effective outlet (mm2):", round(effective_outlet(s, sections(r["measure"])), 1))
        print("openings (open / blind / area / faults):", {k: (q["open"], q["blind"], round(q["area"], 1), q["faults"][:3])
                                                           for k, q in opening_areas(s, o).items()})
        vols = {}
        for p in o["interferences"]:
            n = p["a"] if p["a"].startswith(("usb_", "well_", "chan_", "low_")) else p["b"]
            if n.startswith(("usb_", "well_", "chan_", "low_")):
                vols[(n, p["b"] if n == p["a"] else p["a"])] = round(p["volume_mm3"], 3)
        print("usb / low probes (material met):", vols, "expected usb:", {k: round(x, 3) for k, x in usb_expect(s).items()})
        print("clearance (exact distances):", {k: round(x, 2) for k, x in r["clearance"].items()})
