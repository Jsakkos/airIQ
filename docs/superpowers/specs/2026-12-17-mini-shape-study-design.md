# airQ mini shape study: two look-and-fit models (design)

Date: 2026-12-17. Status: draft for the owner's approval.

## Intent and why

The airQ mini's fastener-free enclosure (`airq-mini-snap`, 69.5 × 50 × 42 mm) works on paper but
reads as a small retro terminal: a beige wedge with a 24° face, a step at the lip, a diagonal seam,
slot grilles and many small parts. The owner wants it **slimmer, sleeker and more modern**, then
easier to print (Design for manufacturing, "DFM") and simpler (fewer parts). The boards do not
change.

The mini will sit **on a shelf**, seen at about eye level from across a room. The four status
LEDs (two CO₂, two PM2.5) are its only display, so the light is the interface.

The owner chose to work in two phases:

1. **This design: a shape study.** Build two directions, A (soft block) and B (upright slab), as
   printable look-and-fit models that hold the real electronics. The owner prints both, puts them on
   the shelf, powers them and picks one.
2. **Later, a separate design:** the winner gets the full treatment: DFM (merge or drop the tiny
   parts, TPU strategy, grilles), simplification, and the full airflow, sealing, light and check
   work the current mini has. That phase gets its own brainstorm and design document.

## Goals

- Two models, A and B, each printable on the owner's Bambu printer with AMS, each holding the real
  main board, SEN66 and sense tongue in their planned positions, closing without fasteners.
- Each shows the shape language below (vertical face, one radius family, deliberate seam, round-hole
  perforation fields, light through flush translucent windows, a button in the face).
- Power on and see the lights: the LEDs light their windows, the button works through the face, and
  the USB-C cable plugs in from outside.
- Each model is as small as the parts allow. Targets: **A about 66 × 42 × 40**, **B about
  37 × 41 × 65** (W × D × H, mm). Report the as-built size against them.
- Each model is collision-free against the reference parts at the repo's clearances.

## Non-goals (this phase)

- Sealing the sensor zone, the tuned intake and outlet open areas (R18, R25), the light-delivery,
  sight-line and opacity analyses, and the full check table. These are phase 2, for the winner only.
- TPU parts and bought foam seals.
- Changing the existing designs: `airq`, `airq-mini`, `airq-snap` and `airq-mini-snap` stay as
  they are, with their exports and tests.
- The full-size airQ. Lessons may transfer later.

## Anti-goals

- A model that only looks right in a render: it must hold the real parts and light up.
- Small separate parts coming back in the models: no dot, no loose pins, no gaskets, no grommets.
- Heavy engineering spent on the direction that loses.

## Constraints

From the boards and the module (unchanged; read them from `hardware/interface.yaml` and the
reference designs as the existing generators do, ruling R27):

- **Main board** 60 × 30 × 1.6, plus the antenna strip overhanging 6.0 mm past its rear edge. Parts on
  top only, tallest 4.25 (J2). The four LEDs (side-emitting), J7 (unused on the mini), J5 and the
  button **all face out of the 60 mm front edge**: that edge must face the user. LED light centre 1.0
  above the board's top face; LED face on the board's edge. Button SW1: actuator 0.24 past the edge,
  0.2 travel, 1.6 N. Mounting holes H1 and H2 (⌀2.2). USB-C J1 on the rear edge at x 16.2.
- **SEN66** 55.2 × 25.6 × 21.3 (± 0.5 deep). Inlets and outlet all in one 55.2 × 25.6 face.
  Sensirion's guide: the ports must not face up or down (side-facing is fine). When the module stands
  with its long axis vertical, keep the inlets above the outlet (research notes,
  `docs/research/notes/Air quality monitor refresh/enclosure_design.md`). Its JST GH cable plugs
  into the connector face (opposite the ports).
- **Sense tongue** 22 × 13 × 1.6 (T/RH sensor and VEML7700 ambient light sensor), Qwiic cable to
  J4 (or J3). It must sit in the intake air stream, and the VEML7700 (55° half-angle, looking out of
  its front edge) needs a small window to the room.
- **Air** (keep the rules, not the full analysis): intake openings ≥ 10 mm above the shelf; intake
  and outlet on different faces, at least 20 mm apart (R26 in spirit); the SEN66's outlet should blow
  toward the outlet openings and away from the intake; never openings facing straight up.
