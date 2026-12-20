# airQ mini B, revision 2 (short design)

**Status:** approved by the owner on 2026-12-20 ("make the fixes"), after printing revision 1.

**Rules:** the rules in `2026-12-20-enclosure-lessons.md` apply, and so do revision 1's Global Constraints (in
`docs/superpowers/plans/2026-12-19-mini-b-revision.md`).

## Why

The owner likes revision 1's form. The prints showed four problems:

- The tongue's clip snapped off, so the tongue floats free.
- The main board feels a little loose at its top.
- The SEN66 needs more support at its bottom.
- The front rim reads as a chamfer, which looks odd.

The lock snaps are a little loose, but they hold and open easily, so they stay as they are.

## Goals

1. **The tongue is held without a flexing part.**
   - Both of the tongue's ends slide into rigid grooves grown from the front wall, entering from the hood's open back.
     The left groove exists already; a matching right groove is added.
   - The front wall is the stop against −y.
   - Crush ribs inside the grooves squeeze the tongue within the layer plane (in x or z, never by bending a fin along
     y). They hold it against light cable pulls, about 1 N, and still let it slide in and out by hand.
   - Each groove's ledge under the tongue runs only where the tongue's underside has no parts. Its upper side, over the
     tongue's bare top face, can run the full length.
   - The old clip fin, hook and top fin are removed. So is the groove's closed rear end, unless it is still needed
     as a stop.
2. **The board's top is held at both corners.**
   - A second locator, with lead-ins, holds the board's top rear corner. It comes from the hood's roof, its underside at
     45° in the face-down print, or from a parts-face wall on the base's back guide where J1 and the module don't sweep.
     The implementer chooses with the interference and sweep checks.
   - It must clear the J2 and J4 plugs, the slack bay and the hood's path down.
3. **The SEN66 sits in a taller cradle.**
   - Its ribs go from 5 mm to about 12 mm, on the front and rear ends and on the connector side.
   - The port side stays low, under the outlet port.
   - The module still drops in from above. The slack bay stays clear.
4. **The front rim reads as a round.**
   - The hood's front perimeter becomes a fillet that turns all the way from the side wall to a 45° facet only
     0.4–0.6 mm high at the plate. Today it is a 1.0 mm facet plus a round of only 45°.
   - Its radius is chosen so that the rim looks round in the renders. The front's labels, windows and holes stay clear
     of it.
   - SolidCraft's fillets failed at that rim before (see `hood_base.py`'s "Plate bevels"). If a plain fillet fails,
     build the profile another way, for example a swept or lofted cut.
5. **A holder test print, about 30–45 minutes:**
   - a piece of front wall with both tongue grooves and the crush ribs;
   - a piece of floor with the SEN66 cradle;
   - if the rear locator comes from the hood, a piece of roof with it.
   - It is sliced as `enclosure/print/airq-mini-b-holders.p1s.gcode.3mf`, so the owner can check the fits before
     printing the case.

## Not changing

- The lock snaps, the labels and their subscript, the windows and the hole bands, except where a hole now faces a new
  fin (that hole becomes blind, and intake stays ≥ 155 mm²).
- The cable route.
- Model A, which another session handles.

## Deliverables

- B rebuilt (`.sc`, exports, renders), re-sliced (`airq-mini-b.p1s.gcode.3mf`), with the joint test unchanged.
- The holder test project.
- Tests for each goal: the tongue's hold has no flexing fin across layers, and the crush ribs' interference is stated;
  both board corners are located with lead-ins; the cradle's height; the rim's profile and its overhang.
- The README's revision 2 section, covering assembly (the tongue now slides in from the back), opening, the holder test
  checks and the print table.
