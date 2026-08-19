"""Grid-based maze router: computes tracks/vias for every non-GND net
and writes them to routing.py (imported by gen_pcb.py).

GND is deliberately not routed — it is carried by the F.Cu/B.Cu pours.

Run:  uv run --with sexpdata --with numpy python gen_route.py
"""

from __future__ import annotations

import heapq
import math

import numpy as np

from netlist import COMPONENTS, NC
from pads import all_pads

# board + grid ---------------------------------------------------------------
X0, Y0, X1, Y1 = 100.0, 70.0, 165.0, 105.5
P = 0.125                     # grid pitch (mm)
NX = int(round((X1 - X0) / P)) + 1
NY = int(round((Y1 - Y0) / P)) + 1
CLR = 0.16                    # copper clearance (+0.01 rounding margin)
EDGE = 0.35                   # copper to board edge
VIA_R = 0.35                  # via pad radius (0.7 dia)
VIA_COST = 24
TURN_COST = 2

HOLES = [(103.5, 73.5), (161.5, 73.5), (103.5, 96.5), (161.5, 96.5)]
HOLE_R = 1.6

WIDTH_CLASSES = [
    (0.8, ["+12V", "VIN_P", "SW_NODE", "5V_BUCK", "+5V"]),
    (0.3, None),              # None = all remaining nets
]

EMPTY, MANY = -1, -2

# Fanout escape stubs for fine-pitch pads: (ref, pad) -> (dx, dy, width)
# The stub runs from the pad centre outward; the router starts/ends at
# the stub tip instead of the (clearance-locked) pad itself.
def _stub_table():
    stubs = {}
    # graded-length fanout: each escape gets its own column so the
    # vertical drops from neighbouring tips never wall each other in.
    # U1 TSSOP left column (west): pads 1-3 exit north, 4-6 south,
    # OE (10) exits straight south past the end of the column.
    for pad, ln in (("1", 0.9), ("2", 1.5), ("3", 2.1),
                    ("4", 2.1), ("5", 1.5), ("6", 0.9)):
        stubs[("U1", pad)] = (-ln, 0, 0.25)
    stubs[("U1", "10")] = (0, 1.2, 0.25)
    # U1 right column (east): pads 20-18 north group, 17-15 south group
    for pad, ln in (("20", 0.9), ("19", 1.5), ("18", 2.1),
                    ("17", 2.1), ("16", 1.5), ("15", 1.1)):
        stubs[("U1", pad)] = (ln, 0, 0.25)
    # U2 SOIC right column (east), graded
    for pad, ln in (("8", 0.8), ("7", 1.4), ("6", 2.0), ("5", 2.6)):
        stubs[("U2", pad)] = (ln, 0, 0.3)
    # J3 signal row (north, graded) -- J3 sits rot-90 in the south band,
    # even pins on the top row escape upward toward U1
    for pad, ln in (("2", 0.8), ("4", 1.4), ("6", 2.0),
                    ("8", 2.6), ("10", 3.2)):
        stubs[("J3", pad)] = (0, -ln, 0.3)
    stubs[("J3", "1")] = (0, 1.2, 0.3)    # VTREF, escape south
    return stubs

STUBS = _stub_table()


def cell(x, y):
    return (int(round((x - X0) / P)), int(round((y - Y0) / P)))


def coord(cx, cy):
    return (round(X0 + cx * P, 3), round(Y0 + cy * P, 3))


class OwnerMap:
    """Per-layer map of which net's clearance zone covers each cell."""

    def __init__(self):
        self.o1 = np.full((NX, NY), EMPTY, dtype=np.int32)
        self.o2 = np.full((NX, NY), EMPTY, dtype=np.int32)

    def claim_rect(self, x0, y0, x1, y1, net_id):
        # block only cells whose CENTRE lies inside the inflated rect --
        # otherwise the legal 0.3mm corridors between 2.54mm header pads
        # get rounded shut.
        cx0 = max(0, int(math.ceil((x0 - X0) / P - 1e-9)))
        cy0 = max(0, int(math.ceil((y0 - Y0) / P - 1e-9)))
        cx1 = min(NX - 1, int(math.floor((x1 - X0) / P + 1e-9)))
        cy1 = min(NY - 1, int(math.floor((y1 - Y0) / P + 1e-9)))
        if cx1 < cx0 or cy1 < cy0:
            return
        s1 = self.o1[cx0:cx1 + 1, cy0:cy1 + 1]
        s2 = self.o2[cx0:cx1 + 1, cy0:cy1 + 1]
        new1 = np.where((s1 == EMPTY) | (s1 == net_id), net_id, s1)
        promote = (s1 != EMPTY) & (s1 != net_id)
        new2 = np.where(promote & ((s2 == EMPTY) | (s2 == net_id)),
                        net_id, s2)
        # a third different net -> hard block
        hard = promote & (s2 != EMPTY) & (s2 != net_id)
        new1[hard] = MANY
        new2[hard] = MANY
        self.o1[cx0:cx1 + 1, cy0:cy1 + 1] = new1
        self.o2[cx0:cx1 + 1, cy0:cy1 + 1] = new2

    def passable(self, net_id):
        ok1 = (self.o1 == EMPTY) | (self.o1 == net_id)
        ok2 = (self.o2 == EMPTY) | (self.o2 == net_id)
        return ok1 & ok2


