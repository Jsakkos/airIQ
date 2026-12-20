"""The sliced P1S projects for the shape-study models (enclosure/print/slice_shape_study.py).

The committed projects (no Bambu Studio needed), every one on the textured PEI plate:
- `airq-mini-a.p1s.gcode.3mf` (A revision 1): the hood with its windows on extruder 2 and its labels on 3, plate 1 on
  filaments 1, 2 and 3, plate 2 (the L-base) on 1, no support anywhere.
- `airq-mini-a-holders.p1s.gcode.3mf` (A revision 1's holder test): one plate, the post, tongue, cradle and snap base
  pieces floor down and the snap's hood strip front face down with a brim (2.5 x 9.5 mm on the plate, 8.2 mm tall);
  filament 1 only, no support.
- `airq-mini-b.p1s.gcode.3mf` (B revision 2): the hood with its windows on extruder 2 and its labels on 3, plate 1 on
  filaments 1, 2 and 3, plate 2 (the L-base) on 1, no support anywhere.
- `airq-mini-b-joint.p1s.gcode.3mf` (B revision 1's joint test): plate 1 the hood piece alone, with a brim; plate 2 the
  base piece and the grip coupon; filament 1 only, no support.
- `airq-mini-b-holders.p1s.gcode.3mf` (B revision 2's holder test): one plate, the tongue piece and the roof piece
  (front face down, the roof piece with a brim) and the cradle piece (floor down); filament 1 only, no support.
In all, the changed settings listed (calibrated values included) and the flush volumes.
Then all five sliced afresh into a temporary folder (skipped without Bambu Studio, or with a version other than
slice_shape_study.STUDIO_VERSION), with the same checks on each.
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
    out = tmp_path_factory.mktemp("sliced")
    presets = S.write_presets(out / "presets")              # not over the committed presets
    found = {}
    for job in S.JOBS:                                       # one slicer process at a time
        info = S.slice_model(job, studio, presets, out_dir=out, build=out / "work")
        assert info["stage"] == "done", info
        assert info.get("return_code") == 0, info
        assert info.get("error_string", "").strip(" .").lower() in ("", "success"), info
        found[job] = (Path(info["out"]), info)
    return found


def _plates(z: zipfile.ZipFile) -> list[str]:
    return re.findall(r'<plate>.*?</plate>', z.read("Metadata/slice_info.config").decode(), re.S)


def _filaments(plate: str) -> set[int]:
    return {int(i) for i, g in re.findall(r'<filament id="(\d+)"[^>]*used_g="([\d.]+)"', plate) if float(g) > 0}


def _objects(plate: str) -> set[str]:
    return set(re.findall(r'<object identify_id="\d+" name="([^"]+)"', plate))


def _part_extruders(ms: str) -> list[tuple[str, str]]:
    """(part name, extruder) for every solid part in model_settings.config: the part's own extruder, else its
    object's (Bambu Studio 02.06 writes every part's; 02.09 only where it differs from the object's)."""
    out = []
    for obj in re.findall(r'<object id="\d+">(.*?)</object>', ms, re.S):
        head = obj.split("<part", 1)[0]
        own = re.search(r'<metadata key="extruder" value="(\d+)"/>', head)
        for body in re.findall(r'<part id="\d+" subtype="normal_part"[^>]*>(.*?)</part>', obj, re.S):
            name = re.search(r'<metadata key="name" value="([^"]+)"/>', body).group(1)
            e = re.search(r'<metadata key="extruder" value="(\d+)"/>', body) or own
            out.append((name, e.group(1) if e else "1"))
    return out


PROCESS = {j: S.PROCESS_B1_NAME for j in S.JOBS}                 # every project: B revision 1's, no support
FILAMENTS = {"a": [S.AVOCADO_NAME, S.CLEAR_NAME, S.BLACK_NAME], "a-holders": [S.AVOCADO_NAME],
             "b": [S.AVOCADO_NAME, S.CLEAR_NAME, S.BLACK_NAME],
             "b-joint": [S.AVOCADO_NAME], "b-holders": [S.AVOCADO_NAME]}
