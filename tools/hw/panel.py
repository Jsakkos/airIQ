"""Panel the main board and the sense tongue into one board for one JLC order (option A', the
simplification brief, docs/superpowers/specs/2026-11-29-airq-v3-simplification-brief.md).

    uv run --with pyyaml python tools/hw/panel.py

The two boards stay separate KiCad projects: their own builds, STEP models, interface.yaml frames
and enclosures are unchanged. This script only joins the two *routed, built* boards
(hardware/kicad/main/airq-main.kicad_pcb and hardware/kicad/tongue/airq-tongue.kicad_pcb) into
hardware/kicad/panel/airq-panel.kicad_pcb, checks it, and writes one set of JLC upload files into
hardware/fab/panel/. One order then pays one setup fee, one stencil and one PCB.

Geometry (layout frame of the main board: mm from its top-left = rear-left corner, +Y toward the
front edge; the tongue sits behind the main board's rear edge, at negative Y):

    y -15 +------ tongue 22 x 13 (front edge, VEML7700 window, outward) ------+
          |                                                                    |
    y -6.4 +--+ tab o                                                o tab +---+
       arm |   |  (2.0 slot)                                    (2.0)     |   | arm
    y -2   |   +--------------------- (2.0 slot) ------------------------+   |
    y 0  --+ooo+------------------- main board rear edge ---------------------+ooo+-----
          x 0  3  5                                                 27  29  32        60
          (o: a row of three 0.5 mm mouse-bite holes on the break line)

- The tongue keeps its own orientation (its front edge, the VEML7700's window, faces -Y, away from
  the main board; its Qwiic mouth faces the slot). Its long edges, front and rear, stay free of
  tabs (hardware/README.md: "keep rails and tabs off the front and rear edges"): the two tabs are on
  its short ends, at tongue y 8.6 .. 11.6: clear of the island's slot and its isolation area
  (SENSOR_ISOLATION ends at tongue y 8.3), H1 and the parts.
- Each tab joins a 3.0 mm arm that joins the main board's rear edge: the only main-board edge with
  room for a stub after breaking (about 6 mm to the rear wall in both enclosures; the right edge
  has 0.2 mm in the mini, the left edge J2/J4's plugs, the front edge the LEDs, J7 and SW1). The
  arms sit left of H1 (x 0 .. 3) and right of the buck's C1 (x 29 .. 32; the module's antenna strip
  starts at x 41).
- Every break line (the tongue's two short ends, the two arms at the main board's rear edge) is
  perforated: a mouse bite of three 0.5 mm non-plated holes at 1.0 mm pitch, centred on the line
  (footprint panel:MouseBite_3x0.5mm_P1.0mm, hardware/kicad/panel/panel.pretty). That leaves 1.5 mm
  of FR-4 per line: bend the tongue to snap it out of its arms, then snap the arms off the main
  board the same way (or cut along the holes with flush cutters), and file the half-hole scallops
  smooth.
- Slots are 2.0 mm (JLC's minimum milled slot is 1.0); the holes keep 0.5 mm of web between them
  and 0.25 mm to the tab's sides.

Nets and references: the tongue's nets get the prefix `tongue/` (they meet the main board's only
through the Qwiic cable, so they must not share names) and its references continue the main
board's numbering (U1 -> U6, C1 -> C29, ...), so the BOM and CPL designators are unique. Its DRC
rule follows the rename.
"""
from __future__ import annotations

import csv
import io
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import kicad_env  # noqa: E402
from build import run_drc  # noqa: E402,F401  (same DRC call, without schematic parity below)
from jlc import DRILL_ARGS, GERBER_ARGS, cpl_from_pos, gerber_zip  # noqa: E402
from sexpr import QStr, child, dumps, parse  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
MAIN = REPO / "hardware/kicad/main/airq-main"
TONGUE = REPO / "hardware/kicad/tongue/airq-tongue"
OUT = REPO / "hardware/kicad/panel/airq-panel"
FAB = REPO / "hardware/fab/panel"
BUILD = REPO / "build"

