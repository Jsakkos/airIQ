# airQ v3 shopping list

Everything to buy, print and order to build the **prototype round: one airQ and one airQ mini**. A
column gives the full 5 + 5 run where it differs. This list compiles the sources below; when it
disagrees with one, the source wins. Fix this file to match it.

Sources:

- `hardware/README.md`, "Ordering": the PCB order and "Bought separately".
- `enclosure/README.md`, "Print and assembly guide (airQ)" and "(airQ mini)", sections 2 and 3: printed and bought parts.
- `enclosure/README.md`, "Printing the coupons".
- `docs/superpowers/plans/2026-11-25-airq-v3-overview.md`, "Owner actions".
- `docs/superpowers/specs/2026-11-25-airq-v3-design.md` §8: the cost figures.

Prices are the spec's estimates or `hardware/bom/parts.csv` (LCSC, checked 2026-11-25). Where no
source gives a price, the cell says "—". Recheck every price on the day you order.

## Order of purchase

| When | What | Why then |
|---|---|---|
| **Now** | A. Long-lead parts (SEN66 or SEN69C, e-ink, cables, adapter) | The SEN66 can take up to 17 weeks |
| **Now** | B. JLCPCB boards (after its checklist) | 1–3 weeks fab + assembly + shipping |
| **Now** | C. Filament and D. hardware, foams, tapes | Needed for the coupons and the first print |
| **After the coupons pass** | E. The 73 mm FFC (airQ only) | Its length depends on the coupon results |
| **After the prototypes are validated** | Production boards and the rest of the SEN66s | See "Full run" below |

## A. Long-lead and module parts

| Part | Prototype (1 airQ + 1 mini) | Full run (5 + 5) | Used in | Unit price (est.) | Notes |
|---|---|---|---|---|---|
| **Sensirion SEN66** | 2 | 11 (10 + 1 spare) | both | $47–61 | Order first. Spec: 55.2 × 25.6 × 21.3 mm ± 0.5 |
| **SEN6x cable**, JST GH 6-pin | 2 | 11 | both | — | Only if not included with the module. The mini's route is about 85 mm, so choose the length to fit with no slack |
| **GoodDisplay GDEY029T94** 2.9″ e-ink panel | 1–2 | 5 (+1 spare) | airQ | ≈ $8.3 | The overview also suggests 1–2 Waveshare 2.9″ V2 bare panels for evaluation (optional) |
| **24-pin 0.5 mm FPC adapter**, both ZIFs on the panel side, pins 1:1 | 1 (+1 spare) | 5 | airQ | — | The enclosure models it as 12 × 20 mm, a placeholder: check the one you buy against the holder |
| **Sensirion SEN69C** (optional, instead of a SEN66) | 0–1 | 0–10 (optional) | both | — | Formaldehyde option (owner decision 2026-11-29): same body, connector and I²C address as the SEN66, so it replaces one SEN66 one-for-one in either model. Its CO₂ is the weaker thermal-conductivity type, ±(100 ppm + 10 %). Each one bought cuts the SEN66 count by one. Firmware: the `hcho.yaml` package (`firmware/README.md`). Price it when ordering |
| **Qwiic cable**, JST SH 4-pin | 2 (1 airQ, 1 mini) | 10 | both | — | Tongue → J4. Mini: as modelled. airQ: route not confirmed without the SFA40 (see below). Modelled ⌀ 2.4. TODO(hardware revision): goes away when the SHT45 and VEML7700 move onto the main board |
| **USB-C cable + 5 V / ≥ 1 A supply** | 2 | 10 | both | — | A thin or long cable that sags at 1 A browns the board out |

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

| Filament | Prototype amount | Used for |
|---|---|---|
| **Warm-white matte** shell material: ASA if the printer is enclosed, PETG otherwise | 1 spool | Both shells and bases, the mini's `tongue_mount`, and the coupons. Use the **same** filament and slicer settings for the coupons and the enclosures, or the coupon results don't carry over |
| **Orange** (an AMS colour region of the shell job) | a few grams | `orange_dot`, both models |
| **Opaque black or dark grey** (same kind as the shell material) | small spool or partial | Both `zone_wall`s and the airQ `hcho_lid` (TODO(enclosure revision): the lid goes with the SFA40 pocket). They are light barriers, so they must be opaque |
| **Clear or natural PETG** | small spool or partial | The airQ `light_guide`, the mini's `light_guide_co2` and `light_guide_pm`, and the coupon's three bars. Print them bare: no paint or coating |
| **TPU 95A, black** | small spool or partial | Gaskets and grommets (both models). Dry it before printing |

Coupons: about 25 g of the shell material plus the clear bars. The printer needs **textured PEI** for
the shell faces and the grille coupon, and a **smooth plate** for the light guides.

## D. Hardware, foams and tapes

### Fasteners and feet