PARENTS = {"a": [S.AVOCADO_PARENT, S.CLEAR_PARENT, S.BLACK_PARENT], "a-holders": [S.AVOCADO_PARENT],
           "b": [S.AVOCADO_PARENT, S.CLEAR_PARENT, S.BLACK_PARENT],
           "b-joint": [S.AVOCADO_PARENT], "b-holders": [S.AVOCADO_PARENT]}
PLATE_FILAMENTS = {"a": [{1, 2, 3}, {1}], "a-holders": [{1}], "b": [{1, 2, 3}, {1}], "b-joint": [{1}, {1}],
                   "b-holders": [{1}]}
PART_EXTRUDER = {"window_co2": "2", "window_pm": "2", "label_co2": "3", "label_pm": "3"}
JOINT_PLATES = [{S.joint_name("hood")}, {S.joint_name("base"), S.joint_name("grip")}]
HOLDERS_PLATES = [{S.holders_name("tongue"), S.holders_name("roof"), S.holders_name("cradle")}]
A_HOLDERS_PLATES = [{S.holders_name(p, "a") for p in ("post", "tongue", "cradle", "snap_base", "snap_hood")}]
HOLDERS = ("a-holders", "b-holders")


def _check_project(path: Path, job: str, committed: bool = False) -> None:
    """What every project, committed or fresh, must be: its plates, filaments, parts' extruders, settings, flush."""
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        cfg = json.loads(z.read("Metadata/project_settings.config"))
        ms = z.read("Metadata/model_settings.config").decode()
        plates = _plates(z)
        gcode = [z.read(f"Metadata/plate_{n}.gcode").decode() for n in range(1, len(plates) + 1)]
    n_plates = len(PLATE_FILAMENTS[job])
    assert len(plates) == n_plates and f"Metadata/plate_{n_plates + 1}.gcode" not in names
    for n, g in enumerate(gcode, 1):
        assert len(g) > 10_000 and f"Metadata/plate_{n}.png" in names
    assert [_filaments(p) for p in plates] == PLATE_FILAMENTS[job]
    assert cfg["curr_bed_type"] == "Textured PEI Plate"
    assert cfg["print_settings_id"] == PROCESS[job]
    assert cfg["filament_settings_id"] == FILAMENTS[job]
    assert cfg["inherits_group"] == [S.PROCESS_PARENT, *PARENTS[job], ""]
    assert cfg["wall_loops"] == "3" and cfg["top_shell_layers"] == "5" and cfg["bottom_shell_layers"] == "5"
    # the windows on 2 and the labels on 3, every other part on 1
    parts = _part_extruders(ms)
    assert parts
    for name, extruder in parts:
        assert extruder == PART_EXTRUDER.get(name, "1"), (name, extruder)
    # flush [from][to], n x n, times the multiplier
    n = len(FILAMENTS[job])
    m = [float(v) * float(cfg["flush_multiplier"][0]) for v in cfg["flush_volumes_matrix"]]
    assert len(m) == n * n
    flush = lambda a, b: m[a * n + b]                    # noqa: E731
    if n >= 2:
        assert flush(0, 1) >= 450 and flush(1, 0) >= 150                # avocado into clear, clear into avocado
    if n == 3:
        assert flush(0, 2) >= 200 and flush(1, 2) >= 200                # into black
        assert flush(2, 1) >= 600 and flush(2, 0) >= 300                # black into clear, black into avocado
        assert flush(2, 1) == max(m)                                     # black into clear needs the most
    assert cfg["enable_support"] == "0"
    for p, g in zip(plates, gcode):
        assert not re.search(r"^; FEATURE: Support", g, re.M)
        assert '<metadata key="support_used" value="false"/>' in p
    # no pressure advance in the presets (unused on the P1S: it takes the K stored for the AMS slot)
    assert not any("pressure_advance" in keys.split(";") for keys in cfg["different_settings_to_system"])
    # every floating vertical shell is one FLOATING_ACCOUNTED names (the holder tests' pieces have none)
    if job in HOLDERS:
        assert S.floating_shells(path) == [] and job not in S.FLOATING_ACCOUNTED
    else:
        assert S.floating_shells(path) and S.unaccounted_floating(job, path) == []
    if job in ("a", "b"):
        assert sorted(e for nm, e in parts if nm in S.WINDOWS) == ["2", "2"]
        assert sorted(e for nm, e in parts if nm in S.LABELS) == ["3", "3"]
        assert re.search(r"^M620 S1A", gcode[0], re.M) and re.search(r"^M620 S2A", gcode[0], re.M)
        assert not re.search(r"^M620 S[12]A", gcode[1], re.M)
        assert "; FEATURE: Prime tower" in gcode[0]
    if job == "b-joint":
        assert [_objects(p) for p in plates] == JOINT_PLATES
        hood = re.search(rf'<object id="\d+">\s*<metadata key="name" value="{re.escape(S.joint_name("hood"))}"/>'
                         r'(.*?)</object>', ms, re.S).group(1)
        assert '<metadata key="brim_type" value="outer_only"/>' in hood
        assert re.search(r"^; FEATURE: Brim", gcode[0], re.M)
    if job == "a-holders":
        assert [_objects(p) for p in plates] == A_HOLDERS_PLATES
        for piece in S.HOLDERS_PIECES[job]:                                 # a brim round the snap's hood strip only
            obj = re.search(rf'<object id="\d+">\s*<metadata key="name" value="{re.escape(S.holders_name(piece, "a"))}"/>'
                            r'(.*?)</object>', ms, re.S).group(1)
            brim = "outer_only" if piece == "snap_hood" else "no_brim"
            assert f'<metadata key="brim_type" value="{brim}"/>' in obj
        assert re.search(r"^; FEATURE: Brim", gcode[0], re.M)
    if job == "b-holders":
        assert [_objects(p) for p in plates] == HOLDERS_PLATES
        roof = re.search(rf'<object id="\d+">\s*<metadata key="name" value="{re.escape(S.holders_name("roof"))}"/>'
                         r'(.*?)</object>', ms, re.S).group(1)
        assert '<metadata key="brim_type" value="outer_only"/>' in roof
        assert re.search(r"^; FEATURE: Brim", gcode[0], re.M)