- **Antenna** (R12): keep the antenna strip as far from the SEN66, the USB plug and any metal as the
  shape allows (the rule asks 15 mm of plastic-only space; the current mini manages 10.35 to the
  SEN66). Report the distance; it is not a pass/fail gate in this phase.
- **Print fits** from `enclosure/src/clearances.py` (`clr_align`, `clr_remove`, `clr_snap`, `wall`
  1.8, flexure sizes), so the coupon results carry over.
- **Toolchain and conventions:** Python generators under `enclosure/src/` that emit SolidCraft
  scripts, built by `enclosure/build.py`. They follow the README's "Writing a generator" rules: every
  size a commented parameter, everything named, sketches at dof 0, registered in `encbuild.DESIGNS`.
  The exports go in print orientation, as `encbuild.print_exports` writes them.
- **Materials (owner):** shell and base in **Bambu PETG Matte, avocado green**. Light windows in
  **Bambu translucent PETG, clear** (untinted), which is already loaded in the AMS, so the LED
  colours stay true. No white is loaded. PETG Matte is filled (1.37 g/cm³) and green, so it can be
  neither a light diffuser nor a neutral glow-through face.
- **One set of electronics (owner).** The board, SEN66, tongue and cables move between A and B for
  the comparison. So each model must open and close **by hand, many times** (design for at least 20
  cycles: snap strain kept well under the 2 % the snap variant allows), with no tools, no release key
  and nothing glued or stuck. Every cable unplugs and every part lifts out by hand. The README gives
  the assembly and the take-apart order.
- **Cables on hand (owner):** SEN66 cable JST GH 6-pin, **100 mm**; Qwiic cable **50 mm or 100 mm**
  (pick per model, whichever fits its route with the least slack). Each model gives the spare length
  a defined place (a slack loop along a wall or a small bay), clear of the air paths and the light
  path; the cables must not press on the boards or the SEN66.
- **USB-C plug (owner, measured):** overmold **12.1 wide × 6.5 high**; the opening and the antenna
  distance use these (today's model assumed 12.5 × 7).

## Approaches considered

| Approach | What it is | Trade-off | Outcome |
|---|---|---|---|
| A: soft block | Today's inside layout (board flat on top, SEN66 standing under it) in a vertical-faced, rounded block; seam as a reveal at the base | Lowest risk, most of today's checked layout carries over; still 66 mm wide, reads as a small box | **Build as model A** |
| B: upright slab | The main board stands on its LED edge (board plane vertical, front edge vertical and facing forward), the SEN66 beside it; the light becomes two vertical bars | Smallest footprint (about 15 cm² against 35), strongest shelf presence; the inside is redesigned | **Build as model B** |
| Refined wedge | Keep the slope, soften it | A slope serves a desk seen from above, not a shelf | Dropped |
| Cylinder or puck | Round plan | A 60 mm board needs about ⌀70: bigger | Dropped |
| Glow-through face | LEDs shine through a thinned shell wall | Works in white; the owner's avocado PETG Matte is filled and green, so it would block light and tint red and amber | Dropped |
| White inlay window | AMS white region flush in the face | No white loaded | Dropped |
| Separate clear guides | Today's slots and clear parts | Extra parts to print and place; visible slots | Fallback only |
| **Co-printed translucent windows** | The light windows and their light path are translucent PETG regions of the shell's own print job (AMS), as the orange dot is a region of today's shell job | One print, no loose guide; PETG bonds to PETG; costs a colour swap on each layer that has both | **Chosen for both models** (owner: "use clear guides"; translucent PETG loaded) |

Two-phase plan (compare two look-and-fit models, then fully engineer one): owner's choice over two
fully engineered designs.

## The design

### Shared form language (both models)

- **One volume, vertical front.** No lip step, no slope. The front face is flat and vertical.
- **One radius family.** Generous vertical-edge (plan) radii and a smaller radius on the top edges.
  Every edge that sits on the bed in a part's print orientation gets a 45° chamfer of about 0.5 mm,
  not a fillet (it prints, and hides elephant's foot). The builder picks the radii; keep them
  consistent across both parts of a model.
- **A deliberate seam.** The shell is a cap over a base. The seam is a horizontal reveal near the
  bottom (the base set in, a shadow line), or on the underside. It is never diagonal and never
  crosses the front face.
- **The front is quiet.** On the front: the light windows, the button and small labels. Only an intake
  field and the light-sensor window may share the front, when that face's air rule requires it. The outlet and the
  USB-C go on the back.
- **Perforation fields, not slots.** Openings are regular grids of round (or hex) holes, laid out as a
  deliberate field. Print-friendly size: holes about ⌀2.0–2.5 with webs ≥ 1.2. They print as
  vertical holes in a wall, or as a field in a face that prints flat. Open area is not tuned in this
  phase, but each field should give at least today's areas (intake ≥ 154.5 mm², outlet ≥ 296 mm²), so
  the powered model breathes sensibly.
- **Light windows.** Each half (CO₂, PM2.5) has a flush translucent window in the face, co-printed in
  translucent PETG in the shell's job. A translucent body runs from the face back toward the LEDs (a
  short light pipe), boxed by avocado walls. An avocado rib separates the two halves. Exit faces
  print against the textured plate, which frosts them. Exact shape is the builder's call; the model
  will show whether a plain window is even enough.
- **Button.** A flexure cut in the face wall over SW1, with its push rod. No separate dot, no colour,
  no raised marker: at most a subtle flush or debossed mark, part of the shell. Reuse today's
  flexure sizes (`clearances.py`) and its arithmetic (`airq_face.flex_params`) where they still fit.
- **Labels.** Small debossed "CO₂" and "PM2.5" next to their windows, 5 mm cap height (the coupon's
  legible size), 0.4 deep. (Builder's call on exact place; owner may ask to drop them after seeing
  the models.)
- **No fasteners.** The shell closes on the base with one simple snap that a hand opens: for
  example a friction rim with shallow detents, or latches with a finger-pressed release. No release
  key. Reuse `snapfit`'s arithmetic where it fits. Built for repeated opening (one set of
  electronics, above).
