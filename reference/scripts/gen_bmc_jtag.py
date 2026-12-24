#!/usr/bin/env python3
"""JTAG level-shift detail: RPi Zero W <-> Ten64 J3 via DIGISHUO TXS0108E (Option A)."""
from pathlib import Path
import html

W = 1160
OUT = Path(__file__).resolve().parent.parent / "ten64-bmc-jtag-levelshift.svg"
C_OUT="#2f7d32"; C_IN="#1565c0"; C_RST="#c76a00"; C_PWR="#c0392b"; C_18="#7d3c98"
INK="#1a1a1a"; MUTE="#6a6a6a"; BOXBG="#f4f7fa"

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
def dot(x,y,color,r=4):
    add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="#333" stroke-width="0.6"/>')
WBLU="#1f6fe0"; WPUR="#8e44ad"; WWHT="#ffffff"; WGRY="#9aa0a6"; WBRN="#8b5a2b"
LIGHT={WWHT,WGRY}
def wline(x1,y1,x2,y2,wc,sw=3):
    if wc in LIGHT: line(x1,y1,x2,y2,"#555",sw+2.4)
    line(x1,y1,x2,y2,wc,sw)

def wrap(t, maxc):
    out=[]; cur=""
    for w in t.split(" "):
        if not cur: cur=w
        elif len(cur)+1+len(w) <= maxc: cur+=" "+w
        else: out.append(cur); cur=w
    if cur: out.append(cur)
    return out
def draw_notes(notes, NY, title="Notes"):
    MAXC = int((W-150)/6.6)
    wl=[]
    for n in notes:
        for j,ln in enumerate(wrap(n, MAXC)):
            wl.append((ln, j==0))
    boxh = 40 + len(wl)*20 + 6
    rect(40, NY, W-80, boxh, fill=BOXBG, stroke="#cdd6df", sw=1.5, rx=8)
    text(60, NY+24, title, size=14, weight="bold")
    yy = NY+48
    for ln, first in wl:
        if first: add(f'<circle cx="66" cy="{yy-4}" r="3" fill="{INK}"/>')
        text(80, yy, ln, size=11.5)
        yy += 20
    return NY + boxh
text(W/2,36,"JTAG level-shift  —  RPi Zero W (3.3 V)  ↔  Ten64 J3 (1.8 V)  via DIGISHUO TXS0108E", size=19, anchor="middle", weight="bold")
text(W/2,60,"Option A: OpenOCD bit-bang. TXS0108E needs VCCA ≤ VCCB → A = 1.8 V (Ten64, from J3.1 VTREF), B = 3.3 V (Pi).",
     size=12.5, anchor="middle", color=MUTE)

PIX,PIW = 60,230
SHX,SHW = 430,300
JX,JW = 870,230
BY,BH = 100,330
rect(PIX,BY,PIW,BH,fill="#eef6ef",stroke=C_OUT,sw=1.8)
text(PIX+PIW/2,BY+22,"RPi Zero W · 3.3 V", size=13.5, anchor="middle", weight="bold")
rect(SHX,BY,SHW,BH,fill=BOXBG,stroke=INK,sw=1.8)
text(SHX+SHW/2,BY+20,"DIGISHUO TXS0108E", size=13.5, anchor="middle", weight="bold")
text(SHX+8,BY+38,"B = 3.3 V (VCCB)", size=11, color=C_OUT)
text(SHX+SHW-8,BY+38,"A = 1.8 V (VCCA)", size=11, anchor="end", color=C_18)
rect(JX,BY,JW,BH,fill="#f3edf7",stroke=C_18,sw=1.8)
text(JX+JW/2,BY+22,"Ten64 J3 · ARM Cortex · 1.8 V", size=12.5, anchor="middle", weight="bold")