def _check_listed(path: Path, job: str) -> None:
    with zipfile.ZipFile(path) as z:
        cfg = json.loads(z.read("Metadata/project_settings.config"))
    diff = cfg["different_settings_to_system"]
    assert len(diff) == 2 + len(FILAMENTS[job]) and diff[0] and diff[-1] == ""
    process_keys = set(diff[0].split(";"))
    assert {"wall_loops", "bottom_shell_layers", "curr_bed_type"} <= process_keys
    # B's process (its revision 1 preset, kept for revision 2) and A revision 1's: no support, no tree keys
    assert not process_keys & {"enable_support", "support_on_build_plate_only", "tree_support_branch_diameter",
                               "tree_support_branch_diameter_angle"}
    for keys in diff[1:-1]:
        assert "default_filament_colour" in keys.split(";")


# ---------------------------------------------------------------- the fresh slice (Bambu Studio)

@pytest.mark.parametrize("job", S.JOBS)
def test_fresh_project(projects, job):
    path, info = projects[job]
    assert [p["id"] for p in info["sliced_plates"]] == list(range(1, len(PLATE_FILAMENTS[job]) + 1))
    _check_project(path, job)


@pytest.mark.parametrize("job", S.JOBS)
def test_changed_settings_are_listed(projects, job):
    _check_listed(projects[job][0], job)


# ---------------------------------------------------------------- the committed projects (no CLI)

COMMITTED = {job: S.HERE / S.project_name(job) for job in S.JOBS}


@pytest.mark.parametrize("job", S.JOBS)
def test_committed_project(job):
    _check_project(COMMITTED[job], job, committed=True)


@pytest.mark.parametrize("job", S.JOBS)
def test_committed_changed_settings_are_listed(job):
    _check_listed(COMMITTED[job], job)


@pytest.mark.parametrize("job", S.JOBS)
def test_textured_plate(job):
    with zipfile.ZipFile(COMMITTED[job]) as z:
        cfg = json.loads(z.read("Metadata/project_settings.config"))
        g = z.read("Metadata/plate_1.gcode").decode()
    assert cfg["curr_bed_type"] == "Textured PEI Plate"
    assert re.search(r"^; curr_bed_type = Textured PEI Plate$", g, re.M)


@pytest.mark.parametrize("job", ("a", "b"))
def test_model_has_no_support(job):
    with zipfile.ZipFile(COMMITTED[job]) as z:
        cfg = json.loads(z.read("Metadata/project_settings.config"))
        gcode = [z.read(f"Metadata/plate_{n}.gcode").decode() for n in (1, 2)]
    assert cfg["enable_support"] == "0"
    for g in gcode:
        assert not re.search(r"^; FEATURE: Support", g, re.M)