ORIGIN = (100.0, 100.0)          # both boards' top-left corner on the page (layout.yaml origin)
TONGUE_AT = (5.0, -15.0)         # the tongue's top-left corner in the main board's layout frame
TONGUE_W, TONGUE_H = 22.0, 13.0
SLOT = 2.0                        # milled gap between the pieces
ARM = 3.0                         # width of the arms and the tabs
TAB_Y = (8.6, 11.6)               # the tabs' span on the tongue's short ends, tongue frame
NET_PREFIX = "tongue/"
BITE_LIB = "panel"
BITE_NAME = "MouseBite_3x0.5mm_P1.0mm"
BITE_HOLE, BITE_PITCH, BITE_N = 0.5, 1.0, 3
# Renamed references whose longer text would run into an edge: their text goes to the other side
# of the part (C1 -> C29 sits beside the island's slot; "C1" fitted there, "C29" does not).
REF_TEXT_FLIP = {"C29"}


def outline() -> tuple[list, list]:
    """The panel's outline and its one internal cutout (the slots), layout frame."""
    tx0, ty0 = TONGUE_AT
    tx1, ty1 = tx0 + TONGUE_W, ty0 + TONGUE_H            # 27.0, -2.0
    ax0 = tx0 - SLOT - ARM                               # left arm's outer edge: 0.0
    ax1 = tx1 + SLOT + ARM                               # right arm's outer edge: 32.0
    tab0, tab1 = ty0 + TAB_Y[0], ty0 + TAB_Y[1]          # -6.4, -3.4
    outer = [(ax0, 30.0), (ax0, tab0), (tx0, tab0), (tx0, ty0), (tx1, ty0), (tx1, tab0),
             (ax1, tab0), (ax1, 0.0), (60.0, 0.0), (60.0, 30.0)]
    slots = [(ax0 + ARM, 0.0), (ax0 + ARM, tab1), (tx0, tab1), (tx0, ty1), (tx1, ty1),
             (tx1, tab1), (ax1 - ARM, tab1), (ax1 - ARM, 0.0)]
    return outer, slots


def _num(v: float) -> str:
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _poly(pts, uuid: str) -> list:
    ox, oy = ORIGIN
    return ["gr_poly", ["pts", *[["xy", _num(ox + x), _num(oy + y)] for x, y in pts]],
            ["stroke", ["width", "0.05"], ["type", "default"]], ["fill", "no"],
            ["layer", QStr("Edge.Cuts")], ["uuid", QStr(uuid)]]


def _is_edge(item) -> bool:
    return isinstance(item, list) and item and str(item[0]).startswith("gr_") and \
        (child(item, "layer") or [None, None])[1] == "Edge.Cuts"


_XY_HEADS = {"at", "start", "end", "mid", "center", "xy"}


def _translate(node, dx: float, dy: float, top: bool = True) -> None:
    """Move every absolute coordinate in a top-level board item by (dx, dy). Inside a footprint
    only its own `at` is absolute (pads, texts and graphics are relative to it)."""
    if not isinstance(node, list):
        return
    is_fp = top and node and node[0] == "footprint"
    for c in node:
        if not isinstance(c, list) or not c:
            continue
        if c[0] in _XY_HEADS and len(c) >= 3:
            c[1] = _num(float(c[1]) + dx)
            c[2] = _num(float(c[2]) + dy)
        elif is_fp:
            continue
        else:
            _translate(c, dx, dy, top=False)


def _rename_net(name: str, refs: dict) -> str:
    m = re.match(r"unconnected-\((\w+?)-(.*)\)$", name)
    if m:
        return f"unconnected-({refs.get(m.group(1), m.group(1))}-{m.group(2)})"
    return NET_PREFIX + name.lstrip("/")


def _rename(node, refs: dict) -> None:
    if not isinstance(node, list):
        return
    if node and node[0] == "net" and len(node) == 2:
        node[1] = QStr(_rename_net(str(node[1]), refs))
        return
    if node and node[0] == "property" and len(node) > 2 and node[1] == "Reference":
        node[2] = QStr(refs.get(str(node[2]), str(node[2])))
        flip = str(node[2]) in REF_TEXT_FLIP
        at = child(node, "at")
        if flip and at is not None:       # a longer name would run into an edge: other side
            at[2] = _num(-float(at[2]))
    for c in node:
        _rename(c, refs)


def _refs_of(tree) -> list[str]:
    return [str(p[2]) for fp in tree if isinstance(fp, list) and fp and fp[0] == "footprint"
            for p in fp if isinstance(p, list) and p[:2] == ["property", "Reference"]]


