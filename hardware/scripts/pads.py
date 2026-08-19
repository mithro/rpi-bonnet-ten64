"""Global pad positions/sizes for every (ref, pad) on the board."""

from __future__ import annotations

import math

import sexpdata
from sexpdata import Symbol

import kicad_lib as K
from netlist import COMPONENTS, NC
from gen_pcb import PLACE


def rot_pt(x, y, theta):
    c, s = math.cos(math.radians(theta)), math.sin(math.radians(theta))
    return (x * c + y * s, -x * s + y * c)


def _fp_pads(fp_id):
    lib, name = fp_id.split(":")
    fp = sexpdata.loads(
        (K.FP_DIR / f"{lib}.pretty" / f"{name}.kicad_mod").read_text())
    pads = []
    for item in fp:
        if isinstance(item, list) and item and item[0] == Symbol("pad"):
            at = next(i for i in item if isinstance(i, list) and i
                      and i[0] == Symbol("at"))
            size = next(i for i in item if isinstance(i, list) and i
                        and i[0] == Symbol("size"))
            pads.append(dict(
                num=str(item[1]),
                tht=str(item[2]) in ("thru_hole", "np_thru_hole"),
                x=float(at[1]), y=float(at[2]),
                w=float(size[1]), h=float(size[2]),
                rot=float(at[3]) if len(at) > 3 else 0.0,
            ))
    return pads


def all_pads():
    """[{ref,pad,net,x,y,w,h,tht,side}] — global coords.

    w/h are the pad's bounding half-relevant sizes after rotation.
    """
    out = []
    # J1 from the template: odd row y=74.77, even row y=72.23
    j1 = next(c for c in COMPONENTS if c["ref"] == "J1")
    for n in range(1, 41):
        k = (n + 1) // 2
        x = 108.37 + 2.54 * (k - 1)
        y = 74.77 if n % 2 == 1 else 72.23
        net = j1["pins"][str(n)]
        out.append(dict(ref="J1", pad=str(n), net=None if net == NC else net,
                        x=x, y=y, w=1.7, h=1.7, tht=True, side="*"))
    for comp in COMPONENTS:
        ref = comp["ref"]
        if ref == "J1":
            continue
        place = PLACE[ref]
        px, py, rot = place[:3]
        side = place[3] if len(place) > 3 else "F"
        for pad in _fp_pads(comp["footprint"]):
            lx, ly = pad["x"], pad["y"]
            if side == "B":
                lx = -lx
            gx, gy = rot_pt(lx, ly, rot)
            tot = (pad["rot"] + rot) % 180
            w, h = (pad["h"], pad["w"]) if abs(tot - 90) < 1 else \
                   (pad["w"], pad["h"])
            net = comp["pins"].get(pad["num"])
            out.append(dict(
                ref=ref, pad=pad["num"],
                net=None if net in (None, NC) else net,
                x=round(px + gx, 4), y=round(py + gy, 4),
                w=w, h=h, tht=pad["tht"],
                side="*" if pad["tht"] else side))
    return out


if __name__ == "__main__":
    for p in all_pads():
        print(f'{p["ref"]:>4}.{p["pad"]:<3} {str(p["net"]):<14} '
              f'({p["x"]:7.2f},{p["y"]:6.2f}) {p["w"]:.2f}x{p["h"]:.2f} '
              f'{"TH" if p["tht"] else p["side"]}')
