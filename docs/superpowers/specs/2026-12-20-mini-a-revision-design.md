# airQ mini A, revision 1: hood and L-base, built to the print lessons (design)

Date: 2026-12-20. Status: draft for the owner's approval.

Follows the shape study (`2026-12-17-mini-shape-study-design.md`). Everything there still holds unless this document
changes it. The rules in `2026-12-20-enclosure-lessons.md` bind this work; the one place the owner overrode them for A
is marked (plate-side edges). B's revision 1 (`2026-12-19-mini-b-revision-design.md`, its plan
`docs/superpowers/plans/2026-12-19-mini-b-revision.md`) is the pattern: the same split, the same snaps, inlays and
bands, adapted to A's flat board.

## Intent and why

The owner keeps three fastener-free variants: the airQ with the screen, mini A and mini B (2026-12-20). Each gets its
own print and assembly steps in the build guide. B has been reworked twice from its prints; A is still the first
shape-study build, which predates every lesson:

- Its shell prints front face down, so its back wall is a 64 × 33 mm ceiling, and its H1 clamp rib hangs from it. The
  project carries tree supports for both. The owner's print came out without supports, but a ceiling that size
  breaks the lessons' 10 mm bridge limit, so A cannot rely on it.
- The board sits on one pin at H2 and is held only by ribs of the shell; with the shell off nothing holds it.
- The tongue stands in a 1.5 mm channel with one shell rib at its top.
- The labels are debossed (hard to read, lesson 4), the hole fields are blocks, the edges are chamfered at the plate.
- The USB-C cable leaves the back about 31 mm up and hangs.
- The owner's print: no supports needed, and the parts fit together "slightly loosely, but they do fit".

The goal: an A that prints with no supports, assembles into a unit that can be lifted by its hood, holds its board,
SEN66 and tongue in the base by itself, routes the cable down to the shelf, reads clearly, and looks like B's sibling.

## Goals

- No support anywhere, for any part, on the textured PEI plate.
- Every spring (snap, detent, crush rib) flexes within the layer plane of the part it is printed on.
- Visible edges rounded with fillets; no chamfers on show.
- Black flush label inlays with every stroke ≥ 0.8 mm; hex hole bands, blind where something sits behind them.
- The base holds the board at both ends of its free edges, with lead-ins, alone (hood off, base tilted 90°).
- The SEN66 in a cradle tall enough to hold it; the tongue in rigid grooves with crush ribs.
- The USB-C cable runs down the back to the shelf from a down-angle plug; a slack bay holds the spare cable.
- A short holder test print, and a sliced project for the textured plate.
- A's print and assembly guide in `enclosure/README.md` and `docs/user-guide/sections/mini-a.md`.

## Non-goals

