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
from netlist import (COMPONENTS, LABEL_SHAPES, NC,
                     POWER_SYMBOL_NETS, PWR_FLAG_NETS)

PROJECT = "rpi-bonnet-ten64"
ROOT_UUID = "0e63a1b2-9f30-4a55-8f10-ten64bonnet0".replace("ten64bonnet0", "b0a2c4d6e8f0")
NS = uuid.UUID("12345678-1234-5678-1234-567812345678")

STUB = 3.81  # wire stub length from pin to label/power symbol

# Absolute text-position overrides where the default rule collides with
# neighbouring labels (found by render review).
TEXT_OVERRIDES = {}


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
    "R7": (232, 115, 0), "R8": (248, 115, 0), "R9": (264, 115, 0),
    "JP1": (252, 140, 0),
    # decoupling row
    "C1": (150, 90, 0), "C2": (165, 90, 0), "C3": (180, 90, 0),
    "C4": (200, 90, 0),
    # series resistors
    "R1": (85, 195, 0), "R2": (99, 195, 0), "R3": (113, 195, 0),
    "R4": (127, 195, 0), "R5": (141, 195, 0), "R6": (155, 195, 0),
    # buck converter chain
    "J6": (55, 225, 0),
    "D1": (80, 222.54, 180),          # anode left (+12V), cathode right
    "C5": (88, 240, 0), "C6": (104, 240, 0),
    "U3": (130, 225, 0),
    "D3": (155, 245, 0),              # K left = SW_NODE, A right = GND
    "L1": (160, 220, 0),              # vertical: 1 top SW_NODE, 2 bot 5V_BUCK
    "C7": (176, 240, 0), "C8": (202, 240, 0),
    "JP2": (224, 225, 0),
    "R11": (230, 240, 0), "LED1": (243, 255, 0),
    "R13": (260, 240, 0), "LED2": (280, 255, 0),
    # GPS / UART swap / aux
    "J4": (310, 60, 0),
    "J8": (352, 60, 0),
    "C9": (352, 85, 0),
    "J5": (310, 95, 0),
    "J7": (310, 135, 0),
    "JP3": (310, 175, 0), "R10": (341, 175, 0),
    # test points
    "TP1": (355, 220, 0), "TP2": (385, 220, 0),
}

def snap(v: float) -> float:
    return round(round(v / 1.27) * 1.27, 4)


PLACE = {ref: (snap(x), snap(y), rot) for ref, (x, y, rot) in PLACE.items()}

FLAG_AREA = [(snap(55 + 12 * i), snap(266)) for i in range(len(PWR_FLAG_NETS))]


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


def prop(name, value, x, y, hide=True, rot=0, justify=None):
    j = f" (justify {justify})" if justify else ""
    vis = "(hide yes)" if hide else ""
    eff = f"(effects (font (size 1.27 1.27)){j} {vis})"
    return (f'\t\t(property "{name}" "{value}" (at {fmt(x)} {fmt(y)} {rot}) '
            f'{eff})')


def symbol_instance(out, ref, lib_id, value, footprint, place, extra_props,
                    pins, dnp=False, in_bom=True, u=None, bbox=None,
                    text_spec=None):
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
    if text_spec is None:
        out.add(prop("Reference", ref, x, ref_y, hide=ref.startswith("#")))
        out.add(prop("Value", value, x, val_y,
                     hide=ref.startswith("#PWR") or ref.startswith("#FLG")))
    else:
        rspec = text_spec.get("ref")
        if rspec is None:
            out.add(prop("Reference", ref, x, y, hide=True))
        else:
            rx, ry, rj = rspec
            out.add(prop("Reference", ref, rx, ry, hide=False, justify=rj))
        vspec = text_spec.get("val")
        if vspec is None:
            out.add(prop("Value", value, x, y, hide=True))
        else:
            vx, vy, vj = vspec[:3]
            vrot = vspec[3] if len(vspec) > 3 else 0
            out.add(prop("Value", value, vx, vy, hide=False, justify=vj,
                         rot=vrot))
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


