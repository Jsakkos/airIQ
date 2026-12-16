# Fastener-free enclosure variant Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build `airq-snap` and `airq-mini-snap`: the two enclosures with every screw and insert replaced by printed latches, pins, spring fingers and detents, plus a printed release key.

**Architecture:** The existing generators (`airq.build`, `airq_mini.build`) take a `fastener_free` flag that only *skips* their screw features (bosses, insert holes, screw holes, pilots). A new module `snapfit.py` *adds* the variant's joints and holds their analytic checks. Thin modules `airq_snap.py` / `airq_mini_snap.py` register the variants with `encbuild`. The existing check designs run on the variant with the variant's barbs and preloads set to 0 (ruling R9's convention: faces touch, nothing overlaps).

**Tech Stack:** Python 3 generators → SolidCraft command scripts (`sclib.Script`) → `solidcraft-cli`; pytest (`uv run --with pytest --with pyyaml pytest tests/enclosure`).

**Spec:** `docs/superpowers/specs/2026-12-15-fastener-free-enclosure-design.md`

## Global Constraints

- The default builds (`airq.build()`, `airq_mini.build()`) emit exactly the scripts they emit today (golden hash test).
- No bought fasteners in the variant: no feature named `Insert boss*`, `Insert hole*`, `Rear insert*`, `Screw hole*`, `Screw head*`, `Rear screw*`, `Standoff * pilot`, `Zone wall pilot*`, `SFA40 screw*`, `SFA40 hold-down * pilot`.
- Every flexing beam's strain ε = 1.5·t·δ/L² ≤ 0.02 at its largest deflection.
- Front catch: draw face 15° off square (self-locking: < 17°), vertical take-up ≥ 0.2 at rest; catch ledge ≥ 1.0 thick.
- Rear catch: pull-release detent, return face 45°, in a **blind** dimple (no hole), above `zw_z1 + 1.0`, ≥ 2.0 clear of the USB-C opening.
- Spring fingers: 8–25 N each over a stack-up of ±0.2; ring tip OD ≤ 4.2 (inside the 4.4 copper-free circle), ID = `pin_d + 2 * clr_remove`.
- Board pins: Ø `pin_d` = 2.2 − 2·`clr_align` (1.9), from the standoff spigot to 0.8 above the board's top.
- `hcho_lid` (airQ): split detent pins into blind floor sockets, ≥ 0.6 of floor left under each socket, no hole through the floor.
- Nothing of any part below z = 0; nothing of the base above its envelope.
- PETG modulus for spring sums: E = 2000 MPa; friction angle 17°.
- Release key: two prongs at x = ±`boss_x`, prints flat.

## Review Focus

1. **A finger pressing a board component.** The finger's post must stay inside the hole's 4.4 copper-free circle and clear every part of `ref_main`: covered by the check design's interference run on the variant (Task 5).
2. **The rear latch hitting the mini's USB-C opening or its cables.** The mini's H1 is 8 mm from the USB-C at rear-left: test `test_rear_dimple_clear_of_usb_and_sensor_zone` (Task 3) and the check run (Task 5).
3. **The shell lifted by the fingers.** If the front catches' take-up is less than the fingers can lift, the crease gap opens: `test_front_catch_draws_the_shell_down` (Task 3) asserts take-up and self-locking.
4. **A latch beam or barb swinging into the sensor zone.** The front beams must stay inside the boss notch / boss pocket footprint: `test_front_latch_inside_the_boss_pocket` (Task 3).
5. **The release key not reaching or over-pushing the barb.** `test_release_key_reaches_both_barbs` (Task 4).

---

### Task 1: Golden scripts and the `fastener_free` flag

**Files:**
- Modify: `enclosure/src/enclosure_common.py` (`shell`, `base_screws`, `standoff_pilots` callers, `zone_wall`)
- Modify: `enclosure/src/airq.py` (`build`, `hcho_pocket`, `hcho_lid`)
- Modify: `enclosure/src/airq_mini.py` (`build`)
- Test: `tests/enclosure/test_snapfit.py`

**Interfaces:**
- Produces: `airq.build(fastener_free: bool = False) -> Script` (design name `airq-snap` when True); `airq_mini.build(fastener_free: bool = False) -> Script` (`airq-mini-snap`); `C.shell(s, bosses: bool = True)`; `C.base_screws(s, screws: bool = True)` (the lip's boss clearance recess is always cut; the holes and heads only when `screws`); `C.zone_wall(s, blind: tuple = (), pilots: bool = True)`; `airq.hcho_pocket(s, screws: bool = True)`; `airq.hcho_lid(s, pilots: bool = True)`. With the flag True, `build` skips `C.standoff_pilots`.

- [ ] **Step 1: Write the failing tests**

```python
GOLDEN = {"airq": "<sha256 of today's script>", "airq_mini": "<sha256>"}   # computed once from HEAD before any edit

def script_hash(mod, **kw):
    return hashlib.sha256(json.dumps(mod.build(**kw).to_dict(), sort_keys=True).encode()).hexdigest()

@pytest.mark.parametrize("mod", [airq, airq_mini])
def test_default_build_is_unchanged(mod):
    assert script_hash(mod) == GOLDEN[mod.__name__]

@pytest.mark.parametrize("mod", [airq, airq_mini])
def test_variant_has_no_screw_features(mod):
    names = feature_names(mod.build(fastener_free=True))
    assert not [n for n in names if FORBIDDEN.match(n)]
```

`FORBIDDEN` is the regex of the Global Constraints' list; `feature_names` collects every command's `name` param.

- [ ] **Step 2: Run them** — `uv run --with pytest --with pyyaml pytest tests/enclosure/test_snapfit.py -v`. Expected: the hash tests PASS (goldens taken from HEAD), the variant test FAILS (`build() got an unexpected keyword argument`).
- [ ] **Step 3: Add the flags** listed under Interfaces; each defaults to today's behaviour.
- [ ] **Step 4: Run** the same command and `pytest tests/enclosure -k "not cli" -q` (the fast suite). Expected: all PASS.
- [ ] **Step 5: Commit** `feat(enclosure): fastener_free flag skips the screw features`.

### Task 2: Board pins and spring fingers

**Files:**
- Create: `enclosure/src/snapfit.py`
- Modify: `enclosure/src/airq.py`, `enclosure/src/airq_mini.py` (`build` calls `snapfit` when `fastener_free`)
- Test: `tests/enclosure/test_snapfit.py`

**Interfaces:**
- Produces in `snapfit`: `E_PETG = 2000.0`, `FRICTION_DEG = 17.0`, `CHECK_ZEROS: tuple[str, ...]` (every barb height and preload parameter the variant adds); `strain(t, delta, L) -> float`; `beam_k(b, t, L, E=E_PETG) -> float` (N/mm, 3EI/L³); `board_params(s)`; `board_pins(s, holes: tuple)` (joins pins to `base_plate` on the standoffs at `holes`); `fingers(s, holes: tuple)` (joins fingers to `shell` at both mounting holes); `finger_specs(v) -> dict[str, dict]` (per finger: `b, t, L, preload, room`).
- Parameters: `pin_d`, `pin_above` 0.8, `finger_preload` 0.4, `finger_b`, `finger_t`, `finger_l`, `finger_ring_od` 4.2, `finger_ring_id`.

- [ ] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("mod", [airq, airq_mini])
def test_finger_force_window(mod):
    v = mod.build(fastener_free=True).v
    for name, f in snapfit.finger_specs(v).items():
        k = snapfit.beam_k(f["b"], f["t"], f["L"])
        assert 8 <= k * (f["preload"] - 0.2) and k * (f["preload"] + 0.2) <= 25, name
        assert snapfit.strain(f["t"], f["preload"] + 0.2, f["L"]) <= 0.02, name

@pytest.mark.parametrize("mod", [airq, airq_mini])
def test_pins_and_rings_fit_the_board_holes(mod):
    v = mod.build(fastener_free=True).v
    assert v("pin_d") == pytest.approx(2.2 - 2 * v("clr_align"))
    assert v("finger_ring_od") <= 4.2 and v("finger_ring_id") == pytest.approx(v("pin_d") + 2 * v("clr_remove"))
```

- [ ] **Step 2: Run** — FAIL (`snapfit` missing).
- [ ] **Step 3: Implement** `snapfit` board functions. Pins: cylinders from `zw_z0 + spigot_h - 0.5` to `board_z0 + board_t + pin_above` on the standoffs (airQ H1, H2; mini H1). Fingers: a beam along x under the top wall (layers run along it in the shell's print), rooted on a block joined to the top wall, with a post down to the board ending in the ring; airQ H2 and mini H2 are rooted to the left of the hole (the side wall is too close). The post's bottom sits `finger_preload` below the board's top (zeroed in the check).
- [ ] **Step 4: Run** the tests. Expected: PASS.
- [ ] **Step 5: Commit** `feat(enclosure): snap variant pins and spring fingers hold the board`.

### Task 3: Shell latches

**Files:** Modify `enclosure/src/snapfit.py`, `airq.py`, `airq_mini.py`; Test `tests/enclosure/test_snapfit.py`.

**Interfaces:**
- Produces: `latch_params(s)`; `front_latches(s)` (beams joined to `shell`, floor windows, recesses and ledges cut in `base_plate`); `rear_latch(s)` (beam along x rooted on the left side wall, barb into a blind dimple in the rear wall's inner face); `latch_specs(v) -> dict[str, dict]` (`t, L, delta_max, draw_deg, takeup, ledge_t` for front; `t, L, delta_max, return_deg, hold_n` for rear).
- Parameters: `latch_t`, `latch_w`, `latch_l`, `latch_barb` 0.8, `latch_preload`, `latch_draw_deg` 15, `latch_ledge_t` 1.0, `rear_latch_z`, `rear_latch_l`, `rear_barb`, `rear_dimple_depth` (≤ wall − 0.6), `rear_return_deg` 45.

- [ ] **Step 1: Write the failing tests**: `test_latch_strains_under_2_percent` (front and rear, at `delta_max`); `test_front_catch_draws_the_shell_down` (`draw_deg < FRICTION_DEG`, `takeup >= 0.2`, `ledge_t >= 1.0`); `test_front_latch_inside_the_boss_pocket` (beam x-range inside `[bp_x0 + iwall, inner_x]`, y-range inside `[wall, bp_y1 - iwall]`); `test_rear_dimple_clear_of_usb_and_sensor_zone` (dimple's bottom ≥ `zw_z1 + 1.0`, its x-range ≥ 2.0 from the USB-C opening's, `rear_dimple_depth <= wall - 0.6`); `test_rear_detent_holds_its_share` (`hold_n >= 1.5 *` the rear finger's force share at +0.2); `test_nothing_below_the_bed` (front beam and barb bottoms ≥ 0). All parametrized over `airq`, `airq_mini`.
- [ ] **Step 2: Run** — FAIL.
- [ ] **Step 3: Implement.** Front: beam flexes in y, barb toward +y; the 15° draw face is its top; window = beam + barb + `clr_align`; recess from under the floor `floor_t - latch_ledge_t` high reaching behind the barb by the key's prong width; barb modelled `latch_preload` into the ledge (zeroed in the check). Rear: the detent's hold is the beam force at full barb deflection times tan(45°+17°).
- [ ] **Step 4: Run** — PASS; then the fast suite.
- [ ] **Step 5: Commit** `feat(enclosure): snap variant latches the shell to the base`.

### Task 4: `hcho_lid` detents and the release key

**Files:** Modify `snapfit.py`, `airq.py`, `airq_mini.py`; Test `tests/enclosure/test_snapfit.py`.

**Interfaces:**
- Produces: `lid_pins(s)` (airQ: split legs on the lid's two former screw posts at `SFA_SCREWS`, blind undercut sockets in the floor); `release_key(s)` (new body `release_key`, placed under the base at its working position for the check, exported flat); `lid_specs(v)`, `key_specs(v)`.
- Parameters: `lid_pin_d` (= `sfa_hole_d - 2 * clr_align`), `lid_slot_w`, `lid_barb` 0.3, `socket_depth`, `socket_floor` ≥ 0.6, `key_*`.

- [ ] **Step 1: Write the failing tests**: `test_lid_legs_strain_and_socket_floor` (airQ only: strain ≤ 0.02, `floor_t - socket_depth >= 0.6`); `test_release_key_reaches_both_barbs` (prongs at ±`boss_x`; prong travel pushes the barb by ≥ `latch_barb + latch_preload + 0.2` before the key's stop meets the floor).
- [ ] **Step 2: Run** — FAIL. **Step 3: Implement.** **Step 4: Run** — PASS.
- [ ] **Step 5: Commit** `feat(enclosure): snap variant lid detents and release key`.

### Task 5: Register, build, export and check the variants

**Files:**
- Create: `enclosure/src/airq_snap.py`, `enclosure/src/airq_mini_snap.py`
- Modify: `enclosure/src/encbuild.py` (`DESIGNS`), `enclosure/src/airq_check.py`, `enclosure/src/airq_mini_check.py` (`check_script` / `run` take `variant: bool = False`: build with the flag, `--in` the variant's `.sc`, save `<design>-check.sc`, zero `SQUEEZES + snapfit.CHECK_ZEROS`)
- Test: `tests/enclosure/test_snapfit.py`

**Interfaces:**
- Produces: `DESIGN`, `OUTPUT`, `PRINT_PARTS` (the base design's plus `release_key: {"turns": []}`), `EXPORTS` (`export/airq-snap-<part>.*`, `export/airq-mini-snap-<part>.*`), `build()`.

- [ ] **Step 1: Write the failing CLI tests**: `test_snap_builds_and_exports(cli, design)` (no warnings, the bounding box equals the screwed design's, every part's min z ≥ 0 in print orientation, one 3MF+STEP per part); `test_snap_no_interference_with_the_references(cli, design)` (the variant check's interference count 0, nothing unchecked); `test_snap_air_paths_and_gaskets(cli, design)` (the same air-section and touch assertions the screwed check makes).
- [ ] **Step 2: Run** — FAIL (unknown design).
- [ ] **Step 3: Implement**, then `uv run --with pyyaml python enclosure/build.py airq-snap airq-mini-snap`.
- [ ] **Step 4: Run** the CLI tests (`pytest tests/enclosure/test_snapfit.py -v`, minutes). Fix geometry by parameters until PASS. Then the full `pytest tests/enclosure`.
- [ ] **Step 5: Commit** the generators, `.sc` files and exports: `feat(enclosure): build and check airq-snap and airq-mini-snap`.

### Task 6: README

**Files:** Modify `enclosure/README.md` (a section "Fastener-free variant (airq-snap, airq-mini-snap)" before "Sources", and a line in "Files" and "Building").

- [ ] **Step 1:** Write: what differs (the joints only), the print table rows that change (shell, base, zone wall, `hcho_lid`, `release_key`, with supports if the build's overhang check reports any), the bought parts dropped (inserts, screws; felt feet optional and where they may go), the assembly order changes (fingers and pins instead of steps 1, 4 screws, 8 screws, 11 screws), **how to open** (on its back, the key up into the front windows, lift; airQ: ≤ 12 mm before freeing the FFC; the lid pulls straight up), and the first-print items (latch feel, finger force, lid detent).
- [ ] **Step 2:** `pytest tests/enclosure -q` passes. **Step 3: Commit** `docs(enclosure): the fastener-free variant`.