- Sealing the sensor zone, tuning open areas or light paths, antenna work beyond reporting the distance.
- Model B, the airQ with the screen, the screwed and old-mini builds (other sessions).
- The build guide HTML and `docs/shopping-list.md` (the main session's); A's BOM differences go in `mini-a.md`.
- Firmware.

## Anti-goals

- Any feature that needs slicer support or a support blocker.
- A seam on the front, the top or the sides.
- New loose parts, glue, fasteners or bought hardware (the down-angle cable is the owner's cable, not part of the unit).
- Changing B's built output: `airq-mini-b`'s `.sc` and exports must be byte-for-byte what they are before this work.

## Constraints

Unchanged from the shape study: the board, SEN66 and tongue (from `hardware/interface.yaml` and the references), the
air rules (lowest opening ≥ 10 mm above the shelf; intake and outlet on different faces, ≥ 20 mm apart; nothing facing
up), the `clearances.py` fits (`clr_align` 0.15, `clr_remove` 0.20, `clr_snap` 0.25, `wall` 1.8), the generator
conventions (every size a commented `Script.param`, everything named, sketches at dof 0, registered in
`encbuild.DESIGNS`), the USB-C straight overmold 12.1 × 6.5.

From the lessons and B's revisions:

- **Printing.** Every overhang ≥ 45° from horizontal, or a bridge ≤ 10 mm held at both ends, named in
  `PRINT_BRIDGES`; `PRINT_UNSLOPED` empty. The hood prints front face down; the base floor down.
- **Plate:** textured PEI. **Filaments (AMS):** avocado PETG Matte (hood, base), clear PETG (windows), matte black
  PETG (labels), all on Bambu's PETG Matte / PETG Translucent profiles `@BBL P1P 0.4 nozzle`. Pressure advance set in
  presets does nothing on the P1S (the AMS slot's K is used).
- **Next to a wall with holes** the gap is `clr_holes` (`clr_remove` + 0.5).
- **PCB bow** up to 0.45 mm, and board thickness 1.6 ± 0.16.
- **Opening** is rare; a 2–3 mm flat screwdriver is fine. The unit must survive being lifted by the hood: each snap
  holds ≥ 20 N, assembly strain ≤ 0.02.
- **Shared modules** (`hood_base.py`, `shape_study.py`, `shape_study_check.py`, `shape_layout*.py`,
  `slice_shape_study.py`, `encbuild.py`) change only where A needs it, behind options B does not set, so B's output
  is unchanged (build `airq-mini-b` before and after and compare). The main session also edits them: keep the edits
  small. `airq_mini_b.py` and B's files are not touched.
- **One heavy SolidCraft process at a time**, free memory checked first.

## Owner decisions (2026-12-20)

- **Split: hood + L-base**, as B. The hood is the front, top, left and right walls; the base is the floor and the
  back wall. Chosen over one shell printed top down (layer lines on the front, labels as 25-layer vertical inlays,
  26 mm board posts) and over a third, separate back panel.
- **Plate-side edges: plain fillets, no 45° facet.** "I don't like the 45 degree facet. Fillets alone are fine."
  This overrides lesson 3's facet for A: the hood's front rim and the base's bottom edge end tangent to the plate.
  It is the one accepted overhang beyond 45° in A (the last ~29 % of each fillet's height, about 1.2 mm on a 4 mm
  round): note it in `PRINT_UNSLOPED`'s comment as the owner's ruling, not as an omission.
- **USB-C: designed for a down-angle ("up/down angle") plug.** A's J1 lies flat, so a side-angle plug (B's) would send
  the cable sideways along the back: to the right across the antenna, to the left into a corner with no room to bend
  down. A down-angle plug drops the cable straight down. A and B therefore need different cables.
- **The plug head at the top of the back: step the seam** (after the builder check). J1's axis is about 30.8 up and
  the down-angle head reaches about 4 above it (the well's top about 35), but B's back wall ends `r_top + frame_lip`
  under the top (32.5 at H 37.5). The base's back wall rises locally round the well into a matching notch in the
  hood's top return, so the U seam on the back jogs up round the USB opening (mostly hidden by the plug), and the case
  stays about 37.5 tall. Chosen over making A about 40 tall.
- **Look: B's family.** Corner (plan) radius 6, top radius 4, the front rim plain fillets of those radii. Size grows to make
  room (below).
- **Hole bands: quiet front.** The front keeps only the two windows, the labels, the button and the light sensor's
  hole. The intake band is on the left side only; the outlet band wraps round the back-right corner (right side and
  back).

## Approaches considered

| Approach | Trade-off | Outcome |
|---|---|---|
| **Hood + L-base** | No ceiling anywhere; board, J1's opening, the plug well, cradle and tongue grooves all on the base, so they line up by construction; labels and windows in the hood's face-down first layers; reuses `hood_base`; costs a U-shaped seam on the back | **Chosen** |
| One shell printed top down | No back seam, no ceiling; front shows layer lines; labels can't be first-layer inlays; the board needs 26 mm posts | Dropped |
| Shell + separate back panel | As the chosen one, plus a part and a joint | Dropped |

| USB-C plug | Trade-off | Outcome |
|---|---|---|
| **Down-angle** | Cable straight down a channel; case about 5 mm deeper so the plug ends flush; a different cable from B | **Chosen** |
| Side-angle (B's) | One cable type for both; but no route down: across the antenna or into a corner too tight to bend | Dropped |

| Intake band | Outcome |
|---|---|
| **Left side only (quiet front)** | **Chosen** |
| Wrapped round the front-left corner onto the front | Not chosen |

## The design

### Parts and printing

| Part | Body | Prints | Filament |
|---|---|---|---|
| Hood | `shell` | front face down | avocado |
| L-base | `base` | floor down | avocado |
| Windows | `window_co2`, `window_pm` | with the hood, in place | clear |
| Labels | `label_co2`, `label_pm` | with the hood, in place (first 3 layers) | black |

The hood keeps A's front: two horizontal clear windows in the upper front over the LEDs, the labels under them, the
flexure button over SW1 at the top right, the light sensor's round hole at the left. Nothing grows from the hood's
top or side walls unless its underside (−y in the hood's print) is 45° or it is grown from the front wall.

### Form

- `r_plan` 6 (vertical edges), `r_top` 4 (top edges, also the back's top edge, as B).
- **The hood's front rim:** the front face's edges are the front vertical edges (`r_plan`) and the front top edge
  (`r_top`), as on B; each a plain quarter-round fillet tangent to its walls and to the plate (no facet). SolidCraft's fillets failed on B's front top corners on one body (`hood_base`'s "Plate
  bevels"), which is why B builds its front as a separate envelope intersected with the block: do the same, with
  plain fillets on the envelope (no chamfer), as an option of `hood_base` that B does not set. If a plain fillet still
  fails at the corners, build the profile another way (a swept or lofted cut); keep corner blends as B has them.
- **The base's bottom edge:** a fillet (not `bed_chamfer`), no larger than the foot's `reveal` allows.
- **Other visible edges** (the hood's skirt edge at the reveal, the frame's edge on the back): fillets, or left sharp
  where a fillet would not show; no chamfers on show. Chamfers stay allowed inside (lead-ins, bores) and where they are
  the 45° that makes an overhang print.
- The base keeps the horizontal **reveal** (0.6) round its foot; the back gets B's U-shaped seam (the base's back
  wall fills the hood's return frame, its side edges in the frame's grooves, its top edge under the top return).
- **Size.** About **72.5 × 46 × 37.5** (W × D × H), from 68.45 × 41.09 × 35.45. The owner was told about 70.5 wide;
  the button forces 2 mm more (see "calls"):
  - W: the board stays where it is from the left wall (J2's and J4's plug room); the case grows about 4 mm to the
    right, so the flexure's slot round SW1 (3 mm in from the board's right edge) stays on the front's flat outside the
    radius-6 round (B's rule: slot `flex_flat_m` 0.5 clear of where the round starts), and the board's front-right
    corner clears the round.
  - D: the down-angle plug, seated on J1's mouth, ends flush with the back face (the plug envelope below).
  - H: the plug head and `r_top` 4 over J2's plug and the flexure; the builder sets H to the smallest that clears.
  - Report the as-built size against these.

### Joint (hood to base)

- The hood slides **down** onto the base, the back wall's side edges running in the frame's grooves, as B
  (`hood_base.hood_and_lbase`).
- Two **locking snaps** (`hood_base.lock_snap`), one low on each side wall, square catch, released by a 2–3 mm flat
  screwdriver through a slot in the base's floor; below the bands' 10 mm line. Each holds ≥ 20 N; `lock_snap_specs`
  and `release_specs` must pass. B's snaps came out "a little loose, but they hold": keep B's values (`lock_d` 0.45,
  `snap_len` 6) unless a snap must move to fit A's inside; the builder places them clear of the tongue, the cradle and
  the cable.
- Opening: the two snaps must be freed together (as B); the README says so.

### Inside layout

The poses stay A's (`shape_layout.layout_a`): the board flat on top with its parts up and LEDs at the front, the SEN66
on the floor under it standing on its long edge (its ports to the rear, the inlet end left), the tongue on edge at the
left with its VEML7700 at its front edge behind the light hole. A new layout module, `shape_layout_a1.py` (as
`shape_layout_b1` is for B), places them in the new case and derives the bands, the plug envelope, the well and the
channel. `shape_layout.py` is not edited. The builder may move the SEN66 or the tongue within the case where the plug
well, the cradle or the grooves need it, keeping the air rules and the clearances.

### Holding the board

The board lies flat at about 27.6 up, over the SEN66. The base holds it alone; the hood only clamps it.

- **Corner guides, both ends of both free edges.** Four guides from the base hold the board's four corners: front-left,
  front-right, rear-left, rear-right. Each is a rigid L (or a slot) round its corner with a **ledge** under the board
  and **45° lead-ins** on its inner faces above the board, so a board dropped in up to about 1 mm off its place is
  guided in. A guide may stand on the floor (a post) or come from the back wall (the rear corners); it must keep
  clear of the SEN66 (and its depth tolerance), the tongue and its grooves, J2's and J4's plugs and cables, the slack
  bay, the antenna strip and its way in, J1, the plug well, and the parts' courtyards on the board's top face (the
  board only offers its bare edge strips; `hood_base.board_courtyards` has them).
- **Grip.** The board must stay in with the hood off and the base tilted 90° or turned over and tapped (as B's grip
  coupon test). Hold it with **crush ribs** on the guides' inner faces, squeezed by the board's edges in the board's
  plane: vertical ribs on vertical faces of a floor-down part are squeezed within the layer plane. State their
  interference and the press and hold forces (as `hood_base.detent_specs` does for B's lip), with the board's
  thickness and outline tolerances. No spring that bends across layers: a vertical post that bends sideways is such a
  spring, so the guides themselves are rigid.
- **PCB bow.** The ledges and the hood's clamps take up to 0.45 mm of bow: the board rests on the ledges at its
  corners, and the clamp's stop is set so a bowed board is held without forcing it flat.
- **The hood's clamps.** When the hood is on, ribs or fins from the hood press down over the board's bare corners with
  `clr_align` (today's clamp ribs, reshaped): each grows from the front wall or has its −y face at 45°, so it prints
  face down with no support. With the hood off the board must still not lift out by itself (the grip above).
- **Mounting holes.** The pins at H1 and H2 may stay (a pin through H2 locates it well) or go; nothing may rely on a
  pin hanging from the hood that needs support.

### Holding the SEN66

- The cradle's ribs rise to about **12 mm** (more than a quarter of its 25.6 mm standing height) on the front
  (connector) face, both ends, and the back where the ports allow; the port face's ribs stay low under the inlet and
  outlet, as today's rear ribs, or are absent where they would block a port.
- `clr_align` round it, the port face the datum, the ±0.5 depth tolerance taken (the check's `extremes`).
- The connector face's ribs leave the GH plug's room. The module still drops in from above, before the board.

### Holding the tongue

- The tongue stands on edge at the left as today. Both of its 13 mm-deep end edges (front, at the VEML7700, and rear)
  slide down into **rigid vertical grooves** grown from the base's floor. The floor is the stop.
- **Crush ribs** inside the grooves squeeze the tongue's faces or edges within the layer plane (horizontal). They hold
  it against about 1 N of cable pull and still let it slide out by hand. State their interference.
- The grooves touch only the tongue's bare board: where its parts face (HDC3022 and VEML7700 sides) the groove leaves
  their courtyards clear. The front groove must not shade the VEML7700's field of view through the light hole
  (55° half-angle).
- The hood's tongue tip rib goes (or stays as a stop only if it prints and does not bear).

### USB-C and the cable

- **Plug envelope** (parameters, until a real cable is measured), from J1's mouth on J1's axis:
  - head: `plug_w` 12.5 across (x, along J1's long axis), from J1's mouth to `plug_out` 12 out (y), from
    `plug_up` 4.0 above to 4.0 below the axis (z);
  - drop: the same width, the last `plug_t` 7.5 of the 12 (y), from the axis down to `plug_down` 24 below it (z);
  - cable `cable_d` ⌀4.5 leaving the drop's bottom.
  These are guesses for a down-angle USB-C plug; the README and `mini-a.md` give them as the size limits to buy to,
  and the first print is checked with the cable the owner buys.
- **The well** in the base's back wall: the envelope plus `clr_remove`, open to the back face and through to the
  board's rear edge over the head (as B's), solid elsewhere. Its top lies above the panel's top edge, so the back
  wall carries a **step**: a raised tab round the well's top (at least `wall` over it, its top 45° or a bridge in
  the base's print), its top and sides fitting a notch in the hood's top return with `groove_play`; the top tongue
  and groove stop either side of the notch (the step's sides take their place). Build the step and the notch in
  A's generator, or as a `hood_base` option B does not set; the hood's way on (sliding down) must stay clear. A straight 12.1 × 6.5 overmold must still reach J1.
  The well's top is a ceiling in the base's floor-down print: a 45° roof or a bridge ≤ 10 mm.
- **SEN66 ports.** The drop hangs behind the SEN66's port face. Keep at least the shape study's port-to-wall gap
  (4.45 mm) in front of the SEN66's inlet; the builder moves the SEN66 forward (into the slack bay's depth) or the
  well's x, whichever the checks favour, and reports the gap.
- **The channel** for the ⌀4.5 cable from the drop's bottom down the back face, with lips that hold the pressed-in
  cable (B's: a `cable_d - 0.4` mouth), and a **notch** through the foot and reveal so the cable lies flat on the shelf.
- **Antenna.** The well, the plug and the cable keep away from the antenna strip (the back-right); report the
  distances (antenna to SEN66, to the plug).
- With the plug in the base's back wall, J1 and its opening line up by construction.

### Hole bands

- Round holes ⌀2.2 on a 3.5 hex pitch, in whole rows, centred on each flat, holes on the flats only (not on the
  rounds), lowest hole edge ≥ 10 mm up.
- **Intake band:** a horizontal stripe on the **left side only**, beside the tongue and the SEN66's inlet end.
- **Outlet band:** a horizontal stripe low on the **right side**, continuing at the same row heights onto the **back**
  (on the base's back wall, right of the plug well and channel, `clr_remove` clear of them), one stripe round the
  back-right corner, behind the SEN66's outlet end.
- Where a part, a groove, a crush rib or a fin sits behind a hole within `clr_holes`, cut the hole **blind** with
  `blind_skin` 0.6 left inside, so the pattern stays whole (B's `blind_holes` rule). The tongue's bare back stands
  about 2.5 mm in from the left wall, outside `clr_holes`, so the holes in front of it stay open: the tongue is meant
  to sit in the intake air. The grooves and anything else within `clr_holes` of the wall blind their holes. Only open
  holes count toward the areas: intake ≥ 155 mm², outlet ≥ 296 mm² (the study's minimums). If the intake falls
  short, the band grows upward toward the board as far as J2's and J4's plugs (which stand against the left wall)
  allow; if it is still short, stop and report (builder's call, 2026-12-20).
- The air rules hold: intake (left) and outlet (right, back) on different faces, ≥ 20 mm apart through the walls.

### Labels

- "CO₂" and "PM2.5" under their windows, flush **black inlays** 0.6 deep (`hood_base.inlay_labels`), bodies
  `label_co2` and `label_pm` exported with the hood. Cap height 6 (B's), the CO₂'s "2" a real subscript with its
  outline thickened, every stroke ≥ 0.8 mm measured on the built geometry; `WEB` clear of the windows. The labels
  may move or shrink the gap to their windows to fit under them.

### Slack bay

The floor in front of the SEN66 (today's `ko_bay`), kept free of guides, grooves and ribs, ≥ the GH's spare loop
(100 mm cable) and the Qwiic's (50 or 100 mm, whichever fits the new route), under the 10 mm line and off the board's
underside. The builder may resize it to the new case and the moved SEN66.

### Holder test print

One print of about 30–45 minutes, no support, sliced as `enclosure/print/airq-mini-a-holders.p1s.gcode.3mf`:

- a piece of the base with one board corner guide and its crush ribs at full height, and a matching corner of a
  dummy board-thickness plate or the real board (the real board's corner, as B's grip coupon takes the real board);
- a piece of the base's floor with the two tongue grooves and their crush ribs (the real tongue slides in);
- optionally a short piece of the SEN66 cradle, if it fits the time.
B's snaps and back-wall grooves are proven by B's joint test and need no new coupon; if A's snaps differ from B's,
add a snap piece.

### Print files

- `enclosure/print/airq-mini-a.p1s.gcode.3mf`, through `slice_shape_study.py --model a`, on the textured plate, with
  Bambu PETG Matte `@BBL P1P 0.4 nozzle` for avocado and black and Bambu PETG Translucent for clear; three filaments,
  the hood plate with windows (filament 2) and labels (filament 3), the base plate; **no support** (the slice reports
  none); flush volumes as B's. A's own process preset may become B's (`shape_study_b1.process.json`) or a copy
  of it; tree supports off.
- The holder test sliced the same way.
- Floating-vertical-shell bands in the preview accounted for as B's are (`FLOATING_ACCOUNTED`).

### Checks

As the shape study's and B revision 1's, through `shape_study_check` (A's `run` passing):

- No unsloped overhang (`PRINT_UNSLOPED` empty apart from the owner's plate fillets), every bridge in
  `PRINT_BRIDGES` and ≤ 10 mm.
- Interference: 0 against `ref_main`, `ref_tongue`, `ref_sen66` (both depth extremes) at their fits, and the cable,
  plug and bay keep-outs; the crush ribs' stated bites accounted (as B's `rider_bites` / `board_bites`).
- The hood's way on: it slides down over the base with the board, tongue and SEN66 in place.
- The board's way in: from above, past the lead-ins, onto the ledges, with the cable and plug keep-outs.
- The plug well: the envelope seated on J1's mouth fits with `clr_remove` and ends at or inside the back face; the
  straight overmold passes; the cable's path to the shelf is clear.
- Bands: whole rows, the same rows round the corner, open areas ≥ the minimums, blind holes where something faces
  them, the 10 mm line, intake–outlet ≥ 20 mm.
- Labels: every stroke ≥ 0.8 mm.
- Every spring flexes in its part's layer plane (a test per spring: its bending axis against the print direction).
- B unchanged: `airq-mini-b` built before and after, `.sc` and exports identical.

### Deliverables

- `enclosure/src/airq_mini_a.py` rebuilt (and `shape_layout_a1.py`, a holder-test generator), `airq-mini-a.sc`,
  exports `enclosure/export/airq-mini-a-{shell,base,window_co2,window_pm,label_co2,label_pm}.{3mf,step}`, the holder
  test's `.sc` and exports; tests in `tests/enclosure/`.
- Renders through `docs/user-guide/tools/shape_study_render.py` (hero, back, exploded), replacing `study_a*.png`.
- The sliced project and the holder test project.
- `enclosure/README.md`: A's revision section with its print guide (filaments, plates, flush, the holder test first)
  and assembly guide (every cable plugged: GH at the SEN66 and J2, Qwiic at the tongue and J4, the USB-C; an order in
  which no part hangs on its cable), opening steps true to the geometry (both snaps together), first-print checks.
- `docs/user-guide/sections/mini-a.md`: the builder's print and assembly steps, and A's BOM lines that differ from B
  (the down-angle USB-C cable and its size limits; the Qwiic length if it differs).
- A draft PR against `claude/mini-enclosure-design-426a68`.

## What is left to the builder

- The exact case size within the rules, the frame's sizes (B's).
- The corner guides' shape and place, the ledges, the crush ribs' size and count, the hood's clamps.
- The tongue grooves' shape and crush ribs; whether the H1/H2 pins stay.
- The cradle's rib layout within the rules.
- The plug well and channel shape within the envelope; the SEN66's and tongue's exact places.
- The bands' rows and columns, the snaps' places.
- The holder test's exact pieces.

## Calls made in this document (for the owner to check)

- **The seam's step round the well**: a raised tab of the base's back wall in a notch of the hood's top return
  (owner: "step the seam"); its exact shape is the builder's.
- **About 72.5 wide, not 70.5** (asked 2026-12-20, not yet answered; this document goes ahead with 72.5): with corner radius 6, the button's flexure (SW1 is 3 mm in from the board's right
  edge) needs about 4 mm more room on the right to stay on the front's flat. A smaller corner radius (4.5) would need
  about 2.5 mm.
- The down-angle plug envelope (12.5 wide, 12 out, 4 up, 24 down, a 7.5 drop, cable ⌀4.5) is a guess until a cable is
  bought.
- B's snaps unchanged (their looseness accepted on B).
- The board's grip by crush ribs on rigid corner guides, the hood's clamps as a second hold.
- Cradle ribs about 12 mm, as B revision 2.
- The SEN66 may move forward to keep 4.45 mm in front of its inlet behind the plug well.
- The base's bottom edge a small fillet.