def net_table():
    nets = {}
    for compo in COMPONENTS:
        for netname in compo["pins"].values():
            if netname != NC and netname not in nets:
                nets[netname] = len(nets)
    return nets


def build_maps(pads, tracks, vias, nets, hw):
    """Owner maps for both layers with inflation for a track half-width hw."""
    maps = {"F.Cu": OwnerMap(), "B.Cu": OwnerMap()}
    # board edge + rounded corners + mounting holes: block everywhere
    for m in maps.values():
        edge_cells = int(math.ceil((EDGE + hw) / P))
        m.o1[:edge_cells, :] = MANY
        m.o1[-edge_cells:, :] = MANY
        m.o1[:, :edge_cells] = MANY
        m.o1[:, -edge_cells:] = MANY
        for (hx, hy) in HOLES:
            r = HOLE_R + CLR + hw
            m.claim_rect(hx - r, hy - r, hx + r, hy + r, MANY)
        # rounded corners (r=3): block the corner squares outside the arc
        for (ccx, ccy, sx, sy) in [(103, 73, -1, -1), (162, 73, 1, -1),
                                   (103, 102.5, -1, 1), (162, 102.5, 1, 1)]:
            for dx in range(0, int(3.5 / P)):
                for dy in range(0, int(3.5 / P)):
                    x = ccx + sx * dx * P
                    y = ccy + sy * dy * P
                    if math.hypot(x - ccx, y - ccy) > 3 - EDGE - hw + 0.2:
                        cx, cy = cell(x, y)
                        if 0 <= cx < NX and 0 <= cy < NY:
                            m.o1[cx, cy] = MANY
    for p in pads:
        if p["net"] is None:
            nid = MANY          # unconnected pads still block
        else:
            nid = nets[p["net"]]
        infl_w = p["w"] / 2 + CLR + hw
        infl_h = p["h"] / 2 + CLR + hw
        layers = ["F.Cu", "B.Cu"] if p["side"] == "*" else \
            [("F.Cu" if p["side"] == "F" else "B.Cu")]
        for lay in layers:
            maps[lay].claim_rect(p["x"] - infl_w, p["y"] - infl_h,
                                 p["x"] + infl_w, p["y"] + infl_h, nid)
    for (nid, lay, w, (ax, ay), (bx, by)) in tracks:
        infl = w / 2 + CLR + hw
        steps = max(1, int(math.hypot(bx - ax, by - ay) / P))
        for i in range(steps + 1):
            t = i / steps
            x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            maps[lay].claim_rect(x - infl, y - infl, x + infl, y + infl, nid)
    for (nid, (vx, vy)) in vias:
        infl = VIA_R + CLR + hw
        for lay in ("F.Cu", "B.Cu"):
            maps[lay].claim_rect(vx - infl, vy - infl,
                                 vx + infl, vy + infl, nid)
    return maps


def pad_seed_cells(p):
    """Cells strictly inside the pad (start/target seeds)."""
    cells = set()
    cx0 = int(math.ceil((p["x"] - p["w"] / 2 + 0.05 - X0) / P))
    cx1 = int(math.floor((p["x"] + p["w"] / 2 - 0.05 - X0) / P))
    cy0 = int(math.ceil((p["y"] - p["h"] / 2 + 0.05 - Y0) / P))
    cy1 = int(math.floor((p["y"] + p["h"] / 2 - 0.05 - Y0) / P))
    for cx in range(cx0, cx1 + 1):
        for cy in range(cy0, cy1 + 1):
            if 0 <= cx < NX and 0 <= cy < NY:
                cells.add((cx, cy))
    c = cell(p["x"], p["y"])
    if 0 <= c[0] < NX and 0 <= c[1] < NY:
        cells.add(c)
    return cells


