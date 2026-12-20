# airQ mini B revision 2: implementation report

Spec: `docs/superpowers/specs/2026-12-20-mini-b-revision-2-design.md`. Binding rules:
`docs/superpowers/specs/2026-12-20-enclosure-lessons.md` and revision 1's global constraints. Branch
`claude/mini-enclosure-design-426a68`, worktree `airq-v3-enclosure-c37b12`.

## Per goal

### 1. Tongue held without a flexing part

Built (`enclosure/src/airq_mini_b.py`):

- Parameters at lines 231-255 (`tongue_slot_y0`, `tongue_veml_x0` read from interface.yaml; `tg_ledge` 1.4,
  `tg_ledge_t` 1.0, `tg_front_x1` = tongue_x0 + 14.95 - 0.5 = 17.45, `tg_front_y1` = tongue_y0 + 1.5 - clr_align =
  3.35, `tg_tail` 1.0, `tg_y1` 16.0, `tg_lead` 0.5, `tg_rceil` 1.5, `tg_rwall_t` 0.9, `tg_rib_i` 0.10, `tg_rib_l` 0.5,
  `tg_rib_rise` 0.27 (15 deg), `tg_rib_h` = 2 clr_align + i = 0.40, `tg_rib_y1` 2.5, `tg_rib_y2` 3.98). The revision 1
  clip parameters (`tg_mouth`, `tg_hook*`, `tg_clip_*`, `tg_ramp`, `tg_top_*`, `tlip_t`) are gone.
