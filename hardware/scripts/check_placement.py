"""Numeric placement checker: courtyard overlaps, board edge, mounting
holes, and back-side-part vs through-hole conflicts.

Run:  uv run --with sexpdata python check_placement.py
"""

from __future__ import annotations

import math

import sexpdata
from sexpdata import Symbol

import kicad_lib as K
from netlist import COMPONENTS
from gen_pcb import PLACE, BOARD

HOLES = [(103.5, 73.5), (161.5, 73.5), (103.5, 96.5), (161.5, 96.5)]
HOLE_R = 3.05          # keep courtyards this far from mounting hole centres
EDGE_MARGIN = 0.15
# J1 through-hole row (from template): pads plus margin, blocks both sides
J1_KEEPOUT = (107.37, 71.23, 157.63, 75.77)


def rot_pt(x, y, theta):
    c, s = math.cos(math.radians(theta)), math.sin(math.radians(theta))
    return (x * c + y * s, -x * s + y * c)


# effective courtyard overrides (footprint-local bbox) for parts whose
# real body is bigger than the generic footprint -- J2's IDC shroud.
CT_OVERRIDES = {
    "Connector_PinHeader_1.27mm:PinHeader_2x13_P1.27mm_Vertical":
        (-1.7, -2.7, 3.0, 17.9),
}


def fp_geometry(fp_id):
    lib, name = fp_id.split(":")
    fp = sexpdata.loads(
        (K.FP_DIR / f"{lib}.pretty" / f"{name}.kicad_mod").read_text())
    cxs, cys, pads, tht = [], [], [], False
    for item in fp:
        if not isinstance(item, list) or not item:
            continue
        if item[0] == Symbol("pad"):
            at = next(i for i in item if isinstance(i, list) and i
                      and i[0] == Symbol("at"))
            size = next(i for i in item if isinstance(i, list) and i
                        and i[0] == Symbol("size"))
            if str(item[2]) in ("thru_hole", "np_thru_hole"):
                tht = True
            pads.append((float(at[1]), float(at[2]),
                         float(size[1]), float(size[2])))
        elif item[0] in (Symbol("fp_line"), Symbol("fp_rect"),
                         Symbol("fp_poly"), Symbol("fp_circle"),
                         Symbol("fp_arc")):
            layer = next((i for i in item if isinstance(i, list) and i
                          and i[0] == Symbol("layer")), None)
            if layer and str(layer[1]).endswith("CrtYd"):
                for i in item:
                    if isinstance(i, list) and i and \
                            str(i[0]) in ("start", "end", "center", "mid"):
                        cxs.append(float(i[1]))
                        cys.append(float(i[2]))
                    if isinstance(i, list) and i and i[0] == Symbol("pts"):
                        for xy in i[1:]:
                            if isinstance(xy, list) and xy[0] == Symbol("xy"):
                                cxs.append(float(xy[1]))
                                cys.append(float(xy[2]))
    crt = (min(cxs), min(cys), max(cxs), max(cys)) if cxs else None
    if fp_id in CT_OVERRIDES:
        crt = CT_OVERRIDES[fp_id]
    return crt, pads, tht


def transform_bbox(bb, x, y, rot, side):
    corners = [(bb[0], bb[1]), (bb[2], bb[1]), (bb[2], bb[3]), (bb[0], bb[3])]
    pts = []
    for (px, py) in corners:
        if side == "B":
            px = -px
        rx, ry = rot_pt(px, py, rot)
        pts.append((x + rx, y + ry))
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def overlap(a, b):
    ox = min(a[2], b[2]) - max(a[0], b[0])
    oy = min(a[3], b[3]) - max(a[1], b[1])
    return (ox > 0 and oy > 0), min(ox, oy)


def main():
    boxes = {}       # ref -> (side, courtyard bbox)
    pad_boxes = {}   # ref -> pad bbox
    tht_boxes = {}   # ref -> pad bbox (blocks both sides), inflated
    for comp in COMPONENTS:
        ref = comp["ref"]
        if ref == "J1":
            continue
        place = PLACE[ref]
        x, y, rot = place[:3]
        side = place[3] if len(place) > 3 else "F"
        crt, pads, tht = fp_geometry(comp["footprint"])
        if crt:
            boxes[ref] = (side, transform_bbox(crt, x, y, rot, side))
        pxs, pys = [], []
        for (px, py, w, h) in pads:
            for (cx, cy) in [(px - w/2, py - h/2), (px + w/2, py + h/2),
                             (px - w/2, py + h/2), (px + w/2, py - h/2)]:
                if side == "B":
                    cx = -cx
                rx, ry = rot_pt(cx, cy, rot)
                pxs.append(x + rx)
                pys.append(y + ry)
        if pxs:
            pad_boxes[ref] = (min(pxs), min(pys), max(pxs), max(pys))
        if tht:
            m = 0.2
            tht_boxes[ref] = (min(pxs) - m, min(pys) - m,
                              max(pxs) + m, max(pys) + m)

    problems = []
    refs = sorted(boxes)
    for i, a in enumerate(refs):
        sa, ba = boxes[a]
        # board edge
        if ba[0] < BOARD["x0"] + EDGE_MARGIN or ba[2] > BOARD["x1"] - EDGE_MARGIN \
                or ba[1] < BOARD["y0"] + EDGE_MARGIN or ba[3] > BOARD["y1"] - EDGE_MARGIN:
            problems.append(f"{a}: courtyard {ba} leaves board")
        # mounting holes
        for (hx, hy) in HOLES:
            nx = max(ba[0], min(hx, ba[2]))
            ny = max(ba[1], min(hy, ba[3]))
            d = math.hypot(nx - hx, ny - hy)
            if d < HOLE_R:
                problems.append(f"{a}: courtyard within {d:.2f}mm of hole "
                                f"({hx},{hy})")
        # J1 keepout (both sides) — pads only; courtyards may approach
        pb = pad_boxes.get(a)
        if pb:
            hit, depth = overlap(pb, J1_KEEPOUT)
            if hit:
                problems.append(f"{a}: pads overlap J1 header row by {depth:.2f}mm")
        for b in refs[i + 1:]:
            sb, bb = boxes[b]
            if sa != sb:
                continue
            hit, depth = overlap(ba, bb)
            if hit:
                problems.append(f"{a} <-> {b} courtyard overlap {depth:.2f}mm")
        # back part vs THT pads of top parts (and vice versa)
        for b, tb in tht_boxes.items():
            if b == a:
                continue
            bside = boxes.get(b, ("F", None))[0]
            if sa != bside:  # courtyard of a vs holes of b on other side
                hit, depth = overlap(ba, tb)
                if hit:
                    problems.append(
                        f"{a} ({sa} side) hits THT pads of {b} by {depth:.2f}mm")

    if problems:
        print(f"{len(problems)} placement problems:")
        for p in problems:
            print("  " + p)
        raise SystemExit(1)
    print(f"placement clean: {len(boxes)} courtyards checked")


if __name__ == "__main__":
    main()
