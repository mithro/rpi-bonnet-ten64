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
    # bottom edge: both Ten64 ribbons side by side ---------------------------
    "J2": (122.0, 101.6, 90),     # P6 ribbon, 1.27mm
    "J3": (143.5, 101.6, 90),     # JTAG ribbon, 1.27mm, right of J2
    # right edge: GPS column -------------------------------------------------
    "J4": (162.3, 81.2, 0),       # GPS 1x5 down the right edge
    "J5": (152.2, 88.5, 0),       # UART swap
    "R10": (157.9, 84.5, 90),     # PPS series
    "JP3": (152.5, 100.33, 0),     # GPS PPS -> Pi GPIO26
    "R13": (157.6, 95.1, 90), "LED2": (157.6, 91.7, 90),
    # left edge: the whole 12V power section ---------------------------------
    "JP2": (112.5, 78.6, 0),      # buck->Pi 5V link under J1 pins 2/4
    "C8": (115.5, 78.4, 90),      # 5V output MLCC beside JP2
    "C7": (105.1, 79.6, 0),       # 5V output tantalum
    "U3": (106.5, 86.6, 0),       # XL1509
    "C5": (112.1, 86.4, 90),      # VIN bulk
    "C6": (114.4, 86.4, 90),      # VIN HF
    "D3": (107.8, 91.8, 0),       # catch diode on the SW node
    "L1": (116.4, 92.2, 0),       # buck inductor
    "D1": (105.9, 101.9, 0),      # 12V reverse protection
    "J6": (112.7, 100.33, 0),       # 12V XH input, bottom-left
    "R11": (101.3, 84.0, 270), "LED1": (101.3, 87.4, 90),   # 5V LED
    # centre: JTAG shifter + EEPROM + CC1101 ---------------------------------
    "U1": (142.8, 94.6, 90),
    "C1": (138.4, 96.5, 90),
    "C2": (134.9, 78.6, 270),
    "C3": (144.0, 77.9, 0),
    "U2": (143.5, 82.3, 0),
    "C4": (146.4, 77.9, 90),
    "R7": (138.5, 81.0, 270),
    "R8": (136.6, 81.0, 270),
    "R9": (148.45, 84.5, 90),
    "JP1": (148.5, 88.9, 0),
    "J8": (149.01, 77.31, 90),
    "C9": (150.3, 83.3, 270),
    # button/console resistors + spare-GPIO header ---------------------------
    "R1": (121.07, 86.0, 270),
    "R2": (123.77, 86.0, 270),
    "R3": (126.5, 86.0, 270),
    "R4": (116.9, 86.0, 270),
    "R5": (118.4, 86.0, 270),
    "R6": (148.0, 96.5, 270),
    "J7": (122.5, 96.3, 90),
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
# below-part references where a silk label sits above
REF_ABOVE["LED1"] = -2.0
REF_ABOVE["LED2"] = -2.0
REF_ABOVE["R13"] = -2.0
REF_ABOVE["C9"] = -1.6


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
