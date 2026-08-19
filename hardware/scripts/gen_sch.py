"""Generate rpi-bonnet-ten64.kicad_sch from netlist.py.

Layout strategy: every symbol pin gets a short wire stub and either a
global label (signal nets), a power symbol (GND/+3V3/+5V), or a
no-connect marker. Connectivity therefore lives entirely in net names,
which lets check_netlist.py verify the exported netlist against
netlist.py exactly.

Run:  uv run --with sexpdata python gen_sch.py
"""

from __future__ import annotations

import math
import uuid

import kicad_lib as K
from netlist import COMPONENTS, NC, POWER_SYMBOL_NETS, PWR_FLAG_NETS

PROJECT = "rpi-bonnet-ten64"
ROOT_UUID = "0e63a1b2-9f30-4a55-8f10-ten64bonnet0".replace("ten64bonnet0", "b0a2c4d6e8f0")
NS = uuid.UUID("12345678-1234-5678-1234-567812345678")

STUB = 3.81  # wire stub length from pin to label/power symbol


def uid(*parts: str) -> str:
    return str(uuid.uuid5(NS, "/".join(parts)))


# ---------------------------------------------------------------------------
# Placement: ref -> (x, y, rotation)
PLACE = {
    # left column: the two big headers
    "J1": (45, 150, 0),
    "J2": (110, 60, 0),
    # JTAG domain
    "U1": (190, 55, 0),
    "J3": (250, 55, 0),
    # EEPROM
    "U2": (190, 120, 0),
    "R7": (232, 115, 0), "R8": (242, 115, 0), "R9": (252, 115, 0),
    "JP1": (252, 140, 0),
    # decoupling row
    "C1": (150, 90, 0), "C2": (160, 90, 0), "C3": (170, 90, 0),
    "C4": (180, 90, 0),
    # series resistors
    "R1": (85, 195, 0), "R2": (95, 195, 0), "R3": (105, 195, 0),
    "R4": (115, 195, 0), "R5": (125, 195, 0), "R6": (135, 195, 0),
    # buck converter chain
    "J6": (55, 225, 0),
    "D1": (80, 222.54, 180),          # anode left (+12V), cathode right
    "C5": (95, 240, 0), "C6": (105, 240, 0),
    "U3": (130, 225, 0),
    "D3": (155, 245, 0),              # K left = SW_NODE, A right = GND
    "L1": (160, 220, 0),              # vertical: 1 top SW_NODE, 2 bot 5V_BUCK
    "C7": (175, 240, 0), "C8": (185, 240, 0),
    "JP2": (215, 225, 0),
    "R11": (230, 240, 0), "LED1": (243, 255, 0),
    "R13": (260, 240, 0), "LED2": (273, 255, 0),
    # GPS / UART swap / aux
    "J4": (310, 60, 0),
    "J8": (352, 60, 0),
    "C9": (352, 85, 0),
    "J5": (310, 95, 0),
    "J7": (310, 135, 0),
    "R10": (310, 175, 0), "R12": (322, 175, 0),
    # test points
    "TP1": (355, 220, 0),
    "TP4": (385, 220, 0), "TP5": (395, 220, 0), "TP6": (405, 220, 0),
}

def snap(v: float) -> float:
    return round(round(v / 1.27) * 1.27, 4)


PLACE = {ref: (snap(x), snap(y), rot) for ref, (x, y, rot) in PLACE.items()}

FLAG_AREA = [(snap(340 + 12 * i), snap(265)) for i in range(len(PWR_FLAG_NETS))]


def rot_vec(dx: float, dy: float, theta: float) -> tuple[float, float]:
    """Rotate a schematic-space vector by symbol rotation theta."""
    c = math.cos(math.radians(theta))
    s = math.sin(math.radians(theta))
    return (round(dx * c + dy * s, 4), round(dy * c - dx * s, 4))


def pin_abs(place, pin) -> tuple[float, float]:
    x, y, theta = place
    dx, dy = rot_vec(pin["x"], -pin["y"], theta)
    return (round(x + dx, 4), round(y + dy, 4))


def pin_away_dir(place, pin) -> tuple[float, float]:
    """Unit vector (schematic space) pointing away from the symbol body."""
    theta = place[2]
    a = math.radians(pin["angle"])
    # symbol space: (cos a, sin a) points toward body; schematic flips y
    dx, dy = -math.cos(a), math.sin(a)
    return rot_vec(dx, dy, theta)


def fmt(v: float) -> str:
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return s if s != "-0" else "0"


class Out:
    def __init__(self):
        self.parts: list[str] = []

    def add(self, s: str):
        self.parts.append(s)

    def text(self) -> str:
        return "\n".join(self.parts)


