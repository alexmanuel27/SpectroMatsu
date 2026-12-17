# A4 design review · 17 December 2026

**Prototype review passed in CAD.** Use the regenerated [Gerbers and drill file](../order/astra-a4-gerbers.zip) with the [assembly files](../order/). The 16 December review changed some placement centers and the A1 and J2 drill diameters. The 17 December grounding update keeps those placements and holes. The electrical pin assignments, outline, mounting cutouts, connector locations and part numbers are unchanged.

## Routing

| Check | Initial A4 | 16 December | 17 December |
| --- | ---: | ---: | ---: |
| Track segments | 380 | 347 | 346 |
| Track length on both outer layers | 557.768 mm | 544.843 mm | 545.624 mm |
| Vias | 79 | 76 | 87 |
| Minimum distance from a via drill edge to an SMT land envelope | 0.179 mm | 0.215 mm | 0.215 mm |
| A1 finished hole target | 1.05 mm | 1.15 mm | 1.15 mm |

- TRG5 had two nearly coincident paths from J1 to R9 and crossed inside J1 pad 9. There is now one route through R9 to U4. V33 had duplicate copper between R12 and R13, a short overlap at C8 and a rear branch joining mid-track. These connections now use explicit junctions.
- SDA stays on the front. SCL uses one via and changes layers at A1 pad 6. The rear BOOST sense and LDO_IN return approach their vias without retracing front segments. Individual ADC bypass capacitors have direct ground returns. The paired return vias at C12 and supply vias at L1 are deliberate.
- The [routing audit](routing.txt) checks every same-net pair of straight tracks, including their projected geometry across both sides. A shared endpoint is valid. An interior crossing, doubled segment, unsplit junction, cycle, free stub, unused transition or unnecessary collinear split fails the build. The cycle test excludes plane copper. It also checks separation between non-neighboring same-net tracks on one side. This establishes topology, without claiming a mathematically shortest route.
- The [path report](paths.txt) checks short local connections. VIDEO and the boost switching node stay on front copper. On the rear, ST follows the edge of the AV5 feed and the CS_N and EOS bends give nearby drill clearances more room. U8's AV5 via and C13's ground via moved locally. U8 pin 5 to C13 remains 1.956 mm.

## Grounding and return paths

