# airQ mini A, revision 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild shape-study model A as a hood plus an L-base (floor and back wall) that prints with no supports,
holds the board, SEN66 and tongue in the base with rigid holders and crush ribs, routes a down-angle USB-C plug's cable
down the back, and carries B's look (plain fillets, black inlay labels, hex bands), with a holder test print, a sliced
project and a builder's guide.

**Architecture:** A new pure module `shape_layout_a1` derives the revision's layout from `shape_layout.layout_a()`
(case size, moved SEN66, plug envelope, well, step, channel, bands). `hood_base.hood_and_lbase` gains one keyword,
`plate="fillet"`, that B never passes. `airq_mini_a` is rewritten on both, as `airq_mini_b` is on `shape_layout_b1`;
`shape_study_check` gains one optional hook (`rest_bites`) for the tongue's crush ribs in the base. A small
generator `airq_mini_a_holders` cuts the holder test out of the full case. B's scripts stay byte-identical (pinned
hashes).

**Tech Stack:** Python 3 (uv), PyYAML, pytest, SolidCraft CLI 0.51.2, pyvista (renders), Bambu Studio 02.09.02.65 CLI.

**Spec:** `docs/superpowers/specs/2026-12-20-mini-a-revision-design.md` (rules: `docs/superpowers/specs/2026-12-20-enclosure-lessons.md`; pattern: `docs/superpowers/specs/2026-12-19-mini-b-revision-design.md` and `-2-design.md`).

## Global Constraints

- B does not change. `tests/enclosure/test_mini_b_golden.py` pins `sha256(json.dumps(build().to_dict(), sort_keys=True))` for `airq-mini-b` `71832a5626a4c075ae1b1c77727da7604835b2b1a22e3fca2af9d0c64a05be8c`, `airq-mini-b-joint` `f2129d7c1fa85783398b8ac5eb9608ed5200e157c18a56b6c5f66d3fad41ad68`, `airq-mini-b-holders` `b0764a89c472e2fd0cc3d92942b6c432d524d5755919afdb62afeab2648e2082`. `airq_mini_b.py`, `airq_mini_b_*.py` and B's `.sc`, exports and print files are not touched.
- Shared modules (`hood_base.py`, `shape_study.py`, `shape_study_check.py`, `shape_layout*.py`, `slice_shape_study.py`, `encbuild.py`) change only by additions B does not use. `shape_layout.py` and `shape_study.py` are not edited.
- Bodies: `shell` (hood), `base`, `window_co2`, `window_pm`, `label_co2`, `label_pm`. The hood prints front face down (`turns [("x", 90)]`), the base floor down (`turns []`); windows and labels ride with the shell (`"ref": "shell"`).
- No support: every overhang ≥ 45° or a bridge ≤ 10 mm in `PRINT_BRIDGES`; `PRINT_UNSLOPED` holds only the owner's plate fillets, with the comment "owner 2026-12-20: plain fillets at the plate, no facet".
- Form: `r_plan` 6.0, `r_top` 4.0, `frame_lip` 1.0, `reveal` 0.6, `clr_holes` = `clr_remove` + 0.5, `blind_skin` 0.6. Plate-side edges are plain quarter-round fillets (front rim `r_plan`/`r_top`; the skirt's front-bottom edge and the base's bottom perimeter `bed_chamfer` 0.5 as a radius).
- Size: W = `layout_a().W` + 4.0 (72.45); D = board rear edge + `plug_out` + `clr_remove` (45.3); H = J1's axis z + `plug_up` + `clr_remove` + `r_top` (38.48), so the USB opening's top meets the back-top round's start.
- Down-angle plug envelope `PLUG_A`: `plug_w` 12.5 (x), `plug_out` 12.0 (y from J1's mouth), `plug_t` 7.5 (the drop's y depth, the last 7.5 of the 12), `plug_up` 3.5 and head `plug_head_dn` 3.5 about J1's axis, `plug_down` 24.0 (drop below the axis), `cable_d` 4.5. The straight overmold 12.1 × 6.5 must pass to J1.
- `PORT_GAP` 4.45: the drop's well keeps at least this from the SEN66's port face (the SEN66 moves forward to keep it).
- Fits: `clr_align` 0.15, `clr_remove` 0.20, `clr_snap` 0.25, `wall` 1.8, `groove_play` = `clr_snap`; PCB 1.6 ± 0.16, bow ≤ 0.45.
- Snaps: `hood_base.lock_snap` with B's values (`snap_len` 6, `lock_d` 0.45, `lock_h` 1.2); hold ≥ 20 N, strain ≤ `snapfit.STRAIN_MAX`, `release_ok` true.
- Bands: ⌀2.2 at 3.5 hex pitch, whole rows, centred on flats, lowest hole edge ≥ 10; intake left side only ≥ 155 mm² open; outlet right side + back ≥ 296 mm² open; blind (skin `blind_skin`) within `clr_holes` of a part, groove, rib or post.
- Labels: `hood_base.inlay_labels`, `label_h` 6.0, depth 0.6, subscript offset 0.22, strokes ≥ 0.8.
- Springs: every flexing feature bends in its part's layer plane (hood: x–z; base: x–y).
- Generator rules: every size a commented `Script.param`, names on features/sketches/bodies, sketches dof 0, registered in `encbuild.DESIGNS`.
- Build: `uv run --with pyyaml python enclosure/build.py <design>`; tests: `uv run --with pytest --with pyyaml pytest tests/enclosure/<file> -v`. One heavy SolidCraft process at a time; check free memory first (`Get-CimInstance Win32_OperatingSystem | % FreePhysicalMemory`, want ≥ 4 GB).
- Commits end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Never bare `git stash`.

