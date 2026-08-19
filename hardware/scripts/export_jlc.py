"""Generate JLCPCB fabrication outputs into ../fab/:

  - gerbers + excellon drill (zipped)
  - BOM.csv          (SMT-assembled parts only, JLC column format)
  - CPL.csv          (positions from kicad-cli, JLC column format)
  - BOM-handsolder.csv (connectors and other hand-fitted parts)

Run:  uv run --with sexpdata python export_jlc.py
"""

from __future__ import annotations

import csv
import subprocess
import zipfile
from pathlib import Path

from netlist import COMPONENTS

HW = Path("..").resolve()
FAB = HW / "fab"
PCB = HW / "rpi-bonnet-ten64.kicad_pcb"
KICAD = ["snap", "run", "kicad.kicad-cli"]


def run(args):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(args)}\n{r.stdout}\n{r.stderr}")
    return r.stdout


def gerbers():
    gdir = FAB / "gerbers"
    gdir.mkdir(parents=True, exist_ok=True)
    for f in gdir.iterdir():
        f.unlink()
    run(KICAD + ["pcb", "export", "gerbers",
                 "--layers",
                 "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,"
                 "Edge.Cuts",
                 "--subtract-soldermask",
                 "-o", str(gdir), str(PCB)])
    run(KICAD + ["pcb", "export", "drill",
                 "--format", "excellon", "--drill-origin", "absolute",
                 "--excellon-separate-th", "--generate-map",
                 "--map-format", "gerberx2",
                 "-o", str(gdir) + "/", str(PCB)])
    zpath = FAB / "rpi-bonnet-ten64-gerbers.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(gdir.iterdir()):
            z.write(f, f.name)
    print(f"gerbers: {zpath}")


def bom():
    groups: dict[tuple, list[str]] = {}
    hand: list[dict] = []
    for c in COMPONENTS:
        if c.get("dnp"):
            continue
        if c.get("assemble"):
            key = (c["value"], c["footprint"].split(":")[1], c.get("lcsc", ""))
            groups.setdefault(key, []).append(c["ref"])
        else:
            hand.append(c)
    with open(FAB / "BOM.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC"])
        for (value, fp, lcsc), refs in sorted(groups.items(),
                                              key=lambda kv: kv[1][0]):
            w.writerow([value, ",".join(sorted(refs)), fp, lcsc])
    with open(FAB / "BOM-handsolder.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Value", "Footprint", "LCSC", "Note"])
        for c in hand:
            w.writerow([c["ref"], c["value"], c["footprint"].split(":")[1],
                        c.get("lcsc", ""), c.get("desc", "")])
    print(f"BOM: {FAB/'BOM.csv'} (+ hand-solder list)")


def cpl():
    pos = FAB / "pos-raw.csv"
    run(KICAD + ["pcb", "export", "pos", "--format", "csv", "--units", "mm",
                 "--side", "both", "--exclude-dnp",
                 "-o", str(pos), str(PCB)])
    assembled = {c["ref"] for c in COMPONENTS if c.get("assemble")
                 and not c.get("dnp")}
    rows = []
    with open(pos) as f:
        for row in csv.DictReader(f):
            ref = row.get("Ref") or row.get("ref")
            if ref not in assembled:
                continue
            rows.append([
                ref,
                row.get("PosX") or row.get("posx"),
                row.get("PosY") or row.get("posy"),
                "Top" if (row.get("Side") or row.get("side")).lower()
                in ("top", "front") else "Bottom",
                row.get("Rot") or row.get("rot"),
            ])
    with open(FAB / "CPL.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(rows)
    pos.unlink()
    print(f"CPL: {FAB/'CPL.csv'} ({len(rows)} parts)")


if __name__ == "__main__":
    FAB.mkdir(exist_ok=True)
    gerbers()
    bom()
    cpl()
    print("NOTE: JLC part rotations often need nudging in their online "
          "preview -- check IC pin-1 orientation before ordering.")