def tongue_refs(tongue, main) -> dict:
    """The tongue's references renumbered past the main board's (U1 -> U6 with U1..U5 on the main
    board): unique in the BOM and CPL, and no longer on the silkscreen than they need to be."""
    top: dict[str, int] = {}
    for r in _refs_of(main):
        m = re.match(r"([A-Z]+)(\d+)$", r)
        top[m.group(1)] = max(top.get(m.group(1), 0), int(m.group(2)))
    refs = {}
    for r in sorted(_refs_of(tongue), key=lambda r: (re.match(r"[A-Z]+", r).group(0), int(re.search(r"\d+", r).group(0)))):
        p = re.match(r"([A-Z]+)", r).group(1)
        top[p] = top.get(p, 0) + 1
        refs[r] = f"{p}{top[p]}"
    return refs


def bite_rows() -> list[tuple[float, float, float]]:
    """The mouse-bite rows: (x, y, rotation) of each row's centre, layout frame. Rotation 0 = holes
    along X (the arms' break lines on y = 0), 90 = along Y (the tongue's short ends)."""
    tx0, ty0 = TONGUE_AT
    tx1 = tx0 + TONGUE_W
    ym = ty0 + (TAB_Y[0] + TAB_Y[1]) / 2
    ax0, ax1 = tx0 - SLOT - ARM, tx1 + SLOT + ARM
    return [(tx0, ym, 90.0), (tx1, ym, 90.0), (ax0 + ARM / 2, 0.0, 0.0), (ax1 - ARM / 2, 0.0, 0.0)]


def _uuid(*parts: str) -> QStr:
    import uuid
    return QStr(str(uuid.uuid5(uuid.NAMESPACE_URL, "airq-panel/" + "/".join(parts))))


def _bite_body(key: str) -> list:
    """The footprint's items, shared by the library file and the board instances (so KiCad sees no
    library mismatch)."""
    font = ["effects", ["font", ["size", "1", "1"], ["thickness", "0.15"]]]
    offs = [(i - (BITE_N - 1) / 2) * BITE_PITCH for i in range(BITE_N)]
    span = (BITE_N - 1) * BITE_PITCH + BITE_HOLE
    return [
        ["descr", QStr(f"Mouse bite: {BITE_N} non-plated {BITE_HOLE} mm holes at {BITE_PITCH} mm pitch on a break line")],
        ["property", QStr("Reference"), QStr("MB"), ["at", "0", "-1", "0"], ["layer", QStr("F.SilkS")], ["hide", "yes"],
         ["uuid", _uuid(key, "ref")], font],
        ["property", QStr("Value"), QStr(BITE_NAME), ["at", "0", "1", "0"], ["layer", QStr("F.Fab")], ["hide", "yes"],
         ["uuid", _uuid(key, "value")], font],
        *[["property", QStr(name), QStr(""), ["at", "0", "0", "0"], ["layer", QStr("F.Fab")], ["hide", "yes"],
           ["uuid", _uuid(key, name)], ["effects", ["font", ["size", "1.27", "1.27"], ["thickness", "0.15"]]]]
          for name in ("Datasheet", "Description")],      # KiCad adds these on save; fixed UUIDs keep rebuilds identical
        ["attr", "board_only", "exclude_from_pos_files", "exclude_from_bom", "allow_missing_courtyard"],
        ["fp_rect", ["start", _num(-span / 2 - 0.1), "-0.35"], ["end", _num(span / 2 + 0.1), "0.35"],
         ["stroke", ["width", "0.05"], ["type", "solid"]], ["fill", "no"], ["layer", QStr("F.CrtYd")],
         ["uuid", _uuid(key, "crtyd")]],
        *[["pad", QStr(""), "np_thru_hole", "circle", ["at", _num(x), "0"], ["size", _num(BITE_HOLE), _num(BITE_HOLE)],
           ["drill", _num(BITE_HOLE)], ["layers", QStr("*.Cu"), QStr("*.Mask")], ["uuid", _uuid(key, "pad", str(i))]]
          for i, x in enumerate(offs)],
    ]


def bite_library_text() -> str:
    fp = ["footprint", QStr(BITE_NAME), ["version", "20260206"], ["generator", QStr("airq_panel")],
          ["layer", QStr("F.Cu")], *_bite_body("lib"), ["embedded_fonts", "no"]]
    return dumps(fp) + "\n"