- **Feet.** Optional. If used, printed into the base, not bought.

### Model A: soft block

- Inside layout as today's mini: SEN66 standing with ports to the rear, board flat above it, LEDs at
  the front edge, the tongue in the intake stream, USB-C out the back. Today's `airq_mini` positions
  and `layout_study` are the starting point, moved to suit the new outline. The zone wall and seals
  are not needed in this phase: a simple deck or ledges hold the board.
- Outline about 66 × 42 × 40, vertical face, plan radii and top radius per the shared language.
- Light windows in the upper front, horizontal, one per half (as today's band), button at the top
  right.
- Intake: a hole field low on the front or on the lower sides (≥ 10 mm up); outlet: a hole field on
  the back, behind the SEN66's outlet; seam as a reveal round the base.

### Model B: upright slab

- The main board stands with its plane vertical (the y–z plane) and its 60 mm front edge vertical,
  facing forward, so the LEDs and the button point out of the front. The builder picks which end of
  the board is up, choosing for the cables (J2 and J4 are on the board's left end, x = 0), the antenna
  (the rear-right corner, x 41–59) and the USB-C (x 16.2 on the rear edge). The first guess is the
  antenna end **up**, with USB-C low on the back and the CO₂ LEDs low and PM2.5 high on the front.
- The SEN66 stands beside the board, long axis vertical, **inlet end up** (Sensirion). Its port face
  looks sideways or to the rear, never up or down. The builder picks between the two:
  - ports to the side wall (a plenum between the port face and that wall, outlet holes on that side
    or the back);
  - ports to the rear (the outlet straight out the back).
- The front is narrow, about 37 wide. The two light windows are vertical bars, one per half, with
  the labels beside or under them. The button is at the top or bottom of the front, wherever SW1
  lands.
- The tongue sits in the intake path near the SEN66's inlets, its VEML7700 behind a small round
  window. Intake: a hole field on the front or the side opposite the outlet; ≥ 10 mm up.
- Footprint about 37 × 41, height about 65 (at 1.6 : 1 it is steadier than the IKEA Vindstyrka). The
  builder checks that a 10° tip does not topple it, or widens the base reveal.

### How the parts are held (both models, this phase)

- The SEN66 in a printed cradle (ribs on the base) that locates it by its body. No foam pads, no gasket
  ring; the outlet may simply face its hole field.
- The main board held by its two mounting holes on printed pins (as the snap variant's pins), clamped
  by a rib or finger of the shell when it closes, or slid into printed slots (B suits slots: a vertical
  board drops into a channel).
- The tongue held by a printed slot or clip on a rib, not a loose pin.
- Cables: room for the SEN66's GH cable (100 mm) and the Qwiic cable (50 or 100 mm) with plugs on
  (5 mm plug room, the existing rule), a route that assembly can follow, and a place for the slack
  (Constraints).

### Checks (this phase)

- Interference: 0 against `ref_main`, `ref_tongue` and `ref_sen66` placed in the model, at the
  `clr_*` clearances; the cable keep-outs and plug-room boxes included.
- Bounding box of each model against its target (report; not a gate).
- The shell's way on: it lowers onto the base along its closing direction without meeting anything
  (a swept probe, as the existing checks do).
- The USB-C opening on J1's axis, sized for the overmold.
- The button: the flexure's rod reaches SW1's actuator with the existing gap and stop arithmetic.
- Every opening's lower edge ≥ 10 mm above the shelf; intake and outlet ≥ 20 mm apart on different
  faces.
- Antenna-to-SEN66 distance reported.
- Exports: each part in its print orientation (`print_exports`), the translucent windows as a
  separate body exported with the shell (the `orange_dot` pattern: same job, keep relative place),
  every 3MF opening with one part per body.
- Fast tests in `tests/enclosure/` for each model: parameters and names, values read from
  `interface.yaml`, the committed `.sc` matching the generator. The SolidCraft tests for the bounding
  box and interference where `solidcraft-cli` is present.

### Deliverables

- Two generators (names are the builder's call, for example `airq_mini_a.py`, `airq_mini_b.py`),
  registered in `encbuild.DESIGNS`, their `.sc` files and print exports (`export/airq-mini-a-*`,
  `export/airq-mini-b-*`).
- A hero render of each, from the same angle, and one of both side by side at the same scale
  (`docs/user-guide/tools/render.py` can be reused).
- A short README section: what the models are for, how to print them (AMS: avocado PETG Matte plus
  translucent PETG in the shell job), how to assemble them, and what to compare.
- What to compare (owner's checklist): look on the shelf, size, lights from across the room (even,
  CO₂ and PM2.5 distinct, colours true), the button's feel, how easy assembly is, the antenna
  distance.

## What is left to the builder

- Exact outline sizes, radii, wall placement, the seam detail and the snap.
- Model B's board end-up and the SEN66's port direction, within the constraints above.
- The hole-field layout and hole size within the print-friendly range.
- The translucent window's shape and depth.
- The internal holding features (pins, slots, cradle ribs, clips).
- Print orientations, as long as the front face prints on the textured plate or the builder says why
  not.

## Owner answers (2026-12-17)

- Cables: GH 6-pin 100 mm; Qwiic 50 and 100 mm on hand.
- One set of electronics, moved between the models.
- Translucent PETG loaded is clear.
- USB-C overmold 12.1 × 6.5.
- Antenna versus size (2026-12-17, after the layout study `enclosure/src/shape_layout.py`): A is the slim
  option (its antenna strip about 1.8 mm from the SEN66, accepted); B is the wider one, its SEN66 ports to
  the side for about 9.75 mm of antenna margin. The two hedge each other; Wi-Fi RSSI on the printed models
  settles it.
- A is about 68.5 wide (2026-12-17), not 66: J2's and J4's plugs need 5.0 of room past the board's left
  edge, with the board against the right wall.
- B is about 76 tall (2026-12-17), not 65: the board's 60, the J2/J4 plug bay past its end (5.0 of plug
  room and a ⌀3 bend), and the parts standing clear of the base's rim and snap pads.
- The corner (plan) radius is about 3 to 3.5 (2026-12-17), not 6: the board's corners (A) and the USB-C
  opening near the rear corner (B) sit close to the walls. Each layout gives its own `r_plan`.

## Calls made in this document (for the owner to check)

- The models are new designs; the four existing designs and their exports stay as they are.
- The light windows are co-printed clear PETG regions of the shell job, not separate guides.
- No TPU and no foam in this phase; the SEN66 sits in a printed cradle with no outlet seal.
- Labels kept, small and debossed (5 mm, 0.4 deep).
- Open areas at least today's (intake ≥ 154.5, outlet ≥ 296 mm²), not tuned.
- Antenna distance reported, not a gate.
- Model B's first guess: antenna end up, inlet end of the SEN66 up.
