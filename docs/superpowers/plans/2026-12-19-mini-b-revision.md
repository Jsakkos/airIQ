# airQ mini B, revision 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rework shape-study model B into a hood plus an L-shaped base (the floor and the back wall) that prints with no
supports on the textured plate. The unit can be lifted by the hood. The base holds the board by itself. A side-angle
USB-C plug and its cable run down the back to the shelf. Black inlaid labels and wraparound hole bands finish the look.
Add a 30-minute joint test print and reslice for three filaments.

**Architecture:** Model A and the shape study's B layout (`shape_layout.layout_b`) stay as they are. A new pure module,
`shape_layout_b1`, derives revision 1's layout from them: case size, rounds, plug envelope, well and channel boxes, and
hole bands. A new SolidCraft helper module, `hood_base`, holds the revision's form: the hood with its back frame and
grooves, the L-base, plate bevels, locking snaps and inlaid labels. `airq_mini_b` is rebuilt on top of both modules.
`shape_study_check` learns to take a model's own part list and flex probes. A small generator, `airq_mini_b_joint`,
builds the joint test.

**Tech Stack:** Python 3 (uv), PyYAML, pytest, SolidCraft CLI 0.51.2, pyvista (renders), Bambu Studio 02.06 CLI.

**Spec:** `docs/superpowers/specs/2026-12-19-mini-b-revision-design.md` (and, for whatever it leaves unchanged, `docs/superpowers/specs/2026-12-17-mini-shape-study-design.md`)

## Global Constraints

- Model A does not change. `airq_mini_a`'s script hash is pinned before any edit (Task 1), and `git diff --stat` must show no change to `enclosure/airq-mini-a.sc`, `enclosure/export/airq-mini-a-*` or `enclosure/print/airq-mini-a.p1s.gcode.3mf`. `shape_study.py` and `shape_layout.py` are imported, not edited. New helpers go in new modules.
- Body names stay `shell` (the hood) and `base`, so `shape_study_check` keeps working. In prose, the shell is the "hood".
- No support anywhere. Every overhang is ≥ 45° from horizontal, or a bridge ≤ 10 mm held at both ends. B's `PRINT_UNSLOPED` is `{}`. Every bridge is in `PRINT_BRIDGES` with its span expression.
- Print orientations: the hood prints front face down (`turns [("x", 90)]`, as today). The base prints floor down (`turns []`).
- Fits from `clearances.py`: `clr_align` 0.15, `clr_remove` 0.20, `clr_snap` 0.25, `wall` 1.8. Next to any wall with holes, the gap is `clr_remove + 0.5` (param `clr_holes`).
- Form: `r_plan` 6.0 and `r_top` 4.0. The rounds on plate-side edges end in a 45° bevel (no layer overhangs more than 45°). The base's `reveal` stays 0.6.
- Size: W = `layout_b().W + 5.0`, with the extra width on +x (toward J1); board, SEN66 and tongue positions are unchanged. D = `board_y1 + plug_out + clr_remove`, so the plug envelope ends flush with the back face. H = `layout_b().H`.
- Plug envelope, from J1's mouth (y = `board_y1`) on J1's axis: `plug_w` 7.5 (x), `plug_out` 12.0 (y), `plug_up` 7.0 above and `plug_down` 24.0 below the axis (z), cable `cable_d` 4.5. Straight overmold `usb_w` 12.1 × `usb_h` 6.5 must also pass.
- Snaps: each holds ≥ 20 N pulling the base off, and assembly strain ≤ `snapfit.STRAIN_MAX` (0.02). The catch face is square (90°). Release is through a slot in the base's underside with a 2–3 mm flat screwdriver.
- Hole bands: ⌀2.2 holes (`hole_d`) at 3.5 hex pitch (`hole_pitch`), in whole rows, centred on each flat, with the same row heights on both faces a band spans. Intake (front + right) ≥ 155 mm²; outlet (left + back) ≥ 296 mm². Air rules: lowest opening ≥ 10 mm up; intake and outlet on different faces, ≥ 20 mm apart; nothing faces up.
- Labels: "CO₂" and "PM2.5", flush inlays 0.6 deep (`label_depth`) as bodies `label_co2` and `label_pm`, exported with the hood. Every stroke ≥ 0.8 mm, the subscript included.
- Generator rules (enclosure/README.md "Writing a generator"): every size is a `Script.param` with a source comment; features, sketches and bodies are named; sketches end at dof 0; designs are registered in `encbuild.DESIGNS`.
- Tests: `uv run --with pytest --with pyyaml pytest tests/enclosure/<file> -v`. Build: `uv run --with pyyaml python enclosure/build.py <design>`.
- Commits end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Never use bare `git stash` in this worktree.

