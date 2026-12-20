# airQ mini, case A (the soft block): print and build

Case A is the airQ mini's low, wide case: the board lies flat over the SEN66, and the tongue stands at the left. It is
fastener-free, as B is. This page is the builder's steps; the design notes and the checks are in `enclosure/README.md`
("airq-mini-a revision 1"). Size: 72.45 × 45.3 × 38.48 mm (W × D × H).

![Case A](../img/study_a1.png)

## What A needs that B does not

Everything else on B's bill of materials is the same for A (the boards, the SEN66, the GH cable, the filaments).

| Item | A | B |
|---|---|---|
| USB-C cable | **down-angle** plug ("up/down angle", the cable leaves the plug downward when the plug points forward into the back of the case). Limits, from the plug's mouth: head at most 12.5 wide and 12 long, at most 3.5 above and 3.5 below the USB-C's centre line; the bend (the last 7.5 mm of the 12) at most 24 below the centre line; cable at most ⌀4.5. A straight plug also fits (an overmold up to 12.1 × 6.5) but stands out of the back. | side-angle plug |
| Qwiic cable | 50 mm (A's route is short; a 100 mm one leaves too much in the slack bay) | 100 mm |

The USB-C limits are a guess until a real cable is measured: check the one you buy against them before printing.

## Print

Files in `enclosure/print/`:

- `airq-mini-a-holders.p1s.gcode.3mf`: the **holder test**. Print it first. It is one plate, about 33 minutes,
  avocado only, no support (the snap's hood strip has a brim: peel it off).
- `airq-mini-a.p1s.gcode.3mf`: the case. Plate 1 is the hood, front face down, with its clear windows and black
  labels; plate 2 is the L-base, floor down. No support anywhere.

1. Open the project in Bambu Studio (File > Open Project). It opens sliced.
2. Use the textured PEI plate.
3. Load the AMS and map the slots in the print dialog: avocado PETG Matte to filament 1, clear PETG to filament 2,
   matte black PETG to filament 3. The holder test uses filament 1 only.
4. Print the holder test, then plate 1 (the hood), then plate 2 (the base).

### The holder test

Five pieces cut from A's case at full size:

- **post**: the board's rear-left corner guide. Press the real board's rear-left corner down into it. It should snap
  past the crush bump with a firm push, sit on the ledge, and not drop out when you turn the piece over and tap it.
- **tongue**: the floor with both tongue grooves. Before printing it, measure the tongue's thickness with calipers on
  a bare strip: the grip is set for 1.60 mm, and a PCB can be 0.16 mm either way. If yours differs, set `tg_rib_i` to
  0.15 + 1.60 − your thickness. Slide the real tongue down into them, parts side to the right. It
  should go down by hand to the floor and stay when you turn the piece over; it should come out with a firm pull.
- **cradle**: the SEN66 cradle's front-right corner. Drop the SEN66 in: it should go down without force and not rock.
- **snap base** and **snap hood**: A's left snap. Its spring is a beam in the base, cut free of the rim; the hood's
  wall carries a rigid catch. Stand the snap hood strip on the snap base's narrow outer ledge, its catch toward the
  beam, and push it straight down. It should click in with a firm push and not pull up again. Then push a 2–3 mm flat
  screwdriver up through the slit under the beam, under the catch, leaning it in toward the beam: its tip rides up
  the beam's sloped underside, the beam moves in and the strip lifts out.

If a hold is too tight or too loose, report it before printing the case (`enclosure/README.md` says which parameter
sets it).

## Assemble

No part hangs on its cable at any step.

1. Plug the GH cable into the SEN66.
2. Drop the SEN66 into its cradle on the base's floor, ports to the back, inlet end left.
3. Plug the Qwiic cable into the tongue.
4. Slide the tongue down into its two grooves at the left, its light sensor to the front, until it stands on the
   floor.
5. Lay the board on its four corner guides, parts up, LEDs to the front: put the front corners in first, under their
   lead-ins, then press the rear corners down past the crush bumps until the board sits on all four ledges.
6. Plug the GH's free end into J2 and the Qwiic's into J4, from the left. Put the spare cable in the slack bay, the
   floor in front of the SEN66, keeping it low and off the board's underside.
7. Lower the hood straight down onto the base (the base's back wall runs in the hood's back grooves) until both side
   snaps click. The left one is A's own: its spring is in the base, so the click is the base's rim giving.
8. Plug the down-angle USB-C through the back into J1, then press its cable into the channel down the back to the
   notch at the foot, so the case stands flat.

## Open

1. Unplug the USB-C.
2. Free both snaps together, as on B: each springs back into its pocket as soon as its screwdriver comes out, and
   the hood can't tilt far enough on one snap to lift the other clear. Hold the case up, level. Push a 2–3 mm flat
   screwdriver up into each slot in the base's underside, both at once (two screwdrivers; a second person helps):
   - left: the wide part (about 3 × 1.3 mm) of the slit along the base's left edge, about 31 mm from the front. Push
     up and lean the screwdriver in toward the case's middle: it rides up the spring's sloped underside and pushes it
     in off the catch;
   - right: the slot about 5 mm in from the base's right edge, about 34 mm from the front (B's).

   While both are in, lift the hood a millimetre or two. Past the pockets the catches ride on the beam and on the
   pad, as they did on the way on, and the screwdrivers can come out.
3. Lift the hood straight off.
4. Unplug J2 and J4.
5. Lift the board out (rear corners first).
6. Pull the tongue up out of its grooves.
7. Lift the SEN66 out.

## First-print checks

- The hood goes down and both snaps click without force. Lifted by the hood, the case comes up with it. The hood
  comes off again with the two screwdrivers.
- The board stays in with the hood off and the base turned over and tapped.
- The tongue stays in its grooves with the hood off, and its cable pull doesn't lift it.
- The USB-C plug you bought goes into J1 with the hood on, and its cable lies in the channel; the case stands flat.
- The windows are clear (not tinted green) and the labels are black and crisp.
- The button clicks.