The continuous In1 ground already serves the front analog path. Previously the rear digital traces faced the AV5 power plane. A4 now gives them an adjacent ground region on In2. Both outside layers remain free of pours. Well-connected outer ground can help shielding, but long, poorly grounded strips can couple signals. See [TI on ground pours, page 14](https://www.ti.com/content/dam/videos/external-videos/en-us/9/3816841626001/6307563213112.mp4/subassets/crosstalk-on-pcb-layouts-presentation-quiz.pdf#page=14) and [TI on layer transitions, page 8](https://www.ti.com/lit/an/slla414a/slla414a.pdf#page=8).

**Stitching.** [The overlay on page 3](assembly.pdf#page=3) marks 11 dedicated stitches and 31 pad returns that join In1 and In2. All 55 ground vias reach In1. The [routing audit](routing.txt) samples the actual ground fill around each via drill. On each of the 11 rear digital nets it checks the trace centerline against In2 at intervals of 0.025 mm or less, allowing clearance around that net's own vias and header pads. All 22 endpoints are within 2.527 mm of a ground via joining both layers. The 2.60 mm limit is a local design target. This test excludes V33, the BOOST sense trace and LDO_IN.

**Ground width.** The previous board had no isolated fills. The new design removes isolated islands automatically and raises the minimum GND fill width from 0.20 to 0.36 mm. Each of the four zones refills as one polygon. The [optional geometry check](../planes.py) subtracts the nominal drills and erodes the ground edges by 0.18 mm at 80 cells/mm. Each ground layer retains one main area with no separate lobe of 0.10 mm² or larger. Every connected ground via center lies within 0.33 mm of that area. This screens for thin connections at nominal dimensions. Fabrication tolerances and high-frequency current distribution require separate evaluation.

**AV5 tradeoff.** The feed passes between A1 pins 3 and 4, with a nominal 0.40 mm of copper between the pad clearances. It follows the left and top edges. The [DC sheet model](../planes.py) assumes 15 µm copper, resistivity 1.72 × 10⁻⁸ Ω·m and 50 mA drawn at one point per run. It estimates 1.32 mV from the regulator via to J1 pin 1, 1.28 mV to pin 5 and 1.30 mV to the R18 feed. The previous head estimates were 0.13 and 0.11 mV. The model omits surface tracks, via barrels, ground drop, contact resistance and AC behavior. Measure both head supplies under clock load and compare dark frames before claiming a noise improvement.

## Pinout review

The following checks use package pin numbers, independent of symbol drawing order. The [release script](../release.py) checks schematic nets against the expected pin table. The [board audit](../audit.py) checks the PCB independently, including intentional opens and both J3 shell pads. All 186 physical pads across 56 references matched.

| Reference and drawing | Connections checked |
| --- | --- |
| [U1 TLV9061 DBV](https://www.ti.com/lit/ds/symlink/tlv9061.pdf#page=5) | 1 output feeds 4 inverting input and R1. 2 ground, 3 VIDEO, 5 AV5. The DCK variant has a different pinout. |
| [U2 ADC121S051 DBV](https://www.ti.com/lit/ds/symlink/adc121s051.pdf#page=2) | 1 VA_ADC, 2 ground, 3 AIN, 4 SCK5, 5 SDATA to R19, 6 active-low CS5_N. |
| [U3 SN74AHCT125 D](https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf#page=3) | CLK 2→3, ST 5→6, CS 9→8 and SCK 12→11. Enables 1, 4, 10 and 13 are grounded along with 7. Pin 14 uses VLOGIC. |
| [U4 SN74LVC3G17 DCU](https://www.ti.com/lit/ds/symlink/sn74lvc3g17.pdf#page=3) | TRG 1→7, EOS 3→5 and ADC return 6→2. Pin 4 ground, 8 V33. Inputs accept up to 5.5 V under recommended conditions. |
| [U5 TMP102 DRL](https://www.ti.com/lit/ds/symlink/tmp102.pdf#page=3) | 1 SCL, 2 ground, 3 unused ALERT open, 4 ADD0 grounded for 0x48, 5 V33, 6 SDA. |
| [U6 TPS22919 DCK](https://www.ti.com/lit/ds/symlink/tps22919.pdf#page=3) | 1 VBUS, 2 ground, 3 POWER, 4 NC open. Pin 5 QOD connects to 6 VOUT for internal discharge. |
| [U7 MT3608L](https://datasheet.lcsc.com/datasheet/pdf/28bde6b2f6a53c067ef18a25e9ffed22.pdf?productCode=C2932326) | 1 SW, 2 ground, 3 FB. Both 4 EN and 5 VIN use VSW. Pin 6 OC is open for the default limit. |
| [U8 LP2985A-50 DBV](https://www.ti.com/lit/ds/symlink/lp2985.pdf#page=3) | 1 and 3 tied to LDO_IN, 2 ground, 4 BYP with C17, 5 AV5. Check startup and shutdown on the supplied silicon lot. |
| [U9 CAT4104V SOIC](https://www.onsemi.com/pdf/datasheet/cat4104-d.pdf) | 1 drives the LED cathode. Unused channels 2–4 are open per the manufacturer. 5 ground, 6 LAMP, 7 VSW, 8 RSET to R17. |
| [A1 XIAO SAMD21](https://files.seeedstudio.com/wiki/Seeeduino-XIAO/res/Seeeduino-XIAO-v1.0-SCH-191112.pdf) | Pads 1–11 are D0–D10 in order, carrying EOS, CLK, ST, CS_N, SDA, SCL, TRG, LAMP, SCK, MISO and POWER. Pads 12–14 are 3V3, ground and USB-derived 5 V. Keep D10 as GPIO. |
| [J1 Connfly socket](https://en.connfly.com/static/upload/file/pdf/DS1001-01.pdf) and [Hamamatsu head drawings](https://www.hamamatsu.com/content/dam/hamamatsu-photonics/sites/documents/99_SALES_LIBRARY/ssd/c12880ma_c16767ma_kacc1226e.pdf#page=6) | H1–H10 use J1 positions 1, 2, 5, 6, 7, 8, 9, 10, 13 and 14. Both supplies wired. H5 case grounded. H8 fixing lead isolated. Positions 3, 4, 11 and 12 empty. Rear view with USB down and index at lower left. |
| [J2 JST EH](https://www.jst-mfg.com/product/pdf/eng/eEH.pdf) and [J3 JST SH](https://www.jst-mfg.com/product/pdf/eng/eSH.pdf) | J2 pin 1 cathode, 2 VSW anode. J3 pins 1–4 ground, 3V3, SDA and SCL. Both hold-downs grounded. Check cable polarity at the remote end. |
| [D1 and D2](https://jlcpcb.com/partdetail/C8598) | Pin 1 cathode, 2 anode. D1 runs from SW to BOOST. D2 runs from AV5 to LDO_IN. Their cathode stripes face opposite ways. |
| C1–C17, R1–R22, [L1](https://www.alfatec.de/fileadmin/productfiles/datasheets/sunlord_swpa4030s_series.pdf) and [L2](https://product.tdk.com/en/search/inductor/inductor/smd/info?part_no=MLZ2012A1R0WT000) | All are nonpolar two-terminal parts. Both pad nets, values, package identifiers and MPNs checked against the schematic and [parts table](../parts.csv). |

**Assembly orientations.** The [catalog reference](../catalog-pads.csv) contains the numbered electrical pad centers for the 29 factory part numbers from the EasyEDA product library, for example [U2](https://easyeda.com/api/products/C2670133/components?version=6.4.19.5). Coordinates are in mm relative to the mean of electrical pad centers, positive Y down. J3 hold-downs are excluded from the rotation calculation. The check rotates each pattern by its CPL angle and mirrors the rear board view. It allows a half-turn only for nonpolar parts. IPC and catalog land lengths differ, so this tests pin order and orientation. Check actual component centering, polarity and the fitted side in JLCPCB's preview. A1 is fitted manually and checked against Seeed's drawing.

## Tolerances and remaining checks

- **Fabrication.** Use standard 1 oz outer copper and tented vias. Minimum routed width is 0.18 mm. The clearance rule is 0.15 mm. The minimum nominal component annular ring is 0.275 mm. Through vias are 0.60 / 0.30 mm. Board text is at least 1.02 mm high with 0.16 mm strokes. The two 2.2 mm cutouts are in Edge.Cuts. See [JLCPCB capabilities](https://jlcpcb.com/capabilities/pcb-capabilities) for finished-hole tolerance of −0.08 / +0.13 mm and hole location tolerance of ±0.075 mm.
- **Fit.** A1 now has 1.15 mm holes for assumed 0.64 mm square posts. The minimum 1.07 mm finished hole gives 0.165 mm of diametral allowance over the nominal 0.905 mm post diagonal. J1 uses 0.80 mm holes for 0.50 ±0.05 mm round tails. Its 0.381–0.635 mm contact range covers the 0.44–0.50 mm head pins. J2 uses the standard 1.00 mm JST EH footprint at 2.50 mm pitch. Its minimum 0.92 mm finished diameter is close to the nominal 0.64 mm square post diagonal. Verify J2 pitch and insertion on a first article. Diameter allowances exclude pin and hole position errors. Check the actual XIAO headers, socket insertion depth and plug orientation before a larger run.
- **DC and filtering.** The [tolerance and SPICE report](power.txt) covers the divider, filter, regulator headroom, RC poles and lamp current. At 50 mA AV5 load, the calculated minimum LDO_IN is 6.293 V. Allowing 5.125 V out and 225 mV dropout leaves 0.943 V before dynamic disturbances. Verify ceramic capacitance under bias and TI's ESR conditions, switching bursts, input inrush and the AV5 to LDO_IN differential during shutdown. The estimated lamp current uses typical gain. Measure it before connecting an emitter.
- **Timing.** The [bench firmware](../../a2/bench/README.md) runs at about 206.9 kHz. Keep CLK within 45–55% duty and the CLK/ST edges within 30 ns at the head. Verify the 89th TRG sampling point and discard the first frame. At 8 MHz the example SPI budget leaves about 23 ns before MCU setup, skew and other unmodeled delays. Check CS setup of at least 10 ns and quiet time of at least 50 ns at U2. Compare the ADC return at D9 against D8 on a scope.
- **Prototype validation.** Check 4.75–5.25 V at both head supplies and VA_ADC before inserting either head. Measure actual temporal noise, fixed artifacts and optical repeatability using the [bring-up procedure](../README.md#first-power-and-noise-comparison). CAD and passive filter checks cannot establish the measured noise floor.
