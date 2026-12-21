"""The airQ's sliced Bambu Studio projects (enclosure/print/slice_airq.py), read from the committed files: the textured
plate, no support, the Bambu PETG Matte parents for the P1S, each part on its airq.COLOURS filament, the changed
settings listed (so Bambu Studio reopens them), and every floating vertical shell accounted for."""
import json
import re
import sys
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "enclosure" / "print"))
import slice_airq as SA  # noqa: E402
import slice_shape_study as SS  # noqa: E402

import airq  # noqa: E402

COMMITTED = {job: SA.HERE / SA.project_name(job) for job in SA.JOBS}
PARENTS = {"avocado": SS.AVOCADO_PARENT, "clear": SS.CLEAR_PARENT, "black": SS.BLACK_PARENT}
NAMES = {"avocado": SS.AVOCADO_NAME, "clear": SS.CLEAR_NAME, "black": SS.BLACK_NAME}
PLATE_OBJECTS = {"airq": [{SA.HOOD}, {SA.BASE}, set(SA.SMALL.values()) - {SA.SMALL["light_guide"]},
                          {SA.SMALL["light_guide"]}], "airq-joint": [set(SA.JOINT.values())]}
# one filament a plate, but the hood with its flush dot (a few layers): a plate of small parts in two filaments
# changes filament on every layer (clear and black side by side: 6.8 h and 85 g against 1.8 h and 14 g in one)
PLATE_FILAMENTS = {"airq": [{1, 3}, {1}, {3}, {2}], "airq-joint": [{1}]}


def _plates(z):
    return re.findall(r"<plate>.*?</plate>", z.read("Metadata/slice_info.config").decode(), re.S)


def _filaments(plate):
    return {int(i) for i, g in re.findall(r'<filament id="(\d+)"[^>]*used_g="([\d.]+)"', plate) if float(g) > 0}


def _objects(plate):
    return set(re.findall(r'<object identify_id="\d+" name="([^"]+)"', plate))


def _part_extruders(ms):
    """(part name, extruder): the part's own, else its object's."""
    out = []
    for obj in re.findall(r'<object id="\d+">(.*?)</object>', ms, re.S):
        own = re.search(r'<metadata key="extruder" value="(\d+)"/>', obj.split("<part", 1)[0])
        for body in re.findall(r'<part id="\d+" subtype="normal_part"[^>]*>(.*?)</part>', obj, re.S):
            name = re.search(r'<metadata key="name" value="([^"]+)"/>', body).group(1)
            e = re.search(r'<metadata key="extruder" value="(\d+)"/>', body) or own
            out.append((name, int(e.group(1)) if e else 1))
    return out


def test_part_filaments_follow_the_colours():
    assert set(airq.COLOURS.values()) <= set(SA.FILAMENT_ORDER) and "white" not in SA.FILAMENT_ORDER
    assert SA.PART_EXTRUDER == {"dot": 3, "zone_wall": 3, "light_guide": 2, "led_mask": 3, "gap_stop": 3, "adapter_keeper": 3}
    objects = [p for _, _, parts, _, _ in SA.job_objects("airq") for p in parts]
    assert sorted(objects) == sorted(airq.PRINT_PARTS)


def test_plates_on_bambu_grid():
    """Bambu Studio lays plates out round(sqrt(n)) (+1) columns wide: two plates in a row, the third under the first."""
    assert [SA.plate_columns(n) for n in (1, 2, 3, 4, 5)] == [1, 2, 2, 2, 3]
    plates = SA.on_grid([("a", {"o1": (128.0, 128.0)}), ("b", {"o2": (128.0, 128.0)}), ("c", {"o3": (128.0, 128.0)})])
    # build_stage2 adds p * PLATE_PITCH to x: the third lands at column 0, row 1
    assert plates[2][1]["o3"][0] + 2 * SS.PLATE_PITCH == 128.0 and plates[2][1]["o3"][1] == 128.0 - SS.PLATE_PITCH
    assert plates[1][1]["o2"] == (128.0, 128.0)


