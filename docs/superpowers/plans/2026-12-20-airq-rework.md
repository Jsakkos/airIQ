# airQ fastener-free rework Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the airQ with the e-ink screen the only airQ build: fastener-free, printable with no support, every part
held by the base, in mini B's form language. Retire `airq` (screwed), `airq-mini` and `airq-mini-snap`. Deliver the
check, renders, a sliced Bambu project, a joint test and the builder's guide.

**Architecture:** `enclosure/src/airq.py` keeps building the airQ, now fastener-free only, under the design name `airq`.
Unchanged geometry keeps coming from `enclosure_common` and `airq_face`, whose functions `airq_mini.build()` also calls
and which therefore must not change what they emit. New or changed geometry goes into new functions: `airq.py` for the
body, `airq_hold.py` for the joints and holders, `airq_form.py` for the rounds, bands and USB route. A pure-Python
mesh checker, `print_rules.py`, reads the exported 3MFs (already in print orientation) and fails on any unsupported
overhang that `PRINT_BRIDGES` doesn't name. `airq_check` runs on the new design. A small generator, `airq_joint.py`,
builds the joint test.

**Tech Stack:** Python 3 (uv), PyYAML, pytest, SolidCraft CLI 0.51.2, pyvista (renders), Bambu Studio 02.09 CLI.

**Spec:** `docs/superpowers/specs/2026-12-20-airq-rework-design.md` (binding: `docs/superpowers/specs/2026-12-20-enclosure-lessons.md`)

## Global Constraints

- **Mini A and B don't change.** No edits to `airq_mini_a.py`, `airq_mini_b.py`, `airq_mini_b_joint.py`, `shape_study*.py`, `hood_base.py`, `shape_layout*.py` or their tests. The baseline builds of `airq-mini-a`, `airq-mini-b` and `airq-mini-b-joint` (made 2026-12-20, copied to the session scratchpad `ab-baseline/`) reproduce the committed files exactly; at the end, `git diff --stat` shows no change to `enclosure/airq-mini-a.sc`, `airq-mini-b*.sc`, `export/airq-mini-a-*`, `export/airq-mini-b*` or `print/airq-mini-*`, and a fresh build compares equal (`encbuild.same_contents` for `.sc`, bytes for exports).
- **Kept importable and unchanged in what they return:** `snapfit` (every public name), `airq_check.run_commands`, `_volume`, `_near`, `airq_mini.build()` (values), `airq_mini_check.placements()`, and every `enclosure_common` / `airq_face` / `airq_mini_face` / `layout_study` function `airq_mini.build()` calls, with their default arguments.
- **No support.** Every downward face in a part's print orientation is ≥ 45° from horizontal, or lies in a bridge named in `airq.PRINT_BRIDGES` (span expression ≤ 10 mm, held at both ends), or rests on the plate. `airq.PRINT_UNSLOPED == {}`.
- **Print orientations:** `shell` (+ `dot`) `turns [("x", 120)]` (the 30° face down); `base` `turns []`; `zone_wall` and `light_guide` and any black stop part as chosen in Tasks 5 and 7.
- **Springs:** every spring is in `airq.SPRINGS` as `{name: {"part", "axis", "deflect", "t", "L", "delta"}}`; its beam's axis, turned into its part's print orientation, has a z component ≤ 0.01; strain `1.5 t delta / L²` ≤ `snapfit.STRAIN_MAX` (0.02).
- **Fits** (`clearances.py`): `clr_align` 0.15, `clr_remove` 0.20, `clr_snap` 0.25, `wall` 1.8; next to a hole field `clr_holes = clr_remove + 0.5`.
- **Form:** `r_plan` 6.0, `r_top` 4.0, `r_crease` 4.0 (the face/top edge); plate-side rounds end in a 45° facet `plate_facet` 0.5 high; no chamfer on any visible edge.
- **Holes:** ⌀2.2 (`hole_d`); intake and exhaust on a 3.5 hex pitch (`hole_pitch`); outlet on a 3.0 hex pitch (`out_hole_pitch`); whole rows, centred on their flats, flats only; blind holes keep a 0.6 skin (`blind_skin`). Intake ≥ 154.5 mm² of open holes; outlet target 660.1 mm² (a shortfall is reported, and must stay ≥ 296); lowest hole edge ≥ `grille_min_z` (10); intake (front, right) and outlet (rear) ≥ 20 mm apart.
- **Snaps:** each holds ≥ 20 N; catch face square; released through a closed pocket in the base's underside by a 2–3 mm flat screwdriver.
- **USB-C:** up/down-angle plug pointing down. Envelope from J1's mouth on its axis: `plug_w` 12.5 (x), `plug_out` 11.0 (y), `plug_up` 4.0 above and `plug_down` 22.0 below the axis (z), `cable_d` 4.5; to confirm against the cable bought. The straight overmold `usb_plug_w` 12.5 × `usb_plug_h` 7.0 also passes.
- **Kept bought items:** the panel's 0.1 tape and the guide's 0.2 adhesive pad (`gd_pad`). Gone: every screw, insert, foam piece and TPU part, and the SFA40.
- **Colours:** shell and base avocado PETG Matte; zone wall, `dot` and the light stops matte black PETG; light guide clear PETG.
- **Generator rules:** every size a `Script.param` with a source comment; features, sketches and bodies named; sketches end at dof 0.
- **Commands:** tests `uv run --with pytest --with pyyaml pytest tests/enclosure/<file> -v`; build `uv run --with pyyaml python enclosure/build.py <design>`; one heavy SolidCraft process at a time, free memory checked first (`Get-CimInstance Win32_OperatingSystem`).
- **Commits** end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Never bare `git stash`.
- **Files not to edit:** `docs/user-guide/airq-v3-user-guide.html`, `docs/shopping-list.md`; in `enclosure/README.md` only the airQ's sections and the retired builds' sections.