@pytest.mark.parametrize("job", ("a", "b"))
def test_model_three_filaments(job):
    with zipfile.ZipFile(COMMITTED[job]) as z:
        hood, base = _plates(z)
    assert _filaments(hood) == {1, 2, 3}
    assert _filaments(base) == {1}


def test_joint_project():
    with zipfile.ZipFile(COMMITTED["b-joint"]) as z:
        plates = _plates(z)
        gcode = [z.read(f"Metadata/plate_{n}.gcode").decode() for n in range(1, len(plates) + 1)]
        ms = z.read("Metadata/model_settings.config").decode()
    assert len(plates) == 2
    assert [_objects(p) for p in plates] == JOINT_PLATES      # the hood piece alone; the base piece and the grip coupon
    for g in gcode:
        assert len(g) > 10_000
        assert not re.search(r"^; FEATURE: Support", g, re.M)
    hood = re.search(rf'<metadata key="name" value="{re.escape(S.joint_name("hood"))}"/>(.*?)</object>', ms, re.S).group(1)
    assert '<metadata key="brim_type" value="outer_only"/>' in hood
    assert re.search(r"^; FEATURE: Brim", gcode[0], re.M)       # the hood piece's brim


HOLDERS_MINUTES = (25, 50)     # revision 2 goal 5: the holder test about 30-45 minutes (Bambu Studio's estimate)


def test_holders_project():
    """Revision 2 goal 5: one plate, the three pieces, filament 1, no support, a brim on the roof piece; its estimate
    about 30 to 45 minutes."""
    with zipfile.ZipFile(COMMITTED["b-holders"]) as z:
        plates = _plates(z)
        g = z.read("Metadata/plate_1.gcode").decode()
    assert [_objects(p) for p in plates] == HOLDERS_PLATES
    assert not re.search(r"^; FEATURE: Support", g, re.M)
    pred = float(re.search(r'<metadata key="prediction" value="([\d.]+)"/>', plates[0]).group(1))
    assert HOLDERS_MINUTES[0] * 60 <= pred <= HOLDERS_MINUTES[1] * 60


A_HOLDERS_MINUTES = (10, 50)   # A revision 1's holder test: one plate, under about 50 minutes (Bambu Studio's estimate)


def test_a_holders_project():
    """A revision 1's holder test: one plate, its five pieces, filament 1, no support; its estimate under about 50
    minutes."""
    with zipfile.ZipFile(COMMITTED["a-holders"]) as z:
        plates = _plates(z)
        g = z.read("Metadata/plate_1.gcode").decode()
    assert [_objects(p) for p in plates] == A_HOLDERS_PLATES
    assert not re.search(r"^; FEATURE: Support", g, re.M)
    pred = float(re.search(r'<metadata key="prediction" value="([\d.]+)"/>', plates[0]).group(1))
    assert A_HOLDERS_MINUTES[0] * 60 <= pred <= A_HOLDERS_MINUTES[1] * 60


def test_smooth_project_removed():
    assert not (S.HERE / "airq-mini-ab.p1s-smooth.gcode.3mf").exists()
    assert not (S.HERE / "shape_study_smooth.process.json").exists()
    assert S.JOBS == ("a", "a-holders", "b", "b-joint", "b-holders")
    assert S.DEFAULT_JOBS == S.JOBS


# ---------------------------------------------------------------- presets and calibration (system presets only)

needs_system = pytest.mark.skipif(not S.SYSTEM.exists(), reason="Bambu Studio's system presets not found")


@needs_system
def test_calibration_folds_in(tmp_path, monkeypatch):
    monkeypatch.setitem(S.CALIBRATION, "black", {"filament_flow_ratio": "0.95"})
    presets = S.write_presets(tmp_path)
    written = json.loads((tmp_path / S.BLACK_JSON.name).read_text(encoding="utf-8"))
    assert written["name"] == S.BLACK_NAME and written["inherits"] == S.BLACK_PARENT
    assert set(written["filament_flow_ratio"]) == {"0.95"}
    lists = S.settings_lists(S.job_presets(presets, "b"))
    assert "filament_flow_ratio" in lists[3].split(";")       # filament 3, the black
    assert "filament_flow_ratio" not in lists[1].split(";")


