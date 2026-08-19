# Building the Ten64 BMC bonnet (Rev 0)

Only ~5 units will ever be made. Everything below is optimised for that.

## Regenerating the design

The KiCAD files are **generated** — do not hand-edit them, change the
generators and re-run:

```sh
cd hardware/scripts
uv run --with sexpdata python gen_sch.py            # schematic
uv run --with sexpdata python check_placement.py    # placement rule check
uv run --with sexpdata --with numpy python gen_route.py   # routes -> routing.py
uv run --with sexpdata python gen_pcb.py            # board
# verify
snap run kicad.kicad-cli sch erc --exit-code-violations -o /dev/stdout ../rpi-bonnet-ten64.kicad_sch
snap run kicad.kicad-cli sch export netlist --format kicadsexpr -o ../tmp-netlist.net ../rpi-bonnet-ten64.kicad_sch
uv run --with sexpdata python check_netlist.py ../tmp-netlist.net
snap run kicad.kicad-cli pcb drc -o ../tmp-drc.rpt ../rpi-bonnet-ten64.kicad_pcb
```

`netlist.py` is the single source of truth (components, pins, nets,
LCSC numbers). `check_netlist.py` proves the generated schematic
matches it; DRC proves the board implements it.

## Ordering (JLCPCB)

```sh
cd hardware/scripts && uv run --with sexpdata python export_jlc.py
```

produces `hardware/fab/`:

| File | Use |
|------|-----|
| `rpi-bonnet-ten64-gerbers.zip` | PCB fab (2-layer, 1.6 mm, any colour) |
| `BOM.csv` + `CPL.csv` | economic SMT assembly, **top side SMD parts** |
| `BOM-handsolder.csv` | parts you fit yourself (below) |

Notes for the JLC order form:
- Economic PCBA assembles the **top** SMD parts. The 8 underside buck
  parts (D1, C5, C6, U3, D3, L1, C7, C8) are hand-soldered — they are
  ordinary 0603/0805/SMA/SOIC parts, 10 minutes per board. (Standard
  PCBA can do both sides if you prefer.)
- Check part rotations in the JLC preview — generated CPL rotations
  often need the usual nudge, especially U1/U2/U3 pin 1 and D1/D3
  polarity.
- LCSC numbers for hand-fitted connectors are in `BOM-handsolder.csv`;
  add them as "parts only" to the order or buy separately.

## Cables

- **P6 ribbon (J2 ⇔ Ten64 P6):** 26-way **1.27 mm** headers both ends,
  0.635 mm-pitch ribbon, 1:1. LCSC has the free-hanging IDC sockets
  (C49232617 / C2962250) but **no 0.635 mm ribbon** — get CNC Tech
  3230-26-0103-00 sockets + ribbon (or a made-up cable) from
  Digi-Key/Mouser/AliExpress.
- **JTAG ribbon (J3 ⇔ Ten64 J3):** standard 10-pin 1.27 mm ARM Cortex
  ribbon, 1:1.
- **12 V feed:** JST-XH 2-pin lead to the front-panel 12 V source.

## Bring-up checklist (per board)

1. Visual: U1/U2/U3 pin 1, D1/D3 band, C7 tantalum polarity stripe.
2. Before mating anything: 12 V into J6 → 5.0 V on JP2 pin 1 (5V_BUCK),
   LED1 off (JP2 open — no path to the Pi rail yet).
3. Solder the bonnet onto the Pi's 40-pin header (bonnet on top,
   observe ≥ 6 mm clearance under it for the underside parts).
4. Power the Pi over USB-OTG first (JP2 **open**): LED1 on, EEPROM
   visible at i2c addr 0x50 on the ID pins.
5. Program the HAT EEPROM: jumper JP1, flash, remove JP1.
6. Connect the P6 ribbon (Ten64 off), then power the Ten64: LED2 on
   (3V3_T64), console on `/dev/ttyAMA0`, buttons work
   (`ten64-bmc power` etc — runbook §6).
7. GPS on J4, J5 jumpered NORM (pins 1-2 + 3-4): NMEA on Ten64
   `/dev/ttyS1`; if TX/RX turn out swapped, move jumpers to SWAP
   (pins 5-6 + 7-8).
8. JP3 fitted if the Pi should see the PPS (GPIO26, `pps-gpio`).
9. JTAG ribbon to Ten64 J3 last; check 1.8 V on TP-J3.1/U1 VCCA before
   the first OpenOCD session (runbook §7).
10. CC1101 module into J8 **after** checking its pinout against the
    silkscreen; `dtoverlay=spi1-1cs,cs0_pin=16` → `/dev/spidev1.0`.

## Power rules

- JP2 selects the Pi's supply: **open** = Pi powered by USB-OTG VBUS
  from the Ten64 (runbook default), **closed** = powered by the 12 V
  buck. Never both.
- The Pi 3.3 V rail (`+3V3`) and Ten64 3.3 V rail (`3V3_T64`) are
  separate and must never be bridged; the GPS runs from the Ten64
  rail, the CC1101 from the Pi rail.