## Review Focus

- **The board lifts when the base is tipped over or shaken before the hood is on.** A front hook whose hold face is sloped can let the board climb out. Its hold face must be square (a bridge) or slope back toward the board, and its engagement ≥ 0.5 mm over the board's top at the board's 0.45 bow. → Task 4, `test_board_front_hook_holds_at_bow`.
- **The hood lifts far enough to rip the FFC.** Opening frees the snaps, and the hood can then come off fast. The opening steps must say "lift ≤ 12 mm, then release the FFC's ZIF", and the check's service-lift test stays green. → Task 9, `test_ffc_route_length_and_service_lift` kept, and Task 12's guide text.
- **The release pocket breaks the 10 mm rule or opens into the sensor zone.** Each release pocket is closed except to the underside and the catch, and nothing of it joins the air paths. → Task 6, `test_release_pockets_are_closed`.
- **The angled plug doesn't fit, or a straight cable can't reach J1.** The well comes from the plug parameters, so a measured cable is a one-line change, and the straight overmold still passes. → Task 8, `test_usb_well_from_plug_params` and `test_straight_plug_reaches_j1`.
- **Unsealed inlets breathe the SEN66's own outlet air.** The collar and the baffle are rigid with small gaps; the check reports each leak path's section so the first print can be judged. → Task 4, `test_outlet_collar_and_inlet_baffle_gaps`, and Task 9's `leak_paths` report.

---

### Task 1: Guard mini A/B, retire the old builds

**Files:**
- Create: `tests/enclosure/test_shape_study_golden.py`
- Modify: `enclosure/src/encbuild.py` (`DESIGNS`), `enclosure/src/airq_mini.py`, `airq_mini_check.py`, `airq_mini_face.py` (docstrings only), `enclosure/src/assembly_view.py`
- Delete: `enclosure/src/airq_snap.py`, `airq_mini_snap.py`, `sht_site_study.py`; `enclosure/airq-mini.sc`, `airq-snap.sc`, `airq-mini-snap.sc`; `enclosure/export/airq-mini-{shell,base_plate,zone_wall,gasket_*,grommet_*,light_guide_*,orange_dot,release_key}*`, `export/airq-snap-*`, `export/airq-mini-snap-*`; `tests/enclosure/test_airq_mini.py`, `test_airq_mini_check.py`, `test_airq_mini_exports.py`, `test_sht_site_study.py`
- Modify: `tests/enclosure/test_snapfit.py`, `test_enclosure_generators.py`, `test_airq_exports.py`

**Interfaces:**
- Produces: `encbuild.DESIGNS` without `airq-mini`, `airq-snap`, `airq-mini-snap`; `airq` still maps to `airq` (Task 2 changes what it builds).

- [ ] **Step 1: Write the golden test** `test_shape_study_golden.py`:
  - `test_scripts_unchanged`: for each of `airq_mini_a`, `airq_mini_b`, `airq_mini_b_joint`, `sha256(json.dumps(mod.build().to_dict(), sort_keys=True))` equals the hash computed now (before any other edit) and written into the file as constants.
  - `test_mini_layout_sources_unchanged`: `shape_layout._mini()` and `shape_layout._mini_rots()`, `json.dumps(..., sort_keys=True, default=str)`, hash equal to today's.
