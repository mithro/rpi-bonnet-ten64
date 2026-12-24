#!/usr/bin/env python3
"""RPi Zero W 40-pin header, physical layout, pads coloured to the harness wire colours."""
from pathlib import Path
import html

W = 1080
OUT = Path(__file__).resolve().parent.parent / "rpi-zero-w-header-bmc.svg"
INK="#1a1a1a"; MUTE="#6a6a6a"
LIGHT={"#ffffff","#e3b300","#9aa0a6"}   # wire colours that need a dark pin-number

# assigned pin -> (wire hex, colour name, function)
WIRE = {
 2:("#e3b300","Yellow","5 V power (buck route only — see notes)"),
 8:("#ffffff","White","console TXD → Ten64 RXD · GPIO14"),
 9:("#111111","Black","GND"),
 10:("#9aa0a6","Grey","console RXD ← Ten64 TXD · GPIO15"),
 11:("#8e44ad","Purple","POWER btn (O-D) · GPIO17"),
 13:("#1f6fe0","Blue","RESET (O-D) · GPIO27"),
 15:("#2f9e44","Green","RECOVERY / ADMIN (O-D) · GPIO22"),
 16:("#e8710a","Orange","TXS OE · GPIO23"),
 17:("#d0021b","Red","3.3 V → TXS VCCB"),
 18:("#8b5a2b","Brown","JTAG nRESET · GPIO24"),
 19:("#ffffff","White","JTAG TDI · GPIO10"),
 20:("#111111","Black","GND"),
 21:("#9aa0a6","Grey","JTAG TDO · GPIO9"),
 22:("#8e44ad","Purple","JTAG TMS · GPIO25"),
 23:("#1f6fe0","Blue","JTAG TCK · GPIO11"),
}
BASE = {
 1:"3.3 V (available)",2:"5 V",3:"GPIO2 (SDA)",4:"5 V",5:"GPIO3 (SCL)",6:"GND",
 7:"GPIO4",8:"GPIO14",9:"GND",10:"GPIO15",11:"GPIO17",12:"GPIO18",13:"GPIO27",
 14:"GND",15:"GPIO22",16:"GPIO23",17:"3.3 V",18:"GPIO24",19:"GPIO10",20:"GND",
 21:"GPIO9",22:"GPIO25",23:"GPIO11",24:"GPIO8 (CE0)",25:"GND",26:"GPIO7 (CE1)",
 27:"GPIO0 (ID_SD)",28:"GPIO1 (ID_SC)",29:"GPIO5",30:"GND",31:"GPIO6",32:"GPIO12",
 33:"GPIO13",34:"GND",35:"GPIO19",36:"GPIO16",37:"GPIO26",38:"GPIO20",39:"GND",40:"GPIO21",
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

text(W/2,34,"Raspberry Pi Zero W — 40-pin header (harness wire colours)",size=20,anchor="middle",weight="bold")
text(W/2,55,"Each pad IS its wire colour. Group A (pins 2–15) → Ten64 P6 direct · Group B (pins 16–23) → J3 via the TXS0108E.",
     size=12.5,anchor="middle",color=MUTE)
text(W/2,74,"Colours repeat between the two ribbons — read them by pin position. Pin 1 = square pad, at the microSD-card end.",
     size=11.5,anchor="middle",color=MUTE)

padw,padh=32,22; pitch=32
y0=118
colLx, colRx = 500, 540
bodyx=colLx-6; bodyw=(colRx+padw+6)-bodyx
rect(bodyx, y0-12, bodyw, 20*pitch+2, "#2b2b2b", "#000", 1.5, 8)

def pin(px, y, num, left):
    if num in WIRE:
        hexc,name,func = WIRE[num]
        fill=hexc; border="#333"; numc="#111" if hexc in LIGHT else "#fff"
        label=f"{name} · {func}"; lcol=INK; lw="bold"; lsz=12
    else:
        fill="#f4f4f4"; border="#bbb"; numc="#777"; label=BASE[num]; lcol=MUTE; lw="normal"; lsz=11
    rx = 0 if num==1 else 4
    rect(px,y,padw,padh,fill,border,1.7,rx)
    text(px+padw/2,y+15,str(num),size=12,anchor="middle",weight="bold",color=numc)
    lx = px-16 if left else px+padw+16
    anc="end" if left else "start"
    text(lx,y+15,label,size=lsz,anchor=anc,color=lcol,weight=lw)

for i in range(20):
    y=y0+i*pitch
    pin(colLx, y, 2*i+1, True)
    pin(colRx, y, 2*i+2, False)

text(colLx-16, y0-22, "▼ pin 1 (square)", size=11, anchor="end", color="#c0392b", weight="bold")
text(colRx+padw+16, y0-22, "even →", size=11, anchor="start", color=MUTE)
text(colLx-16, y0-8, "odd", size=10, anchor="end", color=MUTE)

notes=[
 "Pad colour = the harness wire colour.  Group A → Ten64 P6 direct: Yellow=5V · Black=GND(9) · White=8 · Grey=10 · Purple=11 · Blue=13 · Green=15.",
 "Group B → J3 via the TXS0108E: Orange=16 · Red=17 · Brown=18 · White=19 · Black=20 · Grey=21 · Purple=22 · Blue=23.",
 "POWER WITHOUT A BUCK: leave pin 2 (Yellow) UNUSED and power the Pi from the internal USB port's 5 V VBUS over the OTG cable — the Ten64 host powers it.",
 "Two black GNDs, one per ribbon (pin 9 = group A, pin 20 = group B); both are common ground — tie to the Ten64 GND. Console = /dev/ttyAMA0 (disable-bt).",
]
bottom = draw_notes(notes, y0+20*pitch+18)
H = int(bottom + 22)
head=(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif">'
      f'<rect x="0" y="0" width="{W}" height="{H}" rx="10" fill="#ffffff" stroke="#cfcfcf" stroke-width="2"/>')
OUT.write_text(head+"\n"+"\n".join(s)+"\n</svg>\n")
print(f"wrote {OUT} (H={H})")
