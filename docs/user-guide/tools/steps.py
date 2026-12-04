import sys, numpy as np, render as R
from render import render, cam_dir
which = sys.argv[1:] or ["airq", "mini", "print", "hero"]

A_ALL = [g for g in R.GROUPS["airq"] if g not in ("sfa40", "misc")]
M_ALL = [g for g in R.GROUPS["mini"] if g not in ("misc",)]
A_RIDERS = ["shell", "orange_dot", "light_guide", "led_mask", "gap_stop", "epd"]
M_RIDERS = ["shell", "orange_dot", "light_guide_co2", "light_guide_pm", "guide_stop"]
GRZ_A = ["grommet_zone_a", "grommet_zone_b"]
GRZ_M = ["grommet_zone_a", "grommet_zone_b", "grommet_zone_c"]
TOP = lambda m: cam_dir(m, -25, 58)

if "hero" in which:
    render("airq", A_ALL, name="hero_airq", cam=cam_dir("airq", -32, 22))
    render("mini", M_ALL, name="hero_mini", cam=cam_dir("mini", -32, 22))
    render("airq", A_ALL, name="explode_airq", cam=cam_dir("airq", -32, 26),
           offsets={**{g: (0, 0, 55) for g in A_RIDERS}, "main": (0, 0, 28), "zone_wall": (0, 0, 14), **{g: (0, 0, 14) for g in GRZ_A}, "zone_seal": (0, 0, 14)})
    render("mini", M_ALL, name="explode_mini", cam=cam_dir("mini", -32, 26),
           offsets={**{g: (0, 0, 50) for g in M_RIDERS}, "main": (0, 0, 26), "zone_wall": (0, 0, 13), **{g: (0, 0, 13) for g in GRZ_M}, "zone_seal": (0, 0, 13)})
    render("airq", A_ALL, name="rear_airq", cam=cam_dir("airq", 150, 20))
    render("mini", M_ALL, name="rear_mini", cam=cam_dir("mini", 150, 20))

if "airq" in which:
    m = "airq"
    base = ["base_plate"]
    render(m, ["shell", "orange_dot"], name="a01_inserts", cam=cam_dir(m, -20, -62))
    render(m, base, name="a02_base", cam=TOP(m))
    s = base + ["crease_seal"]
    render(m, base, hilite=["gasket_in", "gasket_out"], name="a03_gaskets", cam=TOP(m))
    s = base + ["gasket_in", "gasket_out"]
    render(m, s, hilite=["hcho_lid", "grommet_j4_a", "grommet_j4_b"], name="a04_lid", cam=TOP(m))
    s += ["hcho_lid", "grommet_j4_a", "grommet_j4_b"]
    render(m, s, hilite=["tongue", "grommet_tongue_a", "grommet_tongue_b"], name="a05_tongue", cam=TOP(m))
    s += ["tongue", "grommet_tongue_a", "grommet_tongue_b"]
    render(m, s, hilite=["sen66", "sen66_foam", "sen66_pad", "sen66_top_seal"], name="a06_sen66", cam=TOP(m))
    s += ["sen66", "sen66_foam", "sen66_pad", "sen66_top_seal"]
    render(m, s, hilite=["zone_wall", "zone_seal"] + GRZ_A, name="a07_zonewall", cam=TOP(m))
    s += ["zone_wall", "zone_seal"] + GRZ_A
    render(m, s, hilite=["main"], name="a08_main", cam=TOP(m))
    s += ["main"]
    render(m, s, hilite=["crease_seal"], name="a09_crease", cam=cam_dir(m, -10, 40))
    s += ["crease_seal"]
    render(m, ["shell", "orange_dot"], hilite=["epd", "light_guide", "led_mask", "gap_stop"], name="a10_shellsub", cam=cam_dir(m, 160, -55))
    render(m, s + A_RIDERS, name="a11_close", cam=cam_dir(m, -32, 22), offsets={g: (0, 0, 45) for g in A_RIDERS})
    render(m, A_ALL, name="a12_feet", cam=cam_dir(m, -20, -55))

if "mini" in which:
    m = "mini"
    base = ["base_plate"]
    render(m, ["shell", "orange_dot"], name="m01_inserts", cam=cam_dir(m, -20, -62))
    render(m, base, hilite=["tongue_mount"], name="m02_base", cam=TOP(m))
    s = base + ["tongue_mount"]
    render(m, s, hilite=["gasket_in", "gasket_out"], name="m03_gaskets", cam=TOP(m))
    s += ["gasket_in", "gasket_out"]
    render(m, s, hilite=["tongue"], name="m04_tongue", cam=TOP(m))
    s += ["tongue"]
    render(m, s, hilite=["sen66", "sen66_foam", "sen66_pad", "sen66_top_seal"], name="m05_sen66", cam=TOP(m))
    s += ["sen66", "sen66_foam", "sen66_pad", "sen66_top_seal"]
    render(m, s, hilite=["zone_wall", "zone_seal"] + GRZ_M, name="m06_zonewall", cam=TOP(m))
    s += ["zone_wall", "zone_seal"] + GRZ_M
    render(m, s, hilite=["main"], name="m07_main", cam=TOP(m))
    s += ["main"]
    render(m, ["shell", "orange_dot"], hilite=["light_guide_co2", "light_guide_pm", "guide_stop"], name="m08_shellsub", cam=cam_dir(m, 160, -55))
    render(m, s + M_RIDERS, name="m09_close", cam=cam_dir(m, -32, 22), offsets={g: (0, 0, 40) for g in M_RIDERS})
    render(m, M_ALL, name="m10_feet", cam=cam_dir(m, -20, -55))
