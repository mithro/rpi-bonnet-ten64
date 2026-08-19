# RPi Zero W → Ten64 BMC bonnet — Rev 0 design

Replaces the discrete-wired BMC harness documented in `../reference/`
(`ten64-bmc-runbook.md`, `ten64-pps-gpio-plan.md`) with a single
uHAT-form-factor PCB soldered onto the Raspberry Pi Zero W 40-pin header.

Form factor: based on the Raspberry Pi uHAT outline but extended to
**65 × 35.5 mm** (the bottom edge overhangs the Pi by 5.5 mm) to fit the
CC1101 socket and the spare-GPIO header; the 4 × M2.5 holes and the
40-pin header stay in the Pi-aligned uHAT positions. 2-layer; connectors and signal
parts on top, the 12 V buck section on the underside (it fits in the
gap above the Pi; tallest part is the 3.1 mm tantalum). Fab + assembly:
JLCPCB economic SMT for the top-side SMD parts; the 8 underside buck
parts and the through-hole connectors are hand-soldered (only 5 units
will be built).

## Power domains — DO NOT MERGE

| Net | Source | Powers |
|-----|--------|--------|
| `+5V` (Pi rail) | Pi USB-OTG VBUS **or** on-board 12 V buck via JP2 | Pi itself |
| `+3V3` (Pi rail) | Pi's on-board regulator | U2 EEPROM, U1 VCCB, ID pull-ups, OE pull-down ref |
| `3V3_T64` | Ten64 P6 pins 15/16 | GPS module (J4 VCC), LED2 |
| `1V8_VTREF` | Ten64 J3 pin 1 (VTREF) | U1 VCCA (JTAG A-side reference) |
| `+12V` → `VIN_P` | Front-panel 12 V via J6 + D1 | U3 buck input |

The Pi 3.3 V rail and the Ten64 3.3 V rail are **never connected**.
GND is common everywhere.

## Connectors

### J1 — Raspberry Pi 40-pin (2×20, 2.54 mm THT, solders onto the Pi's header)

BCM assignments (identical to the proven discrete harness, see runbook §3):

| Pi phys | BCM | Net | Function |
|--------:|-----|-----|----------|
| 1, 17 | 3V3 | `+3V3` | Pi 3.3 V rail |
| 2, 4 | 5V | `+5V` | Pi 5 V rail (feed point for buck via JP2) |
| 3 | GPIO2 | `SYS_SDA` | Ten64 system I²C (hardware I²C1) |
| 5 | GPIO3 | `SYS_SCL` | Ten64 system I²C |
| 8 | GPIO14 TXD | `CON_TX_PI` | → 330 Ω → P6.13 CONSOLE_RXD |
| 10 | GPIO15 RXD | `CON_RX_PI` | ← 330 Ω ← P6.11 CONSOLE_TXD |
| 11 | GPIO17 | `PWR_BTN_PI` | → 330 Ω → P6.4 PWR_BTN_N (open-drain in sw) |
| 13 | GPIO27 | `RST_BTN_PI` | → 330 Ω → P6.6 RST_BTN_N |
| 15 | GPIO22 | `RCVY_BTN_PI` | → 330 Ω → P6.24 GPIO_H / recovery |
| 16 | GPIO23 | `JTAG_OE` | TXS0108E OE (10 k pull-down → JTAG idles Hi-Z) |
| 18 | GPIO24 | `JTAG_NRST_B` | TXS B5 |
| 19 | GPIO10 | `JTAG_TDI_B` | TXS B3 |
| 21 | GPIO9 | `JTAG_TDO_B` | TXS B4 |
| 22 | GPIO25 | `JTAG_TMS_B` | TXS B2 |
| 23 | GPIO11 | `JTAG_TCK_B` | TXS B1 |
| 27 | ID_SD | `ID_SD` | HAT EEPROM SDA (3.9 k pull-up to +3V3) |
| 28 | ID_SC | `ID_SC` | HAT EEPROM SCL (3.9 k pull-up to +3V3) |
| 29 | GPIO5 | `PER_SDA` | Ten64 peripheral I²C4 SDA (i2c-gpio bit-bang) |
| 31 | GPIO6 | `PER_SCL` | Ten64 peripheral I²C4 SCL (i2c-gpio bit-bang) |
| 37 | GPIO26 | `PPS_TAP` | GPS PPS via JP3 jumper |
| 6,9,14,20,25,30,34,39 | GND | `GND` | |

