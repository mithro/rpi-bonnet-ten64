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