def astar(seeds, targets, layers_pass, layers_pass_via, allow_via):
    """Multi-source Dijkstra from seeds (with layer) to any target cell."""
    # seeds: {(cx,cy,layer)}, targets: {(cx,cy,layer)}
    dist = {}
    prev = {}
    pq = []
    for s in seeds:
        dist[s] = 0
        heapq.heappush(pq, (0, s, (0, 0)))
    tset = targets
    while pq:
        d, node, indir = heapq.heappop(pq)
        if dist.get(node, 1e18) < d:
            continue
        if node in tset:
            path = [node]
            while node in prev:
                node = prev[node]
                path.append(node)
            return path[::-1]
        cx, cy, lay = node
        for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx_, ny_ = cx + dx, cy + dy
            if not (0 <= nx_ < NX and 0 <= ny_ < NY):
                continue
            if not layers_pass[lay][nx_, ny_]:
                continue
            cost = d + 1 + (TURN_COST if (dx, dy) != indir and indir != (0, 0) else 0)
            nn = (nx_, ny_, lay)
            if cost < dist.get(nn, 1e18):
                dist[nn] = cost
                prev[nn] = node
                heapq.heappush(pq, (cost, nn, (dx, dy)))
        if allow_via:
            other = 1 - lay
            if layers_pass_via[lay][cx, cy] and \
                    layers_pass_via[other][cx, cy] and \
                    layers_pass[other][cx, cy]:
                nn = (cx, cy, other)
                cost = d + VIA_COST
                if cost < dist.get(nn, 1e18):
                    dist[nn] = cost
                    prev[nn] = node
                    heapq.heappush(pq, (cost, nn, (0, 0)))
    return None


LAYER_NAMES = ["F.Cu", "B.Cu"]


