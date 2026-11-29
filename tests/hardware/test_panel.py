"""The fab panel (tools/hw/panel.py; option A' of the simplification brief): the main board and the
sense tongue joined for one JLC order.

Pure Python on the committed files (no KiCad needed):
- the geometry: JLC's minimum slot, the tabs only where the boards can take a stub (the tongue's
  short ends; the main board's rear edge, clear of the USB-C mouth and the module's antenna strip);
- the panel is not stale: it holds every footprint, track and via of the two committed boards,
  the tongue's moved by the panel offset (rebuild with `tools/hw/panel.py` after either board
  changes);
- the upload files: unique designators, the BOM's lines merged by LCSC part, the CPL equal to the
  two boards' CPLs with the tongue's renamed and moved.
"""
import csv
import zipfile
from pathlib import Path

import pytest

import panel as P
from sexpr import child, children, parse

REPO = Path(__file__).resolve().parents[2]
FAB = REPO / "hardware/fab/panel"
JLC_MIN_SLOT = 1.0          # "Min. Non-Plated Slots: 1.0mm" (hardware/README.md)


def _tree(path):
    return parse(Path(path).read_text(encoding="utf-8"))


def _csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


@pytest.fixture(scope="module")
def boards():
    return (_tree(P.MAIN.with_suffix(".kicad_pcb")), _tree(P.TONGUE.with_suffix(".kicad_pcb")),
            _tree(P.OUT.with_suffix(".kicad_pcb")))


@pytest.fixture(scope="module")
def refs(boards):
    main, tongue, _ = boards
    return P.tongue_refs(tongue, main)


def test_slots_and_tabs():
    outer, slots = P.outline()
    tx0, ty0 = P.TONGUE_AT
    tx1, ty1 = tx0 + P.TONGUE_W, ty0 + P.TONGUE_H
    assert P.SLOT >= JLC_MIN_SLOT
    # the slot polygon: between the tongue and the main board's rear edge (y 0), and either side
    assert min(y for _, y in slots) == pytest.approx(ty0 + P.TAB_Y[1])
    assert max(y for _, y in slots) == 0.0 and ty1 == pytest.approx(-P.SLOT)
    # tabs: on the tongue's short ends only, clear of its front and rear edges (>= 1 mm), and their
    # holes clear of the T/RH sensor's isolation area (tongue y <= 8.3)
    assert P.TAB_Y[0] >= 1.0 and P.TONGUE_H - P.TAB_Y[1] >= 1.0
    top_hole = P.TAB_Y[0] + (P.TAB_Y[1] - P.TAB_Y[0]) / 2 - (P.BITE_N - 1) / 2 * P.BITE_PITCH - P.BITE_HOLE / 2
    assert top_hole > 8.3
    tab_x = {x for x, y in outer if y == pytest.approx(ty0 + P.TAB_Y[0])}
    assert {tx0, tx1} <= tab_x
    # the outline crosses y = 0 (the main board's rear edge) only at the two arms' outer sides
    arm_l, arm_r = (min(tab_x), min(tab_x) + P.ARM), (max(tab_x) - P.ARM, max(tab_x))
    assert arm_l == (0.0, P.ARM) and arm_r == (tx1 + P.SLOT, tx1 + P.SLOT + P.ARM)


def test_arms_avoid_the_usb_mouth_and_the_antenna_strip():
    import yaml
    mech = yaml.safe_load((REPO / "hardware/interface.yaml").read_text(encoding="utf-8"))["mechanical"]["main"]
    outer, _ = P.outline()
    xs = sorted({x for x, y in outer if y < 0})
    arms = [(xs[0], xs[0] + P.ARM), (xs[-1] - P.ARM, xs[-1])]
    module_x0 = mech["antenna"]["module_body"][0][0]            # 41.0: the module overhangs the rear edge there
    usb = P.MAIN.parent.parent.parent / "src/main/layout.yaml"
    j1_x = yaml.safe_load(usb.read_text(encoding="utf-8"))["placement"]["J1"]["at"][0]
    for a0, a1 in arms:
        assert a1 <= module_x0
        assert a1 <= j1_x - 4.5 or a0 >= j1_x + 4.5             # the USB-C mouth (8.94 wide) stays clear


def _items(tree, kind):
    return [c for c in tree if isinstance(c, list) and c and c[0] == kind]


def _fp_at(tree):
    out = {}
    for fp in _items(tree, "footprint"):
        ref = next(str(p[2]) for p in children(fp, "property") if p[1] == "Reference")
        at = child(fp, "at")
        out[ref] = (round(float(at[1]), 4), round(float(at[2]), 4))
    return out


def test_panel_is_not_stale(boards, refs):
    main, tongue, panel = boards
    got = {r: at for r, at in _fp_at(panel).items() if not r.startswith("MB")}   # MB: the mouse bites
    want = dict(_fp_at(main))
    dx, dy = P.TONGUE_AT
    for r, (x, y) in _fp_at(tongue).items():
        want[refs[r]] = (round(x + dx, 4), round(y + dy, 4))
    assert got == want
    for kind in ("segment", "via", "arc"):
        assert len(_items(panel, kind)) == len(_items(main, kind)) + len(_items(tongue, kind)), kind