All other Pi GPIOs are unused and unconnected.

### J2 — Ten64 P6 control header (2×13, **1.27 mm pitch**)

The Ten64's P6 is a 26-pin **1.27 mm** header (CNC Tech 3221 series,
ribbon mate 3230-26-0103-00) — not 2.54 mm. J2 is a shrouded 1.27 mm
2×13 IDC box header (XFCN BH127V-26P-H49, LCSC C42462822, THT; drawn
on the generic 2×13 1.27 mm pin-field footprint with the shroud
outline on silk — **verify the keying-notch orientation against the
CNC Tech 3221 drawing before ordering**), joined 1:1 by a 26-way
0.635 mm-pitch ribbon. LCSC stocks mating free-hanging IDC sockets
(Yxcon C49232617 or XKB C2962250) but **no 0.635 mm ribbon cable and
no pre-made assemblies** — source the 3230-26-0103-00 sockets and
ribbon (or complete cables) from Digi-Key/Mouser/AliExpress. Pinout
per `ten64-pps-gpio-plan.md`:

| Pin | Net | Pin | Net |
|----:|-----|----:|-----|
| 1 | GND | 2 | GND |
| 3 | `T64_CTS` (AUX) | 4 | `PWR_BTN_N` |
| 5 | `T64_TXD` (UART0/ttyS1) | 6 | `RST_BTN_N` |
| 7 | `T64_RXD` | 8 | `SYS_SDA` |
| 9 | `T64_RTS` (AUX) | 10 | `SYS_SCL` |
| 11 | `CON_TXD_T64` | 12 | `PER_SCL` |
| 13 | `CON_RXD_T64` | 14 | `PER_SDA` |
| 15 | `3V3_T64` | 16 | `3V3_T64` |
| 17 | `PPS_T64` (GPIO_A) | 18 | `GPIO_B` (AUX) |
| 19 | `GPIO_C` (AUX) | 20 | `GPIO_D` (AUX) |
| 21 | `GPIO_E` (AUX) | 22 | `GPIO_F` (AUX) |
| 23 | `GPIO_G` (AUX) | 24 | `RCVY_BTN_N` (GPIO_H) |
| 25 | GND | 26 | GND |

### J3 — Ten64 J3 JTAG (2×5, 1.27 mm, ARM Cortex debug, 1.8 V)

1:1 fine-pitch ribbon to Ten64 J3. 1 = VTREF → `1V8_VTREF`;
2 = `TMS_1V8`; 4 = `TCK_1V8`; 6 = `TDO_1V8`; 8 = `TDI_1V8`;
10 = `NRST_1V8`; 3/5/9 = GND; 7 = key (NC).

### J4 — GPS receiver header (1×5, 2.54 mm)

Order matches the README + harness: 1 `PPS_GPS`, 2 `GPS_TXD`,
3 `GPS_RXD`, 4 GND, 5 `3V3_T64` (VCC). GPS is powered by the **Ten64**
3.3 V rail, exactly as the discrete harness did (P6.15).

### J5 — UART swap header (2×4, 2.54 mm + 2 jumpers)

Fixes a swapped GPS TX/RX without cutting traces. Columns are jumpered
vertically (top row = Ten64 UART0 side, bottom row = GPS side):

| Col | Top pin | Bottom pin | Meaning |
|----:|---------|-----------|---------|
| 1 (pins 1/2) | `T64_TXD` | `GPS_RXD` | **NORM** — fit jumpers on cols 1+2 |
| 2 (pins 3/4) | `T64_RXD` | `GPS_TXD` | |
| 3 (pins 5/6) | `T64_TXD` | `GPS_TXD` | **SWAP** — fit jumpers on cols 3+4 |
| 4 (pins 7/8) | `T64_RXD` | `GPS_RXD` | |

### J6 — 12 V input (JST-XH 2-pin, keyed)

