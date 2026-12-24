"""Verified interactive-routing loop: for each job, drive the pcbnew
push-and-shove router (start pad, optional mid clicks, 'F' attempt-
finish), then save and re-run DRC to confirm the unconnected count
dropped.  Failures are logged, not retried."""
import json
import os
import re
import subprocess
import sys
import time

from pads import all_pads

PADS = {(p["ref"], p["pad"]): (p["x"], p["y"]) for p in all_pads()}
WIN = "2097182"
SX = SY = 23.742
OX, OY = -2307.68, -1524.35
BOARD = "../rpi-bonnet-ten64.kicad_pcb"


def xdo(*a):
    subprocess.run(["xdotool", *a], env={**os.environ, "DISPLAY": ":7"},
                   check=True)


def px(x, y):
    return (str(round(SX * x + OX)), str(round(SY * y + OY)))


def move(x, y):
    xdo("mousemove", *px(x, y))
    time.sleep(0.15)


def unconnected():
    subprocess.run(["snap", "run", "kicad.kicad-cli", "pcb", "drc",
                    "--severity-error", "-o", "../tmp/drc.rpt", BOARD],
                   capture_output=True)
    txt = open("../tmp/drc.rpt").read()
    blocks = re.split(r"\n(?=\[)", txt)
    pairs = sum(1 for b in blocks
                if b.startswith("[unconnected_items]")
                and "Zone [GND]" not in b
                and re.search(r"\] of [A-Za-z0-9]+", b))
    errs = len(re.findall(
        r"^\[(?!unconnected|silk|starved)", txt, re.M))
    return pairs, errs


def save():
    esc2()
    xdo("mousemove", "800", "500")
    xdo("key", "--window", WIN, "b")
    time.sleep(3.0)
    xdo("key", "--window", WIN, "ctrl+s")
    time.sleep(2.5)


def esc2():
    xdo("keyup", "ctrl", "shift", "alt")
    xdo("windowfocus", WIN)
    time.sleep(0.2)
    xdo("key", "--window", WIN, "Escape")
    time.sleep(0.25)
    xdo("key", "--window", WIN, "Escape")
    time.sleep(0.25)


def route(job):
    if job[1] is None:
        (r1, p1) = job[0]
        x1, y1 = PADS[(r1, str(p1))]
        esc2()
        move(x1, y1)
        xdo("key", "--window", WIN, "x")
        time.sleep(0.4)
        xdo("key", "--window", WIN, "f")
        time.sleep(0.8)
        esc2()
        return
    (r1, p1), tgt, mids = job[0], job[1], job[2]
    opts = job[3] if len(job) > 3 else {}
    x1, y1 = PADS[(r1, str(p1))]
    if isinstance(tgt[0], str):
        x2, y2 = PADS[(tgt[0], str(tgt[1]))]
    else:
        x2, y2 = tgt
    esc2()
    if opts.get("layer") == "B":
        xdo("key", "--window", WIN, "Next")
        time.sleep(0.3)
    move(x1, y1)
    xdo("key", "--window", WIN, "x")
    time.sleep(0.4)
    for m in mids:
        if m[0] == "v":
            move(m[1], m[2])
            xdo("key", "--window", WIN, "v")
            time.sleep(0.3)
            xdo("click", "1")
            time.sleep(0.4)
        else:
            move(m[0], m[1])
            xdo("click", "1")
            time.sleep(0.3)
    move(x2, y2)
    xdo("click", "1")
    time.sleep(0.4)
    xdo("key", "--window", WIN, "f")
    time.sleep(0.6)
    esc2()
    if opts.get("layer") == "B":
        xdo("key", "--window", WIN, "Prior")
        time.sleep(0.3)


def segcount():
    return open(BOARD).read().count("(segment")


def undo():
    xdo("key", "--window", WIN, "ctrl+z")
    time.sleep(0.6)


def main():
    jobs = json.load(open(sys.argv[1]))
    base, errs0 = unconnected()
    segs = segcount()
    print(f"start: unconnected={base} errors={errs0} segs={segs}",
          flush=True)
    fails = []
    for job in jobs:
        route(job)
        save()
        now, errs = unconnected()
        tag = (f"{job[0][0]}.{job[0][1]}->finish" if job[1] is None
               else f"{job[0][0]}.{job[0][1]}->{job[1]}")
        nsegs = segcount()
        if now < base and errs <= errs0:
            print(f"OK   {tag}  unconnected={now}", flush=True)
            base, segs = now, nsegs
        else:
            print(f"FAIL {tag}  unconnected={now} errors={errs}",
                  flush=True)
            fails.append(tag)
            base, segs = now, nsegs
    print("failures:", fails, flush=True)


if __name__ == "__main__":
    main()
