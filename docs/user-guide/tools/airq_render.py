"""Render the fastener-free airQ (enclosure/airq.sc) with pyvista, offscreen, after shape_study_render.py's pattern.

    uv run --with pyvista --with pyyaml python docs/user-guide/tools/airq_render.py

Meshes: the CLI exports each printed body of the committed design as STL (the design frame, no print turn) into
enclosure/.build/render/airq/ (gitignored), re-exported whenever airq.sc is newer. Colours are airq.COLOURS': avocado,
matte black, clear. Writes docs/user-guide/img/airq_rework.png (front left), airq_rework_exploded.png (the hood and
what rides with it, the dot, the light guide, the stops and the keeper, raised EXPLODE mm) and airq_rework_back.png
(rear right: the outlet and exhaust bands, the USB-C well and its channel). Needs solidcraft-cli.
"""
import sys
from pathlib import Path

import numpy as np
import pyvista as pv

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shape_study_render as SR  # noqa: E402

ENC = SR.ENC
OUT = SR.OUT
MESH = SR.MESH / "airq"
sys.path.insert(0, str(ENC / "src"))
import airq  # noqa: E402

COLOUR = {"avocado": SR.AVOCADO, "black": SR.BLACK, "clear": SR.CLEAR}
RIDES_WITH_HOOD = ("shell", "dot", "light_guide", "led_mask", "gap_stop", "adapter_keeper")
EXPLODE = 40.0


def meshes() -> dict:
    src = ENC / "airq.sc"
    parts = {p: MESH / f"{p}.stl" for p in airq.COLOURS}
    if not SR._fresh(parts.values(), src):
        SR._export(src, [([p], path) for p, path in parts.items()])
    return parts


def render(out: Path, cam_angles=(-32.0, 22.0), size=(1400, 1000), zoom=1.0, exploded=False) -> Path:
    parts = meshes()
    pl = pv.Plotter(off_screen=True, window_size=size)
    pl.set_background("white")
    pl.enable_anti_aliasing("ssaa")
    kw = dict(smooth_shading=False, specular=0.15, ambient=0.25, diffuse=0.8)
    up = np.array([0.0, 0.0, EXPLODE if exploded else 0.0])
    for p, path in parts.items():
        colour = airq.COLOURS[p]
        mesh = pv.read(path).translate(up if p in RIDES_WITH_HOOD else (0, 0, 0), inplace=False)
        pl.add_mesh(mesh, color=COLOUR[colour], opacity=SR.CLEAR_OPACITY if colour == "clear" else 1.0, **kw)
    v = airq.build().v
    centre = np.array([0.0, v("D") / 2, v("H") / 2 + up[2] / 2])
    pl.camera_position = SR.cam(centre, *cam_angles)
    pl.reset_camera()
    pl.camera.zoom(zoom)
    pl.screenshot(str(out))
    pl.close()
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    print(render(OUT / "airq_rework.png"))
    print(render(OUT / "airq_rework_exploded.png", exploded=True, size=(1400, 1300)))
    print(render(OUT / "airq_rework_back.png", cam_angles=(148.0, 22.0)))
