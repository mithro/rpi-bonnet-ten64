#!/usr/bin/env python3
"""Ten64 P6 control-header breakout, physical 2x13 layout, harness wire colours."""
from pathlib import Path
import html

W = 1080
OUT = Path(__file__).resolve().parent.parent / "ten64-p6-breakout-bmc.svg"
INK="#1a1a1a"; MUTE="#6a6a6a"
LIGHT={"#ffffff","#e3b300","#9aa0a6"}

# assigned pin -> (wire hex, colour name, function)
WIRE = {
 # GPS — u-blox 7  (UART0 = /dev/ttyS1)
 5:("#1f6fe0","Blue","GPS TXD -> ten64 RX (UART0_TXD)"),
 7:("#e3b300","Yellow","GPS RXD <- ten64 TX (UART0_RXD)"),
 15:("#d0021b","Red","GPS VCC (+3.3 V)"),
 17:("#2f9e44","Green","GPS PPS (GPIO_A)"),
 25:("#111111","Black","GPS GND"),
 # BMC — Pi Zero W, Group A  (CONSOLE = /dev/ttyS0)
 2:("#111111","Black","BMC GND (Pi 9)"),
 4:("#8e44ad","Purple","BMC power (Pi 11)"),
 6:("#1f6fe0","Blue","BMC reset (Pi 13)"),
 11:("#9aa0a6","Grey","BMC console TXD (Pi 10)"),
 13:("#ffffff","White","BMC console RXD (Pi 8)"),
 24:("#2f9e44","Green","BMC ADMIN/recovery (Pi 15)"),
}
BASE = {
 1:"GND",2:"GND",3:"UART0_CTS",4:"PWR_BTN_N",5:"UART0_TXD",6:"RST_BTN_N",
 7:"UART0_RXD",8:"I2C1_SDA",9:"UART0_RTS",10:"I2C1_SCL",11:"CONSOLE_TXD (UART1)",
 12:"I2C4_SCL",13:"CONSOLE_RXD (UART1)",14:"I2C4_SDA",15:"+3.3V",16:"+3.3V",
 17:"GPIO_A",18:"GPIO_B",19:"GPIO_C",20:"GPIO_D",21:"GPIO_E",22:"GPIO_F",
 23:"GPIO_G",24:"GPIO_H (ADMIN)",25:"GND",26:"GND",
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

text(W/2,34,"Ten64 GPIO breakout — P6 control header (GPS + BMC harness colours)",size=20,anchor="middle",weight="bold")
text(W/2,55,"Two devices tap this header: the u-blox 7 GPS (UART0 + PPS + power) and the Pi-Zero BMC (console + power/reset/recovery). Pin 1 = square pad.",
     size=12,anchor="middle",color=MUTE)
text(W/2,74,"JTAG (BMC Group B) is NOT here — it goes to the separate J3 header via the TXS0108E. Colours repeat across the two harnesses — read by pin.",
     size=11.5,anchor="middle",color=MUTE)

padw,padh=32,22; pitch=32
y0=118
colLx, colRx = 500, 540
bodyx=colLx-6; bodyw=(colRx+padw+6)-bodyx
rect(bodyx, y0-12, bodyw, 13*pitch+2, "#2b2b2b", "#000", 1.5, 8)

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

for i in range(13):
    y=y0+i*pitch
    pin(colLx, y, 2*i+1, True)
    pin(colRx, y, 2*i+2, False)

text(colLx-16, y0-22, "▼ pin 1 (square)", size=11, anchor="end", color="#c0392b", weight="bold")
text(colLx-16, y0-8, "odd · TOWARDS ETHERNET", size=10, anchor="end", color=MUTE)
text(colRx+padw+16, y0-22, "even →", size=11, anchor="start", color=MUTE)

notes=[
 "GPS (u-blox 7 · /dev/ttyS1 · UART0):  Blue→5 (GPS TXD→ten64 RX) · Yellow→7 (GPS RXD←ten64 TX) · Red→15 VCC · Green→17 PPS (GPIO_A) · Black→25 GND.",
 "P6 UART pins are named DEVICE-side (Traverse): pin 5 “UART0_TXD” = the device’s TX = ten64’s RX. Match name-to-name — do NOT re-cross the pair.",
 "BMC (Pi Zero W · /dev/ttyS0 · CONSOLE):  Grey→11 (console TXD) · White→13 (console RXD) · Purple→4 (power) · Blue→6 (reset) · Green→24 (ADMIN) · Black→2 (GND).",
 "The two coexist — no pin conflict: GPS uses UART0 (5/7) + 15/17/25; BMC uses CONSOLE (11/13) + 4/6/24/2. Colours (Blue, Green, Black) recur across the two harnesses.",
 "JTAG (BMC Group B) is NOT on this breakout — it uses the on-board J3 (10-pin 1.27 mm Cortex) via the TXS0108E; see the JTAG level-shift diagram.",
]
bottom = draw_notes(notes, y0+13*pitch+18)
H = int(bottom + 22)
head=(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif">'
      f'<rect x="0" y="0" width="{W}" height="{H}" rx="10" fill="#ffffff" stroke="#cfcfcf" stroke-width="2"/>')
OUT.write_text(head+"\n"+"\n".join(s)+"\n</svg>\n")
print(f"wrote {OUT} (H={H})")