def bite_instances() -> list:
    out = []
    ox, oy = ORIGIN
    for i, (x, y, rot) in enumerate(bite_rows(), 1):
        body = _bite_body(f"bite{i}")
        for item in body:
            if item[:2] == ["property", "Reference"]:
                item[2] = QStr(f"MB{i}")
        at = ["at", _num(ox + x), _num(oy + y)] + ([_num(rot)] if rot else [])
        if rot:       # KiCad stores the footprint's rotation in its pads' and fields' `at` too
            for item in body:
                a = child(item, "at") if item[0] in ("pad", "property") else None
                if a is not None:
                    a[:] = a[:3] + [_num(rot)]
        out.append(["footprint", QStr(f"{BITE_LIB}:{BITE_NAME}"), ["layer", QStr("F.Cu")],
                    ["uuid", _uuid("bite", str(i))], at, *body, ["embedded_fonts", "no"]])
    return out


def _panel_antenna_keepout(zone) -> None:
    """The main board's ANTENNA_KEEPOUT reaches 6 mm past its rear edge (over the module's antenna
    strip, which overhangs it there). On the panel that strip of air holds the right arm, its
    mouse bite and the tongue's right end, which leave before the board is used. So the panel's
    copy (only) is clipped to the main board (y >= 0: nothing changes on the board itself) and lets
    in bare holes (the mouse bites on the main board's rear edge, 0.25 mm into it); it still bans
    tracks, vias and pours."""
    oy = ORIGIN[1]
    pts = child(child(zone, "polygon"), "pts")
    for xy in pts[1:]:
        if xy[0] == "xy" and float(xy[2]) < oy:
            xy[2] = _num(oy)
    keep = child(zone, "keepout")
    for c in keep[1:]:
        if c[0] == "pads":
            c[1] = "allowed"


def panel_board() -> str:
    main = parse(MAIN.with_suffix(".kicad_pcb").read_text(encoding="utf-8"))
    tongue = parse(TONGUE.with_suffix(".kicad_pcb").read_text(encoding="utf-8"))
    refs = tongue_refs(tongue, main)
    moved = []
    for item in tongue:
        if not isinstance(item, list) or not item or item[0] not in (
                "footprint", "segment", "arc", "via", "zone", "gr_line", "gr_poly", "gr_rect",
                "gr_circle", "gr_arc", "gr_text"):
            continue
        if _is_edge(item):
            continue
        if item[0] == "zone":     # the fill is redone by DRC (--refill-zones)
            item[:] = [c for c in item if not (isinstance(c, list) and c and c[0] == "filled_polygon")]
        _translate(item, *TONGUE_AT)
        _rename(item, refs)
        moved.append(item)
    tongue_cuts = [it for it in tongue if _is_edge(it) and it[0] == "gr_poly"]   # the island's slot
    for it in tongue_cuts:
        _translate(it, *TONGUE_AT)
    out = [c for c in main if not _is_edge(c)]
    for z in out:
        if isinstance(z, list) and z and z[0] == "zone" and (child(z, "name") or [0, ""])[1] == "ANTENNA_KEEPOUT":
            _panel_antenna_keepout(z)
    outer, slots = outline()
    out += moved + bite_instances() + tongue_cuts + [_poly(outer, "a1b2c3d4-0000-4000-8000-00000000a001"),
                                  _poly(slots, "a1b2c3d4-0000-4000-8000-00000000a002")]
    return dumps(out) + "\n"


def panel_rules() -> str:
    main = MAIN.with_suffix(".kicad_dru").read_text(encoding="utf-8")
    tongue = TONGUE.with_suffix(".kicad_dru").read_text(encoding="utf-8")
    tongue = re.sub(r"^\(version 1\)\n", "", tongue)
    refs = tongue_refs(parse(TONGUE.with_suffix(".kicad_pcb").read_text(encoding="utf-8")),
                       parse(MAIN.with_suffix(".kicad_pcb").read_text(encoding="utf-8")))
    tongue = re.sub(r"memberOfFootprint\('(\w+)'\)", lambda m: f"memberOfFootprint('{refs.get(m.group(1), m.group(1))}')", tongue)
    return main.rstrip("\n") + "\n# --- the sense tongue (references renumbered, tools/hw/panel.py) ---\n" + tongue