1 = `+12V`, 2 = GND. Front-panel 12 V feed. D1 (SS34) in series gives
reverse-polarity protection into `VIN_P`.

### J7 — spare Ten64 GPIO header (1×8, 2.54 mm, fitted)

Every spare P6 signal lands on this header:
GPIO_B, GPIO_C, GPIO_D, GPIO_E, GPIO_F, GPIO_G, T64_CTS, T64_RTS.

### J8 — CC1101 433 MHz transceiver socket (2×4 female, 2.54 mm)

Socket for the common 8-pin "D-SUN-style" CC1101 module (the SPI
transceiver from the mithro/433mhz work). Runs on the Pi's **auxiliary
SPI1**, not SPI0 — SPI0's GPIO9/10/11 are the JTAG bit-bang pins in the
proven BMC harness, so putting the radio there would make JTAG and RF
mutually exclusive at the pinmux level. On SPI1 they coexist.

| J8 pin | Net | Pi pin (BCM) | J8 pin | Net | Pi pin (BCM) |
|-------:|-----|--------------|-------:|-----|--------------|
| 1 | GND | — | 2 | `+3V3` | — |
| 3 | `CC_GDO0` | 32 (GPIO12) | 4 | `CC_CSN` | 36 (GPIO16) |
| 5 | `CC_SCK` | 40 (GPIO21) | 6 | `CC_MOSI` | 38 (GPIO20) |
| 7 | `CC_MISO` | 35 (GPIO19) | 8 | `CC_GDO2` | 33 (GPIO13) |

Software: `dtoverlay=spi1-1cs,cs0_pin=16` → `/dev/spidev1.0` (the
spi-bcm2835aux driver supports SPI1 on the Zero W). C9 (100 nF)
decouples the socket. Verify the module's own pinout against the J8
silkscreen before plugging in — several CC1101 module variants exist.

### JP1 — EEPROM write-enable (1×2 + jumper)

24C32 WP is pulled up 10 k to +3V3 (= write-protected, HAT-spec
default). Fit jumper → WP to GND → programming enabled.

### JP2 — buck → Pi 5 V link (1×2 + jumper)

Open when the Pi is powered from the Ten64 internal-USB VBUS over the
OTG cable (runbook default). Closed when powering from the 12 V buck.
Never both supplies at once.

### JP3 — GPS PPS → Pi GPIO26 (1×2 + jumper)

Fit the jumper to feed the u-blox TIMEPULSE (taken on the GPS side of
R10) into Pi GPIO26 for `pps-gpio` on the Pi, in addition to the
Ten64's GPIO_A. Open = Ten64-only PPS, as in the discrete harness.

## ICs

### U1 — TXS0108EPWR (TSSOP-20) JTAG level shifter

- VCCA = `1V8_VTREF` (from J3.1 — **must** be the low side), 100 nF.
- VCCB = `+3V3` (Pi), 100 nF + 1 µF.
- OE = `JTAG_OE` (GPIO23) with R6 10 k pull-down to GND → shifter is
  Hi-Z until the Pi asserts it (per runbook §7a "OE-on-GPIO trick").
  TXS0108E control/data inputs tolerate 3.3 V with VCCA = 1.8 V
  (abs-max 6.5 V independent of supply).
- A1↔B1 TCK, A2↔B2 TMS, A3↔B3 TDI, A4↔B4 TDO, A5↔B5 nRESET
  (same channel map as the DIGISHUO module build). A6–A8/B6–B8 unused,
  left floating per TI datasheet guidance.
- TXS is auto-direction + open-drain-safe → passes nRESET fine; JTAG
  clock stays ≤ 1 MHz (bring-up uses ~100–200 kHz).

### U2 — 24C32 (SOIC-8) HAT ID EEPROM

Per the Raspberry Pi HAT/uHAT specification: 24C32-family EEPROM on
ID_SD/ID_SC at address 0x50 (A0=A1=A2=GND), pull-ups on ID_SD/ID_SC,
write-protected by default with a user-removable protect (JP1).
100 nF decoupling. Powered from Pi +3V3.

### U3 — XL1509-5.0E1 (SOP-8) 12 V → 5 V buck, 150 kHz, 2 A

