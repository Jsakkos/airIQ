# airQ: printing, assembly and opening

The airQ (95 × 55 × 51 mm, the e-ink model) is **fastener-free**: no screws, inserts, foam, TPU or feet. The hood
clicks onto the base with four snaps and comes off with a small screwdriver from below. Every part prints without
support on the Bambu P1S's textured PEI plate. This section is for a builder; the design's own notes are in
`enclosure/README.md` ("airQ enclosure" and "Print and assembly guide (airQ)").

![The airQ from the front left](../img/airq_rework.png)

![The airQ with its hood lifted](../img/airq_rework_exploded.png)

![The airQ from the rear right: the outlet and exhaust bands, the USB-C well and its cable channel](../img/airq_rework_back.png)

## What to print

Open `enclosure/print/airq.p1s.gcode.3mf` in Bambu Studio: it is sliced and ready (AMS slot 1 avocado PETG Matte,
slot 2 clear PETG, slot 3 matte black PETG). Load your calibrated filaments into the same slots.

| Plate | Parts | Filament | Time, filament |
|---|---|---|---|
| 1 | the hood, its face's dot | avocado (the dot black) | 1 h 11 min, 20.3 g (0.7 g of it black) |
| 2 | the base | avocado | 1 h 40 min, 37.7 g |
| 3 | the zone wall, the two light stops, the adapter keeper | black | 1 h 43 min, 12.7 g |
| 4 | the light guide | clear | 17 min, 1.1 g |

**Print the joint test first** (`enclosure/print/airq-joint.p1s.gcode.3mf`, one plate, 35 min, 2.7 g): a piece of the hood
with one snap and the matching corner of the base. Click it together, pull it apart by hand, release it through the
floor pocket with the screwdriver, and press the main board's H2 hole onto the pin. If the snap is too stiff or too
loose, or the pin too tight, say so before the full print: they are parameters.

**After printing:**

- Each hood snap is joined to the wall at its tip by a 0.3 mm print web, so it can't flex while it prints. **Break the
  four webs** before you assemble: push each snap's tip inward with a fingertip until the web snaps.
- Air the printed parts for several days in a ventilated room before you trust the VOC readings. New PETG gives off
  VOCs, and the SEN66 reads them.

## Assembly

The base holds every part. Build it up on the bench, then put the hood on last.

1. **SEN66 into its cradle.** Plug its GH cable in first. Lower the module, port face to the rear, between the cradle's
   ribs: the crush ribs at the ends squeeze it. Press it back against the port stops.
2. **Tongue into its grooves**, at the front right, its Qwiic cable plugged in: slide it forward into the two grooves
   until it stops. The VEML7700 then sits behind the light window in the front.
3. **Lay the cables.** The tongue's Qwiic cable runs down behind the tongue, forward under it, left along the floor and
   up into the zone wall's notch. The SEN66's GH cable goes up into the same notch.