- [ ] **Step 2: Run it** — Expected: PASS (it pins today).
- [ ] **Step 3: Retire.** Remove the three designs from `DESIGNS`; delete the files listed. In `test_snapfit.py` keep only the cases that use no retired design: `test_beam_formulas`, `test_deflection_along_a_cantilever`, and the `script_hash` helper if still used; delete `MODS`, `SNAP`, `DESIGNS` and every test parametrised over them. In `test_enclosure_generators.py` drop the retired names from both name sets and the `expected` bodies. In `test_airq_exports.py` change `test_file_prefix_comes_from_the_design` to use `airq_mini_a` (`export/airq-mini-a-shell.3mf` → `shell`). `assembly_view.py`: drop the mini entry. Add a first docstring line to `airq_mini.py`, `airq_mini_check.py`, `airq_mini_face.py`: "Retired as a design (2026-12-20): kept only as the layout source `shape_layout` reads; not built, exported or tested."
- [ ] **Step 4: Run** `pytest tests/enclosure/test_shape_study_golden.py tests/enclosure/test_snapfit.py tests/enclosure/test_enclosure_generators.py tests/enclosure/test_shape_layout.py tests/enclosure/test_shape_layout_b1.py tests/enclosure/test_hood_base.py tests/enclosure/test_mini_a_golden.py -v` — Expected: PASS (SolidCraft-marked tests may skip).
- [ ] **Step 5: Commit** `refactor(enclosure): retire airq-mini, airq-mini-snap and the screwed airq; pin mini A/B`.

### Task 2: One airQ build, stripped of the SFA40, foam, TPU and fasteners

**Files:**
- Modify: `enclosure/src/airq.py`, `enclosure/src/airq_check.py`
- Modify: `tests/enclosure/test_airq.py`, `test_airq_exports.py`, `test_enclosure_generators.py`

**Interfaces:**
- Produces: `airq.build() -> Script` (no argument; `Script("airq")`); bodies so far `shell`, `dot`, `base`, `zone_wall`, `light_guide`, `led_mask`, `gap_stop` (the last two still foam-shaped here, made printable in Task 7); `airq.DESIGN = "airq"`; `airq_check.run(cli=None) -> dict` (no `variant`), `airq_check.SQUEEZES` without the TPU and foam names.

- [ ] **Step 1: Write the failing tests** in `test_airq.py`:
  - `test_one_build`: `airq.build.__code__.co_argcount == 0`; `s.name == "airq"`.
  - `test_bodies`: the built body set is exactly `{"shell", "dot", "base", "zone_wall", "light_guide", "led_mask", "gap_stop"}`.
  - `test_no_fastener_seal_or_sfa40_feature`: no feature name matches `/screw|insert|boss|pilot|grommet|gasket|foam|seal|hcho|sfa40|key|finger|latch/i`, and no parameter starts with `sfa_`, `hg_`, `lid_`, `pad_`, `ring_`, `wiper_`, `grommet`, `boss`.
- [ ] **Step 2: Run them** — Expected: FAIL (`build` takes `fastener_free`; bodies include `hcho_lid`, `base_plate`, `orange_dot`, TPU).
- [ ] **Step 3: Implement.**
  - `build()` with no switch; delete `hcho_pocket`, `hcho_window`, `hcho_lid`, `grommets`, `base_cuts`' SFA40 and gasket parts, `snapfit_joints`, `SNAP_FINGERS`, `SNAP_REAR`, `SFA_*`, `tongue_capture` (the tongue moves in Task 4).
  - Call `C.shell(s, bosses=False)`, skip `standoff_pilots`, `base_screws`, `C.gaskets`, `C.top_seal`, `C.zone_seal`, `F.crease_seal`, the SEN66 foam box, `C.add_port_seals` and `C.cradle` (Task 4 replaces them); keep `C.plenum`.
  - Rename bodies `base_plate` → `base` and `orange_dot` → `dot` in `airq.py` only, after the shared functions emit them: `s.rename_body` if `sclib.Script` has it, else pass `body=`/`targets=` through new local wrappers. Do not change `enclosure_common` or `airq_face` defaults.
  - `PRINT_PARTS` and `EXPORTS` list only the new bodies' printed parts (`shell` with `dot` as `ref: "shell"`, `base`, `zone_wall`, `light_guide`; foam bodies not exported).
  - `airq_check`: drop `variant`, the SFA40, gasket, grommet and foam probes, `seal_forces`, `sen66_hold`; keep `run_commands`, `_volume`, `_near` signatures as they are.
  - Delete from `test_airq.py` every test whose subject is gone (`test_hcho_*`, `test_grommets_*`, `test_screw_heads_*`, `test_gaskets_*`, `test_sen66_held_over_its_depth_tolerance`, `test_pad_seat_*`, `test_sfa40_*`, `test_seal_forces_*`, `test_space_beside_the_ring_*`, `test_inlet_seal_*`, `test_grilles_r18_*`, `test_intake_rows_r18`, `test_r26_*`), and keep the face, FFC, guide and layout tests.
