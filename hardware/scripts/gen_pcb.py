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
    # top side ------------------------------------------------------------
    "J2": (122.0, 101.6, 90),     # 1.27mm 2x13; odd row y=101.6, even 100.33
    "J3": (149.5, 92.6, 90),      # 1.27mm JTAG, south band next to U1
    "J4": (162.3, 81.2, 0),       # GPS 1x5 down the right edge
    "J5": (149.0, 80.3, 0),       # UART swap 2x4
    "J6": (105.2, 89.4, 0),       # 12V XH, bottom-left
    "J7": (120.0, 94.2, 90),      # spare Ten64 GPIO 1x8
    "J8": (117.6, 76.85, 90),     # CC1101 socket, north strip
    "JP1": (104.9, 80.7, 0),      # EEPROM write-enable
    "JP2": (108.9, 80.7, 0),      # buck 5V link (near J1 pins 2/4)
    "JP3": (113.0, 92.0, 0),      # GPS PPS -> Pi GPIO26
    "U1": (131.0, 84.3, 0),       # TXS0108E
    "U2": (140.5, 82.0, 0),       # EEPROM
    "C1": (124.9, 84.0, 90),
    "C2": (128.6, 79.8, 0),
    "C3": (131.8, 79.8, 0),
    "C4": (134.9, 79.8, 0),
    "C9": (114.9, 79.9, 90),
    "R1": (112.0, 88.3, 90),
    "R2": (114.0, 88.3, 90),
    "R3": (116.0, 88.3, 90),
    "R4": (118.0, 88.3, 90),
    "R5": (120.0, 88.3, 90),
    "R6": (122.0, 88.3, 90),
    "R7": (139.6, 86.0, 0),
    "R8": (143.0, 86.0, 0),
    "R9": (146.0, 88.15, 90),
    "R10": (158.2, 88.0, 90),
    "R11": (101.9, 80.7, 90),
    "LED1": (101.9, 84.3, 90),
    "R13": (158.2, 92.8, 90),
    "LED2": (156.6, 97.1, 0),
    "TP1": (125.9, 88.3, 0),
    "TP2": (163.3, 78.0, 0),
    # back side (12V buck) --------------------------------------------------
    "D1": (104.5, 86.2, 0, "B"),
    "C5": (111.2, 84.8, 90, "B"),
    "C6": (113.5, 84.8, 90, "B"),
    "U3": (118.3, 83.3, 0, "B"),
    "D3": (128.2, 83.5, 90, "B"),
    "L1": (134.5, 83.5, 0, "B"),
    "C7": (133.0, 90.3, 0, "B"),
    "C8": (140.9, 83.5, 90, "B"),
}

TRACK_DEFAULT_W = 0.3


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
