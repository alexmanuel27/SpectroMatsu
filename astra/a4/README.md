# Astra A4 · Filtered 5 V supply

A **30 × 35 mm, four-layer prototype** for one removable Hamamatsu C16767MA UV head or C12880MA visible / near-IR head. A4 keeps the [A3](../a3/README.md) connector positions, controller pinout, video path and ADC data resistor. The analog power supply and buffer decoupling have changed. The board awaits physical validation.

[KiCad 10 project](astra.kicad_pro) · [Schematic PDF](review/schematic.pdf) · [Assembly, copper and full-size fit guide](review/assembly.pdf) · [Parts and stock](parts.csv) · [Power analysis](review/power.txt)

| Front, component side | Rear, head and controller side |
| --- | --- |
| ![Astra A4 front](review/front.png) | ![Astra A4 rear](review/rear.png) |

## Reviewed layout

[Pinouts and tolerance review](review/design-review.md) · [Routing and placement checks](review/routing.txt)

The 17 December grounding update keeps both outer layers free of ground pours. In2 now provides a ground reference for all 11 rear digital nets. See the [return paths and stitching vias](review/assembly.pdf#page=3). Use the updated **Gerbers including the new drill file**. The BOM, CPL, pinout and board outline are unchanged from the 16 December review. The board uses 1.15 mm A1 holes and 1.10 mm J2 holes for nominal 0.64 mm square posts. Confirm header and JST EH insertion on the first board.

## Prototype order

Use the [A4 Gerbers and drill file](order/astra-a4-gerbers.zip) and **one matching pair** of assembly files. Select four-layer FR-4, 1.6 mm and tented vias. Check that the two 2.2 mm mounting cutouts are unplated. The ZIP contains the four copper layers, two masks, two silkscreens, front paste, outline and drill data.

| Assembly | Placements | BOM | CPL | Parts per board |
| --- | --- | --- | --- | ---: |
| Top only | 53 SMT | [BOM](order/top-only/BOM.csv) | [CPL](order/top-only/CPL.csv) | $7.92 |
| With rear connectors | 53 SMT plus J1 and J2 | [BOM](order/with-rear/BOM.csv) | [CPL](order/with-rear/CPL.csv) | $8.29 |

For a first batch, top-only assembly works if you can solder the rear [J1 socket](https://jlcpcb.com/partdetail/C72126) and [J2 header](https://jlcpcb.com/partdetail/C265281). For factory installation, confirm rear through-hole assembly and panelization in the quote. Both options leave A1 for manual installation. Fit the [original XIAO SAMD21](https://jlcpcb.com/partdetail/C608041) on two straight 7-pin headers, USB facing the board edge. Budget **$17.35** in listed components with both connectors and A1. Source the headers, head, illumination, cable and optics separately.

The [16 December 2026 JLCPCB check](review/jlcpcb-2026-12-16.txt) matched all 30 MPNs and found stock and presale counts sufficient for five sets. Each of the 56 physical references has MPN and URL in the schematic and PCB. First-tier unit prices put top-side parts about $0.13 below A3. The extra Extended part L2 and additional placements can increase the actual assembly quote. Inventory is unreserved. Allow for attrition, minimum quantities, fabrication, assembly, shipping and taxes.

Check the [placement map](review/assembly.pdf) in JLCPCB's preview before paying. D1 has its cathode on the left and **D2 on the right**. U8 pin 1 is at the lower right in front view, with the index dot facing C15. J3 opens to the left. Confirm all IC orientations, J1 notch and J2 polarity. The order script accounts for the [catalog orientation of U8](https://easyeda.com/api/products/C109382/components?version=6.4.19.5). Its 180° footprint rotation and 180° catalog correction combine to 0° in the CPL.

## Changes to the supply

The switched USB rail VSW supplies the boost converter and the lamp driver. A1 supplies 3.3 V separately. Only the regulated 5 V branch powers the head.

| Stage | A4 implementation | Reason |
| --- | --- | --- |
| Boost | U7, R15 20 kΩ and R16 2 kΩ produce nominal 6.6 V. C11 and C12 are 22 µF, 25 V X5R. | Keeps headroom after the filter. The [MT3608L datasheet, pages 6–7](https://datasheet.lcsc.com/datasheet/pdf/28bde6b2f6a53c067ef18a25e9ffed22.pdf?productCode=C2932326) recommends 22 µF. The divider senses BOOST at C12 ahead of L2. |
| Damped input filter | [L2, shielded 1 µH](https://product.tdk.com/en/search/inductor/inductor/smd/info?part_no=MLZ2012A1R0WT000), R20 1 Ω in series, C15 10 µF to ground | Attenuates high-frequency ripple reaching LDO_IN. R20 limits resonance as ceramic capacitance falls under bias. |
| Regulation | [TI LP2985A-50DBVR](https://www.ti.com/lit/ds/symlink/lp2985.pdf) with ON/OFF tied to IN, a 10 nF reference bypass C17 and a 10 µF output C13 | Provides AV5 for the head and U1. The input rating tolerates the boost voltage. D2 gives reverse current a path from AV5 to LDO_IN. R22 discharges AV5 and draws 2.5 mA at 5 V. |
| Clock and control | R21 1 Ω and C7 1 µF supply only U3 on VLOGIC | Keeps a local reservoir for switching current at the 5 V buffer. Its nominal RC pole is 159 kHz. |
| ADC | R18 1 Ω and 10 µF, 1 µF and 100 nF on VA_ADC. R19 100 Ω at the ADC output. | Preserves A3’s separate ADC supply and output damping. VA_ADC also sets the conversion scale. |

U8 uses a different pin assignment from A3. **Keep the A4 PCB and BOM together.** For U8, check TI's capacitor and ESR requirements for the silicon supplied. The legacy die requires at least 2.2 µF effective at OUT and 1 µF at IN. Check C15 for at least 2.5 µF under operating bias to stay within the modeled damping range. The 30 µV RMS example in TI's table is for a 3.3 V output at 150 mA. The noise of this 5 V implementation still needs measurement.

## Layers and grounding

| Layer | Copper |
| --- | --- |
| Front | Analog signal chain, SW, FB and both filtered load branches. No ground pour. |
| In1 | Continuous common ground. All 55 ground vias connect here. |
| In2 | Ground under rear digital signals. Regulated AV5 follows the left and top edges. Switched USB power VSW stays near the boost and lamp circuits. |
| Rear | Controller signals, V33, BOOST sense to R15 and D2's return to LDO_IN. No ground pour. |

**42 vias join the ground layers**. Eleven are dedicated stitches near digital transitions. Another 31 also connect component pads. The remaining 13 ground vias connect pads to In1 where In2 carries power. The four regions each have one connected fill. Neither inner layer carries routed tracks.

The longer AV5 route costs about 1.2 mV of additional calculated plane drop at the head in a 50 mA example. See the [grounding review and assumptions](review/design-review.md#grounding-and-return-paths), [filled layers](review/assembly.pdf#page=2) and [pad-to-pad lengths](review/paths.txt).

## Electrical estimates

At 50 mA total AV5 load, including the bleeder, the [DC check](review/power.txt) gives 6.293 V minimum at LDO_IN before ripple. That leaves 0.943 V above a 5.125 V output plus 225 mV dropout. Increasing BOOST from 6.0 V to 6.6 V costs about 30 mW more at 50 mA. The 50 mA case is a design check, separate from the USB input current budget.

The [passive ngspice model](filter.cir) drives C12's node from an ideal source. At 1.2 MHz the calculated transfer from BOOST to LDO_IN ranges from −64 to −40 dB across 48 assumed combinations. At 10 kHz it ranges from −2 to approximately 0 dB. U7 can switch in bursts at light load. Check the low-frequency envelope in particular. The model excludes the converter control loop, LDO, layout coupling, sensor and ADC. It cannot predict the improvement in a spectrum.

## First power and noise comparison

1. **Start with J1 and J2 empty.** Inspect polarity and shorts. Use a current-limited USB data connection. Use the [shared XIAO bench firmware](../a2/bench/README.md) with D10 as GPIO. Its 100 ms delay is open-loop. Keep lamp and timing outputs low before enable. Avoid external drive into unpowered pins.
2. Send `p`. Measure VSW, BOOST at C12, LDO_IN at C15, AV5 at C13, VA_ADC at C5 and VLOGIC at C7 using short probe grounds. Check both startup and shutdown, including rapid power cycling. Repeat with a 150 Ω, 0.5 W dummy load across AV5 and ground. Check inrush, boost bursts and rail settling before the first clock. Confirm that AV5 never exceeds LDO_IN by more than 0.3 V on shutdown. D2's forward drop varies with current and temperature. Verify enable behavior on the fitted LP2985 lot, especially with a slow ramp.
3. Require **4.75–5.25 V at J1 pads 1 and 5 relative to pad 2** during operation. Verify pad 7 is grounded and pad 10 is isolated. Check VA_ADC and VLOGIC under clock load. Measure actual USB current before connecting to a phone. Keep the lamp off for the first tests.
4. With the socket empty, use `d` for repeated DC frames at two known levels on J1 pad 14. Drive only while powered, with common ground. An independent low-noise source reveals reference fluctuations that an AV5 divider can conceal. Remove the source before shutdown. Verify the 8 MHz SPI waveform and ADC timing with respect to the video plateau.
5. Send `x`, disconnect USB, remove the dummy load and insert **one head**. With USB down in the rear view, align the index at the lower left and the socket notch to the left. Check the [pin map](../a2/README.md#fit-and-optical-alignment) and [Hamamatsu limits and timing](https://www.hamamatsu.com/content/dam/hamamatsu-photonics/sites/documents/99_SALES_LIBRARY/ssd/c12880ma_c16767ma_kacc1226e.pdf). Verify CLK, ST, TRG and EOS. J2 is JST EH, 2.50 mm, pin 1 cathode and pin 2 anode. The diagnostic keeps the lamp off. Use a suitable independent source for each spectral range.
6. Capture at least 128 consecutive `s` frames in darkness, then repeat under stable illumination. Keep each run in a separate CSV. Run `python3 noise.py dark.csv --va 4.998` using the measured C5 voltage. Compare pooled pixel RMS, frame mean drift and patterns against A3 with the same head, exposure, temperature, source and cable. Compare the two sides of R20 and R21 on the scope. A3 versus A4 measures the combined revision change.

## Rebuild and verify

Run from `astra/a4`. The [ERC](review/erc.txt) and [DRC](review/drc.txt) reports cover the released KiCad design. The checks include pin assignments, schematic parity, placement counts, metadata, planes, trace lengths, drill-to-pad spacing, four copper layers and socket drilling.

| Command | Result |
| --- | --- |
| `sha256sum -c review/SHA256SUMS` | Verify source and order file integrity before rebuilding |
| `python3 release.py` | Rebuild and check the package with KiCad 10 |
| `python3 guide.py` | Regenerate the assembly guide with ReportLab |
| `python3 planes.py` | Check ground constrictions and estimate AV5 copper drop with NumPy and SciPy |
| `python3 power.py` | Recalculate margins and cross-check the filter using ngspice |
| `python3 -m unittest test_audit test_noise` | Run geometry, rotation and noise-analysis tests |
| `python3 stock.py --boards 5` | Recheck public listings online without uploading the board |
