"""Generate rpi-bonnet-ten64.kicad_pcb.

Keeps the official uHAT template's board outline, mounting holes and J1
(40-pin header, B.Cu) verbatim -- only J1's pad nets are remapped -- and
places all other footprints from the KiCAD 9 libraries with nets from
netlist.py. GND is poured on both layers; signal routing comes from
routing.py.

Run:  uv run --with sexpdata python gen_pcb.py
"""

from __future__ import annotations

import re
import uuid
from pathlib import Path

import kicad_lib as K
from netlist import COMPONENTS, NC

try:
    from routing import TRACKS, VIAS
except ImportError:  # stage 1: placement only
    TRACKS, VIAS = [], []
try:
    from silk import SILK_TEXTS
except ImportError:
    SILK_TEXTS = []

PROJECT = "rpi-bonnet-ten64"
NS = uuid.UUID("87654321-4321-8765-4321-876543218765")
TEMPLATE = Path("/snap/kicad/current/usr/share/kicad/template/"
                "RaspberryPi-uHAT/RaspberryPi-uHAT.kicad_pcb")
DEST = Path("../rpi-bonnet-ten64.kicad_pcb")

BOARD = dict(x0=100.0, y0=70.0, x1=165.0, y1=105.5)


def uid(*parts: str) -> str:
    return str(uuid.uuid5(NS, "/".join(parts)))


# ---------------------------------------------------------------------------
# Placement: ref -> (x, y, rot).  Template coords; board 100..165 x 70..100.
# J1 fixed by template at (108.37, 74.77, -90) on B.Cu.
PLACE = {
    # Ten64-facing connectors ----------------------------------------------
    "J2": (122.0, 101.6, 90),     # P6 ribbon, 1.27mm, bottom edge
    "J3": (132.5, 89.4, 90),      # JTAG 1.27mm, directly south of U1
    "J4": (162.3, 81.2, 0),       # GPS 1x5 down the right edge
    "J5": (152.2, 88.5, 0),       # UART swap, between J4 and J2
    "J6": (105.2, 89.4, 0),       # 12V XH, bottom-left
    "J7": (124.0, 96.3, 90),      # spare Ten64 GPIO, above J2
    "J8": (149.8, 77.7, 90),      # CC1101 socket, under J1's SPI pins
    "JP1": (147.3, 90.5, 0),      # EEPROM write-enable, below U2
    "JP2": (124.2, 78.7, 0),      # buck->Pi 5V link, end of buck chain
    "JP3": (152.5, 101.0, 0),     # GPS PPS -> Pi GPIO26, bottom right
    # ICs and their decoupling ---------------------------------------------
    "U1": (135.0, 81.5, 0),       # TXS0108E: B pins face J1's JTAG pins
    "C1": (128.9, 78.3, 90),      # U1 VCCA
    "C2": (140.6, 77.9, 0),       # U1 VCCB
    "C3": (144.0, 77.9, 0),
    "U2": (143.5, 82.3, 0),       # EEPROM under J1 pins 27/28
    "C4": (147.0, 77.9, 90),
    "R7": (140.3, 86.8, 0),       # ID pull-ups + WP pull-up below U2
    "R8": (143.8, 86.8, 0),
    "R9": (147.0, 86.8, 0),
    "C9": (152.0, 83.6, 90),      # CC1101 socket decoupling
    # 12V buck chain, west side, flowing J6 -> ... -> JP2 -------------------
    "D1": (104.3, 84.5, 0),
    "C5": (109.6, 84.5, 90),
    "C6": (111.6, 84.5, 90),
    "U3": (109.5, 79.3, 0),
    "D3": (114.4, 86.6, 90),
    "L1": (118.0, 78.9, 0),
    "C7": (121.2, 86.5, 0),
    "C8": (127.4, 86.5, 90),
    # button/console series resistors between J1 and J2 ---------------------
    "R1": (116.5, 91.7, 90),
    "R2": (118.5, 91.7, 90),
    "R3": (120.5, 91.7, 90),
    "R4": (122.5, 91.7, 90),
    "R5": (124.5, 91.7, 90),
    "R6": (130.3, 87.6, 90),      # TXS OE pull-down next to U1/J3 pocket
    # GPS PPS series + indicators + test points -----------------------------
    "R10": (159.6, 84.5, 90),
    "R11": (111.5, 95.5, 90), "LED1": (114.5, 95.5, 90),
    "R13": (157.6, 95.1, 90), "LED2": (157.6, 91.7, 90),
    "TP1": (128.9, 91.9, 0),
    "TP2": (144.8, 99.3, 0),
}

