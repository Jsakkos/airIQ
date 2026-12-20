# airQ v3 shopping list

Everything to buy, print and order for the **prototype round: one airQ (with the e-ink screen) and one airQ mini**.
A column gives the full 5 + 5 run where it differs. Every enclosure is **fastener-free**: no screws, no heat-set
inserts. The mini has two cases, **mini A** (the soft block) and **mini B** (the upright slab). Both take the same
boards, SEN66 and tongue, so one set of mini electronics fits either case. Print both cases and compare them.

This list compiles the sources below. When it disagrees with one of them, the source wins: fix this file to match.

Sources:

- `hardware/README.md`, "Ordering": the PCB order and "Bought separately".
- `enclosure/README.md`, "Shape study (airq-mini-a, airq-mini-b)" and its revision sections: the minis' printed and bought parts.
- `enclosure/README.md`, "Print and assembly guide (airQ)", "Fastener-free variant" and "Printing the coupons": the airQ.
- `docs/superpowers/specs/2026-12-20-enclosure-lessons.md`: the variants kept and why.
- `docs/superpowers/specs/2026-11-25-airq-v3-design.md` §8: the cost figures.

Prices are the spec's estimates or `hardware/bom/parts.csv` (LCSC, checked 2026-11-25). Where no
source gives a price, the cell says "—". Recheck every price on the day you order.

**Variants kept (2026-12-20).** The airQ with the screen (`airq-snap`), mini A and mini B. The screwed builds
(`airq`, `airq-mini`) and the old mini's fastener-free build (`airq-mini-snap`) are dropped. **The airQ is being
reworked:** it is moving to the mini's construction (no supports, springs that flex within the layers, no foams where
a printed part does the job). Its rows below describe `airq-snap` as it is today and will change. Rows marked
*airQ (pending rework)* are the ones that may change.

## Order of purchase

| When | What | Why then |
|---|---|---|
| **Now** | A. Long-lead parts (SEN66 or SEN69C, e-ink, cables, adapter) | The SEN66 can take up to 17 weeks |
| **Now** | B. JLCPCB boards (after its checklist) | 1–3 weeks fab + assembly + shipping |
| **Now** | C. Filament | Needed for the test prints and the enclosures |
| **When the airQ rework lands** | D. The airQ's foams and tapes, E. its FFC | Both depend on the airQ's final construction (the FFC also on its coupons) |
| **After the prototypes are validated** | Production boards and the rest of the SEN66s | See "Full run" below |

## A. Long-lead and module parts

