# airQ mini B, revision 1: printable, strong, tidy (design)

Follows the shape study (`2026-12-17-mini-shape-study-design.md`); everything there still holds unless
this document changes it. Model A is not touched in this round; it comes back later with the same ideas.

## Intent and why

The owner printed and assembled both shape-study models (2026-12-19) and wants to keep both. B's first
prints showed what to fix before it can be a unit worth building more of:

- **The shell needs support it cannot print.** B prints front-face down, so its rear wall is a roof
  about 40 mm over an empty shell, with the rib that stops the board's top end hanging from it
  (`airq_mini_b.PRINT_UNSLOPED`). With supports from the bed only, the slicer grew thin trees up
  through the front intake holes; they wobbled and the top turned to spaghetti, twice.
- **The board is loose until the shell is on.** The base's channels hold only the board's lower
  edges.
- **The labels are hard to read.** Debossed 0.4 mm text in matte green does not show.
- **The USB-C cable hangs in the air** from the port, about 50 mm up the back.
- **The look is not finished.** The corners read hard (r 3 / r 2) and the hole fields look clipped to
  whatever space was free, off-centre and ragged.

The goal of this round: a B that prints with **no supports at all**, assembles into a unit that can be
**lifted by its shell**, holds its board by itself, routes the cable down to the shelf, reads clearly,
and looks deliberate.

## Goals

- No support anywhere, for either part, on the textured PEI plate.
- The hood (shell) and base lock together so the unit can be lifted by the hood and survives
  ordinary handling; opening is rare and may need a small screwdriver.
- The base holds the board upright and in place with the hood off.
- A right-angle USB-C plug and its cable run from the port down the back to the shelf; a straight
  plug still works meanwhile.
- Larger, softer edges; hole fields as deliberate bands; labels in black, flush, legible.
- A short joint test print before the full print.
- Print files sliced for the textured plate and the owner's calibrated filaments.

## Non-goals (this round)

- Model A (later, separately).
- Sealing the sensor zone, tuning open areas, light-path tuning, antenna work beyond reporting.
- Fuzzy skin (the owner may try it later as a slicer setting; nothing in the model depends on it).
- Firmware.

## Anti-goals

- Any feature that needs slicer support, or a support "blocker" to stop one.
- A seam on the front, the top or the sides.
- New small loose parts, glue, fasteners or bought hardware (the right-angle cable is the owner's
  cable, not part of the unit).
- Breaking model A: A's generator output (its `.sc` and exports) must not change in this round.

## Constraints

Unchanged from the shape study (read there): the boards and SEN66 sizes, the air rules (intake ≥ 10 mm
above the shelf; intake and outlet on different faces, ≥ 20 mm apart; never openings facing up), the
`clearances.py` fits, the toolchain and generator conventions, the USB-C overmold 12.1 × 6.5.

New or changed:

- **Plate:** the owner now prints on the **textured PEI** sheet. Faces printed on the plate come out
  textured (satin), not glossy; clear windows come out frosted.
- **Filaments (AMS):** Bambu PETG Matte avocado (hood, base), clear PETG (windows), **matte black
  PETG** (labels). The owner is calibrating all three (temperature, flow dynamics, flow rate,
  retraction) and will supply the values; the print files must take them.
- **Opening:** rare (owner). A release with a 2–3 mm flat screwdriver is fine. This replaces the
  shape study's "open by hand, many times, no tools".
- **Strength:** the assembled unit can be **lifted by the hood** (owner) without the base dropping,
  shifting or creaking: each snap alone holds at least **20 N** pulling the base off (the base with
  its contents weighs under 1 N), and assembly strain stays within `snapfit`'s PETG allowance.
- **Size:** B may grow about **5 mm wider** (owner approved, about 46 → 51 mm) and a couple of
  millimetres deeper; height stays about 76.
