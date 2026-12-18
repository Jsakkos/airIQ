"""The sliced P1S projects for the shape-study models (enclosure/print/slice_shape_study.py).

The committed projects (no Bambu Studio needed): per model (`airq-mini-{a,b}.p1s.gcode.3mf`) the windows on
extruder 2, plate 1 on filaments 1 and 2 and plate 2 on 1; the one-plate project (`airq-mini-ab.p1s-smooth.gcode.3mf`)
one plate on filaments 1 and 2, on the smooth PEI plate, its four objects and their supports apart and clear of the
prime tower and the bed's exclude area; in all, the changed settings listed and the flush into the clear.
Then all three sliced afresh into a temporary folder (skipped without Bambu Studio, or with a version other than
slice_shape_study.STUDIO_VERSION), the same checks on each:
per model, two plates with G-code, the shell plate on filaments 1 and 2 (shell and windows), the base plate on
filament 1 only; the one-plate project, one plate on filaments 1 and 2 with about 15 filament changes (both shells'
windows share their layers); and the changed settings listed in different_settings_to_system.
"""
import json
import re
import sys
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "enclosure" / "print"))
import slice_shape_study as S  # noqa: E402


@pytest.fixture(scope="module")
def projects(tmp_path_factory):
    studio = S.studio_path()
    if not studio or not S.SYSTEM.exists():
        pytest.skip("Bambu Studio or its system presets not found (install it or set BAMBU_STUDIO)")
    found = S.studio_version(studio)
    if found != S.STUDIO_VERSION:
        pytest.skip(f"Bambu Studio {found or '(version unreadable)'} at {studio}: the fresh slice is checked only on "
                    f"{S.STUDIO_VERSION}, the version slice_shape_study.py works round")
    out =tmp_path_factory.mktemp("sliced")
    presets = S.write_presets(out / "presets")              # not over the committed presets
    found = {}
    for m in S.JOBS:
        info = S.slice_model(m, studio, presets, out_dir=out, build=out / "work")
        assert info["stage"] == "done", info
        assert info.get("return_code") == 0, info
        assert info.get("error_string", "").strip(" .").lower() in ("", "success"), info
        found[m] = (Path(info["out"]), info)
    return found


def _plates(z: zipfile.ZipFile) -> list[str]:
    return re.findall(r'<plate>.*?</plate>', z.read("Metadata/slice_info.config").decode(), re.S)


def _filaments(plate: str) -> set[int]:
    return {int(i) for i, g in re.findall(r'<filament id="(\d+)"[^>]*used_g="([\d.]+)"', plate) if float(g) > 0}


BED_TYPE = {"a": "Textured PEI Plate", "b": "Textured PEI Plate", "ab": "High Temp Plate"}   # ab: smooth PEI
PROCESS = {"a": S.PROCESS_NAME, "b": S.PROCESS_NAME, "ab": S.PROCESS_SMOOTH_NAME}
PLATE_FILAMENTS = {"a": [{1, 2}, {1}], "b": [{1, 2}, {1}], "ab": [{1, 2}]}


def _extrusion_boxes(z: zipfile.ZipFile) -> dict:
    """Plate 1's extrusions, as (x0, x1, y0, y1) per object (by the G-code's object labels; supports included)
    and for the prime tower; the start G-code (purge line) left out."""
    names = dict(re.findall(r'<object identify_id="(\d+)" name="([^"]+)"', z.read("Metadata/slice_info.config").decode()))
    g = z.read("Metadata/plate_1.gcode").decode()
    boxes: dict = {}
    x = y = None
    feat, obj = "", None
    for line in g.splitlines():
        if line.startswith("; FEATURE:"):
            feat = line[10:].strip()
        elif line.startswith("; start printing object, unique label id:"):
            obj = names[line.rsplit(":", 1)[1].strip()]
        elif line.startswith("; stop printing object"):
            obj = None
        elif line.startswith(("G1 ", "G2 ", "G3 ")):
            c = line.split(";")[0]
            mx, my, me = (re.search(rf"{a}(-?[\d.]+)", c) for a in "XYE")
            nx, ny = (float(mx.group(1)) if mx else x), (float(my.group(1)) if my else y)
            if me and float(me.group(1)) > 0 and x is not None and (mx or my) and feat != "Custom":
                key = "prime tower" if feat == "Prime tower" else obj
                b = boxes.setdefault(key, [1e9, -1e9, 1e9, -1e9])
                b[:] = [min(b[0], x, nx), max(b[1], x, nx), min(b[2], y, ny), max(b[3], y, ny)]
            x, y = nx, ny
    return boxes


def _gap(a, b) -> float:
    dx, dy = max(b[0] - a[1], a[0] - b[1], 0), max(b[2] - a[3], a[2] - b[3], 0)
    return (dx * dx + dy * dy) ** 0.5


def _check_one_plate_layout(z: zipfile.ZipFile) -> None:
    boxes = _extrusion_boxes(z)
    objects = {S.shell_name(m) for m in S.MODELS} | {S.base_name(m) for m in S.MODELS}
    assert set(boxes) == objects | {"prime tower"}, sorted(boxes, key=str)   # every extrusion labelled (no None)
    exclude = (0, 18, 0, 28)                                                  # the P1S's bed_exclude_area
    names = sorted(objects) + ["prime tower"]
    for i, a in enumerate(names):
        assert _gap(boxes[a], exclude) > 10, a
        for b in names[i + 1:]:
            assert _gap(boxes[a], boxes[b]) > 20, (a, b, _gap(boxes[a], boxes[b]))