## Review Focus

- **A real side-angle plug is not the modelled envelope.** Plugs vary by about ±1 mm. The well's size must come from parameters, so a measured cable is a one-line change. → Task 1, `test_plug_envelope_is_parametric`.
- **The board drops out when the base is tipped.** A channel that only guides lets the board slide. The detent must stand proud of the channel wall by ≥ 0.2 mm, the board must pass it with strain ≤ 0.02, and it must sit on the board's bare edge strip, not on a part. → Task 4, `test_board_detent_grips`.
- **The hood binds on the back wall's edges.** The groove's play is `clr_snap` per side, and the hood's way on is swept with the back wall in place. → Task 5, `test_shell_way_on_is_clear`, which now includes the base's back wall.
- **The black label bleeds into the clear window, or the label stays unreadable.** The inlays sit ≥ `WEB` from each window, and the measured stroke at the chosen cap height is ≥ 0.8. → Task 2, `test_label_stroke_measured`.
- **The joint test does not match the real joint.** It must use the same helper calls and parameter values as B. → Task 3, `test_joint_uses_b_values`.

---

### Task 1: Revision 1's layout (`shape_layout_b1.py`)

**Files:**
- Create: `enclosure/src/shape_layout_b1.py`
- Test: `tests/enclosure/test_shape_layout_b1.py`
- Create: `tests/enclosure/test_mini_a_golden.py`: `test_model_a_unchanged` asserts `sha256(json.dumps(airq_mini_a.build().to_dict(), sort_keys=True))` equals today's hash, computed before any other edit (the `test_snapfit.script_hash` pattern; not added to `test_snapfit.MODS`, whose other tests call `build(fastener_free=True)`).

**Interfaces:**
- Consumes: `shape_layout.layout_b()`, `SL.place`, `SL.apply`, `SL.board_local`, `SL.keepouts`, `SL.WEB`, `SL.OPEN_MIN`, `SL.SEP_MIN`, `SS.hex_grid`, `SS.field_area`, `board_sources.MAIN`, `clearances`.
- Produces:
  - `FORM = {"r_plan": 6.0, "r_top": 4.0, "frame_lip": 1.0, "clr_holes": CLR_REMOVE + 0.5}`.
  - `PLUG = {"plug_w": 7.5, "plug_out": 12.0, "plug_up": 7.0, "plug_down": 24.0, "cable_d": 4.5}`.
  - `layout_b1() -> Layout` (`@lru_cache`): `dataclasses.replace(layout_b(), name="b1", W=..., D=..., r_plan=6.0, snap_sides=(), openings=...)`. Poses are unchanged. `openings` holds the bands' pieces (kinds `intake`, `outlet`) plus the fixed openings from `layout_b()` (windows, light, usb).
  - `panel(lay) -> (x0, x1, z0, z1)`: the back wall's face inside the hood's frame. x runs from `r_plan + frame_lip` to `W - r_plan - frame_lip`. z runs from `reveal` to `H - r_top - frame_lip`.
  - `well_box(lay) -> Box`: the envelope placed on J1's mouth, grown by `clr_remove` on each side. Its y runs from `board_y1` to `D`.
  - `cable_path(lay) -> tuple[Box, ...]`: the ⌀`cable_d` channel's boxes, from the well's bottom down the back face to z 0, then out through the foot.
  - `bands(lay) -> dict[str, list[tuple[str, tuple]]]`: `{"intake": [(face, (u0, u1, z0, z1)), ...], "outlet": [...]}`, as numbers.
  - `band_rows(z0: float, z1: float) -> list[float]`: hole-centre heights for whole hex rows inside z0..z1.
  - `band_centres(lay) -> dict[str, list[tuple[str, list[tuple[float, float]]]]]`: `{"intake": [(face, [(u, z), ...]), ...], "outlet": [...]}`, every hole's centre (u along x on front/rear, along y on left/right), the light window's neighbours already dropped. `open_area_b1` counts these.
  - `open_area_b1(lay, kind) -> float`.

