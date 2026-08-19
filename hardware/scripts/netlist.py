"""Single source of truth: every component, its footprint, and pin->net map.

Derived from ../DESIGN.md (which derives from ../../reference/*.md).
Net names, Pi GPIO assignments and Ten64 header pinouts MUST match the
proven discrete harness documented in reference/ten64-bmc-runbook.md §3
and reference/ten64-pps-gpio-plan.md.

"NC" means deliberately unconnected (gets a no-connect marker).
"""

NC = "NC"

# ---------------------------------------------------------------------------
# J1 — Raspberry Pi 40-pin header (physical pin -> net)
J1_PINS = {
    1: "+3V3", 2: "+5V",
    3: "SYS_SDA", 4: "+5V",
    5: "SYS_SCL", 6: "GND",
    7: NC, 8: "CON_TX_PI",
    9: "GND", 10: "CON_RX_PI",
    11: "PWR_BTN_PI", 12: NC,
    13: "RST_BTN_PI", 14: "GND",
    15: "RCVY_BTN_PI", 16: "JTAG_OE",
    17: "+3V3", 18: "JTAG_NRST_B",
    19: "JTAG_TDI_B", 20: "GND",
    21: "JTAG_TDO_B", 22: "JTAG_TMS_B",
    23: "JTAG_TCK_B", 24: NC,
    25: "GND", 26: NC,
    27: "ID_SD", 28: "ID_SC",
    29: "PER_SDA", 30: "GND",
    31: "PER_SCL", 32: "CC_GDO0",
    33: "CC_GDO2", 34: "GND",
    35: "CC_MISO", 36: "CC_CSN",
    37: "PPS_TAP", 38: "CC_MOSI",
    39: "GND", 40: "CC_SCK",
}

# J2 — Ten64 P6 control header (1:1 ribbon)
J2_PINS = {
    1: "GND", 2: "GND",
    3: "T64_CTS", 4: "PWR_BTN_N",
    5: "T64_TXD", 6: "RST_BTN_N",
    7: "T64_RXD", 8: "SYS_SDA",
    9: "T64_RTS", 10: "SYS_SCL",
    11: "CON_TXD_T64", 12: "PER_SCL",
    13: "CON_RXD_T64", 14: "PER_SDA",
    15: "3V3_T64", 16: "3V3_T64",
    17: "PPS_T64", 18: "GPIO_B",
    19: "GPIO_C", 20: "GPIO_D",
    21: "GPIO_E", 22: "GPIO_F",
    23: "GPIO_G", 24: "RCVY_BTN_N",
    25: "GND", 26: "GND",
}

# J3 — Ten64 J3 ARM Cortex JTAG (1:1 fine-pitch ribbon, 1.8 V domain)
J3_PINS = {
    1: "1V8_VTREF", 2: "TMS_1V8",
    3: "GND", 4: "TCK_1V8",
    5: "GND", 6: "TDO_1V8",
    7: NC, 8: "TDI_1V8",
    9: "GND", 10: "NRST_1V8",
}