pR=PIX+PIW; sL=SHX; sR=SHX+SHW; jL=JX
# (piname, dir, jname, colour, channel)
rows=[
 ("GPIO11  TCK",  "→", "J3.4  TCK",    WBLU,"B1—A1 · blue"),
 ("GPIO25  TMS",  "→", "J3.2  TMS",    WPUR,"B2—A2 · purple"),
 ("GPIO10  TDI",  "→", "J3.8  TDI",    WWHT,"B3—A3 · white"),
 ("GPIO9   TDO",  "←", "J3.6  TDO",    WGRY,"B4—A4 · grey"),
 ("GPIO24  nRESET","↔","J3.10 nRESET", WBRN,"B5—A5 · brown"),
]
y0=148; pitch=42
for i,(pn,arr,jn,col,ch) in enumerate(rows):
    y=y0+i*pitch
    tcol="#555" if col in LIGHT else col
    text(PIX+12,y+4,pn,size=12.5,weight="bold")
    text(JX+12,y+4,jn,size=12.5,weight="bold")
    wline(pR,y,sL,y,col); dot(pR,y,col); dot(sL,y,col)
    text((sL+sR)/2,y-4,ch,size=11,anchor="middle",color=tcol,weight="bold")
    line(sL+8,y+8,sR-8,y+8,tcol,1.5)
    wline(sR,y,jL,y,col); dot(sR,y,col); dot(jL,y,col)
    text((pR+sL)/2,y-6,arr,size=15,anchor="middle",color=tcol,weight="bold")
    text((sR+jL)/2,y-6,arr,size=15,anchor="middle",color=tcol,weight="bold")

# power / ref row
text(PIX+12,BY+BH-14,"3V3  →  VCCB",size=11.5,color=C_PWR,weight="bold")
text(JX+12,BY+BH-14,"J3.1 VTREF 1.8 V → VCCA",size=11.5,color=C_18,weight="bold")
text(SHX+SHW/2, BY+BH-42, "OE → 3V3 (enable)  or  a spare GPIO", size=11, anchor="middle", color=MUTE)
text(SHX+SHW/2, BY+BH-24, "common GND: J3.3/5", size=11, anchor="middle", color=MUTE)

# J3 pinout legend
LY=BY+BH+30
text(PIX, LY, "J3 — ARM 10-pin Cortex (1.27 mm), looking at the header:", size=12.5, weight="bold")
pins=[("1","VTREF 1.8V"),("2","TMS"),("3","GND"),("4","TCK"),("5","GND"),
      ("6","TDO"),("7","KEY / NC"),("8","TDI"),("9","GNDdetect"),("10","nRESET")]
gx=PIX; gy=LY+16; cw=205
for i,(pn,nm) in enumerate(pins):
    col=0 if i%2==0 else 1; rowi=i//2
    x=gx+col*cw; yy=gy+rowi*24
    rect(x,yy-13,20,18,fill="#fff",stroke=INK,sw=1)
    text(x+10,yy,pn,size=11,anchor="middle",weight="bold")
    text(x+28,yy,nm,size=11.5)
text(gx+cw*2+40, gy+2, "pin 1 by the keyway; match your", size=11, color=MUTE)
text(gx+cw*2+40, gy+20, "1.27 mm ribbon’s red stripe to pin 1.", size=11, color=MUTE)
text(gx+cw*2+40, gy+38, "Uses 5 of the module’s 8 channels.", size=11, color=MUTE)

# notes
notes=[
 "DIGISHUO TXS0108E = 8-channel auto-direction. The TXS family is open-drain-safe and tolerates the J3 pull-ups (unlike TXB) — nRESET passes fine.",
 "VCCA ≤ VCCB is mandatory → A side = 1.8 V (Ten64), B side = 3.3 V (Pi). Do NOT swap: 3.3 V on VCCA would over-drive the 1.8 V LS1088A JTAG pads.",
 "Keep the clock LOW: OpenOCD `adapter speed 100` … ≤ ~1 MHz. The auto-direction one-shot + internal ~10 kΩ pull-ups are the limiter; bring-up needs no speed.",
 "OE: tie HIGH to VCCB to enable. Better — wire OE to a spare Pi GPIO (e.g. GPIO23/pin 16) and assert only around a debug session, so JTAG sits Hi-Z on normal boots.",
 "VCCA is drawn from J3.1 VTREF (1.8 V) — a tiny load. If a line is flaky even slow, that is the TXS limit: the directional build (74LVC8T245+74LVC1T45+BSS138) is the upgrade.",
]
bottom = draw_notes(notes, LY+150)
H = int(bottom + 22)
head=(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif">'
      f'<rect x="0" y="0" width="{W}" height="{H}" rx="10" fill="#ffffff" stroke="#cfcfcf" stroke-width="2"/>')
OUT.write_text(head+"\n"+"\n".join(s)+"\n</svg>\n")
print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")
