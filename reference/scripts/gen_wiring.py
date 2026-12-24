#!/usr/bin/env python3
"""ten64 P6 <-> u-blox 7 GPS wiring diagram (UART-only; user wire colours)."""
from pathlib import Path
import html

W, H = 1160, 852
OUT = Path(__file__).resolve().parent.parent / "ten64-gps-wiring.svg"

# wire colours = the user's actual harness
YELLOW = "#E3A400"; YEL_OUT = "#7a5c00"   # RXD
BLUE   = "#1565c0"                          # TXD
RED    = "#d0021b"                          # VCC
GREEN  = "#2f9e44"                          # PPS
BLACK  = "#111111"                          # GND
INK    = "#1a1a1a"; MUTE = "#666"; BOXBG = "#f4f7fa"

s = []
def add(x): s.append(x)
def esc(t): return html.escape(str(t), quote=True)

def text(x, y, t, size=14, anchor="start", color=INK, weight="normal"):
    fam = "'DejaVu Sans','Segoe UI',Arial,sans-serif"
    add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" '
        f'fill="{color}" font-weight="{weight}" font-family="{fam}">{esc(t)}</text>')

def rect(x, y, w, h, fill="none", stroke=INK, sw=1.5, rx=6):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

def line(x1, y1, x2, y2, color, sw=3, outline=None):
    if outline:
        add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{outline}" '
            f'stroke-width="{sw+2.5}" stroke-linecap="round"/>')
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
        f'stroke-width="{sw}" stroke-linecap="round"/>')

def dot(x, y, color, r=5):
    add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="#333" stroke-width="0.7"/>')

def numbadge(x, y, n, color):
    add(f'<circle cx="{x}" cy="{y}" r="11" fill="#fff" stroke="{color}" stroke-width="2"/>')
    text(x, y+4, n, size=13, anchor="middle", color=color, weight="bold")

# ---- canvas ----
add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif">')
rect(0, 0, W, H, fill="#ffffff", stroke="#cfcfcf", sw=2, rx=10)

text(W/2, 40, "ten64  ↔  u-blox 7 GPS  —  control-header wiring  (USB removed)",
     size=21, anchor="middle", weight="bold")
text(W/2, 65, "USB broke off → UART data + 1 PPS + power over the P6 header is the ONLY link · 3.3 V CMOS, no level shifter",
     size=13, anchor="middle", color=MUTE)

# ---- blocks ----
TEN_X, GPS_X, BW, BY, BH = 120, 800, 300, 150, 316
BAR = 38
rect(TEN_X, BY, BW, BH, fill="#fff", stroke=INK, sw=2)
rect(TEN_X, BY, BW, BAR, fill="#e8eef5", stroke=INK, sw=2)
text(TEN_X+BW/2, BY+24, "ten64 · Control Header P6", size=15, anchor="middle", weight="bold")
rect(GPS_X, BY, BW, BH, fill="#fff", stroke=INK, sw=2)
rect(GPS_X, BY, BW, BAR, fill="#eaf3ec", stroke=INK, sw=2)
text(GPS_X+BW/2, BY+24, "u-blox 7 GPS board", size=15, anchor="middle", weight="bold")

# rows: (ten64_pin, ten64_name, ten64_sub, gps_name, midlabel, colour, outline)
# Ordered to match the u-blox board's physical header: VCC, GND, RXD, TXD, PPS.
rows = [
    ("15", "+3.3 V",    "pin 15 or 16",             "1 · VCC  (3.3 V)",
     "power · red",      RED, None),
    ("25", "GND",       "pin 1 / 2 / 25 / 26",      "2 · GND",
     "ground · black",   BLACK, None),
    ("7",  "UART0_RXD", "= ten64 TX · /dev/ttyS1",  "3 · RXD",
     "GPS RX ← ten64 TX · yellow", YELLOW, YEL_OUT),
    ("5",  "UART0_TXD", "= ten64 RX · /dev/ttyS1",  "4 · TXD",
     "GPS TX → ten64 RX · blue", BLUE, None),
    ("17", "GPIO_A",    "PPS in · gpiochip576",     "5 · PPS (TIMEPULSE)",
     "PPS · green · opt R", GREEN, None),
]
y0, pitch = 212, 54
ten_r = TEN_X + BW
gps_l = GPS_X