COMPONENTS = [
    # ---- connectors -------------------------------------------------------
    dict(ref="J1", lib="Connector_Generic:Conn_02x20_Odd_Even",
         value="RPi_Zero_W_GPIO",
         footprint="Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical",
         lcsc="", assemble=False,
         size="2x20 header, 2.54mm pitch",
         desc="Solders onto the Pi Zero W 40-pin header from above",
         pins={str(k): v for k, v in J1_PINS.items()}),
    dict(ref="J2", lib="Connector_Generic:Conn_02x13_Odd_Even",
         value="TEN64_P6",
         footprint="Connector_PinHeader_1.27mm:PinHeader_2x13_P1.27mm_Vertical",
         lcsc="C42462822", assemble=False,
         size="2x13 header, 1.27mm pitch",
         desc="1.27mm 26-way, 1:1 ribbon to Ten64 P6 (CNC Tech 3221 "
              "family). Mind pin 1.",
         pins={str(k): v for k, v in J2_PINS.items()}),
    dict(ref="J3", lib="Connector_Generic:Conn_02x05_Odd_Even",
         value="TEN64_J3_JTAG",
         footprint="Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical",
         lcsc="C7501289", assemble=False,
         size="2x5 header, 1.27mm pitch",
         desc="1.27mm 2x5, 1:1 ribbon to Ten64 J3 (1.8V!). Mind pin 1.",
         pins={str(k): v for k, v in J3_PINS.items()}),
    dict(ref="J4", lib="Connector_Generic:Conn_01x05",
         value="GPS",
         footprint="Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",
         lcsc="C492404", assemble=False,
         size="1x5 header, 2.54mm pitch",
         desc="u-blox GPS: PPS TXD RXD GND VCC (VCC = Ten64 3V3)",
         pins={"1": "PPS_GPS", "2": "GPS_TXD", "3": "GPS_RXD",
               "4": "GND", "5": "3V3_T64"}),
    dict(ref="J5", lib="Connector_Generic:Conn_02x04_Odd_Even",
         value="UART_SWAP",
         footprint="Connector_PinHeader_2.54mm:PinHeader_2x04_P2.54mm_Vertical",
         lcsc="C492421", assemble=False,
         size="2x4 header, 2.54mm pitch",
         desc="NORM = jumpers on pins 1-2 + 3-4; SWAP = pins 5-6 + 7-8 (GPS TX/RX)",
         pins={"1": "T64_TXD", "2": "GPS_RXD",
               "3": "T64_RXD", "4": "GPS_TXD",
               "5": "T64_TXD", "6": "GPS_TXD",
               "7": "T64_RXD", "8": "GPS_RXD"}),
    dict(ref="J6", lib="Connector_Generic:Conn_01x02",
         value="12V_IN",
         footprint="Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
         lcsc="C158012", assemble=False,
         size="JST-XH 2-pin, 2.5mm pitch",
         desc="Front-panel 12V in (keyed JST-XH)",
         pins={"1": "+12V", "2": "GND"}),
    dict(ref="J7", lib="Connector_Generic:Conn_01x08",
         value="T64_AUX_GPIO",
         footprint="Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical",
         lcsc="C492407", assemble=False,
         size="1x8 header, 2.54mm pitch",
         desc="Spare Ten64 P6 signals: GPIO_B..G + UART0 CTS/RTS",
         pins={"1": "GPIO_B", "2": "GPIO_C", "3": "GPIO_D", "4": "GPIO_E",
               "5": "GPIO_F", "6": "GPIO_G", "7": "T64_CTS", "8": "T64_RTS"}),
    dict(ref="JP1", lib="Connector_Generic:Conn_01x02",
         value="EEPROM_WR_EN",
         footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
         lcsc="C492401", assemble=False,
         size="1x2 header, 2.54mm pitch",
         desc="Fit jumper to GND to allow EEPROM writes",
         pins={"1": "EEPROM_WP", "2": "GND"}),
    dict(ref="JP2", lib="Connector_Generic:Conn_01x02",
         value="BUCK_5V_LINK",
         footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
         lcsc="C492401", assemble=False,
         size="1x2 header, 2.54mm pitch",
         desc="Fit jumper ONLY when powering Pi from 12V buck (not USB)",
         pins={"1": "5V_BUCK", "2": "+5V"}),
    dict(ref="J8", lib="Connector_Generic:Conn_02x04_Odd_Even",
         value="CC1101_433MHZ",
         footprint="Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical",
         lcsc="", assemble=False,
         size="2x4 socket, 2.54mm pitch",
         desc="Socket for CC1101 module on Pi SPI1 (spidev1.0, "
              "dtoverlay=spi1-1cs,cs0_pin=16). Pinout matches the common "
              "D-SUN-style 8-pin CC1101 module.",
         pins={"1": "GND", "2": "+3V3",
               "3": "CC_GDO0", "4": "CC_CSN",
               "5": "CC_SCK", "6": "CC_MOSI",
               "7": "CC_MISO", "8": "CC_GDO2"}),
    dict(ref="C9", lib="Device:C_Small", value="100nF",
         footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663",
         assemble=True, desc="CC1101 socket supply decoupling",
         pins={"1": "+3V3", "2": "GND"}),
    # ---- ICs --------------------------------------------------------------
    dict(ref="U1", lib="Logic_LevelTranslator:TXS0108EPW",
         value="TXS0108EPWR",
         footprint="Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
         lcsc="C17206", assemble=True,
         desc="JTAG level shifter: A side 1.8V (Ten64), B side 3.3V (Pi)",
         pins={"1": "TCK_1V8", "3": "TMS_1V8", "4": "TDI_1V8",
               "5": "TDO_1V8", "6": "NRST_1V8",
               "7": NC, "8": NC, "9": NC,
               "20": "JTAG_TCK_B", "18": "JTAG_TMS_B", "17": "JTAG_TDI_B",
               "16": "JTAG_TDO_B", "15": "JTAG_NRST_B",
               "14": NC, "13": NC, "12": NC,
               "10": "JTAG_OE", "2": "1V8_VTREF", "19": "+3V3",
               "11": "GND"}),
    dict(ref="U2", lib="Memory_EEPROM:24LC32",
         value="M24C32-RMN6TP",
         footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
         lcsc="C79920", assemble=True,
         desc="HAT ID EEPROM, addr 0x50, WP pulled up (protected)",
         pins={"1": "GND", "2": "GND", "3": "GND", "4": "GND",
               "5": "ID_SD", "6": "ID_SC", "7": "EEPROM_WP", "8": "+3V3"}),
    dict(ref="U3", lib="Regulator_Switching:XL1509-5.0",
         value="XL1509-5.0E1",
         footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
         lcsc="C61063", assemble=True, side="B",
         desc="12V->5V 2A buck, 150kHz, fixed 5V",
         pins={"1": "VIN_P", "4": "GND",
               "5": "GND", "6": "GND", "7": "GND", "8": "GND",
               "2": "SW_NODE", "3": "5V_BUCK"}),
    # ---- power path -------------------------------------------------------
    dict(ref="D1", lib="Device:D_Schottky_Small", value="SS34",
         footprint="Diode_SMD:D_SMA", lcsc="C8678", assemble=True,
         desc="Reverse-polarity series diode, 12V input", side="B",
         pins={"2": "+12V", "1": "VIN_P"}),          # 2=A, 1=K
    dict(ref="D3", lib="Device:D_Schottky_Small", value="SS34",
         footprint="Diode_SMD:D_SMA", lcsc="C8678", assemble=True,
         desc="Buck catch diode", side="B",
         pins={"2": "GND", "1": "SW_NODE"}),
    dict(ref="L1", lib="Device:L_Small", value="33uH FXL0630-330-M",
         footprint="Inductor_SMD:L_7.3x7.3_H4.5", lcsc="C177245", assemble=True,
         desc="Buck inductor, >=1.5A Isat", side="B",
         pins={"1": "SW_NODE", "2": "5V_BUCK"}),
    dict(ref="C5", lib="Device:C_Small", value="10uF/25V",
         footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C15850",
         assemble=True, desc="Buck input bulk", side="B",
         pins={"1": "VIN_P", "2": "GND"}),
    dict(ref="C6", lib="Device:C_Small", value="100nF",
         footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663",
         assemble=True, desc="Buck input HF", side="B",
         pins={"1": "VIN_P", "2": "GND"}),
    dict(ref="C7", lib="Device:C_Polarized", value="220uF/10V-Ta",
         footprint="Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D_HandSolder",
         lcsc="C8024", assemble=True, side="B",
         desc="Buck output (tantalum 7343, low profile for underside)",
         pins={"1": "5V_BUCK", "2": "GND"}),
    dict(ref="C8", lib="Device:C_Small", value="22uF/25V",
         footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C45783",
         assemble=True, desc="Buck output MLCC", side="B",
         pins={"1": "5V_BUCK", "2": "GND"}),
    dict(ref="LED1", lib="Device:LED_Small", value="GREEN KT-0805G",
         footprint="LED_SMD:LED_0805_2012Metric", lcsc="C2297", assemble=True,
         desc="Pi 5V rail alive",
         pins={"2": "LED1_A", "1": "GND"}),          # 2=A, 1=K
    dict(ref="R11", lib="Device:R_Small", value="1k",
         footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C21190", assemble=True,
         desc="LED1 series", pins={"1": "+5V", "2": "LED1_A"}),
    dict(ref="LED2", lib="Device:LED_Small", value="YELLOW KT-0805Y",
         footprint="LED_SMD:LED_0805_2012Metric", lcsc="C2296", assemble=True,
         desc="Ten64 3V3 rail alive",
         pins={"2": "LED2_A", "1": "GND"}),
    dict(ref="R13", lib="Device:R_Small", value="1k",
         footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C21190", assemble=True,
         desc="LED2 series", pins={"1": "3V3_T64", "2": "LED2_A"}),
    # ---- series / pull resistors -----------------------------------------
    dict(ref="R1", lib="Device:R_Small", value="330",
         footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23138", assemble=True,
         desc="Power btn series", pins={"1": "PWR_BTN_PI", "2": "PWR_BTN_N"}),
    dict(ref="R2", lib="Device:R_Small", value="330",
         footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23138", assemble=True,
         desc="Reset btn series", pins={"1": "RST_BTN_PI", "2": "RST_BTN_N"}),
    dict(ref="R3", lib="Device:R_Small", value="330",
         footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23138", assemble=True,
         desc="Recovery btn series",
         pins={"1": "RCVY_BTN_PI", "2": "RCVY_BTN_N"}),
    dict(ref="R4", lib="Device:R_Small", value="330",
         footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23138", assemble=True,
         desc="Console Pi-TX series",
         pins={"1": "CON_TX_PI", "2": "CON_RXD_T64"}),
    dict(ref="R5", lib="Device:R_Small", value="330",
         footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23138", assemble=True,
         desc="Console Pi-RX series",
         pins={"1": "CON_RX_PI", "2": "CON_TXD_T64"}),
    dict(ref="R6", lib="Device:R_Small", value="10k",
         footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C25804",
         assemble=True, desc="TXS OE pull-down (JTAG idles Hi-Z)",
         pins={"1": "JTAG_OE", "2": "GND"}),
    dict(ref="R7", lib="Device:R_Small", value="3.9k",
         footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23018",
         assemble=True, desc="ID_SD pull-up (HAT spec)",
         pins={"1": "+3V3", "2": "ID_SD"}),
    dict(ref="R8", lib="Device:R_Small", value="3.9k",
         footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23018",
         assemble=True, desc="ID_SC pull-up (HAT spec)",
         pins={"1": "+3V3", "2": "ID_SC"}),
    dict(ref="R9", lib="Device:R_Small", value="1k",
         footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C21190", assemble=True,
         desc="EEPROM WP pull-up (HAT spec: protected by default)",
         pins={"1": "+3V3", "2": "EEPROM_WP"}),
    dict(ref="R10", lib="Device:R_Small", value="100",
         footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C22775", assemble=True,
         desc="PPS series (edge damping into Ten64 GPIO_A)",
         pins={"1": "PPS_GPS", "2": "PPS_T64"}),
    dict(ref="JP3", lib="Connector_Generic:Conn_01x02",
         value="PPS_TO_PI",
         footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
         lcsc="C492401", assemble=False,
         size="1x2 header, 2.54mm pitch",
         desc="Fit jumper to feed GPS PPS to Pi GPIO26 (pps-gpio on the Pi)",
         pins={"1": "PPS_GPS", "2": "PPS_TAP"}),
    # ---- decoupling -------------------------------------------------------
    dict(ref="C1", lib="Device:C_Small", value="100nF",
         footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663",
         assemble=True, desc="U1 VCCA (1.8V)",
         pins={"1": "1V8_VTREF", "2": "GND"}),
    dict(ref="C2", lib="Device:C_Small", value="100nF",
         footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663",
         assemble=True, desc="U1 VCCB",
         pins={"1": "+3V3", "2": "GND"}),
    dict(ref="C3", lib="Device:C_Small", value="1uF",
         footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C15849",
         assemble=True, desc="U1 VCCB bulk",
         pins={"1": "+3V3", "2": "GND"}),
    dict(ref="C4", lib="Device:C_Small", value="100nF",
         footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663",
         assemble=True, desc="U2 decoupling",
         pins={"1": "+3V3", "2": "GND"}),
    # ---- test points ------------------------------------------------------
    dict(ref="TP1", lib="Connector:TestPoint", value="GND",
         footprint="TestPoint:TestPoint_THTPad_1.5x1.5mm_Drill0.7mm",
         lcsc="", assemble=False, desc="", pins={"1": "GND"}),
    dict(ref="TP2", lib="Connector:TestPoint", value="3V3_T64",
         footprint="TestPoint:TestPoint_THTPad_1.5x1.5mm_Drill0.7mm",
         lcsc="", assemble=False, desc="", pins={"1": "3V3_T64"}),
]