## Review Focus

- **The real down-angle plug is not the envelope.** Every well, step and channel size must follow `PLUG_A`, so a measured cable is a one-line change. → Task 1, `test_plug_envelope_is_parametric`; Task 6, `test_well_follows_the_plug_params`.
- **The board falls out when the base is tipped, or won't go in.** The crush ribs' hold with a thin, small board must be ≥ 0.5 N and the push with a thick, large one ≤ 30 N by hand. → Task 4, `test_board_hold_specs`.
- **The USB plug shoves the board forward.** With the hood on, the board's front edge has a stop (the hood's light frame) within `clr_align` + `lg_gap`, and the rear posts stop it going back. → Task 4, `test_board_stopped_front_and_back`.
- **The plain plate fillet fails in SolidCraft or leaks into B.** B's hashes are pinned; a SolidCraft probe builds the fillet front at A's size before the generator depends on it. → Task 2, `test_mini_b_golden.py` and the probe step.
- **The hood binds on the seam's step.** The notch has `groove_play` round the step posts, and the sweep includes them. → Task 6, `test_step_sits_in_the_notch_with_play`; Task 7's check `sweep`.

---

### Task 1: The revision's layout (`shape_layout_a1.py`) and B's pins

**Files:**
- Create: `enclosure/src/shape_layout_a1.py`
- Create: `tests/enclosure/test_shape_layout_a1.py`
- Create: `tests/enclosure/test_mini_b_golden.py` (the three hashes in Global Constraints)
- Delete: `tests/enclosure/test_mini_a_golden.py` (A changes by design)