- **Right-angle USB-C plug:** the owner has none yet. B's J1 is turned with the board, so the
  receptacle's long axis is vertical; for the cable to leave **downward** it must leave along the
  plug's long side: a **side-angle ("left/right angle") plug**, not an "up/down angle" one (that one
  would point the cable sideways). Design envelope, measured from J1's mouth with the plug fully in:
  body **7.5 across the back (x)**, **12 out from the mouth (y)**, from **7 above** the port's axis to
  **24 below** it (z); cable **⌀4.5 max**, leaving the body's bottom. The first print is checked with
  the cable the owner buys; the envelope is a parameter.

## Approaches considered

How to remove the roof (owner chose the first):

| Approach | Trade-off | Outcome |
|---|---|---|
| **Back wall on the base (L-base + hood)** | Hood keeps the face-down front and co-printed windows, has no roof; board, port, plug recess and groove all on one part; costs a seam on the back and an inside rework | **Chosen** (owner: "as long as the assembly is strong enough") |
| Shell printed top-down | No support, smooth top; front gets layer lines; B's tall windows can't be co-printed (hundreds of swaps), so they become separate inserts | Dropped |
| Settings only (supports on the front wall's inside) | Least work; still ~40 mm of support to dig out of every shell, still a gamble, rough inside | Dropped |

Hole look (mockups shown 2026-12-19; owner chose B):

| Option | Outcome |
|---|---|
| A: aligned square grid, the light window one of its holes | Not chosen |
| **B: wraparound hex bands** | **Chosen**, adjusted: the intake band wraps onto the **right** side, not the left, because the outlet is on the left and the air rule keeps intake and outlet off the same face (shown to the owner) |
| C: rounded slots in the windows' shape | Not chosen |

Cable route (owner chose 1): right-angle plug in a recess plus a groove (**chosen**); any straight
cable with a groove below the plug; an internal extension putting the port at the base.

## The design

### Parts and printing

- **Hood** (front, top, left and right walls): avocado, with the two clear windows and two black
  label inlays co-printed. Prints **front face down** on the textured plate.
- **Base** (floor and the **back wall**, an L): avocado. Prints **floor down**; the back wall stands
  vertical.
- No support in either: every overhang is ≥ 45° from horizontal or a short bridge (≤ 10 mm, supported
  at both ends). The generator lists every bridge, as `PRINT_BRIDGES` does today, and
  `PRINT_UNSLOPED` is empty for B. The roof rib and its prongs go.

### Form

- Plan radius (vertical edges) **6 mm**, top-edge radius **4 mm**, the same on the back's vertical
  edges.
- Edges that sit on the plate in a part's print orientation (the hood's front perimeter, the base's
  floor perimeter) keep the look of the round but print: the round ends in a **45° bevel** at the
  plate instead of running tangent to it, so no layer overhangs more than 45°. (Replaces the shape
  study's 0.5 mm chamfer rule for these edges.)
- The base keeps the horizontal **reveal** at the bottom, as today.
- **The back seam:** the hood wraps round the back's vertical edges and top edge with a narrow
  return frame; the base's back wall fills the frame's opening flush with its face, leaving a
  U-shaped seam (sides and top) on the back only. The frame's inside is a 45° slope so it prints
  face-down without support.
- The extra width goes where the USB-C needs it (the right side, toward J1), so the opening and the
  plug recess sit on the back's flat, inside the frame, clear of the 6 mm rounds.

### Joint (hood to base)

- The hood slides **down** onto the base, as today.
- The back wall's two side edges run in **grooves** in the hood's frame along their full height (a
  tongue-and-groove open at the bottom), and its top edge tucks under the frame's top return. The
  back wall cannot bow or peel away, and the joint takes racking.
- Two **locking snaps**, one low on each side wall (below the outlet band's 10 mm line on the left).
  They do not release by pulling (catch face square, not 45°). Each releases with a small flat
  screwdriver pushed through a **slot in the underside** of the base; nothing about the release shows
  from the front, sides or top. Reuse `snapfit`/`hand_snap_specs` arithmetic for strain and the 20 N
  hold.

### Holding the parts

- **Board:** the base holds it alone. The floor channels stay; the **back wall gets a channel along
  the board's rear edge**, above and below J1, to near the board's top end. The board must not fall
  out with the hood off when the base is tilted 90° or gently shaken: the channels grip it (a small
  detent bump or a sprung lip the board passes on the way in), not just guide it. The hood only
  locates the board's top front corner, with a rib grown from the front wall (prints face-down).
- **Clearance next to hole fields:** wherever a board edge, part or the antenna faces a wall with
  holes, the gap is `clr_remove` plus **0.5 mm** for the holes' printed roughness inside (A's first
  print ate the whole gap at its antenna end).
- **SEN66:** the base's cradle and rails as today, ports to the left wall, the plenum and its ribs as
  today.
- **Tongue:** clips into the hood as today (it rides with the hood), every feature grown from the
  front wall or sloped.
- **Cables:** the GH and Qwiic routes and the slack bay as today; nothing may sit where the roof rib
  was if that space is the slack bay.

### USB-C and cable

- J1's opening in the base's back wall, sized for the 12.1 × 6.5 overmold as today. It is now on the
  same part as the board, so it lines up with J1 by construction.
- Below the port, a **well** in the back wall for the side-angle plug body (the envelope above, plus
  `clr_remove` round it). A fully seated plug's face lies on J1's mouth, which is flush with the
  board's rear edge, so the well runs **through to the board's edge**: over the plug's length the
  board's edge is exposed at the bottom of the well, with nothing between it and the plug. The well's
  side walls and the back wall round it are solid; it opens only to the back face and to the board's
  edge. The case grows deep enough (about 3 mm) that the envelope ends flush with the back face, not
  proud of it.
- A straight plug must still plug in: the well and the opening together pass the 12.1 × 6.5
  overmold to J1.
- From the well's bottom, a **channel** for the ⌀4.5 cable down the back wall to the bottom edge,
  with lips that hold the cable once pressed in, and a **notch** through the base's foot and reveal
  so the cable lies flat on the shelf. The well and channel keep `clr_remove` from the board's back
  channel and from the outlet band; the board's back channel therefore exists **above J1 and below
  the well**, not beside it.
- The well's top (over the plug body) is a ceiling in the base's floor-down print: slope it or keep
  it a bridge ≤ 10 mm.

### Hole fields (option B, adjusted)

- Round holes **⌀2.2 on a 3.5 hex pitch**, as today.
- **Intake band:** high on the front, from just above the windows (about 62 mm up) to the top round's
  start (H − 4), continuing at the same row heights onto the **right** side's flat, so the band reads
  as one stripe round the front-right corner. The light sensor's window stays where the tongue puts it
  (about 62.5 mm up) and sits **inside the band's lowest row**, in place of the holes round it (with
  `WEB` clear), as in the mockup the owner chose; the band does not start above it.
