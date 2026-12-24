This RPi Zero W bonnet is designed to be connect to the two ten64 headers.

There is a RPi Zero W<->level shifter<->ten64 jtag header. The header is a 10-pin, 1.27mm pitch ARM Cortex JTAG debug header, operating at 1.8V

There is a RPi Zero W<->ten64 GPIO header which has the console and control pins (power, reset, admin).

There is a 12V to 5V supply for the RPi from the front panel 12V supply.

The remaining ten64 GPIO headers are broken out into:
 * Header for connecting to a ubox GPS receiver which is a 5 pin 2.54mm header
   - PPS
   - TXD
   - RXD
   - GND
   - VCC

 * System I2C bus
 * Peripheral I2C bus



## PCB fabrication rules (Rev 0)

The board is a **2-layer, 1.6 mm, 1 oz** PCB with **single-sided (top)
component assembly**. The KiCAD design rules are set to the most
restrictive values that all three target fabs accept on their standard
(cheapest) 2-layer prototype service, so the same gerbers can be sent
to any of JLCPCB, PCBWay or NextPCB without edits:

| Rule (KiCAD board setting)      | Design value | JLCPCB min | PCBWay min | NextPCB min |
|---------------------------------|-------------:|-----------:|-----------:|------------:|
| Track width (`min_track_width`) |      0.15 mm |   0.127 mm |     0.1 mm |     0.15 mm |
| Copper clearance (`min_clearance`) |   0.15 mm |   0.127 mm |     0.1 mm |     0.15 mm |
| Via drill (`min_through_hole_diameter`) | 0.3 mm | 0.3 mm    |     0.2 mm |      0.3 mm |
| Via diameter (`min_via_diameter`) |     0.6 mm |    0.45 mm |     0.5 mm |      0.5 mm |
| Via annular ring (`min_via_annular_width`) | 0.15 mm | 0.075 mm | 0.15 mm |     0.1 mm |
| Hole-to-hole clearance (`min_hole_to_hole`) | 0.5 mm | 0.5 mm |   0.45 mm |      0.5 mm |
| Hole-to-copper (`min_hole_clearance`) | 0.254 mm | 0.254 mm |    0.2 mm |     0.25 mm |
| Copper-to-board-edge (`min_copper_edge_clearance`) | 0.3 mm | 0.3 mm | 0.3 mm | 0.3 mm |
| Silkscreen line width (`min_text_thickness`) | 0.15 mm | 0.153 mm* | 0.15 mm | 0.15 mm |
| Silkscreen text height (`min_text_height`) | 1.0 mm | 1.0 mm |     0.8 mm |      1.0 mm |

*JLCPCB quotes 0.153 mm; silk on this board uses 0.15 mm strokes with
text ≥1.0 mm which all three fabs render legibly — treat silk warnings
as review items, not blockers.

Net classes used by the router:

| Class   | Track  | Clearance | Via (dia/drill) | Used for |
|---------|-------:|----------:|----------------:|----------|
| Default | 0.30 mm |   0.15 mm | 0.70 / 0.35 mm  | signals  |
| Power   | 0.50 mm |   0.20 mm | 1.00 / 0.70 mm  | 12 V, 5 V, buck node |

Deliberate DRC severity overrides (documented, not hidden):
- `solder_mask_bridge` = ignore — vias are tented and the 1.27 mm
  header pads rely on the fab's default mask web.
- `lib_footprint_mismatch` = ignore — footprints are generated from
  the scripted library, not the stock KiCAD library.

GND is not routed as traces: both copper layers carry a GND pour
(B.Cu is the ground plane; F.Cu pour fills leftover area), and every
GND pad connects to the pour. Signal routing keeps vias to a minimum.

## Status

**Not ready to make.** The schematic is done. The board is placed and
partly routed by hand: as committed it has 369 track segments, and
KiCad 10.0.9's design-rule check reports 52 unconnected pads and 85
other violations. Work stopped around 20 to 22 August 2026.

`hardware/rpi-bonnet-ten64-schematic.pdf` was generated before the J7
pin order changed, so it shows the old order for J7.

## Open doubt: the console pair may be reversed

The design connects Pi GPIO14 (TXD) to P6 pin 13 `CONSOLE_RXD`, and
P6 pin 11 `CONSOLE_TXD` to Pi GPIO15 (RXD).

Traverse names the P6 UART pins from the attached device's side. On
the GPS pair, pin 5 `UART0_TXD` turned out to be the device's TX, so
the ten64's RX. If the console pins are named the same way, pins 11
and 13 are the wrong way round on this board.

Nobody has checked this on the console pins yet, and the design has
not been changed. Check it on a real ten64 before ordering boards.

## Reference material

`reference/` holds the hand-wired harness that this board replaces.
It was copied from ten64.welland, where it was written in June and
August 2026.

| File | What it is |
|------|------------|
| `ten64-bmc-runbook.md` | How the Pi Zero W is set up as the ten64's BMC |
| `ten64-pps-gpio-plan.md` | Plan for the GPS pulse-per-second input |
| `gps-ntp.md` | GPS and NTP notes for the ten64 |
| `ten64-bmc-wiring` | The whole BMC harness |
| `rpi-zero-w-header-bmc` | The Pi Zero W header, as used by the BMC |
| `ten64-p6-breakout-bmc` | The ten64 P6 control header |
| `ten64-j3-jtag-bmc` | The ten64 J3 JTAG header |
| `ten64-bmc-jtag-levelshift` | JTAG through the level shifter |
| `ten64-txs0108e-wiring` | The TXS0108E level shifter module |
| `ten64-gps-wiring` | GPS on the control header. **Shows the old u-blox 7 receiver**, which a MAX-M10S replaced in September 2026 |

Each drawing is there as `.svg` and `.png`. `reference/scripts/` has
the script that draws each one; run one with `uv run python` and it
rewrites its `.svg` in `reference/`. The `.png` files were rendered
separately and are not rewritten.