# Global-label direction (shape) at specific endpoints; anything not
# listed renders as "passive". Direction = signal flow at that pin from
# the local device's perspective (for connectors: the device behind it).
LABEL_SHAPES = {
    # J1 -- Raspberry Pi
    ("J1", "3"): "bidirectional", ("J1", "5"): "bidirectional",
    ("J1", "8"): "output", ("J1", "10"): "input",
    ("J1", "11"): "output", ("J1", "13"): "output", ("J1", "15"): "output",
    ("J1", "16"): "output",
    ("J1", "18"): "output", ("J1", "19"): "output", ("J1", "21"): "input",
    ("J1", "22"): "output", ("J1", "23"): "output",
    ("J1", "27"): "bidirectional", ("J1", "28"): "bidirectional",
    ("J1", "29"): "bidirectional", ("J1", "31"): "bidirectional",
    ("J1", "32"): "input", ("J1", "33"): "input",
    ("J1", "35"): "input", ("J1", "36"): "output", ("J1", "37"): "input",
    ("J1", "38"): "output", ("J1", "40"): "output",
    # J2 -- Ten64 behind the ribbon
    ("J2", "3"): "input", ("J2", "9"): "output",
    ("J2", "4"): "input", ("J2", "6"): "input", ("J2", "24"): "input",
    ("J2", "5"): "output", ("J2", "7"): "input",
    ("J2", "11"): "output", ("J2", "13"): "input",
    ("J2", "8"): "bidirectional", ("J2", "10"): "bidirectional",
    ("J2", "12"): "bidirectional", ("J2", "14"): "bidirectional",
    ("J2", "17"): "input",
    ("J2", "18"): "bidirectional", ("J2", "19"): "bidirectional",
    ("J2", "20"): "bidirectional", ("J2", "21"): "bidirectional",
    ("J2", "22"): "bidirectional", ("J2", "23"): "bidirectional",
    # J3 -- LS1088A JTAG target
    ("J3", "2"): "input", ("J3", "4"): "input", ("J3", "6"): "output",
    ("J3", "8"): "input", ("J3", "10"): "input",
    # J4 -- GPS module
    ("J4", "1"): "output", ("J4", "2"): "output", ("J4", "3"): "input",
    # J5 -- UART swap block (flow through the jumpers)
    ("J5", "1"): "input", ("J5", "5"): "input",
    ("J5", "2"): "output", ("J5", "8"): "output",
    ("J5", "4"): "input", ("J5", "6"): "input",
    ("J5", "3"): "output", ("J5", "7"): "output",
    # J7 -- aux GPIO breakout
    ("J7", "1"): "bidirectional", ("J7", "2"): "bidirectional",
    ("J7", "3"): "bidirectional", ("J7", "4"): "bidirectional",
    ("J7", "5"): "bidirectional", ("J7", "6"): "bidirectional",
    ("J7", "7"): "bidirectional", ("J7", "8"): "bidirectional",
    # J8 -- CC1101 module
    ("J8", "3"): "output", ("J8", "4"): "input", ("J8", "5"): "input",
    ("J8", "6"): "input", ("J8", "7"): "output", ("J8", "8"): "output",
    # U1 -- TXS0108E, flow-correct per channel
    ("U1", "1"): "output", ("U1", "3"): "output", ("U1", "4"): "output",
    ("U1", "5"): "input", ("U1", "6"): "output",
    ("U1", "20"): "input", ("U1", "18"): "input", ("U1", "17"): "input",
    ("U1", "16"): "output", ("U1", "15"): "input", ("U1", "10"): "input",
    # U2 -- EEPROM
    ("U2", "5"): "bidirectional", ("U2", "6"): "input", ("U2", "7"): "input",
    # U3 -- buck
    ("U3", "2"): "output", ("U3", "3"): "input",
}

# Nets that need a PWR_FLAG (power_in pins present but no power_out driver,
# or nets represented by power symbols which are themselves power_in).
PWR_FLAG_NETS = ["GND", "+3V3", "+5V", "1V8_VTREF", "VIN_P"]

# Nets represented by power symbols rather than global labels.
POWER_SYMBOL_NETS = {"GND": "power:GND", "+3V3": "power:+3V3",
                     "+5V": "power:+5V"}


def all_nets() -> dict[str, list[tuple[str, str]]]:
    """net name -> [(ref, pin), ...]"""
    nets: dict[str, list[tuple[str, str]]] = {}
    for comp in COMPONENTS:
        for pin, net in comp["pins"].items():
            if net == NC:
                continue
            nets.setdefault(net, []).append((comp["ref"], pin))
    return nets


if __name__ == "__main__":
    nets = all_nets()
    print(f"{len(COMPONENTS)} components, {len(nets)} nets")
    for net, pins in sorted(nets.items()):
        print(f"  {net:<14} {' '.join(f'{r}.{p}' for r, p in pins)}")
    singles = [n for n, p in nets.items() if len(p) < 2]
    if singles:
        print("SINGLE-PIN NETS:", singles)
