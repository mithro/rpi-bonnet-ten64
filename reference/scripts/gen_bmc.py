#!/usr/bin/env python3
"""Ten64 <-> RPi Zero W 'BMC' wiring diagram (wires coloured to the harness)."""
from pathlib import Path
import html

W, H = 1140, 1500
OUT = Path(__file__).resolve().parent.parent / "ten64-bmc-wiring.svg"

C_BLUE="#1565c0"; T_BLUE="#e8f0fb"
C_ORNG="#c76a00"; T_ORNG="#fbefdf"
C_GRN ="#2f7d32"; T_GRN ="#e9f4ea"
C_TEAL="#00838f"; T_TEAL="#e1f2f3"
C_RED ="#c0392b"; T_RED ="#fbeae8"
INK="#1a1a1a"; MUTE="#6a6a6a"; BOXBG="#f4f7fa"

# harness wire colours
WYEL="#e3b300"; WBLK="#111111"; WWHT="#ffffff"; WGRY="#9aa0a6"; WPUR="#8e44ad"
WBLU="#1f6fe0"; WGRN="#2f9e44"; WORG="#e8710a"; WRED="#d0021b"; WBRN="#8b5a2b"
LIGHT={WWHT,WYEL,WGRY}

s=[]
def add(x): s.append(x)
def esc(t): return html.escape(str(t), quote=True)
def text(x,y,t,size=13,anchor="start",color=INK,weight="normal"):
    add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}" '
        f'font-weight="{weight}" font-family="\'DejaVu Sans\',\'Segoe UI\',Arial,sans-serif">{esc(t)}</text>')
def rect(x,y,w,h,fill="none",stroke=INK,sw=1.5,rx=6):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def line(x1,y1,x2,y2,color,sw=3):
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}" stroke-linecap="round"/>')
def wline(x1,y1,x2,y2,wc,sw=3.4):
    if wc in LIGHT: line(x1,y1,x2,y2,"#555",sw+2.6)
    line(x1,y1,x2,y2,wc,sw)
def dot(x,y,color,r=4.5):
    add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="#333" stroke-width="0.7"/>')

add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif">')
rect(0,0,W,H,fill="#ffffff",stroke="#cfcfcf",sw=2,rx=10)
text(W/2,38,"Traverse Ten64  ↔  Raspberry Pi Zero W  —  “BMC” wiring", size=21, anchor="middle", weight="bold")
text(W/2,62,"Wire colour = the harness colour. Bands group by function. console · power/reset/recovery · JTAG (via TXS0108E) · USB gadget · WiFi AP",
     size=12.5, anchor="middle", color=MUTE)

LX, WIRE_L, WIRE_R, RX = 60, 430, 690, 700
text(LX, 92, "TEN64  (P6 header · J3 JTAG · Internal-USB — 5 V + data)", size=13.5, weight="bold")
text(RX, 92, "RPi Zero W  (40-pin GPIO + OTG micro-USB)", size=13.5, weight="bold")

groups = [
 ("Serial console  →  crash / panic capture   (P6, ttyS0 @ 115200 8N1)", C_BLUE, T_BLUE, [
    ("P6.11  CONSOLE_TXD", "→", "GPIO15  RXD  (pin 10)", "grey wire · console out — the BMC logs this", WGRY),
    ("P6.13  CONSOLE_RXD", "←", "GPIO14  TXD  (pin 8)",  "white wire · keystrokes to U-Boot / login", WWHT),
 ]),
 ("Power / Reset / Recovery   (P6 → LPC804 MCU · Pi drives OPEN-DRAIN, active-low)", C_ORNG, T_ORNG, [
    ("P6.4   PWR_BTN_N",    "←", "GPIO17  (pin 11)", "purple wire · power (soft ATX toggle)", WPUR),
    ("P6.6   RST_BTN_N",    "←", "GPIO27  (pin 13)", "blue wire · reset (firmware holds ~5 s)", WBLU),
    ("P6.24  GPIO_H / ADMIN","←","GPIO22  (pin 15)", "green wire · recovery / ADMIN interrupt", WGRN),
 ]),
 ("JTAG   (J3 = ARM 10-pin Cortex, 1.8 V — via the TXS0108E level shifter; OpenOCD bit-bang)", C_GRN, T_GRN, [
    ("J3.4   TCK",   "←", "GPIO11  (pin 23)", "blue wire   (Pi→ten64, via shifter)", WBLU),
    ("J3.2   TMS",   "↔", "GPIO25  (pin 22)", "purple wire (Pi→ten64, via shifter)", WPUR),
    ("J3.8   TDI",   "←", "GPIO10  (pin 19)", "white wire  (Pi→ten64, via shifter)", WWHT),
    ("J3.6   TDO",   "→", "GPIO9   (pin 21)", "grey wire   (ten64→Pi, via shifter)", WGRY),
    ("J3.10  nRESET","↔", "GPIO24  (pin 18)", "brown wire · SRST, open-drain (optional)", WBRN),
    ("J3.1  VTREF 1.8 V","↔","3V3(red)·GND(blk)·OE(org)", "shifter power — VCCB = Pi 3V3 (pin 17), VCCA = VTREF", WRED),
 ]),
 ("USB  —  Pi OTG GADGET  →  ten64 Internal-USB  ·  (USB cable, not the colour harness)", C_TEAL, T_TEAL, [
    ("int-USB  D+",   "↔", "OTG  D+", "g_ether + g_serial + g_mass_storage", None),
    ("int-USB  D−",   "↔", "OTG  D−", "USB 2.0 data pair", None),
    ("int-USB  VBUS", "→", "OTG  VBUS", "5 V — POWERS the Pi (host-powered, no extra part)", None),
    ("int-USB  GND",  "↔", "OTG  GND", "", None),
 ]),
 ("Power the BMC  (host-powered via the USB VBUS above — no extra part)", C_RED, T_RED, [
    ("USB VBUS  (from the USB group)", "→", "5 V over the OTG cable", "Zero W fits ~500 mA; 12V-buck only for Zero 2 W", None),
    ("GND",                 "↔", "GND (pin 6/9/14…)", "black wire · common ground for ALL groups", WBLK),
 ]),
]