- **Outlet band:** low on the **left** side's flat (lowest hole edge ≥ 10 mm up) continuing at the
  same row heights onto the back's panel (left of the plug recess and groove), one stripe round the
  back-left corner.
- Each band is whole rows, centred on its flat, the same rows on both faces it spans; no partial
  blocks. Holes stay on the flats (not on the 6 mm rounds). Open area at least today's: intake ≥
  155 mm², outlet ≥ 296 mm² (the mockup gave about 217 and 316).
- The air rules still hold: intake (front, right) and outlet (left, back) on different faces, ≥ 20 mm
  apart, the SEN66's outlet blowing toward the outlet band.

### Labels

- "CO₂" and "PM2.5" beside their windows as today, now **flush inlays in black PETG**, about 0.6 mm
  deep (three 0.2 mm layers from the face), as their own bodies exported with the hood (as the
  windows are), so their colour is a slicer assignment.
- Every stroke at least **0.8 mm** wide (two 0.4 mm lines), the subscript included: larger or bolder
  text (or an outline offset of the built-in font) as the builder finds; the labels may grow and move
  to fit.

### Joint test print

- One small print (about 30 minutes or less, no support) to check the fits on the owner's calibrated
  filament before the 3–4 hour print: a short height of the hood's side wall with one snap and the
  back-wall groove, the matching corner of the base, and a short length of the board's back-wall
  channel that takes the real board's edge. Exported and sliced like the rest.

