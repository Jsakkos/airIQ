"""Render the two shape-study enclosures (airq-mini-a, airq-mini-b) with pyvista, offscreen.

    uv run --with pyvista --with pyyaml python docs/user-guide/tools/shape_study_render.py

Meshes: the CLI exports each body of the committed .sc designs as STL (the shelf frame, no print turn) and the
reference parts (board, SEN66, tongue) as STL, into enclosure/.build/render/ (gitignored). The references are
placed with each model's LAYOUT (shape_layout), so the board shows through the clear windows. Writes
docs/user-guide/img/study_a.png, study_b.png, study_ab.png (both models at one scale) and the rear views
study_a_rear.png, study_b_rear.png. Needs solidcraft-cli (on its default path or in SOLIDCRAFT_CLI); the STLs are
re-exported whenever a .sc is newer than them.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pyvista as pv

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ENC = ROOT / "enclosure"
OUT = HERE.parent / "img"
MESH = ENC / ".build" / "render"
sys.path.insert(0, str(ENC / "src"))

AVOCADO, CLEAR, GREEN, PARTS, SEN66 = "#a3b18a", "#dfeff2", "#1f6f43", "#2b2b2b", "#c9ccd1"
CLEAR_OPACITY = 0.6
REFS = {"main": "airq-main", "tongue": "airq-tongue", "sen66": "sen66"}


def cli() -> str:
    for c in (os.environ.get("SOLIDCRAFT_CLI"), r"C:\Program Files\SolidCraft\solidcraft-cli.exe"):
        if c and Path(c).exists():
            return c
    raise SystemExit("solidcraft-cli not found (set SOLIDCRAFT_CLI)")


def _export(src: Path, exports: list[tuple[list[str], Path]]) -> None:
    """Run file.export steps (STL) on a design, one file per (bodies, path)."""
    cmds = []
    for bodies, path in exports:
        path.parent.mkdir(parents=True, exist_ok=True)
        cmds.append({"command": "file.export", "params": {"bodies": bodies, "path": str(path)}})
    script = MESH / f"{src.stem}.export.json"
    MESH.mkdir(parents=True, exist_ok=True)
    script.write_text(json.dumps({"commands": cmds}), encoding="utf-8")
    r = subprocess.run([cli(), "run", str(script), "--in", str(src), "--quiet"], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"export of {src.name} failed: {r.stderr.strip() or r.stdout.strip()}")


def _body_names(src: Path) -> list[str]:
    j = MESH / f"{src.stem}.bodies.json"
    subprocess.run([cli(), "eval", str(src), "--quiet", "--json-out", str(j)], check=True)
    return [b["name"] for b in json.loads(j.read_text(encoding="utf-8"))["bodies"]]


def _fresh(outputs, src: Path) -> bool:
    """True when every output exists and is newer than its source design (a rebuilt .sc re-exports)."""
    return all(o.exists() and o.stat().st_mtime >= src.stat().st_mtime for o in outputs)


def meshes(design: str) -> dict:
    """STL paths for a design's four bodies and the three references (made once, reused)."""
    d = MESH / design
    parts = {p: d / f"{p}.stl" for p in ("shell", "base", "window_co2", "window_pm")}
    if not _fresh(parts.values(), ENC / f"{design}.sc"):
        _export(ENC / f"{design}.sc", [([k], v) for k, v in parts.items()])
    refs = {}
    for k, name in REFS.items():
        pcb, comp = MESH / "ref" / f"{name}_pcb.stl", MESH / "ref" / f"{name}_parts.stl"
        src = ENC / "reference" / f"{name}.sc"
        if not _fresh([pcb] if k == "sen66" else [pcb, comp], src):
            names = _body_names(src)
            if k == "sen66":
                _export(src, [(names, pcb)])
            else:
                pcb_names = [n for n in names if n.endswith("_PCB")]
                _export(src, [(pcb_names, pcb), ([n for n in names if n not in pcb_names], comp)])
        refs[k] = (pcb, comp if comp.exists() else None)
    return {"parts": parts, "refs": refs}


