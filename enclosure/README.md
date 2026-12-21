# airQ v3 enclosures

Parametric SolidCraft designs for the airQ and airQ mini enclosures (Plan 3,
`docs/superpowers/plans/2026-11-25-airq-v3-3-enclosure.md`), and the reference parts they are
checked against. The source is Python: generators under `src/` emit SolidCraft command scripts,
and `build.py` runs them to write the `.sc` designs. Open a `.sc` file in SolidCraft to look at it. Two save
formats are committed: `airq.sc`, `airq-mini.sc`, `coupons.sc` and most references are `solidcraft/69`, saved by
0.50.0; `airq-snap.sc`, `airq-mini-snap.sc`, `reference/airq-tongue.sc`, `airq-mini-a.sc` and `airq-mini-b.sc` are
`solidcraft/74`, saved by 0.51 (see "Toolchain" below). Every size is a named parameter in its Parameters table, and each
parameter's comment gives its source.

**Start here** (the owner's path to a printed enclosure):

1. Print the coupons ("Printing the coupons") and report the results ("Coupon results").
2. Enter them in `src/clearances.py`.
3. Run the tests (`uv run --with pytest --with pyyaml pytest tests/enclosure`, then with SolidCraft
   present after `enclosure/build.py all`). "Coupon results" says what to do when a rule fails, and
   when to order the FFC.
4. Print and assemble from the guides: "Print and assembly guide (airQ)" and "(airQ mini)".
5. Settle the items in "To confirm" on the first print.

The mini's review and fix-round narratives are under its "Design notes". The airQ's reasoning stays inline in
"airQ enclosure", each point tagged with its ruling or review round.

Contents:

- [Files](#files)
- [Building](#building)
- [Reference parts](#reference-parts)
- [Frames](#frames)
- [Using the references in an enclosure design](#using-the-references-in-an-enclosure-design)
- [Printing the coupons](#printing-the-coupons)
- [Coupon results](#coupon-results)
- [Layout studies](#layout-studies)
- [airQ enclosure](#airq-enclosure)
- [airQ mini enclosure](#airq-mini-enclosure)
- [Print and assembly guide (airQ)](#print-and-assembly-guide-airq)
- [Print and assembly guide (airQ mini)](#print-and-assembly-guide-airq-mini)
- [Shape study (airq-mini-a, airq-mini-b)](#shape-study-airq-mini-a-airq-mini-b)
- [Sources](#sources)
- [To confirm](#to-confirm)

The print and assembly guides (Task 5) are under "Print and assembly guide (airQ)" and "Print and
assembly guide (airQ mini)". The airQ mini (69.5 × 50 × 42, the owner's decision of 2026-11-27) is described under
"airQ mini enclosure". The print-test coupons (Task 2) are below.

## Files

| Path | What |
|---|---|
| `build.py` | Builds designs: `uv run --with pyyaml python enclosure/build.py <design>... \| all` |
| `src/sclib.py` | Shared generator helpers: parameters, named features, dof-0 sketches, configurations |
| `src/encbuild.py` | The design registry (`DESIGNS`) and the build: script, `solidcraft-cli run`, save, checks |
| `src/ref_*.py` | One generator per reference part (`ref_pcb.py` wraps the board STEP files) |
| `src/coupons.py` | The print-test coupons' generator |
| `src/enclosure_common.py` | Shared construction for both enclosures (shell, base plate, zone wall, cradle, gaskets, standoffs, tongue mount) |
| `src/airq.py` | The airQ enclosure's generator: `airq.sc` |
| `src/airq_check.py` | The airQ check design: every reference placed, cable keep-outs, air-path probes, the shell's sweep; interference, sections, gasket contact, distances |
| `src/board_sources.py` | Board positions read from their sources (R27): `interface.yaml` values and comment sizes, and `layout.yaml` placements with footprint courtyards (U2, U4) |
| `src/assembly_view.py` | Clean assembly views for looking at, not checking: the printed parts plus the electronics references, none of the check design's keep-out, air and sweep bodies. Writes `.build/airq-assembly.sc`, `.build/airq-assembly-open.sc` (shell lifted 45 mm) and the same for `airq-mini` (40 mm), each over the 5 MB limit and so uncommitted: `uv run --with pyyaml python enclosure/src/assembly_view.py [airq\|airq-mini]` |
| `airq.sc` | The airQ enclosure design (committed) |
| `src/airq_mini.py` | The airQ mini's generator: `airq-mini.sc` (the airQ's construction, the sensor zone mirrored) |
| `src/airq_mini_face.py` | The airQ mini's face (Task 4b): the split light band (slots, two guides, ribs, `guide_stop`) and the labels |
| `src/airq_mini_check.py` | The airQ mini's check design, on `airq_check`'s helpers: references, keep-outs, probes, sweeps, passage slabs; the band's light checks (delivery trace, no path between the guides, R13, opaque paths) |
| `airq-mini.sc` | The airQ mini enclosure design (committed) |
| `src/layout_study.py` | The layout studies' section arithmetic for both models (pure Python; `tests/enclosure/test_layout_study.py`) |
| `coupons.sc` | The coupons design, built from `src/coupons.py` (committed) |
| `export/` | Printable exports, written by `build.py` (committed): `coupons.3mf` / `.step`, `airq-<part>.3mf` / `.step` for each printed airQ part and `airq-mini-<part>.3mf` / `.step` for each printed airQ mini part, in its print orientation |
| `reference/*.sc` | The reference designs, built from the generators (committed) |
| `.build/` | Generated scripts, run results and anything not committed (gitignored) |

## Building

```
uv run --with pyyaml python enclosure/build.py all          # every design
uv run --with pyyaml python enclosure/build.py sen66 epd-2.9
uv run --with pyyaml python enclosure/build.py --list
uv run --with pytest --with pyyaml pytest tests/enclosure   # the checks
```

`build.py` needs `solidcraft-cli`. It looks on `PATH`, then in `C:\Program Files\SolidCraft\`. Set
`SOLIDCRAFT_CLI` to use another copy. For each design it does the following:

1. Calls the generator. This is pure Python: the generator reads `hardware/interface.yaml` for
   anything recorded there and returns the command list. That is the same list an MCP `batch`
   call takes.
2. Writes the list to `.build/<design>.json` and runs it with `solidcraft-cli run`.
3. Saves the design to `.build/reference/` without SolidCraft's model cache. The cache records
   timings, so leaving it in would make every save differ.
4. Fails if any sketch is above dof 0.
5. Copies the file to its place (`reference/...` or `enclosure/`) if it is at most 5 MB and its
   contents changed (ruling R8). A larger design stays in `.build/`, and `build.py` says so.
6. Writes the design's exports, if its module has an `EXPORTS` list, into `.build/export/` through
   `solidcraft-cli run --out` (meshes at `EXPORT_QUALITY`, a chord of 2e-4 of each body's size).
   A `.3mf` is reopened with `solidcraft-cli eval`, and the build fails unless it holds one part
   per body of the design. Each export is copied to `export/` when its bytes changed. The same
   input gives the same bytes. Task 5 reuses this for every printed part: list its files in
   `EXPORTS` (for example `["export/airq-shell.3mf", "export/airq-shell.step"]`).

A design with a `PRINT_PARTS` table (the airQ and the airQ mini) exports one file pair per printed part instead
(`encbuild.print_exports`): after the design is saved, each part is turned into its print orientation
and set on the bed, and written alone, so the saved design is not touched. The build fails unless each
3MF reopens with exactly one part. `tests/enclosure/test_airq_exports.py` (and `test_airq_mini_exports.py`) also
check every file's box against the design's body turned into its print orientation, the bed contact and the
hanging faces on the committed meshes, and (SolidCraft present) that a fresh build writes every committed file
byte for byte. The file prefix comes from the module
(`airq-` or `airq-mini-`).

**Build-time parameters** (final review M2). `W`, `D`, `H`, `tilt_deg` and `lip` are in each design's
Parameters table but are not favourites. Changing them there does not give a valid design. Some geometry
is fixed when the generator writes the script:

- the panel pocket's sketch plane, from `sin_t`;
- the profiles' knees;
- the slot loops' counts (`airq.py` `openings`).

Change them in the generator (`layout_study` models, `MODEL` in `airq.py` / `airq_mini.py`) and rebuild.
The `clr_*`, `wall` and the other favourites rebuild in place (`test_rebuilds_over_wall_and_clearances`).

**Toolchain.** Most committed designs were built with SolidCraft 0.50.0 (save format `solidcraft/69`).
`airq-snap.sc`, `airq-mini-snap.sc` and `reference/airq-tongue.sc` were saved by SolidCraft 0.51 (format
`solidcraft/74`), and the shape-study designs `airq-mini-a.sc` and `airq-mini-b.sc` by 0.51.2 (also
`solidcraft/74`). The tests that compare a fresh build with the committed files assume the SolidCraft that saved
each file: a different SolidCraft can write different bytes for the same design (R38).

An unchanged design leaves the committed file untouched. When comparing builds, the random
identities SolidCraft gives configuration rows are ignored.

The tests in `tests/enclosure/` come in two groups:

- **Fast tests** (always run, CI included):
  - names, parameters and every size being a parameter expression;
  - the values read from `interface.yaml`;
  - the committed `.sc` files matching the generators. `document.json` is read straight from
    the zip container: parameters, and feature names and ids;
  - the boards' embedded STEP copies matching `hardware/step/`;
  - the 5 MB limit.
- **SolidCraft tests** (skipped where `solidcraft-cli` is missing, as in CI):
  - each bounding box against its datasheet, within 0.1 mm;
  - the EPD tail fold;
  - insertion as components;
  - committed designs being identical to a fresh build.

To see `.sc` changes as text in `git diff`, run
`git config diff.solidcraft.textconv "solidcraft-cli textconv"`. `.gitattributes` already routes
`*.sc` through that driver.

**Writing a generator.** Follow `ref_sen66.py`, and check the result with the `solidcraft-modeling`
and `solidcraft-checking` skills. The rules are these:

- **Parameters.** Every size is `Script.param(name, value, comment)`, where the comment gives the
  source. Feature fields and sketch points are expressions over the parameters. Edge picks
  (plain numbers) are the only exception.
- **Names.** Every feature, sketch and body is named.
- **Sketches.** Closed polylines and circles, with points given as expressions, solve at dof 0
  without dimensions.
- **Feature ids.** `Script` counts feature ids as SolidCraft assigns them, and
  `Script.configuration` uses them in its rules.
- **Registry.** Add the module to `encbuild.DESIGNS`.

## Reference parts

The sizes below are bounding boxes measured on the built designs. Each one matches its source
within 0.1 mm (`tests/enclosure/test_enclosure_designs.py`).

| Component | File | Bodies | Size (mm) | Source |
|---|---|---|---|---|
| `ref_sen66` | `reference/sen66.sc` | `sen66_body`, `sen66_inlet` (both inlets, one body of two pieces), `sen66_outlet` | 55.2 × 25.6 × 21.3 | Sensirion SEN6x datasheet v1.0, Fig. 8; inlet/outlet roles from the mechanical guide v0.9, Fig. 1 |
| `ref_epd` | `reference/epd-2.9.sc` | `epd_panel`, `epd_active_area`, `epd_tail_block`; tail flat: `epd_tail`, `epd_tail_stiffener`, `epd_tail_contacts`; tail folded: `epd_tail_folded`, `epd_tail_folded_stiffener`, `epd_tail_folded_contacts` | panel 79.0 × 36.7 × 1.2; with the flat tail 93.4 × 36.7 × 1.2; folded −4.6 … 79.0 × 36.7, z −1.55 … 1.2 | GoodDisplay GDEY029T94 spec Rev 1.0 §4 via `interface.yaml` `panel_tail`; Waveshare 2.9" V2 spec Rev 2.1 §1.3–1.4 |
| `ref_sfa40` | `reference/sfa40-breakout.sc` | `sfa40_board`, `sfa40_sensor`, `sfa40_opening`, `sfa40_qwiic_j1`, `sfa40_qwiic_j2` | 25.4 × 25.4 × 4.5 | SparkFun SEN-31669 layout and drawing; Sensirion SFA40 datasheet v1.1, Fig. 6 |
| `ref_fpc_adapter` | `reference/fpc-adapter.sc` | `fpc_adapter_pcb`, `fpc_adapter_zif_tail`, `fpc_adapter_zif_ffc` | 20 × 12 × 3.0 | Placeholder (R6): every size to confirm |
| `ref_main` | `reference/airq-main.sc` (3.6 MB) | 308 bodies from the STEP, board `airq-main_PCB` | board 60 × 30 × 1.51; all parts x 0 … 60, y −30.33 … 5.99, z 0 … 5.85 | `hardware/step/airq-main.step`, unchanged |
| `ref_tongue` | `reference/airq-tongue.sc` (0.5 MB) | 19 bodies, board `airq-tongue_PCB` | board 22 × 13 × 1.51; all parts 22 × 13 × 4.6 | `hardware/step/airq-tongue.step`, unchanged |

**SEN66 ports.** These are the areas of the port faces, as drawn (datasheet Fig. 8):

| Port | Area |
|---|---|
| Square inlet | 7.0 × 7.0 = 49.0 mm² |
| Round inlet | ⌀6.0, 28.3 mm² |
| Both inlets | 77.3 mm² |
| Outlet | ⌀20.5 circle, fan hub and spokes included: 330.1 mm² |

Sensirion's mechanical guide v0.92/v1.01 asks for at least 56 mm² (inlets) and 148 mm² (outlet)
of opening for each channel. These figures come from search snippets of that document, which
could not be opened (to confirm). The 56 and 148 are probably the net slit areas. The grille rule
("open area ≥ 2× the port it serves") is met with margin if it is applied to the drawn areas
above.

**EPD tail.** The `tail_folded` parameter switches the tail between its two states:

- **0, flat**, as the drawing shows it. This is the airQ mini.
- **1, folded** 180° behind the panel. This is the airQ (`interface.yaml` `fpc.airq_fit`).
  - Only the 8.2 mm next to the glass bends: a flat run of `fold_out`, then a half turn of inner
    radius `fold_r`, then back under the panel.
  - The stiffened 6.2 mm end lies flat under the panel. Its stiffener faces the panel, and its
    contacts face away from it (−z), ready for the adapter's ZIF.
  - The bent part is modelled at the root's full 15.31 mm width, as an envelope of the root and
    the flare.

The configuration rows `flat` and `folded` set `tail_folded`, and configuration rules make the
parameter switch the features on its own. Pick a state with `parameters.change`, or with
`component.insert_design {configuration: "folded"}`.

## Frames

Enclosure designs (ruling R3, used from Task 3 on):

- x = 0 at the width centre, +x to the user's right;
- y = 0 at the shell's front bottom edge, +y toward the rear (SolidCraft's front view looks
  along +y);
- z = 0 at the shell's bottom plane, without the feet.

Each reference part keeps its own natural frame, below, and the enclosure designs place it.

- **`ref_sen66`** uses the datasheet's own datums, so every number is the drawing's.
  - x runs along the 55.2 length, from the inlet end (x = 0) to the outlet end.
  - y runs across the 25.6 width, from the long edge nearer the square inlet (y = 0).
  - z runs through the 21.3 height, from the port face (z = 0) to the connector face.
  - All three ports open in the z = 0 face and face −z: square inlet x 3.2–10.2, y 2.8–9.8;
    round inlet ⌀6 at (6.7, 18.2); outlet ⌀20.5 at (42.4, 12.8). The ports must never face up or
    down in an enclosure, so the part is placed with z horizontal.
  - The 2 mm plinth (inset 1.2) is on the connector face, z 19.3–21.3.
  - The cable connector is on the connector face. The datasheet (Fig. 9) does not dimension it:
    scaled, it sits at x ≈ 17–29 (to confirm).
- **`ref_epd`** is the drawing's front view with z out of the page.
  - x runs along the 79.0 length, x = 0 at the short end the tail leaves, +x away from it.
  - y runs across the 36.7 width, y = 0 at the pin-24 long edge, +y toward the pin-1 edge.
  - z = 0 at the panel's back, +z toward the viewer.
  - The tail leaves toward −x at z 0.6–0.7 (flat).
  - Active area: x 9.10–76.00, y 3.82–32.88. View area: 67.50 × 29.66, 2.70 from the far end and
    3.52 from each long edge (parameters `va_*`, for the window).
- **`ref_sfa40`** uses the PCB references' STEP frame.
  - Origin at the board's top-left corner as SparkFun's layout draws it. x = KiCad X − 123.266,
    y = −(KiCad Y − 85.406), z = 0 at the board's bottom face.
  - The board spans x 0…25.4 and y −25.4…0. Parts sit on z = 1.6.
  - Qwiic J2 is on the −x edge and J1 on the +x edge. The unfitted 4-pin header row is at the −y
    edge.
  - The sensor opening faces +z at z 3.99: x 9.75–13.55, y −16.3…−9.1.
- **`ref_fpc_adapter`**:
  - origin at the centre of the board's bottom face;
  - x across the board, y along the signal path. The panel tail enters ZIF `tail` from −y, and
    the FFC enters ZIF `ffc` from +y;
  - z up, connectors on top.
- **`ref_main`, `ref_tongue`** are the STEP files' own frames, as `interface.yaml`
  `mechanical.<board>.step` records:
  - STEP x = X, y = −Y, z = Z + 1.6 in the layout frame (origin at the board's top-left corner;
    +Y toward the main board's front edge or the tongue's Qwiic edge);
  - board bottom at z = 0, top face at z = 1.6, the dielectric body z 0 … 1.51;
  - main board x 0…60, y −30…0, with the antenna strip to y +5.99. Tongue x 0…22, y −13…0.

## Using the references in an enclosure design

Insert each reference with `component.insert_design {path, configuration?, translate | matrix}`.
The component is named after the design (`ref_sen66`, …).

- **Link paths.** The link is stored relative to the host file.
- **Panel tail.** For the panel, pass `configuration: "folded"` (airQ) or `"flat"` (mini).
- **Inlet bodies.** An inserted copy splits a body of two pieces in two. The round inlet appears
  as `sen66_inlet (2)`.
- **File size (R8).** The host design embeds the inserted bodies. Inserting `ref_main` adds about
  5.5 MB (its bodies, as a 24.7 MB STEP blob), which puts an enclosure design over the 5 MB
  limit. Insert it only for the check run, into a design under `.build/`. The other references
  add a few kB each.
- **Rebuild after re-export.** The board designs embed the STEP files as git stores them (LF line
  endings). Re-run `build.py airq-main airq-tongue` after re-exporting `hardware/step/`; a test
  fails until you do.

## Printing the coupons

Print these before any enclosure. Their results set the clearance defaults the enclosures use
(`clr_align`, `clr_remove`, `clr_snap`, `slot_w`, `flex_*`), so the coupons are built to test the
fits the enclosures need (ruling R20). `export/coupons.3mf` holds every coupon as its own part (9
parts); `export/coupons.step` holds the same bodies. They are laid out flat on one 124 x 116.5 mm
sheet, spaced 6 mm apart, so print them together or drag them apart in the slicer. Solid, they come
to about 19.5 cm3 (about 25 g of PETG), less with infill.

The defaults live in one place, `src/clearances.py` (`CLR_ALIGN`, `CLR_REMOVE`, `CLR_SNAP`,
`SLOT_W`, `WALL`, `FLEX_T`, `FLEX_LEN`, `FLEX_GAP`, and `add_params(script)`, which adds them as
commented parameters). The coupons import it, and so should the enclosure generators (Tasks 3-5),
so the results change the numbers once.

**Material and settings.**

- Print in the material the enclosures will use: ASA if the printer is enclosed, PETG otherwise,
  on textured PEI, with the nozzle, layer height, walls and XY-compensation settings you will use
  for the enclosures. Change nothing between the coupons and the enclosures, or the results do not
  carry over. A 0.4 mm nozzle and 0.2 mm layers are assumed.
- No supports, no brim, no raft. Every coupon prints without supports in the orientation below.
- Colour: the enclosure's own matte warm-white material for everything except the three clear bars.
  The light-guide test must use the real wall material and colour: the walls of the enclosures are
  that material, so a black coupon would say nothing about them.

| Part (3MF object) | Size (mm) | Orientation | Material |
|---|---|---|---|
| `coupon_clr_pegs` | 76 x 28 x 8 | as laid out: plate on the bed, pegs and tabs up | shell material |
| `coupon_clr_holes` | 76 x 28 x 3 | as laid out: plate on the bed, labels up | shell material |
| `coupon_grille` | 42 x 44 x 1.8 | **face down** on the textured PEI: the plate lies flat on the bed and the labels, on the top face, read normally from above (no mirroring) | shell material |
| `coupon_insert` | 30 x 17 x 7 | as laid out: plate on the bed, bosses up, holes opening upward (see "Insert orientation") | shell material |
| `coupon_flexure` | 44 x 13.3 x 4.9 | as laid out: standing on the bed, beams vertical. Print the beams with perimeters only (no infill reaches a 1 mm wall) | shell material |
| `coupon_lg_body` | 19.1 x 16.5 x 3.2 | as laid out: slots and pocket open upward | **the shell's warm-white material** |
| `coupon_lg_bar_lit`, `coupon_lg_bar_dark`, `coupon_lg_bar_dark_2` | 16 x 3 x 2 each | as laid out: lying on the 3 mm face | **clear or natural PETG** |

For a two-material or AMS print, assign the three bars to the clear filament and everything else to
the shell filament. On a single-material printer, print the bars on their own (a second job in
clear PETG) and the rest in the shell material. The bars lie beside the body as they print: after
printing, drop the lit bar in the middle slot and one dark bar in each outer slot.

**Reading the labels.** The labels are debossed 0.4 mm deep in a 5 mm capital height, which keeps
the strokes at the nozzle's width, and carry no units. They are a convenience: the order below is
the key, so the coupons stay usable if a label fills in.

| Coupon | Label | Order |
|---|---|---|
| Clearance plates | clearance per side in hundredths of a mm: 10 = 0.10 mm | left to right: 0.10, 0.15, 0.20, 0.25, 0.30. Back row (far from the labels): rectangular tabs and slots. Row nearest the labels: round pegs and holes. A hole or slot is the peg or tab plus twice the clearance |
| Grille | slot width in tenths of a mm: 10 = 1.0 mm; **L** = louvre | left to right: 1.0, 1.2, 1.5 mm. Front row (labels under the slots): straight slots. Back row (labels above): 45-degree louvres. Three slots per width |
| Insert bosses | hole diameter in tenths of a mm: 31 = 3.1 mm | left to right: 3.1, 3.2, 3.3 mm |
| Flexure | A, B | A (left) has the SW1 stand-in; B (right) is free |
| Light guide | none | slots, front to back: dark bar behind the 2.0 mm divider, lit bar, dark bar behind the 1.2 mm divider. Bars 1, 2, 3 in the 3MF are `coupon_lg_bar_lit`, `coupon_lg_bar_dark` (1.2 mm side), `coupon_lg_bar_dark_2` (2.0 mm side) |

"Front" is the edge at y = 0 (the bottom of the picture in a top view).

**What each coupon tests, and what to report.**

| Coupon | What to do | Report |
|---|---|---|
| Clearance (pegs and holes, tabs and slots) | Push peg *n* into hole *n* and tab *n* into slot *n*, for each of 0.10, 0.15, 0.20, 0.25, 0.30. Round fits and rectangular fits are separate tests | For each fit type and each clearance: does not enter / enters only with force or a tool / enters by hand and holds without play / slides in and out freely / rattles. Then the rule below |
| Grille (3 slots at 1.0, 1.2, 1.5 mm; the back row are 45-degree louvres labelled L) | Look through the slots against a light, and probe each with a 1 mm feeler or a drill bit | Which widths print clean and open (no strings, no bridging, no closed slot), for straight and for louvre slots, and whether the louvres' overhang flank droops. Picks `slot_w` |
| Insert boss (M2 heat-set insert holes 3.1, 3.2, 3.3 mm, 4.0 deep; **sizes to confirm** with your inserts) | Heat in an M2 insert in each boss from its top with the iron you will use. Then turn an M2 screw in and out and try to pull the insert out | Which hole holds: insert seats flush, does not spin under a screwdriver, does not pull out by hand, and the boss neither cracks nor bulges. Note the insert length and brand |
| Button flexure (A with a stand-in for SW1, B without) | Press the pad's outer face (the face away from the board stub) with a fingertip, toward the stub. A: the pad closes up on the stand-in's actuator stub after 0.10 mm. B: the pad moves freely until the lug on its stop side meets the stop block, after 0.30 mm | Whether the pad returns fully after 50 presses and stays uncracked, whether it bottoms on the hard stop (B) and cannot press the stub any further (A), the feel and rough force, and the rest gap you can see at A. The stand-in is rigid, so the switch's own click cannot be felt: if you have a spare SKRTLAE010, hold it against the stub's position to judge the click (optional). Picks `flex_t`, `flex_gap` and the `flex_*` family |
| Light guide (3 x 2 mm clear bar, SK6812SIDE pocket, opaque dividers of 1.2 mm on one side of the pocket and 2.0 mm on the other) | Drop the bars in, put an SK6812SIDE (or a phone torch held against the pocket) at the pocket end, and look at all three bars in a dim room | Whether the lit bar glows evenly, and whether each dark bar stays dark (light leaking past its divider, through the floor or through the top). If the 1.2 mm side leaks, say whether the 2.0 mm side stops it, and **the wall thickness that does**: Tasks 3-4 then use that thickness, or a dark liner, for the light-guide walls. Do not reprint in black: the enclosure walls are the warm-white material |

**Which orientation each result applies to.** Every fit plate, the grille and the insert plate print
flat, with their holes and slots along z (vertical). Round holes with their axis along z are the
most accurate holes a printer makes. The results for the round hole therefore apply to features
printed that way (base-plate bosses and pins). The shell prints face down on its tilted front, so
its holes and bosses are inclined to the bed, and holes along an inclined axis print slightly
smaller and rougher. The coupons do not test that: treat the `clr_*` and insert results as the
best case, check the first shell print (Task 5 Step 2), and widen the shell's holes if it needs it.

**Insert orientation.** The enclosures enter the heat-set inserts from underneath, into bosses
that stand on the shell's inner face. The coupon bosses stand on a plate with the hole opening
upward, which is the printing orientation of a base-plate boss. It says which hole diameter holds
the insert in a vertical hole. It does not say what an inclined shell boss needs: the result
applies to vertical bosses only, and the shell's bosses are confirmed by the first shell print.

## Coupon results

**Pending owner print.** Nothing below has been measured. The plan's defaults stay in force until
the owner prints the coupons and reports: `clr_align` 0.15, `clr_remove` 0.20, `clr_snap` 0.25,
`slot_w` 1.2, `flex_*` as in `src/clearances.py`.

**When the results arrive (Task 2 Step 3), in this order** (R57):

1. Fill the table below and enter the values in `src/clearances.py` (`clr_snap` = `clr_remove` + 0.05).
2. Run the fast tests: `uv run --with pytest --with pyyaml pytest tests/enclosure`. They check every
   rule from the parameters at the new values. `test_clearance_window.py` has already run them over
   the whole window below, so a value inside a rule's supported window passes. A value outside it
   fails that rule's test; the table below names the parameter to change.
3. Rebuild (`uv run --with pyyaml python enclosure/build.py all`) and run the suite again with
   SolidCraft present, which runs the interference, probe and export checks.
4. **Order the FFC only once `test_ffc_route_length_and_service_lift` passes.** Its 73 mm fits the
   fold jog for `clr_remove` 0.16–0.30. Outside that, the test prints the jog's window of
   nominal lengths (`airq_face.ffc_len_window`). Set `ffc_len` (`airq.py`) inside it, rebuild, and
   order that length.
5. Commit with `feat(enclosure): print-test coupons and results`.

**Supported window per rule** (R57). Every rule test of both enclosures holds over `clr_align`
0.10–0.20 × `clr_remove` 0.15–0.30, except the rows below. These are the arithmetic and analytic
checks, from the parameters (`tests/enclosure/clearance_window.py` lists them). The rows below
cannot be freed from the clearances by a local change. Several sizes used to follow a `clr_*` by
accident and are now fixed parameters, so their rules hold everywhere:

- `crease_gap`: the crease's parting line;
- `gd_pad`: the guide's adhesive pad;
- `face_bar`: the bar between the LED slot and the panel pocket;
- `rib_proud` and `rib_w`: the airQ's drawer grommet ribs;
- `pad_gap_max`: the SEN66 pad;
- `tm_engage`: the mini's tongue pin;
- `stop_gap`: the mini's `guide_stop` to the board;
- `stop_web_lo`: the stop's lower web;
- `cab_gap`: the mini's drawer cables.

The mini's "visible gap stays dark" was a sampling hole in the check, a line lying exactly on a
boundary between two wall pieces, and is fixed.
The airQ's intake rows went from 5 to 4 slots in the left span (`in_n_l`), which keeps R18 to
`clr_remove` 0.30.

| Rule (test) | Holds for | At 0.30 or 0.15 | Outside the window, change |
|---|---|---|---|
| airQ: the 73 mm FFC fits the jog at every corner of ±1 mm and the insertion's ±0.5 (`test_ffc_route_length_and_service_lift`) | `clr_remove` 0.16–0.30 | the jog's window of nominal lengths: 72.81–73.14 at the defaults, 73.02–73.12 at 0.15, 72.38–73.17 at 0.30. Some length always fits (`test_ffc_jog_takes_one_custom_length`) | `ffc_len`: order a length inside `airq_face.ffc_len_window` |
| airQ: guide delivery ≥ 3 % per LED, with the adhesive pad (`test_guide_delivers_light_to_the_exit`) | `clr_align` ≤ 0.15: the whole window; at 0.20: `clr_remove` ≤ 0.28 | D2 2.98 % at 0.20 / 0.30 | `led_h_slot` + 0.1 gives the tongue back what `gd_tg` takes; re-run the light tests |
| airQ: R13, no line from the guide or the LEDs to U4 (`test_ms5611_sees_no_led_or_guide_face`) | `clr_remove` ≤ 0.20 | 1 of 21,588 samples on the D2 foot's tail-side face reaches U4 at 0.21–0.30. It passes behind `gap_stop` through the guide's entry gap `gd_clr` (= `clr_remove`) | set `gd_clr` to 0.2 if the guide slides past the LEDs at 0.2 on the first print; else extend `gap_stop` back toward the board's edge (it is soft foam) |
| airQ: `led_mask` leaks about 2 % (stated, not a rule; `test_led_mask_leaks_about_2_percent`) | `clr_remove` ≤ 0.25 | 3.8 % at 0.30 | restate the figure, or `mask_mz` |
| mini: the deepest SEN66's plug and bend `clr_remove` under the slant (`test_sen66_plug_clears_the_slant`) | `clr_align` ≤ 0.15: the whole window; at 0.20: `clr_remove` ≤ 0.28 | 0.24 against 0.30 at 0.20 / 0.30 | a plug pocket in the slant's underside, as the airQ's `plug_room` |
| mini: intake throat ≥ 77.3 at its tolerance corner (R25; `test_intake_throat_keeps_r25`) | `clr_remove` ≤ 0.29 (≤ 0.28 at `clr_align` 0.20) | 76.5 at 0.15 / 0.30 (nominal 88.9) | `throat_chamfer` (0.9) |
| mini: the firm foam's bound, top seal ≥ 20 % compressed (`test_zone_wall_held_down_with_firm_foam`) | `clr_remove` ≥ 0.18 | 19.99 % at 0.10 / 0.15 | none needed: the soft foam specified keeps ≥ 30 % everywhere (`test_zone_wall_is_held_down`) |

**Rule for the three clearances.** Taken from the owner's answers, per fit type (round, rectangular),
using the larger of the two types:

- `clr_align` = the tightest clearance that assembles by hand and holds without play (a located part).
- `clr_remove` = the tightest clearance that slides in and out freely without scraping (a part that lifts off).
- `clr_snap` = `clr_remove` + 0.05 mm, until snap geometry is tested.

No snap or latch geometry is on the coupons, so `clr_snap` rests on a plain fit plus that margin. It
is not measured: test it with the first enclosure print.

| Test | Result | Decision | Default until then |
|---|---|---|---|
| Round peg and hole, 0.10 / 0.15 / 0.20 / 0.25 / 0.30 | pending owner print | tightest by hand: ?; tightest free: ? | `clr_align` 0.15, `clr_remove` 0.20, `clr_snap` 0.25 |
| Rectangular tab and slot, 0.10 / 0.15 / 0.20 / 0.25 / 0.30 | pending owner print | tightest by hand: ?; tightest free: ? | as above |
| Grille slots 1.0 / 1.2 / 1.5, straight | pending owner print | clean widths: ? | `slot_w` 1.2 |
| Grille 45-degree louvres 1.0 / 1.2 / 1.5 | pending owner print | clean widths: ?; flank droop: ? | `slot_w` 1.2 |
| M2 heat-set insert hole 3.1 / 3.2 / 3.3, 4.0 deep (vertical bosses only) | pending owner print | holding hole: ? (insert: ?) | to confirm with the owner's inserts (R20) |
| Button flexure A (SW1 stand-in) | pending owner print | returns / cracks: ?; rest gap: ? | `flex_t` 1.0, `flex_gap` 0.10 |
| Button flexure B (hard stop) | pending owner print | bottoms at 0.30: ?; feel and force: ? | `flex_stop` 0.30 (gap + 0.20 travel) |
| Light guide, 1.2 mm divider (shell material and colour) | pending owner print | leak: ? | `divider` 1.2 |
| Light guide, 2.0 mm divider (shell material and colour) | pending owner print | leak: ?; thickness that stops it: ? | `divider_thick` 2.0 |

## Layout studies

These are the layout studies (ruling R14) that every feature of the two enclosures is placed from.
- **Source.** The numbers come from `src/layout_study.py`, which is pure Python.
  `uv run --with pyyaml python enclosure/src/layout_study.py` prints them, and
  `tests/enclosure/test_layout_study.py` pins the conclusions.
- **Models.** Each model is a `Model` preset, `AIRQ` or `MINI`. A variant is written
  `dataclasses.replace(MINI, lip=15.5)`.

**Status (2026-11-27).** Ruling R22 (controller, 2026-11-26) chose the lower-lip layout for both
models: the airQ at 95 × 55 × 51 with a 15 mm lip, which is built and stays the owner's to reverse.
The owner decided the mini on 2026-11-27: 69.5 × 50 × 42, built with an 18.0 mm lip ("airQ mini
enclosure").
The 2026-11-26 status, kept for the record: the owner had to decide both envelopes, and R22 gave the
mini a 15.5 mm lip. The other options below stay documented for
the owner. The airQ is built on R22's layout ("airQ enclosure" below).
- **airQ.** The main board, the SEN66 and the panel do not fit 95 × 55 × 48 mm (±1) when the
  whole front is sloped. The only poses within a few millimetres break the air and heat rules.
  The options are below.
- **airQ mini.** Superseded by "airQ mini (Task 4)" below: with the airQ's construction as built
  (SEN66 ports to the rear, the outlet plenum, the board's plugs) the mini is **blocked** at 66 × 50
  × 42; the smallest rule-keeping envelope found is 69.5 × 50 × 42. The addendum's first finding
  was that it fits only with R15's vertical lower lip (15.5 mm) and a horizontal board, with two
  figures short:
  - the antenna is about 5 mm from the SEN66 (R12 asks for 15);
  - the outlet grille has 442 mm² open (R18 asks for 660, with a floor of 296).

**How the numbers are found.** The main board is modelled as a rigid side section: the outline,
over all x, of its parts from `interface.yaml`.
- **Pose.** The section is tilted by α (front edge down) and placed by its front-bottom corner.
- **Constraints.** Each one is a half-plane, so every pose is an exact 2-D linear problem:
  - the rear wall (with a hood, the board's rear edge instead);
  - the top wall;
  - the front: behind the lip and the slope, behind the panel's back on the airQ, and behind
    the light guide in front of the LED faces and J7;
  - the SEN66 below the board, with the zone wall between.
- **Depth.** The smallest depth is found by bisection.

**Coordinates.**
- The enclosure frame is R3's.
- `lip` is the height of the vertical lower lip under the slope (0 = none).
- s is the distance up the slope from its bottom edge.
- t is the depth behind the slope's outer surface.
- f is the distance along the whole front from its bottom edge.

**Fixed inputs.**

| # | Item | Value | Source |
|---|---|---|---|
| 1 | Envelope | airQ 95 × 55 × 48, front 30°; mini at most 66 × 50 × 42, front 24° | plan, spec §5 |
| 2 | Margins | wall 1.8, floor 2.0, zone wall 1.8 with 0.3 air gaps, part-to-wall gaps 0.2 | plan, `src/clearances.py` |
| 3 | SEN66 | 55.2 (x) × 21.3 (y) × 25.6 (z) on 1 mm foam, so z 3.0 to 28.6. Behind it, 5 mm for the cable plug or the outlet plenum; in front, 3 mm for the inlet gasket | R17, `ref_sen66` |
| 4 | Zone rule | over the SEN66 the board's bottom is at least 28.6 + 0.3 + 1.8 + 0.3 = 31.0, and no part of the board is below the SEN66's top | global constraints |
| 5 | Tongue | 13 deep, lying in the intake air in front of the SEN66's ports, top at z 14.6 | `interface.yaml` tongue |
| 6 | Main board | 30 deep, plus the 6.0 antenna strip past the rear edge: 36.0. Parts up to 4.25; the LEDs and J7 on the front edge, 2.0 high | `interface.yaml` |
| 7 | airQ panel | 36.7 up the face, its back at t 2.2 (1.0 window lip + 1.2 panel). A 2.0 light guide between it and the LED faces | R16, R11, R20 |
| 8 | Mini front | no panel; 1.0 in front of the LED faces for the guides' entry and holder | plan Task 4 |
| 9 | USB-C | mouth on the rear edge; the plug's 7 mm overmold (to confirm) must pass through the rear wall | `interface.yaml` |

### airQ

**Board pose, whole front sloped.** For each tilt α (front edge down), the table gives the
smallest depth D at which the board fits. It uses the default margins; walls of 1.6 and gaps of
0.2 save 0.4 to 0.7 mm.

| α | Pose | D needed | Lowest board point (SEN66 top 28.6) | USB-C plug | SW1 and the dot | Antenna strip behind the panel |
|---|---|---|---|---|---|---|
| 0° | horizontal, above the SEN66 | 63.3 | 31.0, above | through the rear wall, z 34 | push axis 30° off the face normal: dot at s 39.6 | 28 mm |
| 10° | tilted | 62.2 | 29.5, above | rear, z 39 | 40°: dot at s 36.5 | 25 mm |
| 15° | tilted | 61.3 | 28.9, above | rear, z 42 | 45°: dot at s 35.0 | 23 mm |
| 20° | tilted | 60.3 | 28.6, level | through the top wall | 50°: dot at s 33.6 | 21 mm |
| 30° | tilted | 63.7 | 23.9, below | top | 60°: dot at s 25.3 | 16 mm |
| 45° | tilted | 62.1 | 17.2, below | top | 75°: no dot can press it | 9 mm |
| 55° | tilted | 58.8 | 13.8, below | top | 85°: none | 4 mm |
| 60° | parallel behind the panel | 56.9 | 12.5, below | top | along the face: none | 1.4 mm |

What the table says:

- **At 95 × 55 × 48 no pose fits.** Over the SEN66 the horizontal board's top face is at z 32.6,
  and its LEDs reach z 34.6. At that height the panel's back is already at y 22.5. With the 2 mm
  light guide in front of the LEDs, the front edge is at y 25.3 and the antenna end at y 61.3.
  That is 8.1 mm past the rear wall's inner face, and 6.3 mm outside the case.
- **Within a few millimetres (D up to 59) only the steep poses fit** (α 55° or more, about
  parallel to the face). Each of them has four problems:
  - It breaks the zone rule: the board's lower edge is 15 to 16 mm below the SEN66's top.
  - It takes the USB-C plug through the top face.
  - SW1's push axis runs along the face, so the top-right dot would need a linkage of about 25 mm.
  - It puts the antenna strip 1 to 4 mm behind the e-ink panel (spec §6.8: away from the panel).
- **Keeping the zone rule and a rear USB-C needs D ≥ 61.3** (tilted 15°) or 63.3 (horizontal),
  with the whole front sloped.

**Front face**, independent of the pose, from the bottom up:

1. The 10 mm line, at s 11.55.
2. Two slot rows (1.2 slots, 1.6 bars), s 11.55 to 15.55.
3. 1.2 of face, then the 1.2 mm LED slot.
4. 1.2 of face, then the panel pocket (0.2 clearance) and the panel.

| H | Arrangement | Panel s | Top limit | Spare | Intake open area (≥ 154.5) |
|---|---|---|---|---|---|
| 48 | LED slot above the slots | 19.35 to 56.05 | 54.39 | −1.66: does not fit | 161.3 |
| 48 | LED line in the top slot row | 16.95 to 53.65 | 54.39 | 0.74 | 121.0, short (R18) |
| 50 | LED slot above the slots | 19.35 to 56.05 | 56.70 | 0.65 | 161.3 |

**Minimum envelopes.** These are W × D × H; H is 48 or what the face needs, whichever is
larger.

| Layout | Envelope | What changes |
|---|---|---|
| Horizontal board, whole front sloped | 95 × 63.3 × 49.5 | 8.3 deeper: a deeper wedge with the same silhouette |
| Board tilted 15°, whole front sloped | 95 × 61.3 × 49.5 | the USB-C enters 15° downward; the board needs tilted standoffs; the dot is lower (s 35) |
| Horizontal board, 14.5 mm vertical lower lip | 95 × 55 × 50.1 | the slots move to a vertical lip under the 30° screen face, as on the mini (and like mockup card 2's lip); the top is 34.5 deep |
| Horizontal board, rear antenna hood | 95 × 57.3 × 49.5, plus a 6 mm hood | a bump about 22 × 8 mm on the rear at z 31 to 38; the USB-C mouth sits at the rear wall |
| Hood and a 4 mm lower lip | 95 × 55 × 49.5, plus a 6 mm hood | both of the above, each smaller |

Tilting the board 5° to 15° shortens the lip by 1 to 3.5 mm. Every layout in this table:
- keeps the zone rule;
- takes the USB-C through the rear wall;
- puts the dot on SW1's push axis;
- leaves room for the tongue in front of the SEN66;
- keeps the antenna 18 to 19 mm from the SEN66 and 23 to 28 mm behind the panel's plane.

**Options for the owner.**

1. **95 × 55 × 50 with a 14.5 mm vertical lower lip (recommended).**
   - The footprint and depth stay as agreed, and the height grows by 2 mm.
   - The front is no longer one slope. The slots sit in a vertical band at the bottom, and the
     LED slot and the screen on the 30° face above it.
   - The mini needs the same lip (R15), so the two models share one front. Spec §6.9 asks for
     this: "both models are parametric variants of one design wherever possible".
   - The dot is 67 % up the face, and SW1's tip is 3.2 mm behind it.
2. **95 × 63.5 × 50 with the whole front sloped.** The board lies horizontal above the SEN66. The
   case is 8.5 mm deeper and keeps the mockup's silhouette; the top grows from 27.3 to 34.6 mm
   deep.
   - **Dot.** It sits 69 % up the face, on SW1's push axis. SW1's tip is 3.2 mm behind the face's
     inner surface, which is the direct flexure the coupon tests. The mockup's dot is about 79 %
     up the face; raising it there costs about 2.2 mm more depth.
   - **USB-C.** The plug goes straight in through the rear wall, into a well 6.2 mm deep.
   - **Antenna.** It is 28 mm behind the panel's plane and 16.5 mm from the SEN66 in x alone.
   - **Zone wall.** It runs over the SEN66 and steps down in front of it to meet the face between
     the slots and the LED slot. The light guide, the FFC and the adapter sit behind the panel,
     so they stay in the electronics zone.
3. **95 × 61.5 × 50, the board tilted 15°.**
4. **95 × 57.5 × 50 with a rear antenna hood,** or 95 × 55 × 50 with the hood and a 4 mm lip.

Not offered: the parallel pose inside 95 × 57 × 48. It breaks the zone rule, and the spec does
not allow loosening the air and heat rules.

**Whole-front-sloped layout (option 2), plan view** (x; the lip layout is the same across x):

| Part | x |
|---|---|
| Panel (tail on the user's left, hatched block from −45.5) | −40.9 to 38.1 |
| Window centre | +1.65 |
| Main board | −14.8 to 45.2 |
| SW1 and the dot (⌀4 dot, 0.7 mm clear of the pocket wall) | 42.2 |
| LEDs D1 to D4 | −2.2, 2.9, 25.1, 30.2. The 30 mm line under the window, x −13.4 to 16.7, collects them |
| J7 | 6.3 to 21.8 |
| USB-C | 1.4 |
| Antenna strip | 26.2 to 44.2 |
| SEN66 | −45.5 to 9.7 |

**Whole-front-sloped layout (option 2), side section** (y to the right, z up, not to scale):

```
 z
 50 |                   +------------------- top wall ------------------+
    |   dot s 40 ->    /| board z 31.4-33.0, parts to 37.2         ant  | antenna end y 61.5
 33 |   panel         / | SW1  LEDs J7 ============== U3 ===========[##]| USB-C mouth y 55.5 (well)
 31 |   s 19.4-56.1  /  +---- zone wall z 28.9-30.7, steps down --------+
    |   guide       /      +----------------------+                     |
 15 |   LED slot   /       | SEN66  z 3.0-28.6    |  cable / outlet     | outlet grille, z >= 10
 10 |   slots     / intake |        y 21.3 deep   |  plenum             |
    |   lip      /  plenum +------ foam 1.0 ------+                     |
  2 |___________/________ base plate, floor 2.0 ________________________|
  0 +------------------------------------------------------------------------- y
    0          10        20        30        40        50        60   63.5
```


### airQ mini

The hard maximum is 66 × 50 × 42, with the front 24° from vertical (owner decision, spec §5).
The interior is 62.4 wide, so the 60 mm board is centred with 1.2 mm each side. The SEN66 (55.2)
cannot move away from the antenna in x.

**Board pose, whole front sloped** (default margins):

| α | D needed | Lowest board point (SEN66 top 28.6) | USB-C plug | Antenna to SEN66 |
|---|---|---|---|---|
| 0° | 56.7 | 31.0, above | rear, z 34 | 4.8 |
| 5° | 56.4 | 30.2, above | rear, z 37 | 5.8 |
| 10° | 57.4 | 29.1, above | through the top wall | 7.3 |
| 15° to 55° | 56.5 to 66.5 | below | top | 5 to 7 |
| 60° | 54.3 | 6.5, below | top | 4.7 |

With the whole front sloped, no tilt fits 50 deep: R15's slightly tilted board is not enough.
The horizontal board's front edge stands at y 18.7, which puts its antenna end at y 54.7. The
case would need to be 6.7 mm deeper than its maximum.

**Minimum envelopes:**

| Layout | Envelope | Notes |
|---|---|---|
| Horizontal board, whole front sloped | 66 × 56.7 × 42 | 6.7 over the maximum |
| Board tilted 5° | 66 × 56.4 × 42 | 6.4 over |
| **Horizontal board, 15.5 mm vertical lower lip (R15)** | **66 × 49.8 × 42** | **fits**; the minimum lip is 15.0 |
| Horizontal board, rear antenna hood | 66 × 50.7 × 42, plus a 6 mm hood | 0.7 over, and the tongue no longer fits in front of the SEN66 |
| Hood and a 2 mm lower lip | 66 × 49.8 × 42, plus a 6 mm hood | fits, but the tongue does not fit in front of the SEN66 |

**The fitting layout** (66 × 50 × 42, a 15.5 mm lip, the board horizontal):

| # | Item | Position |
|---|---|---|
| 1 | Front | vertical lip z 0 to 15.5, then 29.0 of 24° slope; f runs from 0 to 44.5; the top is 38.2 deep |
| 2 | Slots | three rows of 4 × 12.4 mm slots from z 10, at f 10.0 to 16.8, the third row just above the crease; 178.6 mm² open (≥ 154.5) |
| 3 | Light-sensor window | on the lip by the slots, in front of the tongue's VEML7700 (the tongue sits behind the lip, in the intake air). The mockup puts it top left; that would need a light pipe down to the tongue |
| 4 | Light band | at the LEDs' height, f about 34.9 to 36.9 (straight guides). CO₂ half x −25.35 to −4.35, over D1 and D2 (x −17.4, −12.3); PM2.5 half x 1.95 to 22.95, over D3 and D4 (x 9.9, 15.0); gap 6.3 (≥ 4) |
| 5 | Labels | "CO₂" and "PM2.5" debossed 0.4 deep and 5 mm tall, under their halves; f 28 to 33 has room |
| 6 | Orange dot | x 27.0 (SW1), f 36.6 (82 % up the face); 2.05 mm of wall to the PM2.5 half; SW1's tip 1.2 behind the face's inner surface |
| 7 | Board | horizontal, bottom z 31.5, front edge y 12.0, antenna end y 48.0 |
| 8 | SEN66 | x −31.0 to 24.2, y 18.2 to 39.5 (the tongue and the inlet gasket in front), z 3.0 to 28.6 |
| 9 | USB-C | x −13.8, z 34.7, straight out the rear through a 6.2 mm well; 18.6 mm from the antenna in x |

**Flags (owner items).**
- **R12, antenna.** It is about 5 mm from the SEN66: the strip stands over the SEN66's end, 4.5
  mm above its top. If the tongue moved elsewhere and the SEN66 went fully forward, it would be
  10.7 mm. 15 mm cannot be reached. Check RSSI on the prototype.
- **R18, outlet grille.** The whole lower rear, 58.4 × 18.9 mm at 40 % open, gives 441.5 mm².
  That is below 2 × 330.1 = 660.1, and above the floor of 296.
- **Tongue.** It is 28 mm from U3 and 29 mm from U2 (the rule is ≥ 20).

### airQ mini (Task 4): re-check with the airQ's construction

**Owner decision (2026-11-27): option 1, 69.5 × 50 × 42** (R51 is the controller's ruling that resumed Task 4a on it). The model built on it is under
"airQ mini enclosure" below. It raises the lip to 18.0 for the intake rows and the SEN66's plug;
the rest is this study's place a.

**Status (2026-11-27, Task 4a): BLOCKED at 66 × 50 × 42, owner decision (spec §10).** The
addendum above placed the SEN66 ports-forward with the tongue lying in front of it. Since then
the airQ's construction has settled: the SEN66 faces its ports to the rear (R31, because R25's
outlet path cannot run along the module's front), the outlet plenum sits behind a plate, and the
board's standoffs and plugs are modelled. With that construction the mini fails two rules in
its hard maximum. Neither is a margin question. A case 3.5 mm wider (69.5 × 50 × 42) keeps
every rule; see "Ways out" below.

`uv run --with pyyaml python enclosure/src/layout_study.py --mini` prints the numbers below
(`layout_study.mini_recheck`). `tests/enclosure/test_layout_study.py` pins them, with
independent arithmetic for the key ones.

**Fixed for the re-check** (the airQ's values, `airq.py`):
- The lip is 15.5 (the smallest that fits 50 is 15.01), and the board is horizontal.
- The board's bottom is at z 31.0 (the zone rule). Its front edge is at y 12.01, as far back as
  the antenna strip allows (11.79 … 12.01 is the whole range).
- The board sits against the right wall (`clr_remove` 0.2), which gives the left-edge plugs the
  most room.
- The zone wall's slant hugs the slope (t = wall + `clr_remove`). The mini has no panel in
  front of it, so the SEN66's front top corner may come forward to y 10.19.
- The SEN66 stands against the left rail with its ports to the rear and its inlet end against
  the intake passage. The passage, 3.4 wide (58.8 tub − 0.2 − 55.2), is the only way from the
  front of the sensor zone to the port gap.
- The port gap is 3.0 (80.7 mm² ≥ 77.3), the plate 1.6, the ring 24.0 OD.
- The outlet grille has 1.2 slots at a 2.4 pitch, 2 mm inside the plenum: 23 slots.

**SEN66 pose, decided by the numbers.**
- **Ports forward is impossible.** The outlet's 330.1 mm² would have to come back past the
  module to the lower rear. Beside it there is 91.5 mm² (the 3.4 passage), over it 16.6 mm²
  (the 0.3 gap under the zone wall), and under it nothing.
- **Ports to the rear (R31) is the only pose.** The plenum must carry the larger branch's share
  of the grille (13 of 23 slots: 186.6 mm²), so it needs 7.03 deep.
- **H1 lands in the ring.** H1, the USB-C's support boss, stands at x −20.45, y 39.41. That is
  inside the outlet ring's x span (−28.4 … −4.4) when the inlet end is right, and in front of the
  inlets when it is left. So H1 cannot stand in the port gap. Three places remain:

| Place of the SEN66 | Front face y | Plenum (≥ 7.03) | Room in front of the deepest module | Antenna to SEN66 (R12) |
|---|---|---|---|---|
| a: H1's post in the plenum, behind the plate | 11.16 | 11.14 | 8.66 | 10.35 |
| b: H1's pilot boss hung under the zone wall, on the plate's top; the ring passes 0.20 under it | 14.31 | 7.99 | 11.81 | 7.55 |
| c: as far back as the plenum allows, H1 ignored (for comparison) | 15.27 | 7.03 | 12.77 | 6.75 |

In front of the module go the SEN66's plug and its cable's bend (6.94) and its pad and seat
(4.2), side by side in x. Every place has room for them.

**Blocker 1: the tongue has no place in the intake air** (global rule: the tongue sits in the
intake air, at least 20 mm from U3 and U2).

Whichever way the tongue lies, its VEML7700 faces the lip only when the tongue's 13 mm depth runs
along y. Its Qwiic plug then leaves the rear edge along +y too. So it needs 17.56 of free y from
the lip at some x and z. Only two places could offer that: in front of the module, or beside it.

- **Lying flat in front of the SEN66.** It needs 17.56 from the lip: 0.5 of air, 12.36 to its
  Qwiic socket's mating face, 4.5 for the plug, and 0.2. The most any place leaves is 12.77, so
  it is 4.8 to 8.9 mm short.
- **On edge in the intake passage.** It is 1.6 + 3.0 thick and 22 tall, so it blocks 101 mm² of
  the passage's 91.5: R25 asks 77.3. At the right end it would also sit 10.5 from U3.
- **Beside the module:** there is 3.4 mm. **Over or under it:** nothing.
- **In the slope's space in front of the zone wall:** that space is the electronics zone. To
  make room there for the tongue lying flat (17.1 behind the slope's inner face), the zone wall's
  slant would sit 17.4 behind the slope. The SEN66's front would then be at y 27.05 and its port
  face at 48.35, past the rear wall's inner face (48.2), before the port gap, plate and plenum.
  This is hand arithmetic, not in `mini_recheck`.

**Blocker 2: the board's sensor plugs have no room.**
- J2 (the SEN66's cable, JST GH) and J4 (Qwiic, which the tongue would use, because J3 is
  blocked as in the airQ) come out of the board's left edge.
- With the board against the right wall, their mating faces are 2.35 and 2.64 from the shell's
  side wall, less `clr_remove`. With the board centred, 1.35 and 1.64.
- J3 comes out of the front edge, 1.57 from the slope's inner face.
- The airQ's plug envelope (plug plus the cable's bend) is 5.0, to confirm with the cables. A
  side-entry plug stands out of its receptacle, whose body alone is 4.86 deep. So 2.35 does not
  take one, and the SEN66 cannot be plugged in.
- Thinning the side wall to the plan's minimum 1.6 adds only 0.2.
- The conclusion does not hang on the 5.0 envelope. Even a 3.0 plug-and-bend envelope needs W ≥
  66.65 (`mini_recheck(plug_out=3.0)`).

**Ways out (owner decision; never loosen the air and heat rules, spec §10):**

| Option | Envelope | What changes | Rules |
|---|---|---|---|
| **1 (smallest found)** | **69.5 × 50 × 42** (W +3.5) | The board against the right wall: J2 and J4 get 5.85 and 6.14 mm. The SEN66 against the right rail, inlet end left; the intake passage at its left end is 6.9 wide. The tongue stands on edge in the passage, in the intake stream, VEML7700 facing the lip window. H1's post stands in the plenum (place a), its back trimmed below its pilot as in the airQ. | passage 84.4 ≥ 77.3 with the tongue in it; tongue to U3 41.6, to U2 31.6; R25 plenum 11.14 ≥ 7.25, at H1 253.6 ≥ 41.3; room in front 8.66 ≥ 6.94; R12 10.35 and R18 498.2 mm² are shortfalls (owner items, as before) |
| 2 | 69 × 56 × 42 | The tongue lies flat in front of the SEN66 (D ≥ 55.75). The plugs still need W ≥ 68.65 | larger than option 1 |
| 3 | 66 × 56 × 42 + a board revision | J2 and J4 move off the left edge (PCB, not this plan); the tongue flat in front | changes the shared board |
| – | 66 × 50 × 42 | not possible without breaking the tongue rule or R25, or without a way to plug in the SEN66 | – |

Option 1 keeps D and H and the 24° front. The width the owner described as "the same width" as
the mockup grows by 3.5 mm.

### What the owner's questions buy

The table gives the depth needed (mm) with the whole front sloped, for the horizontal board and
for the smallest tilt that keeps the rules. It then gives the lower lip that would fit the target
depth (airQ 55, mini 50) with a horizontal board.

| Change | airQ horizontal | airQ best tilt | airQ lip for 55 | mini horizontal | mini best tilt | mini lip for 50 |
|---|---|---|---|---|---|---|
| As planned | 63.3 | 61.3 (15°) | 14.4 | 56.7 | 56.4 (5°) | 15.0 |
| SEN66 lying flat, 21.3 tall (breaks Sensirion's orientation rule; information only) | 60.8 | 58.7 (20°) | 10.1 | 54.8 | 54.2 (10°) | 10.7 |
| Walls 1.6 everywhere | 63.0 | 61.0 (15°) | 13.8 | 56.2 | 55.8 (5°) | 13.9 |
| airQ front at 25° | 59.2 | 57.4 (15°) | 9.0 | – | – | – |

- **SEN66 lying flat.** It saves 2 to 2.5 mm of depth, or 4 mm of lip. Even then, neither model
  fits its target without a lip.
- **1.6 mm walls.** They save less than 0.6 mm.
- **25° airQ front.** It saves about 4 mm of depth. But the shorter face needs H 51.4 (+3.4) to
  hold the slots, the LED line and the panel.

## airQ enclosure

`airq.sc`, built from `src/airq.py`, fastener-free only (spec `docs/superpowers/specs/2026-12-20-airq-rework-design.md`,
plan `docs/superpowers/plans/2026-12-20-airq-rework.md`, lessons `docs/superpowers/specs/2026-12-20-enclosure-lessons.md`).
The form follows the mini B family (rounds, the plate-side facets, the crease lap, the black dot). It is the only airQ
build: the screwed airQ, the airQ mini and both snap variants are retired ("Retired builds" below).

| File | What it holds |
|---|---|
| `src/airq.py` | the build: the hood (`shell`), the base, the zone wall, the light parts, `PRINT_PARTS`, `COLOURS`, the print map (`PRINT_BRIDGES`, `PRINT_HOLES`, `PRINT_CONES`, `print_named`) |
| `src/airq_form.py` | the form (rounds, facets, crease lap, the front wraps' 20° seam) and the hole bands (`band_layout`, `band_counts`) |
| `src/airq_hold.py` | the holders: the SEN66 cradle, the outlet collar and inlet baffle, the tongue grooves, the board's pins and V-lips, the hood snaps and side lips |
| `src/airq_face.py` | the face: the panel pocket, the window, the light guide and stops, the adapter keeper's place |
| `src/airq_check.py` | the check design and its run (`--run`): interference, sweeps, openings, sections, leak paths |
| `src/print_rules.py` | the mesh checker for overhangs (`overhangs`, `unnamed`) |
| `src/airq_joint.py` | the joint test print |
| `print/slice_airq.py` | the sliced projects `print/airq.p1s.gcode.3mf` and `print/airq-joint.p1s.gcode.3mf` |

**The parts.** Eight printed bodies, three filaments, no white:

| Body | Filament | What it is |
|---|---|---|
| `shell` (the hood) | avocado PETG Matte | the face, top, side walls and the four lock snaps |
| `dot` | matte black PETG | the face's dot, a part of the hood's print |
| `base` | avocado PETG Matte | the floor, front lip, rails, rear wall, and every holder |
| `zone_wall` | matte black PETG | the sensor zone's lid under the board, the cables' notch |
| `light_guide` | clear PETG, bare | the LED line's guide, on the panel's back |
| `led_mask`, `gap_stop` | matte black PETG | the light stops, on the panel's back |
| `adapter_keeper` | matte black PETG | keeps the FPC adapter board on its edge, on the panel's back |

**Joints, fastener-free.** The hood clicks onto the base with four lock snaps, two in each side wall (y 20 and 40). Each
is a cantilever 9.5 long along the 30° slope, as thick as the wall (1.8). In the hood's print (turned 120° about x) it
lies in the layer plane and flexes in x, within the layers (lesson 4). Its catch stands 0.65 inside the wall, and
seats under a ledge cut in the base's rail. Strain 1.94 %, push 33 N and hold 41.6 N per snap. A 0.3 print web joins
each beam's tip to the wall until it is broken before use. A pocket from under the floor (3.2 × 1.2) reaches each
catch's lead-in: a 2–3 mm screwdriver pushed into it cams the catch 0.65 out. The side walls' feet sit between the
rail and an outer lip on the base (clr_remove each side), so the joint takes racking without the snaps.

**Holding the parts.** The base holds everything with the hood off:

- the SEN66 in a cradle of ribs a quarter of its height and more (12), with crush ribs in x (the layer plane) and rigid
  port-face stops;
- the tongue in two grooves with 45° ceilings and crush ribs;
- the zone wall keyed by the standoffs' spigots and held down by the board over its pads;
- the main board on two pins (H1, H2) with crush ribs, and two 45° V-lips at its rear corners, the left one gripping
  from the left and the rear one from behind. It goes in left lip first (assembly step 5), and its front end is held by
  the pins' crush ribs alone: nothing rigid stops it tilting up about the V-lips' line. There is no sprung front hook:
  Task 4 found no printable one.

**Air without seals.**

- The intake is the front lip's band (one row, the light window in place of the holes round it) and the right side's
  hex lattice. It has 40 open holes (⌀2.2) and 13 blind ones (0.6 skin, so the pattern stays whole). With the window
  that is 157.0 mm² against R18's 154.5.
- The outlet is the rear band of ⌀2.2 holes on a 3.0 pitch, either side of the USB-C well: 132 holes, 501.8 mm².
  That is **158.3 short of R18's 660.1**: the rear wall has no more room (reported, the owner's choice).
- The exhaust band (29 holes, 110.2 mm²) is high on the rear wall, right of the well.
- In place of the screwed airQ's gaskets: a collar round the outlet with a small gap to the port face, a baffle
  between the inlets and the collar, and laps at the zone wall and the crease. The check names the leak paths and their
  areas: outlet collar gap 9.9 mm², inlet baffle gap 4.0, the drawer notch 18.7, the zone wall laps 52.3. Two more
  start under the 10 mm line, the rule's known exceptions: the four release pockets open through the floor into the
  0.2 gap between the rail and the side wall, which is the side intake's path on the right (15.4), and the four wrap
  seams are open from the floor to the line (6.4).

**USB-C.** An up/down-angle plug in J1, its cable pointing down, in a well in the rear wall with a channel down to the
shelf. The plug must fit **12.5 wide, 8 out, 4 up and 17 down from its axis, the cable at most 4.5 thick**: buying
limits, typical of such cables and still to confirm on the one bought. There is no slack bay: the USB-C cable stays
outside in its channel, and the inside cables are bought to their routes' lengths (the tongue's Qwiic route is about
165 mm, so a 200 mm cable).

**Nothing needs support.** Every overhang in every part's print is one of these, and `test_no_unnamed_overhang`
checks each group of down-facing faces on the exported meshes:

- a named bridge of at most 10 mm (`PRINT_BRIDGES`): the outlet bore's roof 7.0, the USB-C well's roof 8.0 and floor
  8.4, the snaps' ledges 6.0, their undersides and slot roofs 10.0, the dot recess 4.0, the zone wall's post slot 1.9
  and plug room 3.5;
- a round hole of at most 3.5 on its side (`PRINT_HOLES`, as mini B's holes): the bands' ⌀2.2, the rail holes 2.6, the
  window 2.5, the zone wall's bores 2.8 and seats 3.3;
- a 45° cone (`PRINT_CONES`): the base's bed bevel at its corners.

Faces that would have hung were sloped: the collars' 55° cones under the standoffs, the zone wall pads' frustums, the
rear-wall rib's 45° underside, the channel lips along the bevel, the notch's 50° bevel and the front wraps' 20° seam.

**Check** (`uv run --with pyyaml python enclosure/src/airq_check.py --run`): interference 0 (410 pairs checked, none left unchecked); the board's nudge (N1) no faults; the plugs and open edges (I2) clear. Outlet sections (mm²): the ring round the bore 346.4, the middle 209.9 under the rib and 23.2 beside it, under the USB-C well 55.6, beside it 6.5. Branches (passage / holes it feeds): between the bore and H1 233.1 / 217.6; past the USB-C well 62.1 / 157.5, so the holes behind the well get less air than their area says. Effective outlet 324.4 mm². Openings (open / blind / mm²): intake front 23 / 0 / 87.4, side 17 / 13 / 64.6, the light window 3.8 (intake 157.0 ≥ 154.5); outlet 132 / 0 / 501.8; exhaust 29 / 0 / 110.2. Clearances: the antenna 17.4 from the SEN66 and 18.6 from the USB-C plug, its end 0.58 from the rear wall; the tongue 21.3 from U3 and 29.7 from U2.

## Print and assembly guide (airQ)

For one airQ (95 × 55 × 51 mm). The builder's version, with the BOM changes, is `docs/user-guide/sections/airq.md`.
**Nothing has been printed yet**: print the joint test first.

### 1. Files

- `export/airq-<part>.3mf` and `.step`, one pair per printed part, each in its print orientation on the bed (z = 0).
  `uv run --with pyyaml python enclosure/build.py airq` writes them.
- `print/airq.p1s.gcode.3mf`, the sliced project: P1S 0.4, textured PEI, no support. Filament 1 is avocado (Bambu PETG
  Matte, parent `Bambu PETG Matte @BBL P1P 0.4 nozzle`), 2 clear, 3 matte black.
  `python enclosure/print/slice_airq.py` writes it.
- `export/airq-joint-{hood,base}.*` and `print/airq-joint.p1s.gcode.3mf`: the joint test.

### 2. Printed parts

| Part | Filament | Print orientation | Bridges | Plate, time |
|---|---|---|---|---|
| `shell` + `dot` | avocado, the dot black | face down: turned 120° about x, the 30° face on the bed, the snaps in the layers | the snaps' undersides and slot roofs (10), the dot recess (4) | 1, 1 h 11 min, 20.3 g (0.7 g of it black) |
| `base` | avocado | floor down, as designed | the outlet bore roof (7), the USB-C well's roof and floor (8, 8.4), the snaps' ledges (6) | 2, 1 h 40 min, 37.7 g |
| `zone_wall` | black | standing on its right end (turned 90° about y) | the post slot (1.9), the plug room (3.5) | 3 |
| `led_mask`, `gap_stop` | black | on their ends (turned 90° about y) | none | 3 |
| `adapter_keeper` | black | on its pad face | none | 3, 1 h 43 min, 12.7 g for the plate |
| `light_guide` | clear, bare | standing on its tongue (turned 30° about x) | none | 4, 17 min, 1.1 g |

Each plate is one filament but the hood's, whose flush dot is in a few layers only: the clear guide and the black
parts side by side on one plate would change filament on every layer (6.8 h and 85 g of filament, against 1.8 h and
14 g in one).

The process (`print/airq.process.json`) is mini B revision 1's: walls 3, top and bottom 5, the textured plate, support
off. The filament presets are B's committed ones, read by `slice_airq.py` (their parents' defaults until the owner's
calibrated values are folded in: `slice_shape_study.py --calibrated`). Air the parts for several days before you trust
VOC readings.

### 3. Assembly order

Base on the bench, the hood off until the last step.

1. **SEN66 into its cradle**, its GH cable on first: port face to the rear, between the ribs, pressed back against
   the port stops.
2. **Tongue into its grooves**, its Qwiic cable on: slid forward until it stops.
3. **Cables:** the tongue's Qwiic down behind the tongue, forward under it, left along the floor and up into the zone
   wall's notch. The SEN66's GH into the same notch.
4. **Zone wall on**, over the spigots, the cables in its notch.
5. **Main board**, left lip first: its right end raised about 10° and its front a little up, its left edge pushed left
   into the left V-lip; the right end lowered until H1's hole is on its pin; turned a little about the left lip so the
   antenna slides back under the rear V-lip; then the front swung down onto H1 and H2, whose crush ribs hold it. Plug
   in J2 and J4.
6. **USB-C cable into J1**, the angled plug's cable down, pressed into the rear wall's channel.
7. **The hood's inside**, on the bench:
   - the panel taped into its pocket (0.1 mm tape), its tail into the adapter;
   - the light guide in its slot, and the two light stops and the adapter keeper on the panel's back, each with a
     0.2 mm adhesive pad.
8. **The FFC:** into J7 (contacts up, latch closed). Then, with the hood held about 12 mm over the base, its other
   end into the adapter's ZIF. The three 45° folds are made once, over a jig.
9. **Hood down**, centred, its feet between the rails and the side lips, until the four snaps click.

### 4. Opening

Upside down on a cloth, the floor up. Push a 2–3 mm flat screwdriver into one of the four floor slots (about 15 mm) to
cam its catch off the ledge, and lift that corner a little. Do the others the same way. Lift the base at most 12 mm,
level and without shaking it (the board hangs from its V-lips and the pins' crush ribs), open the adapter's ZIF through
the gap, then lift the base off.

### 5. First-print checks

- **The joint test** (`print/airq-joint.p1s.gcode.3mf`, 35 min, 2.7 g): the snap clicks, holds, and releases from below; H2's
  pin takes the board's hole with its crush ribs.
- **Snaps:** the four webs break cleanly. Each snap clicks on and holds a pull, and each releases with the screwdriver.
- **Board hold:** the board goes in by step 5's order. With the hood off, the base tipped on its side and then held
  floor up over a cloth and shaken gently, the board and the zone wall stay put: the front end is held by H1 and H2's
  crush ribs alone.
- **SEN66:** it sits in its cradle without rocking, and doesn't move when you press its connector face forward.
- **Light line:** the LED line is lit evenly through the face, with no light leaking round the guide.
- **Outlet:** the band is 158.3 mm² short of R18's 660.1 (501.8). Watch the SEN66's readings with the case closed,
  against the case open, for a sign of starved flow.
- **The angled USB-C cable:** it plugs in, lies in the channel, and the hood closes over it.

## Retired builds

These are no longer built, exported or tested. Their files are in git history:

| Build | Last built at | Removed in |
|---|---|---|
| `airq`, screwed (inserts, screws, felt feet, foam, TPU gaskets and grommets) | f23cbc5 (`airq.sc` last changed in 86474f5) | 76e103d, rebuilt fastener-free in place |
| `airq-mini` | 86474f5 | 0e5ac48 |
| `airq-snap`, `airq-mini-snap` (the fastener-free variants) | 877da78 | 0e5ac48 |

Their guides ("Print and assembly guide (airQ mini)", "Fastener-free variant") and the airQ mini's design notes are in
those commits' `enclosure/README.md`.

## Shape study (airq-mini-a, airq-mini-b)

Two look-and-fit enclosures for the airQ mini's boards, to print and set side by side on a shelf, so the
owner can pick a shape before any more work goes into one. Neither is a finished design: they are a
shape study. Design: `docs/superpowers/specs/2026-12-17-mini-shape-study-design.md`. Same boards,
SEN66, tongue and parts as the airQ mini; only the shell and base differ.

![Both models at one scale](../docs/user-guide/img/study_ab.png)

| | airq-mini-a, the soft block | airq-mini-b, the upright slab |
|---|---|---|
| Front, left three-quarter | ![A](../docs/user-guide/img/study_a.png) | ![B](../docs/user-guide/img/study_b.png) |
| Rear, right three-quarter | ![A rear](../docs/user-guide/img/study_a_rear.png) | ![B rear](../docs/user-guide/img/study_b_rear.png) |
| Size (W × D × H, mm) | 68.45 × 41.09 × 35.45 | 45.98 × 41.09 × 75.6 |
| Target (spec; owner's revision of 2026-12-17) | about 66 × 42 × 40; revised to about 68.5 wide | about 37 × 41 × 65; revised to about 76 tall |
| Today's airq-mini | 69.5 × 50 × 42 | 69.5 × 50 × 42 |
| Plan corner radius | 3.0 | 3.0 |
| Board | flat on top, 27.6 up, on a pin from the floor | on edge, in the base's rib slots |
| Intake | 182.5 mm² (left wall, 5 × 10) | 163.5 mm² (front, 8 × 4 and 6 × 3) |
| Outlet | 429.5 mm² (rear 7 × 7, right 7 × 10) | 304.1 mm² (left 6 × 6 and 3 × 3, rear 6 × 7) |
| Antenna strip to SEN66 | 1.80 mm (slim, accepted by the owner) | 10.65 mm (today's mini: 10.35) |
| Cables | GH 100 + Qwiic 50 | GH 100 + Qwiic 100 (slack bay above the board) |
| Snap | tabs stand up from the base (front and rear); grooves in the shell | tabs on the shell's left and right walls, toward the rear |

The antenna distances in the table are from the check (`shape_study_check`).

Every piece of a hole field is a whole hex block: the table gives rows × the long rows' holes, and the short rows sit centred
between the long ones. A field's blocks on one face share one lattice and their top row. A's intake is on its left
wall, beside the tongue's passage and the SEN66's inlet end, so the air comes in where the sensors draw it. A's front
keeps only the windows, the labels, the light sensor's hole and the button. Measured through the walls (the check),
the intake and the outlet are 39.58 mm apart in A and 21.91 mm in B. The owner's decision of 2026-12-17 is to hedge: A is
the slim one, B the wider one, and the Wi-Fi RSSI of each on the shelf settles it.

Files: `enclosure/airq-mini-a.sc`, `enclosure/airq-mini-b.sc` (built from `enclosure/src/airq_mini_a.py` and
`airq_mini_b.py` with SolidCraft 0.51.2, save format `solidcraft/74`; most older designs are 0.50.0's
`solidcraft/69`, see "Toolchain") and, per part,
`enclosure/export/airq-mini-{a,b}-{shell,base,window_co2,window_pm}.{3mf,step}`. The renders come from
`docs/user-guide/tools/shape_study_render.py`, which needs `solidcraft-cli` (on its default install path, or named in
`SOLIDCRAFT_CLI`) to export the meshes into `enclosure/.build/render/`, and re-exports them whenever a `.sc` is newer:

```
uv run --with pyvista --with pyyaml python docs/user-guide/tools/shape_study_render.py
```

### airq-mini-b revision 1 (hood and L-base)

The owner's revision of B. The look is the same upright slab; the construction is new. Same boards, SEN66 and tongue.

![B revision 1, front](../docs/user-guide/img/study_b1.png)

| | |
|---|---|
| Exploded: the hood raised 40 mm off the base | ![B1 exploded](../docs/user-guide/img/study_b1_exploded.png) |
| Back: the plug well, the cable channel and notch, the outlet band, the seam | ![B1 back](../docs/user-guide/img/study_b1_back.png) |

The older `study_b*.png` and `study_ab.png` above show B as first built; the "Printing", "Assembly and taking apart" and
"Notes for the print" parts below that follow also describe the first build ("First-print checks" covers revision 1).
Revision 1's sliced projects are in `enclosure/print/` (see **Print files** below): `airq-mini-b.p1s.gcode.3mf` is now
revision 2 (see "airq-mini-b revision 2" below, which changes the holds and the rim; the rest of this section still
holds), and the first build's one-plate `airq-mini-ab` project is gone.

**The parts** (`enclosure/export/airq-mini-b-*.{3mf,step}`):

| Part | Body | What it is | Filament |
|---|---|---|---|
| Hood | `shell` | front, top and the two side walls; slides down over the base | avocado PETG Matte |
| L-base | `base` | floor and back wall; holds the board, the SEN66 and the plug | avocado PETG Matte |
| Windows | `window_co2`, `window_pm` | the two light windows in the front | clear PETG |
| Labels | `label_co2`, `label_pm` | "CO₂" and "PM2.5", inlaid 0.6 mm into the front | matte black PETG |

**Size:** W 51.08 x D 45.3 x H 75.6 mm. The shape study's B was 45.98 x 41.09 x 75.6. The width grew 5.1 mm on
J1's side, for the plug well; the depth grew 4.2 mm so that the USB-C plug ends flush with the back.

**Print** on the textured PEI plate, no supports anywhere:

- The hood prints front face down, with the windows and labels as parts of the same object, printed in place in their openings.
- The base prints floor down.
- A few short bridges are left (the longest is 9 mm). Each has a comment in `airq_mini_b.py` (`PRINT_BRIDGES`).
- The front shows the whole hole pattern, but 12 holes are blind dimples: they don't breathe. 10 are behind the tongue
  and 2 behind the stop in front of the board's top front corner. Open intake is about 167 mm2 and the outlet about
  365 mm2.
- The CO₂ label's "2" is a real subscript: 3.6 mm text, its outline thickened 0.22 mm all round (about 4.0 mm seen,
  two thirds of "CO"), set 2.1 mm below the label's baseline. Its thinnest strokes measure 0.83 mm, so each prints as
  two lines.
- The hood's front-top corners carry a bulge of up to 0.7 mm where three rounds meet; the CAD kernel can't blend it.
  It is cosmetic.

**Print files** (`enclosure/print/`, Bambu Studio projects for the P1S with a 0.4 nozzle and the AMS, sliced with
Bambu Studio 02.09.02.65). Print the joint test first.

| Project | Plate | Layers | Time | Avocado (g) | Clear (g) | Black (g) |
|---|---|---|---|---|---|---|
| `airq-mini-b-joint.p1s.gcode.3mf` | 1, hood piece (with a brim) | 150 | 37 min | 2.44 | | |
| | 2, base piece + grip coupon | 113 | 31 min | 2.98 | | |
| | together | | 1 h 8 min | 5.42 | | |
| `airq-mini-b.p1s.gcode.3mf` | 1, hood + windows + labels | 226 | 2 h 2 min | 35.30 | 4.95 | 0.79 |
| | 2, L-base | 360 | 1 h 33 min | 15.75 | | |
| | together | | 3 h 36 min | 51.05 | 4.95 | 0.79 |

Times are Bambu Studio's estimates, each with its plate's start of about 6 min (levelling and purge line). The grams
include the prime tower and the purge. Neither project has any support: the slicer reports none.

To print:

1. Open the project in Bambu Studio (File > Open Project). It opens sliced; don't reslice unless you change something.
2. Use the **textured PEI plate**.
3. Load the AMS and map its slots in the print dialog: **avocado PETG Matte to filament 1, clear PETG to filament 2,
   matte black PETG to filament 3**. The joint test uses filament 1 only. The AMS reads both matte spools as Bambu PETG
   Matte (GFG03), the profile both matte presets are built on, so pick the two slots by colour.
4. Print the joint test (plate 1, then plate 2) and check it (below) before the full print. Then print B's plate 1 (the
   hood) and plate 2 (the L-base).

- **Hood plate.** The hood prints front face down. The windows (filament 2) and the labels (filament 3) are parts of the
  same object and print in place: the labels in the first 3 layers, the windows in the first 14. That is 18 filament
  changes and a prime tower.
- **Flush volumes** (mm³, set, not computed): avocado to clear 450, clear to avocado 200, avocado or clear to black
  200, black to clear 600, black to avocado 300 (flush multiplier 1). Out of the black is the hardest change, most of
  all into the clear. If the windows come out tinted, raise the flush into the clear under Flushing volumes and reslice.
  After switching a filament profile or colour, Bambu Studio may recompute these: set them back first.
- **Joint test.** The hood piece is about 30 mm tall on its 1.8 mm walls, so it has a 5 mm brim (outer only, set on
  that object). Peel the brim off before you check the fit.
- **Settings.** Bambu's `0.20mm Standard @BBL X1C` with 3 walls and 5 top and 5 bottom layers, support off (preset
  `airQ mini B revision 1 @P1S`, `shape_study_b1.process.json`). The project lists what it changes from the system
  presets, so Bambu Studio shows them as changes on top of the parent presets.
- **Filament presets and calibration.** "Bambu PETG Matte (avocado)" and "Bambu PETG Matte (black)" are Bambu's own
  PETG Matte profile for the P1P and P1S with the 0.4 nozzle (`Bambu PETG Matte @BBL P1P 0.4 nozzle`, new in Bambu
  Studio 02.09; its `@BBL X1C` variant doesn't list the P1S), renamed and given their colours. "Bambu PETG Translucent
  (clear)" is Bambu's own PETG Translucent. **None of the owner's calibrated values is in yet**: all three run at
  Bambu's defaults. The matte ones are 250 °C (245 °C first layer), flow ratio 0.95 and 0.4 mm retraction. The clear is
  245 °C (250 °C first layer), flow ratio 0.95 and 0.3 mm retraction.
  - **Flow dynamics (K).** The owner's flow-dynamics result for the avocado, K 0.030, is not in the presets. Bambu
    Studio calls the presets' pressure-advance settings "Useless for Bambu Printer", and the P1S uses the K it stores
    for each AMS slot. Before printing, check that the avocado's slot shows 0.030 (the slot's flow-dynamics setting
    in Bambu Studio's Device tab or on the printer), and that the print dialog's flow dynamics calibration doesn't
    replace it.
  - When the owner's calibrated presets are saved in Bambu Studio,
    `python enclosure/print/slice_shape_study.py --calibrated` reads their nozzle temperature, flow ratio and
    retraction length into the three presets and reslices both projects (`--calibrated avocado="<preset name>"` names
    a preset with a different name).
- **"Floating vertical shell" in the preview.** Bambu Studio colours a few bands this way. Each is accounted for
  (`FLOATING_ACCOUNTED` in `slice_shape_study.py`, checked by the tests). None of them is a span in the air:
  - the hood's back frame, 1.5 to 4.3 mm from the back face, where the frame's 45° inside slope and the grooves'
    45° roofs meet the back rounds (the walls there rest on the frame's sparse infill);
  - the joint's hood piece, at the same frame;
  - in the L-base, the solid layers at the bottom and top of the rim and of the blocks round the board's rear slot
    and the plug well, over their sparse infill.

**Joint test first.** `enclosure/print/airq-mini-b-joint.p1s.gcode.3mf` (exports
`enclosure/export/airq-mini-b-joint-{hood,base,grip}.{3mf,step}`): 37 minutes for plate 1 and 31 for plate 2 (1 h 8 min),
no supports. Print it on the filament you will use for the real parts. It has three bodies: a hood piece, a base piece
and a `grip` coupon. The pieces are B's back-right corner, so they have one snap, B's right one. Check:

1. Slide the hood piece onto the base piece. The snap clicks, and it holds when you pull the pieces apart.
2. Push a 2-3 mm flat screwdriver up into the slot in the base piece's floor, under the snap, and lift the hood piece a
   little while the blade is in: the snap lets go. Pull the blade out before you lift and the snap catches again.
3. Push the real board into the grip coupon by its lower end, parts face against the rigid wall and bare face against the
   bump. It should go in with a firm push. Turn the coupon upside down and tap it: the board must stay in.

Why these three:

- B has two snaps, low on its side walls; the joint test has one of them. Each holds far above 20 N.
- The board is held by the base. Floor slots take its two edges, a plain guide on the back wall steadies it, and a grip at
  its lower end clamps it: a sprung lip with a bump on the board's bare face, against a rigid wall on its parts face, in
  the strip between parts U3 and R11.
- The grip holds by friction, about 0.5 N with a thin board and up to about 1.2 N with a thick one (board 1.6 +/- 0.16 mm).
  It does not snap into anything. If the board is loose in the coupon, stop and report it before changing anything.
  - If you do change it: `detent_h` (0.3, in `hood_base.py`) sets the bump's bite and the hold. Raise it by at most about
    0.05, to 0.35. The lip's strain must stay at or under 0.02 with a thick board: it is 0.0169 at 0.3, 0.0187 at 0.35 and
    reaches 0.02 at about 0.384, so 0.4 (0.0206) is too much for PETG. At 0.35 the hold is about 0.73 N with a thin
    board (0.53 N at 0.3).
  - `detent_h` is global: it also sets the bump height and the joint's grip. Rebuild with
    `uv run --with pyyaml python enclosure/build.py airq-mini-b` and `... airq-mini-b-joint`, and print the grip coupon again
    before the real parts. The committed-design tests fail until the `.sc` and exports are rebuilt.

**Assembly:**

1. Plug the cables into the parts first: the GH into the SEN66, the Qwiic into the tongue.
2. Seat the SEN66 in the base.
3. Lower the board into the base: its edges into the floor slots, its lower end into the grip, its back against the guide.
4. Plug the GH's other end into J2, at the board's top end. Its spare, about 37 mm (100 mm cable, 63 mm route), goes in
   the slack bay over the board's top end, round J2's and J4's plugs. Let the loops rest on the board's top edge; don't
   push them down onto it (the spec says the cables must not press on the boards).
5. Clip the tongue into the hood (the same clip as the first build: tilt it about 7.6° under the hook).
6. Hold the hood over the base and plug the Qwiic's other end into J4, beside J2. Its spare, about 47 mm (100 mm cable,
   53 mm route), goes in the slack bay with the GH's loop, resting the same way.
7. Hold the board upright and slide the hood straight down over the base until both snaps click. With the hood off,
   nothing holds the board's top end on its parts side. The hood's front locator takes it in a slot with 0.5 mm lead-ins
   on its prongs, so a top end up to about 0.65 mm off its place is guided in. If the hood stops short or the snaps
   don't click, lift it and straighten the board; don't force it.
8. With the hood on, plug the USB-C cable into J1 through the well in the back (the hood's frame leaves the well
   open) and press its cable into the channel down to the notch at the bottom of the back.

**Opening:**

1. Unplug the USB-C cable.
2. Free both snaps together. Each catch has a square top face and springs back into its pocket as soon as its blade
   comes out, so the snaps can't be freed one at a time. Push a 2-3 mm flat screwdriver up into the slot in the floor
   under each side wall, both at once (two screwdrivers; a second person helps), and while both are in, lift the hood
   a millimetre or two. Past the pockets' lips the catches ride on the pads, as they did on the way on, and the
   blades can come out.
3. Lift the hood straight off (up, with the unit standing). The tongue comes with it, still on its Qwiic cable to J4 on
   the board: hold the tongue and unplug the Qwiic at J4 (the cable is long enough to lift the hood clear first). Don't
   let the tongue hang on the cable: its clip is weakest toward the right wall, about 1.3 N/mm.

**USB-C cable.** The well and channel are made for a side-angle ("left angle" or "right angle") USB-C plug, not an
"up angle" or "down angle" one: J1 stands on edge here, so a side-angle plug's cable points down the back. USB-C is
reversible, so a left-angle and a right-angle plug both fit, turned so that the cable points down. What fits
(`shape_layout_b1.PLUG`; the well adds 0.2 mm round it):

- The plug body: at most 7.5 mm thick (across the board), at most 12 mm long from J1's mouth to the body's end, and at
  most 7 mm above J1's centre line and 24 mm below it.
- The cable: at most ⌀4.5 mm. The channel's lips leave a 4.1 mm mouth; the cable presses in past them.
- Where the cable leaves the body matters. The channel is fixed 7.3 to 12.2 mm from J1's mouth (the last 4.9 mm before
  the back face), so a ⌀4.5 cable's centre must leave the body's underside about 9.5 to 10 mm from the mouth. In
  practice: a body close to 12 mm long, with the cable leaving at its far end. A shorter body puts the cable against
  the solid block in front of the channel. The channel can't move forward (the antenna's way in runs right in front of
  it, under the well), and its place is not a parameter.
- The cable lies in the channel and leaves through the notch at the bottom of the back.

A straight cable works meanwhile: its 12.1 × 6.5 mm overmold passes the well to J1, and it sticks out of the back.

**Notes:**

- The plug well opens through to the board's edge, so it is also an opening from the back into the case beside the
  board: its mouth is about 260 mm², of which about 180 mm² stays open round today's straight plug, about 11.5 mm from
  the right intake band. The spec has the well open to the board's edge on purpose; it is not part of the intake or
  the outlet.
- The two release slots (3.2 × 1.2 mm) are openings through the floor at the shelf; the shelf mostly closes them.

### airq-mini-b revision 2 (holds)

The owner printed revision 1 (`docs/superpowers/specs/2026-12-20-enclosure-lessons.md`). Revision 2 changes how the
parts are held, and how the front rim looks (`docs/superpowers/specs/2026-12-20-mini-b-revision-2-design.md`). The
outside, the snaps, the labels, the windows, the hole bands and the cable route stay as they were. The renders above
(`study_b1*.png`) show revision 2.

**What changed** (all in `airq_mini_b.py`):

- **The tongue slides in; nothing flexes.** The clip, its hook and its top fin are gone. Both of the tongue's ends run
  in rigid grooves grown from the front wall and tied to the roof (`_tongue_holding`). They are open at the back, with
  0.5 mm lead-ins round their mouths. The tongue goes in from the hood's open back and stops on two small stops on
  the front wall, 0.2 mm proud of it, one in each groove.
  - The left groove has a back wall, a ceiling, and a 1.4 mm ledge under the tongue's part-free left strip. The right
    groove has a ceiling over the tongue's bare top and a back wall. It has no ledge: the VEML7700 sits on the
    tongue's front edge, so a ledge there would stop it on the way in. A 1.0 mm ledge under the front edge runs in front
    of every part, as far as the VEML7700.
  - One crush rib, in the right groove by the front wall. It presses the tongue's right end toward the left back wall,
    squeezing in the layer plane. Its section is a trapezoid with a flat 0.4 mm land, not a point: a printed point
    rounds off by about 0.09 mm, which would eat most of the bite. The land is 0.35 mm long from the tongue's front
    edge, then a 45° ramp.
  - Interference 0.20 mm into the seated tongue, so a tongue 0.1 mm narrower than nominal still takes 0.1 mm.
    `tongue_hold_specs` takes the land as PETG crushed at its yield (30, 40 or 55 MPa: soft, nominal or hard print).
    The rib carries about 18 N. The tongue holds about 11 N against a pull out of the back when new, and about 2.5 N
    at worst (soft print, half the force relaxed away, thin tongue). It pushes in with about 16 N, 21 N with a hard
    print. The wall under the rib gives about 0.04 mm.
  - One rib, not two: under the same model, two ribs at a bite that survives a thin tongue need more than a hand push
    (about 25 N at most).
  - The Qwiic plug on the tongue's rear edge stays outside the grooves (they hold the ends only), and its cable leaves
    the open back as before.
- **The board's top rear corner is located too.** A fin hangs from the roof just right of J2's plug room (2 mm thick,
  its front 45° from the roof). An arm grows out of it under the slack bay, along the board's parts face 1.5 mm
  forward of its rear edge, with a 0.5 mm lead-in (`_board_rear_locator`). With the front locator, both of the board's
  top corners are now guided in as the hood goes down. The arm keeps off J2's and J4's plugs, the bay and the
  cables.
- **The SEN66's cradle is taller.** Its ribs on the front and rear ends and on the connector side stand 12 mm over
  the module's bottom (5 before). The port side stays 4 mm, under the outlet. The SEN66 still drops in from above.
- **The front rim reads as a round.** The 45° facet each front round ends in is 0.6 mm high at the plate (1.0
  before). The spec asked for 0.4-0.6. Below about 0.53 the hood's shell fails: hollowing the hood shortens the
  facet inside by 0.75 mm. The radii stay 6 mm (sides) and 4 mm (top).
- 12 of the front's holes are blind dimples, as in revision 1 (a different one behind the right groove now): intake
  44 holes, about 167 mm², outlet unchanged.

**Holder test first.** `enclosure/print/airq-mini-b-holders.p1s.gcode.3mf` (exports
`enclosure/export/airq-mini-b-holders-{tongue,roof,cradle}.{3mf,step}`, design `airq_mini_b_holders.py`), one plate,
37 minutes and 8.1 g, filament 1, no support. Three pieces cut from a full B built with B's own parameters and feature
functions:

- `tongue`: the hood's front-left top corner, with both grooves, the stops, the rib and the front ledge. It prints
  front face down, like the hood.
- `roof`: the hood's top right, with the rear locator's fin and arm and the right wall. It prints cut face down, with
  a 5 mm brim.
- `cradle`: the base's floor round the SEN66 cradle. It prints floor down.

Check:

1. Slide the real tongue (Qwiic plugged in) into the tongue piece from the open back, front edge first. It slides
   freely for about 13 mm, then needs a firm push for the last 1 mm, and stops on the stops. Turn the piece over
   and shake it: the tongue must stay put. Pull gently on the Qwiic cable (about 100 g): it must not move. Pull it out
   by hand: it comes, with a firm pull.
2. Look at the tongue: no part touched the ledges, the stops or the rib, and the rib's land left a flat mark on the
   right end.
3. Hold the real board upright, parts face toward the arm, and lower the roof piece over its top rear corner as the
   hood goes down. The arm's lead-in finds the parts face, and the arm slides down beside it, 0.15 mm off. The
   board's top end stops 0.15 mm above the arm's top. Check that no part, J2, J4 or a plug, touches the arm or the
   fin. The piece holds only the parts face: the base's back-wall guide holds the bare face, and it isn't in the test
   print, so the board can still move away from the arm here.
4. Drop the real SEN66 into the cradle piece from above, its port side under the low ribs. It goes in by hand and
   doesn't rock.

If the tongue is loose or won't go in, report it before changing anything. `tg_rib_i` (0.20) sets the interference.
Any value from 0.17 to 0.23 passes the tests: at 0.17 the hold is at least 2.1 N at worst and the push up to 18 N;
at 0.23, 2.9 N and up to 25 N. Each 0.01 changes the push by about 1 N. A tongue 0.1 mm wider than nominal pushes
harder, up to about 33 N at 0.20 with a hard print.

**Assembly** (what differs from revision 1's steps above):

5. Slide the tongue into the hood from the hood's open back, front edge first, its parts down, until it stops on its
   stops at the front wall. The back opening's frame covers the hood's left 6.75 mm, so the tongue can't go straight
   in: put it in about 5 mm right of its place, push it in until its front edge is about 28 mm in from the back face
   (just short of the grooves' mouths), slide it left against the left wall, then push it home. It needs a firm
   push for the last 1 mm (the crush rib). Then plug its Qwiic, if it isn't plugged yet.
7. Both of the board's top corners now find their locators as the hood goes down: the front one in the front
   locator's slot, the rear one against the rear locator's arm. Both have 0.5 mm lead-ins. If the hood stops short,
   lift it and straighten the board; don't force it.

**Opening:** as revision 1. The tongue comes off with the hood and stays put in its grooves; unplug the Qwiic at J4.
To take the tongue out of the hood, pull it straight back out of the grooves (about 11 N), holding the tongue, not
the cable.

**Print files** (revision 2; the joint test is unchanged):

| Project | Plate | Layers | Time | Avocado (g) | Clear (g) | Black (g) |
|---|---|---|---|---|---|---|
| `airq-mini-b-holders.p1s.gcode.3mf` | 1, tongue + roof (with a brim) + cradle pieces | 119 | 37 min | 8.13 | | |
| `airq-mini-b.p1s.gcode.3mf` | 1, hood + windows + labels | 226 | 2 h 3 min | 36.09 | 4.95 | 0.79 |
| | 2, L-base | 360 | 1 h 34 min | 15.94 | | |
| | together | | 3 h 37 min | 52.03 | 4.95 | 0.79 |

Times are Bambu Studio's estimates, each with its plate's start of about 6 min. Neither project has any support, and
the holder test shows no "floating vertical shell" in the preview. B's hood plate grew 0.79 g (the grooves and the rear
locator), and its base 0.19 g (the taller cradle). The joint test (`airq-mini-b-joint.p1s.gcode.3mf`) wasn't resliced:
its pieces didn't change. Print the holder test first, then the joint test if you haven't yet, then B.

### airq-mini-a revision 1 (hood and L-base)

The owner's revision of A (`docs/superpowers/specs/2026-12-20-mini-a-revision-design.md`, built to the print lessons
in `docs/superpowers/specs/2026-12-20-enclosure-lessons.md`). The look is still the low, wide soft block. The
construction is B's: a hood that comes down onto an L-shaped base, fastener-free and with no supports. Same boards,
SEN66 and tongue. Size 72.45 × 45.3 × 38.48 mm (W × D × H): 4 mm wider than the first build, for the button's flexure on the
front's flat, and deeper and taller for a down-angle USB-C plug.

![A revision 1, front](../docs/user-guide/img/study_a1.png)

| | |
|---|---|
| Exploded: the hood raised 40 mm off the base | ![A1 exploded](../docs/user-guide/img/study_a1_exploded.png) |
| Back: the plug well, the cable channel and notch, the outlet band, the seam | ![A1 back](../docs/user-guide/img/study_a1_back.png) |

The older `study_a*.png` and `study_ab.png` above show A as first built. The "Printing", "Assembly and taking apart"
and "Notes for the print" parts below also describe the first build of A.

**What it is** (all in `airq_mini_a.py`, on `hood_base`'s hood and L-base with plain plate fillets, r_plan 6, r_top 4):

- **Parts.** The hood (`shell`: front, top and side walls, a return frame round the back) with its two clear windows
  (`window_co2`, `window_pm`) and two black label inlays (`label_co2`, `label_pm`, flush in the front, 0.6 deep); the
  L-base (`base`: foot, floor, rim and the back wall, whose edges run in the hood's frame grooves).
- **The front is quiet.** Two horizontal windows over the LEDs, the CO2 and PM2.5 labels under them, the flexure
  button over SW1 and the light sensor's round hole. No vents on the front.
- **Hole bands** (2.2 mm holes in whole hex rows): the intake on the left wall, 51 open holes, about 194 mm², beside the
  SEN66's inlet end and the tongue; the outlet on the right wall and the base's back wall at the same rows, 86 open
  holes, about 327 mm². Holes facing a part close behind the wall are left blind.
- **The board is held by the base at all four corners.** Four corner guides on the floor (`_board_holding`), each
  with a ledge at 27.45 mm under the board's bare corner, side walls up to 31.2 mm and 1 mm lead-ins. A crush bump in
  each side wall presses the board's edge in the layer plane (interference 0.12 mm; `board_hold_specs`: the board
  pushes in with about 10 N, up to 27 N with a hard print, and holds about 3 N new, about 0.4 N at worst once PETG has
  relaxed, enough for the board's own weight). Two fins in the hood come down over the board's bare left corners,
  one from the front wall (FL) and one from the roof (RL, its front 45°), so the board can't lift once the hood is on.
- **The SEN66 stands in a tall cradle** on the floor: ribs 12 mm high at both ends of its connector face and at its
  two ends, low ribs (2.5 mm) behind its port face, under the inlets and the outlet. It drops in from above.
- **The tongue stands in two rigid grooves** at the left, grown from the floor, open at the top with 0.6 mm lead-ins, each
  with a crush rib (interference 0.15 mm; `tongue_hold_specs_a`: about 10 N to push it down, up to 14 N; it holds
  about 6.6 N new, 2.5 N at worst, at the tongue's nominal 1.6 mm). Nothing flexes. The tongue's thickness moves the
  ribs' bite one for one, and no rib in a rigid groove covers a PCB's ±0.16 mm (a thin tongue gets no grip, a thick
  one needs about 50 N). So measure the tongue first, with calipers on a bare strip. If it isn't 1.60 mm, set
  `tg_rib_i` to 0.15 + 1.60 − the measured thickness before printing the holder test.
- **USB-C with a down-angle plug.** J1's mouth is in a well in the base's back wall, deep enough that a down-angle plug
  stands inside the back face. Its cable turns down and runs in a channel down the back, between two lips, to a
  notch through the foot, so the case stands flat. A straight plug also fits but stands out of the back. The plug envelope (`shape_layout_a1.PLUG_A`)
  is a guess until a real cable is measured: from the plug's mouth, the head at most 12.5 wide and 12 long, at most
  3.5 above and 3.5 below the USB-C's centre line; the bend (the last 7.5 mm of the 12) at most 24 below the centre
  line; the cable at most ⌀4.5.
- **The slack bay** is the floor in front of the SEN66, 10 mm high under the board. The GH's spare (100 mm cable) and
  the Qwiic's (50 mm cable) lie there, off the board's underside.
- **The seam steps up round the plug.** The base's back wall rises beside and over J1's plug head (two posts a wall
  wide) and the hood's frame has the matching notch, so the plug's well is all in the base, open at the top.
- **Two locking snaps of different kinds**, low on the side walls behind the tongue, under the bands:
  - **Right: B's** (`hood_base.lock_snap`). A tab on the hood's wall flexes in past the catch on the base's rim and
    springs into its pocket. A pocket in the hood's back frame (`_lock_rooms`) keeps the frame off the tab's free end.
  - **Left: reversed** (`_left_snap`). J2's and J4's plugs, put in from the left before the hood goes on, stand where
    B's tab would come down. So the hood's left wall carries only a rigid catch (0.7 mm, its ramp 45°, a lead-in on
    the wall's bottom inside edge), and the spring is in the base: its rim and floor are cut free as a beam 10 mm long
    (a U-slit through the floor, the beam on the bed, bending in its layers). The pocket in the beam's face takes the
    catch; its lip is a bridge.
  - `left_snap_specs`: strain 1.22 % at full deflection (PETG's limit taken as 2 %), push about 14.3 N, hold about
    132 N. The right tab: strain 1.22 %, push about 14.8 N, hold 144 N. Both release with B's numbers: the blade
    pushed up its slot has to move the spring 0.56 mm to clear the 0.45 mm catch along its length, inside the 0.7 mm
    the catch's 45° face gives it (`release_specs`).
  - The beam bends away from the plugs (into the room between it and the board's RL guide); the check's flex probes
    keep that room free of every part, J2's and J4's plugs and the GH and Qwiic loops included.

**Holder test first.** `enclosure/print/airq-mini-a-holders.p1s.gcode.3mf` (exports
`enclosure/export/airq-mini-a-holders-{post,tongue,cradle,snap_base,snap_hood}.{3mf,step}`, design
`airq_mini_a_holders.py`), one plate, 33 minutes and 3.0 g, filament 1, no support. Five pieces cut from a full A built with A's own parameters and feature
functions:

- `post`: the board's rear-left corner guide, with its ledge, crush bump and lead-ins. Floor down.
- `tongue`: the floor with both tongue grooves and their crush ribs. Floor down.
- `cradle`: the SEN66 cradle's front-right corner at full rib height. Floor down.
- `snap_base`: the left snap's beam, with its root, slits, pocket and release face. Floor down.
- `snap_hood`: the strip of the hood's left wall with the rigid catch and the lead-in. Front face down, as the hood,
  with a 5 mm brim (it stands 8.2 mm on 2.5 × 9.5).

Check:

1. Press the real board's rear-left corner down into the post piece. It snaps past the bump with a firm push, sits on
   the ledge, and doesn't drop out when you turn the piece over and tap it.
2. Slide the real tongue (Qwiic plugged in) down into the tongue piece's grooves, parts side to the right. It goes
   down by hand to the floor, the last 2 mm with a firm push, stays when you turn the piece over, and comes out with a
   firm pull.
3. Drop the real SEN66 into the cradle piece. It goes down without force and doesn't rock.
4. Stand the snap hood strip on the snap base's narrow outer ledge, its catch toward the beam, and push it straight
   down. It clicks in with a firm push and doesn't pull up again. Push a 2–3 mm flat screwdriver up into the wide
   end of the slit under the beam, leaning it in toward the beam: its tip rides up the beam's sloped underside, the
   beam moves in and the strip lifts out. Pushed straight up along the slit's outer side, the blade misses the
   slope and meets the hood's edge. Look at the beam: no whitening at its root.

If a hold is too tight or too loose, report it before printing the case. `bp_rib_i` (0.12) sets the board's
interference, `tg_rib_i` (0.15, for a 1.60 mm tongue; see above) the tongue's, `lock_d` (0.45) both catches' depth.

**Assembly.** No part hangs on its cable at any step.

1. Plug the GH cable into the SEN66.
2. Drop the SEN66 into its cradle on the base's floor, ports to the back, inlet end left.
3. Plug the Qwiic cable into the tongue.
4. Slide the tongue down into its two grooves at the left, its light sensor to the front, until it stands on the floor.
5. Lay the board on its four corner guides, parts up, LEDs to the front: the front corners first, under their
   lead-ins, then press the rear corners down past the crush bumps until the board sits on all four ledges.
6. Plug the GH's free end into J2 and the Qwiic's into J4, from the left. Put the spare cable in the slack bay, low
   and off the board's underside.
7. Lower the hood straight down onto the base (the base's back wall runs in the hood's back grooves) until both snaps
   click. On the left the click is the base's beam giving.
8. Plug the down-angle USB-C through the back into J1, then press its cable into the channel down the back to the notch
   at the foot, so the case stands flat.

**Opening.**

1. Unplug the USB-C.
2. Free both snaps together. As on B, each catch springs back into its pocket as soon as its blade comes out, so the
   snaps can't be freed one at a time. Hold the case up, level, and push a 2–3 mm flat screwdriver up into each slot
   in the underside, both at once (two screwdrivers; a second person helps):
   - left: the wide end of the slit along the base's left edge, 29.4–32.6 mm from the front (1.3 × 3.2 mm). Push up
     and lean the blade in toward the case's middle: its tip rides up the beam's sloped underside and pushes the beam
     in off the catch;
   - right: B's slot, 4.6–5.8 mm in from the right edge, 32.5–35.7 mm from the front (1.2 × 3.2 mm): the blade pushes
     the hood's tab out of its pocket.

   While both are in, lift the hood a millimetre or two. Past the pockets the catches ride on the beam and on the pad,
   as they did on the way on, and the blades can come out.
3. Lift the hood straight off.
4. Unplug J2 and J4, lift the board out (rear corners first), pull the tongue up out of its grooves and lift the
   SEN66 out.

**Print files:**

| Project | Plate | Layers | Time | Avocado (g) | Clear (g) | Black (g) |
|---|---|---|---|---|---|---|
| `airq-mini-a-holders.p1s.gcode.3mf` | 1, post + tongue + cradle + snap base + snap hood (with a brim) pieces | 156 | 33 min | 2.96 | | |
| `airq-mini-a.p1s.gcode.3mf` | 1, hood + windows + labels | 226 | 1 h 52 min | 25.15 | 4.95 | 0.79 |
| | 2, L-base | 175 | 58 min | 15.38 | | |
| | together | | 2 h 50 min | 40.53 | 4.95 | 0.79 |

Times are Bambu Studio's estimates, each with its plate's start of about 6 min. Neither project has any support. The
hood plate prints on filaments 1, 2 and 3 (avocado, clear windows, black labels), the base and the holder test on
filament 1. Print the holder test first, then A. The builder's page is `docs/user-guide/sections/mini-a.md`.

**First-print checks:**

- Both snaps click without force and the case comes up when you lift it by the hood. On the left, the beam springs
  back and shows no whitening at its root. On the right, the tab stands free of its wall. Watch its root over the
  first open and close cycles: it is B's tab, whose arm stands vertical in the hood's face-down print, so it bends
  across the layers (the left beam bends within them).
- The board stays in with the hood off and the base turned over and tapped.
- The tongue stays in its grooves with the hood off, and its cable pull doesn't lift it.
- The USB-C plug you bought goes into J1 with the hood on, its cable lies in the channel, and the case stands flat.
- The windows are clear (not tinted green), the labels black, flush and crisp.
- Inside the hood's back right corner, the frame over the right tab's pocket printed clean (its roof is 37° from flat).

### Printing

This part describes A's first build. Its project has been replaced by revision 1's (see "airq-mini-a revision 1"
above, which has the print files, settings and times).

A sliced, ready-to-print Bambu Studio project for model A's first build on the P1S (0.4 nozzle, AMS) was in
`enclosure/print/`: `airq-mini-a.p1s.gcode.3mf`, on the textured PEI plate. B's project, `airq-mini-b.p1s.gcode.3mf`, is now revision 2
(see "airq-mini-b revision 1" and "airq-mini-b revision 2" above): the first build of B has no sliced project any more, nor does the one-plate
smooth-PEI project that held both. A's project has two plates:

- **Plate 1, the shell**, front face down, with `window_co2` and `window_pm` as parts of the same object,
  printed in place in their openings: shell on filament 1 (avocado PETG Matte), windows on filament 2 (clear
  PETG).
- **Plate 2, the base**, floor on the bed, filament 1.

To print:

1. Open the project in Bambu Studio (File > Open Project). It opens sliced; don't reslice unless you change
   something.
2. Use the textured PEI plate.
3. Load avocado PETG Matte and clear PETG in the AMS. In the print dialog, map the AMS slots: avocado to
   filament 1, clear to filament 2.
4. Print plate 1 (the shell), then plate 2 (the base).

| Model | Plate | Layers | Time | Avocado (g) | Clear (g) |
|---|---|---|---|---|---|
| A | 1, shell + windows | 205 | 2 h 3 min | 29.57 | 4.96 |
| A | 2, base | 150 | 34 min | 8.00 | |
| A | together | | 2 h 37 min | 37.57 | 4.96 |

Times are Bambu Studio's estimates, each with its plate's 6 min start (levelling and purge line). The grams
include the supports, the prime tower and the purge. A's project was sliced with Bambu Studio 02.06.00.51 and is not
resliced with B's (its own `--model a` reslices it).

- **Settings.** Bambu's `0.20mm Standard @BBL X1C` with 3 walls and 5 top and 5 bottom layers, tree supports
  from the build plate only with thick branches (5 mm, widening 10°), supports in avocado. The project lists what it changes from the system presets,
  so Bambu Studio shows them as changes on top of the parent presets.
- **Avocado preset.** In A's project, "Bambu PETG Matte (avocado)" is Bambu PETG Basic's profile, renamed and given
  the avocado colour (Bambu Studio 02.06 had no PETG Matte profile). The committed preset file is now built on Bambu's
  PETG Matte profile, as B revision 1's projects use it (`--model a` would reslice A with it). If you select another
  profile for filament 1 and reslice, set the flushing volumes back first (next item).
- **Colour changes.** The windows are 2.8 mm deep, so the clear prints only in the first 14 layers: about
  15 filament changes per shell, about 4.1 g of clear and 1.9 g of avocado purged, and a prime tower of
  1.3 g. The flush volumes are set, not computed: 450 mm³ from avocado to clear and 200 mm³ back (flush
  multiplier 1). Every window layer is seen through the whole window, so the flush into the clear is set
  above what Bambu Studio's colour formula would give (an estimate, not read from Bambu Studio: about 350
  to 390 and 170).
  - **After switching a filament profile** (or a filament's colour), Bambu Studio may recompute the flushing
    volumes from the colours. Open Flushing volumes, set avocado to clear back to 450 and clear to avocado
    back to 200, then reslice.
  - If the windows still come out tinted green, raise avocado-to-clear under Flushing volumes and reslice.
- **Bed temperature warning.** Bambu Studio 02.06 warns that the textured plate's 70 °C (PETG Basic's own
  setting) is above the filament's softening temperature. This is Bambu's usual PETG warning: print
  with the door open or the top glass off, as Bambu advises for PETG.
- **Supports (plate 1 only).** These are tree supports. They stand on the bed beyond the shell's open
  bottom, reach in through it, and hold up the rear wall (the ceiling when face down) and A's H1 clamp rib.
  They come out through the open bottom: 8.2 g. Blockers keep supports out of the first 2.2 mm of the front
  wall (the windows, labels and button).
- **A's H2 clamp rib needs no support.** It stands over the button, where no tree reaches, so its front
  is a 45° chamfer from the roof down to its stop, which starts on H2's centre line and passes over SW1.

To slice again, for example after a geometry change, run `python enclosure/print/slice_shape_study.py`. It needs
Bambu Studio, writes the process and filament presets the projects use next to them, and slices B revision 2, its
holder test and its joint test (`--model b`, `--model b-holders`, `--model b-joint`; `--model a` reslices A's
project, which nothing else does). B's projects were sliced with Bambu Studio 02.09.02.65, and the script is written
for that version: its two slicing stages and the patch that lists the changed settings work round the CLI. On
another version the script prints a warning; check its result in Bambu Studio before printing.
`tests/enclosure/test_shape_study_slice.py` checks the committed projects: the windows on filament 2 and B's labels
on filament 3, the filaments per plate, the textured plate, no support in B's projects, the joint test's plates and
brim, the listed changes (the calibrated values among them) and the flush. It also slices all four into a temporary
folder and checks the same things there; that part is skipped without Bambu Studio or with a version other than
02.09.02.65. The presets (`shape_study.process.json` for A, `shape_study_b1.process.json` for every B project,
`avocado_petg_matte.filament.json`, `clear_petg.filament.json`, `black_petg_matte.filament.json`,
`p1s_0.4.machine.json`) can be imported into Bambu Studio with File > Import > Import Configs.

### Assembly and taking apart

**airq-mini-a, first build** (revision 1's steps are in "airq-mini-a revision 1" above; the board lies flat over the
SEN66 and the tongue, so everything under it goes in first)

1. Seat the SEN66 on the base floor and plug the GH cable into it.
2. Plug the Qwiic into the tongue, then drop the tongue into its channel at the left.
3. Lay both cables on their routes: the GH runs up beside the SEN66's plug, left over the tongue and under where the
   board will be, then up the left side to J2; the Qwiic runs up the left of the tongue to J4.
   - Their spare length goes in the slack bay: about 28 mm of GH (100 mm cable, 72 mm route) and about 9 mm of
     Qwiic (50 mm cable, 41 mm route).
   - The bay is the floor in front of the SEN66, between the base's front tab and the cradle's front ribs. It
     runs from the SEN66's left end to H2's standoff and is 10 mm high.
   - Keep the loops in it: under 10 mm, out of the tongue's passage at the left, and off the board's underside.
4. Set the board on the H2 pin, over the SEN66 (its H1 corner may rest on the SEN66's top, a 0.2 gap: support, not a
   defect).
5. Plug J2 and J4 from the left; that side is open while the shell is off.
6. Lower the shell straight down onto the base: its H1 clamp rib and the tongue's tip rib find the board and the
   tongue, and the base's front and rear tabs click into the shell's grooves.
7. To take it apart, pull the shell straight up and off, unplug J2 and J4, then lift the board. Then lift the
   tongue out of its channel with its Qwiic still in it, unplug the GH from the SEN66, and lift the SEN66 out of its
   cradle.

**airq-mini-b**

1. Seat the SEN66 in the base and plug the GH cable into it first. Once the board is in, its bare face is only
   about 3.6 mm from the SEN66's plug, which is too little room to plug it.
2. Drop the board into its base slots: its front and rear edges go into the vertical rib slots, below the
   components.
3. Plug the GH's other end into J2. Its spare, about 37 mm (100 mm cable, 63 mm route), goes in the slack bay
   above the board.
   - The bay sits on the board's top end, round J2's and J4's plugs, so the loops lie on the board's top edge.
   - Let them rest there; don't push them down onto it. The spec says the cables must not press on the boards.
4. Clip the tongue into the shell (tilt it about 7.6° under the hook) and plug its Qwiic.
5. Hold the shell over the base and plug the Qwiic's other end into J4 from the side. Its spare, about 47 mm (100 mm
   cable, 53 mm route), goes in the slack bay with the GH's loop, resting the same way. Then lower the shell until
   the side tabs click.
6. To take it apart, pull the shell straight up and off; the tongue comes with it. Unplug the Qwiic at J4, or
   support the tongue: its clip is weakest in +x.

### Notes for the print

The notes on A here are about its first build.

- A's USB opening reaches into the rear top fillet, with 1.22 mm of top wall over the plug pocket.
- A's left intake looks onto the tongue. 20 of its 48 holes face the tongue's bare back, 2.5 mm behind the wall (the
  HDC3022 on its other face sits in the intake air), and 3 more are shaded by the Qwiic riser: 23 of 48 in all. Two more face the end of the tongue's tip rib, 0.5 mm off the
  wall. The rib grows from the front wall, clear of the hole cuts.
- B's button is a flexure in the front wall with a sealed shroud behind its slot (1.63 mm² of leak), because SW1
  sits below the 10 mm line. In both, `flex_over` is 0.04: judge the button's feel on the print.
- Snap strain is 0.68 % in both models. The release force is about 27 N for the two tabs together (pulled at
  once), the same in A and B. B's tongue clip is 1.64 %, pushed in with about 3.5 N; cycle it only when servicing
  the tongue.
- B's snap sits toward the rear, which blocks 0.78 % of the SEN66's outlet.
- 7 of B's 43 intake holes sit in front of the tongue. It lies across the 8 × 4 field, 61.5 to 66.1 mm up, its
  front edge 0.2 mm behind the front wall's inner face. 3 of the 7 face the PCB's edge and 4 the space its parts
  take under it.

### First-print checks

A revision 1's checks are in its own section above.

- B's locking tabs flex free of their side walls. Each tab stands 1.02 mm off the inside of its wall (`lock_gap`):
  check that neither fused to the wall and both still spring.
- The board doesn't rock at A's H2. Since the rib's front became a 45° chamfer, the H2 clamp rib's stop (the
  face over the board) is only 1.5 mm long: the rear half of the 3 mm square, from H2's centre line back. On the
  first assembly, shake the closed unit gently: the board must not rattle.
- B's front locator takes the board's top end. With the board standing in the base, the hood goes down onto it and
  both snaps click without force. Check the two prongs' lead-ins came out clean (no strings in the slot).

### Owner's comparison checklist

Print both, run both on the shelf, and note which wins on each line.

| Check | A | B |
|---|---|---|
| Shelf look: next to the other things on the shelf | | |
| Size: right for the spot | | |
| Lights from across the room: even, CO₂ and PM2.5 distinct, colours true through the clear | | |
| Button feel (`flex_over` 0.04) | | |
| Assembly ease: cables, board, shell | | |
| Snap after 20 open and close cycles: still holds, no whitening | | |
| Wi-Fi RSSI on the shelf (A's antenna strip is 1.80 mm from the SEN66, B's 10.65) | | |

## Sources

Every dimension comes from these documents; none of them is committed (R5).

| Part | Document | Where |
|---|---|---|
| SEN66 outline, ports | Sensirion, *SEN6x – Datasheet*, Version 1.0, October 2026 (read from the copy Digi-Key hosts; sensirion.com refused automated reads) | §5.1 "Package Outline", Figure 8, p. 56: 55.2 +0.2/−0.4 × 25.6 +0.1/−0.2 × 21.3 ±0.5; block 19.3 ±0.3; plinth inset 1.2; corner radii R2.8 (2×) and R4.3 (2×); square 3.2/10.2 × 2.8/9.8 (±0.1); ⌀6 ±0.2 at (6.7, 18.2); ⌀20.5 ±0.3 at (42.4 ±0.3, 12.8 ±0.2). Connector on the far face: §3, Table 16, and §5.2, Figure 9, p. 57 |
| SEN66 inlet/outlet roles | Sensirion, *SEN6x – Mechanical Design and Assembly Guidelines*, Version 0.9, December 2024 (LaskaKit's copy) | §1, Figure 1 "SEN6x package overview", p. 2: the square and round openings are the inlets, the fan grille the outlet; Figure 11, p. 10 (keep-clear areas) |
| SEN66 minimum opening areas | Same guide, Version 0.92 (January 2026) / 1.01 (July 2026), §2.1 "Coupling to Ambient" | A_in ≥ 56 mm², A_out ≥ 148 mm²: seen only in search snippets, to confirm |
| E-paper tail | GoodDisplay, *GDEY029T94 Product Specifications*, Rev 1.0 (2021/03/15), §4 "Mechanical Drawing of EPD module", p. 7 | Read into `hardware/interface.yaml` `mechanical.main.fpc.panel_tail` (Plan 2) and read from there: 14.40, 12.50, offset 0.60, root 15.31 from 11.98, gaps 10.97/10.42, contacts 24 × 0.5 × 3.66, stiffener 6.20 |
| E-paper outline, active area, thicknesses | Waveshare, *2.9inch e-Paper V2 Specification*, Rev 2.1 (2020/02/10), the same GoodDisplay panel and drawing | §1.3 "Mechanical Specifications", p. 4: 36.7 × 79.0 × 1.2 (T). §1.4 drawing, p. 5: 79.00 × 36.70; A.A 66.90 × 29.06, 3.00 from the far end, 3.82 from each long edge; V.A 67.50 × 29.66 (2.70, 3.52); narrow part 9.56; side view: panel 1.1 ±0.1, FPC 0.10 ±0.03, 0.3 ±0.03 at the stiffener; FPC 0.6 above the back (scaled) |
| E-paper thickness, active area | GoodDisplay product page GDEY029T94 (good-display.com/product/389.html, read 2026-11-26) | "79x36.7x1.2", active area "66.896x29.056" |
| E-paper hatched block | GoodDisplay drawing as above, scaled (`hardware/README.md`, "E-ink FPC fit (airQ)") | ≈4.6 past the outline, ≈2.3–7.4 from the pin-1 edge |
| SFA40 breakout board | SparkFun, *Formaldehyde Sensor - SFA40 (Qwiic)*, SEN-31669: product page "Board Dimensions" drawing and its KiCad layout, github.com/sparkfun/SparkFun_Qwiic_Formaldehyde_Sensor_SFA40, `Hardware/…SFA40.kicad_pcb` at commit 181b793 (2026-09-22) | 25.4 × 25.4 × 1.6; holes ⌀3.1 at 2.54 from the edges; U3 at the centre, turned 90°; J1/J2 at x 20.64/4.76, y 12.70 (KiCad, from the top-left corner) |
| SFA40 sensor and opening | Sensirion, *SFA40 Datasheet*, Version 1.1, April 2026 | §4.2 "Package Outline", Figure 6, p. 14: PCB 13 ±0.3 × 10 ±0.3 × 0.8 ±0.2; cap 10.05 × 8.45 × 1.59 ±0.2; opening 7.2 ±0.3 × 3.8 ±0.3, 4.15 ±0.3 from the PCB edge on the marking side. Pin 1: §2.6, Figure 2 |
| Qwiic connector body | This repository: `interface.yaml` `mechanical.main.j_qwiic_tongue.body` (6.0 × 4.95, 2.9 high) and `hardware/kicad/lib/README.md` fix 12 | The same JST SM04B-SRSS-TB part |
| FPC adapter | None: the owner's description (R6), about 20 × 12 mm with a ZIF at each end; ZIF size as J7 (`interface.yaml` `mechanical.main.fpc`) | All to confirm |
| Boards | `hardware/step/airq-main.step`, `airq-tongue.step` (Plan 2) | Frames: `interface.yaml` `mechanical.*.step` |
| SW1 stand-in (flexure coupon) | This repository: `interface.yaml` `mechanical.main.button` (Alps SKRTLAE010: side push, actuator 2.0 wide, tip 0.24 beyond the edge, centre 1.7 above the board top; the comment gives the body, 4.5 x 3.4, 3.3 high), with 0.2 mm travel and 1.6 N from the same comment | The actuator's height (1.0) is a guess |
| SK6812SIDE (light-guide coupon) | Ruling R20 and `interface.yaml` `mechanical.main.leds` (light centre 1.0 above the board) | Body 4.0 x 1.6 x 2.0, light face 4.0 x 2.0 |

## To confirm

These values are parameters, so a correction is a parameter change and a rebuild. The owner's test
print ("Print and assembly guide (airQ)", section 6) is what settles most of them.

**Owner decisions and items**

- **Envelope (R22).** The airQ is 95 × 55 × 51, not the plan's 48: the 15 mm lip that carries the
  intake slots needs it. The pure single slope would be 95 × 63.5 × 50.
- **Rear screw (R29).** One M2 screw head shows on the back (a felt dot could cover it).
- **Tongue Qwiic (R30).** J3 cannot take a plug in the airQ, so the tongue chains through the SFA40
  breakout's second Qwiic socket to J4. Confirm the chosen breakout has two sockets.
- **FFC (R49).** A custom 73 mm ± 1 mm, 24-pin 0.5 mm, Type A, foldable FFC. **Order it only after the coupons**, once
  `test_ffc_route_length_and_service_lift` passes with the coupon values (R57): 73 mm fits for `clr_remove` 0.16–0.30;
  outside that, set `ffc_len` inside the window the test prints ("Coupon results", step 4).
- **Light-guide print.** Its orientation (the guide proposes its +x end; also try it entry-plane down on a smooth plate, report brightness) and the evenness of the
  30 mm line, as under "The light guide" below.
- **`gap_stop`.** The 1.3 mm foam strip sits in a 1.7 mm gap between the D1 and D2 feet, 0.2 clear
  of each: a touch kills the total internal reflection there. Check its placement on the print.
- **Mask light.** About 2 % of D3's and D4's light passes `led_mask`'s edges into the case.
- **Shell glow (R50).** About 95 % of D1's and D2's light leaves the bare guide into the case, not
  through the exit. The warm-white shell may glow round the line: look at it on the first print.
- **R13 margin (thin).** No line from the guide or the LEDs reaches U4 at the nominal place. At U4
  port offsets of ±0.25–0.5 mm, 1–4 samples get through. At `clr_remove` 0.21 or more, one sample
  gets through behind `gap_stop`, through the guide's entry gap ("Coupon results", supported
  window per rule). Check U4's place on the board and the coupons' `clr_remove` before the build.
  The cure, if needed, is to deepen `gap_stop` toward the board's edge.
- **Adapter holder (R41 M4).** It is a single arm over the adapter's upper edge, with nothing under
  its lower edge. Check that it holds the adapter flat when the FFC is plugged.
- **Dot height (R41 M5, a look item).** The orange dot sits 69 % up the face (on SW1's push axis).
  The mockup has it at 79 %.
- **Pad lead-in (B4, final review I2).** The seat's 45° lead-in meets the pad's free face for modules
  up to 21.37 deep. A 21.8 module's pad meets the seat's top first. Check on the first build that
  the pad goes down without snagging.
- **Left boss-pocket lap and zone-seal lead-in (3a; first-print checks).** At the left boss pocket
  the zone wall's lap is lost: a 0.7 mm² labyrinth is left. The zone-seal foam has no lead-in at the
  lip's top, so the shell's way down could catch its top edge. Look at both on the first print, and
  test with smoke at the intake while the SEN66 runs.
- **Mini rib glow (Task 4b).** About 90 % of the mini's light leaves the guides into their pockets,
  so the warm-white ribs and the band's edges may glow. Look at it on the first print.
- **Licence and repo size (R19).** `enclosure/` is CC-BY-SA 4.0; the STEP wrappers are 3.6 + 0.5 = 4.1 MB together.
- **Mini.**
  - Envelope 69.5 × 50 × 42 (the owner's decision of 2026-11-27).
  - Lip 18.0, a look item.
  - R12 10.35 mm: an RSSI check on the prototype.
  - Outlet grille 498 mm² against 660.1: R18, confirm with Sensirion's guide.
  - The VEML7700 sees its window about 30° off-axis: calibrate lux on the prototype. Its line runs about 30°
    down and meets the desk about 26 mm in front of the lip, so the sensor reads that patch of desk, which the
    band partly lights (review M8): calibrate with the LEDs on and off, and consider blanking the LEDs during
    the sensor's integration (a firmware option).
  - The H2 screw takes 1.4 mm of thread in the zone wall: **M2 × 3 only** (an M2 × 4 or the airQ's M2 × 6 reaches
    the SEN66's housing, review M6); check the hold on the print. It is in the guide's list (section 3).
  - The first print's orientations (Task 5b, "Print and assembly guide (airQ mini)" section 6): the light guides
    exit face down (also try entry face down and on the end), the zone wall on its slanted face, `gasket_in` on
    its side, the shell's shallow ceilings (side-wall ends, boss notches) without support.
  - The tongue's Qwiic and SEN66 cable sizes: see "airQ mini enclosure".
  - The SEN66 cable's route is about 85 mm (its plug, along the floor in front of the module, up the passage's
    front, over the tongue, up the drawer to J2): its slack has no recorded place and must stay out of the
    R25-tight passage and throat; choose the cable length to fit (review M9).
  - The tongue's T/RH sensor (HDC3022 since 2026-11-29, 2.5 × 2.5 × 1.25 mm, was the SHT45) faces the SEN66's inlet end about 2.8 mm away: check on the prototype that the module's
    warmth does not bias it (review M9).
  - The zone wall's hold-down pads touch its top at contact (review I1): check with a feeler at the first print
    that the pads bear and the laps (rail fronts, boss-pocket rises, plenum plate, the right rail and the rear-wall
    rib, where the plate model lifts most) stay shut, and that the shell sits on its floor with the screws loose
    (the pads' interference side: sand them if not); the top seal's foam is soft (≤ 30 kPa at 25 %, to confirm
    with the foam bought).
  - The CO₂ label's 4.0 mm subscript (strokes about 0.54) is under the coupon's 5 mm finding: check it reads at
    the first print (review M7).
  - The band's end ribs and the gap's edges are 1.2 of warm-white (the coupon needed 2.0): at 2.0 the gap's dark
    middle is 2.8 of 6.8; look at the first print (review M5).

**FFC and adapter (3b)**

- The adapter: a 24-pin 0.5 mm FPC adapter with both ZIFs on the panel side, pins 1:1 (straight through) and its
  size (placeholder 12 × 20; the FFC ZIF's slot level, 1.0 above the board). A crossed or opposite-side adapter flips
  the contact-side outcome.
- The FFC: 24-pin 0.5 mm, 73 mm, Type A (contacts on the same side at both ends), 12.5 wide, 0.3 thick, 3.5 inserted
  (hardware/README.md:167, :176); a custom length: confirm a vendor makes 73 mm at ±1 mm (the jog takes 70.8 … 75.1 mm
  at 3.5 inserted, 72 … 74 at 3.0 … 4.0, with about 0.1 mm to spare at the extreme corners: 70 and 60 are too short, 80
  and 100 leave 5 and 25 mm of slack with no room for a bow);
  choose an FFC whose datasheet allows folding (three 45° direction-change folds, made once over a jig), or a
  factory-folded one; and check continuity of all 24 conductors on the prototype after the folds, before power.
- **Owner ordering item (R49, R57):** after the coupons ("Coupon results", step 4), order the FFC as a custom length,
  73 mm ±1 mm at the default clearances (24-pin, 0.5 mm pitch, Type A, 0.3 thick, foldable), from a vendor that makes
  custom lengths; no stock length fits the route. The jog's window of nominal lengths is 72.81–73.14 at the defaults and
  moves with `clr_remove` (`airq_face.ffc_len_window`). If the vendor's tolerance is wider
  than ±1 mm, or the insertion differs from 3.0 … 4.0, re-check the fit (`ffc_len`, `ffc_len_tol`, `ffc_insert_tol`;
  `test_ffc_route_length_and_service_lift`).
- The light guide (R48): print it and look. The 3-D trace (`airq_check.guide_delivery`, every face bare) gives D1 4.3 %
  and D2 4.0 % of their emission at the exit (4.0 / 3.7 % with the adhesive pad over the bar's front), but lights only
  x −10.1 … 10.3 of the 30 mm line (x −13.35 … 16.65; the middle 90 % of the light falls in x −6.1 … 7.1). The ends,
  x −13.2 … −10.1 and 10.3 … 16.5 (about 9 mm), get no direct light and will look dim. Owner print/look item: keep the
  30 mm slot (the plan; a rough facet or a diffuser strip may spread the light) or shorten the visible slot to the lit
  span (about 20 mm, x −10 … 10.5). Also the tongue's fit in its slot (0.15 a side), the facets' print quality and the
  0.2 adhesive pad.
- Deferred to the prototype: how the shell is lifted with the FFC in (layer D curls about 7.5 mm at a 12–15 mm lift; creases
  1 and 2 must not re-flex); whether the adapter's ZIF can be reached at that lift; the stack of `flex_gap` against the
  y tolerances (a negative stack holds SW1 closed, the stop being the switch); SW1's stem protrusion against the 2.4 mm
  rod landing on the body; where the fold jig puts the three folds.
- The button: a coupon of the face-down flexure with the rod at 30° (not yet made); the rod's end bottoms on SW1's body
  0.04 after the switch has bottomed.

**SEN66**

- The minimum opening areas, 56 and 148 mm² (search snippets only).
- The connector position on the connector face (Figure 9 is not dimensioned).
- The side recesses: not modelled, so the body is their envelope.

**E-paper**

- The thickness: 1.2 is the specification's figure, but the side view gives 1.1 ±0.1. The plan
  says 1.0.
- The FPC height above the panel back (`tail_z`, 0.6, scaled from the side view).
- The hatched block: its position, and its thickness, which is taken as the panel's.
- The folded tail's `fold_out` (0.5) and `fold_r` (1.0). Check both on a real panel and adapter.

**airQ cables and plugs** (the check design's keep-outs are envelopes)

- The SEN66's connector: its place on the connector face (x 17–29 from the inlet end, scaled) and
  its mating direction. The keep-out takes a plug 5 mm out of the face with its cable bending down.
- The plugs' sizes (JST GH 6-pin, JST SH Qwiic) and the cables' diameters (`cable_gh_d` 3.0,
  `cable_qw_d` 2.4). The SFA40's rear plug has about 3.0 mm before the pocket's rear wall.
- J3 (the tongue's Qwiic on the main board) cannot take a plug in the airQ: the panel and the
  light guide stand in its path. The tongue chains through the SFA40 to J4 instead (owner item; a
  PCB change could move J3).
- The plug envelopes (`qw_plug_w` × `qw_plug_t` 6.0 × 2.95, `gh_plug_w` × `gh_plug_t`
  10.75 × 4.25) are the receptacle bodies' sections from `interface.yaml`, taken as upper bounds.
  The lid's hole is sized from them.

**airQ SEN66 hold (fix round 2)**

- The pad's foam (`sen66_pad`, 3.2 free, 10 × 10). It must give at least 4.7 N (47 kPa) at 26 %
  compression and at most 15 N (150 kPa) at 60 %, so its force may rise at most 3.2× in between.
  For example, a medium microcellular PU foam with adhesive: check its compression-force curve.
  Check it on the first build: the module must not move when pressed toward the front.
- The ring is a hard stop of TPU 95A at 0.05–0.15 MPa, so it closes little of the print's
  waviness. Check the first print for leaks from the outlet into the space beside the ring, for
  example with smoke at the outlet grille while the SEN66 runs.
- TPU 95A's modulus (26–50 MPa assumed) sets the wiper's push (0.28–0.54 N).
- The seals' foam (`zone_seal` 1.6, `sen66_top_seal` 0.6): closed-cell, black, adhesive-backed,
  30–100 kPa at 25 %.
- The SFA40's screws: M2 × 6 self-tapping pan head (head 1.6) from below, into 1.7 pilots in the
  lid's posts. The felt feet: at least 2.0 thick.

**SFA40**

- Which way the opening is offset (1.05 mm toward J2). This is derived by matching the
  datasheet's pin-1 corner to SparkFun's pad 1.
- The Qwiic mating faces, 0.52 mm inside the board edges. This is derived from SparkFun's pads
  and the JST body.

**FPC adapter**

- Every size (placeholder).

**Coupons**

- The M2 insert hole sizes (3.1 / 3.2 / 3.3 mm, 4.0 deep) and boss (6.0 mm): confirm with the
  owner's inserts. The test is the coupon.
- The SW1 actuator's height (`sw_act_h`, 1.0) and the body size (4.5 x 3.4 x 3.3, from the
  `interface.yaml` comment: the STEP part is named L4.6-W3.4-H3.4).
- The beam stiffness: a 1.0 x 4.9 x 12 mm PETG cantilever is about 0.3 N at the 0.30 mm stop (E
  about 1.5 GPa, an estimate). The print decides `flex_t`.
- The hard stop's 0.30 mm gap, and `flex_gap` 0.10, are at the limit of what a 0.4 mm nozzle
  resolves, so judge them by the stop engaging, not by measuring.

**Main board**

- The STEP model's button actuator reaches y −30.33, but `interface.yaml` (Alps drawing) gives
  −30.24. That is 0.09 mm, within the 0.1 tolerance.