- [ ] **Step 1: Pin A.** Compute the hash on the untouched tree, write `test_mini_a_golden.py` with it, and run it. Expected: PASS.
- [ ] **Step 2: Write the failing tests** in `test_shape_layout_b1.py`:
  - `test_size_grows_right_and_back`: `lay.W == approx(layout_b().W + 5.0)`, `lay.D == approx(board_y1 + 12.0 + 0.2)`, `lay.H == layout_b().H`, and the board, SEN66 and tongue poses equal `layout_b()`'s.
  - `test_plug_envelope_is_parametric`: with `PLUG` patched to `plug_out` 13.0, `well_box` grows by 1.0 in y and D grows by 1.0.
  - `test_well_on_the_back_panel`: `panel(lay)[0] + WEB <= well_box[0]` and `well_box[3] + 1.2 <= panel(lay)[1]`. The well's x is centred on J1's axis. `well_box[1] == approx(board_y1)` and `well_box[4] == approx(D)`.
  - `test_straight_overmold_passes`: the 12.1 × 6.5 overmold section, turned (6.5 along x, 12.1 along z) and grown by `clr_remove`, lies inside the union of the well's section and the USB opening's.
  - `test_cable_reaches_the_shelf`: the boxes of `cable_path` chain from the well's lowest z to z 0. Every box is ≥ `cable_d + 2 * clr_remove` across. None of them overlaps `SL.part_boxes(lay)` or any outlet band piece.
  - `test_bands_are_whole_matching_rows`: each band's two faces have equal `band_rows`. Each face's holes are centred on its flat to within 0.01. No hole lies past a flat's end (`r_plan` from each corner, `r_top` from the top).
  - `test_intake_band_wraps_front_right`: the intake faces are `{"front", "right"}`. Its lowest row's hole edge is ≥ the windows' top + `WEB`. Its top hole edge is ≤ `H - r_top`. The light window lies inside the band's z span, and no hole lies within `WEB` of it.
  - `test_outlet_band_wraps_left_back`: the outlet faces are `{"left", "rear"}`. The rear piece lies on `panel(lay)`, ≥ `WEB` from `well_box`, `cable_path` and the USB opening. The lowest hole edge is ≥ 10.0.
  - `test_band_areas`: `open_area_b1(lay, "intake") >= 155.0` and `open_area_b1(lay, "outlet") >= 296.0`.
  - `test_air_rules`: intake and outlet share no face. The nearest distance between their holes, measured through the case as `SL.box_gap`, is ≥ 20.0.
  - `test_layout_b_unchanged`: `SL.layout_b()` equals the value pickled into the test as today's `(W, D, H, r_plan, openings)` (guards the shared module).
- [ ] **Step 3: Run** `pytest tests/enclosure/test_shape_layout_b1.py -v`. Expected: FAIL, `ModuleNotFoundError: shape_layout_b1`.
- [ ] **Step 4: Implement `shape_layout_b1.py`.** Band heights:
  - Intake: rows from `max(windows' top + WEB, ...)` up to `H - r_top`.
  - Outlet: rows from `OPEN_MIN` up to the SEN66 outlet port's top. If the outlet falls short of 296 mm², it may grow taller, keeping the 20 mm rule.

  Columns per face: `floor((flat_len - hole_d) / hole_pitch) + 1` on even rows and one fewer on odd rows, centred. On the front, the flat ends WEB short of the windows on +x. Holes within `WEB` of the light window are dropped.
- [ ] **Step 5: Run** both test files. Expected: PASS. `SL.layout_b()` and A's hash are unchanged.
- [ ] **Step 6: Commit:** `feat(enclosure): mini B revision 1 layout: size, plug well, cable path, hole bands`.

### Task 2: Hood and L-base helpers (`hood_base.py`)

**Files:**
- Create: `enclosure/src/hood_base.py`
- Test: `tests/enclosure/test_hood_base.py` (fast tests on the commands; SolidCraft tests skip without the CLI, as in `test_airq_mini_b.py`)