def global_label(out, net, x, y, rot, key, shape="passive"):
    justify = {0: "left", 180: "right", 90: "left", 270: "right"}[rot]
    out.add(f'\t(global_label "{net}"')
    out.add(f'\t\t(shape {shape})')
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
    text_spec = None
    if lib_id != "power:PWR_FLAG":
        natural = (0, -1) if net in ("+3V3", "+5V") else (0, 1)
        gx, gy = rot_vec(natural[0], natural[1], rot)
        # property text inherits the symbol rotation -> counter-rotate.
        # (for 180 the naive compensation renders upside-down; 0 is right)
        crot = 0 if rot == 180 else (360 - rot) % 360
        if abs(gx) > 0.5:          # sideways glyph: text past the tip
            vx = x + gx * 5.3
            vj = "left" if gx > 0 else "right"
            text_spec = {"ref": None, "val": (vx, y, vj, crot)}
        elif gy > 0.5:             # glyph points down: text below
            text_spec = {"ref": None, "val": (x, y + 5.3, None, crot)}
        else:                      # glyph points up: text above
            text_spec = {"ref": None, "val": (x, y - 5.3, None, crot)}
    symbol_instance(out, ref, lib_id, net, "", (x, y, rot), [], ["1"],
                    in_bom=False, u=uid("pwrsym", key),
                    text_spec=text_spec)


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
    out.add('\t\t(comment 1 "Replaces the discrete BMC/GPS harness - see the reference/ directory")')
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
        pin_pts = [pin_abs(place, p) for p in pins]
        pin_ys = [pt[1] for pt in pin_pts]
        bbox = (min(pin_ys), max(pin_ys))
        x0, y0 = place[0], place[1]
        lib = comp["lib"]
        dirs = [pin_away_dir(place, p) for p in pins]
        vertical2 = (len(pins) == 2
                     and all(abs(d[0]) < 0.1 for d in dirs))
        horizontal2 = (len(pins) == 2
                       and all(abs(d[1]) < 0.1 for d in dirs))
        if lib == "Connector:TestPoint":
            text_spec = {"ref": (x0, y0 - 6.35, None), "val": None}
        elif lib.startswith("Connector_Generic:"):
            text_spec = {"ref": (x0, bbox[0] - 2.54, None),
                         "val": (x0, bbox[1] + 3.81, None)}
        elif vertical2:
            text_spec = {"ref": (x0 - 2.8, y0, "right"),
                         "val": (x0 + 2.8, y0, "left")}
        elif horizontal2:
            text_spec = {"ref": (x0, y0 - 2.9, None),
                         "val": (x0, y0 + 2.9, None)}
        else:                      # ICs
            # anchor at the top-right corner of the body, offset right of
            # the supply-rail stubs/glyphs when the chip has top pins
            has_top = any(d[1] < -0.1 for d in dirs)
            if has_top:
                text_spec = {"ref": (x0 + 13, bbox[0] - 5.04, None),
                             "val": (x0 + 13, bbox[0] - 2.5, None)}
            else:
                # no top pins: hanging labels from parts above collide
                # with floating text, so anchor below-right instead
                text_spec = {"ref": (x0 + 4.5, bbox[1] + 3.5, "left"),
                             "val": (x0 + 4.5, bbox[1] + 6.1, "left")}
        ovr = TEXT_OVERRIDES.get(ref, {})
        if "val" in ovr and text_spec.get("val"):
            text_spec["val"] = ovr["val"]
        symbol_instance(out, ref, comp["lib"], comp["value"],
                        comp["footprint"], place, extra,
                        sorted({p["number"] for p in pins}, key=lambda n: (len(n), n)),
                        dnp=comp.get("dnp", False), bbox=bbox,
                        text_spec=text_spec)
        if comp.get("size"):
            sx_, sy_ = ovr.get("note", (x0, bbox[1] + 7.1))
            out.add(f'\t(text "{comp["size"]}"')
            out.add('\t\t(exclude_from_sim no)')
            out.add(f'\t\t(at {fmt(sx_)} {fmt(sy_)} 0)')
            out.add('\t\t(effects (font (size 1.27 1.27) (italic yes)) '
                    '(justify bottom))')
            out.add(f'\t\t(uuid "{uid("sizenote", ref)}")')
            out.add('\t)')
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
                natural = (0, -1) if net in ("+3V3", "+5V") else (0, 1)
                srot = 0
                for cand in (0, 90, 180, 270):
                    gx, gy = rot_vec(natural[0], natural[1], cand)
                    if abs(gx - ddx) < 0.1 and abs(gy - ddy) < 0.1:
                        srot = cand
                        break
                power_symbol(out, net, POWER_SYMBOL_NETS[net], ex, ey, key,
                             rot=srot)
            else:
                if abs(ddx) >= abs(ddy):
                    rot = 0 if ddx > 0 else 180
                else:
                    rot = 270 if ddy > 0 else 90
                shape = LABEL_SHAPES.get((ref, pin["number"]), "passive")
                global_label(out, net, ex, ey, rot, key, shape=shape)

    # handle stacked duplicate pins of XL1509 (5/6/7/8 same spot): the pins
    # exist in the symbol; only pin 5 got a wire above. Give 6,7,8 nothing —
    # they are stacked on 5 and connect implicitly.

    # ---- PWR_FLAGs --------------------------------------------------------
    for net, (fx, fy) in zip(PWR_FLAG_NETS, FLAG_AREA):
        key = f"flag.{net}"
        power_symbol(out, "PWR_FLAG", "power:PWR_FLAG", fx, fy, key)
        wire(out, fx, fy, fx, fy + 2.54, key)
        if net in POWER_SYMBOL_NETS:
            # rails point down, away from the flag, so their text clears it
            srot = 180 if net in ("+3V3", "+5V") else 0
            power_symbol(out, net, POWER_SYMBOL_NETS[net], fx, fy + 2.54,
                         key + ".sym", rot=srot)
        else:
            global_label(out, net, fx, fy + 2.54, 270, key)

    # ---- annotations ------------------------------------------------------
    notes = [
        (52, 258.5, "ERC power flags"),
        (300, 112, "J5 NORM: jumpers on pins 1-2 + 3-4\\nJ5 SWAP: jumpers on pins 5-6 + 7-8"),
        (325, 38, "J8: CC1101 433MHz module on Pi SPI1\\n(spidev1.0, cs0_pin=16)"),
        (300, 195, "JP3: fit jumper to feed\\nGPS PPS to Pi GPIO26"),
        (100, 259, "JP2: fit ONLY when the 12V buck powers the Pi\\n(never together with USB power)"),
        (225, 98.5, "HAT ID EEPROM: addr 0x50, WP high = protected;\\njumper JP1 to write"),
        (140, 19, "TXS0108E: VCCA = 1.8V from J3 VTREF (LOW side).\\nVCCB = Pi 3V3."),
        (45, 120, "J1 solders onto the Pi Zero W\\n40-pin header from above"),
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
