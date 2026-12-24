#!/usr/bin/env python3
"""TXS0108E level-shifter module (HW-221) JTAG wiring: A→Ten64 J3 (1.8V), B→Pi (3.3V)."""
from pathlib import Path
import html

W = 1240
OUT = Path(__file__).resolve().parent.parent / "ten64-txs0108e-wiring.svg"
INK="#1a1a1a"; MUTE="#6a6a6a"
BOARD="#1e5b8f"; BOARDB="#0e3a5f"; SILK="#eaf2fa"
UNUSED="#cfd6de"
def txtcol(h): return {"#ffffff":"#555","#9aa0a6":"#666",UNUSED:"#8a93a0"}.get(h,h)

# per column: top pin, top wire, top (func,dest) ; bottom pin, bottom wire, (func,dest)
COLS = [
 # name_top, wire_top, func_top, dest_top,   name_bot, wire_bot, func_bot, dest_bot
 ("VB","#d0021b","VCCB 3.3 V","← Pi 3V3",     "VA","#d0021b","VCCA 1.8 V","← J3.1 VTREF"),
 ("B1","#1f6fe0","TCK","→ Pi GPIO11",         "A1","#1f6fe0","TCK","→ J3.4"),
 ("B2","#8e44ad","TMS","→ Pi GPIO25",         "A2","#8e44ad","TMS","→ J3.2"),
 ("B3","#ffffff","TDI","→ Pi GPIO10",         "A3","#ffffff","TDI","→ J3.8"),
 ("B4","#9aa0a6","TDO","→ Pi GPIO9",          "A4","#9aa0a6","TDO","→ J3.6"),
 ("B5","#8b5a2b","nRESET","→ Pi GPIO24",      "A5","#8b5a2b","nRESET","→ J3.10"),
 ("B6",UNUSED,"—","",                         "A6",UNUSED,"—",""),
 ("B7",UNUSED,"—","",                         "A7",UNUSED,"—",""),
 ("B8",UNUSED,"—","",                         "A8",UNUSED,"—",""),
 ("GND","#111111","GND","→ common",           "OE","#e8710a","OE","→ VB / GPIO23"),
]

s=[]
def add(x): s.append(x)
def esc(t): return html.escape(str(t), quote=True)
def text(x,y,t,size=13,anchor="start",color=INK,weight="normal"):
    add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}" '
        f'font-weight="{weight}" font-family="\'DejaVu Sans\',\'Segoe UI\',Arial,sans-serif">{esc(t)}</text>')
def rect(x,y,w,h,fill,stroke,sw=1.5,rx=4):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def line(x1,y1,x2,y2,color,sw=2.5):
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}" stroke-linecap="round"/>')
def hole(cx,cy,r):
    add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#dfe7ee" stroke="{BOARDB}" stroke-width="2"/>')
    add(f'<circle cx="{cx}" cy="{cy}" r="{r-6}" fill="#cbd5df" stroke="none"/>')

def wrap(t,maxc):
    out=[]; cur=""
    for w in t.split(" "):
        if not cur: cur=w
        elif len(cur)+1+len(w)<=maxc: cur+=" "+w
        else: out.append(cur); cur=w
    if cur: out.append(cur)
    return out
def draw_notes(notes, NY, title="Notes"):
    MAXC=int((W-150)/6.6); wl=[]
    for n in notes:
        for j,ln in enumerate(wrap(n,MAXC)): wl.append((ln,j==0))
    boxh=40+len(wl)*20+6
    rect(40,NY,W-80,boxh,"#f4f7fa","#cdd6df",1.5,8)
    text(60,NY+24,title,size=13.5,weight="bold")
    yy=NY+48
    for ln,first in wl:
        if first: add(f'<circle cx="66" cy="{yy-4}" r="3" fill="{INK}"/>')
        text(80,yy,ln,size=11.5); yy+=20
    return NY+boxh

# ---- header ----
text(W/2,34,"TXS0108E level shifter (HW-221) — JTAG wiring",size=20,anchor="middle",weight="bold")
text(W/2,55,"Top = B side (3.3 V) → Raspberry Pi · Bottom = A side (1.8 V) → Ten64 J3.  VCCA ≤ VCCB (VA = 1.8 V, VB = 3.3 V).",
     size=12.5,anchor="middle",color=MUTE)
