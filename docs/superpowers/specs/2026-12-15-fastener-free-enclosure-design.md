# Fastener-free enclosure variant (airQ and airQ mini)

Date: 2026-12-15. Status: design, awaiting the owner's approval.

## Intent

A build variant of both enclosures that needs **no screws and no heat-set inserts**: every joint is
a printed latch, pin or spring. The owner has no screws on hand and wants to test-print and test-fit
the rest of the design now; they will reprint and tweak parts, so **the case must open again**
without damage. Fewer bought parts and simpler assembly are the goals.

Because the print is a test of the *rest* of the design, the variant must change **only the
joints**. Every other surface (air paths, seals, cradle, face, light guides, FFC route) stays
identical to the screwed design, so what the test print teaches carries over.

## Goals

- Both `airq` and `airq-mini` get a fastener-free variant: `airq-snap` and `airq-mini-snap`.
- Zero bought fasteners: no M2 screws, no inserts, no self-tapping screws.
- Every joint re-openable by hand or with a pin / small flat screwdriver, repeatedly (at least
  ~10 cycles) without breaking.
- The board and zone wall are held down with at least the force the screws' clamp gave the seals
  (the seals' push-up: the mini's top seal at most 4.3 N, the airQ's up to 14.5 N, plus the
  zone_seal).

## Non-goals

- No change to the boards (`hardware/`): the board keeps its two 2.2 mm M2 holes.
- No change to the screwed designs: their `.sc`, exports, checks and README stay as they are.
- No new loose printed parts in the assembly (no separate pins or clips): the features are on the
  existing parts. The release key is a tool, kept outside the case.

## Anti-goals

- A latch that has to be broken or cut to open the case.
- A variant whose air paths, seals or fits differ from the screwed design's away from the joints
  (the test print would then not test the real design).
- Latches or release holes visible on the front, top or sides.

## Approaches considered

- **A. Release latches + shell clamps the board (chosen by the owner).** Cantilever latches on
  the shell catch the base; pins on the standoffs locate the board; spring fingers on the shell
  press the board, and through it the zone wall, down.
- B. Printed push-pins in the existing screw holes. Least geometry change, but adds loose printed
  parts and a 2 mm printed pin through the board's hole is fragile, so the board still needs A's
  fingers. Rejected.
- Slide-on shell: ruled out by the airQ's FFC, which must be plugged in with the shell held 12 mm
  over the base, so the shell comes straight down (-z). Plain friction fit: ruled out, it does not
  survive repeated reprints and tolerance changes.

## Construction (the variant's joints)

Numbers are the current defaults (airQ / mini), from the generators.

### 1. Shell to base: three cantilever latches, where the three screws were

**Front pair (in the boss pockets).** Each shell front insert boss (Ø6 at x = ±boss_x, y = boss_y;
airQ ±43.7, mini ±30.95; y 4.8) is replaced by a **latch beam** that hangs from the shell's side
wall down through the boss pocket to the floor. The beam is rooted near the zone wall's ledge
height (the pocket is open up to `ledge_z0`, airQ 13.8, mini 16.8), so its free length is about
10 mm. At its foot a barb passes through a **window in the floor** and catches on a ledge left in
the floor, inside a recess cut from underneath so the barb stays flush with or above the floor's
underside (no part stands below the base). Release: push the barb from under the case through the
window with a pin or small flat screwdriver while lifting the shell.

- Beam: about 5 wide × 1.6–1.8 thick × 10 free length. Barb engagement about 0.8, with a 45°
  lead-in so the shell snaps home when lowered.
- **No play: the latch pulls the shell onto the floor.** The fingers (below) push the shell up
  with 16–50 N in all, so any play in the catch would lift the shell off its datum, open the 0.2
  crease gap and (mini) lift its four pads off the zone wall. The catch face is therefore a
  **draw face**, about 15° off square (inside PETG's friction angle, so it does not release when
  pulled), and the beam is still deflected about 0.2 when the shell sits on the floor: the barb
  keeps wedging the shell down and takes up the print's tolerance. A check: at the latch's
  loosest stack-up the shell still bears on the floor with the fingers' full force on it.