def test_tongue_nets_stay_apart(boards):
    _, _, panel = boards
    nets = {str(n[1]) for fp in _items(panel, "footprint") for pad in children(fp, "pad")
            for n in children(pad, "net")}
    tongue_nets = {n for n in nets if n.startswith(P.NET_PREFIX)}
    assert {"tongue/GND", "tongue/+3V3", "tongue/sense/I2C_SDA", "tongue/sense/I2C_SCL"} <= tongue_nets


def test_bom_and_cpl(refs):
    bom = _csv(FAB / "bom.csv")
    cpl = _csv(FAB / "cpl.csv")
    assert bom[0] == ["Comment", "Designator", "Footprint", "LCSC"]
    lcsc = [r[3] for r in bom[1:]]
    assert len(lcsc) == len(set(lcsc))                          # one line (one feeder) per part
    des = [d for r in bom[1:] for d in r[1].split(",")]
    assert len(des) == len(set(des))
    main_bom = _csv(REPO / "hardware/fab/main/bom.csv")[1:]
    tongue_bom = _csv(REPO / "hardware/fab/tongue/bom.csv")[1:]
    want = {d for r in main_bom for d in r[1].split(",")} | {refs[d] for r in tongue_bom for d in r[1].split(",")}
    assert set(des) == want
    assert {r[0] for r in cpl[1:]} == want
    # the tongue's CPL rows: its own CPL moved by the panel offset (both are mm from the board's
    # bottom-left corner, Y up; the tongue's bottom-left is at layout (3.5, -2), 32 mm above the
    # panel's origin)
    rows = {r[0]: r for r in cpl[1:]}
    dx, dy = P.TONGUE_AT[0], 30.0 - (P.TONGUE_AT[1] + P.TONGUE_H)
    mm = lambda s: float(s.removesuffix("mm"))                      # noqa: E731
    for r in _csv(REPO / "hardware/fab/tongue/cpl.csv")[1:]:
        p = rows[refs[r[0]]]
        assert (mm(p[1]), mm(p[2]), p[3], p[4]) == pytest.approx((mm(r[1]) + dx, mm(r[2]) + dy, r[3], r[4]))


def test_every_break_line_is_perforated():
    """Four mouse bites (three 0.5 mm NPTH holes at 1.0 mm pitch), each centred on a break line:
    the tongue's two short ends and the two arms on the main board's rear edge (y 0). The holes keep
    >= 0.5 mm of web between them (JLC's hole spacing) and stay inside their tab's width."""
    assert P.BITE_PITCH - P.BITE_HOLE >= 0.5
    span = (P.BITE_N - 1) * P.BITE_PITCH + P.BITE_HOLE
    assert span <= P.ARM - 0.5 and span <= P.TAB_Y[1] - P.TAB_Y[0] - 0.5
    rows = P.bite_rows()
    tx0, tx1 = P.TONGUE_AT[0], P.TONGUE_AT[0] + P.TONGUE_W
    assert sorted(x for x, _, rot in rows if rot == 90) == [tx0, tx1]
    assert all(y == 0.0 for _, y, rot in rows if rot == 0) and sum(rot == 0 for *_, rot in rows) == 2
    # the drill file: 12 holes of 0.5 mm at those places (drill origin: the panel's bottom-left
    # corner, Y up, so the main board's rear edge is at Y 30)
    drl = next(zipfile.ZipFile(FAB / "airq-panel-gerbers.zip").open(n).read().decode()
               for n in zipfile.ZipFile(FAB / "airq-panel-gerbers.zip").namelist() if n.endswith("NPTH.drl"))
    tool = next(line.split("C")[0] for line in drl.splitlines() if line.startswith("T") and line.endswith("C0.500"))
    block = drl.split(f"\n{tool}\n", 1)[1].split("\nT", 1)[0]
    hits = {(round(float(x), 2), round(float(y), 2)) for x, y in
            (line[1:].split("Y") for line in block.splitlines() if line.startswith("X"))}
    want = set()
    for x, y, rot in rows:
        for i in range(P.BITE_N):
            d = (i - (P.BITE_N - 1) / 2) * P.BITE_PITCH
            hx, hy = (x + d, y) if rot == 0 else (x, y + d)
            want.add((round(hx, 2), round(30.0 - hy, 2)))
    assert hits == want


def test_antenna_keepout_is_clipped_on_the_panel_only(boards):
    main, _, panel = boards

    def keepout(tree):
        z = next(z for z in _items(tree, "zone") if (child(z, "name") or [0, ""])[1] == "ANTENNA_KEEPOUT")
        ys = [float(p[2]) for p in child(child(z, "polygon"), "pts")[1:]]
        pads = next(c[1] for c in child(z, "keepout")[1:] if c[0] == "pads")
        return min(ys), str(pads)

    assert keepout(main) == (94.0, "not_allowed")       # the main board itself: unchanged
    assert keepout(panel) == (P.ORIGIN[1], "allowed")    # the panel: clipped to y >= 0, bare holes in


def test_gerber_zip_has_every_layer():
    names = zipfile.ZipFile(FAB / "airq-panel-gerbers.zip").namelist()
    for suffix in ("F_Cu.gtl", "B_Cu.gbl", "F_Paste.gtp", "F_Silkscreen.gto", "F_Mask.gts", "B_Mask.gbs",
                   "Edge_Cuts.gm1", "PTH.drl", "NPTH.drl"):
        assert any(n.endswith(suffix) for n in names), suffix
