#!/usr/bin/env python3
"""Ten64 J3 — ARM 10-pin Cortex Debug JTAG, LANDSCAPE physical layout (auto-wrapped notes)."""
from pathlib import Path
import html

W = 1020
OUT = Path(__file__).resolve().parent.parent / "ten64-j3-jtag-bmc.svg"
INK="#1a1a1a"; MUTE="#6a6a6a"
LIGHTNUM={"#ffffff","#9aa0a6","#dcdcdc"}

PIN = {
 1:("#d0021b","VTREF","pin 1 · 1.8 V"),
 3:("#111111","GND","pin 3"),
 5:("#111111","GND","pin 5"),
 7:("#dcdcdc","KEY","pin 7 · NC"),
 9:("#111111","GNDdet","pin 9 · →GND"),
 2:("#8e44ad","TMS","pin 2 · purple"),
 4:("#1f6fe0","TCK","pin 4 · blue"),
 6:("#9aa0a6","TDO","pin 6 · grey"),
 8:("#ffffff","TDI","pin 8 · white"),
 10:("#8b5a2b","nRESET","pin 10 · brown"),
}

s=[]
def add(x): s.append(x)
def esc(t): return html.escape(str(t), quote=True)
def text(x,y,t,size=13,anchor="start",color=INK,weight="normal"):
    add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}" '
        f'font-weight="{weight}" font-family="\'DejaVu Sans\',\'Segoe UI\',Arial,sans-serif">{esc(t)}</text>')
def rect(x,y,w,h,fill,stroke,sw=1.5,rx=4):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

def wrap(t, maxc):
    out=[]; cur=""
    for w in t.split(" "):
        if not cur: cur=w
        elif len(cur)+1+len(w) <= maxc: cur+=" "+w
        else: out.append(cur); cur=w
    if cur: out.append(cur)
    return out

def draw_notes(notes, NY, title="Notes"):
    """word-wrap notes to the box width, size the box to fit, return the box bottom Y."""
    MAXC = int((W-150)/6.6)
    wl=[]
    for n in notes:
        for j,ln in enumerate(wrap(n, MAXC)):
            wl.append((ln, j==0))
    boxh = 40 + len(wl)*20 + 6
    rect(40, NY, W-80, boxh, "#f4f7fa", "#cdd6df", 1.5, 8)
    text(60, NY+24, title, size=13.5, weight="bold")
    yy = NY+48
    for ln, first in wl:
        if first: add(f'<circle cx="66" cy="{yy-4}" r="3" fill="{INK}"/>')
        text(80, yy, ln, size=11.5)
        yy += 20
    return NY + boxh

# ---- diagram ----
text(W/2,32,"Ten64 J3 — ARM 10-pin Cortex Debug JTAG (physical footprint · notch · wire colours)",size=18,anchor="middle",weight="bold")
text(W/2,53,"1.27 mm shrouded/keyed · 1.8 V · mounted LANDSCAPE (5×2) with the keyway notch on the top edge. Looking at the header from above.",
     size=11.5,anchor="middle",color=MUTE)
text(W/2,71,"Odd pins (1/3/5/7/9) = top row (VTREF/GND/KEY); even (2/4/6/8/10) = bottom row (TMS/TCK/TDO/TDI/nRESET). Group B colours via the TXS0108E.",
     size=11.5,anchor="middle",color=MUTE)

SX, SW = 280, 460
SY, SH = 190, 132
NW, ND = 36, 15
ncx = SX+SW/2
add(f'<path d="M {SX} {SY} L {ncx-NW/2} {SY} L {ncx-NW/2} {SY+ND} '
    f'L {ncx+NW/2} {SY+ND} L {ncx+NW/2} {SY} L {SX+SW} {SY} '
    f'L {SX+SW} {SY+SH} L {SX} {SY+SH} Z" fill="#eef1f4" stroke="#2b2b2b" stroke-width="2.4"/>')
text(ncx, 120, "notch (polarising key)", size=11, anchor="middle", color="#c0392b", weight="bold")
add(f'<path d="M {ncx} 126 L {ncx} {SY+ND-1}" stroke="#c0392b" stroke-width="1" stroke-dasharray="2 2"/>')

padw,padh=34,28
cols=[SX+56+i*88 for i in range(5)]
yT, yB = SY+22, SY+70
def pin(px,y,num):
    hexc = PIN[num][0]
    numc = "#111" if hexc in LIGHTNUM else "#fff"
    rx = 0 if num==1 else 5
    rect(px,y,padw,padh,hexc,"#333",1.8,rx)
    text(px+padw/2,y+18,str(num),size=13,anchor="middle",weight="bold",color=numc)

for i,cx in enumerate(cols):
    top, bot = 2*i+1, 2*i+2
    pin(cx, yT, top); pin(cx, yB, bot)
    ccx=cx+padw/2
    _,tf,tsub = PIN[top]
    text(ccx, 158, tf, size=12.5, anchor="middle", weight="bold")
    text(ccx, 173, tsub, size=10, anchor="middle", color=MUTE)
    _,bf,bsub = PIN[bot]
    text(ccx, SY+SH+22, bf, size=12.5, anchor="middle", weight="bold")
    text(ccx, SY+SH+37, bsub, size=10, anchor="middle", color=MUTE)
text(SX-8, yT+18, "pin 1 ▸", size=11, anchor="end", color="#c0392b", weight="bold")

# ---- notes ----
notes=[
 "Wire colours (Group B, via the TXS0108E): TMS→2 Purple · TCK→4 Blue · TDO→6 Grey · TDI→8 White · nRESET→10 Brown.",
 "Power / ground: VTREF 1.8 V→pin 1 (→ shifter VCCA) · GND→pins 3/5/9 · pin 7 = KEY (no connect).",
 "Each wire continues through the TXS0108E to the Pi 3.3 V side in the same colour — see the JTAG level-shift diagram.",
 "⚠ Pin 1 shown top-left (ARM standard, notch up). CONFIRM against the board’s square / pin-1 pad before crimping — the footprint alone can’t rule out a 180° flip.",
]
bottom = draw_notes(notes, SY+SH+58)
H = int(bottom + 22)

head=(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif">'
      f'<rect x="0" y="0" width="{W}" height="{H}" rx="10" fill="#ffffff" stroke="#cfcfcf" stroke-width="2"/>')
OUT.write_text(head+"\n"+"\n".join(s)+"\n</svg>\n")
print(f"wrote {OUT} (H={H})")