TRACK_DEFAULT_W = 0.3

# distance above the part centre for a horizontal reference label,
# applied to rotated passives whose lib ref position would collide
# with the neighbouring part in dense rows
REF_ABOVE = {}
for _r in ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10",
           "R11", "R13", "C1", "C2", "C3", "C4", "C5", "C6", "C8", "C9",
           "LED1", "LED2"]:
    REF_ABOVE[_r] = 1.6
REF_ABOVE["D3"] = 2.4
REF_ABOVE["D1"] = 2.1
REF_ABOVE["C7"] = 2.6
REF_ABOVE["L1"] = 3.0


# ---------------------------------------------------------------------------
def build_nets() -> dict[str, int]:
    nets = {"": 0}
    for comp in COMPONENTS:
        for net in comp["pins"].values():
            if net != NC and net not in nets:
                nets[net] = len(nets)
    return nets


def pad_net_for(ref: str, pad: str) -> str | None:
    comp = next(c for c in COMPONENTS if c["ref"] == ref)
    net = comp["pins"].get(pad)
    return None if net in (None, NC) else net


# --- footprint instantiation ----------------------------------------------
ANGLE_RE = re.compile(r"\(at\s+(-?[\d.]+)\s+(-?[\d.]+)(?:\s+(-?[\d.]+))?\)")


def _swap_layer_name(s: str) -> str:
    if s.startswith("F."):
        return "B." + s[2:]
    if s.startswith("B."):
        return "F." + s[2:]
    return s


def _flip_to_back(node):
    """Recursively mirror footprint geometry to the back side.

    KiCAD back-side footprints keep local coords but the loader applies
    an x-mirror before rotation (verified against the template's J1),
    so we negate local x everywhere and swap F.* <-> B.* layers.
    """
    from sexpdata import Symbol
    if not isinstance(node, list) or not node:
        return
    head = str(node[0]) if isinstance(node[0], Symbol) else None
    if head == "layer" and len(node) > 1 and isinstance(node[1], str):
        node[1] = _swap_layer_name(node[1])
        return
    if head == "layers":
        for i in range(1, len(node)):
            if isinstance(node[i], str):
                node[i] = _swap_layer_name(node[i])
        return
    if head in ("at", "start", "end", "center", "mid", "xy") and len(node) > 1:
        try:
            node[1] = -float(node[1])
            if node[1] == int(node[1]):
                node[1] = int(node[1])
        except (TypeError, ValueError):
            pass
        # fall through: no children
        return
    for item in node[1:]:
        _flip_to_back(item)


def _mirror_text_justify(item):
    """Mark a text item's effects as mirrored (for back-side text)."""
    from sexpdata import Symbol
    effects = None
    for it in item:
        if isinstance(it, list) and it and it[0] == Symbol("effects"):
            effects = it
    if effects is None:
        effects = [Symbol("effects")]
        item.append(effects)
    for it in effects:
        if isinstance(it, list) and it and it[0] == Symbol("justify"):
            if Symbol("mirror") not in it:
                it.append(Symbol("mirror"))
            return
    effects.append([Symbol("justify"), Symbol("mirror")])


