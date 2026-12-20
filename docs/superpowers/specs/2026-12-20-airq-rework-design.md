# airQ (with the e-ink screen): the fastener-free rework (design)

**Status:** for the owner's approval, 2026-12-20 (decisions 1–6 made by the owner in the brainstorm).

**Binding rules:** `2026-12-20-enclosure-lessons.md` (what the mini B prints taught). Every rule there applies here;
this document says how the airQ meets each one. Where this document and the lessons note disagree, the lessons note
wins and this document is wrong.

## Intent and why

The owner (2026-12-20) keeps three variants: the airQ with the e-ink screen, mini A and mini B, all fastener-free. The
airQ today exists as `airq` (screws and heat-set inserts) and `airq-snap` (the same parts with printed latches). Neither
has been printed. Both predate what the mini B prints taught:

- the shell needs one support (under the adapter holder's arm), the zone wall one more, and the light guide two;
- the base's USB-C opening bridges 12.9 mm;
- the face and the USB-C opening have chamfers, not fillets;
- the snap variant's latches and fingers lean 30° in the shell's print, so they flex across the layers;
- the board is held only once the shell is on (the shell's fingers press it), the SEN66 sits on a 4 mm guide rail
  pressed by foam, and the tongue lies on a lid that goes with the dropped SFA40;
- its colours are warm white and orange, which the owner doesn't print.

The SFA40 breakout was dropped on 2026-11-29 (`docs/shopping-list.md`), but the design still carries its pocket, lid,
chimney, grille and grommets.

The goal: **one airQ build**, fastener-free, that prints with no support on the owner's P1S, holds every part in the
base with the hood off, survives being lifted by the hood, reads as a sibling of mini B, and comes with a sliced Bambu
project, a joint test and a builder's guide.

## Owner decisions (2026-12-20)

1. **Form: the mini B family.** Keep the airQ's wedge, 95 × 55 × 51 and its 30° screen face, and give it B's language:
   rounded edges, hex-band holes and inlays, in the owner's three PETG filaments.
2. **Sealing: no foam; TPU only if the design proves it needs it.** "Remove the foam and potentially the TPU, but let's
   see how well it works." The design starts with no TPU and no foam. The black zone wall between the electronics and
   the sensors stays, held rigidly. The air paths are kept apart by rigid printed baffles with small gaps, not seals.
3. **Approach: rework the current generator in place** (option 1 below).
4. **The outlet band uses a denser hex.** The same ⌀2.2 holes, on a **3.0 mm** hex pitch (about 49 % open, against
   36 % at B's 3.5), on the rear outlet band only. If the USB-C channel still leaves it under 660.1 mm², the shortfall
   is reported (in the check and the README), not a failure, as long as it stays well above the mini's 296.
5. **USB-C: an up/down-angle plug, turned to point down.** J1 lies flat on the board's rear edge (long axis along x,
   about 34 mm up), so only an up/down-angle plug sends the cable downward. USB-C is reversible, so it is plugged in
   the "down" way round. The cable runs in a channel straight down the rear wall to a notch in the base's lower edge;
   the outlet band sits either side of the channel. A straight cable still plugs in.
6. **Thin tape stays.** The panel's 0.1 mm double-sided tape in its pocket and the light guide's 0.2 mm adhesive pad on
   the panel's back are kept: they are part of the checked screen geometry, not fasteners.

## Goals

- **One build, `airq`.** The design formerly named `airq-snap` becomes `airq`: fastener-free, no `fastener_free` switch.
- **No support anywhere,** for every part, on the textured PEI plate: every overhang ≥ 45° from horizontal, or a bridge
  ≤ 10 mm held at both ends and named in a `PRINT_BRIDGES` table (as B's). `PRINT_UNSLOPED` is empty.
- **Every spring's beam lies in its print layer plane** (the strict reading below).
- **Visible edges are fillets,** and plate-side rounds end in a 45° facet 0.4–0.6 mm high (lesson 3).
- **The base holds every part** with the hood off: board, zone wall, SEN66, tongue. Each board is located on both of
  its free edges at both ends, with 45° lead-ins on every slot that closes blind, and takes a 0.45 mm bow (lesson 8).
- **The SEN66 stands in a cradle** whose ribs cover at least a quarter of its standing height on every face that
  needn't stay open (lesson 9).
- **The hood locks to the base** with snaps whose catches are square, freed through release slots with a 2–3 mm flat
  screwdriver; each snap holds ≥ 20 N (lesson 12).
- **Every cable is plugged in, in a written order** that never leaves a part hanging on its cable (lesson 13): J2 (the
  SEN66's GH), J4 (the tongue's Qwiic), the FFC (J7), the USB-C.
- **Deliverables:** `enclosure/airq.sc`, its exports, tests and check; renders; `enclosure/print/airq.p1s.gcode.3mf`;
  a joint test print and its sliced project; the README's airQ print and assembly guide; and
  `docs/user-guide/sections/airq.md` for the main session's build guide and BOM.
- **Retire** `airq` (screwed), `airq-mini` and `airq-mini-snap`: no build, export, test or README guide for them.
- **Mini A and mini B stay byte-identical**: their `.sc` files and exports, built before and after this work, compare
  equal.

## Non-goals

- Changing the boards, the e-ink panel, the FPC adapter or the FFC's length (the FFC route stays as checked: the custom
  73 mm cable must still fit, `test_ffc_route_length_and_service_lift`).
- Re-tuning the light guide's optics beyond what printing it without support forces.
- Firmware.
- The build guide (`docs/user-guide/airq-v3-user-guide.html`) and the BOM (`docs/shopping-list.md`): the main session
  owns them.
- The mini's shape-study files (`airq_mini_a.py`, `airq_mini_b.py`, `airq_mini_b_joint.py`, `shape_study*.py`,
  `hood_base.py`, `shape_layout*.py`) and their tests: other sessions own them.

## Anti-goals

- Any feature that needs slicer support, or a support blocker.
- A spring whose beam runs along a part's build direction.
- Fasteners, glue, foam, or a new bought part (beyond the angled USB-C cable). The panel's tape and the guide's pad
  stay (decision 6). TPU only if the first print shows the rigid design can't keep the air
  paths apart.
- A visible seam on the face or the top.
- Breaking mini A or B, even by a float: their outputs are compared byte for byte.

## Constraints

- **Printer and plate:** Bambu P1S, 0.4 nozzle, AMS, textured PEI. Plate-side faces come out satin, clear parts
  frosted.
- **Filaments (AMS), with the Bambu PETG Matte parent profile `@BBL P1P 0.4 nozzle`:** avocado PETG Matte (hood and
  base), clear PETG (light guide), matte black PETG (zone wall, button dot inlay, any light masks). There is no white
  and no orange. On the P1S, pressure advance set in a filament preset does nothing; the printer uses the K stored per
  AMS slot.
- **Air rules (unchanged):** no opening's lower edge below 10 mm above the shelf; intake and outlet on different
  faces, ≥ 20 mm apart; no opening facing up. Open areas: intake ≥ 154.5 mm² and outlet ≥ 660.1 mm² (R18). The
  SEN66's outlet path ≥ 330.1 mm² in section and its inlets' path ≥ 77.3 (R25) stay as targets for the rigid baffles.
- **Fits:** `clearances.py` (`clr_align`, `clr_remove`, `clr_snap`), with B's extra 0.5 mm next to hole fields.
  Strains within `snapfit`'s PETG allowance (2 %).
- **Toolchain:** Python generators emit SolidCraft scripts. Every size is a `Script.param` with a source comment,
  every feature is named, and every sketch ends at dof 0. One heavy SolidCraft process at a time, after checking free
  memory.
- **Shared modules the mini's shape studies import, and which must therefore keep working unchanged in what they
  return:**
  - `snapfit` (`hood_base`, `shape_study`, `airq_mini_b`);
  - `airq_check` (`shape_study_check` uses `run_commands`, `_volume`, `_near`);
  - `airq_mini` and `airq_mini_check` (`shape_layout._mini()` reads `airq_mini.build()`'s values, and
    `shape_layout._mini_rots()` reads `airq_mini_check.placements()`);
  - so also everything `airq_mini.build()` calls: `enclosure_common`, `airq_face`, `airq_mini_face`, `layout_study`.

## Approaches considered

| Approach | Trade-off | Outcome |
|---|---|---|
| **1. Rework the current generator in place** | Keeps the screen pocket, the FFC route, the light guide and their check suite (six review rounds) valid; the shell and base keep today's split, which already has no roof; the outside is reshaped and the joints redone | **Chosen** by the owner |
| 2. A new generator on mini B's `hood_base` | The most uniform with the minis, but redraws the screen, FFC and light geometry and orphans the 1,500-line check | Dropped |
| 3. B's helpers for the shell only | `hood_base` can't be edited and its form is tied to B's upright slab, so this collapses into 1 | Dropped |

## The design

### What retiring means

- `encbuild.DESIGNS` loses `airq-mini`, `airq-snap` and `airq-mini-snap`. `airq` maps to `airq.py`, which now builds
  the fastener-free design under the name `airq`.
- The files `enclosure/airq-mini.sc`, `airq-snap.sc` and `airq-mini-snap.sc` are deleted, and so are their exports
  (`export/airq-mini-*` except `airq-mini-a-*` and `airq-mini-b-*`, and `export/airq-snap-*`). The old `export/airq-*`
  files are replaced by the new design's. `airq_snap.py` and `airq_mini_snap.py` are deleted.
- Tests: `test_airq_mini.py`, `test_airq_mini_check.py` and `test_airq_mini_exports.py` go, along with the screwed and
  snap cases in `test_snapfit.py` that build the retired designs. `test_snapfit.py` keeps every case that guards
  arithmetic the shape studies use.
- **`airq_mini.py`, `airq_mini_check.py` and `airq_mini_face.py` stay as layout sources** for `shape_layout`, with a
  docstring saying so. They are no longer designs: nothing builds or exports them. They may be trimmed only where
  `airq_mini.build()`'s values and `airq_mini_check.placements()` stay equal (a test pins them, below).
- `enclosure_common` keeps the functions `airq_mini.build()` calls, unchanged. The new airQ calls them where their
  geometry stays, and uses new functions in `airq.py` where it changes. The screw-only paths (`bosses`, `screws`,
  `pilots`) may go from functions that only the airQ calls.
- `sht_site_study.py` (a closed study that compares both screwed enclosures) and its test, and `assembly_view.py`'s
  mini entry: the study is retired with its test, its conclusion stays in the README. `assembly_view.py` keeps an airQ
  entry only.
- README: the retired builds' guide sections ("Print and assembly guide (airQ mini)", "Fastener-free variant", the
  screwed airQ's guide) become a short "Retired builds" note naming the commit that last built each. The mini's
  design-history sections stay (they are the record behind `airq_mini.py`, still a layout source).
- **The A/B guard:** build `airq-mini-a` and `airq-mini-b` (and `airq-mini-b-joint`) before any change, keep copies,
  rebuild after, compare the `.sc` and every export byte for byte. A pure-Python test also pins `shape_layout._mini()`
  and `_mini_rots()` to their values today.

### Parts and colours

| Part (body) | Filament | Print orientation | What it is |
|---|---|---|---|
| `shell` (the hood) | avocado PETG Matte | the 30° face down on the plate | face, top, both side walls |
| `dot` | matte black PETG | co-printed with the shell, in its first layers | the button's dot, a flush inlay |
| `base` (today `base_plate`) | avocado PETG Matte | floor down | floor, lower front lip, rear wall, the sensor tub and every holder |
| `zone_wall` | matte black PETG | chosen so its features need no support (on its end, as today, or on its flat top) | the light and heat barrier between the board and the SEN66 |
| `light_guide` | clear PETG | chosen so it needs no support | the LED line's light pipe |
| `led_mask`, `gap_stop` (today foam) | matte black PETG | with the zone wall, or as their own small part | the light stops by D3, D4 and between the D1 and D2 feet |

Gone: `hcho_lid`, the HCHO pocket, chimney, window and grille; `gasket_out`, `gasket_in`, every grommet; `sen66_foam`,
`sen66_pad`, `zone_seal`, `sen66_top_seal`, `crease_seal`; `release_key`; the board pins' spring fingers; the screws,
inserts and bosses.

### Form (mini B's language on the wedge)

- **Envelope** 95 × 55 × 51, the 30° face and the 15 mm lip, as today.
- **Plan radius** (the vertical corners) about **6 mm**, the **top edge** (top to rear) about **4 mm**, and the **crease
  between the face and the top** a round of about 4 mm. The builder settles each radius from the renders and from what
  stays clear of the screen's window, the LED slot and the dot.
- **Plate-side rounds.** On the shell, the face's perimeter is the plate-side edge. Its round turns all the way from
  the side and top walls into a 45° facet 0.4–0.6 mm high at the plate (lesson 3, B revision 2's rim), so the rim reads
  as round and still prints.
- **The base's lower edge** gets B's reveal and its bevel at the plate.
- **The seam** between hood and base stays where today's is: round the lip's top (the crease's parting line) and down
  the sides to the floor. With the crease seal gone, the parting line at the lip's top becomes a **lap** (the hood's
  lower face edge overlaps a step on the lip's top), so no straight line of light or air runs through it.
- **The USB-C opening** gets a fillet, not a chamfer.

### Holes (hex bands)

- Round holes **⌀2.2 on a 3.5 hex pitch**, whole rows, centred on their flat, on the flats only (never on a round),
  as B's.
- **Intake band:** low on the front (the lip), wrapping round the front-right corner onto the **right side's** flat
  at the same row heights, as B's intake wraps. The lip leaves about 4–5 mm between the 10 mm line and the zone wall's
  ledge, so the front carries one or two rows. The right side gets the rows the area needs: the old HCHO pocket's space
  at the front right is now free sensor zone behind it. Holes with a part or the ledge behind them are cut blind with a
  0.6 mm skin, so the pattern stays whole (lesson 5); only open holes count toward the area.
- **Light-sensor window:** where the tongue puts the VEML7700, in the intake band in place of the holes round it, as on
  B.
- **Outlet band:** on the rear wall, low (lowest hole edge ≥ 10 mm, top under the zone wall's rib seat, about 27 mm),
  behind the outlet plenum, ⌀2.2 on a **3.0 mm** hex pitch (decision 4), whole rows, split either side of the USB-C
  cable's channel, each half centred on its span. Target ≥ 660.1 mm²; a shortfall is reported, not a failure. No wrap
  onto the left side: forward of the plenum that side faces the sensor zone, and outlet holes there would feed the
  SEN66's inlets.
- **Electronics exhaust:** a small hex band high on the rear wall, right of the USB-C, apart from the outlet band, as
  today's slots.

### Joint (hood to base)

- The hood lowers onto the base along −z, as today.
- **Snaps.** Two or more lock snaps, low on the side walls (or one per side plus one in the rear), each a cantilever in
  the side wall's plane whose beam runs **along the face's slope direction** (horizontal in the hood's face-down print,
  so it bends within the layers) and flexes outward in x. Its catch is square on the holding face and has a 45° lead-in
  on the entry face. It seats under a ledge on the base, and a slot through the base's floor under each catch takes a
  2–3 mm flat screwdriver that cams it free. Each snap holds ≥ 20 N; the arithmetic reuses `snapfit`'s and
  `hood_base.lock_snap_specs`' formulas.
- **Location.** The side walls' lower edges sit in grooves or behind lips on the base (rigid, no spring), so the joint
  takes racking without relying on the snaps.
- **Opening.** Written from the geometry as built (for example: lay it face down, push a screwdriver into each release
  slot together, lift the base). The hood carries the screen and the adapter, and the FFC joins the adapter to J7 on the
  board, which the base holds: the hood may lift only so far (today 12 mm) before the FFC is unplugged from the
  adapter's ZIF. The guide says so.

### The strict reading of "springs bend within the layers"

A spring's bending stress runs along its beam. It lies in the layer plane only if the beam's axis lies in the layer
plane: the beam is horizontal in its part's print. Its deflection may then be within the layer (best) or through the
layers (a flat flexure plate, as the button's). A beam that grows up off the plate is across the layers, however it
flexes. (B's lock snaps grow up off the plate and flex sideways. They hold because their strain is low, but they don't
meet this reading. The airQ doesn't copy them. This finding goes to the main session.)

Every spring in the airQ is listed in a `SPRINGS` table with its part, its beam's axis in print coordinates and its
deflection, and a test asserts each beam's axis has no build-direction component.

### Holding the parts (the base holds everything)

**Main board** (60 × 30, horizontal, parts up, above the zone wall).
- Located in x and y at both ends of its free edges by rigid features on the base, with 45° lead-ins:
  - its **rear edge** in a slot or under a lip grown from the rear wall, where J1 and the antenna's strip leave room;
  - its **front edge** held down by a sprung hook that is a horizontal beam in the base's print, flexing in x or y, its
    hook's top a 45° lead-in the board's edge cams aside as it goes down, its holding face either a bridge between two
    posts or a sloped face that still holds;
  - its **left and right edges** (or the pins through H1 and H2) stop it in x.
- Pins up from the standoffs through H1 and H2, as `airq-snap`, locate it; they carry no spring.
- The board's 0.45 mm bow is taken by the hook's travel, not by a squeeze.
- The board takes its place before the hood goes on, and stays put with the base tilted 90° or gently shaken.

**Zone wall.** The base holds it. Its ends rest on the tub's rails, as today, and it is held down by the board over it
(its pads under the board at H1, H2) and by rigid features (grooves, a lip on the rear wall's rib) that stop it lifting
or sliding. The board's hold therefore holds it too. Its boss notches go (no bosses).

**SEN66** (55.2 × 25.6 × 21.3 ± 0.5, standing, port face to the rear, as today). A cradle grown from the floor:
- ribs over at least a quarter of its standing height (25.6, so ≥ 6.4 mm, B's revision 2 used about 12) on both ends
  and on the connector face, between the plug and its cable's path;
- its port face against **rigid stops** round the outlet's printed collar (below), and its depth tolerance taken by
  **crush ribs** that squeeze within the base's layer plane (in x or y, never by bending a fin up off the floor);
- it drops in from above, with 45° lead-ins on every rib's top.

**Tongue** (22 × 13). With the SFA40 gone it sits in the sensor zone at the front right, its VEML7700 behind the light
window, as today. It slides into **rigid grooves** grown from the base, with crush ribs that squeeze within the base's
layer plane, as B revision 2 holds its tongue. Its Qwiic cable runs from its J1 to the main board's J4, through the
zone wall's cable notch.

### Air without seals

- **Outlet.** A printed collar round the SEN66's outlet, part of the plenum plate, its bore at least today's ring's
  area (⌀21.0, 346 mm²), its rim a small gap (about `clr_align`) from the port face: the outlet blows straight into the
  plenum and out of the rear band. The collar's front face is also the port face's rear stop, or sits just behind the
  rigid stops.
- **Inlets.** They draw from the sensor zone (the intake plenum). A rigid printed baffle on the plate between the
  inlets and the collar, with a small gap to the port face, replaces the TPU wiper.
- **Zone wall's laps.** The zone wall rests on the tub's rim (rails, plate, rear-wall rib, standoff collars) as laps,
  as today. Its ledge's front, where `zone_seal` was, becomes a lap on a rib on the lip's inner face, behind the intake
  band.
- **Cables through the zone wall.** The drawer notch stays, as an open notch with a 45° lead-in, sized so the GH and
  Qwiic cables lie in it with a small gap. No grommet.
- **How well it works** is the owner's test: the check measures the gaps and the leak paths' sections and reports
  them, and the first print's readings decide whether any TPU part comes back.

### Light

- **Crease.** The new lap at the crease replaces `crease_seal`: no straight line from the light guide's tongue runs out
  through the parting line through less than 1.2 mm of opaque material (`airq_check.light_paths`, as today).
- **LED mask and gap stop.** Today's foam blocks become black printed features with the same profiles, grown from the
  zone wall where it reaches, or a small black part that clips (rigidly, with crush ribs) to the zone wall. The
  light-leak checks (`mask_leak`, `light_paths`, `guide_surface_sight`) keep passing.
- **Light guide.** Printed with no support. The builder picks the orientation; if the feet's end faces would hang, they
  get 45° facets. The 3-D trace (`airq_check.guide_delivery`) is re-run, and the README reports delivery against
  today's.
- **Dot.** `orange_dot` becomes `dot`, a black PETG inlay, flush, printed in the shell's first face-down layers.

### Screen, adapter and FFC (as checked)

- The panel pocket, the window lip, the FFC route and its length window stay.
- **The adapter holder's arm**, which needs support today, gets a 45° underside toward the face wall (or comes from
  the zone wall's slant instead), so it prints, and still stops the adapter sliding up the slope.

### USB-C and its cable (lesson 11)

- J1 is on the board's rear edge, its long axis horizontal. An **up/down-angle plug**, plugged in pointing down
  (decision 5), leaves its cable downward. The rear wall gets a well for the plug's body, a channel straight down to
  the base's lower edge with lips that hold the cable once pressed in, and a notch through the reveal so the cable lies
  flat on the shelf. The plug envelope (body across x, out from the mouth along y, below the port's axis along z, and
  the cable's diameter) is a set of parameters, stated in the README and in `sections/airq.md` with the size limits for
  buying the cable, as B's.
- **A straight cable must still plug in** (it stands in until a side-angle cable is bought).
- The USB-C opening's top is a bridge ≤ 10 mm or a 45° roof.
- A **slack bay** for spare cable is left where the builder finds room (inside, under the board beside the SEN66's
  cables, or none if the space isn't there, said in the README).

### Joint test (lesson 7)

A 30–60 minute coupon of the riskiest joint. The builder picks which joint after the design is drawn, most likely the
hood's lock snap in its sloped side wall with the base's catch, ledge and release slot, and the board's front hook. It
is a design of its own (`airq-joint`, like `airq-mini-b-joint`), exported and sliced as
`enclosure/print/airq-joint.p1s.gcode.3mf`.

### Checks and tests

- `airq_check` runs on the new design: interference, the assembly sweeps (the hood down, the board in, the SEN66 in,
  the tongue in), the openings' areas, the leak paths, the light paths, the guide delivery, the FFC route. The checks
  that measured seals report gaps instead.
- Pure-Python tests (`tests/enclosure/test_airq.py` and new ones): the print rules (no unsloped face below 45° but the
  named bridges, each ≤ 10 mm), the springs' axes and strains, each snap's hold ≥ 20 N, the cradle's rib heights, the
  board's two-ended location and lead-ins, the hole bands (whole rows, open areas), the plate-side facets, no chamfer
  on a visible edge, every body's colour assigned.
- The A/B guard above.

### Print files

- `enclosure/print/slice_airq.py`, written after `slice_shape_study.py`: the hood with its dot, the base, the zone
  wall, the light guide and any black part on one or more textured plates, sliced with Bambu's PETG Matte parent
  profile, AMS-mapped avocado, clear and black. Output `enclosure/print/airq.p1s.gcode.3mf` and the joint test's.

### Guide

- `enclosure/README.md`: an airQ section with the design, the print table (parts, filaments, orientations, bridges,
  times), the assembly in an order that plugs in J2, J4, the FFC and the USB-C without leaving a part hanging, the
  opening steps true to the geometry, and first-print checks.
- `docs/user-guide/sections/airq.md`: the printing and assembly steps for a builder, and the BOM lines: what the airQ
  needs that `docs/shopping-list.md` lacks (an up/down-angle USB-C cable within the envelope, matte black PETG), and what it
  no longer needs (M2 inserts and screws, felt feet, TPU, all foam, the warm-white and orange filaments, and the SFA40
  items still listed).

## Settled by the builder (recorded calls)

- **The base wraps the corner rounds.** The lip and the rear wall are only 1.8 thick, so 6 and 4 mm rounds can't split
  across the parting line. The base's front and rear corners carry the full rounds up to the seam, and the hood's side
  walls meet them on the flats.
- **Horizontal cantilevers get printable undersides:** a 45° taper under each beam (in its part's print), or the beam
  lies on the plate.
- **The board's front hook** comes from a rigid post through or beside the zone wall, or the front edge is held from
  the rear wall's side by the board's own stiffness and the pins: the builder chooses against the sweeps. Only the rear
  wall reaches the board without passing the zone wall.
- **The tongue's Qwiic route and its cable length** to J4 are drawn and the length stated in `sections/airq.md`.
- **The release slots and the 10 mm rule:** as B, each slot is a closed pocket from the underside to the catch, not an
  opening into the case.

## Left to the builder

- Every radius, the hood snaps' number and place, the board's front hook's form, the cradle's rib layout, the zone
  wall's print orientation, the light guide's orientation, which joint the joint test carries, and the slack bay:
  each chosen against the checks and recorded in the README with its reason.
- Whether the LED mask and gap stop grow from the zone wall or are a separate black part.
- Where the outlet band goes if the rear wall alone can't carry 660 mm² in whole hex rows.