- **The windows stay nearly filled.** Each window is the barb's size plus clr_align, so with
  the barb home the gap round it is about 0.15. The front windows open into the boss pockets
  (electronics zone side), not the sensor zone.
- Bending strain on the way in ≤ 2 % (ε = 1.5·t·δ / L²; at t 1.8, δ 0.8, L 10: 2.2 %, so
  L ≥ 10.5 or t 1.6). PETG / ASA tolerate that repeatedly.
- The catch ledge in the floor is at least 1.0 thick.
- The beam, its barb and its swing stay inside the boss pocket (outside the sensor zone), as the
  boss did, and pass the zone wall's existing boss notch on the way down.

**Rear (rear-left).** The rear insert boss (under the top wall at x = rear_boss_x,
z = rear_boss_z; airQ −43.2 / 46.7, mini −30.45 / 37.7) is replaced by a latch beam in front of
the base's rear wall. Its barb (facing +y) rides down the rear wall's inner face as the shell is
lowered and snaps into a **window through the rear wall**. **The rear catch is a pull-release
detent** (owner, 2026-12-15): its return face is ramped (about 45°), so it holds the rear down
against the fingers' push but lets go when the shell is lifted after the front catches are
released. The detent's hold must exceed the rear finger's share of the preload with margin (a
check), and it must not need the draw face's wedge to keep the shell on the floor at the rear:
its beam stays deflected about 0.2 at rest, as the front ones. The screw hole's height leaves only
about 2.5 mm under the top wall, too short a beam, so the window moves **lower**, still at
rear-left (clear of the USB-C opening and the exhaust, which are further right) and **above the
zone wall's top (zw_z1 30.7) with margin**: the window must open into the electronics zone, never
the sensor zone or the outlet plenum below the zone wall. On the mini that leaves about 9.5 mm
(30.7 to 40.2), so its beam may run along x (rooted on the left side wall, flexing in y) rather
than hang from the top wall: the builder picks whichever meets the strain rule. Release: push the
barb forward through the window with a pin from behind if it ever sticks; normally it needs
nothing. Same beam rules (strain ≤ 2 %, 45° lead-in, window nearly filled).

**Opening (owner, 2026-12-15).** Tip the case onto its back, push the **release key** up into
the two front floor windows (it presses both barbs off their ledges at once) and lift the shell;
the rear detent lets go. On the airQ, lift no more than 12 mm before freeing the FFC from the
adapter. The key, `release_key`, is a small printed tool exported with the variant (not part of
the assembly): a bar with two prongs at the front windows' spacing (2 × boss_x: airQ 87.4, mini
61.9), each prong shaped to enter its window beside the barb and push it off the ledge, with a
stop so it cannot be pushed in further than the release needs. It prints flat, prongs along the
bed.

The shell's datums do not change: it still stands on the floor and its side walls still end
against the rear wall. The latches only hold it down.

### 2. Board: located by pins, held down by spring fingers on the shell

**Pins.** Each base standoff's spigot (Ø3.0, 1.0 tall into the zone wall's underside) continues
up as a **pin** of Ø (2.2 − 2·clr_align) = 1.9 through the zone wall's existing hole (Ø2.4), its
pad and the board's 2.2 mm hole, ending about 1.0 above the board's top. The base prints floor
down, so the pins print vertical and in one piece with the standoffs. The pilot holes are not cut
in the variant. airQ: pins at H1 and H2. Mini: a pin at H1 only (H2 has no standoff: it lies over
the SEN66); the board's H2 hole rests on the zone wall's pad, as now.

**Spring fingers.** One finger per mounting hole (airQ H1, H2; mini H1, H2) on the shell presses
the board down on the zone wall's pad, around the hole, on the hole's copper-free circle
(Ø4.4, interface.yaml). The tip is a ring: OD ≤ 4.2, ID ≥ pin + 2·clr_remove, so it clears the
pin's top. Each finger is a short cantilever from the shell (top wall, or the side wall where the
hole is close to it: airQ H2 is 3.1 from the right wall's inner face, the mini's H2 2.8) with a
post down to the board. Interference at nominal (preload) is set so the finger's spring force is:

- at least the seals' push-up shared over the fingers, at the loosest stack-up (−0.2 total);
- at most what the latches and the board can take, at the tightest (+0.2), with strain ≤ 2 %.

