"""Drive pcbnew's interactive router over VNC display :7 with xdotool.

Usage:
  uv run --with sexpdata python gui_route.py route J6 1 D1 2 [midx,midy ...]
  uv run --with sexpdata python gui_route.py click 104.3 84.5
  uv run --with sexpdata python gui_route.py key x
Coordinates map: px = 23.742*mm - (2307.68, 1524.35)  (zoom-to-fit,
1920x1080, window at 0,0 -- recalibrate if the view changes!)
"""
import os
import subprocess
import sys
import time

from pads import all_pads

PADS = {(p["ref"], p["pad"]): (p["x"], p["y"]) for p in all_pads()}
WIN = "2097182"
SX = SY = 23.742
OX, OY = -2307.68, -1524.35


def px(x, y):
    return (round(SX * x + OX), round(SY * y + OY))


def xdo(*args):
    subprocess.run(["xdotool", *args],
                   env={**os.environ, "DISPLAY": ":7"}, check=True)


def move(x, y):
    xdo("mousemove", *map(str, px(x, y)))
    time.sleep(0.15)


def click(x, y):
    move(x, y)
    xdo("click", "1")
    time.sleep(0.25)


def key(k):
    xdo("key", "--window", WIN, k)
    time.sleep(0.25)


def route(a, b, mids):
    (r1, p1), (r2, p2) = a, b
    x1, y1 = PADS[(r1, p1)]
    x2, y2 = PADS[(r2, p2)]
    move(x1, y1)
    key("x")
    time.sleep(0.3)
    for m in mids:
        mx, my = map(float, m.split(","))
        click(mx, my)
    click(x2, y2)
    key("Escape")
    time.sleep(0.2)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "route":
        route((sys.argv[2], sys.argv[3]), (sys.argv[4], sys.argv[5]),
              sys.argv[6:])
    elif cmd == "click":
        click(float(sys.argv[2]), float(sys.argv[3]))
    elif cmd == "move":
        move(float(sys.argv[2]), float(sys.argv[3]))
    elif cmd == "key":
        key(sys.argv[2])
