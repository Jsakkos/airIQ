import numpy as np, pyvista as pv, render as R
TURNS = {"airq": {"shell": [("x",120)], "orange_dot": [("x",120)], "base_plate": [], "zone_wall": [("y",90)], "hcho_lid": [("x",180)],
  "light_guide": [("y",90)], "gasket_out": [("x",-90)], "gasket_in": [], "grommet_zone_a": [("x",-60)], "grommet_zone_b": [("x",-60)],
  "grommet_j4_a": [("x",180)], "grommet_j4_b": [], "grommet_tongue_a": [("y",90)], "grommet_tongue_b": [("y",-90)]},
 "mini": {"shell": [("x",114)], "orange_dot": [("x",114)], "base_plate": [], "zone_wall": [("x",114)], "light_guide_co2": [("x",114)],
  "light_guide_pm": [("x",114)], "gasket_out": [("x",-90)], "gasket_in": [("y",-90)], "grommet_zone_a": [], "grommet_zone_b": [],
  "grommet_zone_c": [], "tongue_mount": [("y",-90)]}}
def turned(model, part):
    ms = [R.mesh(p).copy() for _, p in R.GROUPS[model][part]]
    for m in ms:
        for ax, a in TURNS[model][part]:
            getattr(m, f"rotate_{ax}")(a, point=(0,0,0), inplace=True)
    return ms
for model, parts in TURNS.items():
    for part in parts:
        if part == "orange_dot": continue
        ms = turned(model, part)
        if part == "shell": ms += turned(model, "orange_dot")
        zmin = min(m.bounds[4] for m in ms)
        for m in ms: m.translate((0,0,-zmin), inplace=True)
        b = np.array([[m.bounds[i] for i in range(6)] for m in ms])
        lo = b[:, [0,2,4]].min(0); hi = b[:, [1,3,5]].max(0); c = (lo+hi)/2; size = (hi-lo).max()
        pl = pv.Plotter(off_screen=True, window_size=(600, 480)); pl.set_background("white"); pl.enable_anti_aliasing("ssaa")
        pad = max(size*0.35, 3)
        bed = pv.Plane(center=(c[0], c[1], -0.05), direction=(0,0,1), i_size=hi[0]-lo[0]+2*pad, j_size=hi[1]-lo[1]+2*pad)
        pl.add_mesh(bed, color="#9aa3ad", opacity=0.55)
        for i, m in enumerate(ms):
            col = R.colour(part, part)
            if part == "shell" and i == len(ms)-1: col = R.COL["orange_dot"]
            pl.add_mesh(m, color=col, specular=0.15, ambient=0.25, opacity=0.8 if part.startswith("light_guide") else 1)
        a, e = np.radians(-35), np.radians(30)
        pl.camera_position = [tuple(c + np.array([np.sin(a)*np.cos(e), -np.cos(a)*np.cos(e), np.sin(e)])*size*6), tuple(c), (0,0,1)]
        pl.reset_camera(); pl.camera.zoom(1.15)
        pl.screenshot(f"img/print_{model}_{part}.png"); pl.close()
print("ok")