Target 8–25 N per finger over a ±0.2 stack-up, for example b 6, t 2.5, L 10 PETG: about
47 N/mm, so a 0.4 preload gives about 19 N. The finger's force reaches the zone wall through the
board and the pad, so the zone wall is held as the screws held it.

Room above the board: airQ 16.6 mm (board top z 32.6, top wall inner face 49.2), mini 7.6 mm (32.6
to 40.2). The mini's finger is short and must use a cantilever under the top wall.

### 3. airQ only: `hcho_lid` held by two split pins, with no hole through the floor

The HCHO pocket is sealed, so the variant makes **no opening** into it. The lid's two screw posts
(the SFA40's front-left and rear-right holes, Ø3.1) become **split snap pins**, part of the lid:
two legs with a barb each, down through the SFA40's hole into a **blind socket** in the floor
(the floor stays closed underneath: at least 0.6 of floor under the socket), the barbs catching in
an undercut in the socket. The lid is only reachable with the shell off, so these are
**detents**, not locks: a 45° return face, released by pulling the lid straight up by hand. The
SFA40 stays pressed down by the lid's posts as now. The lid prints posts up, so the legs print
vertical: legs as thick as the hole allows and strain ≤ 2 %. If the floor is too thin for a
socket with an undercut, the builder may raise a boss for it inside the pocket, under the SFA40's
hole's footprint only.

### 4. Zone wall

The zone wall is unchanged except: the mini's H2 blind pilot is not cut (no screw). Its holes
(Ø2.4) already pass the Ø1.9 pins.

### 5. Feet

Felt feet are optional. If used, the front pair must not cover the front latches' or the lid pins'
release windows: the variant moves them (positions are parameters).

## How it is built (repository)

- A flag on the existing generators, not a copy: `airq.build(fastener_free=True)` and
  `airq_mini.build(fastener_free=True)`, threaded into `enclosure_common` (`shell`,
  `base_screws`, `standoffs`, `standoff_pilots`, `zone_wall`) and `airq.hcho_lid` / `sfa_mount`.
  The default (False) must produce byte-identical scripts to today.
- New design keys in `encbuild.DESIGNS`: `airq-snap` and `airq-mini-snap` (thin modules that call
  the generators with the flag), writing `enclosure/airq-snap.sc`, `enclosure/airq-mini-snap.sc`
  and `export/airq-snap-<part>.*`, `export/airq-mini-snap-<part>.*`. Unchanged parts are exported
  too, so one export folder holds a complete print set.
- Checks: the existing check designs (`airq_check`, `airq_mini_check`) run against the variant:
  no interference with the references at rest (R9), the air probes free, the gaskets touching. The
  shell-lowering sweep expects the latch barbs to meet the base on the way down (they deflect):
  those contacts are allowed, nothing else.
- Analytic checks (tests): each beam's strain ≤ 2 %, each finger's force inside its window over
  ±0.2, the catch ledges ≥ 1.0 thick, nothing below z = 0, the default build unchanged.
- README: a short "Fastener-free variant" section with its own print table differences, the
  assembly order changes, and how to open the case.

## Decided by the owner

- Approach A, on both enclosures, as a separate variant; the case must open again.
- Opening: the front pair lock and release together with a printed two-prong key from below; the
  rear catch is a pull-release detent.

## My calls (correct any)

- Three shell latches near where the three screws were (front pair through the floor, one rear
  through the rear wall, moved lower than the screw).
- Front catches with a ~15° draw face that keeps the shell pulled onto the floor (no play), not
  pull-off ramps: the case cannot pop open when carried by its shell.
- Release windows nearly filled by their barbs, opening only into the electronics zone.
- `hcho_lid`: detent pins into blind floor sockets, no hole into the sealed HCHO pocket.
- The airQ's `hcho_lid` is in scope (split pins), since otherwise the airQ still needs screws.
- Board pins grow out of the standoffs (print vertical with the base), not out of the zone wall
  (which prints on its end, so its pins would print sideways).

## Left to the builder

- Exact beam, barb and finger sizes inside the rules above, and where each finger is rooted.
- How the check scripts exclude the latches' expected contacts during the sweep.
- Whether a latch beam needs a support in its print orientation (report it in the print table).