def route_net(w, netname, by_net, pads, nets, stub_tip, tracks, vias):
    """Route every connection of one net into tracks/vias (mutated).

    Returns [(netname, ref, pad)] for connections that could not route.
    """
    failed = []
    if True:
        hw = w / 2
        maps = build_maps(pads, tracks, vias, nets, hw)
        maps_v = build_maps(pads, tracks, vias, nets, VIA_R)
        nid = nets[netname]
        layers_pass = {0: None, 1: None}
        pl = {ln: maps[ln].passable(nid) for ln in LAYER_NAMES}
        layers_pass[0] = pl["F.Cu"]
        layers_pass[1] = pl["B.Cu"]
        layers_pass_via = {0: None, 1: None}
        plv = {ln: maps_v[ln].passable(nid) for ln in LAYER_NAMES}
        layers_pass_via[0] = plv["F.Cu"]
        layers_pass_via[1] = plv["B.Cu"]

        plist = sorted(by_net[netname], key=lambda p: (p["x"], p["y"]))
        # net cluster: start with first pad
        def seeds_for(p):
            key = (p["ref"], p["pad"])
            if key in stub_tip:
                (tx, ty), lidx = stub_tip[key]
                c = cell(tx, ty)
                return {(c[0], c[1], lidx)}
            cs = pad_seed_cells(p)
            out = set()
            for (cx, cy) in cs:
                if p["side"] in ("*",):
                    out.add((cx, cy, 0))
                    out.add((cx, cy, 1))
                else:
                    out.add((cx, cy, 0 if p["side"] == "F" else 1))
            return out

        cluster = seeds_for(plist[0])
        todo = plist[1:]
        # greedy: nearest pad to cluster first
        while todo:
            todo.sort(key=lambda p: min(
                abs(p["x"] - coord(cx, cy)[0]) + abs(p["y"] - coord(cx, cy)[1])
                for (cx, cy, _l) in list(cluster)[:200]))
            p = todo.pop(0)
            seeds = seeds_for(p)
            path = astar(seeds, cluster, layers_pass,
                         layers_pass_via, allow_via=True)
            if path is None:
                failed.append((netname, p["ref"], p["pad"]))
                cluster |= seeds
                continue
            # convert path to vias (layer changes) ...
            for i in range(len(path) - 1):
                if path[i + 1][2] != path[i][2]:
                    vias.append((nid, coord(path[i][0], path[i][1])))
            # ... and per-layer collinear-merged segments
            segs = []
            i = 0
            while i < len(path) - 1:
                j = i + 1
                if path[j][2] != path[i][2]:
                    i = j
                    continue
                dx = path[j][0] - path[i][0]
                dy = path[j][1] - path[i][1]
                k = j
                while k + 1 < len(path) and path[k + 1][2] == path[i][2] and \
                        (path[k + 1][0] - path[k][0],
                         path[k + 1][1] - path[k][1]) == (dx, dy):
                    k += 1
                segs.append((path[i], path[k]))
                i = k
            for (a, b) in segs:
                tracks.append((nid, LAYER_NAMES[a[2]], w,
                               coord(a[0], a[1]), coord(b[0], b[1])))
            # tails: exact pad centres to grid entry
            first, lastn = path[0], path[-1]
            for pp, node in ((p, first),):
                if (pp["ref"], pp["pad"]) in stub_tip:
                    continue
                gx, gy = coord(node[0], node[1])
                if (abs(gx - pp["x"]) > 0.01 or abs(gy - pp["y"]) > 0.01):
                    lay = LAYER_NAMES[node[2]] if pp["side"] != "*" else \
                        LAYER_NAMES[node[2]]
                    tracks.append((nid, lay, w, (pp["x"], pp["y"]), (gx, gy)))
            # target tail: find which cluster pad we hit — approximate by
            # nearest pad of the net to the arrival cell
            ax, ay = coord(lastn[0], lastn[1])
            near = min(plist, key=lambda q: math.hypot(q["x"] - ax,
                                                       q["y"] - ay))
            if (near["ref"], near["pad"]) not in stub_tip and \
                    math.hypot(near["x"] - ax, near["y"] - ay) < 1.6:
                tracks.append((nid, LAYER_NAMES[lastn[2]], w,
                               (ax, ay), (near["x"], near["y"])))
            # grow cluster with the new path + seeds
            for node in path:
                cluster.add(node)
            cluster |= seeds
            # update passability with the new tracks (rebuild is costly;
            # cheap local update: claim into maps then recompute)
            maps = build_maps(pads, tracks, vias, nets, hw)
            maps_v = build_maps(pads, tracks, vias, nets, VIA_R)
            pl = {ln: maps[ln].passable(nid) for ln in LAYER_NAMES}
            layers_pass[0] = pl["F.Cu"]
            layers_pass[1] = pl["B.Cu"]
            plv = {ln: maps_v[ln].passable(nid) for ln in LAYER_NAMES}
            layers_pass_via[0] = plv["F.Cu"]
            layers_pass_via[1] = plv["B.Cu"]

    return failed


def route_all(order, by_net, pads, nets, stub_tracks, stub_tip):
    tracks = list(stub_tracks)
    vias = []
    failed = []
    for (w, netname) in order:
        failed += route_net(w, netname, by_net, pads, nets, stub_tip,
                            tracks, vias)
    return tracks, vias, failed


def ripup_repair(tracks, vias, failed, net_w, by_net, pads, nets,
                 stub_tracks, stub_tip, rng, iters=250):
    """Local search: tear out nets blocking a failed connection's region
    and reroute (failed net first). Keeps the best solution seen."""
    import copy
    best = (list(tracks), list(vias), list(failed))
    cur_t, cur_v, cur_f = list(tracks), list(vias), list(failed)
    stall = 0
    for it in range(iters):
        if not cur_f:
            break
        netname = cur_f[it % len(cur_f)][0]
        ps = by_net[netname]
        bx0 = min(p["x"] for p in ps) - 3
        bx1 = max(p["x"] for p in ps) + 3
        by0 = min(p["y"] for p in ps) - 3
        by1 = max(p["y"] for p in ps) + 3
        nid = nets[netname]
        cand = set()
        for (tn, lay, w, (ax, ay), (bx, by_)) in cur_t:
            if tn == nid or tn not in net_w.values():
                pass
            if tn != nid and (bx0 <= ax <= bx1 and by0 <= ay <= by1
                              or bx0 <= bx <= bx1 and by0 <= by_ <= by1):
                cand.add(tn)
        id2name = {nets[n]: n for n in net_w}
        cand = [id2name[c] for c in cand if c in id2name]
        nv_k = 2 if stall < 60 else (3 if stall < 140 else 4)
        victims = rng.sample(cand, min(nv_k, len(cand))) if cand else []
        # reroute the failed net first, then victims widest-first
        victims.sort(key=lambda n: -net_w[n])
        redo = [netname] + victims
        redo_ids = {nets[n] for n in redo}
        nt = [t for t in cur_t if t[0] not in redo_ids]
        nv = [v for v in cur_v if v[0] not in redo_ids]
        for st in stub_tracks:            # re-seed fanout stubs
            if st[0] in redo_ids:
                nt.append(st)
        nf = [f for f in cur_f if f[0] not in redo]
        for n in redo:
            nf += route_net(net_w[n], n, by_net, pads, nets, stub_tip,
                            nt, nv)
        if len(nf) <= len(cur_f):
            cur_t, cur_v, cur_f = nt, nv, nf
            if len(nf) < len(best[2]):
                best = (list(nt), list(nv), list(nf))
                stall = 0
                print(f"  ripup iter {it}: {len(nf)} failures "
                      f"{sorted(set(x[0] for x in nf))}", flush=True)
            else:
                stall += 1
            if not nf:
                break
        else:
            stall += 1
    return best


