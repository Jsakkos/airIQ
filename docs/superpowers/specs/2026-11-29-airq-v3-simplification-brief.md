# airQ v3 simplification brief (2026-11-29)

Owner direction, 2026-11-29: **minimise size, cost and complexity.** This brief records the decisions,
the live JLCPCB prices that motivate them, and the work they set off. It amends the design spec
(`2026-11-25-airq-v3-design.md`) and the overview's deviation list; where they disagree, this brief wins.

## 1. Decisions (owner)

| # | Decision | Replaces |
|---|---|---|
| D1 | **Keep the SHT45.** It stays the published room temperature and humidity. | — |
| D2 | **Move the SHT45 onto the main board**; drop the separate sense-tongue PCB and its Qwiic cable. The SHT45 must still sit in room air drawn in from outside the case (§3). | Overview: "SHT45 and VEML7700 move to a tiny sense tongue board" |
| D3 | **Optional formaldehyde = SEN69C** in place of the SEN66 (same body, connector, address, ESPHome `sen6x`). **The SFA40 is dropped**, with its sealed pocket, grille, screws and Qwiic chaining. | Spec §6.2 SFA40 row; enclosure "HCHO pocket" |
| D5 | **The tongue's T/RH sensor is the TI HDC3022DEJR** (C17434731), not the SHT45-AD1B. JLC rates the SHT45 "Assembly Difficulty: High" (review, possible fee); the HDC3022 is not flagged, is Economic, and specifies ±0.1 °C (±0.2 max, 0–50 °C) and ±0.5 %RH typical (±2.0 max, 10–50 %RH) with a permanent IP67 filter. ESPHome `hdc302x`, I²C 0x44 as before. The MS5611 stays (every genuine alternative at JLC is Standard-only). | SHT45 |
| D4 | Accepted cost of D3: the SEN69C's CO₂ is the thermal-conductivity type, ±(100 ppm + 10 %), "CO2 not compliant" per Sensirion. HCHO units have weaker CO₂ than SEN66 units. | — |

## 2. Live prices (JLCPCB, 2026-11-29, signed-in quote, not ordered)

**Main board, 5 fabricated + 5 assembled, Economic PCBA, 2 layers, 1.6 mm, lead-free HASL:**

| Line | Price |
|---|---|
| PCB (5 pcs) incl. HASL $1.10, deburring $0.10 | $5.10 |
| Setup fee | $8.24 |
| Stencil | $1.55 |
| Components, 28 lines (ESP32-C6-WROOM $21.69 and MS5611 $30.76 of it) | $69.94 |
| Extended components fee (14 Extended lines, ≈ $3.09 each) | $43.26 |
| SMT assembly | $2.42 |
| Nitrogen reflow | $0.91 |
| **Total** (shipping extra: UPS ≈ $25.51) | **$131.42** (≈ $26.28 per board) |

Two errors in the owner's earlier $124.18 quote, both fixed in the saved quote:
- **PCBA type was Standard.** Standard charged $25.75 setup and $8.27 stencil, and padded the board to
  70 × 70 mm with edge rails. Economic: $8.24 and $1.55.
- **U4 (MS5611) was not placed.** JLC flags it "processing of this component is difficult" and left it
  unticked (qty 0). It is in stock (4,232) and Economic-eligible; ticking it adds $30.76. JLC says such
  parts are reviewed after ordering and an advanced-option fee *may* be charged: **watch for that email.**

**Sense tongue: not quoted live.** The built-in browser cannot upload the Gerber zip. Estimated from the
same fee schedule: setup 8.24 + stencil 1.55 + PCB ≈ 5.20 + 3 Extended fees ≈ 9.27 + parts ≈ 36 (5 ×
SHT45, VEML7700, SM04B, caps) + SMT and nitrogen ≈ 1.4 ≈ **$60 per prototype order**.

**SEN69C-SIN-T (C55491212):** $62.63 each (10+: $60.73), 32 in stock at JLC. JLC parts are for its own
assembly only, so buy modules at a distributor and compare with the SEN66 ($47–61) on the day.

**What D2 and D3 save.**
- **Per prototype order:** the tongue's setup, stencil, PCB and connector lines, about **$20**. The
  SHT45 and VEML7700 are still bought, now on the main board.
- **Per unit:** a Qwiic cable. Also one or two SM04B sockets with their Extended fee, if J3 and J4 go
  (§4).
- **Per HCHO unit:** about **$35–45**. The ≈ $50 SFA40 breakout goes, and the SEN69C costs about $5–15
  more than a SEN66.
- **Biggest saving:** the enclosure, which loses the HCHO pocket and the tongue mount.

## 3. Putting the SHT45 on the main board