4. **Zone wall on.** Fit it over the two standoffs' spigots, the cables lying in its notch.
5. **Main board on.** Its two V-lips grip from different sides (the left one, on a post, over the board's left edge;
   the rear one, on the rear wall, over the radio module's antenna from behind), and the pins stand 1.8 mm over its
   underside, so it goes in in this order:
   - Hold it with its right end raised about 10° and its front a little up, and push its left edge left into the left
     V-lip.
   - Lower the right end, the front still a little up, until H1's hole goes onto its pin.
   - Turn it a little about the left lip, so the antenna strip at its right rear slides back under the rear V-lip.
   - Swing its front down onto the two pins (H1 and H2) until it sits on the zone wall's pads. The pins' crush ribs
     hold its front end. Plug in J2 (the SEN66's GH cable) and J4 (the tongue's Qwiic cable).
6. **USB-C cable.** Plug the angled plug into J1 from behind, its cable pointing down. Press the cable into the rear
   wall's channel, down to the shelf.
7. **The hood's inside**, on the bench, face down:
   - Tape the e-ink panel into its pocket with the 0.1 mm double-sided tape.
   - Fold the panel's tail into the FPC adapter.
   - Stick the light guide (clear) into the LED slot from inside, with a 0.2 mm adhesive pad on the panel's back.
   - Stick the two light stops (`led_mask` in front of D3 and D4, `gap_stop` between the D1 and D2 feet) on the panel's
     back, each with a 0.2 mm pad.
   - Stick the adapter keeper on the panel's back over the adapter board's upper edge, also with a 0.2 mm pad.
8. **The FFC.** Push its end into J7 on the main board, contacts up, and close the latch. Hold the hood about 12 mm over
   the base, push the FFC's other end into the adapter's ZIF and close it. Make the FFC's three 45° folds once, over a
   fold jig, and don't flex them again.
9. **Hood down.** Lower the hood straight down, centred, its side walls' feet between the base's rails and side lips.
   Press until all four snaps click.

**Before power:** check all 24 FFC conductors for continuity after the folds, and FPC pin 1 to J7 pin 1.

## Opening

1. Turn the airQ upside down onto a soft cloth: the hood's top on the table, the floor up.
2. Under each of the hood's side walls there are two slots in the floor (3.2 mm long), four in all. Push a 2–3 mm flat
   screwdriver straight down into one slot, about 15 mm, until it presses the snap's catch. Its sloped underside moves
   the catch 0.65 mm out, off its ledge.
3. Lift that corner of the base a little, so the catch rides on the rail's face and can't catch again. Do the other
   three snaps the same way.
4. Lift the base straight up **at most 12 mm**, level and without shaking it: the board now hangs from its V-lips and
   the pins' crush ribs, the zone wall on it. The FFC still joins J7 on the board to the adapter in the hood. Reach in
   through the gap, open the adapter's ZIF and pull the FFC out of it (the end you pushed in last). Then lift the base
   off.

## Bill of materials: changes for this airQ

What the airQ now needs that `docs/shopping-list.md` doesn't list (or lists differently):

| Item | Qty per airQ | Notes |
|---|---|---|
| **Avocado PETG Matte** (Bambu PETG Matte) | about 57.3 g | The hood and the base. Replaces the warm-white shell material |
| **Matte black PETG** (Bambu PETG Matte) | about 13.4 g | The zone wall, the light stops, the adapter keeper and the face's dot. Replaces the orange and the dark-grey filament |
| **Clear PETG** | about 1.1 g | The light guide, printed bare |
| **USB-C cable, up/down-angle plug, the cable pointing down** | 1 | The plug must fit within 12.5 mm wide, 8 mm out from the board, 4 mm up and 17 mm down from the plug's axis, with a cable at most 4.5 mm thick. The cable runs down the rear wall's channel to the shelf. A straight plug also fits, standing out of the back |
| **Qwiic cable, JST SH 4-pin, 200 mm** | 1 | The tongue to J4. The route is about 165 mm |
| **Adhesive pad, 0.2 mm** | 4 | The light guide, the two light stops and the adapter keeper, on the panel's back (the list says 3) |

What it no longer needs:

- M2 heat-set inserts, M2 × 5 machine screws and M2 × 6 self-tapping screws.
- Felt feet.
- TPU 95A: no gaskets or grommets.
- All foams: `sen66_foam`, `sen66_pad`, `zone_seal`, `sen66_top_seal`, `crease_seal`, and the `led_mask` and `gap_stop`
  foam (they are printed in black PETG now).
- Warm-white and orange filament.
- The SFA40 breakout's lines (already dropped on 2026-11-29), and the `hcho_lid`.

Unchanged: the SEN66 and its GH cable, the e-ink panel and its 0.1 mm tape, the FPC adapter, the 73 mm FFC (order it
after the coupons), the main and tongue boards, and the 5 V supply.