def prop(name, value, x, y, hide=True, rot=0):
    eff = "(effects (font (size 1.27 1.27)) (hide yes))" if hide else \
          "(effects (font (size 1.27 1.27)))"
    return (f'\t\t(property "{name}" "{value}" (at {fmt(x)} {fmt(y)} {rot}) '
            f'{eff})')


def symbol_instance(out, ref, lib_id, value, footprint, place, extra_props,
                    pins, dnp=False, in_bom=True, u=None, bbox=None):
    x, y, theta = place
    out.add(f'\t(symbol')
    out.add(f'\t\t(lib_id "{lib_id}")')
    out.add(f'\t\t(at {fmt(x)} {fmt(y)} {theta})')
    out.add(f'\t\t(unit 1)')
    out.add(f'\t\t(exclude_from_sim no)')
    out.add(f'\t\t(in_bom {"yes" if in_bom else "no"})')
    out.add(f'\t\t(on_board yes)')
    out.add(f'\t\t(dnp {"yes" if dnp else "no"})')
    out.add(f'\t\t(uuid "{u or uid("sym", ref)}")')
    ref_y, val_y = y - 5.08, y + 5.08
    if bbox is not None:
        ref_y, val_y = bbox[0] - 2.54, bbox[1] + 2.54
    out.add(prop("Reference", ref, x, ref_y, hide=ref.startswith("#")))
    out.add(prop("Value", value, x, val_y,
                 hide=ref.startswith("#PWR") or ref.startswith("#FLG")))
    out.add(prop("Footprint", footprint, x, y))
    out.add(prop("Datasheet", "", x, y))
    out.add(prop("Description", "", x, y))
    for pname, pval in extra_props:
        out.add(prop(pname, pval, x, y))
    for pnum in pins:
        out.add(f'\t\t(pin "{pnum}" (uuid "{uid("pin", ref, pnum)}"))')
    out.add('\t\t(instances')
    out.add(f'\t\t\t(project "{PROJECT}"')
    out.add(f'\t\t\t\t(path "/{ROOT_UUID}" (reference "{ref}") (unit 1))')
    out.add('\t\t\t)')
    out.add('\t\t)')
    out.add('\t)')


def wire(out, x1, y1, x2, y2, key):
    out.add(f'\t(wire (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)}))'
            f' (stroke (width 0) (type default)) (uuid "{uid("wire", key)}"))')


def global_label(out, net, x, y, rot, key):
    justify = {0: "left", 180: "right", 90: "left", 270: "right"}[rot]
    out.add(f'\t(global_label "{net}"')
    out.add('\t\t(shape passive)')
    out.add(f'\t\t(at {fmt(x)} {fmt(y)} {rot})')
    out.add(f'\t\t(effects (font (size 1.27 1.27)) (justify {justify}))')
    out.add(f'\t\t(uuid "{uid("glabel", key)}")')
    out.add(f'\t\t(property "Intersheetrefs" "${{INTERSHEET_REFS}}" '
            f'(at {fmt(x)} {fmt(y)} 0) '
            f'(effects (font (size 1.27 1.27)) (hide yes)))')
    out.add('\t)')


_pwr_count = [0]


def power_symbol(out, net, lib_id, x, y, key, rot=0):
    _pwr_count[0] += 1
    prefix = "#FLG" if lib_id == "power:PWR_FLAG" else "#PWR"
    ref = f"{prefix}{_pwr_count[0]:03d}"
    symbol_instance(out, ref, lib_id, net, "", (x, y, rot), [], ["1"],
                    in_bom=False, u=uid("pwrsym", key))


def no_connect(out, x, y, key):
    out.add(f'\t(no_connect (at {fmt(x)} {fmt(y)}) (uuid "{uid("nc", key)}"))')