- `_tongue_holding` (line 543): `Tongue rail left` (back wall, ceiling and the 1.4 mm ledge under the part-free left
  strip), `Tongue rail right` (ceiling over the bare top, a 0.9 mm back wall, no ledge: the VEML7700 on the front edge
  sweeps the whole right end as it slides), `Tongue ledge front` (1.0 mm, in front of every part, to 0.5 short of the
  VEML7700's body), all grown from the front wall and running up to the roof; both grooves open at the back with
  `Tongue entry left/right` 0.5 mm chamfers. Crush ribs `Tongue rib left/right`: 90 deg teeth extruded along y from
  inside the front wall, with `Tongue rib left/right ramp` cuts (rise 0.27). The left rib presses down (z) on the left
  end over its ledge, the right rib presses the right end face toward the left back wall (x): both in the layer plane
  of the face-down hood print.
- `tongue_parts` (line 586): the tongue's part courtyards (U1, U2, C1, C2, J1) as world boxes from layout.yaml and the
  footprints, used by the ledge test. The 0402 courtyard is the constant `CAP_0402` (KiCad C_0402_1005Metric, not in the
  repo's library).
- `tongue_hold_specs` (line 618), with `RIB_SIGMA` (30/40/55 MPa) and `RIB_RELAX` 0.5 (line 614). Numbers:
  interference 0.10 mm; per rib 5.48 N nominal; hold 6.70 N fresh, 2.51 N worst (low yield, relaxed); push 10.2 N
  nominal, 14.1 N worst (limit 15); stiffness +x 3889, -x 30815, -y 39111, +z 10503, -z 2505 N/mm; `rib_give` 0.0094 mm
  (the walls round the ribs give 9 % of the interference).
- Qwiic plug and cable: the grooves hold only the ends (x0 to x0+1.4 and x1-1.5 to x1); J1's plug sits at the rear edge
  between them and leaves through the open back. `test_qwiic_reaches_the_tongue_with_the_shell_lifted` and the
  SolidCraft check (no interference) still pass.
- The check (`enclosure/src/shape_study_check.py`): a new optional hook `rider_bites(s)` and category `rider_grip`
  (docstring lines 24-25 and 75-77; classify branch next to `board_grip`). B's `rider_bites` (airq_mini_b.py line 923)
  names the two ribs' bites into the at-rest tongue and their volume bound. Without it the ribs' designed bite would
  read as interference.

### 2. Board top held at both corners

`_board_rear_locator` (line 657), parameters `rl_*` (lines 257-269): a fin hung from the roof at x 41.75-43.75
(clr_align right of J2's plug room), its front 45 deg from the roof (y 15.4) down to full depth (y 27.25 at z 61.95);
an arm from it at z 61.95-65.8 (under the board's top end at 65.95 and the bay), its face at x 37.5 (clr_align off the
parts face) from y 31.6 (1.5 forward of the board's rear edge) to 35.1, its front 45 deg in plan; a 0.5 mm
`prong_lead` chamfer on the arm tip's lower edge. Clear of every keep-out (J2/J4 plugs, bay, cables) by clr_align
(tested). Hood-roof option as planned; the base option stays ruled out.

### 3. SEN66 cradle

`crib_h` 12.0 (line 222; 5.0 before): the end and connector-side ribs. The port-side ribs keep `crib_ph` 4.0 under the
outlet. Drop-in from above unchanged; slack bay untouched.

### 4. Front rim

`params()` sets `plate_bevel` 0.6 for B only (line 710; hood_base's default 1.0 stays, so A and the joint test are
unchanged). The radii stay r_plan 6 and r_top 4.

What worked: 0.5 failed the shell (`solid.shell: a wall of 1.8 mm does not fit ... a wall of 0.9 mm builds`, step 271).
Reason: the shell's inward offset shortens the 45 deg facet by wall x tan(22.5 deg) = 0.746 mm on the inside (the
facet's edge at the plate moves, its tangent edge to the round doesn't), so the facet must be longer than that:
plate_bevel > 0.527. A hood-only probe built at 0.55 (0.03 mm left inside) and at 0.6 (0.10 mm left). I took 0.6, the
top of the spec's range, for margin; a test guards the inner facet (>= 0.08 mm). No fallback construction was needed.
Renders: `docs/user-guide/img/study_b1*.png` re-rendered; scratch close-ups (smooth-shaded) show the side and top front
edges reading as rounds with a thin facet line. The front-top corners keep their known small bulge.

### 5. Holder test print

`enclosure/src/airq_mini_b_holders.py`: B's parameters (`M.params`, the new function B's `build()` now calls) plus
`hd_*` piece boxes; `hood_and_lbase`, then B's `_sen66_cradle`, `_tongue_holding`, `_board_rear_locator`; pieces by
box-intersect (`tongue` keeps the shell as a tool). Bodies: `tongue` 28.05 x 18.0 x 14.25, `roof` 15.58 x 23.7 x
15.65, `cradle` 26.0 x 29.8 x 17.95 mm. Registered in `encbuild.DESIGNS`. Slicer job `b-holders` (one plate, the
three side by side, `holders_plates`; brim on the roof piece; process b1; filament avocado only) in
`enclosure/print/slice_shape_study.py`; `b-holders` is in DEFAULT_JOBS.

## TDD evidence

- B's new fast tests before any implementation: `10 failed in 1.21s` (all ten new tests: grooves, ledges, ribs,
  hold specs, rider bites, rear locator x3, cradle, rim).
- Holders/slicing before implementation: `ModuleNotFoundError: No module named 'airq_mini_b_holders'`; `AttributeError:
  module 'slice_shape_study' has no attribute 'holders_name'`; generators: `1 failed`
  (`test_component_names_are_the_plan_interfaces`).
- `rib_give` (added after the specs review): `KeyError: 'rib_give'`, `1 failed`, then passing.
- After implementation: B fast `60 passed, 18 skipped` (plus the rib_give test).

## Commands and outputs

- Baseline A: `uv run --with pyyaml python enclosure/build.py airq-mini-a --no-commit` (1m23s), hashes recorded;
  after: same command (1m14s), all six hashes (json, sc, four 3MF) identical: model A unchanged.
- `uv run --with pyyaml python enclosure/build.py airq-mini-b`: first try failed at the shell (plate_bevel 0.5, above);
  with 0.6 built (shell 51.08 x 45.3 x 75.0, six exports; the label "separate pieces" warnings are the letters, as
  before).
- `uv run --with pyyaml python enclosure/build.py airq-mini-b-holders`: built, three exports.
- `uv run --with pyvista --with pyyaml python docs/user-guide/tools/shape_study_render.py`: three images (58 s).
- `uv run --with pyyaml python enclosure/print/slice_shape_study.py --model b --model b-holders`: both `Success`;
  every floating vertical shell of B inside FLOATING_ACCOUNTED (no UNACCOUNTED line); the holder test has none.
- Free memory before the full suite: 6.8 GB of 31.1 GB.

## Print times and grams (Bambu Studio 02.09.02.65 estimates)

| Project | Plate | Layers | Time | Avocado | Clear | Black |
|---|---|---|---|---|---|---|
| holder test | 1 (three pieces) | 119 | 37 min (2241 s) | 8.13 g | | |
| B | 1 hood | 226 | 2 h 3 min (7393 s) | 36.09 g | 4.95 g | 0.79 g |
| B | 2 L-base | 360 | 1 h 34 min (5627 s) | 15.94 g | | |

Revision 1 was 35.30 / 15.75 g avocado, 2 h 2 min / 1 h 33 min.

## FLOATING_ACCOUNTED / PRINT_BRIDGES

- PRINT_BRIDGES: removed `"Tongue groove left": "tongue_t + 2 * clr_align"` (the old groove's closed rear end, which
  goal 1 removes: the grooves are open at the back). Nothing added: the new rails, ribs and ramps grow along +y from
  the front wall (the ramps are 15 deg off vertical), the rear locator's fin and arm fronts are 45 deg. The blind hole
  set changed by one (`Intake front hole 24` -> `Intake front hole 25`), still 12 skins, each a hole_d bridge.
- FLOATING_ACCOUNTED: unchanged. B's bands fall in the existing entries. The holder test has no floating shell, so it
  has no entry (the slicing test asserts none).

## Intake

44 open front holes, 12 blind (as revision 1: one different hole, behind the right groove's wall, now blind and one
the old clip faced now open): about 167 mm² (>= 155). Outlet unchanged.

## Tests

- Fast suites (`SOLIDCRAFT_CLI` pointed at a missing path so the SolidCraft tests skip): `536 passed, 148 skipped`
  across tests/enclosure (slicing suite deselected there and run on its own).
- B's full SolidCraft suite with the holders suite: `84 passed in 715.58s`.
- Slicing suite (after reslicing; it also slices every job afresh into a temporary folder): first run `1 failed, 29
  passed` (`test_fresh_project[b-holders]` still expected two plates), fixed to the job's plate count: `30 passed in
  21.19s`.
- After the last comment edits: B, holders, joint, generators, hood_base, golden, shape_study fast: `205 passed, 28
  skipped`.

## Concerns and judgement calls

- Interference 0.10 mm is below the board tolerance stack (tongue thickness +/-0.16, outline +/-0.2) and close to print
  resolution: the real hold depends on the print. The holder test exists for this; `tg_rib_i` is the knob (0.05 more
  raises push and hold by about two thirds). The hold model (land crushed at compressive yield, RIB_SIGMA, RIB_RELAX
  0.5) is an estimate, not a measurement.
- The right groove has no ledge (the VEML7700 sweeps the right end); the tongue's right end rests on the right rib's
  squeeze toward the left wall and on the front ledge. Its centre of mass lies outside the ledges' hull; its weight is
  negligible next to the rib forces.
- The front ledge runs under the tongue's front edge in front of the HDC3022's island: it partly shields the HDC3022's
  front from the intake air behind the wall (the island's slot stays clear).
- The ribs sit in the first 2 mm behind the front wall; the tongue slides freely for about 12 mm and is crushed only
  in the last 2 mm.
- `tg_rib_l` 0.5 and `tg_rib_i` 0.10 were tuned down from 0.6/0.12 (which gave push_max 20 N, over the 15 N limit).
- plate_bevel 0.6 is at the top of the spec's 0.4-0.6 range, forced by the shell offset (0.5 fails); radii unchanged
  (r_top must match the side-top round for the corner blends).
- B's parameters became a function (`params`) so the holder test reuses them; B's built script is unchanged by that
  refactor (the generator test confirms the committed `.sc` matches).
- The holder test's roof piece prints on a cut face through the roof and right wall (an L of 1.8 mm walls), so it has a
  5 mm brim, as the joint test's hood piece.
- The joint test (`airq_mini_b_joint.py`) is unchanged and was not resliced.

## Fix round 1

The review raised two Important issues and five Minor ones. All are fixed in `enclosure/src/airq_mini_b.py` and
`tests/enclosure/test_airq_mini_b.py`, with the docs alongside.

### Important 1: the printed bite was about 0

- The rib is now a trapezoid, not a point (`_tongue_holding`, line 549; `tg_rib_w` 0.4). Its flat land is 0.4 mm wide
  with 45 deg flanks. A 0.42 perimeter rounds a 90 deg point back about 0.09 mm. The land prints true, and its 135 deg
  corners round about 0.02 mm.
- `tg_rib_i` is now 0.20 (line 246). A tongue 0.1 mm narrower than nominal in the squeeze direction still takes 0.10 mm
  (`bite_thin`).
- `tongue_hold_specs` (line 628) models the land as a flat crushed at the PETG yield. The force can't rise past the
  yield: past it the land crushes. Contact is (w + 2c)(L + c / rise): the ramp cuts the tooth back, so the tooth is
  wider there and meets the face just as wide. Hold is 2 mu N (the rib and the left back wall). Push is the crushed
  section ahead, sigma (w c + c^2), plus 2 mu N.
- Default numbers (w 0.4, L 0.35, rise 1.0, i 0.20):

  | Case | Value |
  |---|---|
  | Rib force, nominal | 17.6 N |
  | Hold, new | 10.8 N |
  | Hold, worst (30 MPa, half relaxed, thin tongue) | 2.48 N |
  | Push, nominal | 15.6 N |
  | Push, hard print | 21.4 N |
  | Push, hard print and a tongue 0.1 mm wide (`push_wide_n`, not gated) | 33.4 N |
  | Wall give under the rib (`rib_give`) | 0.040 mm (20 % of the bite) |

- **Judgement call: one rib, not two.** It is in the right groove and squeezes x. Under this model, two ribs at a bite
  that survives a thin tongue exceed 25 N with a hard print, even with a 0.4 land, a 45 deg ramp and the shortest land
  (searched: `scratchpad/ribopt.py`). The left groove is now a plain sliding fit, so the tongue's left end can move
  0.3 mm in z. Friction from the x squeeze holds it, and nothing depends on its z position.
- The ramp is now 45 deg (rise 1.0, up from 0.27). It faces up in the face-down print. A shallower ramp only adds
  crushed contact, so it adds force.
- `rider_bites` (line 934): one region with a trapezoid bound, 0.1450 mm³ by hand.
- **Caught by the SolidCraft check.** At first the ramp's contact and bite were modelled as a plain trapezoid, (w c +
  c^2) / rise and (w d^2 / 2 + d^3 / 3) / rise, and the hand values in the tests came from the same model. B's full
  suite then failed three tests (`test_no_interference_with_the_references`, `test_plug_envelope_fits`,
  `test_tongue_ribs_bite_the_tongue`): SolidCraft measured 0.158 mm³ against a bound of 0.1438 x 1.02. The ramp cut
  widens the tooth where it cuts it back. With that corrected, the model's bite with the 0.4 land is exactly 0.158 mm³.
  `tg_rib_l` then went from 0.4 to 0.35, so the owner's range centres on 0.20.

### Important 2: the tests locked the tuning setting

- The limits now come from the review's physics: `HOLD_MIN_N` 2.0 at worst, `PUSH_MAX_N` 25 with a hard print. The
  default range is `RIB_I` 0.20-0.25.
- `test_tongue_hold_specs` builds a fresh B for every `tg_rib_i` in `RIB_I_TUNE` (0.17-0.23, steps of 0.01) and
  checks both limits.
  - At 0.17: hold worst 2.08 N, push hard 18.3 N.
  - At 0.23: hold worst 2.91 N, push hard 24.7 N.
  - Outside the range it fails: at 0.16 the hold is 1.96 N, at 0.24 the push is 25.9 N.
- The README says which values pass: 0.17 to 0.23.

### Minor fixes

- **One tongue position everywhere (3).** Two stops, `Tongue stop left` and `Tongue stop right`, are grown from the
  front wall to `tongue_y0`, 0.2 proud of the wall. They put the tongue's front edge where the layout, the hold model
  and the check have it, and they are in `TONGUE_HOLD`.
  - The left stop spans the left groove's section.
  - The right stop sits clr_align above the PCB's underside, so it clears the VEML7700, which sweeps the right end below
    the PCB.
  - Both lie inside the rails' x-z projection, so the blind-hole set is unchanged (12 blind, 44 open, about 167 mm²).
  - In the face-down print each stop is about one layer high.
- **Way in from the back (4).** New fast test `test_tongue_has_a_way_in_from_the_back`, with `PATH_CLR` 1.0. The tongue,
  its parts and the Qwiic plug pass through the opening shifted right by 4.75 mm, clear of the opening's sides and top.
  The lane forward and the move left (front edge at y 17) keep 1 mm off every shell feature. The PCB's left end stays in
  front of the frame's 45 deg inside slope during the move: it is 4.45 mm short of the slope, against the 1 mm
  clearance. This test checks existing geometry. Its first red run was a fault in the test itself: it counted the plug's
  depth against the left slope, and the plug lies right of the frame. Fixed, it passes.
- **Sentence for README step 5 and the guide:**

  > The back opening's frame covers the hood's left 6.75 mm, so the tongue can't go straight in: put it in about 5 mm
  > right of its place, push it in until its front edge is about 28 mm in from the back face (just short of the
  > grooves' mouths), slide it left against the left wall, then push it home.

- **Holder test check 3 (5).** Reworded to what the roof piece tests:
  - the lead-in finds the parts face;
  - the arm slides down 0.15 off it;
  - the board's top end stops 0.15 above the arm's top;
  - no part or plug touches the arm or the fin.

  The bare face is held by the base's guide, which is not in the test print, so "held without play" is gone.
- **Stale "revision 1" text (6).** Fixed in:
  - the README's "Printing" paragraph;
  - the docstring and comments of `slice_shape_study.py`;
  - the docstring and comment of `test_shape_study_slice.py`.

  The process preset's name ("airQ mini B revision 1 @P1S") stays: the committed projects carry it.
- **Independent checks (7).** `test_tongue_hold_specs` and `test_tongue_rib_bite_is_read_from_the_rib` now check hand
  values, with their derivation in comments, instead of repeating the formulas.

### Evidence

- TDD red, the new tests before implementation: `6 failed, 55 passed, 18 skipped`. The failures:
  - `test_tongue_slides_into_rigid_grooves_from_the_back`
  - `test_tongue_ledges_only_where_no_part_sweeps`
  - `test_tongue_crush_rib_squeezes_in_the_layer_plane`
  - `test_tongue_hold_specs` (KeyError)
  - `test_tongue_rib_bite_is_read_from_the_rib`
  - `test_tongue_has_a_way_in_from_the_back`, the test fault described above
- B rebuilt (6 min 35 s) and the holders rebuilt (1 min 13 s). Only the hood's interior changed: shell exports, the
  holder test's tongue piece and the two `.sc` files. The outside is unchanged, so the renders were not remade.
- Model A rebuilt with `--no-commit`: all six hashes identical to the baseline.
- Resliced with `--model b --model b-holders`, both `Success`, no UNACCOUNTED floating shell. The joint test was not
  resliced.

  | Project | Plate | Time | Avocado | Clear | Black |
  |---|---|---|---|---|---|
  | B | 1 | 2 h 3 min (7401 s) | 36.09 g | 4.95 g | 0.79 g |
  | B | 2 | 1 h 34 min (5628 s) | 15.94 g | | |
  | Holder test | 1 | 37 min (2241 s) | 8.13 g | | |

- Tests:
  - fast suite (tests/enclosure, the slicing suite run separately): `537 passed, 148 skipped`;
  - slicing suite: `30 passed`;
  - B full SolidCraft suite plus holders: first `3 failed, 82 passed` (the ramp model, above), then after the
    correction and a rebuild `85 passed in 1470 s` (slower: other sessions were running SolidCraft at the same time).
  - After the correction, also rerun: A rebuilt and still identical, B and the holder test resliced (times and grams
    above), fast suite `537 passed, 148 skipped`, slicing suite `30 passed`.

### Concerns

- A tongue 0.1 mm wide pushes in at about 33 N with a hard print, above the 25 N hand limit, and its hold rises to
  match. The gated push is at the nominal tongue, as the review set it. The owner should feel this on the holder print.
- Routed board outlines are often +/-0.1 to 0.2. A tongue more than 0.1 mm narrow keeps less than 0.1 mm of bite in x.
- The crushed land is a one-time fit: once the tongue has been pushed in, the land stays crushed. The tongue goes back in
  with less hold each time.
- The model is an estimate (yield range, relaxation, mu). The holder test is the check, and `tg_rib_i` (0.17-0.23) is the
  setting to change.