| Part | Prototype (1 airQ + 1 mini) | Full run (5 + 5) | Used in | Unit price (est.) | Notes |
|---|---|---|---|---|---|
| **Sensirion SEN66** | 2 | 11 (10 + 1 spare) | all | $47–61 | Order first. Spec: 55.2 × 25.6 × 21.3 mm ± 0.5 |
| **SEN6x cable**, JST GH 6-pin | 2 | 11 | all | — | Only if not included with the module. **Minis: 100 mm** (A's route is 72 mm, B's 63 mm; the spare goes in the case's slack bay) |
| **GoodDisplay GDEY029T94** 2.9″ e-ink panel | 1–2 | 5 (+1 spare) | airQ | ≈ $8.3 | The overview also suggests 1–2 Waveshare 2.9″ V2 bare panels for evaluation (optional) |
| **24-pin 0.5 mm FPC adapter**, both ZIFs on the panel side, pins 1:1 | 1 (+1 spare) | 5 | airQ | — | The enclosure models it as 12 × 20 mm, a placeholder: check the one you buy against the holder |
| **Sensirion SEN69C** (optional, instead of a SEN66) | 0–1 | 0–10 (optional) | all | — | Formaldehyde option (owner decision 2026-11-29): same body, connector and I²C address as the SEN66, so it replaces one SEN66 one-for-one in any case. Its CO₂ is the weaker thermal-conductivity type, ±(100 ppm + 10 %). Each one bought cuts the SEN66 count by one. Firmware: the `hcho.yaml` package (`firmware/README.md`). Price it when ordering |
| **Qwiic cable**, JST SH 4-pin | 2 (1 airQ, 1 mini), plus 1 if you build both mini cases at once | 10 | all | — | Tongue → J4. **Mini A: 50 mm. Mini B: 100 mm** (route 53 mm, the spare in the slack bay). airQ (pending rework): route not confirmed without the SFA40. Modelled ⌀ 2.4. TODO(hardware revision): goes away when the SHT45 and VEML7700 move onto the main board |
| **USB-C cable + 5 V / ≥ 1 A supply** | 2 | 10 | all | — | A thin or long cable that sags at 1 A browns the board out. **Mini B takes a side-angle plug** (next row); a straight cable works meanwhile but sticks out of the back |
| **Side-angle USB-C cable** ("left angle" or "right angle", not "up" or "down" angle) | 1 (mini B) | 5 if B is the mini | mini B | — | What fits B's plug well (`shape_layout_b1.PLUG`): **plug body ≤ 7.5 mm thick, ≤ 12 mm long from J1's mouth, ≤ 7 mm above J1's centre line and ≤ 24 mm below it; cable ≤ ⌀ 4.5 mm.** The cable must leave the body's underside **about 9.5–10 mm from the mouth** (B's channel is fixed 7.3–12.2 mm from it): in practice a body close to 12 mm long, with the cable leaving at its far end |

The SFA40 breakout is dropped (2026-11-29). The airQ's tongue cable used to chain through its second
socket because J3 cannot take a plug in the airQ. TODO(hardware/enclosure revision): the SHT45 and
VEML7700 move onto the main board, which removes the tongue and its cable. Until that revision
lands, confirm the airQ's tongue cabling before ordering.

## B. PCBs from JLCPCB (PCB + Economic assembly)

Follow the "Before each order" checklist in `hardware/README.md`.

| Board | Upload files | Prototype | Production | Parts on the BOM (LCSC est.) |
|---|---|---|---|---|
| **Panel: main board + sense tongue**, 60 × 45 mm, one order (2026-11-29) | `hardware/fab/panel/`: `airq-panel-gerbers.zip`, `bom.csv`, `cpl.csv` | fab **5**, assemble **5** (the owner's 2026-11-29 quote) | fab 10, assemble 8 | 30 lines (16 Extended) |

The main board and the tongue are no longer ordered separately: `tools/hw/panel.py` joins them with
snap tabs (`hardware/README.md`, "Ordering"). Live JLC quote of the **main board alone**, 5 assembled,
Economic, 2026-11-29: **$131.42** plus shipping (MS5611 U4 included: JLC flags it "difficult" and may
add a review fee). The panel adds the tongue's parts and two Extended fees (≈ $3.09 each: $43.26 for the main board's 14); re-quote it
before ordering.

**Options for both boards:**

- PCB: 2 layers, 1.6 mm, lead-free HASL, FR-4, 1 oz copper.
- Assembly: Economic PCBA, top side only.

**Order-day checks** (summary; the README has the detail):

1. Recheck stock and Economic status for every BOM part and update `hardware/bom/parts.csv`. Then run
   `uv run python tools/hw/check_bom.py hardware/fab/<board>/bom.csv hardware/bom/parts.csv --fresh-days 7`.
   **VEML7700-TR (C504893)** on the tongue had only 308 in stock on 2026-11-25.
2. After uploading, check every layer in JLC's Gerber viewer. **No Gerber viewer has been run on
   these files yet.**
3. Check every part's rotation in JLC's placement preview: pin 1 and polarity, and the parts that
   face out of a board edge (LEDs D1–D4, J1–J5, J7, SW1, the tongue's U2 and J1).
4. Confirm in JLC's review that the USB-C shell legs get soldered.

## C. Filament

Four spools, all for the Bambu P1S with the AMS and the textured PEI plate. There is no white and no orange.

| Filament | Prototype amount | Used for |
|---|---|---|
| **Avocado PETG Matte** (Bambu) | 1 spool | Every case body: mini B's hood and L-base (52 g), mini A's shell and base (38 g), the airQ's shell and base, and the test prints (B's holder test 8 g, joint test 5 g) |
| **Clear PETG** (Bambu PETG Translucent) | small spool or partial | The minis' light windows (5 g a case) and the airQ's `light_guide`. Print them bare: no paint or coating |
| **Matte black PETG** (Bambu PETG Matte) | small spool or partial | Mini B's "CO₂" and "PM2.5" label inlays (under 1 g). airQ (pending rework): its `zone_wall` and `hcho_lid`, which are light barriers and must be opaque |
| **TPU 95A, black** | small spool or partial | airQ (pending rework): its gaskets and grommets. Dry it before printing. The minis use none |

The sliced projects in `enclosure/print/` already map these: avocado to filament 1, clear to filament 2, black to
filament 3. The airQ's `orange_dot` has no spool here; the rework decides what replaces it.

## D. Foams, tapes and feet

**The minis need none of these.** Both mini cases hold the SEN66 in a printed cradle and the boards in printed
slots, with no foam, tape or adhesive anywhere.

### Foams (airQ only, pending rework; cut to size unless noted)

| Body | Size (mm) | airQ | Spec |
|---|---|---|---|
| `sen66_foam` | 55.2 × 21.3 × 1 | 1 | PU foam, adhesive-backed. Under the SEN66 |
| `sen66_pad` | 10 × 10 × 3.2 | 1 | PU foam, adhesive, medium microcellular: **≥ 4.7 N at 26 % and ≤ 15 N at 60 % compression** (47–150 kPa) |
| `zone_seal` | 77.8 × 1.6 × 1.2 | 1 | Closed-cell, black, adhesive, 30–100 kPa at 25 % |
| `sen66_top_seal` | 3.4 × 21.3 × 0.6 | 1 | Closed-cell, black, adhesive, 30–100 kPa |
| `crease_seal` | 95 × 1.7 × 0.3 | 1 | Black closed-cell foam tape, 0.3 thick |
| `led_mask` | 9.5 × 2.9 × 4.1 | 1 | Black closed-cell foam |
| `gap_stop` | 1.3 × 5.0 × 5.6 | 1 | Black closed-cell foam |

**One buy covers the foams:**

- 1 mm PU foam sheet, adhesive.
- 3.2 mm medium microcellular PU foam, adhesive, checked against the force spec above.
- Black closed-cell foam, about 30 kPa, adhesive, in 0.6, 1.2 and about 4–6 mm thicknesses.
- 0.3 mm black foam tape.

### Tapes and adhesives (airQ only, pending rework)

| Part | Qty | Use |
|---|---|---|
| Double-sided tape, 0.1 mm | 1 roll | The panel into its bezel pocket |
| Adhesive pad, 0.2 mm | 3 per airQ | Light guide to panel (its only contact), `led_mask`, `gap_stop` |

### Feet (optional, all)

| Part | Qty | Notes |
|---|---|---|
| Felt feet, ⌀ 7.5, ≥ 2.0 thick | 4 per unit | Optional. **Keep them off the release openings in the floor:** the airQ's two front release windows (move the front feet inboard of them) and mini B's two release slots under the side walls |

### Tools

| Tool | For |
|---|---|
| Two 2–3 mm flat screwdrivers | Opening mini B: both snaps are freed at once, through the slots in the floor |
| The printed `release_key` | Opening the airQ: it frees both front latches (it prints with the airQ's parts) |
| Multimeter (continuity) | airQ: all 24 FFC conductors after folding, and FPC pin 1 → J7 pin 1 before power |
| A simple fold jig (a printed or metal edge) | airQ: the FFC's three 45° folds, made once |
| Smoke source (incense) | airQ: the outlet-ring seal check with the SEN66 running |
| Flush cutters, small file, tweezers | Depanelling, filing the tab scallops, assembly |

There is no soldering, no heat-set insert and no screw anywhere in the build.

## E. After the coupons pass (airQ only, pending rework)

| Part | Prototype | Full run | Notes |
|---|---|---|---|
| **FFC, 24-pin 0.5 mm, Type A** (contacts on the same side at both ends), 12.5 wide, 0.3 thick, foldable, **73 mm ± 1 mm custom length** | 1–2 | 5 (+spares) | airQ only. **Order only after the coupon results are in `enclosure/src/clearances.py` and `test_ffc_route_length_and_service_lift` passes.** If it fails, it prints the length window to order instead ("Coupon results", step 4). No stock length fits. The airQ's rework may move J7's route and change this length |

## Full run (after the prototypes)

The prototypes must pass the validation (`docs/validation/results-template.md`). Before ordering
airQ main boards, the airQ prototype must show:

- the e-ink panel refreshing cleanly through the adapter + FFC;
- pin 1 arriving at J7 pin 1.

Then order:

- **JLCPCB:** fabricate 10 and assemble 8 of each board. The 2 prototypes plus these 8 make 10 units.
- **The remaining SEN66s and cables:** 9 more for 11 in all. Minis: the cable lengths of the chosen case.
- **Panels, adapters, FFCs and Qwiic cables** for 4 more airQs.
- **Side-angle USB-C cables** for the minis, if B is the chosen case.
- **The airQ's foams and tapes** for 4 more airQs.

Spec targets per unit (production order): **airQ ≈ $91, mini ≈ $82**. The fastener-free cases drop the inserts and
screws, and the minis drop every foam, so both should come in under these. A SEN69C instead of the SEN66
adds the price difference between the two modules. Recompute from the real invoices before the production order (spec §7).