@needs_system
def test_matte_parents_for_the_p1s(tmp_path):
    """The avocado and the black on Bambu's PETG Matte (GFG03, the AMS's id for both spools), the clear on PETG
    Translucent; each parent lists the P1S with the 0.4 nozzle; no calibrated values yet (CALIBRATION empty)."""
    assert S.AVOCADO_PARENT == S.BLACK_PARENT == "Bambu PETG Matte @BBL P1P 0.4 nozzle"
    assert S.CLEAR_PARENT == "Bambu PETG Translucent @BBL X1C"
    for parent in (S.AVOCADO_PARENT, S.CLEAR_PARENT):
        assert "Bambu Lab P1S 0.4 nozzle" in S.flatten("filament", parent)["compatible_printers"]
    assert S.flatten("filament", S.AVOCADO_PARENT)["filament_id"] == "GFG03"
    assert S.CALIBRATION == {"avocado": {}, "clear": {}, "black": {}}
    presets = S.write_presets(tmp_path)
    for key, path in (("avocado", S.AVOCADO_JSON), ("black", S.BLACK_JSON)):
        written = json.loads((tmp_path / path.name).read_text(encoding="utf-8"))
        assert written["inherits"] == S.AVOCADO_PARENT and "pressure_advance" not in written
        assert written["nozzle_temperature"] == S.flatten("filament", S.AVOCADO_PARENT)["nozzle_temperature"]
    black = json.loads((tmp_path / S.BLACK_JSON.name).read_text(encoding="utf-8"))
    assert black["default_filament_colour"] == [S.BLACK_COLOUR]
    assert S.settings_lists(S.job_presets(presets, "b"))[1:4] == ["default_filament_colour"] * 3


def test_floating_log_empty(tmp_path):
    """02.09's CLI log is empty: the check says it could not run (None), not that it found nothing ([])."""
    log = tmp_path / "x.log"
    log.write_text("", encoding="utf-8")
    assert S.floating_log_lines(str(log)) is None
    assert S.floating_log_lines(str(tmp_path / "missing.log")) is None
    log.write_text("slicing\nWarning: floating regions found\n", encoding="utf-8")
    assert S.floating_log_lines(str(log)) == ["Warning: floating regions found"]


@needs_system
def test_b1_process(tmp_path):
    S.write_presets(tmp_path)
    p = json.loads((tmp_path / S.PROCESS_B1_JSON.name).read_text(encoding="utf-8"))
    assert p["name"] == S.PROCESS_B1_NAME and p["enable_support"] == "0" and p["curr_bed_type"] == "Textured PEI Plate"
    assert S.PROCESS_B1_CHANGES == {k: v for k, v in {**S.PROCESS_CHANGES, "enable_support": "0"}.items()
                                    if k not in ("support_type", "support_on_build_plate_only",
                                                 "tree_support_branch_diameter", "tree_support_branch_diameter_angle")}


def test_read_user_calibration(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "USER", tmp_path)
    assert S.read_user_calibration(S.BLACK_NAME) == {}                  # no user folder at all
    (tmp_path / "3904033860" / "filament").mkdir(parents=True)
    assert S.read_user_calibration(S.BLACK_NAME) == {}                  # the folder, but not the preset
    (tmp_path / "3904033860" / "filament" / f"{S.BLACK_NAME}.json").write_text(json.dumps({
        "name": S.BLACK_NAME, "nozzle_temperature": ["250"], "filament_flow_ratio": ["0.97"],
        "pressure_advance": ["0.028"], "filament_retraction_length": ["0.6"], "hot_plate_temp": ["80"]}),
        encoding="utf-8")
    got = S.read_user_calibration(S.BLACK_NAME)
    # final review: no pressure advance (inert on the P1S, which uses the K stored for the AMS slot), so a --calibrated
    # reslice keeps the committed projects' "no pressure_advance among the listed changes"
    assert got == {"nozzle_temperature": ["250"], "filament_flow_ratio": ["0.97"], "filament_retraction_length": ["0.6"]}
    assert not any("pressure_advance" in k for k in S.CALIBRATION_KEYS)
