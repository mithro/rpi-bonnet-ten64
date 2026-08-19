"""Pull hand-edited footprint positions from the board back into
gen_pcb.py's PLACE table, so the generators stay the source of truth
after a manual placement pass in pcbnew.

Usage:
  1. Move parts in pcbnew, save the board.
  2. uv run --with sexpdata python sync_placement.py
  3. uv run --with sexpdata python check_placement.py
  4. re-run gen_route.py + gen_pcb.py as usual.

J1 is template-fixed and ignored. Do NOT flip parts to the other side
in pcbnew — change the side here in PLACE/netlist instead (the
generator owns the flip transform).
"""

from __future__ import annotations

import re
from pathlib import Path

import sexpdata
from sexpdata import Symbol

from netlist import COMPONENTS

PCB = Path("../rpi-bonnet-ten64.kicad_pcb")
GEN = Path("gen_pcb.py")


def board_positions():
    doc = sexpdata.loads(PCB.read_text())
    out = {}
    for item in doc:
        if not (isinstance(item, list) and item and item[0] == Symbol("footprint")):
            continue
        ref = None
        at = None
        layer = None
        for sub in item:
            if isinstance(sub, list) and sub:
                if sub[0] == Symbol("property") and len(sub) > 2 \
                        and sub[1] == "Reference":
                    ref = sub[2]
                elif sub[0] == Symbol("at") and at is None:
                    at = sub
                elif sub[0] == Symbol("layer") and layer is None:
                    layer = str(sub[1])
        if ref and at is not None:
            x = float(at[1])
            y = float(at[2])
            rot = float(at[3]) if len(at) > 3 else 0.0
            out[ref] = (x, y, rot, "B" if layer.startswith("B") else "F")
    return out


def main():
    pos = board_positions()
    refs = {c["ref"]: c for c in COMPONENTS}
    src = GEN.read_text()
    changed = []
    for ref, comp in refs.items():
        if ref == "J1" or ref not in pos:
            continue
        x, y, rot, side = pos[ref]
        want_side = comp.get("side", "F")
        if side != want_side:
            raise SystemExit(
                f"{ref}: board says side {side} but netlist says "
                f"{want_side} — do not flip parts in pcbnew, change the "
                f"side in netlist.py/PLACE instead.")
        rot_i = int(rot) if rot == int(rot) else rot
        entry = f'"{ref}": ({x}, {y}, {rot_i}, "B"),' if want_side == "B" \
            else f'"{ref}": ({x}, {y}, {rot_i}),'
        pat = re.compile(r'"%s": \([^)]*\)(, "B")?\s*,' % re.escape(ref))
        new_src, n = pat.subn(entry, src, count=1)
        if n != 1:
            raise SystemExit(f"could not find PLACE entry for {ref}")
        if new_src != src:
            changed.append(ref)
        src = new_src
    GEN.write_text(src)
    print(f"synced {len(changed)} moved parts: {', '.join(changed) or '(none)'}")


if __name__ == "__main__":
    main()