def merged_bom(refs: dict) -> str:
    """The two boards' JLC BOMs as one: the tongue's designators renamed, lines with the same LCSC
    part merged (JLC charges one feeder per part)."""
    rows: dict[str, list] = {}
    order = []
    for path, ren in ((REPO / "hardware/fab/main/bom.csv", {}), (REPO / "hardware/fab/tongue/bom.csv", refs)):
        rd = csv.reader(io.StringIO(path.read_text(encoding="utf-8")))
        header = next(rd)
        for comment, des, fp, lcsc in rd:
            names = [ren.get(d.strip(), d.strip()) for d in des.split(",")]
            if lcsc in rows:
                rows[lcsc][1] += names
            else:
                rows[lcsc] = [comment, names, fp, lcsc]
                order.append(lcsc)
    buf = io.StringIO()
    w = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writerow(header)
    for k in order:
        comment, names, fp, lcsc = rows[k]
        w.writerow([comment, ",".join(names), fp, lcsc])
    return buf.getvalue()


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    BUILD.mkdir(exist_ok=True)
    pcb = OUT.with_suffix(".kicad_pcb")
    pcb.write_text(panel_board(), encoding="utf-8", newline="\n")
    shutil.copyfile(MAIN.with_suffix(".kicad_pro"), OUT.with_suffix(".kicad_pro"))
    lib = OUT.parent / f"{BITE_LIB}.pretty"
    lib.mkdir(exist_ok=True)
    (lib / f"{BITE_NAME}.kicad_mod").write_text(bite_library_text(), encoding="utf-8", newline="\n")
    table = (MAIN.parent / "fp-lib-table").read_text(encoding="utf-8")   # covers the tongue's libraries too
    entry = (f'\t(lib (name "{BITE_LIB}") (type "KiCad") (uri "${{KIPRJMOD}}/{BITE_LIB}.pretty") (options "") '
             '(descr "Panel-only footprints (tools/hw/panel.py)"))\n')
    (OUT.parent / "fp-lib-table").write_text(table.rstrip()[:-1].rstrip() + "\n" + entry + ")\n",
                                             encoding="utf-8", newline="\n")
    OUT.with_suffix(".kicad_dru").write_text(panel_rules(), encoding="utf-8", newline="\n")
    kicad_env.run_cli("pcb", "upgrade", "--force", pcb)
    report = BUILD / "panel-drc.json"
    kicad_env.run_cli("pcb", "drc", "--format", "json", "--severity-all", "--refill-zones",
                      "--save-board", "-o", report, pcb)
    import json
    from collections import Counter
    data = json.loads(report.read_text(encoding="utf-8"))
    drc = Counter((v.get("severity"), v.get("type")) for v in data.get("violations", []) + data.get("unconnected_items", []))
    # fab files
    refs = tongue_refs(parse(TONGUE.with_suffix(".kicad_pcb").read_text(encoding="utf-8")),
                       parse(MAIN.with_suffix(".kicad_pcb").read_text(encoding="utf-8")))
    gerbers = BUILD / "panel-gerbers"
    shutil.rmtree(gerbers, ignore_errors=True)
    gerbers.mkdir(parents=True)
    kicad_env.run_cli("pcb", "export", "gerbers", *GERBER_ARGS, "-o", gerbers, pcb)
    kicad_env.run_cli("pcb", "export", "drill", *DRILL_ARGS, "-o", gerbers, pcb)
    pos = BUILD / "panel-pos.csv"
    kicad_env.run_cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front",
                      "--use-drill-file-origin", "--exclude-dnp", "-o", pos, pcb)
    FAB.mkdir(parents=True, exist_ok=True)
    (FAB / f"{OUT.name}-gerbers.zip").write_bytes(gerber_zip(gerbers))
    (FAB / "cpl.csv").write_text(cpl_from_pos(pos.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    (FAB / "bom.csv").write_text(merged_bom(refs), encoding="utf-8", newline="\n")
    OUT.with_suffix(".kicad_prl").unlink(missing_ok=True)   # KiCad's per-user state (gitignored)
    print("DRC: " + (", ".join(f"{n} {s} {t}" for (s, t), n in sorted(drc.items())) or "clean"))
    print(f"fab: {FAB.relative_to(REPO).as_posix()}/: {OUT.name}-gerbers.zip, bom.csv, cpl.csv")
    return 1 if any(s == "error" for s, _ in drc) else 0


if __name__ == "__main__":
    sys.exit(main())