**Interfaces:**
- Consumes: `sclib.Script`, `shape_study.rounded_block`, `_ensure`, `hex_grid`, `snapfit.E_PETG`, `snapfit.STRAIN_MAX`, and Task 1's `FORM` and `panel`.
- Produces (every name a parameter expression; nothing is positioned by a bare number):
  - `hood_params(s)`: `r_top` 4.0, `frame_lip` 1.0, `groove_d` 1.2 (the back wall's edge tongue reaches into the frame this far), `groove_play` = `clr_snap`, `plate_bevel` 1.0 (the 45° bevel where a round meets the plate), `clr_holes` = `clr_remove + 0.5`, `label_depth` 0.6.
  - `hood_and_lbase(s, W, D, H)`: bodies `shell` and `base`.
    - The hood is the rounded block shelled to `wall`, open at the bottom (skirt ending `reveal` up) and at the back inside the frame. Its frame returns `frame_lip` past the back rounds, its inside sloped 45°.
    - Each side of the frame carries a vertical groove `groove_d + groove_play` deep, open at the bottom. The top return has a matching horizontal groove.
    - The base is the foot and floor (as `SS.shell_and_base`'s base, with rim) plus a back wall `wall` thick filling `panel`, flush with the hood's back face. The wall's side and top edges carry tongues `groove_d` into the grooves.
    - The front perimeter of the hood and the floor perimeter of the base end in `plate_bevel` 45° bevels.
  - `lock_snap_specs(v) -> dict` with keys `strain`, `hold_n`, `push_n`.
    - The tab is a cantilever `snap_len` wide, `wall` thick, `snap_arm` long, on the hood's side wall. Its catch is `lock_d` deep (param, 0.6) with a square face and a 45° lead-in.
    - `strain = 1.5 * t * lock_d / L**2`.
    - `hold_n = TAU_PETG * snap_len * lock_h`, with `TAU_PETG = 20.0` MPa (a conservative PETG shear strength; source comment) and `lock_h` (param, 1.2) the catch lip's height.
    - `push_n` (assembly) is `hand_snap_specs`' release formula with `lock_d`.
  - `lock_snap(s, side: str, at: str, z: str)`: the tab on the hood's `side` wall, centred `at` along y. The catch pocket is in the base's rim. A release slot through the base's floor under the tab is `release_w` 3.2 × `release_t` 1.2, so a screwdriver pushes the tab out of its catch.
  - `lock_flex_room(s, side, at, z) -> tuple[str, ...]`: the air the tab flexes into, as `SS.snap_flex_room` does.
  - `inlay_labels(s, items)`: `items` as `SS.labels`. Each text cuts `label_depth` from `shell` and fills body `label_co2` or `label_pm` with the same sketch (touching, as `SS.clear_window`).
  - `STROKE_K = 0.135`: the built-in font's stroke per unit of cap height (measured on the shape study; Step 1's SolidCraft test re-measures it). `label_size_ok(v) -> bool`: `STROKE_K * label_h >= 0.8` and `STROKE_K * label_sub_h >= 0.8`.
  - `band_holes(s, tag, face, centres: list[tuple[float, float]], target, at=None) -> int`: cuts `hole_d` holes through the wall `face` at Task 1's `band_centres` (numbers, 4 decimals), as `SS.hole_field` cuts them; returns the count.

- [ ] **Step 1: Write the failing tests:**
  - `test_lock_snap_holds_20_n`: in a script with `form_params` plus `hood_params`, `lock_snap_specs(s.v)["hold_n"] >= 20.0` and `["strain"] <= snapfit.STRAIN_MAX`.
  - `test_frame_slopes_45`: every sketch named `Frame * outline` has its inner edge at 45° (from its points).
  - `test_bevels_on_plate_edges`: chamfers `Hood plate bevel` and `Base plate bevel` exist with distance `plate_bevel`, and no fillet touches z 0 (base) or y 0 (hood).
  - `test_label_sizes_print`: `label_size_ok(s.v)`.
  - `test_label_stroke_measured` (SolidCraft): extrude the text "I" at cap height 6.0 and measure the body's x extent. It equals `STROKE_K * 6.0` to within 0.03.
  - `test_hood_and_lbase_build` (SolidCraft): on a 51 × 45 × 76 case, `shell` and `base` exist and do not interfere, and the base's back wall fills the frame flush (their back faces at y = D to within 0.01).
  - `test_shape_study_untouched`: `git diff --quiet -- enclosure/src/shape_study.py enclosure/src/shape_layout.py` returns 0.
- [ ] **Step 2: Run.** Expected: FAIL, `ModuleNotFoundError: hood_base`.
- [ ] **Step 3: Implement `hood_base.py`.** Build the hood as the rounded block shelled from the bottom face. Then cut the back opening (`panel` less `groove_play`) through the back wall, leaving the frame. Cut the 45° frame slope with a sketch on the y-z plane extruded along the frame.
- [ ] **Step 4: Run.** Expected: PASS (the SolidCraft tests skip without the CLI). If `label_size_ok` fails at the measured `STROKE_K`, raise `label_h` and `label_sub_h` to `ceil(0.8 / STROKE_K * 10) / 10` (6.0 at K 0.135).
- [ ] **Step 5: Commit:** `feat(enclosure): hood and L-base form helpers: frame, grooves, bevels, locking snaps, inlays`.

### Task 3: Joint test print (`airq_mini_b_joint.py`)

The owner prints this before the full B. It goes early so they can print it while the rest is built.

**Files:**
- Create: `enclosure/src/airq_mini_b_joint.py`
- Modify: `enclosure/src/encbuild.py` (`DESIGNS`: `"airq-mini-b-joint": "airq_mini_b_joint"`)
- Create (built): `enclosure/airq-mini-b-joint.sc`, `enclosure/export/airq-mini-b-joint-{hood,base}.{3mf,step}`
- Test: `tests/enclosure/test_airq_mini_b_joint.py`

**Interfaces:**
- Consumes: Task 1's `layout_b1`, `PLUG`, `FORM`; Task 2's `hood_params`, `hood_and_lbase`, `lock_snap`; B's parameter values, read from `airq_mini_b` constants or Task 1 so both builds share one source.
- Produces in `hood_base.py` (Task 4 uses them for B): `channel_params(s)` (`slot_t` 1.2, `slot_gap` `board_t + 2 * clr_align`, `detent_h` 0.3, `detent_arm` param, `detent_w` param) and `board_channel(s, tag, x0, y_edge, z0, z1, target)`: a channel on the back wall's inside taking the board's rear edge, `slot_gap` wide, its lip on the bare face sprung (a cantilever `detent_arm` long) with a `detent_h` bump and 45° lead-ins both ways.
- Produces: `DESIGN = "airq-mini-b-joint"`, `PRINT_PARTS = {"hood": {"turns": [("x", 90)]}, "base": {"turns": []}}`, and `build() -> Script`. The script holds:
  - a 22 mm-high cut of the hood's back-right corner: side wall, frame, groove, one lock snap;
  - the matching corner of the L-base: floor, rim, back-wall edge tongue, catch, release slot;
  - a 15 mm length of the board's back-wall channel with its detent, which takes the real board's edge.

- [ ] **Step 1: Write the failing tests:**
  - `test_joint_uses_b_values`: every parameter the joint shares with B (`wall`, `groove_d`, `groove_play`, `frame_lip`, `lock_d`, `lock_h`, `snap_len`, `snap_arm`, `slot_gap`, `detent_h`) equals the value `hood_base`'s param helpers and `layout_b1` give (B is rebuilt in Task 4, which adds the same test against B's build).
  - `test_joint_is_small`: each part's bounding box is ≤ 30 × 30 × 25. Estimated volume ≤ 6 cm³ (about 30 minutes on the P1S).
  - `test_registered`: `encbuild.load("airq-mini-b-joint")` works and `EXPORTS` lists four files.
  - `test_joint_builds` (SolidCraft): the two parts do not interfere when assembled. The hood corner's way on (a downward sweep) is clear.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement** by calling Task 2's helpers on a full-size B case, then intersecting each body with its test-piece box.