def main():
    out = Out()
    out.add("(kicad_sch")
    out.add("\t(version 20250114)")
    out.add('\t(generator "eeschema")')
    out.add('\t(generator_version "9.0")')
    out.add(f'\t(uuid "{ROOT_UUID}")')
    out.add('\t(paper "A3")')
    out.add('\t(title_block')
    out.add('\t\t(title "RPi Zero W bonnet for Traverse Ten64 BMC")')
    out.add('\t\t(date "2026-08-19")')
    out.add('\t\t(rev "0")')
    out.add('\t\t(comment 1 "Replaces the discrete BMC/GPS harness - see reference/ docs")')
    out.add('\t\t(comment 2 "JTAG A-side is 1.8V from J3 VTREF. Never tie 3V3_T64 to +3V3.")')
    out.add('\t)')

    # ---- lib_symbols ------------------------------------------------------
    lib_ids = sorted({c["lib"] for c in COMPONENTS}
                     | set(POWER_SYMBOL_NETS.values())
                     | {"power:PWR_FLAG"})
    out.add("\t(lib_symbols")
    resolved = {}
    for lib_id in lib_ids:
        libname, symname = lib_id.split(":")
        sym = K.resolve_symbol(libname, symname)
        resolved[lib_id] = sym
        sym2 = [sym[0], lib_id] + sym[2:]
        txt = K.dumps(sym2)
        out.add("\t\t" + txt)
    out.add("\t)")

    # ---- component instances ---------------------------------------------
    for comp in COMPONENTS:
        ref = comp["ref"]
        place = PLACE[ref]
        pins = K.symbol_pins(resolved[comp["lib"]])
        extra = [("LCSC", comp.get("lcsc", ""))]
        pin_ys = [pin_abs(place, p)[1] for p in pins]
        bbox = (min(pin_ys), max(pin_ys))
        symbol_instance(out, ref, comp["lib"], comp["value"],
                        comp["footprint"], place, extra,
                        sorted({p["number"] for p in pins}, key=lambda n: (len(n), n)),
                        dnp=comp.get("dnp", False), bbox=bbox)
        seen_pins = set()
        for pin in pins:
            if pin["number"] in seen_pins:
                continue  # stacked pins (XL1509 GND 5-8 share position)
            seen_pins.add(pin["number"])
            net = comp["pins"].get(pin["number"])
            if net is None:
                raise KeyError(f'{ref} pin {pin["number"]} missing in netlist')
            px, py = pin_abs(place, pin)
            if net == NC:
                no_connect(out, px, py, f"{ref}.{pin['number']}")
                continue
            ddx, ddy = pin_away_dir(place, pin)
            ex, ey = round(px + ddx * STUB, 4), round(py + ddy * STUB, 4)
            wire(out, px, py, ex, ey, f"{ref}.{pin['number']}")
            key = f"{ref}.{pin['number']}"
            if net in POWER_SYMBOL_NETS:
                power_symbol(out, net, POWER_SYMBOL_NETS[net], ex, ey, key)
            else:
                if abs(ddx) >= abs(ddy):
                    rot = 0 if ddx > 0 else 180
                else:
                    rot = 270 if ddy > 0 else 90
                global_label(out, net, ex, ey, rot, key)

    # handle stacked duplicate pins of XL1509 (5/6/7/8 same spot): the pins
    # exist in the symbol; only pin 5 got a wire above. Give 6,7,8 nothing —
    # they are stacked on 5 and connect implicitly.

    # ---- PWR_FLAGs --------------------------------------------------------
    for net, (fx, fy) in zip(PWR_FLAG_NETS, FLAG_AREA):
        key = f"flag.{net}"
        power_symbol(out, "PWR_FLAG", "power:PWR_FLAG", fx, fy, key)
        wire(out, fx, fy, fx, fy + 2.54, key)
        if net in POWER_SYMBOL_NETS:
            power_symbol(out, net, POWER_SYMBOL_NETS[net], fx, fy + 2.54,
                         key + ".sym")
        else:
            global_label(out, net, fx, fy + 2.54, 270, key)

    # ---- annotations ------------------------------------------------------
    notes = [
        (300, 115, "J5: jumper cols 1+2 = NORM, cols 3+4 = SWAP (GPS TX/RX)"),
        (340, 45, "J8: CC1101 433MHz module on Pi SPI1 (spidev1.0, cs0_pin=16)"),
        (205, 235, "JP2: fit ONLY when 12V buck powers the Pi (never with USB power)"),
        (240, 108, "HAT ID EEPROM: addr 0x50, WP high = protected; jumper JP1 to write"),
        (175, 35, "TXS0108E: VCCA=1.8V from J3 VTREF (LOW side). VCCB=Pi 3V3."),
        (45, 120, "J1 solders onto the Pi Zero W 40-pin header from above"),
    ]
    for (tx, ty, txt) in notes:
        out.add(f'\t(text "{txt}"')
        out.add('\t\t(exclude_from_sim no)')
        out.add(f'\t\t(at {fmt(tx)} {fmt(ty)} 0)')
        out.add('\t\t(effects (font (size 1.6 1.6)) (justify left bottom))')
        out.add(f'\t\t(uuid "{uid("note", txt[:20])}")')
        out.add('\t)')

    out.add('\t(sheet_instances (path "/" (page "1")))')
    out.add('\t(embedded_fonts no)')
    out.add(")")

    dest = "../rpi-bonnet-ten64.kicad_sch"
    with open(dest, "w") as f:
        f.write(out.text() + "\n")
    print(f"wrote {dest}: {len(out.text().splitlines())} lines")


if __name__ == "__main__":
    main()