def main():
    import random
    nets = net_table()
    pads = all_pads()

    by_net: dict[str, list] = {}
    for p in pads:
        if p["net"] and p["net"] != "GND":
            by_net.setdefault(p["net"], []).append(p)

    # fanout stubs: pre-routed escapes for fine-pitch pads
    stub_tracks = []
    stub_tip = {}
    for p in pads:
        key = (p["ref"], p["pad"])
        if key in STUBS and p["net"] and p["net"] != "GND":
            dx, dy, sw = STUBS[key]
            tip = (round(p["x"] + dx, 3), round(p["y"] + dy, 3))
            stub_tracks.append((nets[p["net"]], "F.Cu", sw,
                                (p["x"], p["y"]), tip))
            stub_tip[key] = (tip, 0)

    # class lists
    remaining = set(by_net)
    classes = []
    for w, netlist_ in WIDTH_CLASSES:
        cls = [n for n in (netlist_ or sorted(remaining))
               if n in remaining and len(by_net.get(n, [])) > 1]
        def span(n):
            ps = by_net[n]
            return (max(p["x"] for p in ps) - min(p["x"] for p in ps)
                    + max(p["y"] for p in ps) - min(p["y"] for p in ps))
        cls.sort(key=span)
        for n in cls:
            remaining.discard(n)
        classes.append((w, cls))

    # priority-boost repair loop: nets that failed last round route first
    # next round (accumulating), until everything routes or we give up.
    best = None
    boost: dict[str, int] = {}
    for attempt in range(12):
        order = []
        rng = random.Random(attempt)
        for (w, cls) in classes:
            cls2 = list(cls)
            cls2.sort(key=lambda n: (-boost.get(n, 0), rng.random()))
            order.extend((w, n) for n in cls2)
        tracks, vias, failed = route_all(order, by_net, pads, nets,
                                         stub_tracks, stub_tip)
        print(f"attempt {attempt}: {len(failed)} failures"
              + (f" {sorted(set(f[0] for f in failed))}" if failed else ""))
        if best is None or len(failed) < len(best[2]):
            best = (tracks, vias, failed)
        if not failed:
            break
        for (netname, _r, _p) in failed:
            boost[netname] = boost.get(netname, 0) + 1
    tracks, vias, failed = best

    if failed:
        net_w = {}
        for (w, cls) in classes:
            for n in cls:
                net_w[n] = w
        print(f"rip-up repair from {len(failed)} failures...")
        tracks, vias, failed = ripup_repair(
            tracks, vias, failed, net_w, by_net, pads, nets,
            stub_tracks, stub_tip, random.Random(7), iters=900)

    # write routing.py
    net_names = {v: k for k, v in nets.items()}
    with open("routing.py", "w") as f:
        f.write("# GENERATED by gen_route.py — do not edit by hand\n")
        f.write("TRACKS = [\n")
        for (nid, lay, w, a, b) in tracks:
            f.write(f'    ({net_names[nid]!r}, {lay!r}, {w}, '
                    f'[({a[0]}, {a[1]}), ({b[0]}, {b[1]})]),\n')
        f.write("]\n\nVIAS = [\n")
        for (nid, (vx, vy)) in vias:
            f.write(f'    ({net_names[nid]!r}, ({vx}, {vy})),\n')
        f.write("]\n\nSILK_TEXTS = []\n")
    print(f"{len(tracks)} track segs, {len(vias)} vias, "
          f"{len(failed)} failures")
    for fitem in failed:
        print("  FAILED:", fitem)


if __name__ == "__main__":
    main()