@pytest.mark.parametrize("model", S.MODELS)
def test_two_plates_with_gcode(projects, model):
    path, info = projects[model]
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        assert len(_plates(z)) == 2
        for n in (1, 2):
            assert f"Metadata/plate_{n}.gcode" in names
            assert len(z.read(f"Metadata/plate_{n}.gcode")) > 10_000
            assert f"Metadata/plate_{n}.png" in names
        assert "Metadata/plate_3.gcode" not in names
    assert [p["id"] for p in info["sliced_plates"]] == [1, 2]


@pytest.mark.parametrize("model", S.MODELS)
def test_shell_plate_uses_both_filaments_base_plate_one(projects, model):
    path, _ = projects[model]
    with zipfile.ZipFile(path) as z:
        p1, p2 = _plates(z)
        g1 = z.read("Metadata/plate_1.gcode").decode()
        g2 = z.read("Metadata/plate_2.gcode").decode()
    assert _filaments(p1) == {1, 2}
    assert _filaments(p2) == {1}
    assert re.search(r"^M620 S1A", g1, re.M)            # the tool change to the clear
    assert not re.search(r"^M620 S1A", g2, re.M)
    assert "; FEATURE: Prime tower" in g1


def test_one_plate_project(projects):
    path, info = projects[S.COMBINED]
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        (p1,) = _plates(z)
        g = z.read("Metadata/plate_1.gcode").decode()
        _check_one_plate_layout(z)
    assert "Metadata/plate_2.gcode" not in names and "Metadata/plate_1.png" in names
    assert [p["id"] for p in info["sliced_plates"]] == [1]
    assert _filaments(p1) == {1, 2}
    assert g.count("; FEATURE: Prime tower") > 0
    assert 13 <= len(re.findall(r"^T[01]\s*$", g, re.M)) <= 17          # about 15 changes, not 30
    assert re.search(r"^; curr_bed_type = High Temp Plate$", g, re.M)


@pytest.mark.parametrize("model", S.JOBS)
def test_changed_settings_are_listed(projects, model):
    path, _ = projects[model]
    with zipfile.ZipFile(path) as z:
        cfg = json.loads(z.read("Metadata/project_settings.config"))
    diff = cfg["different_settings_to_system"]
    assert len(diff) == 4 and diff[0]
    process_keys = set(diff[0].split(";"))
    assert {"wall_loops", "bottom_shell_layers", "enable_support", "support_on_build_plate_only"} <= process_keys
    assert cfg["inherits_group"][:3] == [S.PROCESS_PARENT, S.AVOCADO_PARENT, S.CLEAR_PARENT]
    assert cfg["filament_settings_id"] == [S.AVOCADO_NAME, S.CLEAR_NAME]
    assert cfg["print_settings_id"] == PROCESS[model]
    assert cfg["wall_loops"] == "3" and cfg["top_shell_layers"] == "5" and cfg["bottom_shell_layers"] == "5"
    assert cfg["curr_bed_type"] == BED_TYPE[model] and "curr_bed_type" in process_keys


# ---------------------------------------------------------------- the committed projects (no CLI)

COMMITTED = {m: S.HERE / S.project_name(m) for m in S.JOBS}


@pytest.mark.parametrize("model", S.JOBS)
def test_committed_project(model):
    with zipfile.ZipFile(COMMITTED[model]) as z:
        cfg = json.loads(z.read("Metadata/project_settings.config"))
        ms = z.read("Metadata/model_settings.config").decode()
        plates = _plates(z)
        for n in range(1, len(plates) + 1):
            assert len(z.read(f"Metadata/plate_{n}.gcode")) > 10_000
        if model == S.COMBINED:
            _check_one_plate_layout(z)
    diff = cfg["different_settings_to_system"]
    assert len(diff) == 4 and {"wall_loops", "curr_bed_type"} <= set(diff[0].split(";"))
    assert cfg["inherits_group"][:3] == [S.PROCESS_PARENT, S.AVOCADO_PARENT, S.CLEAR_PARENT]
    assert cfg["print_settings_id"] == PROCESS[model] and cfg["curr_bed_type"] == BED_TYPE[model]
    # the windows on extruder 2 (one of each per shell), every other part on 1
    parts = re.findall(r'<part id="\d+" subtype="normal_part">\s*<metadata key="name" value="([^"]+)"/>'
                       r'.*?<metadata key="extruder" value="(\d+)"/>', ms, re.S)
    shells = 2 if model == S.COMBINED else 1
    assert sorted(e for n, e in parts if n in S.WINDOWS) == ["2"] * (2 * shells)
    assert {e for n, e in parts if n not in S.WINDOWS} == {"1"}
    assert [_filaments(p) for p in plates] == PLATE_FILAMENTS[model]
    # flush [from][to]: avocado (1) to clear (2) at least 450 mm³, times the multiplier
    m = cfg["flush_volumes_matrix"]
    mult = float(cfg["flush_multiplier"][0])
    assert float(m[1]) * mult >= 450 and float(m[2]) * mult >= 150
