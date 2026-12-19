# airQ mini shape study (models A and B) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Two printable look-and-fit enclosures for the airQ mini, A (soft block) and B (upright slab), that hold the real
boards, light up through co-printed clear windows and open by hand, so the owner can compare them on a shelf.

**Architecture:** Python generators emit SolidCraft scripts (the repo's existing pattern, `enclosure/src/sclib.py`). A pure-Python
layout module decides where the boards and the SEN66 sit in each model; one shared module holds the form language (rounded block,
hole fields, clear windows, face flexure, hand snap); one generator per model; one check module inserts the reference parts and
runs interference, sweeps and distances on either model.

**Tech Stack:** Python 3 (uv), PyYAML, pytest, SolidCraft 0.50 (`solidcraft-cli`), pyvista for the renders.

**Spec:** `docs/superpowers/specs/2026-12-17-mini-shape-study-design.md`

## Global Constraints

- Boards unchanged; every board position read from `hardware/interface.yaml` through `sclib.mechanical` / `board_sources` (R27), never retyped.
- Generator rules (enclosure/README.md "Writing a generator"): every size a `Script.param` with a source comment; features, sketches and bodies named; sketches dof 0; register in `encbuild.DESIGNS`.
- Fits from `clearances.py` via `clearances.add_params`: `clr_align` 0.15, `clr_remove` 0.20, `clr_snap` 0.25, `wall` 1.8.
- The four existing designs (`airq`, `airq-mini`, `airq-snap`, `airq-mini-snap`), their `.sc` files and exports do not change: `tests/enclosure/test_snapfit.py::test_default_build_is_unchanged` keeps passing and `git diff --stat enclosure/*.sc enclosure/export` shows only new files.
- Shared modules (`enclosure_common`, `snapfit`, `airq_face`, `airq_check`) are imported, not edited. New helpers go in new modules.
- Materials: shell and base avocado Bambu PETG Matte; windows clear Bambu translucent PETG, co-printed in the shell job (the `orange_dot` pattern: cut from the shell, filled by the window body, touching with no gap and no overlap).
- One set of electronics: opens by hand, ≥ 20 cycles, snap strain ≤ 1.0 %, no release key, nothing glued.
- Cables: SEN66 JST GH 6-pin 100 mm (modelled ⌀3.0); Qwiic 50 or 100 mm (modelled ⌀2.4); plug room 5.0 out of each connector face.
- USB-C overmold 12.1 wide × 6.5 high (owner measured); opening = overmold + 2 × `clr_remove`, 0.5 outer chamfer, on J1's axis.
- Openings: lower edge ≥ 10.0 above the shelf; intake and outlet on different faces, ≥ 20 apart; nothing opens facing up.
- Hole fields: round holes ⌀2.2, hex-packed, pitch 3.5 (web 1.3); intake ≥ 154.5 mm², outlet ≥ 296 mm² open.
- Labels "CO₂" (subscript a separate 4.0 "2", as `airq_mini_face`) and "PM2.5", 5.0 cap height, debossed 0.4.
- The front face (−y) prints face down on the textured plate: `PRINT_PARTS` turn `("x", 90)`.
- Run tests with `uv run --with pytest --with pyyaml pytest tests/enclosure/<file> -v`; build with `uv run --with pyyaml python enclosure/build.py <design>`.

## Review Focus

- Repeated opening (one set of electronics): the hand snap must hold a carried model yet release at a hand pull for 20+ cycles → Task 1 `test_hand_snap_is_hand_openable`.
- The SEN66 at its depth extremes (21.3 ± 0.5): the cradle and the plug room must work at 20.8 and 21.8 → Task 3/4 check `test_sen66_depth_extremes_fit`.
- Co-printed windows must touch the shell exactly (a gap leaves a loose part, an overlap is a slicer conflict) → Task 3/4 check `test_windows_touch_the_shell_exactly`.
- The 100 mm GH cable is longer than the route: the excess needs a place that is not an air path or the light path → Task 2 `test_cable_routes_fit_the_cables_on_hand`.
- Light from one half's window bleeding into the other half's → Task 1 `test_divider_is_opaque` (≥ 2.0 of avocado between the windows).

---

### Task 1: Shared form language (`shape_study.py`)

**Files:**
- Create: `enclosure/src/shape_study.py`
- Test: `tests/enclosure/test_shape_study.py`

**Interfaces:**
- Produces (pure arithmetic, no SolidCraft):
  - `hex_grid(u_len: float, v_len: float, d: float = 2.2, pitch: float = 3.5) -> list[tuple[float, float]]`: hole centres (u, v) from the field's min corner, hex-packed (odd rows offset pitch/2, row spacing pitch·√3/2), every hole wholly inside the field.
  - `field_area(n: int, d: float = 2.2) -> float`: n·π·d²/4.
  - `hand_snap_specs(v) -> dict` with keys `strain`, `k_n_per_mm`, `hold_n`, `release_n` (both sides together). Model: each bump on a skirt strip of width `snap_len`, free length `skirt_free`, thickness `wall`, PETG E = `snapfit.E_PETG`; strain = 1.5·t·δ/L²; k = 3·E·(b·t³/12)/L³; release = 2·k·δ·(tan45°+μ)/(1−μ·tan45°) with μ = tan(`snapfit.FRICTION_DEG`); hold = release (symmetric 45° flanks).
  - `divider_ok(v) -> bool`: `win_gap` (avocado between the two windows' nearest edges) ≥ 2.0.
- Produces (geometry, add to a `sclib.Script`; every name prefixed with the passed `tag`):
  - `form_params(s)`: adds the clearances (`clearances.add_params`) and: `r_plan` 6.0 (vertical-edge radius), `r_top` 2.0, `bed_chamfer` 0.5, `reveal` 0.6 (base inset, the shadow line), `rim_h` 4.0, `snap_len` 10.0, `snap_bump` 0.25, `skirt_free` 10.0, `hole_d` 2.2, `hole_pitch` 3.5, `win_h` 2.5, `win_len` 20.5, `win_gap` 6.8, `lg_gap` "clr_remove + 0.1", `label_h` 5.0, `label_depth` 0.4.
  - `rounded_block(s, tag, x0, y0, z0, x1, y1, z1, body)`: box, fillets `r_plan` on the 4 vertical edges, `r_top` on the top edges.
  - `shell_and_base(s, W, D, H)`: from the outer block makes body `shell` (shelled to `wall`, open at the bottom, its skirt ending `reveal` above z 0) and body `base` (floor `wall` thick + an upstanding rim `rim_h` inside the skirt, inset by `wall + clr_snap`, its outer foot inset `reveal`); chamfers `bed_chamfer` on the base's bed edges and on the shell's face-edge (the edge on the bed when face down).
  - `hole_field(s, tag, face: str, u0, u1, v0, v1, target: str) -> int`: cuts `hex_grid` holes through the wall `face` ("front", "rear", "left", "right") of `target`; returns the hole count (counts fixed at script time, positions are expressions).
  - `clear_window(s, half: str, u0, v0, u_len, v_len, y_back, vertical: bool)`: body `window_<half>` (half in "co2", "pm"): a prism from the face's outer plane (y 0) back to `y_back`, cut from `shell` then filled (touching, as `airq_face.orange_dot`).
  - `face_flexure(s, sw_x, sw_z, y_pad)`: `airq_face.flexure`'s beam/U-slot/rod on a vertical face: beam `flex_t` × 4.9 × `flex_len` in the face wall, root below, free end at SW1's axis; rod ⌀2.4 along +y ending at `y_pad` (= actuator tip − `flex_gap`). No dot; a 0.3 deep ⌀4 debossed ring on the face marks it.
  - `labels(s, items: list[tuple[str, str, str]])`: debossed text on the face, `label_h`, `label_depth` ((text, x, z) baseline points; the CO₂ subscript as `airq_mini_face` does it).
  - `hand_snap(s, sides: tuple[str, str])`: a 45°/45° ridge `snap_bump` high, `snap_len` long, centred on each of the two named skirt walls' inner face, and the matching groove in the base rim.
  - `usb_opening(s, x, z)`: rectangle (12.1 + 2·`clr_remove`) × (6.5 + 2·`clr_remove`) through the rear wall of `shell` on J1's axis, 0.5 chamfer outside.

- [ ] **Step 1: Write the failing tests** in `tests/enclosure/test_shape_study.py`:

```python
import math, pytest
import shape_study as SS
from sclib import Script

def _s():
    s = Script("t"); SS.form_params(s); return s

def test_hex_grid_holes_inside_and_packed():
    pts = SS.hex_grid(30.0, 10.0)
    assert all(1.1 <= u <= 28.9 and 1.1 <= v <= 8.9 for u, v in pts)
    for i, a in enumerate(pts):
        for b in pts[i + 1:]:
            assert math.dist(a, b) >= 3.5 - 1e-9

def test_field_area():
    assert SS.field_area(41) == pytest.approx(155.86, abs=0.01)   # 41 holes meet the 154.5 intake

def test_hand_snap_is_hand_openable():
    sp = SS.hand_snap_specs(_s().v)
    assert sp["strain"] <= 0.010                 # 20+ cycles (half snapfit.STRAIN_MAX)
    assert 10.0 <= sp["release_n"] <= 40.0       # a hand pull, both sides together
    assert sp["hold_n"] >= 10.0                  # carried by the shell without dropping the base

def test_divider_is_opaque():
    assert SS.divider_ok(_s().v)

def test_form_params_are_named_and_commented():
    s = _s()
    for n in ("r_plan", "r_top", "bed_chamfer", "reveal", "rim_h", "snap_len", "snap_bump", "skirt_free",
              "hole_d", "hole_pitch", "win_h", "win_len", "win_gap", "lg_gap", "label_h", "label_depth", "clr_snap", "wall"):
        assert n in s.params and s.params[n].comment
```

- [ ] **Step 2: Run them** — `uv run --with pytest --with pyyaml pytest tests/enclosure/test_shape_study.py -v`. Expected: FAIL, `No module named 'shape_study'`.
- [ ] **Step 3: Implement the arithmetic and `form_params`** in `enclosure/src/shape_study.py` (module docstring: what the form language is, a pointer to the spec). With the defaults: strain = 1.5·1.8·0.25/100 = 0.68 %, k ≈ 29 N/mm, release ≈ 27 N.
- [ ] **Step 4: Run the tests.** Expected: 5 passed.
- [ ] **Step 5: Implement the geometry helpers** listed above. Each takes expressions only (no literal positions), names every feature `<tag> <what>`.
- [ ] **Step 6: Add a smoke test** `test_geometry_helpers_emit_named_features`: build a `Script` with `form_params`, a 60 × 40 × 40 `shell_and_base`, one `hole_field`, one `clear_window`; assert bodies == `["shell", "base", "window_co2"]`, every command with a `name` has a unique one, and `s.to_dict()` serialises. Run: PASS.
- [ ] **Step 7: Commit** — `git add enclosure/src/shape_study.py tests/enclosure/test_shape_study.py` and `git commit -m "feat(enclosure): shape-study form language (blocks, hole fields, clear windows, hand snap)"`.

### Task 2: Layouts for A and B (`shape_layout.py`)

**Files:**
- Create: `enclosure/src/shape_layout.py`
- Test: `tests/enclosure/test_shape_layout.py`

**Interfaces:**
- Consumes: `board_sources` (`MAIN`, `TONGUE`), `ref_sen66` sizes (L 55.2, W 25.6, H 21.3, `outlet_x` 42.4, inlet x 3.2–10.2).
- Produces:
  - `@dataclass(frozen=True) class Layout`: `name: str`; `W, D, H: float` (outer); `board_rot: tuple[tuple[int,...],...]` and `board_at: tuple[float,float,float]` (the `ref_main` STEP frame → world, rows of a rotation and a translation, det +1); `sen_rot`, `sen_at` (the `ref_sen66` frame → world); `tongue_rot`, `tongue_at`; `intake_face`, `outlet_face: str`; `antenna_to_sen66: float` (box arithmetic between the antenna strip, board Y −6…0 × X 41…59, and the SEN66 box); `routes: dict[str, float]` (cable length needed, mm, per cable); `slack_bay: tuple[float,...]` (x0, y0, z0, x1, y1, z1).
  - `layout_a() -> Layout` and `layout_b() -> Layout`; `candidates_b() -> list[Layout]`.
- World frame for both: x right (as the user sees it), y from the front face (y 0) to the rear, z up from the shelf (z 0).

**Layout A (decided here):** today's mini arrangement in a vertical-faced block. Board horizontal, STEP frame as it lies, front edge (LED faces) at y = `wall + 1.3` (pipe 1.0 + `lg_gap` 0.3), against the right wall with `clr_remove`; board bottom z = floor (`wall`) + 25.6 (SEN66 standing) + `clr_remove`. SEN66 standing, ports to the rear, inlet end left (pose `airq_mini_check.placements`' matrix), port face 4.0 in front of the rear wall's inner face (outlet field straight behind it), resting on the floor. Tongue on edge in the passage left of the SEN66, as `airq_mini` (passage 6.9). W = interior (SEN66 55.2 + passage 6.9 + 2·`clr_remove`, or board 60 + 2·`clr_remove`, whichever is larger) + 2·`wall`; D = board 36.0 + 1.3 + `clr_remove` + 2·`wall`; H = board top + 4.25 + `clr_remove` + `wall`. Intake: front, field under the windows (z 10 … board bottom − 3); outlet: rear. Expect about 66 × 41 × 37.

**Layout B (candidates, chosen by rule):** board plane vertical, front edge facing −y, components toward +x. Four candidates = {antenna end up: board X → +z; antenna end down: board X → −z} × {SEN66 ports to the rear; ports to the −x wall}. SEN66 on the board's bare (−x) side, long axis vertical, inlet end up, `clr_align` from the board. The cable bay holding J2/J4's plugs (5.0 + a ⌀3 bend) sits beyond the board's x = 0 end (below the board for antenna up; above it for antenna down); a bottom bay counts against the 10 mm dead zone (no openings there anyway). Intake: the −x side wall's upper front (ports rear), or the front's −x half (ports to −x). Outlet: rear (ports rear) or −x wall's lower half (ports −x). Tongue near the SEN66's inlets, its VEML7700 behind a ⌀2.0 hole in the front. **Rule:** among candidates meeting every hard constraint (openings ≥ 10, intake and outlet on different faces ≥ 20 apart, inlets above outlet, plug room 5.0, cable routes ≤ the cables on hand), pick the greatest `antenna_to_sen66`; ties by least W·D·H. `layout_b()` returns that candidate.

- [ ] **Step 1: Write the failing tests:**

```python
import pytest
import shape_layout as SL

def _det(r): return (r[0][0]*(r[1][1]*r[2][2]-r[1][2]*r[2][1]) - r[0][1]*(r[1][0]*r[2][2]-r[1][2]*r[2][0])
                     + r[0][2]*(r[1][0]*r[2][1]-r[1][1]*r[2][0]))

@pytest.mark.parametrize("lay", [SL.layout_a(), SL.layout_b()], ids=["a", "b"])
def test_poses_are_rigid(lay):
    for r in (lay.board_rot, lay.sen_rot, lay.tongue_rot):
        assert _det(r) == 1

def test_a_is_smaller_than_today():
    a = SL.layout_a()
    assert a.W <= 67.0 and a.D <= 42.0 and a.H <= 38.0
    assert a.W * a.D * a.H < 69.5 * 50 * 42 * 0.8

def test_b_footprint_is_small():
    b = SL.layout_b()
    assert b.W <= 42.0 and b.D <= 43.0
    assert b.H / min(b.W, b.D) <= 2.0          # steadier than 2:1

def test_b_rule_picks_best_antenna_distance():
    ok = [c for c in SL.candidates_b() if SL.hard_ok(c)]
    assert ok and SL.layout_b() == max(ok, key=lambda c: (c.antenna_to_sen66, -c.W * c.D * c.H))

def test_b_sen66_inlets_above_outlet():
    assert SL.inlet_z(SL.layout_b()) > SL.outlet_z(SL.layout_b())

@pytest.mark.parametrize("lay", [SL.layout_a(), SL.layout_b()], ids=["a", "b"])
def test_cable_routes_fit_the_cables_on_hand(lay):
    assert lay.routes["gh"] <= 100.0
    assert lay.routes["qwiic"] <= 100.0
    assert SL.slack_capacity(lay) >= 100.0 - lay.routes["gh"]   # mm of ⌀3 cable the bay holds as a loop

@pytest.mark.parametrize("lay", [SL.layout_a(), SL.layout_b()], ids=["a", "b"])
def test_openings_obey_the_air_rules(lay):
    assert lay.intake_face != lay.outlet_face
    assert SL.lowest_opening_z(lay) >= 10.0
```

- [ ] **Step 2: Run** — expected FAIL (`No module named 'shape_layout'`).
- [ ] **Step 3: Implement `shape_layout.py`** with `Layout`, `layout_a`, `candidates_b`, `layout_b`, `hard_ok(lay) -> bool`, `inlet_z(lay) -> float`, `outlet_z(lay) -> float`, `lowest_opening_z(lay) -> float`, `slack_capacity(lay) -> float` (bay volume / (π·1.5²) · 0.5 packing). Routes are Manhattan lengths along the planned path plus 10 mm per plug for its bend. Read every board number from `board_sources`.
- [ ] **Step 4: Run** — expected 9 passed. If `test_b_footprint_is_small` or the routes fail for every candidate, stop and report the numbers (the owner decides whether B grows): do not loosen the tests.
- [ ] **Step 5: Add `report() -> str`** printing each candidate's W × D × H, antenna distance and hard_ok, and run it: `uv run --with pyyaml python -c "import sys; sys.path.insert(0,'enclosure/src'); import shape_layout as L; print(L.report())"`. Paste the output into the commit message body.
- [ ] **Step 6: Commit** — `feat(enclosure): shape-study layouts for A and B (B chosen by antenna distance)`.

### Task 3: Model A generator, check module and exports

**Files:**
- Create: `enclosure/src/airq_mini_a.py`, `enclosure/src/shape_study_check.py`
- Modify: `enclosure/src/encbuild.py` (`DESIGNS`: add `"airq-mini-a": "airq_mini_a"`)
- Test: `tests/enclosure/test_airq_mini_a.py`

**Interfaces:**
- Consumes: Task 1 helpers, `shape_layout.layout_a()`, `airq_check._box`, `_cyl`, `_rows`, `run_commands`, `_near`.
- Produces (model module contract, B follows it): `DESIGN = "airq-mini-a"`, `OUTPUT = "airq-mini-a.sc"`, `LAYOUT = shape_layout.layout_a()`, `PRINT_PARTS = {"shell": {"turns": [("x", 90)]}, "window_co2": {"turns": [("x", 90)], "ref": "shell"}, "window_pm": {"turns": [("x", 90)], "ref": "shell"}, "base": {"turns": []}}`, `EXPORTS` (3mf + step per part, `export/airq-mini-a-<part>.*`), `build() -> Script` (bodies exactly `["shell", "base", "window_co2", "window_pm"]`), `placements(s) -> list[dict]` (ref_sen66, ref_tongue, ref_main insert steps, matrices from `LAYOUT` as parameter expressions), `keepouts(s) -> list[dict]` (`ko_*` plug and cable boxes), `opening_probes(s) -> list[dict]` (`op_intake`, `op_outlet`, `op_usb`, `op_veml`).
- `shape_study_check.py` produces: `check_script(mod) -> dict` ({commands, mark}) and `run(mod, cli=None) -> dict` with keys `interference` (pairs other than the allowed ones), `sweep` (shell and windows raised along +z at 1, 2, 4, 8, 16, 32, 64 must meet nothing but each other), `board_in` (the board's insertion path swept), `windows` (shell×window overlap volume at rest and contact volume after a 0.05 nudge), `extremes` (SEN66 at 20.8 and 21.8 deep), `antenna_mm`, `low` (slabs z 0…10 over every wall: no openings), `apart_mm` (intake to outlet).

- [ ] **Step 1: Write the fast tests** in `tests/enclosure/test_airq_mini_a.py`: `test_bodies` (the 4 bodies), `test_envelope_matches_layout` (`V("W"), V("D"), V("H")` == `LAYOUT` values), `test_board_positions_read_from_interface` (LED face y, `sw_x`, `usb_x` equal `board_sources`/`interface.yaml` values), `test_openings_meet_their_areas` (intake hole count · `field_area` ≥ 154.5, outlet ≥ 296), `test_print_parts_cover_every_body`, `test_button_reaches_sw1` (`V("y_pad") == V("sw_tip") - V("flex_gap")`; the rod's stop on SW1's body leaves `flex_over` ≥ 0, as `airq_face.flex_params`), `test_usb_opening_on_j1_axis` (opening centre x, z == J1's centre; size 12.1 + 2·`clr_remove` × 6.5 + 2·`clr_remove`), `test_registered` (`encbuild.DESIGNS["airq-mini-a"] == "airq_mini_a"`), `test_existing_designs_unchanged` (re-run `test_snapfit.script_hash` against `GOLDEN`).
- [ ] **Step 2: Run** — FAIL (no module).
- [ ] **Step 3: Implement `airq_mini_a.build()`**: `form_params`; layout parameters from `LAYOUT` (each with comment "shape_layout.layout_a"); `shell_and_base`; windows horizontal, one per half, centred on (D1, D2) and (D3, D4) x, at the LEDs' light-centre z, `y_back` = LED face − `lg_gap`; the divider rib between them; `face_flexure` on SW1; labels under each window; intake `hole_field` on the front (z 10 … board bottom − 3, x over the passage and the SEN66's front); outlet `hole_field` on the rear behind the SEN66's outlet (z ≥ 10); `usb_opening` on J1; VEML ⌀2.0 hole in front of the tongue's window; `hand_snap(("front", "rear"))`; holding features: two pins up from the base through H1/H2 (`snapfit.board_pins` pattern, new code), shell ribs stopping `clr_align` over the board's top at its edges, a SEN66 cradle (four corner ribs, `clr_align` round the body), a tongue channel (two ribs, 1.6 + 2·`clr_align` apart), a slack bay along the floor in front of the SEN66 for the GH loop.
- [ ] **Step 4: Run fast tests** — PASS.
- [ ] **Step 5: Implement `shape_study_check.py`** (`check_script`, `run`) and the SolidCraft tests in `test_airq_mini_a.py` with a module fixture `check = shape_study_check.run(airq_mini_a, cli)`:

```python
def test_no_interference_with_the_references(check): assert check["interference"] == []
def test_shell_way_on_is_clear(check): assert check["sweep"] == []
def test_board_goes_in(check): assert check["board_in"] == []
def test_windows_touch_the_shell_exactly(check):
    assert check["windows"]["overlap_mm3"] == pytest.approx(0, abs=1e-3)
    assert check["windows"]["nudged_mm3"] > 0
def test_sen66_depth_extremes_fit(check): assert check["extremes"] == []
def test_nothing_opens_below_10_mm(check): assert check["low"] == []
def test_intake_and_outlet_apart(check): assert check["apart_mm"] >= 20.0
def test_antenna_distance_reported(check): assert check["antenna_mm"] > 0   # recorded in the README, not a gate
```

- [ ] **Step 6: Build and run** — `uv run --with pyyaml python enclosure/build.py airq-mini-a`, then `uv run --with pytest --with pyyaml pytest tests/enclosure/test_airq_mini_a.py -v`. Expected: build OK (every sketch dof 0, 4 parts per 3MF), all tests PASS.
- [ ] **Step 7: Commit** — `enclosure/src/airq_mini_a.py enclosure/src/shape_study_check.py enclosure/src/encbuild.py tests/enclosure/test_airq_mini_a.py enclosure/airq-mini-a.sc enclosure/export/airq-mini-a-*`, message `feat(enclosure): shape-study model A (soft block) with its check and exports`.

### Task 4: Model B generator and exports

**Files:**
- Create: `enclosure/src/airq_mini_b.py`
- Modify: `enclosure/src/encbuild.py` (`DESIGNS`: add `"airq-mini-b": "airq_mini_b"`)
- Test: `tests/enclosure/test_airq_mini_b.py`

**Interfaces:**
- Consumes: Task 1, `shape_layout.layout_b()`, Task 3's model contract and `shape_study_check.run(mod, cli)`.
- Produces: the same contract with `DESIGN = "airq-mini-b"`, files `export/airq-mini-b-*`.

- [ ] **Step 1: Write the tests**: the fast tests of Task 3 Step 1 and the SolidCraft tests of Task 3 Step 5, against `airq_mini_b`, plus `test_windows_are_vertical` (each window's z extent > its x extent) and `test_tip_stability` (centre of the base's footprint within the support polygon at 10° tilt: `atan((min(W, D)/2) / (H/2)) > 10°`, arithmetic on the layout).
- [ ] **Step 2: Run** — FAIL.
- [ ] **Step 3: Implement `airq_mini_b.build()`**: as A but the board vertical (slots: two vertical channels in base ribs, 1.6 + 2·`clr_align` wide, holding the board's front and rear edges below the components; the shell's top ribs stop `clr_align` over the board's top end), windows vertical on the front at the board's x, labels on the −x side of each window, intake and outlet faces from the layout, the cable bay from the layout, `hand_snap` on the two side walls (x).
- [ ] **Step 4: Build and run** — `uv run --with pyyaml python enclosure/build.py airq-mini-b` then `uv run --with pytest --with pyyaml pytest tests/enclosure/test_airq_mini_b.py -v`. Expected: PASS.
- [ ] **Step 5: Commit** — `feat(enclosure): shape-study model B (upright slab) and exports`.

### Task 5: Renders, README and the owner's checklist

**Files:**
- Create: `docs/user-guide/tools/shape_study_render.py`, images `docs/user-guide/img/study_a.png`, `study_b.png`, `study_ab.png`
- Modify: `enclosure/README.md` (new section "Shape study (airq-mini-a, airq-mini-b)" after "Fastener-free variant", and a line in Contents)

**Interfaces:**
- Consumes: the committed `.sc` files; `solidcraft-cli run --in <sc>` with `file.export` (STL per body) into `enclosure/.build/render/<design>/`.
- Produces: `render(design: str, out: Path, cam: tuple[float, float]) -> Path` (pyvista, avocado `#a3b18a` shell and base, clear windows `#dfeff2` at opacity 0.6, board green, SEN66 grey) and a CLI `uv run --with pyvista --with pyyaml python docs/user-guide/tools/shape_study_render.py`.

- [ ] **Step 1: Write the render script** and run it. Expected: three PNGs; `study_ab.png` shows both models at the same scale from azimuth −32°, elevation 22°.
- [ ] **Step 2: Write the README section**: purpose (spec link), sizes as built and against today's 69.5 × 50 × 42, printing (AMS: avocado PETG Matte for shell and base, clear PETG for `window_co2`/`window_pm`, imported with the shell and kept in place; face down on the textured plate), assembly and take-apart order for each model (cables plugged before the board goes in; pull the shell straight off), the antenna distance of each (from the check), and the owner's comparison checklist: shelf look, size, lights from across the room (even, CO₂ and PM2.5 distinct, colours true), button feel, assembly ease, snap after 20 cycles, Wi-Fi RSSI.
- [ ] **Step 3: Run the whole enclosure suite** — `uv run --with pytest --with pyyaml pytest tests/enclosure -v`. Expected: all pass (or skip without SolidCraft); `git status` shows no change to the four existing `.sc` files or their exports.
- [ ] **Step 4: Commit** — `docs(enclosure): shape-study renders, print and compare guide`.

### Task 6: Sliced, ready-to-print projects for the owner's P1S

Owner request, 2026-12-17: "do the slicing for me once the rest of the work is done. That way, I can load and print."

**Files:**
- Create: `enclosure/print/p1s_0.4.machine.json` (reuse the one on branch `claude/light-guide-tuning-459fda`: `git show claude/light-guide-tuning-459fda:enclosure/print/p1s_0.4.machine.json`), `enclosure/print/shape_study.process.json`, `enclosure/print/avocado_petg_matte.filament.json`, `enclosure/print/clear_petg.filament.json`, `enclosure/print/slice_shape_study.py`
- Create: `enclosure/print/airq-mini-a.p1s.gcode.3mf`, `enclosure/print/airq-mini-b.p1s.gcode.3mf`
- Modify: `enclosure/README.md` (the shape-study section's printing part)

**Interfaces:**
- Consumes: the committed exports `enclosure/export/airq-mini-{a,b}-{shell,window_co2,window_pm,base}.3mf` (windows already in the shell's face-down frame); Bambu Studio CLI `C:\Program Files\Bambu Studio\bambu-studio.exe` (02.06.00.51), system presets under `%APPDATA%\BambuStudio\system\BBL`.
- Produces: one Bambu project per model, each with two plates: plate 1 the shell with both windows assembled into it as parts (shell = filament 1 avocado, windows = filament 2 clear), plate 2 the base (filament 1). Textured PEI plate. Sliced (gcode inside), so the owner opens it, maps the AMS slots, and prints.

**Decisions:**
- Printer: Bambu Lab P1S, 0.4 nozzle, AMS (Bambu Studio's last-used machine).
- Process: from `0.20mm Standard @BBL X1C` (P1S-compatible), walls 3, top/bottom 5 layers so the hole fields and windows are clean; supports only where the slicer's overhang check needs them (report them).
- Filaments: clear from `Bambu PETG Translucent @BBL X1C`. The installed Bambu Studio has no PETG Matte profile: the avocado preset inherits `Bambu PETG Basic @BBL X1C`, renamed "Bambu PETG Matte (avocado)", colour #a3b18a. Say this in the README so the owner can swap in an official Matte profile if Bambu Studio gains one.
- Lesson from the light-guide slice (commit 8b88379): the CLI leaves `different_settings_to_system` empty, and Bambu Studio then reopens the 3MF at the parent presets' defaults. Fill it with every changed key, as that commit did.
- Purge: the clear windows are a small region; use a prime tower and Bambu's flush matrix, and report the filament grams and time per plate.

- [ ] **Step 1: Write `slice_shape_study.py`** (builds the multi-part, multi-plate project from the exports, writes the presets, runs the CLI per model, patches `different_settings_to_system`). Test it in `tests/enclosure/test_shape_study_slice.py`, skipped without Bambu Studio: each output 3MF has 2 plates, a non-empty `Metadata/plate_1.gcode` and `plate_2.gcode`, plate 1 uses filaments 1 and 2, plate 2 only 1, and `different_settings_to_system` is not empty.
- [ ] **Step 2: Run it for both models.** Expected: both 3MFs written; the slice has no errors (floating regions, unsupported islands are errors to fix, not to ignore).
- [ ] **Step 3: Check the preview.** Render plate thumbnails (the 3MF's `Metadata/plate_*.png`) and look at them; report layers, time, grams per filament per plate, and any supports.
- [ ] **Step 4: README**: how to print (open the project, map AMS slots: avocado → filament 1, clear → filament 2, textured PEI plate, print plate 1 then plate 2) and the table of times and grams.
- [ ] **Step 5: Commit** — `feat(enclosure): sliced P1S projects for shape-study models A and B`.