def place_footprint(fp_id: str, ref: str, value: str, x, y, rot,
                    nets: dict[str, int], dnp=False, side="F") -> str:
    lib, name = fp_id.split(":")
    src = (K.FP_DIR / f"{lib}.pretty" / f"{name}.kicad_mod").read_text()
    import sexpdata
    from sexpdata import Symbol
    fp = sexpdata.loads(src)
    assert fp[0] == Symbol("footprint")
    fp[1] = fp_id
    if side == "B":
        for item in fp[2:]:
            _flip_to_back(item)

    # drop file-level metadata that only belongs in .kicad_mod
    skip_heads = {"version", "generator", "generator_version"}
    body = [i for i in fp[2:]
            if not (isinstance(i, list) and i and str(i[0]) in skip_heads)]

    def child(node, key):
        for it in node:
            if isinstance(it, list) and it and it[0] == Symbol(key):
                return it
        return None

    # insert placement after (layer ...)
    placed_at = [Symbol("at"), x, y, rot] if rot else [Symbol("at"), x, y]
    new_body = []
    inserted = False
    for item in body:
        new_body.append(item)
        if (not inserted and isinstance(item, list) and item
                and item[0] == Symbol("layer")):
            new_body.append(placed_at)
            new_body.append([Symbol("uuid"), uid("fp", ref)])
            inserted = True
    assert inserted, f"no layer in {fp_id}"

    def fix_angles(node):
        """Add footprint rotation to pad/text angles (KiCAD file quirk)."""
        at = child(node, "at")
        if at is not None and rot:
            cur = float(at[3]) if len(at) > 3 else 0.0
            newang = (cur + rot) % 360
            while len(at) > 3:
                at.pop()
            if newang:
                at.append(newang)

    result = [fp[0], fp[1]]
    for item in new_body:
        if not isinstance(item, list) or not item:
            result.append(item)
            continue
        head = str(item[0])
        if head == "property":
            pname = item[1]
            if pname == "Reference":
                item[2] = ref
                if ref in REF_ABOVE:
                    import math as _m
                    a = REF_ABOVE[ref]
                    th = _m.radians(rot)
                    # local coords that land at (0, -a) after rotation
                    dx = round(-(-a) * _m.sin(th), 3)
                    dy = round((-a) * _m.cos(th), 3)
                    at = child(item, "at")
                    at[1], at[2] = dx, dy
                    while len(at) > 3:
                        at.pop()
                    result.append(item)
                    continue
            elif pname == "Value":
                item[2] = value
            fix_angles(item)
            if side == "B":
                _mirror_text_justify(item)
        elif head in ("fp_text", "gr_text"):
            if len(item) > 2 and item[1] == Symbol("user") and item[2] == "${REFERENCE}":
                pass
            fix_angles(item)
            if side == "B":
                _mirror_text_justify(item)
        elif head == "pad":
            fix_angles(item)
            padnum = str(item[1])
            net = pad_net_for(ref, padnum) if padnum else None
            if net is not None:
                item.append([Symbol("net"), nets[net], net])
            item.append([Symbol("uuid"), uid("pad", ref, padnum or "mech")])
        result.append(item)

    # path/sheet linkage so update-from-schematic behaves
    result.append([Symbol("path"), f"/{uid('sympath', ref)}"])
    result.append([Symbol("sheetname"), "/"])
    result.append([Symbol("sheetfile"), f"{PROJECT}.kicad_sch"])
    if dnp:
        # keep on board; excluded from JLC BOM/CPL by export script
        pass
    return "\t" + sexpdata.dumps(result)


# --- template passthrough --------------------------------------------------
def template_blocks(text: str) -> dict[str, str]:
    """Extract balanced top-level blocks from the template file."""
    blocks = {"holes": [], "j1": None, "edge": [], "header": None}
    # split into top-level s-expr chunks
    depth = 0
    start = None
    chunks = []
    for i, ch in enumerate(text):
        if ch == "(":
            if depth == 1 and start is None:
                start = i
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 1 and start is not None:
                chunks.append(text[start:i + 1])
                start = None
    return chunks


