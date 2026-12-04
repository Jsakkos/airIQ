"""Render airQ assembly-step images from the exported STL bodies (pyvista, offscreen)."""
import json, sys, os
import numpy as np
import pyvista as pv

pv.global_theme.font.family = "arial"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "img")
os.makedirs(OUT, exist_ok=True)

COL = {
    "shell": "#efe9dc", "base_plate": "#e4ddcd", "orange_dot": "#f08a24",
    "zone_wall": "#3a3a3d", "hcho_lid": "#3a3a3d",
    "light_guide": "#bfe6f5", "light_guide_co2": "#bfe6f5", "light_guide_pm": "#bfe6f5",
    "gasket": "#1d1d1f", "grommet": "#1d1d1f", "tongue_mount": "#e4ddcd",
    "foam_pu": "#d9c27a", "foam_black": "#4d4d55",
    "sen66": "#c9ccd1", "epd": "#d6d8d4", "epd_aa": "#f4f4ef", "adapter": "#2f6b3a",
    "main": "#1f6f43", "tongue": "#1f6f43", "comp": "#2b2b2b", "sfa40": "#7a3b9a",
}
HILITE = "#e8462e"


def load(model):
    base = os.path.join(HERE, "mesh", model)
    mp = json.load(open(os.path.join(base, "map.json")))
    by = {e["name"]: e for e in mp}
    def box(n):
        b = by[n]["bbox"]; return np.array(b["min"]), np.array(b["max"])
    mainb, tongb = box("airq-main_PCB"), box("airq-tongue_PCB")
    groups = {}
    for e in mp:
        n = e["name"]; lo, hi = np.array(e["bbox"]["min"]), np.array(e["bbox"]["max"]); c = (lo + hi) / 2
        def inside(b, pad=1.0):
            return np.all(c >= b[0] - pad - np.array([0, 0, 3])) and np.all(c <= b[1] + pad + np.array([0, 0, 4]))
        if n.startswith("sen66_") and n.split(" ")[0] in ("sen66_body", "sen66_inlet", "sen66_outlet"):
            g = "sen66"
        elif n.startswith("epd_") or n.startswith("fpc_adapter"):
            g = "epd"
        elif n.startswith("sfa40"):
            g = "sfa40"
        elif n == "airq-main_PCB":
            g = "main"
        elif n == "airq-tongue_PCB":
            g = "tongue"
        elif n.startswith(("grommet_",)):
            g = n
        elif n in ("shell", "base_plate", "zone_wall", "hcho_lid", "light_guide", "light_guide_co2", "light_guide_pm",
                   "gasket_in", "gasket_out", "orange_dot", "tongue_mount", "sen66_foam", "sen66_pad", "sen66_top_seal",
                   "zone_seal", "crease_seal", "led_mask", "gap_stop", "guide_stop"):
            g = n
        elif np.all(c >= tongb[0] - 3) and np.all(c <= tongb[1] + 3):
            g = "tongue"
        elif inside(mainb):
            g = "main"
        else:
            g = "misc"
        path = os.path.join(base, f"{e['i']:03d}.stl")
        if not os.path.exists(path):
            continue
        groups.setdefault(g, []).append((n, path))
    return groups


def colour(g, n):
    if g in ("main", "tongue"):
        return COL["main"] if n.endswith("_PCB") else COL["comp"]
    if g == "epd":
        if "active" in n: return COL["epd_aa"]
        if "adapter" in n: return COL["adapter"]
        return COL["epd"]
    if g.startswith(("gasket", "grommet")): return COL["gasket"]
    if g in ("sen66_foam", "sen66_pad"): return COL["foam_pu"]
    if g in ("sen66_top_seal", "zone_seal", "crease_seal", "led_mask", "gap_stop", "guide_stop"): return COL["foam_black"]
    return COL.get(g, "#999999")


_cache = {}
def mesh(path):
    if path not in _cache:
        _cache[path] = pv.read(path)
    return _cache[path]


def render(model, show, hilite=(), ghost=(), name="x", cam=None, offsets=None, size=(1400, 1000), zoom=1.0,
           labels=None):
    """show: groups drawn normally; hilite: groups drawn in red (the step's new part); ghost: translucent."""
    groups = GROUPS[model]
    offsets = offsets or {}
    pl = pv.Plotter(off_screen=True, window_size=size)
    pl.set_background("white")
    pl.enable_anti_aliasing("ssaa")
    for g in list(show) + list(hilite) + list(ghost):
        for n, path in groups.get(g, []):
            m = mesh(path)
            if g in offsets:
                m = m.translate(offsets[g], inplace=False)
            kw = dict(smooth_shading=False, specular=0.15, ambient=0.25, diffuse=0.8)
            if g in hilite:
                pl.add_mesh(m, color=HILITE, **kw)
            elif g in ghost:
                pl.add_mesh(m, color=colour(g, n), opacity=0.18, **kw)
            else:
                op = 0.55 if g.startswith("light_guide") else 1.0
                pl.add_mesh(m, color=colour(g, n), opacity=op, **kw)
            if g not in ghost and not g.startswith("light_guide"):
                pass
    if labels:
        for pt, txt in labels:
            pl.add_point_labels([pt], [txt], font_size=22, point_size=1, shape_color="white", text_color="#222",
                                shape_opacity=0.85, always_visible=True, show_points=False)
    pl.camera_position = cam or "iso"
    if isinstance(cam, str) or cam is None:
        pass
    pl.reset_camera()
    pl.camera.zoom(zoom)
    out = os.path.join(OUT, f"{name}.png")
    pl.screenshot(out)
    pl.close()
    return out


def cam_dir(model, az, el, dist=None):
    """camera looking at the model centre from azimuth az (deg, 0 = from the front, -y) and elevation el."""
    c = CENTRE[model]
    a, e = np.radians(az), np.radians(el)
    d = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
    pos = c + d * 300
    return [tuple(pos), tuple(c), (0, 0, 1)]


GROUPS = {m: load(m) for m in ("airq", "mini")}
CENTRE = {"airq": np.array([0, 27.5, 25.0]), "mini": np.array([0, 25, 21])}