text(W/2,73,"5 of 8 channels used (TCK/TMS/TDI/TDO/nRESET) — same signal & colour on both sides. OE enables the outputs.",
     size=11.5,anchor="middle",color=MUTE)

# ---- board ----
BX,BW,BY,BH = 90,1060,190,196
rect(BX,BY,BW,BH,BOARD,BOARDB,3,12)
text(BX+BW-14,BY+BH/2,"HW-221",size=13,anchor="end",color=SILK,weight="bold")
# chip
cy=BY+BH//2
rect(500,cy-38,240,76,"#141414","#000",1.5,4)
text(620,cy-2,"TXS0108E",size=15,anchor="middle",color="#e8e8e8",weight="bold")
text(620,cy+18,"(YF08E)",size=11,anchor="middle",color="#b8b8b8")
hole(250,cy,18); hole(990,cy,18)

cols=[BX+70+i*106 for i in range(10)]
padw,padh=34,26
yT, yB = BY+12, BY+BH-12-padh          # top pad y, bottom pad y (near edges)

def pad(cx,y,name,wire,anchor_lbl_y):
    numc = "#111" if wire in ("#ffffff","#9aa0a6",UNUSED) else "#fff"
    rect(cx-padw/2,y,padw,padh,wire,"#333",1.8,4)
    text(cx,anchor_lbl_y,name,size=12,anchor="middle",color=SILK,weight="bold")

for i,cx in enumerate(cols):
    nt,wt,ft,dt, nb,wb,fb,db = COLS[i]
    pad(cx,yT,nt,wt,yT+padh+16)          # top pad + silk label below it
    pad(cx,yB,nb,wb,yB-8)                # bottom pad + silk label above it
    # top callout (above board) + tick
    if ft!="—":
        line(cx,BY,cx,BY-14,wt if wt not in("#ffffff",) else "#888",2.2)
        text(cx,BY-38,ft,size=12,anchor="middle",color=txtcol(wt),weight="bold")
        text(cx,BY-22,dt,size=10,anchor="middle",color=MUTE)
    else:
        text(cx,BY-28,"(spare)",size=9.5,anchor="middle",color="#9aa0a6")
    # bottom callout (below board) + tick
    if fb!="—":
        line(cx,BY+BH,cx,BY+BH+14,wb if wb not in("#ffffff",) else "#888",2.2)
        text(cx,BY+BH+34,fb,size=12,anchor="middle",color=txtcol(wb),weight="bold")
        text(cx,BY+BH+50,db,size=10,anchor="middle",color=MUTE)
    else:
        text(cx,BY+BH+34,"(spare)",size=9.5,anchor="middle",color="#9aa0a6")

text(BX+8,BY-54,"B side · 3.3 V → Raspberry Pi ▲",size=12,anchor="start",color=INK,weight="bold")
text(BX+8,BY+BH+70,"A side · 1.8 V → Ten64 J3 ▼",size=12,anchor="start",color=INK,weight="bold")

# ---- notes ----
notes=[
 "A-side = 1.8 V (VA ← J3.1 VTREF) → Ten64 J3.  B-side = 3.3 V (VB ← Pi 3V3) → Pi GPIO.  VCCA ≤ VCCB — do NOT swap (3.3 V on VA over-drives the 1.8 V J3).",
 "Channels used: A1/B1=TCK · A2/B2=TMS · A3/B3=TDI · A4/B4=TDO · A5/B5=nRESET (same colour both sides). B6–B8 / A6–A8 are spare.",
 "OE: tie HIGH to VB (3.3 V) to enable the shifter, or wire OE to a spare Pi GPIO (GPIO23/pin 16) to keep JTAG Hi-Z except during a debug session.",
 "GND (top-right pin) = common ground — join Pi GND and J3 GND here. Keep OpenOCD `adapter speed` ≤ ~1 MHz. Far ends: see the Pi-header and J3 diagrams.",
]
bottom = draw_notes(notes, BY+BH+80)
H = int(bottom + 22)
head=(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif">'
      f'<rect x="0" y="0" width="{W}" height="{H}" rx="10" fill="#ffffff" stroke="#cfcfcf" stroke-width="2"/>')
OUT.write_text(head+"\n"+"\n".join(s)+"\n</svg>\n")
print(f"wrote {OUT} (H={H})")