for i, (pin, tname, tsub, gname, mid, color, outline) in enumerate(rows):
    y = y0 + i*pitch
    text(TEN_X+16, y+3, tname, size=14, weight="bold")
    text(TEN_X+16, y+19, f"pin {pin} · {tsub}", size=10, color=MUTE)
    add(f'<rect x="{ten_r-4}" y="{y-8}" width="8" height="16" fill="{color}"/>')
    text(gps_l+22, y+5, gname, size=14, weight="bold")
    add(f'<rect x="{gps_l-4}" y="{y-8}" width="8" height="16" fill="{color}"/>')
    line(ten_r+4, y, gps_l-4, y, color=color, sw=3.4, outline=outline)
    dot(ten_r+4, y, color); dot(gps_l-4, y, color)
    numbadge(ten_r+34, y, str(i+1), color if color != BLACK else "#333")
    text((ten_r+gps_l)/2, y-11, mid, size=12.5, anchor="middle",
         color=(color if color != YELLOW else YEL_OUT), weight="bold")
    if pin == "17":
        rx0 = (ten_r+gps_l)/2 + 78
        add(f'<rect x="{rx0}" y="{y-9}" width="46" height="18" rx="2" '
            f'fill="#fff" stroke="{color}" stroke-width="1.5" stroke-dasharray="3 2"/>')
        text(rx0+23, y+4, "R?", size=11, anchor="middle", color=color, weight="bold")

text((ten_r+gps_l)/2, y0-34, "UART · 9600 8N1 · NMEA + UBX", size=12, anchor="middle", color=MUTE)

# orientation / naming notes under ten64 block
text(TEN_X, BY+BH+24, "P6 = 26-pin, 1.27 mm header, centre of board.", size=12, color=MUTE)
text(TEN_X, BY+BH+42, "Breakout’s “THIS SIDE TOWARDS ETHERNET” row = odd", size=12, color=MUTE)
text(TEN_X, BY+BH+60, "pins 1–25 (incl. GPIO_A / pin 17 and pin 25 GND).", size=12, color=MUTE)

text(GPS_X, BY+BH+24, "Pad names / order vary by board —", size=12, color=MUTE)
text(GPS_X, BY+BH+42, "match by function. USB is gone: this board", size=12, color=MUTE)
text(GPS_X, BY+BH+60, "is now UART-only, powered from pin 15.", size=12, color=MUTE)

# notes panel
NY = 566
rect(40, NY, W-80, 250, fill=BOXBG, stroke="#cdd6df", sw=1.5, rx=8)
text(60, NY+26, "Notes", size=15, weight="bold")
notes = [
    "Wire colours match your harness:  RXD = yellow,  TXD = blue,  VCC = red,  PPS = green,  GND = black.",
    "UART naming: the FREE port is /dev/ttyS1 = ten64-doc “UART2” = breakout “UART0” (the 4-wire group with CTS/RTS).",
    "Traverse names P6 UART pins from the DEVICE side: “UART_TXD” = the device transmits = ten64 RX. So DON'T re-cross — match name-to-name.",
    "Data pair:  GPS TXD (blue) → pin 5 (= ten64 RX);  GPS RXD (yellow) → pin 7 (= ten64 TX).  Verify: `cat /dev/ttyS1` at 9600 → NMEA.",
    "Do NOT use breakout “UART1” / CONSOLE (pins 11/13) = /dev/ttyS0 — that is the live serial console.",
    "3.3 V CMOS both sides — NO level shifter, no 5 V.  Common ground is mandatory.",
    "Series R on PPS (green) is OPTIONAL protection/damping (~100–330 Ω) — not required on a short jumper.",
    "PPS edge is rising → pps-gpio overlay uses `capture-clear` (QorIQ GPIO can’t do rising-only IRQ).",
]
for i, n in enumerate(notes):
    yy = NY+52 + i*25
    add(f'<circle cx="66" cy="{yy-4}" r="3" fill="{INK}"/>')
    text(80, yy, n, size=12.5)

add("</svg>")
OUT.write_text("\n".join(s))
print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")