- [ ] **Step 4: Build** with `uv run --with pyyaml python enclosure/build.py airq-mini-b-joint` and run the tests. Expected: PASS, with four exports written.
- [ ] **Step 5: Commit:** `feat(enclosure): mini B joint test print`.

### Task 4: Rebuild model B (`airq_mini_b.py`)

**Files:**
- Modify: `enclosure/src/airq_mini_b.py`
- Modify: `enclosure/src/hood_base.py` (add `usb_opening(s, x, z, target, turned=False)`, as `SS.usb_opening` with a target)
- Modify: `enclosure/src/shape_study_check.py` (only: `PARTS`/`SHELL_PARTS` read as `getattr(mod, ...)` with today's tuples as defaults, in `exclusions`, `sweep_chunks`, `contract_faults` and wherever else they are used, so B's label bodies pass the contract; A's results unchanged)
- Modify: `tests/enclosure/test_airq_mini_b.py`
- Rebuilt: `enclosure/airq-mini-b.sc`, `enclosure/export/airq-mini-b-*`

**Interfaces:**
- Consumes: Task 1 (`layout_b1`, `panel`, `well_box`, `cable_path`, `bands`); Task 2 (all of it).
- Produces (the contract `shape_study_check.CONTRACT_ATTRS` asks for, plus):
  - `LAYOUT = SLB1.layout_b1()`.
  - `PARTS = ("shell", "base", "window_co2", "window_pm", "label_co2", "label_pm")`.
  - `SHELL_PARTS = ("shell", "window_co2", "window_pm", "label_co2", "label_pm")`.
  - `PRINT_PARTS` adds `label_co2` and `label_pm` (`turns [("x", 90)]`, `ref "shell"`).
  - `PRINT_UNSLOPED = {}`.
  - `PRINT_BRIDGES`: name → span expression, every span ≤ 10.
  - `keepouts(s)` adds `ko_plug_side` (`well_box` less `clr_remove`) and `ko_cable` (`cable_path`).
  - `flex_probes(s) -> list[dict]`: the lock snaps' flex rooms.

- [ ] **Step 1: Update the tests.** Remove the tests of features that go away: `test_board_prongs_have_lead_ins`, the roof-rib half of `test_shell_prints_front_face_down_without_supports`, and `test_hand_snap_on_the_side_walls_toward_the_rear`. Add or change:
  - `test_envelope_matches_layout`: W, D and H from `layout_b1()`.
  - `test_prints_without_supports`: `M.PRINT_UNSLOPED == {}`. Every `join` box on `shell` either starts in the front wall (`y0 <= wall`) or carries a 45° chamfer on its −y underside, and every `join` on `base` either starts on the floor or on the back wall, or carries a 45° chamfer. `all(V(span) <= 10.0 for span in M.PRINT_BRIDGES.values())`.
  - `test_board_detent_grips`: the back-wall channel spans z from above J1's opening + `clr_remove` to `board_z1 - 3`, and from `board_z0 + slot_h` to the well's top − `clr_remove`. It is `slot_gap` wide. Its detent stands `detent_h` ≥ 0.2 into the channel, on the board's bare face, at a y on the board's edge strip with no parts (`board_sources` keep-out). Detent strain `1.5 * slot_t * detent_h / detent_arm**2 <= 0.02`.
  - `test_front_rib_locates_the_top_corner`: rib `Board front locator` grows from the front wall (`y0 <= wall`), stops `clr_align` from the board's front edge and top end, and is `slot_gap` wide.
  - `test_clearance_beside_holes`: every gap between a rigid part's box and a wall with a band piece is ≥ `clr_holes`.
  - `test_usb_well_and_channel_on_the_base`: features `USB opening`, `Plug well` and `Cable channel` cut `base`, and nothing cuts `shell` there. The channel's lips leave a mouth `cable_d - 0.4` wide (press-in). A `Cable notch` runs through the foot.
  - `test_labels_are_inlays`: the bodies `label_co2` and `label_pm` exist, the text sketch is cut `label_depth` from the shell, and each label is ≥ `WEB` from its window.
  - `test_print_parts_cover_every_body`: `set(M.PRINT_PARTS) == set(s.bodies)`.
  - Keep and pass unchanged: windows, button, tongue, SEN66 cradle, slack bay, tip stability and contract tests.
- [ ] **Step 2: Run** `pytest tests/enclosure/test_airq_mini_b.py -v`. Expected: the new tests FAIL.
- [ ] **Step 3: Rebuild `build()`** in `airq_mini_b.py`:
  - Use `SS.form_params(s, over={"r_plan": (6.0, ...), "r_top": (4.0, ...)})`, then `hood_params`, then `hood_and_lbase(s, "W", "D", "H")`.
  - Delete the board's top rib and prongs. Add the front locator rib and the back-wall channel with its detent (on `base`). Keep the floor slots.
  - Cut the USB opening from `base` with `hood_base.usb_opening(..., target="base", turned=True)`. Then add the plug well, cable channel and notch.
  - Use Task 3's `channel_params` and `board_channel` for the back-wall channel; add `test_joint_uses_b_values` here against B's build.
  - Replace `_hole_fields` with `band_holes` from `bands(lay)`. The rear piece cuts `base`; the others cut `shell`.
  - Call `inlay_labels` instead of `SS.labels`.
  - Replace `hand_snap` with `lock_snap` on left and right, at z below `OPEN_MIN`, off the SEN66's outlet port and the cradle.
  - Rewrite the `PRINT_BRIDGES` comments to say why each span prints.
- [ ] **Step 4: Build and run:** `uv run --with pyyaml python enclosure/build.py airq-mini-b`, then the fast tests. Expected: PASS. A's hash test still passes.
- [ ] **Step 5: Commit:** `feat(enclosure): mini B revision 1: hood and L-base, no supports, board held by the base, cable route`.

### Task 5: The check for revision 1 (`shape_study_check.py`)

**Files:**
- Modify: `enclosure/src/shape_study_check.py`
- Modify: `tests/enclosure/test_airq_mini_b.py` (the SolidCraft tests at the end of the file)

**Interfaces:**
- Consumes: Task 4's `PARTS`, `SHELL_PARTS`, `flex_probes`, `keepouts` and `opening_probes`.
- Produces:
  - (Task 4 already made `PARTS`/`SHELL_PARTS` per module.) `shape_study_check` uses `mod.flex_probes(s)` when the module defines it.
  - A's check output is unchanged: A defines none of these, so the defaults apply.

- [ ] **Step 1: Write the failing tests** (they skip without the CLI):
  - `test_shell_way_on_is_clear`: the sweep of `SHELL_PARTS` straight down covers the base's back wall in its grooves and finds 0 interference.
  - `test_plug_envelope_fits`: `ko_plug_side` has 0 interference with `base` and with `ref_main`, apart from the mouth face, which touches.
  - `test_cable_path_clear`: `ko_cable` has 0 interference with every part.
  - `test_board_goes_in`: the board, lowered into the floor slots and back channel, interferes only with the detent bumps, each by ≤ `detent_h`.
  - `test_labels_touch_the_shell_exactly`: like `test_windows_touch_the_shell_exactly`, for `label_co2` and `label_pm`.
  - `test_open_areas_measured`: intake ≥ 155 and outlet ≥ 296, measured as today.
  - Keep: `test_no_interference_with_the_references`, `test_sen66_depth_extremes_fit`, `test_nothing_opens_below_10_mm`, `test_intake_and_outlet_apart`, `test_antenna_distance_reported`, `test_every_pair_was_checked`.
- [ ] **Step 2: Run** `pytest tests/enclosure/test_airq_mini_b.py -v -k "check or way_on or plug or cable or labels"`. Expected: FAIL.
- [ ] **Step 3: Implement** the `getattr` defaults and B's probes. Update the module docstring's contract paragraph.
- [ ] **Step 4: Run** the whole check for A and B: `pytest tests/enclosure/test_airq_mini_a.py tests/enclosure/test_airq_mini_b.py -v`. Expected: PASS. A's results are unchanged.
- [ ] **Step 5: Commit:** `test(enclosure): the shape-study check takes B revision 1's parts, plug and cable probes`.

### Task 6: Renders and README

**Files:**
- Modify: `docs/user-guide/tools/shape_study_render.py` (it takes B's six bodies: labels black `#1a1a1a`; and an `exploded=True` view, hood raised 40 mm)
- Create: `docs/user-guide/img/study_b1.png`, `study_b1_exploded.png`, `study_b1_back.png` (the back: well, channel, outlet band)
- Modify: `enclosure/README.md`, section "Shape study"

- [ ] **Step 1: Render** with `uv run --with pyvista --with pyyaml python docs/user-guide/tools/shape_study_render.py`. Expected: three PNGs. Look at each and confirm the bands, frame seam, labels and cable channel can be seen.
- [ ] **Step 2: Write the README's B part:**
  - the parts and colours (avocado, clear, black), printing on the textured plate, no supports;
  - the joint test first: what to check (snap clicks and holds; the board edge goes past the detent and stays);
  - assembly: cables plugged first, board into the base, tongue clipped into the hood, hood slid down until both snaps click;
  - opening: a 2–3 mm flat screwdriver into each slot underneath;
  - the cable route: a side-angle ("left/right angle") USB-C plug, not "up/down"; a straight cable works meanwhile;
  - the size against the shape study's B.
- [ ] **Step 3: Commit:** `docs(enclosure): mini B revision 1 renders and guide`.

### Task 7: Slice for the textured plate with three filaments

**Files:**
- Modify: `enclosure/print/slice_shape_study.py`
- Create: `enclosure/print/black_petg_matte.filament.json`, `enclosure/print/shape_study_b1.process.json`
- Create: `enclosure/print/airq-mini-b-joint.p1s.gcode.3mf`
- Rebuilt: `enclosure/print/airq-mini-b.p1s.gcode.3mf`
- Delete: `enclosure/print/airq-mini-ab.p1s-smooth.gcode.3mf`, `enclosure/print/shape_study_smooth.process.json`, and the `COMBINED` job and its code
- Modify: `tests/enclosure/test_shape_study_slice.py`

**Interfaces:**
- Consumes: Task 4's and Task 3's exports.
- Produces:
  - `PROCESS_B1_CHANGES = {**PROCESS_CHANGES, "enable_support": "0"}`, with the four tree-support keys removed. A keeps `PROCESS_CHANGES` and its committed project is not resliced.
  - `BLACK_NAME = "Bambu PETG Matte (black)"`, `BLACK_PARENT = AVOCADO_PARENT`, `BLACK_COLOUR = "#1A1A1A"`.
  - The filament map: avocado 1, clear 2, black 3 (labels).
  - Flush volumes: into black 200, black into clear 600, black into avocado 300; the rest as today.
  - `CALIBRATION = {"avocado": {}, "clear": {}, "black": {}}`: the owner's calibrated values (`nozzle_temperature`, `filament_flow_ratio`, `pressure_advance`, `filament_retraction_length`), merged into each filament's changes. While a dict is empty, the README says that profile still uses Bambu's defaults.
  - `read_user_calibration(name: str) -> dict`: reads those four keys from `%APPDATA%\BambuStudio\user\<id>\filament\<name>.json` when it is there.
  - A CLI flag `--calibrated` folds those values into `CALIBRATION`.
  - Jobs: `("a", "b", "b-joint")`. `a` is never resliced unless `--model a` is given.

- [ ] **Step 1: Update the tests:**
  - `test_b_has_no_support`: the committed B project's `Metadata/project_settings.config` has `enable_support` "0", and its plate G-code contains no `; FEATURE: Support` line.
  - `test_b_three_filaments`: the hood plate uses filaments 1, 2 and 3, and the base plate uses only 1.
  - `test_joint_project`: two plates (hood piece, base piece), each with G-code and no support.
  - `test_textured_plate`: `curr_bed_type` is "Textured PEI Plate" in every project.
  - `test_smooth_project_removed`: the AB file does not exist.
  - `test_calibration_folds_in`: with `CALIBRATION["black"] = {"filament_flow_ratio": "0.95"}`, the written black preset has that value and lists it in `different_settings_to_system`.
  - Keep `test_changed_settings_are_listed` for every project.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.** Then run `uv run --with pyyaml python enclosure/print/slice_shape_study.py --model b` and `--model b-joint`. Expected: both written. The CLI reports no errors and no floating regions. Report the time and grams per filament per plate.
- [ ] **Step 4: Check the preview.** Look at each plate's `Metadata/plate_*.png`. Then confirm `git diff --stat` shows no change to `airq-mini-a.p1s.gcode.3mf`.
- [ ] **Step 5: README:** add the print table (time, grams). Mapping: avocado → 1, clear → 2, black → 3. Use the textured plate. Print the joint test first. Say whether the calibrated values are in.
- [ ] **Step 6: Commit:** `feat(enclosure): slice mini B revision 1 and its joint test for the textured plate, three filaments`.

When the owner sends the calibrated preset names, run `slice_shape_study.py --calibrated --model b` and `--model b-joint`. Then commit `chore(enclosure): owner's calibrated filament values in B's print files`.