| Part | airQ | mini | **Prototype total** | Notes |
|---|---|---|---|---|
| M2 heat-set insert, 4.0 deep | 3 | 3 | **6, plus 3 for the coupon and spares** | Boss hole 3.1, 3.2 or 3.3 mm: the insert coupon decides. Note the brand and length |
| M2 × 5 machine screw, pan head, head ⌀ ≤ 4.4 | 3 | 3 | **6** | Shell to base. Use M2 × 4 if the rear one bottoms out. To confirm at the first print |
| M2 × 6 self-tapping screw, pan head | 4 | 1 | **5** | airQ: 2 clamp the board and the zone wall, 2 hold the HCHO pocket's lid (TODO(enclosure revision): the SFA40 pocket goes away). Mini: H1 |
| **M2 × 3** self-tapping screw, pan head | — | 1 | **1** | Mini H2 only. **Nothing longer**: an M2 × 4 reaches the SEN66's housing |
| Felt feet, ⌀ 7.5, ≥ 2.0 thick | 4 | 4 | **8** | The front two cover the screw heads. ⌀ 7.5 on both models (the airQ's were ⌀ 10 until the final review, I2; the mini guide's "the airQ's are ⌀ 10" note is stale) |

Buying small assortment packs (inserts and M2 screws in 3–8 mm) is cheaper than exact counts and
covers the screw-length items still "to confirm".

### Foams (cut to size unless noted)

| Body | Size (mm) | airQ | mini | Spec |
|---|---|---|---|---|
| `sen66_foam` | 55.2 × 21.3 × 1 | 1 | 1 | PU foam, adhesive-backed. Under the SEN66 |
| `sen66_pad` | 10 × 10 × 3.2 | 1 | 1 | PU foam, adhesive, medium microcellular: **≥ 4.7 N at 26 % and ≤ 15 N at 60 % compression** (47–150 kPa) |
| `zone_seal` | airQ 77.8 × 1.6 × 1.2; mini 52.3 × 1.6 × 1.2 | 1 | 1 | Closed-cell, black, adhesive, 30–100 kPa at 25 % |
| `sen66_top_seal` | 3.4 × 21.3 × 0.6 | 1 | 1 | Closed-cell, black, adhesive. airQ 30–100 kPa; **mini ≤ 30 kPa**. One 30 kPa stock meets both. Don't use a firmer stock in the mini |
| `crease_seal` | 95 × 1.7 × 0.3 | 1 | — | Black closed-cell foam tape, 0.3 thick |
| `led_mask` | 9.5 × 2.9 × 4.1 | 1 | — | Black closed-cell foam |
| `gap_stop` | 1.3 × 5.0 × 5.6 | 1 | — | Black closed-cell foam |
| `guide_stop` | outline 50.2 × 5.07, 4 windows 3.5 × 1.9 | — | 1 | Black closed-cell, adhesive, **die-cut**, **1.2 thick including adhesive, +0.1/−0**. Window positions are in the mini guide, section 3 |

**One buy covers the foams:**

- 1 mm PU foam sheet, adhesive.
- 3.2 mm medium microcellular PU foam, adhesive, checked against the force spec above.
- Black closed-cell foam, about 30 kPa, adhesive, in 0.6, 1.2 and about 4–6 mm thicknesses.
- 0.3 mm black foam tape.

Cut `guide_stop` from the 1.2 mm stock, or have it die-cut.

### Tapes and adhesives (airQ only)

| Part | Qty | Use |
|---|---|---|
| Double-sided tape, 0.1 mm | 1 roll | The panel into its bezel pocket |
| Adhesive pad, 0.2 mm | 3 per airQ | Light guide to panel (its only contact), `led_mask`, `gap_stop` |

### Tools

| Tool | For |
|---|---|
| Soldering iron with a heat-set insert tip | The inserts |
| Multimeter (continuity) | All 24 FFC conductors after folding, and FPC pin 1 → J7 pin 1 before power |
| A simple fold jig (a printed or metal edge) | The FFC's three 45° folds, made once |
| 0.05 mm feeler gauge | The mini's zone-wall pad check |
| Smoke source (incense) | The outlet-ring seal check with the SEN66 running |

## E. After the coupons pass

| Part | Prototype | Full run | Notes |
|---|---|---|---|
| **FFC, 24-pin 0.5 mm, Type A** (contacts on the same side at both ends), 12.5 wide, 0.3 thick, foldable, **73 mm ± 1 mm custom length** | 1–2 | 5 (+spares) | airQ only. **Order only after the coupon results are in `enclosure/src/clearances.py` and `test_ffc_route_length_and_service_lift` passes.** If it fails, it prints the length window to order instead ("Coupon results", step 4). No stock length fits |

## Full run (after the prototypes)

The prototypes must pass the validation (`docs/validation/results-template.md`). Before ordering
airQ main boards, the airQ prototype must show:

- the e-ink panel refreshing cleanly through the adapter + FFC;
- pin 1 arriving at J7 pin 1.

Then order:

- **JLCPCB:** fabricate 10 and assemble 8 of each board. The 2 prototypes plus these 8 make 10 units.
- **The remaining SEN66s and cables:** 9 more for 11 in all.
- **Panels, adapters, FFCs and Qwiic cables** for 4 more airQs.
- **Hardware and foams** for 8 more units.

Spec targets per unit (production order): **airQ ≈ $91, mini ≈ $82**. A SEN69C instead of the SEN66
adds the price difference between the two modules. Recompute from the real invoices before the production order (spec §7).