def test_one_filament_objects_carry_it():
    """Bambu Studio prints a one-part object on its object's extruder and drops the part's own: an object whose parts
    are all on one PART_EXTRUDER filament gets it at the object level too; a mixed object keeps filament 1."""
    ms = ('<config>\n  <object id="2">\n    <metadata key="name" value="airq zone wall"/>\n'
          '    <metadata key="extruder" value="1"/>\n    <part id="1" subtype="normal_part">\n'
          '      <metadata key="name" value="zone_wall"/>\n    </part>\n  </object>\n'
          '  <object id="5">\n    <metadata key="name" value="airq hood + dot"/>\n'
          '    <metadata key="extruder" value="1"/>\n    <part id="3" subtype="normal_part">\n'
          '      <metadata key="name" value="shell"/>\n    </part>\n    <part id="4" subtype="normal_part">\n'
          '      <metadata key="name" value="dot"/>\n    </part>\n  </object>\n</config>\n')
    with SA.part_extruders():
        out = SS.set_part_extruders(ms, 3)
    assert dict(_part_extruders(out)) == {"zone_wall": 3, "shell": 1, "dot": 3}
    heads = [o.split("<part", 1)[0] for o in re.findall(r'<object id="\d+">(.*?)</object>', out, re.S)]
    assert ['value="3"' in heads[0], 'value="3"' in heads[1]] == [True, False]
    assert SS.set_part_extruders is not None and SS.PART_EXTRUDER is not SA.PART_EXTRUDER   # put back


def test_process_preset():
    proc = json.loads(SA.PROCESS_JSON.read_text(encoding="utf-8"))
    assert proc["name"] == SA.PROCESS_NAME and proc["inherits"] == SS.PROCESS_PARENT
    assert proc["enable_support"] == "0" and proc["curr_bed_type"] == "Textured PEI Plate"
    assert proc["wall_loops"] == "3" and proc["top_shell_layers"] == "5" and proc["bottom_shell_layers"] == "5"


@pytest.mark.parametrize("job", SA.JOBS)
def test_airq_project_settings(job):
    path = COMMITTED[job]
    with zipfile.ZipFile(path) as z:
        cfg = json.loads(z.read("Metadata/project_settings.config"))
        ms = z.read("Metadata/model_settings.config").decode()
        plates = _plates(z)
        gcode = [z.read(f"Metadata/plate_{n}.gcode").decode() for n in range(1, len(plates) + 1)]
    keys = SA.JOB_FILAMENTS[job]
    assert len(plates) == len(PLATE_OBJECTS[job])
    assert [_objects(p) for p in plates] == PLATE_OBJECTS[job]
    assert [_filaments(p) for p in plates] == PLATE_FILAMENTS[job]
    assert cfg["curr_bed_type"] == "Textured PEI Plate"
    assert cfg["print_settings_id"] == SA.PROCESS_NAME
    assert cfg["filament_settings_id"] == [NAMES[k] for k in keys]
    assert cfg["inherits_group"] == [SS.PROCESS_PARENT, *(PARENTS[k] for k in keys), ""]
    assert PARENTS["avocado"] == PARENTS["black"] == "Bambu PETG Matte @BBL P1P 0.4 nozzle"
    assert cfg["enable_support"] == "0"
    for p, g in zip(plates, gcode):
        assert len(g) > 10_000 and re.search(r"^; curr_bed_type = Textured PEI Plate$", g, re.M)
        assert not re.search(r"^; FEATURE: Support", g, re.M)
        assert '<metadata key="support_used" value="false"/>' in p
    # each part on its colour's filament
    parts = _part_extruders(ms)
    assert parts
    for name, e in parts:
        assert e == SA.PART_EXTRUDER.get(name, 1), (name, e)
    # the changed settings are listed: process, each filament, the machine (empty)
    diff = cfg["different_settings_to_system"]
    assert len(diff) == 2 + len(keys) and diff[0] and diff[-1] == ""
    assert {"wall_loops", "bottom_shell_layers", "curr_bed_type"} <= set(diff[0].split(";"))
    assert all("default_filament_colour" in d.split(";") for d in diff[1:-1])
    # every floating vertical shell is one FLOATING_ACCOUNTED names
    assert SA.unaccounted_floating(job, path) == []