**The rules still hold** (spec §6.2):
- the SHT45 sits in incoming air;
- it is ≥ 20 mm from U3 (ESP32 module) and U2 (buck);
- it has milled slots and cleared copper around it.

**Where it can go on the board.**
- Today's front-left corner holds J_QWIIC_TONGUE and J_SEN66. It is about 36 mm from U2
  (`hardware/src/main/layout.yaml`: U2 at x 24.6, y 3.4) and farther from U3. So the 20 mm rule is
  easy to meet there.

**Where the air is.**
- In both enclosures the board lies horizontal *above* the zone wall: z ≈ 31 in the airQ.
- The intake slots are on the lower lip, z 10–14, feeding the sensor-zone plenum below the zone wall.
- So no flat board can reach the existing intake air.

**Options:**

| Option | How | For | Against |
|---|---|---|---|
| **A (recommended)** | **Peninsula plus sensor pocket.** The SHT45 sits on a peninsula at the board's front-left corner: a 1.0 mm milled slot, a ≈ 2.4 mm neck, the same isolation rules as the tongue. A small printed pocket encloses the peninsula and seals it from the electronics zone, with a foam or TPU lip where the board edge passes through. The pocket has its own vent to room air in the side wall, or the face next to the lip, and a duct down through the zone wall into the intake plenum. The SEN66's fan then pulls room air across the SHT45 before the SEN66 sees it. | One PCB; forced flow, so a fast response; still upstream of the SEN66 | Heat conducts along the FR-4 from the board (ESP32, buck, e-ink boost). The neck limits it but cannot remove it. Needs the duct and the seal |
| B | Peninsula in a passive pocket, side vents only, no duct | Simplest enclosure | Slow, convection-only response; more prone to the board's heat |
| C | Re-stack so the board's front edge stands in the intake (board vertical behind the lip, or under the SEN66) | Best airflow | Redoes both enclosure layouts and the panel/LED/FPC geometry; largest change |

**Geometry check on option A in the airQ (2026-11-29, before any PCB work).** The board's bottom is at
z ≈ 31 (`board_z0` = zone wall top + gap), above the zone wall over the SEN66 (top 28.6). At that
height the peninsula's pocket has no room-air vent ready to hand:
- **Front:** the panel and the slope.
- **Right edge:** 0.5 mm from the side wall, but the front-right corner is only **10.5 mm** from U3's
  body (`interface.yaml` `module_body` y −5.99 … 19.51), short of the 20 mm rule.
- **Rear wall above the zone wall:** the electronics zone's warm exhaust.
- **Left:** a ≈ 31 mm span to the side wall, holding the panel tail, its adapter and the FFC drawer.

The freed SFA40 space is in real intake air, but it lies about 16 mm *below* the board. So A needs a
pocket at the front-left corner, ducted past the FFC drawer to a side-wall or top vent. That is
possible but unproven, and needs a layout study in both enclosures before the board outline is drawn.

**Alternative A′: a breakaway tongue.** This is spec §9's "snap-off section of the main board".
- The tongue is drawn as a mouse-bite section of the main board.
- It is fabricated and assembled in the same JLC order: one setup fee, one stencil, one PCB.
- It is snapped off and cabled to J_QWIIC_AUX's sibling socket as today.
- It keeps the tongue's proven placement and thermal isolation, with no enclosure change for the SHT45.
- It loses only the per-unit Qwiic cable and the tongue mount, compared with A.

**Layout study for option A (2026-11-29): `enclosure/src/sht_site_study.py`, pinned by
`tests/enclosure/test_sht_site_study.py`.**

**Method.** Each main-board corner gets a 7.5 × 6.5 mm island: the tongue's slotted island, kept
clear of J2. It is checked in both enclosures as built, using the designs' parameters, their check
keep-outs, U3 from `interface.yaml` and U2 from `layout.yaml`.

| Corner | U3 / U2 (≥ 20) | airQ: room-air vent at board height | mini: room-air vent | Under the zone wall beside it |
|---|---|---|---|---|
| **front-left** | **33.7 / 23.7 ✓** | **none.** Front: the panel and the FFC/adapter. Left (30.9): the cables' route. Right and rear: across the board. Up: a 16.6 chimney meets the face stack at the top wall | **left wall 5.7 ✓**; face left of the CO₂ band, x −33.0 … −22.4 ✓; up 7.6 ✓ | airQ: the SEN66. **mini: the intake passage ✓** (the tongue's place today) |
| front-right | 4.0 / 31.6 ✗ | right wall 0.5 | right wall 0.2 | — |
| rear-left | 33.5 / 14.9 ✗ | rear wall 6.6 | rear wall 6.2 | the outlet plenum (exhaust) |
| rear-right | 0.0 / 25.8 ✗ | right wall 0.5 | right wall 0.2 | the outlet plenum |