def main():
    nets = build_nets()
    tpl = TEMPLATE.read_text()
    chunks = template_blocks(tpl)

    out = []
    out.append("(kicad_pcb")
    for ch in chunks:
        head = ch.split("(", 2)[1].split()[0].split(")")[0]
        if head in ("version", "generator", "generator_version", "general",
                    "layers", "setup"):
            if head == "setup":
                ch = ch.replace('(paper "A3")', '(paper "A3")')
            out.append("\t" + ch)
        elif head == "paper":
            out.append('\t(paper "A3")')
        elif head == "title_block":
            out.append('\t(title_block (title "RPi Zero W bonnet for '
                       'Traverse Ten64 BMC") (date "2026-08-19") (rev "0"))')
    # nets
    for net, num in sorted(nets.items(), key=lambda kv: kv[1]):
        out.append(f'\t(net {num} "{net}")')

    # template footprints: mounting holes verbatim; J1 with remapped nets
    for ch in chunks:
        if not ch.startswith("(footprint"):
            continue
        if "MountingHole" in ch:
            out.append("\t" + ch)
        elif "PinSocket_2x20" in ch:
            j1 = ch
            # strip template net assignments, then add ours per pad
            j1 = re.sub(r'\(net \d+ "[^"]*"\)\s*', "", j1)

            def add_net(m):
                padnum = m.group(1)
                net = pad_net_for("J1", padnum)
                if net is None:
                    return m.group(0)
                return (f'(pad "{padnum}" thru_hole {m.group(2)}\n'
                        f'\t\t\t(net {nets[net]} "{net}")')
            j1 = re.sub(r'\(pad "(\d+)" thru_hole (\w+)', add_net, j1)
            out.append("\t" + j1)

    # board outline: 65 x 35.5 rounded-rect (r=3). The bottom edge
    # overhangs the Pi by 5.5mm; holes and J1 stay in uHAT positions.
    def _edge(item):
        out.append(f'\t({item} (stroke (width 0.05) (type solid)) '
                   f'(layer "Edge.Cuts") '
                   f'(uuid "{uid("edge", item)}"))')
    x0, y0, x1, y1 = BOARD["x0"], BOARD["y0"], BOARD["x1"], BOARD["y1"]
    r = 3.0
    _edge(f'gr_line (start {x0+r} {y0}) (end {x1-r} {y0})')
    _edge(f'gr_arc (start {x1-r} {y0}) (mid {x1-0.879} {y0+0.879}) (end {x1} {y0+r})')
    _edge(f'gr_line (start {x1} {y0+r}) (end {x1} {y1-r})')
    _edge(f'gr_arc (start {x1} {y1-r}) (mid {x1-0.879} {y1-0.879}) (end {x1-r} {y1})')
    _edge(f'gr_line (start {x1-r} {y1}) (end {x0+r} {y1})')
    _edge(f'gr_arc (start {x0+r} {y1}) (mid {x0+0.879} {y1-0.879}) (end {x0} {y1-r})')
    _edge(f'gr_line (start {x0} {y1-r}) (end {x0} {y0+r})')
    _edge(f'gr_arc (start {x0} {y0+r}) (mid {x0+0.879} {y0+0.879}) (end {x0+r} {y0})')

    # our footprints
    for comp in COMPONENTS:
        ref = comp["ref"]
        if ref == "J1":
            continue
        place = PLACE[ref]
        x, y, rot = place[:3]
        side = place[3] if len(place) > 3 else "F"
        assert comp.get("side", "F") == side, f"{ref} side mismatch"
        out.append(place_footprint(comp["footprint"], ref, comp["value"],
                                   x, y, rot, nets, side=side,
                                   dnp=comp.get("dnp", False)))

    # tracks and vias from routing.py
    for tr in TRACKS:
        net, layer, width, pts = tr
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            out.append(
                f'\t(segment (start {ax} {ay}) (end {bx} {by}) '
                f'(width {width}) (layer "{layer}") (net {nets[net]}) '
                f'(uuid "{uid("seg", net, layer, str(ax), str(ay), str(bx), str(by))}"))')
    for net, (vx, vy) in VIAS:
        out.append(
            f'\t(via (at {vx} {vy}) (size 0.7) (drill 0.35) '
            f'(layers "F.Cu" "B.Cu") (net {nets[net]}) '
            f'(uuid "{uid("via", net, str(vx), str(vy))}"))')

    # silk text annotations
    for (txt, sx, sy, srot, size, layer) in SILK_TEXTS:
        just = ""
        out.append(
            f'\t(gr_text "{txt}" (at {sx} {sy} {srot}) (layer "{layer}") '
            f'(uuid "{uid("silk", txt, str(sx), str(sy))}") '
            f'(effects (font (size {size} {size}) (thickness {round(size*0.15,3)}))'
            f'{" (justify mirror)" if layer.startswith("B.") else ""}))')

    # GND zones both sides
    bx0, by0, bx1, by1 = (BOARD["x0"] - 0.5, BOARD["y0"] - 0.5,
                          BOARD["x1"] + 0.5, BOARD["y1"] + 0.5)
    for layer in ("F.Cu", "B.Cu"):
        out.append(f'''\t(zone (net {nets["GND"]}) (net_name "GND") (layer "{layer}")
\t\t(uuid "{uid("zone", layer)}") (hatch edge 0.5)
\t\t(connect_pads (clearance 0.3))
\t\t(min_thickness 0.25) (filled_areas_thickness no)
\t\t(fill yes (thermal_gap 0.4) (thermal_bridge_width 0.4))
\t\t(polygon (pts (xy {bx0} {by0}) (xy {bx1} {by0}) (xy {bx1} {by1}) (xy {bx0} {by1})))
\t)''')

    out.append('\t(embedded_fonts no)')
    out.append(")")
    DEST.write_text("\n".join(out) + "\n")
    print(f"wrote {DEST}: {len(out)} blocks, {len(nets)} nets")


if __name__ == "__main__":
    main()
