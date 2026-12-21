# airQ v3 build guide

`airq-v3-user-guide.pdf` is the step-by-step build guide (BOM, PCB ordering, printing, assembly of the
airQ and of the mini's two cases, A and B, firmware, first power-on). Every build in it is fastener-free; the screwed
builds and the old mini's form are dropped (`docs/superpowers/specs/2026-12-20-enclosure-lessons.md`). It is printed from `airq-v3-user-guide.html`; the pictures are in `img/`.
The source READMEs (`docs/shopping-list.md`, `hardware/`, `enclosure/`, `firmware/`) stay authoritative:
when they change, update the HTML and reprint.

## Rebuilding

1. Pictures of the enclosure (`tools/`, run from a scratch folder holding the three scripts):
   - `uv run --with pyyaml python enclosure/src/assembly_view.py` writes `enclosure/.build/<model>-assembly.sc`.
   - Export every body of each assembly to `mesh/<airq|mini>/NNN.stl` with a `file.export` script run by
     `solidcraft-cli run <script> --in <assembly.sc>`, plus `mesh/<model>/map.json` (`[{i, name, bbox}]`, from
     `solidcraft-cli eval --json-out`).
   - `uv run --with pyvista --with numpy python steps.py` (assembly steps) and `printparts.py` (print orientations)
     write `img/*.png`; crop and save them as JPEG into `docs/user-guide/img/`.
2. Board pictures: `kicad-cli pcb render` on `hardware/kicad/{panel,main,tongue}`.
3. PDF: print the HTML with headless Edge or Chrome:
   `msedge --headless=new --no-pdf-header-footer --print-to-pdf=airq-v3-user-guide.pdf airq-v3-user-guide.html`