- [ ] **Step 4: Run** `pytest tests/enclosure/test_airq.py tests/enclosure/test_shape_study_golden.py -v` — Expected: PASS.
- [ ] **Step 5: Commit** `refactor(enclosure): airq is fastener-free only, without the SFA40, foam and TPU`.

### Task 3: The mesh print-rule checker

**Files:**
- Create: `enclosure/src/print_rules.py`
- Test: `tests/enclosure/test_print_rules.py`

**Interfaces:**
- Produces:
  - `read_3mf(path) -> tuple[np.ndarray, np.ndarray]` (vertices N×3, triangles M×3), every object of the file merged;
  - `overhangs(verts, tris, max_deg=45.0, bed_tol=0.05) -> list[dict]`: connected groups of triangles whose outward normal points down more than `max_deg` off vertical-down's complement (normal z < −cos(max_deg)) and that don't lie on the bed (all vertices z > bed_tol); each `{"area", "min": [x,y,z], "max": [x,y,z], "z": mean z}`;
  - `bridge_ok(group, span_max=10.0) -> bool`: the group's horizontal extent's smaller side ≤ `span_max` (a bridge is flat, normal z < −0.999, and short across);
  - `unnamed(groups, bridges: dict[str, tuple[list, list]], tol=0.3) -> list[dict]`: the groups not inside any named bridge box grown by `tol`.

- [ ] **Step 1: Write the failing tests** on synthetic meshes built in the test (no SolidCraft):
  - `test_cube_on_bed_has_no_overhang` (its bottom face lies on the bed);
  - `test_t_shape_ceiling_is_one_group` (a 20 × 4 bar on two 4 × 4 posts: one group of area 12 × 4, `bridge_ok` True at span 4);
  - `test_45_degree_face_passes_44_fails` (a wedge whose underside is 45.0° passes with `max_deg=45`; at 44° from horizontal it is reported);
  - `test_unnamed_filters_named_bridges`.
- [ ] **Step 2: Run** — Expected: FAIL (module missing).
- [ ] **Step 3: Implement** with numpy and `zipfile`; parse `<vertex>`/`<triangle>` with the regexes `slice_shape_study.py` uses (`_VERT`), applying each object's build transform if present.
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `feat(enclosure): a mesh checker for unsupported overhangs`.

### Task 4: Holders and air without seals (SEN66, tongue, zone wall, board)

**Files:**
- Create: `enclosure/src/airq_hold.py`
- Modify: `enclosure/src/airq.py` (calls), `enclosure/src/airq_check.py` (placements of the tongue; leak paths)
- Test: `tests/enclosure/test_airq_hold.py`

**Interfaces:**
- Consumes: the parameters of `C.add_sen66`, `C.add_zone_and_board`, `C.add_standoffs`, `C.add_sen66_ports`, `airq.cable_params`, `airq.drawer_params`.
- Produces (each adds its own params, all named in its docstring):
  - `sen66_cradle(s) -> None`: ribs on both ends and the connector face, height `cradle_h` = `max(0.25 * sen_up, 12.0)`, 45° lead-ins (`rib_lead`), crush ribs `crush_i` 0.15 interference squeezing in x or y; rigid port-face stops `stop_*` round the collar.
  - `outlet_collar(s) -> None`: a tube on the plenum plate, bore `collar_bore` ≥ 21.0 (area ≥ 346 mm²), its rim `collar_gap` = `clr_align` from the port face.
  - `inlet_baffle(s) -> None`: a plate from the floor to the zone wall's underside between the inlets and the collar, `baffle_gap` = `clr_align` from the port face.
  - `tongue_holder(s) -> None`: params `tongue_x1`, `tongue_y0`, `tongue_z0` (the VEML7700 behind the light window, front right); two rigid grooves grown from the base, crush ribs within the base's layer plane (x or y), 45° lead-ins at the open end.
  - `zone_wall_hold(s) -> None`: the ledge's front lap on a rib on the lip's inner face (`ledge_rib`); the drawer as an open notch with a 45° lead-in, no grooves; locating keys on the tub's rim so the zone wall can't slide; the board's pads hold it down.
  - `board_hold(s) -> None`: pins at H1, H2 (`pin_d` = `hole_d - 2 * clr_align`); a rear lip from the rear wall over the board's rear edge clear of J1 and the antenna strip, 45° lead-in; a front hook (a horizontal beam in the base's print, flexing in x or y, its hook's top 45°, its hold face square as a bridge between posts, engagement `hook_e` ≥ 0.5 over the board's top at a 0.45 bow); `SPRINGS["board front hook"]`.
  - `airq.SPRINGS: dict[str, dict]` (keys per Global Constraints).