Fixed-5 V version → no feedback divider, no compensation parts.
- IN: `VIN_P` with 10 µF/25 V ceramic + 100 nF.
- EN̄ active-low → tied to GND (always on when 12 V present).
- FB sensed at `5V_BUCK` output.
- SW → L1 33 µH (≥ 2 A Isat) → `5V_BUCK`; D3 SS34 catch diode SW→GND.
- COUT: 220 µF/10 V tantalum 7343 (AVX TAJD227K010RNJ, ~500 mΩ ESR —
  suits the XL1509's voltage-mode loop, which is characterised with
  non-ceramic output caps) + 22 µF MLCC. Tantalum chosen over the
  original 5.4 mm electrolytic for underside height (3.1 mm).
- Output feeds JP2 → `+5V`. Load is a Zero W (~150 mA avg, <1 A peak).

## Passives / misc

| Ref | Value | Purpose |
|-----|-------|---------|
| R1–R3 | 330 Ω 0603 | series, button lines GPIO17/27/22 → P6.4/6/24 |
| R4, R5 | 330 Ω 0603 | series, console TXD/RXD (cross-domain protection) |
| R7, R8 | 3.9 kΩ 0603 | ID_SD / ID_SC pull-ups to +3V3 (HAT spec) |
| R6 | 10 kΩ 0603 | TXS OE pull-down |
| R9 | 10 kΩ 0603 | EEPROM WP pull-up to +3V3 |
| R10 | 100 Ω 0603 | series in PPS: GPS → P6.17 (edge damping / protection) |
| R11, R13 | 1 kΩ 0603 | LED series |
| LED1 | green 0603 | on `+5V` (Pi alive) |
| LED2 | yellow 0603 | on `3V3_T64` (Ten64 alive) |
| C1 | 100 nF 0603 | U1 VCCA |
| C2, C3 | 100 nF + 1 µF 0603 | U1 VCCB |
| C4 | 100 nF 0603 | U2 |
| C5 | 10 µF 25 V 1206 | buck in |
| C6 | 100 nF 0603 | buck in HF |
| C7 | 220 µF 10 V tantalum 7343 | buck out (back side) |
| C8 | 22 µF 0805 | buck out MLCC |
| D1 | SS34 (SMA) | reverse-polarity series, 12 V in |
| D3 | SS34 (SMA) | buck catch diode |
| TP1, TP4 | THT loop pads | GND, `3V3_T64` (1V8 at J3.1; 5V_BUCK at JP2.1; PPS at JP3.1; extra GND at J2.1/2/25/26) |
| C9 | 100 nF 0603 | J8 CC1101 socket decoupling |

## Console / UART routing

- Console (Ten64 ttyS0): P6.11 `CON_TXD_T64` → R5 330 Ω → Pi RXD;
  Pi TXD → R4 330 Ω → P6.13 `CON_RXD_T64`. Fixed crossover (proven
  wiring), no swap header.
- GPS UART (Ten64 ttyS1 / UART0): P6.5 + P6.7 ↔ J5 swap block ↔ J4.
  NORM jumpering reproduces the verified discrete wiring
  (GPS TXD → P6.7 T64_RXD, GPS RXD ← P6.5 T64_TXD).
- PPS: J4.1 → R10 100 Ω → P6.17 (GPIO_A / gpiochip `gpio@2320000`
  line 27). DNP R12 taps the GPS side of R10 to Pi GPIO26.

## Notes / known trade-offs

- Pi hardware I²C1 (GPIO2/3) carries the Pi's on-board 1.8 k pull-ups
  to Pi-3V3. When the Pi is powered and the Ten64 is not, up to ~2 mA
  can leak into the Ten64 I²C1 bus through them. Accepted: in this
  BMC topology the Pi is normally powered *from* the Ten64 (VBUS), so
  the domains power together. The bit-banged I²C4 lines idle Hi-Z.
- Button lines are push-pull GPIO + 330 Ω, driven open-drain in
  software (libgpiod `Drive.OPEN_DRAIN`), same as the proven harness.
- Board is designed for hand probing: every signal reaches a
  through-hole connector pin, jumper, or test loop.
