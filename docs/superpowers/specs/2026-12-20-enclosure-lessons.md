# What the mini B prints taught us (2026-12-20)

The owner printed the mini's shape studies A and B, then B's revision 1 (hood and L-base) and its joint test, on a
Bambu Lab P1S with the 0.4 nozzle and an AMS, on the textured PEI plate. This note collects what those prints
showed, for every enclosure variant still going forward. Each entry gives the rule, then the evidence for it.
`enclosure/README.md` (sections "Shape study" and "airq-mini-b revision 1") and
`docs/superpowers/specs/2026-12-19-mini-b-revision-design.md` have the full design behind each one.

## Which variants go forward (owner, 2026-12-20)

- **Kept, all fastener-free:**
  - the airQ with the e-ink screen (today `airq-snap`);
  - the mini's model A (`airq-mini-a`);
  - the mini's model B (`airq-mini-b`).
- **Dropped:**
  - **the screwed builds** (`airq`, `airq-mini`). The owner will not continue with any version that uses fasteners, so
    the BOM loses the M2 inserts and screws.
  - **the old mini form** (`airq-mini-snap`). The shape studies replace it. This is the controller's ruling; it only
    stops the design going forward and deletes nothing from git.
- **Ongoing work happens only on the kept variants:** each kept variant gets its own print and assembly steps, and only
  those steps go into the build guide.

## Printing

1. **Nothing may need support.**
   - Every overhang is ≥ 45° from horizontal, or else a bridge ≤ 10 mm that a `PRINT_BRIDGES` entry names.
   - Choose each part's print orientation first.
   - Split parts when one orientation cannot print everything. The single-piece B was printed with supports, and the
     supports near the top came out mangled. Splitting it into a hood (printed front face down) and an L-base (printed
     floor down) removed every support.
2. **Springs bend within the layers, never across them.**
   - A snap arm, clip or flexure must flex so that its bending stress lies in the plane of the layers.
   - Revision 1's tongue clip grew straight up off the plate and flexed sideways. It snapped at its root, on a layer
     line, at 1.6 % strain.
   - B's lock snaps bend within the layers and work: a little loose, but they hold, and two blades open them easily.
3. **Visible outer edges get fillets, not chamfers.**
   - On a face printed against the plate, end the fillet in a 45° facet one or two layers high (about 0.4–0.6 mm). The
     rim then reads as round and still needs no support.
   - The owner found B's front rim odd: a 45° facet 1.0 high plus a round turning through only 45° reads as a chamfer.
4. **Labels are flush inlays in black filament, printed in the face-down first layers.**
   - Every stroke is ≥ 0.8 mm, measured on the built geometry.
   - A subscript gets its outline thickened by an offset (the built-in font has no bold), so that it can be smaller and
     still print.
   - Debossed text was too hard to read. The inlays came out crisp.
5. **Hole fields that look intentional.**
   - Use bands of a hex pattern (⌀2.2 at a 3.5 pitch).
   - Where a part or a fin sits behind a hole, cut that hole blind with a 0.6 mm skin, so the pattern stays whole.
   - Holes in vertical walls printed with ragged tops in damp PETG. Dry the filament before blaming the geometry.
6. **Deliver ready-to-print Bambu projects.**
   - Ship `enclosure/print/*.gcode.3mf`, sliced for the textured plate.
   - Use filaments with the Bambu PETG Matte parent profile, `@BBL P1P 0.4 nozzle` (it lists the P1S). AMS mapping:
     avocado PETG Matte as the shell colour, clear PETG for light windows and guides, matte black PETG for labels.
   - On the P1S, pressure advance set in a filament preset does nothing: the printer uses the K stored for each AMS
     slot (the avocado slot's is 0.030).
7. **Test the risky joint first.** A 30–60 minute coupon of the joint or holder (the "joint test") is cheaper than a
   3.5 h case.

## Holding the parts inside

8. **The base holds every board.**
   - Locate each board on both of its free edges, at both ends: floor slots, guides, and a locator from the hood at the
     top.
   - Take a PCB bow of up to 0.45 mm into account.
   - Give every slot that closes blind a 45° lead-in.
   - B rev 1's board was held at its top front corner only, and the top feels loose.
9. **Sensor modules sit in cradles tall enough to hold them.**
   - A module standing on end needs ribs over about a quarter of its height, on every face that doesn't have to stay
     open.
   - B rev 1's SEN66 stood in ribs only 4–5 mm tall and needed more support at the bottom.
10. **No part depends on a spring that bends across layers to stay put** (see 2).
    - Prefer rigid grooves the part slides into, held by crush ribs that squeeze within the layer plane.
    - B rev 1's tongue was free once its clip broke.

## Cables and assembly

11. **Route USB-C to the base.**
    - Design for a side-angle ("left/right angle") USB-C plug, with its size limits in the README and the BOM. A
      straight cable stands in until one is bought.
    - Leave a slack bay for spare cable loops.
12. **The case opens rarely, but it must survive being lifted by the shell.**
    - Use snaps with square catches, freed through release slots.
    - Write the opening steps as the geometry actually requires (for B: both snaps freed together).
13. **The README's assembly steps must plug in every cable**: J2 (GH), J4 (Qwiic), the USB-C. Order the steps so the
    builder never holds a part that hangs on its cable.

## Process

- **Build from the Python generators** in `enclosure/src`:
  - Build: `uv run --with pyyaml python enclosure/build.py <design>`.
  - Tests: `uv run --with pytest --with pyyaml pytest tests/enclosure/<file>`.
- **SolidCraft check suites are slow** (B's takes about 12 min) and use a lot of memory:
  - Run one heavy process at a time.
  - Check free memory before starting.
- **Every size is a `Script.param`** with a source comment, every feature is named, and every sketch ends at dof 0.
- **Never use bare `git stash`** (other sessions share the stash).