- [ ] **Step 1: Write the failing tests** (pure Python on the built `Script` and its commands):
  - `test_cradle_ribs_a_quarter_high`: every cradle rib's height ≥ `0.25 * sen_up` and the ribs cover both ends and the connector face; `crush_i` > 0.
  - `test_outlet_collar_and_inlet_baffle_gaps`: `collar_bore**2 * pi / 4 >= 346`, `collar_gap == clr_align`, `baffle_gap == clr_align`; no body named like a seal.
  - `test_tongue_in_rigid_grooves`: the tongue has no spring in `SPRINGS`; its grooves' crush ribs' interference > 0 and their squeeze axis is x or y; the VEML7700 window centre lies within the lip's light-window parameter `lsw_*` ± 0.3.
  - `test_board_located_at_both_ends_of_each_free_edge`: for the rear and front edges, holders exist within 10 mm of each end (pins count for the ends they're near); every blind slot has a 45° lead-in feature.
  - `test_board_front_hook_holds_at_bow`: `hook_e >= 0.5` with the board raised 0.45; the hook's hold face is horizontal (square) and is a `PRINT_BRIDGES` entry with span ≤ 10.
  - `test_zone_wall_cannot_slide_or_lift`: keys stop it in x and y; it lies under the board's pads at H1 and H2.
  - `test_springs_lie_in_their_layers`: for each `SPRINGS` entry, the axis turned by its part's `PRINT_PARTS` turns has |z| ≤ 0.01 and strain ≤ 0.02.
- [ ] **Step 2: Run** `pytest tests/enclosure/test_airq_hold.py -v` — Expected: FAIL (module missing).
- [ ] **Step 3: Implement `airq_hold.py`** and call each function from `airq.build()`. The cradle replaces `C.cradle`; the collar and baffle replace `C.gaskets` and the ring seat; the tongue holder replaces the HCHO lid's seat (the tongue's Qwiic cable runs from its J1 to J4 through the drawer notch: `airq_check.keepouts` gets that cable's route).
- [ ] **Step 4: Run** `pytest tests/enclosure/test_airq_hold.py tests/enclosure/test_airq.py tests/enclosure/test_shape_study_golden.py -v` — Expected: PASS.
- [ ] **Step 5: Commit** `feat(enclosure): airq holds the board, zone wall, SEN66 and tongue in the base, rigid baffles instead of seals`.

### Task 5: Form (rounds, plate facets, crease lap, dot inlay)

**Files:**
- Create: `enclosure/src/airq_form.py`
- Modify: `enclosure/src/airq.py`
- Test: `tests/enclosure/test_airq_form.py`

**Interfaces:**
- Produces:
  - `form_params(s)`: `r_plan` 6.0, `r_top` 4.0, `r_crease` 4.0, `plate_facet` 0.5, `reveal` 0.6.
  - `hood(s) -> None`: replaces `C.shell(s, bosses=False)` in `airq.build()` (calls nothing in `enclosure_common` that `airq_mini` uses with changed arguments): the envelope rounded (vertical corners `r_plan`, top-to-rear `r_top`, face-to-top `r_crease`), the face perimeter's round ending in a `plate_facet` 45° facet, the shell cut to the base's seam as today. If a SolidCraft fillet fails, build the round as a swept or lofted cut (`hood_base.py`'s "Plate bevels" note).
  - `base_corners(s) -> None`: the base's front and rear corners carry the full `r_plan` rounds up to the seam; the base's lower perimeter gets the reveal and its 45° bevel.
  - `crease_lap(s) -> None`: the hood's lower face edge overlaps a step `lap_h` 1.0 × `lap_w` 1.0 on the lip's top; `crease_gap` stays 0.2.
  - `dot(s) -> None`: body `dot`, the old dot's disc, black, flush, `dot_depth` 0.6.
  - The USB-C opening's chamfer becomes a fillet `usb_round` 0.5.

- [ ] **Step 1: Write the failing tests:**
  - `test_rounds_and_facet`: the params equal the Global Constraints values; a feature named `Face rim` (or its sweep) exists and `plate_facet` ∈ [0.4, 0.6].
  - `test_no_chamfer_on_visible_edges`: no `solid.chamfer` command targets `shell` or `base` except features listed in `airq.HIDDEN_CHAMFERS` (internal edges, with a reason each).
  - `test_crease_has_no_straight_path`: `airq_check.light_paths(s)["crease"]["min_opaque"] >= 1.2` (the check measures the lap).
  - `test_dot_is_black_and_flush`: body `dot` exists, `airq.COLOURS["dot"] == "black"`, its outer face lies in the face plane (from the sketch offset 0).
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement** `airq_form.py`; add `airq.COLOURS = {"shell": "avocado", "base": "avocado", "zone_wall": "black", "dot": "black", "light_guide": "clear", ...}` and `airq.HIDDEN_CHAMFERS`.
- [ ] **Step 4: Build once** (`build.py --no-commit airq`, after the memory check) to see the fillets succeed; then run `pytest tests/enclosure/test_airq_form.py tests/enclosure/test_airq.py -v` — Expected: PASS.
- [ ] **Step 5: Commit** `feat(enclosure): airq in mini B's form: rounds, plate facets, crease lap, black dot`.

### Task 6: The hood's lock snaps and its location

**Files:**
- Modify: `enclosure/src/airq_hold.py`, `enclosure/src/airq.py`
- Test: `tests/enclosure/test_airq_hold.py`

**Interfaces:**
- Produces: `hood_snaps(s) -> None` (params `snap_n` per side, `snap_arm`, `snap_w`, `lock_d`, `lock_h`, `lock_gap`, `release_w` 3.2, `release_t` 1.2, `snap_s` positions along the slope); `snap_specs(v) -> dict` (`strain`, `hold_N`, `release_travel`, `release_ok`), with the formulas of `hood_base.lock_snap_specs` (imported or reproduced, not edited); `side_lips(s) -> None` (rigid grooves or lips on the base that hold the side walls' lower edges in x and y); `SPRINGS["hood snap L1"]` …

- [ ] **Step 1: Write the failing tests:**
  - `test_snap_beams_run_along_the_slope`: each snap's beam axis is `(0, sin_t, cos_t)` (the slope direction), so in the hood's print it is horizontal (via `test_springs_lie_in_their_layers`).
  - `test_snap_holds_20N_and_strain_ok`: `snap_specs(v)["hold_N"] >= 20`, `strain <= 0.02`, `release_ok`.
  - `test_catch_is_square_with_a_lead_in`: the catch's hold face is perpendicular to the hood's lowering direction (z) within 1°, and its entry face is 45°.
  - `test_release_pockets_are_closed`: each release pocket's box touches only the base's underside (z ≤ 0) and the catch; it is clear of the sensor zone's tub and of every opening.
  - `test_side_walls_located_without_springs`: lips on the base bound each side wall's lower edge on both faces with ≤ `clr_remove` play.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement**; the snaps sit low on the side walls behind the lip, clear of the intake band's right-side rows (Task 8 checks again).
- [ ] **Step 4: Run** `pytest tests/enclosure/test_airq_hold.py -v` — Expected: PASS.
- [ ] **Step 5: Commit** `feat(enclosure): airq hood lock snaps that bend within the layers, released from below`.

### Task 7: Face parts (light stops, adapter holder, light guide)

**Files:**
- Modify: `enclosure/src/airq.py` (local replacements; `airq_face` unchanged), `enclosure/src/airq_check.py`
- Test: `tests/enclosure/test_airq.py`

**Interfaces:**
- Produces: `light_stops(s)` (bodies `led_mask`, `gap_stop` in black PETG: either joined to `zone_wall` or one body `light_stop` with a rigid crush-rib fit to the zone wall; `airq.LIGHT_STOP_MODE` says which); `adapter_holder(s)` (the arm with a 45° underside toward the face wall in the hood's print); `light_guide_print(s)` (the guide's print turn and any 45° facets on the feet's end faces; `PRINT_PARTS["light_guide"]` updated).

- [ ] **Step 1: Write the failing tests:**
  - `test_light_stops_are_printed_black`: `COLOURS` gives black for each stop body; no stop body is in `SQUEEZES`.
  - `test_adapter_holder_prints`: the arm's underside makes ≥ 45° with the plate in the hood's print turn (computed from its sketch normal and `("x", 120)`).
  - `test_guide_delivery_kept`: `airq_check.guide_delivery(s, n_rays=20000)` gives each of D1 and D2 ≥ 3 % (R48; today 3.96 % and 3.71 %).
  - keep `test_light_guide_hangs_only_the_named_faces` but change it to: the guide hangs nothing (no named faces).
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `pytest tests/enclosure/test_airq.py -k "light or adapter or guide" -v` — Expected: PASS.
- [ ] **Step 5: Commit** `feat(enclosure): airq light stops in black PETG, a printable adapter holder and light guide`.

### Task 8: Hole bands and the USB-C route

**Files:**
- Modify: `enclosure/src/airq_form.py`, `enclosure/src/airq.py` (replace `openings`)
- Test: `tests/enclosure/test_airq_form.py`

**Interfaces:**
- Consumes: `shape_study.hex_grid` and `shape_study.field_area` (imported, unchanged).
- Produces: `band_params(s)`; `hole_bands(s) -> dict` (`{"intake": {"open": n, "blind": n, "area": mm2}, "outlet": {...}, "exhaust": {...}}`, also kept as `airq.BANDS` after a build); `light_window(s)`; `usb_route(s)` (opening, well, channel with cable lips, reveal notch; params `plug_*`, `cable_d`, `well_*`, `chan_*`); `PRINT_BRIDGES` entries for each blind hole (`hole_d`) and the well's roof.

- [ ] **Step 1: Write the failing tests:**
  - `test_intake_band`: front (lip) and right side, the same row heights on both; whole rows centred on each flat; open area ≥ 154.5; lowest hole edge ≥ 10; holes with the zone wall's ledge or a part behind them are blind with `blind_skin` 0.6 and not counted.
  - `test_light_window_in_the_band`: the window replaces the holes round it with `WEB` 1.2 clear.
  - `test_outlet_band`: rear wall only, pitch `out_hole_pitch` 3.0, split either side of the cable channel, each half centred; `BANDS["outlet"]["area"] >= 296` and the area and its shortfall against 660.1 are in `BANDS["outlet"]`.
  - `test_bands_apart`: every intake hole ≥ 20 mm from every outlet hole; nothing faces up.
  - `test_usb_well_from_plug_params`: changing `plug_down` by +2 moves the well's bottom by −2 (via `check_parameters`-free pure evaluation: rebuild with a patched constant).
  - `test_straight_plug_reaches_j1`: the opening ≥ the 12.5 × 7.0 overmold + `clr_remove` each side, on J1's axis.
  - `test_well_roof_bridge`: the well's roof is a `PRINT_BRIDGES` entry ≤ 10 or a 45° roof.
  - `test_slack_bay_recorded`: `airq.SLACK_BAY` is either a box (x0, y0, z0, x1, y1, z1) clear of every keep-out and sweep, or `None` with a reason string; the README states which.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `pytest tests/enclosure/test_airq_form.py -v` — Expected: PASS.
- [ ] **Step 5: Commit** `feat(enclosure): airq hex bands, light window and the angled USB-C cable's route`.

### Task 9: Build, exports, print rules and the check

**Files:**
- Modify: `enclosure/src/airq.py` (`PRINT_PARTS`, `PRINT_BRIDGES`, `PRINT_UNSLOPED`), `enclosure/src/airq_check.py`
- Commit: `enclosure/airq.sc`, `enclosure/export/airq-*.3mf|step` (delete the stale `airq-base_plate*`, `airq-hcho_lid*`, `airq-gasket_*`, `airq-grommet_*`, `airq-orange_dot*`)
- Test: `tests/enclosure/test_airq_exports.py`, `tests/enclosure/test_airq.py`

- [ ] **Step 1: Write the failing tests:**
  - `test_no_unnamed_overhang` (SolidCraft-free, reads the committed exports): for each `PRINT_PARTS` part, `print_rules.unnamed(print_rules.overhangs(*read_3mf(export)), bridge_boxes)` is empty, and every named bridge's group has `bridge_ok`.
  - `test_print_unsloped_is_empty`: `airq.PRINT_UNSLOPED == {}`.
  - `test_leak_paths_reported`: `airq_check.leak_paths(s)` returns each path's name and section in mm² (outlet collar gap, baffle gap, drawer notch, zone-wall laps), all > 0.
- [ ] **Step 2: Run** — Expected: FAIL (exports stale).
- [ ] **Step 3: Build** `uv run --with pyyaml python enclosure/build.py airq` (memory check first). Fix each overhang the test lists by sloping it or naming a bridge ≤ 10.
- [ ] **Step 4: Run the check** `airq_check.run()` through `pytest tests/enclosure/test_airq.py -v` with SolidCraft present (one process; about 15 minutes): no interference with the references, the sweeps clear (hood down, board in, SEN66 in, tongue in), FFC route and service lift, light paths, openings' areas. Expected: PASS.
- [ ] **Step 5: Run the A/B guard**: build `airq-mini-a airq-mini-b airq-mini-b-joint` with `--no-commit`; each `.sc` `same_contents` the committed one, each export byte-equal; `git diff --stat -- enclosure/airq-mini-* enclosure/export/airq-mini-* enclosure/print/airq-mini-*` empty.
- [ ] **Step 6: Commit** `feat(enclosure): build the fastener-free airq; no unsupported overhang; check passes`.

### Task 10: The joint test

**Files:**
- Create: `enclosure/src/airq_joint.py`; register `airq-joint` in `encbuild.DESIGNS`
- Commit: `enclosure/airq-joint.sc`, `export/airq-joint-*`
- Test: `tests/enclosure/test_airq_joint.py`

**Interfaces:**
- Consumes: `airq_hold.hood_snaps`, `side_lips`, `board_hold` parameter values (read from `airq.build().v`).
- Produces: bodies `hood` (a piece of side wall with one lock snap, cut so the piece prints in the hood's orientation turned about x by 120°), `base` (the base's matching corner: catch, ledge, release pocket, side lip), `board` (a 60 × 30 × 1.6 stand-in plate is not printed; instead a `hook` piece: the front hook and a pin with a strip of floor).

- [ ] **Step 1: Write the failing tests:** `test_joint_uses_airq_values` (every shared parameter equals `airq.build().v`'s); `test_joint_bodies` (`{"hood", "base", "hook"}`); `test_joint_prints_without_support` (after its build, `print_rules.unnamed(...)` empty for each export).
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement and build** (`build.py airq-joint`). Target print time 30–60 min.
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `feat(enclosure): airq joint test: one hood snap, its catch and release, the board's front hook`.

### Task 11: Sliced Bambu projects

**Files:**
- Create: `enclosure/print/slice_airq.py`, `enclosure/print/airq.process.json`
- Commit: `enclosure/print/airq.p1s.gcode.3mf`, `enclosure/print/airq-joint.p1s.gcode.3mf`
- Test: `tests/enclosure/test_airq_slice.py`

**Interfaces:**
- Consumes: `slice_shape_study` as a library (imported, not edited): `write_presets`, `flatten`, `user_preset`, `build_stage1`, `build_stage2`, `slice_project`, `patch_settings`, `floating_shells`, the filament names and `FLUSH`.
- Produces: `slice_airq.run(jobs=("airq", "airq-joint")) -> int`; plates: 1 the hood with `dot` (extruder 3, black); 2 the base; 3 the zone wall and the light stops (black) and the light guide (clear) as separate objects; joint: one plate.

- [ ] **Step 1: Write the failing test** `test_airq_project_settings` (reads the committed 3MF): textured PEI plate; filament presets inherit `Bambu PETG Matte @BBL P1P 0.4 nozzle` (avocado, black) and the clear parent; `enable_support` 0; every object's extruder matches `airq.COLOURS`; `different_settings_to_system` filled; no unaccounted floating shells.
- [ ] **Step 2: Run** — Expected: FAIL (no project).
- [ ] **Step 3: Implement and run** `python enclosure/print/slice_airq.py`.
- [ ] **Step 4: Run** the test — Expected: PASS. Note each plate's time and filament.
- [ ] **Step 5: Commit** `feat(enclosure): slice the airq and its joint test for the textured plate, three filaments`.

### Task 12: Renders, guide, hand-over and PR

**Files:**
- Create: `docs/user-guide/tools/airq_render.py`, `docs/user-guide/img/airq_rework.png`, `airq_rework_exploded.png`, `airq_rework_back.png`
- Modify: `enclosure/README.md` (airQ sections and the retired builds' sections only)
- Create: `docs/user-guide/sections/airq.md`
- Create: a note in the shared notes folder: B's lock snaps grow off the plate (across the layers); the airQ's don't.

- [ ] **Step 1: Renders** after `shape_study_render.py`'s pattern (pyvista offscreen, avocado/black/clear), the hood raised 40 mm in the exploded view.
- [ ] **Step 2: README.** Replace "airQ enclosure" … "Print and assembly guide (airQ)" with the new design and guide: the print table (part, filament, orientation, bridges, time); the assembly order (base on the bench → SEN66 into its cradle, J2's GH cable on → tongue into its grooves, its Qwiic cable on → zone wall on, cables laid in the notch → board onto the pins under the rear lip, clicked under the front hook, J2 and J4 plugged → USB-C cable into J1 and pressed into its channel → hood held over the base, FFC into the adapter's ZIF → hood down, snaps click); opening (on its back, a screwdriver in each release pocket, the hood lifted ≤ 12 mm, the ZIF opened, then off); first-print checks (snaps' click and hold, board hold with the base tipped, SEN66 seated, light line, outlet shortfall, the angled cable's fit). Replace "Print and assembly guide (airQ mini)" and "Fastener-free variant" with a "Retired builds" note naming the last commit that built each.
- [ ] **Step 3: `docs/user-guide/sections/airq.md`**: printing, assembly and opening for a builder; BOM lines needed (up/down-angle USB-C cable within the envelope, matte black PETG, the Qwiic cable length from Task 4) and no longer needed (M2 inserts and screws, felt feet, TPU 95A, all foam, warm-white and orange filament, the SFA40 lines).
- [ ] **Step 4: Full test run** `uv run --with pytest --with pyyaml pytest tests/enclosure -v` — Expected: PASS (SolidCraft-marked tests run once, serially).
- [ ] **Step 5: Commit, push, draft PR** with base `claude/mini-enclosure-design-426a68`, the description ending with "🤖 Generated with [Claude Code](https://claude.com/claude-code)".