**Conclusions.**
- **Only the front-left corner can take the SHT45** (the heat rule rules out the other three). It
  replaces J_QWIIC_TONGUE.
- **The mini can take option A as designed.**
  - A pocket over the corner and the 5.7 mm strip to the left wall.
  - A vent in the left wall or in the face left of the CO₂ band.
  - A hole in the zone wall down into the intake passage, so the SEN66's suction draws room air
    across the island.
  - That branch runs in parallel with the lip slots, so it gets a share of the flow, not all of it.
    The share depends on the vent's area against the slots' 157 mm². To prove on the prototype.
  - The GH cable rises through that passage at y ≈ 27.6, so the hole sits in front of it.
- **The airQ cannot, as laid out.**
  - Its board sits 30.9 mm from the left wall, and the cables' route, the panel tail, its adapter
    and the FFC fill that gap.
  - The SEN66 sits under the corner.
  - A vent would need a ≈ 31 mm duct over the cables and behind the adapter (not checked against
    the adapter's and FFC's bodies), or a re-layout of the airQ that moves the board ≈ 25–30 mm left.
    Moving the board also moves the LEDs off the window's light line and SW1 off the dot.
- **Because both models share one board, option A forces one of these:**
  - (i) re-lay out the airQ;
  - (ii) a long duct in the airQ;
  - (iii) snap the island off in the airQ and wire it back. That means hand-soldering four wires,
    which the owner has found unreliable;
  - (iv) **A′: the breakaway tongue in both models.** One PCB order; the tongue's placement,
    forced intake flow and thermal isolation unchanged; no enclosure change for the SHT45.
- **Recommendation: A′.**
  - The SFA40 chamber still goes (D3).
  - The VEML7700 stays on the tongue, looking out of the lip window. That supersedes the Q4 answer,
    which assumed A.
  - The mini stays 69.5 wide (its Blocker 2, the J2/J4 plugs on the left edge, remains with J4 kept).

**Hedge for A.**
- Join the peninsula to the board with mouse-bite tabs.
- Put an unpopulated 4-pad footprint (or a DNP SM04B) on each side of the break.
- If the prototype shows a heat offset that firmware can't calibrate out, snap the peninsula off and
  wire it back as a tongue, with no new PCB order.

**VEML7700.** It leaves the tongue too.
- Its window faces out of a board edge (footprint −y), so on the main board's front edge it looks out
  through the face.
- In the airQ that edge sits behind the panel and among the LEDs and light guide.
- The old "opaque wall ≥ 1.2 mm between window and light guide" rule still applies. The LED-to-sensor
  light path needs checking.
- Alternative: put it on the peninsula, looking out of the pocket's vent face.

**Validation (prototype).** Compare the SHT45 with a reference thermometer and hygrometer in the four
states below, and record the offset and its spread:
- Wi-Fi idle;
- Wi-Fi busy;
- LEDs at full brightness;
- during e-ink refreshes.

Accept if the offset is stable enough for the firmware's fixed temperature offset.

## 4. Knock-on effects

- **Board.**
  - J_QWIIC_TONGUE goes. J_QWIIC_AUX stays only if an expansion port is wanted (owner, open question
    Q1); without it, both SM04B lines and their Extended fee go.
  - The SHT45 and VEML7700 and their decoupling join the main BOM. The tongue project, fab files and
    STEP are retired.
- **The mini's size.** The mini grew from 66 to 69.5 mm wide (decision 2026-11-27) because of
  "Blocker 1: the tongue has no place in the intake air" and "Blocker 2: J2 and J4 plugs have no room
  on the left edge" (`enclosure/README.md`).
  - D2 removes Blocker 1.
  - Removing J4 halves Blocker 2. Moving J2 off the left edge would clear it.
  - **Re-run `layout_study.mini_recheck` without the tongue and J4**: the mini may return to 66 × 50 × 42.
- **The airQ.** Removing the HCHO pocket frees the front-right sensor zone. Re-run the layout study
  for a smaller D or H.
- **Firmware.**
  - Remove the `sfa40` sensor and the tongue's separate I²C branch.
  - Keep a `sen6x` model substitution (SEN66 / SEN69C), with `formaldehyde:` enabled only for the
    SEN69C.
  - Check ESPHome's warning: don't restart within 24 s while the SEN69C's CO₂ sensor conditions.
- **Docs.** Update the spec §6.2, the shopping list (drop the SFA40, tongue, Qwiic cables and adapter
  chain), `hardware/README.md` and `enclosure/README.md`.

## 5. Further cost levers (not decided)

- **MS5611 ($6.15, the costliest chip, plus an Extended fee and a JLC "difficult" review).**
  - It only feeds CO₂ pressure compensation.
  - ESPHome's `sen6x` can instead use a fixed **altitude**. Weather swings of about ±2 kPa would then
    leave a CO₂ error of a few percent.
  - Dropping it saves about $6 per unit and a JLC review risk. (Owner, Q2.)