def _pose(mesh: pv.PolyData, rot, at) -> pv.PolyData:
    m = np.eye(4)
    m[:3, :3] = np.array(rot, float)
    m[:3, 3] = at
    return mesh.transform(m, inplace=False)


def add_model(pl: pv.Plotter, design: str, layout, shift=(0, 0, 0)) -> np.ndarray:
    """Add a model to the plotter (shifted along x/y by `shift`); returns its bbox centre."""
    f = meshes(design)
    kw = dict(smooth_shading=False, specular=0.15, ambient=0.25, diffuse=0.8)
    sh = np.array(shift, float)
    for k, rot, at, col in (("main", layout.board_rot, layout.board_at, GREEN),
                            ("tongue", layout.tongue_rot, layout.tongue_at, GREEN),
                            ("sen66", layout.sen_rot, layout.sen_at, SEN66)):
        pcb, comp = f["refs"][k]
        for path, c in ((pcb, col), (comp, PARTS)):
            if path is not None:
                pl.add_mesh(_pose(pv.read(path), rot, at).translate(sh, inplace=False), color=c, **kw)
    for p in ("shell", "base"):
        pl.add_mesh(pv.read(f["parts"][p]).translate(sh, inplace=False), color=AVOCADO, **kw)
    for p in ("window_co2", "window_pm"):
        pl.add_mesh(pv.read(f["parts"][p]).translate(sh, inplace=False), color=CLEAR, opacity=CLEAR_OPACITY, **kw)
    return np.array([layout.W / 2, layout.D / 2, layout.H / 2]) + sh


def cam(centre, az, el, dist=420.0):
    """Camera looking at `centre` from azimuth az (0 = from the front, -y; negative = from the left) and elevation el."""
    a, e = np.radians(az), np.radians(el)
    d = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
    return [tuple(centre + d * dist), tuple(centre), (0, 0, 1)]


def render(design: str, out: Path, cam_angles=(-32.0, 22.0), size=(1400, 1000), zoom=1.0) -> Path:
    """One model on a white ground: azimuth/elevation in degrees, front face to the camera's left-front."""
    import shape_layout as SL
    layout = {"airq-mini-a": SL.layout_a, "airq-mini-b": SL.layout_b}[design]()
    pl = pv.Plotter(off_screen=True, window_size=size)
    pl.set_background("white")
    pl.enable_anti_aliasing("ssaa")
    c = add_model(pl, design, layout)
    pl.camera_position = cam(c, *cam_angles)
    pl.reset_camera()
    pl.camera.zoom(zoom)
    pl.screenshot(str(out))
    pl.close()
    return out


def render_pair(out: Path, cam_angles=(-32.0, 22.0), size=(1800, 1000), gap=22.0) -> Path:
    """A and B side by side (A left), one scale, standing on one shelf line."""
    import shape_layout as SL
    la, lb = SL.layout_a(), SL.layout_b()
    pl = pv.Plotter(off_screen=True, window_size=size)
    pl.set_background("white")
    pl.enable_anti_aliasing("ssaa")
    add_model(pl, "airq-mini-a", la)
    add_model(pl, "airq-mini-b", lb, shift=(la.W + gap, 0, 0))
    total_w = la.W + gap + lb.W
    c = np.array([total_w / 2, max(la.D, lb.D) / 2, max(la.H, lb.H) / 2])
    pl.camera_position = cam(c, *cam_angles)
    pl.reset_camera()
    pl.camera.zoom(1.2)
    pl.screenshot(str(out))
    pl.close()
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for d, n in (("airq-mini-a", "study_a"), ("airq-mini-b", "study_b")):
        print(render(d, OUT / f"{n}.png"))
        print(render(d, OUT / f"{n}_rear.png", cam_angles=(148.0, 22.0)))
    print(render_pair(OUT / "study_ab.png"))
