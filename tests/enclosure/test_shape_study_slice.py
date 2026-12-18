"""The sliced P1S projects for the shape-study models (enclosure/print/slice_shape_study.py).

The committed projects (`enclosure/print/airq-mini-*.p1s.gcode.3mf`, no Bambu Studio needed): the windows on
extruder 2, plate 1 on filaments 1 and 2 and plate 2 on 1, the changed settings listed, the flush into the clear.
Then both models sliced afresh into a temporary folder (skipped without Bambu Studio, or with a version other than
slice_shape_study.STUDIO_VERSION), the same checks on each:
two plates with G-code, the shell plate on filaments 1 and 2 (shell and windows), the base plate on filament 1
only, and the changed settings listed in different_settings_to_system.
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
    for m in S.MODELS:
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


@pytest.mark.parametrize("model", S.MODELS)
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
    assert cfg["print_settings_id"] == S.PROCESS_NAME
    assert cfg["wall_loops"] == "3" and cfg["top_shell_layers"] == "5" and cfg["bottom_shell_layers"] == "5"
    assert cfg["curr_bed_type"] == "Textured PEI Plate"


# ---------------------------------------------------------------- the committed projects (no CLI)

COMMITTED = {m: S.HERE / f"airq-mini-{m}.p1s.gcode.3mf" for m in S.MODELS}


@pytest.mark.parametrize("model", S.MODELS)
def test_committed_project(model):
    with zipfile.ZipFile(COMMITTED[model]) as z:
        cfg = json.loads(z.read("Metadata/project_settings.config"))
        ms = z.read("Metadata/model_settings.config").decode()
        p1, p2 = _plates(z)
        for n in (1, 2):
            assert len(z.read(f"Metadata/plate_{n}.gcode")) > 10_000
    diff = cfg["different_settings_to_system"]
    assert len(diff) == 4 and "wall_loops" in diff[0].split(";")
    assert cfg["inherits_group"][:3] == [S.PROCESS_PARENT, S.AVOCADO_PARENT, S.CLEAR_PARENT]
    # the windows on extruder 2, every other part on 1
    parts = dict(re.findall(r'<part id="\d+" subtype="normal_part">\s*<metadata key="name" value="([^"]+)"/>'
                            r'.*?<metadata key="extruder" value="(\d+)"/>', ms, re.S))
    assert {w: parts[w] for w in S.WINDOWS} == {"window_co2": "2", "window_pm": "2"}
    assert {k: v for k, v in parts.items() if k not in S.WINDOWS} and all(
        v == "1" for k, v in parts.items() if k not in S.WINDOWS)
    assert _filaments(p1) == {1, 2} and _filaments(p2) == {1}
    # flush [from][to]: avocado (1) to clear (2) at least 450 mm³, times the multiplier
    m = cfg["flush_volumes_matrix"]
    mult = float(cfg["flush_multiplier"][0])
    assert float(m[1]) * mult >= 450 and float(m[2]) * mult >= 150