- **Fewer Extended parts.**
  - Each Extended line costs ≈ $3.09 per order, a fixed fee.
  - Swap to Basic parts where one exists (inductors, the SK6812 alternatives, the button) before the
    next order.

## 6. Answers (owner, 2026-11-29)

- **Q1: keep one Qwiic expansion socket (J_QWIIC_AUX).** J_QWIIC_TONGUE goes.
- **Q2: keep a barometer.** The MS5611, or an equivalent Economic part, stays; no fixed-altitude
  fallback. See §8 for what it can and cannot do for the owner's separate apartment-ventilation plan.
- **Q3: option A**, peninsula plus ducted sensor pocket, with the snap-off hedge.
- **Q4 (delegated): the VEML7700 sits on the main board body, not on the peninsula.**
  - Keeping the island to the SHT45 alone keeps its copper and thermal mass small, so it follows room
    air faster and picks up less board heat.
  - The neck carries only the SHT45's four traces.
  - The VEML7700 goes on the front edge next to the peninsula's root, outside the isolation keep-out.
    It looks out through its own small window, with an opaque printed wall ≥ 1.2 mm between it and the
    LED light guide.
  - The enclosure revision places that window.

## 8. The barometer and the apartment-ventilation plan

The ventilation plan needs the façade wind pressure, about 0.3–2 Pa, with about 0.1 Pa zero
accuracy. That is a difference across a window, sitting on 101,000 Pa of atmosphere.

**The MS5611 cannot measure it.** From TE's datasheet (MS5611-01BA03):
- RMS resolution is 0.065 / 0.042 / 0.027 / 0.018 / **0.012 mbar** (OSR 256 … 4096). Its best noise,
  **1.2 Pa**, is as large as the whole signal.
- Absolute accuracy is ±1.5 mbar (150 Pa) at 25 °C; the error band is ±2.5 mbar.
- Long-term stability is ±1 mbar per year.
- Its port faces the room, with no outdoor reference.

**No absolute barometer can.** Even the best class (Bosch BMP58x, about 0.1 Pa noise) drifts and
mismatches by several Pa between units. A wind-pressure reading needs a true differential sensor with
one port outside, which is the **SDP810-125Pa** the plan already chose.

**The MS5611's job here is CO₂ pressure compensation**, which needs only about 1 hPa. For that, it
(or an equivalent) is fine.

**What the airQ can do for that plan:**
- **CO₂ per zone (plan item 2).** The SEN66 has SCD41-class CO₂, good for the decay and
  overnight-infiltration fits. A SEN69C unit's CO₂ is coarser (±(100 ppm + 10 %)), so use SEN66 units
  for tracer tests.
- **Reference temperature and humidity.** The SHT45 (±0.1 °C) beats the SNZB-02P (±0.2 °C) for the
  bedroom and downstairs points.
- **Host an SDP810 on J_QWIIC_AUX.**
  - Its address, 0x25, clashes with nothing on the board (SEN6x 0x6B, SHT45 0x44, VEML7700 0x10,
    MS5611 0x77).
  - One SDP810 per airQ, each near its window, avoids the plan's two-0x25 problem with no mux.
  - ESPHome's `sdp3x` page is titled "SDP3x / SDP800 Series". It doesn't name the SDP810, and its
    default address is 0x21, so set `address: 0x25` and confirm on the bench.
  - The SDP810 needs an adapter lead to JST SH 4-pin.

## 7. Work order (revised 2026-11-29, after the owner chose A')

1. **Fab panel: done.** `tools/hw/panel.py` joins the two built boards, with no change to either
   board, `interface.yaml` or the STEP models. It writes `hardware/kicad/panel/` and the upload files
   in `hardware/fab/panel/`, and its DRC is clean. `tests/hardware/test_panel.py` covers the geometry,
   staleness, BOM and CPL. Ordering docs: `hardware/README.md` "Ordering", `docs/shopping-list.md` B.
2. **Firmware: done**, in PR #6 (SEN69C substitution, SFA40 dropped).
3. **Enclosure revision.**
   - Drop the airQ's HCHO pocket, lid, chimney, grille and SFA40 keep-outs.
   - The tongue's mount loses the HCHO lid it lies on. Give it its own seat behind the lip, at the
     same place and height, so its air channel and the light-sensor window stay as checked.
   - Re-run the airQ layout study for a smaller envelope now that the front-right sensor zone is free.
   - The mini is unchanged, at 69.5 wide.
4. **Re-quote the panel on JLC** (upload `hardware/fab/panel/`) and check every layer in JLC's
   Gerber viewer, especially the outline, the slots and the tabs.