### Print files

- `enclosure/print/airq-mini-b.p1s.gcode.3mf` resliced for the **textured PEI plate**, three
  filaments (avocado, clear, black), no supports (the slice must report zero support), the flush
  volumes extended to the black (black into clear needs the most). The calibrated values (nozzle
  temperature, flow ratio, pressure advance, retraction) go into the three filament profiles the
  slicing script uses; until the owner sends them, the profiles keep today's values and the README
  says so.
- The joint test print sliced the same way.
- The one-plate smooth-PEI project (`airq-mini-ab.p1s-smooth.gcode.3mf`) holds the old B: it is
  removed in this round (A's own project stays as it is).

### Checks

As the shape study's checks, plus:

- B has no unsloped overhangs (`PRINT_UNSLOPED` empty) and every bridge listed and ≤ 10 mm.
- The hood's way on: it slides down over the base, including the back wall in its grooves.
- The board's back-wall channel and floor channels: 0 interference with `ref_main` at the fit, and
  the detent's grip present.
- The plug well: the envelope, seated on J1's mouth, fits with `clr_remove` and ends at or inside the
  back face; the straight overmold passes to J1.
- The channel and notch: the ⌀4.5 cable path from the well to the shelf is clear.
- Hole bands: whole rows, the same rows across each corner, areas ≥ the minimums, the air rules.
- Clearances next to hole fields include the 0.5 mm roughness allowance.
- Labels: every stroke ≥ 0.8 mm.
- Model A's `.sc` and exports unchanged.

### Deliverables

- The updated B generator (and any shared helper it needs, without changing A's output), `.sc`,
  print exports, the joint test design and its exports.
- Renders of the new B (hero, exploded) and assembly images for the README.
- The README's shape-study section updated for B: parts, printing on the textured plate with three
  filaments, assembly and opening (the screwdriver release), the cable route, the joint test.
- The resliced print files.

## What is left to the builder

- Exact outline sizes, the frame's return width, the groove and tongue sizes.
- The snap's form and place (within the strength and release rules), the release slot.
- The detent or sprung lip that grips the board.
- The plug recess and groove shape within the envelope; the bevel size at the plate edges.
- The bands' exact rows and columns within the rules; label size and font treatment.
- The joint test's exact pieces.

## Owner answers (2026-12-19)

- Keep both models; focus on calibration and B now, A later.
- Cable: design for a right-angle plug; a straight cable is used for now.
- Labels: in filament; matte black PETG is loaded.
- Plate: switching to the textured sheet.
- Roof fix: back wall on the base, "as long as the assembly is strong enough".
- Opening: rarely; it should survive being lifted by the shell.
- About 5 mm wider is fine.
- Hole layout: option B (wraparound bands).

## Calls made in this document (for the owner to check)

- The intake band wraps onto the right side, not the left (air rule).
- Snaps lock against pulling and release with a screwdriver from underneath.
- 20 N per snap as the lift-by-the-hood target.
- 0.5 mm added to clearances beside hole fields.
- Labels about 0.6 mm deep, strokes ≥ 0.8 mm; they may grow.
- A side-angle ("left/right") USB-C plug; envelope 7.5 × 12 × (7 up, 24 down), cable ⌀4.5, until a
  real cable is measured. The well opens through to the board's edge; the case grows about 3 mm deeper
  so the plug sits flush.
- The light sensor's window sits inside the intake band's lowest row (as in the chosen mockup).
- The old one-plate smooth-PEI project is removed.
- Fuzzy skin left out of the model.