y = 112
for gname, col, tint, rows in groups:
    hh = 26 + len(rows)*40 + 12
    rect(46, y, W-92, hh, fill=tint, stroke=col, sw=1.2, rx=7)
    text(60, y+18, gname, size=12.5, color=col, weight="bold")
    ry = y + 44
    for lft, arr, rgt, note, wc in rows:
        wcol = wc or col
        acol = "#555" if wcol in LIGHT else wcol
        text(LX+8, ry+4, lft, size=13, weight="bold")
        text(RX+8, ry+4, rgt, size=13, weight="bold")
        wline(WIRE_L, ry, WIRE_R, ry, wcol)
        dot(WIRE_L, ry, wcol); dot(WIRE_R, ry, wcol)
        text((WIRE_L+WIRE_R)/2, ry-6, arr, size=17, anchor="middle", color=acol, weight="bold")
        if note:
            text((WIRE_L+WIRE_R)/2, ry+16, note, size=10.5, anchor="middle", color=MUTE)
        ry += 40
    y += hh + 12

# notes panel
NY = y + 4
rect(40, NY, W-80, H-NY-24, fill=BOXBG, stroke="#cdd6df", sw=1.5, rx=8)
text(60, NY+24, "Build notes", size=15, weight="bold")
notes = [
 "OPEN-DRAIN buttons: drive the Pi GPIO LOW = “press”, set it back to INPUT (Hi-Z) = “release”. Never output HIGH — it fights the MCU",
 "     pull-up and back-feeds the LPC804 while the ten64 is off. A ~330 Ω series R (or a small N-MOSFET / opto per line) is good insurance.",
 "CONSOLE capture: run conserver or ser2net on the Pi; log ttyAMA0 with timestamps to persistent, rotated files + a RAM ring buffer, so a",
 "     panic right before power-loss survives. This is the ten64’s console=ttyS0 — U-Boot, kernel oops/panic and crash dumps all land here.",
 "JTAG is 1.8 V: a DIGISHUO TXS0108E 8-ch module shifts it — VCCA = 1.8 V (J3.1 VTREF, the LOW side), VCCB = 3.3 V (Pi); OE→3V3 or a spare GPIO.",
 "     A1-5→J3 TCK/TMS/TDI/TDO/nRESET, B1-5→Pi GPIO11/25/10/9/24. TXS is open-drain-safe (nRESET OK). Keep OpenOCD adapter speed ≤ ~1 MHz. (See JTAG detail.)",
 "OpenOCD: LS1088A is a Cortex-A53 DAP target — attaches over JTAG (aarch64 + CTI), but no ready-made Layerscape config exists; you",
 "     hand-write the TAP/DAP/CTI. Pi bit-bang pins (bcm2835gpio): tck=11 tms=25 tdi=10 tdo=9. J3 is a populated 1.27 mm 10-pin Cortex header.",
 "JTAG adapter choice: Pi-GPIO + shifter keeps the single USB port FREE for the gadget link — recommended. A USB adapter with adjustable",
 "     VTREF (J-Link / Tigard / FT2232H) auto-matches 1.8 V and is easier, but competes for the OTG port. SWD-only ST-Link won’t work (this is JTAG).",
 "USB gadget: Pi = composite device (RNDIS/ECM emergency net + ACM serial + mass-storage for recovery images). Simplest power = the port's own VBUS —",
 "     a plain USB-A↔micro-USB cable powers the Pi AND carries the data (no Schottky, no back-power risk). A 12V→5V buck is only for a Zero 2 W / independent power.",
 "WiFi AP: hostapd + dnsmasq on wlan0 = always-on management SSID for out-of-band control. Run the Zero W AP-only (concurrent AP+STA on",
 "     the BCM43438 is unreliable) — the fallback when all other ten64 connectivity is down.",
 "RECOVERY, deeper: P6.24/ADMIN is a software IRQ; the real recovery boot is MCU RCW_SRC_SEL / U-Boot `run bootcmd_recovery` — the BMC",
 "     triggers that over the CONSOLE (interrupt U-Boot → select recovery) or via ten64-controller once the ten64 is up.",
 "LEVELS: P6 + Pi GPIO are 3.3 V → direct, no shift. USB is standard 5 V VBUS + data. ONLY J3 JTAG is 1.8 V → the shifter above is the sole shifter.",
]
for i,n in enumerate(notes):
    yy = NY+50 + i*22
    if not n.startswith("     "):
        add(f'<circle cx="66" cy="{yy-4}" r="3" fill="{INK}"/>')
    text(80, yy, n, size=11.5)

add("</svg>")
OUT.write_text("\n".join(s))
print(f"wrote {OUT} ({OUT.stat().st_size} bytes), height {H}")
