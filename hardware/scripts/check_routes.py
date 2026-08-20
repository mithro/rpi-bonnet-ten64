"""Fast geometric checker for the hand-written routing.py:
same-layer track-track clearance/crossings, track-pad clearance,
via clearances. Complements (does not replace) KiCAD DRC.

Run:  uv run --with sexpdata python check_routes.py
"""

from __future__ import annotations

import math

from pads import all_pads
import routing

CLR = 0.15          # slightly under the 0.16 design margin
VIA_R = 0.35
HOLE_KEEPOUTS = [(103.5, 73.5, 1.35), (161.5, 73.5, 1.35),
                 (103.5, 96.5, 1.35), (161.5, 96.5, 1.35)]
BOARD = (100.0, 70.0, 165.0, 105.5)
EDGE = 0.35


def seg_seg_dist(p1, p2, p3, p4):
    def d(a, b):
        return math.hypot(a[0] - b[0], a[1] - b[1])

    def seg_pt(a, b, p):
        ax, ay = a
        bx, by = b
        px, py = p
        dx, dy = bx - ax, by - ay
        ln = dx * dx + dy * dy
        if ln == 0:
            return d(a, p)
        t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / ln))
        return d((ax + t * dx, ay + t * dy), p)

    def ccw(a, b, c):
        return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])

    if (ccw(p1, p2, p3) * ccw(p1, p2, p4) < 0
            and ccw(p3, p4, p1) * ccw(p3, p4, p2) < 0):
        return 0.0
    return min(seg_pt(p1, p2, p3), seg_pt(p1, p2, p4),
               seg_pt(p3, p4, p1), seg_pt(p3, p4, p2))


def seg_rect_dist(a, b, cx, cy, w, h):
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    # inside?
    for p in (a, b):
        if x0 <= p[0] <= x1 and y0 <= p[1] <= y1:
            return 0.0
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    edges = list(zip(corners, corners[1:] + corners[:1]))
    return min(seg_seg_dist(a, b, e0, e1) for (e0, e1) in edges)


def main():
    pads = all_pads()
    tracks = [(net, lay, w, tuple(p[0]), tuple(p[1]))
              for (net, lay, w, p) in routing.TRACKS]
    vias = routing.VIAS
    problems = []

    # track vs track (same layer, different nets)
    for i, (n1, l1, w1, a1, b1) in enumerate(tracks):
        for (n2, l2, w2, a2, b2) in tracks[i + 1:]:
            if l1 != l2 or n1 == n2:
                continue
            dist = seg_seg_dist(a1, b1, a2, b2)
            need = w1 / 2 + w2 / 2 + CLR
            if dist < need:
                problems.append(
                    f"TT {n1}({l1}) {a1}-{b1} vs {n2} {a2}-{b2}: "
                    f"{dist:.2f} < {need:.2f}")

    # track vs pad (different nets); THT pads block both layers
    for (n1, l1, w1, a1, b1) in tracks:
        for p in pads:
            if p["net"] == n1:
                continue
            if not p["tht"] and \
                    (l1 == "F.Cu") != (p["side"] in ("F", "*")):
                continue
            dist = seg_rect_dist(a1, b1, p["x"], p["y"], p["w"], p["h"])
            need = w1 / 2 + CLR
            if dist < need:
                problems.append(
                    f"TP {n1}({l1}) {a1}-{b1} vs {p['ref']}.{p['pad']}"
                    f"[{p['net']}]: {dist:.2f} < {need:.2f}")

    # vias vs tracks/pads/vias
    for (nv, (vx, vy)) in vias:
        for (n1, l1, w1, a1, b1) in tracks:
            if n1 == nv:
                continue
            dist = seg_seg_dist(a1, b1, (vx, vy), (vx, vy)) - VIA_R
            need = w1 / 2 + CLR
            if dist < need:
                problems.append(
                    f"VT via[{nv}]({vx},{vy}) vs {n1}({l1}) {a1}-{b1}: "
                    f"{dist:.2f} < {need:.2f}")
        for p in pads:
            if p["net"] == nv:
                continue
            dist = seg_rect_dist((vx, vy), (vx, vy),
                                 p["x"], p["y"], p["w"], p["h"]) - VIA_R
            if dist < CLR:
                problems.append(
                    f"VP via[{nv}]({vx},{vy}) vs {p['ref']}.{p['pad']}"
                    f"[{p['net']}]: {dist:.2f} < {CLR}")
    for i, (n1, (x1, y1)) in enumerate(vias):
        for (n2, (x2, y2)) in vias[i + 1:]:
            if n1 == n2:
                continue
            dist = math.hypot(x1 - x2, y1 - y2) - 2 * VIA_R
            if dist < CLR:
                problems.append(
                    f"VV via[{n1}]({x1},{y1}) vs via[{n2}]({x2},{y2}): "
                    f"{dist:.2f}")

    # holes + board edge
    for (n1, l1, w1, a1, b1) in tracks:
        for (hx, hy, hr) in HOLE_KEEPOUTS:
            dist = seg_seg_dist(a1, b1, (hx, hy), (hx, hy)) - hr
            if dist < w1 / 2 + CLR:
                problems.append(
                    f"TH {n1} {a1}-{b1} vs hole ({hx},{hy}): {dist:.2f}")
        for (x, y) in (a1, b1):
            if not (BOARD[0] + EDGE <= x <= BOARD[2] - EDGE
                    and BOARD[1] + EDGE <= y <= BOARD[3] - EDGE):
                problems.append(f"TE {n1} point ({x},{y}) near edge")

    if problems:
        print(f"{len(problems)} routing problems:")
        for p in sorted(set(problems)):
            print("  " + p)
        raise SystemExit(1)
    print(f"routes clean: {len(tracks)} segments, {len(vias)} vias")


if __name__ == "__main__":
    main()
