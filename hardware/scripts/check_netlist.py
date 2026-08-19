"""Verify the KiCAD-exported netlist matches netlist.py exactly.

Usage:
  snap run kicad.kicad-cli sch export netlist --format kicadsexpr \
      -o tmp-netlist.net ../rpi-bonnet-ten64.kicad_sch
  uv run --with sexpdata python check_netlist.py ../tmp-netlist.net
"""

import sys

import sexpdata
from sexpdata import Symbol

from netlist import COMPONENTS, NC, all_nets


def get_children(sx, key):
    return [i for i in sx if isinstance(i, list) and i and i[0] == Symbol(key)]


def get_child(sx, key):
    c = get_children(sx, key)
    return c[0] if c else None


def main(path):
    doc = sexpdata.loads(open(path).read())
    nets_section = get_child(doc, "nets")
    exported: dict[frozenset, str] = {}
    for net in get_children(nets_section, "net"):
        name = str(get_child(net, "name")[1])
        nodes = frozenset(
            (str(get_child(n, "ref")[1]), str(get_child(n, "pin")[1]))
            for n in get_children(net, "node")
        )
        if len(nodes) >= 1:
            exported[nodes] = name

    expected = {}
    for name, pins in all_nets().items():
        expected[frozenset(pins)] = name

    # KiCAD may split XL1509 stacked GND pins into the GND net correctly
    # (they're same-position stacked pins) — both sides include them, fine.
    ok = True
    exp_by_name = {v: k for k, v in expected.items()}
    got_by_name = {}
    for nodes, name in exported.items():
        # normalise KiCAD auto names (unlabelled nets would be Net-(...))
        got_by_name.setdefault(name, set()).update(nodes)
    for name, nodes in sorted(exp_by_name.items()):
        got = got_by_name.get(name)
        if got is None:
            print(f"MISSING net {name} (expected {sorted(nodes)})")
            ok = False
        elif set(nodes) != got:
            print(f"MISMATCH {name}:")
            print(f"  expected: {sorted(nodes)}")
            print(f"  exported: {sorted(got)}")
            ok = False
    # deliberately-unconnected pins must appear as single-node
    # "unconnected-*" nets — no more, no fewer.
    expected_nc = {(c["ref"], p) for c in COMPONENTS
                   for p, n in c["pins"].items() if n == NC}
    got_nc = set()
    for name in sorted(set(got_by_name) - set(exp_by_name)):
        nodes = got_by_name[name]
        if name.startswith("unconnected-") and len(nodes) == 1:
            got_nc.update(nodes)
            continue
        print(f"EXTRA net {name}: {sorted(nodes)}")
        ok = False
    if got_nc != expected_nc:
        print(f"NC MISMATCH: only-exported={sorted(got_nc - expected_nc)} "
              f"only-expected={sorted(expected_nc - got_nc)}")
        ok = False
    print("NETLIST MATCH" if ok else "NETLIST DIFFERS")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(sys.argv[1])