**Interfaces:**
- Consumes: `shape_layout.layout_a()`, `SL.part_boxes`, `SL.keepouts`, `SL.place`, `SL.apply`, `SL.usb_local`, `SL.sen_local`, `SL._opening`, `SL._face_uz`, `SL.WEB`, `SL.OPEN_MIN`, `SL.SEP_MIN`, `SL.SEN`, `SS.field_area`, `shape_layout_b1.band_rows` and `_row_holes` (imported, not edited), `clearances`.
- Produces:
  - `FORM = {"r_plan": 6.0, "r_top": 4.0, "frame_lip": 1.0, "clr_holes": 0.7}`, `PLUG_A` (Global Constraints), `GROW_W = 4.0`, `PORT_GAP = 4.45`, `INTAKE_MIN, OUTLET_MIN = 155.0, 296.0`.
  - `layout_a1() -> Layout` (`@lru_cache`): `dataclasses.replace(layout_a(), name="a1", W, D, H, r_plan=6.0, sen_at=..., slack_bay=..., snap_sides=(), openings=...)`. The board and tongue poses are A's; `sen_at`'s y moves forward so `drop_box(lay)[1] - sen_y1 >= PORT_GAP`; `slack_bay` keeps x and z, its rear at the moved cradle's front ribs' line (`sen_y0 - 0.5 - clr_align - 1.2`).
  - `axis(lay) -> (x, z)` (J1's), `board_y1(lay) -> float`.
  - `head_box(lay)`, `drop_box(lay) -> Box`: the envelope's two parts plus `clr_remove` (not on the mouth side), y to `lay.D`.
  - `step_box(lay) -> Box`: the base's raised posts' extent round the head box: x from `head_box[0] - wall` to `head_box[3] + wall`, z from `panel(lay)[3]` to `head_box[5]`, y the back wall's.
  - `cable_path(lay) -> tuple[Box, Box]`: as `shape_layout_b1.cable_path`, from `drop_box`'s bottom, centred on J1's x.
  - `panel(lay)`: as `shape_layout_b1.panel`.
  - `band_centres(lay) -> {"intake": [("left", [(u, z)])], "outlet": [("right", ...), ("rear", ...)]}`; `bands(lay)`; `open_area_a1(lay, kind) -> float` (before blinding).
  - Intake rows: `band_rows(OPEN_MIN, min(plug_j2.z0, plug_j4.z0) - WEB)` on the left flat `r_plan .. D - r_plan`. Outlet rows: `band_rows(OPEN_MIN, outlet centre z + outlet_d / 2)`, on the right flat and on the rear from `step_box[3] + WEB` to `panel[1]`.

- [ ] **Step 1: Write `test_mini_b_golden.py`** — one test per B design: `assert hashlib.sha256(json.dumps(encbuild.module(name).build().to_dict(), sort_keys=True).encode()).hexdigest() == GOLDEN[name]`. Run it: PASS (pins today). Delete `test_mini_a_golden.py`.
- [ ] **Step 2: Write the failing layout tests** in `test_shape_layout_a1.py`:
  - `test_case_size`: `L.W == pytest.approx(layout_a().W + 4.0)`; `L.D == pytest.approx(board_y1 + 12.0 + 0.2)` (45.3); `L.H == pytest.approx(axis z + 3.5 + 0.2 + 4.0)` (38.48 ± 0.01).
  - `test_flexure_fits_the_flat`: `board_x0 + 57.0 + 1.0 + 0.5 + 0.5 + 0.5 <= L.W - 6.0` (SW1's slot on the flat).
  - `test_sen66_keeps_the_port_gap`: `drop_box(L)[1] - sen_port_face_y >= 4.45 - 1e-9`, and the board and tongue poses equal `layout_a()`'s.
  - `test_plug_envelope_is_parametric`: with `PLUG_A` patched (`plug_down` 20, `plug_up` 3.0, `plug_w` 13.0; clear `layout_a1.cache_clear()`), `drop_box`, `head_box`, `step_box`, `cable_path` move by exactly those deltas.
  - `test_bands`: intake only on `"left"`, outlet on `"right"` and `"rear"`; every hole edge ≥ 10; same row z's on right and rear; `open_area_a1(L, "intake") >= 155` and `"outlet" >= 296`; rear holes `WEB` clear of `step_box` and `cable_path`; intake–outlet ≥ `SEP_MIN`.
  - `test_well_and_step_on_the_back`: `head_box[5] > panel(L)[3]` (the step exists); `step_box[5] == head_box[5]`; `head_box[5] <= L.H - 4.0 + 1e-9`.
- [ ] **Step 3: Run, expect FAIL** (module missing).
- [ ] **Step 4: Implement `shape_layout_a1.py`** to the interfaces above (pure Python, docstring stating the frame and the spec).
- [ ] **Step 5: Run `test_shape_layout_a1.py` and `test_mini_b_golden.py`: PASS.**
- [ ] **Step 6: Commit** (`feat(enclosure): mini A revision layout; pin B's scripts`).

### Task 2: Plain plate fillets in `hood_base` (an option B does not use)

**Files:**
- Modify: `enclosure/src/hood_base.py` (`hood_and_lbase`, `_hood`, `_corner_blends`, `_base`)
- Test: `tests/enclosure/test_hood_base.py`

**Interfaces:**
- Produces: `hood_and_lbase(s, W, D, H, plate: str = "bevel")`. With `plate="fillet"`: the envelope gets no chamfers; `Hood front plan fillet` (`r_plan`) on its front vertical edges picked at y 0 and `Hood front top fillet` (`r_top`) on its front top edge; `_corner_blends` picks from the rounds' axes at y = `r_top` and y = `r_plan`; `Shell face chamfer` becomes `Shell face fillet` (radius `bed_chamfer`); `Base plate bevel` becomes `Base plate fillet` (radius `min(bed_chamfer, reveal)`). With `"bevel"` the commands are exactly today's.

- [ ] **Step 1: Failing tests:** `test_plate_fillet_option` builds a bare `Script` with `SS.form_params`, `HB.hood_params`, `HB.channel_params` and `hood_and_lbase(..., plate="fillet")`: no `solid.chamfer` named `Hood plate bevel*`, `Shell face chamfer` or `Base plate bevel`; fillets `Hood front plan fillet`, `Hood front top fillet`, `Shell face fillet`, `Base plate fillet` present. `test_plate_default_unchanged`: the default call's command list equals today's (compare to a `plate="bevel"` call and run `test_mini_b_golden.py`).
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement the keyword** (branch only inside `_hood`, `_corner_blends`'s picks and `_base`'s last feature).
- [ ] **Step 4: SolidCraft probe** (heavy: check memory). Write a scratch script in the scratchpad that runs `hood_and_lbase(s, 72.45, 45.3, 38.48, plate="fillet")` after `SS.form_params(s, over={"r_plan": (6.0, ...)})` and `HB.hood_params(s)`, emits it with `encbuild.run_script`-style `solidcraft-cli run`, and reports both bodies valid with volumes. If a corner fillet fails, change only the fillet branch: fillet the two vertical edges first, then the top edge with `tangent_chain: False`, then the corner blends at their largest working radius; record the radii in a comment.
- [ ] **Step 5: Run `test_hood_base.py` and `test_mini_b_golden.py`: PASS.**
- [ ] **Step 6: Commit** (`feat(enclosure): hood_base plain plate fillets option`).

### Task 3: A's form, face, bands and snaps (`airq_mini_a.py` rewrite, part 1)

**Files:**
- Rewrite: `enclosure/src/airq_mini_a.py` (`LAYOUT = SLA1.layout_a1()`, `PARTS`, `SHELL_PARTS`, `PRINT_PARTS` with the labels, `EXPORTS`, `params(s)`, `build()`)
- Rewrite: `tests/enclosure/test_airq_mini_a.py` (keep the still-valid fast tests: bodies, layout params, interface.yaml values, windows over the LEDs, placements, print parts, button, registration, contract)

**Interfaces:**
- Consumes: Task 1's layout, Task 2's `plate="fillet"`, `HB.hood_params`, `HB.channel_params`, `HB.inlay_labels`, `HB.lock_snap`, `HB.lock_flex_room`, `HB.band_holes(..., blind=...)`, `SS.clear_window`, `SS.face_flexure`.
- Produces: `params(s)` (every parameter before the first feature, so the holder test can reuse it), `face_features(s)`, `facing_boxes(s, face) -> list[Box]` (parts, base/shell joins within `wall + clr_holes` of that wall's inner face), `blind_holes(s, face, hs) -> list[int]`, `fields(s)`; parameters `lock_at`, `lock_z` (both snaps on the same y, behind the tongue's rear groove and in front of the rear posts; catch below the bands' 10 mm line), `flex_bx0`/`flex_bx1` with `rod_d` 2.0 on SW1's axis.

- [ ] **Step 1: Failing tests:** `test_envelope_matches_layout` (W, D, H), `test_labels_are_inlays` (bodies, `label_h` 6, `label_depth` 0.6, `WEB` from the windows), `test_flexure_stays_on_the_faces_flat` (`flex_bx1 + flex_slot <= W - r_plan - flex_flat_m`), `test_front_is_quiet` (no hole field on `"front"`), `test_openings_meet_their_areas` (open intake ≥ 155, outlet ≥ 296 after `blind_holes`), `test_lock_snaps_specs` (`lock_snap_specs`: hold ≥ 20, strain ≤ 0.02, `release_ok`), `test_lock_snaps_below_the_bands` (tab top < band z0 − `WEB`), `test_plate_fillets_only_unsloped` (`PRINT_UNSLOPED` keys are the four plate fillets).
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement**: `hood_and_lbase(s, "W", "D", "H", plate="fillet")`, light frame and windows (as today's A), flexure (beam along z, as today), inlay labels under the windows, VEML hole, lock snaps both sides, bands through `HB.band_holes` (left and right through the hood, rear through the base) with `blind_holes`.
- [ ] **Step 4: Run `test_airq_mini_a.py` fast tests and `test_mini_b_golden.py`: PASS.**
- [ ] **Step 5: Commit** (`feat(enclosure): mini A hood and L-base, face, bands, snaps`).

### Task 4: Holding the board (corner posts, crush ribs, hood clamps)

**Files:** Modify `enclosure/src/airq_mini_a.py` (`_board_holding`, `board_hold_specs`, `board_bites`); Test `tests/enclosure/test_airq_mini_a.py`.

**Interfaces:**
- Produces: four posts `Board post FL/FR/RL/RR` on the base from the floor: a ledge `bp_ledge` 2.0 under each corner at `board_z0 - clr_align` (only the board's bare bottom: parts are on top only), side walls outside the left/right edges `clr_align` off, `bp_lead` 1.0 45° lead-ins at their tops (`board_z1 + bp_lead + 1.0` high), rear walls on RL/RR behind the rear edge `clr_align` off (the stop against the board going back); each side wall carries one vertical crush rib (a 90° tooth extruded along z, `bp_rib_i` 0.15 interference, over the board's thickness plus 0.5 each way, a 45° entry ramp above it). RR keeps x ≥ the antenna strip + `clr_align` above the board. Front posts stand on y ≥ the base core's inset (`wall + clr_snap`). Hood clamps `Board clamp FL/FR` grown from the front wall over the board's bare front corners at `board_z1 + clr_align`, and `Board clamp RL` from the top wall with its −y face 45°, wherever `hood_base.board_courtyards` leaves the corner bare (skip a corner that has parts; at least two clamps).
- `board_hold_specs(v) -> {"hold_min_n", "push_max_n", "rib_n"}` by `tongue_hold_specs`' rib model (`RIB_SIGMA`, `RIB_RELAX` from `airq_mini_b`, imported read-only) with the board's outline tolerance ±0.1 and thickness ±0.16.
- `board_bites(s) -> ([rib regions], bound)` for the check.

- [ ] **Step 1: Failing tests:** `test_board_held_at_four_corners` (each post's ledge under its corner, side wall `clr_align` off the edge, lead-in chamfer present), `test_board_stopped_front_and_back` (RL/RR rear walls `clr_align` behind the rear edge; the hood's light frame's back face within `lg_gap + clr_align` of the board's front edge), `test_board_hold_specs` (`hold_min_n >= 0.5`, `push_max_n <= 30`), `test_board_posts_clear_the_keepouts` (posts' boxes miss `ko_*`, the SEN66 at both depth extremes, the tongue and its grooves, the slack bay, the antenna box), `test_board_springs_flex_in_layer` (crush ribs extruded along z on the floor-down base; no feature flexes across layers), `test_board_clamps_print` (front clamps start in the front wall; rear clamp has a 45° −y chamfer).
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement** to the interfaces; remove the old pins, standoff and clamp ribs.
- [ ] **Step 4: Run: PASS (and B's golden).**
- [ ] **Step 5: Commit** (`feat(enclosure): mini A board held by the base at four corners`).

### Task 5: SEN66 cradle and tongue grooves; the check's `rest_bites` hook

**Files:** Modify `enclosure/src/airq_mini_a.py` (`_sen66_cradle`, `_tongue_holding`, `tongue_hold_specs_a`, `rest_bites`); Modify `enclosure/src/shape_study_check.py` (optional hook `rest_bites(s) -> {ref: ([regions], bound)}`: base-vs-ref overlaps at rest inside a region and within the bound go to `rest_grip`, not faults; docstring updated); Test `tests/enclosure/test_airq_mini_a.py`, `tests/enclosure/test_shape_study.py` (or the check's test file) for the hook's default.

**Interfaces:**
- Cradle: ribs `crib_h` 12.0 on the connector face's two ends (clear of the GH plug's room), on the right end, and on the left end behind the tongue's rear groove; port-face ribs `crib_rh` 2.5 under the square inlet and absent in front of the round inlet and the outlet; `clr_align` round, the port face the datum, the 21.8 module fits.
- Tongue: grooves `Tongue groove front` and `Tongue groove rear` on the base from the floor round the tongue's vertical edges, each `tongue_t + 2 clr_align` wide on its bare strip, the front one ending `veml_d` below the VEML window, the rear one below the Qwiic plug's room; one vertical crush rib per groove pressing the tongue's back face (+x), `tg_rib_i` 0.15, a 45° entry ramp; `tg_lead` 0.6 lead-ins at the groove tops; floor stop. The old channel, stop and the hood's tip rib go.
- `tongue_hold_specs_a(v)`: hold ≥ 1.0 N (aged, low yield), push ≤ 15 N (high yield), by the same rib model.
- `rest_bites(s) -> {"ref_tongue": ([rib regions], bound)}`.

- [ ] **Step 1: Failing tests:** `test_sen66_cradle_is_tall` (front and end ribs ≥ 12 above `sen_z0`, port-face ribs ≤ 2.5 and none in front of the round inlet or the outlet), `test_sen66_cradle_takes_the_deep_module`, `test_tongue_in_rigid_grooves` (two grooves from the floor, widths, the floor stop, no feature of the hood touches the tongue), `test_tongue_grooves_keep_off_parts_and_veml` (groove boxes miss the tongue's parts' courtyards and the VEML cone's first 3 mm), `test_tongue_hold_specs`, `test_tongue_ribs_squeeze_in_layer`, `test_check_rest_bites_default` (a model without the hook: `classify` unchanged — run against B's module and assert no `rest_grip` key).
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run A's tests, the check's tests and B's golden: PASS.**
- [ ] **Step 5: Commit** (`feat(enclosure): mini A taller SEN66 cradle, tongue in rigid grooves`).

### Task 6: USB-C well, seam step, channel and notch

**Files:** Modify `enclosure/src/airq_mini_a.py` (`_well_params`, `_well`, `_step`); Test `tests/enclosure/test_airq_mini_a.py`.

**Interfaces:**
- Parameters from `PLUG_A` (`plug_w`, `plug_out`, `plug_t`, `plug_up`, `plug_head_dn`, `plug_down`, `cable_d`) and derived `head_*`, `drop_*`, `step_*`, `cab_*` (as B's `well_*`/`cab_*`).
- `_well`: a well block on the base from the floor behind the board's rear edge (`clr_align`) round the head and drop; the head and drop cuts through to the back face and to the board's edge; the drop's roof at the head is the head's floor (no ceiling); the head's ceiling comes from the hood (below); the channel down the back face from the drop's bottom with lips leaving `cable_d - 0.4`; the notch through the foot.
- `_step`: two posts `Step post left/right` (`wall` wide) on the back wall from `panel z1` to `head z1`; the hood's top return and frame notched over `step_box` grown by `groove_play` (cut `Frame step notch` on the shell); the top tongue and groove cut away over the notch's width; the hood's frame over the notch is the head's ceiling (a vertical face in the hood's print).

- [ ] **Step 1: Failing tests:** `test_well_follows_the_plug_params` (`check_parameters`-style: evaluate the derived boxes with `plug_down` 20 and `plug_up` 3.0 in a rebuilt Script; they move by the deltas), `test_well_fits_the_envelope_and_ends_flush` (envelope + `clr_remove` inside the cuts, its rear at `D`), `test_straight_overmold_passes`, `test_well_keeps_the_port_gap` (drop cut's front ≥ `sen_y1 + PORT_GAP`), `test_step_sits_in_the_notch_with_play` (notch = `step_box` ± `groove_play` on x and z), `test_cable_path_to_the_shelf` (channel and notch continuous to z 0, lips' mouth `cable_d - 0.4`), `test_prints_without_supports` (B's test, adapted: every base join from the floor or a sketch on the back wall; every shell join from the front wall, 45° on −y, or a bridge; spans ≤ 10).
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement** (well last in `build()`, after every join it cuts through).
- [ ] **Step 4: Run all of A's fast tests and B's golden: PASS.**
- [ ] **Step 5: Commit** (`feat(enclosure): mini A down-angle plug well, stepped seam, cable channel`).

### Task 7: Build A and pass `shape_study_check`

**Files:** Modify `enclosure/src/airq_mini_a.py` (check hooks: `keepouts`, `flex_probes`, `snap_rides`, `board_bites`, `rest_bites`, `opening_probes`, `low_probes`, `board_column`, `extremes`, `antenna_probe`, `OPENINGS_IN = ("shell", "base")`); `enclosure/airq-mini-a.sc`, `enclosure/export/airq-mini-a-*` (built); Test `tests/enclosure/test_airq_mini_a.py` (SolidCraft tests, B's set adapted).

- [ ] **Step 1: Write the SolidCraft tests** (skipped without the CLI): build and bbox (W, D, H ± 0.05), no interference, shell rests on the base, way on clear, snap flex room, board goes in (bites only in `board_grip`), tongue bites only in `rest_grip`, windows and labels touch the shell exactly, SEN66 extremes, nothing open under 10 mm, every pair checked, apart ≥ 20, antenna reported, open areas ≥ minimums.
- [ ] **Step 2: Build** (check memory): `uv run --with pyyaml python enclosure/build.py airq-mini-a`. Expected: bodies `shell base window_co2 window_pm label_co2 label_pm`, size about 72.45 × 45.3 × 38.48, 12 exports, each reopening with one part.
- [ ] **Step 3: Run the check tests** (one heavy run; may take ~15 min): `uv run --with pytest --with pyyaml pytest tests/enclosure/test_airq_mini_a.py -v`. Fix each fault in the generator, rebuild, rerun.
- [ ] **Step 4: Measure the label strokes** on the built hood (B's `test_label_stroke_measured` pattern): ≥ 0.8.
- [ ] **Step 5: Commit** (`build(enclosure): mini A revision built and checked`).

### Task 8: Holder test print (`airq_mini_a_holders.py`)

**Files:** Create `enclosure/src/airq_mini_a_holders.py` (B's holders pattern: `M.params(s)`, `HB.hood_and_lbase(..., plate="fillet")`, A's `_board_holding`, `_tongue_holding`, `_sen66_cradle`, then box ∩ body pieces); Modify `encbuild.py` (register `airq-mini-a-holders`); Create `tests/enclosure/test_airq_mini_a_holders.py`; built `.sc` and exports.

**Interfaces:** pieces `post` (the base's rear-left corner: the RL post with its ledge, crush rib and lead-ins, floor margin `hd_m` 2.0; the real board's corner goes in), `tongue` (the base floor round both tongue grooves and their ribs; the real tongue slides in), `cradle` (a corner of the SEN66 cradle at full rib height); all floor down, `PRINT_PARTS` turns `[]`.

- [ ] **Step 1: Failing tests:** `test_uses_a_values` (every parameter equal to `airq_mini_a`'s), `test_pieces` (three bodies, each within its box), `test_registered`, `test_print_time_budget` (pieces' total volume ≤ 6 cm³ as a stand-in for ≤ 45 min).
- [ ] **Step 2: Run, FAIL. Step 3: implement. Step 4: build (memory check) and run: PASS.**
- [ ] **Step 5: Commit** (`feat(enclosure): mini A holder test print`).

### Task 9: Slicing (`slice_shape_study.py`)

**Files:** Modify `enclosure/print/slice_shape_study.py` (`JOBS` += `"a-holders"`; `JOB_PROCESS["a"] = "b1"`, `JOB_PROCESS["a-holders"] = "b1"`; `JOB_FILAMENTS["a"] = ("avocado", "clear", "black")`, `["a-holders"] = ("avocado",)`; `shell_name("a")` = `"airq-mini-a hood + windows + labels"`; a holders job generalised by model); `FLOATING_ACCOUNTED` entries for A; Modify `tests/enclosure/test_shape_study_slice.py` (A: three filaments, labels on filament 3, no support, textured plate; A holders); outputs `enclosure/print/airq-mini-a.p1s.gcode.3mf`, `airq-mini-a-holders.p1s.gcode.3mf`.

- [ ] **Step 1: Update the tests** for A's new project (no support, three filaments, plates) and the holders project. **Step 2:** run: FAIL.
- [ ] **Step 3: Implement**, then `python enclosure/print/slice_shape_study.py --model a --model a-holders`. B's projects untouched (`git diff --stat enclosure/print/airq-mini-b*` empty).
- [ ] **Step 4: Run the slice tests: PASS.** Record plates, layers, times and grams for the README.
- [ ] **Step 5: Commit** (`feat(print): slice mini A revision and its holder test`).

### Task 10: Renders

**Files:** Modify `docs/user-guide/tools/shape_study_render.py` (A's layout `SLA1.layout_a1`; outputs `study_a1.png`, `study_a1_back.png`, `study_a1_exploded.png`; labels black); new images in `docs/user-guide/img/`.

- [ ] **Step 1:** `uv run --with pyvista --with pyyaml python docs/user-guide/tools/shape_study_render.py` (memory check). **Step 2:** look at each image: rounds read round, labels black, bands as designed, the step on the back. **Step 3: Commit** (`docs(enclosure): mini A revision renders`).

### Task 11: README section and `mini-a.md`

**Files:** Modify `enclosure/README.md` (new "### airq-mini-a revision 1 (hood and L-base)" after B's revision sections: parts table, size, print table from Task 9, holder test checks, assembly, opening, USB-C cable limits, first-print checks; mark the older A paragraphs under "Printing" and "Assembly and taking apart" as the first build); Create `docs/user-guide/sections/mini-a.md`.

- Assembly order (no part hangs on its cable): 1 GH into the SEN66; 2 SEN66 into its cradle; 3 Qwiic into the tongue; 4 tongue down into its grooves; 5 board onto its posts (front corners first under the lead-ins, then press the rear corners down past the crush ribs); 6 GH's free end into J2, Qwiic's into J4 from the left, spares into the slack bay; 7 hood straight down until both snaps click; 8 USB-C (down-angle) through the back into J1, cable pressed into the channel to the notch.
- Opening: unplug USB-C; free both snaps together with two 2–3 mm screwdrivers through the floor slots, lift a millimetre; lift the hood off; unplug J2 and J4; lift the board; the tongue; the SEN66.
- `mini-a.md`: the builder's print steps (files, AMS mapping, holder test first), the assembly and opening above, the first-print checks, and A's BOM lines that differ from B: a **down-angle** ("up/down angle") USB-C cable within `PLUG_A`'s limits (B needs a side-angle one), the Qwiic 50 mm (A's route) where B uses 100 mm.

- [ ] **Step 1:** write both. **Step 2:** check every number against the built design and the slice (grep the README for A's values). **Step 3: Commit** (`docs(enclosure): mini A revision print and assembly guide`).

### Task 12: B unchanged, push and draft PR

- [ ] **Step 1:** `test_mini_b_golden.py` PASS; `uv run --with pyyaml python enclosure/build.py airq-mini-b --no-commit` and compare `.build` output to the committed `airq-mini-b.sc` with `encbuild.same_contents` (memory check first); `git diff --stat claude/mini-enclosure-design-426a68 -- enclosure/airq-mini-b* enclosure/export/airq-mini-b* enclosure/print/airq-mini-b* enclosure/src/airq_mini_b*` empty.
- [ ] **Step 2:** run the whole enclosure fast suite: `uv run --with pytest --with pyyaml pytest tests/enclosure -v -m "not slow"` (or the files touched): PASS.
- [ ] **Step 3:** `git push -u origin claude/mini-a-rework-59a8b3`; `gh pr create --draft --base claude/mini-enclosure-design-426a68` with a summary ending "🤖 Generated with [Claude Code](https://claude.com/claude-code)"; bind it with the ccd_pr tools.
