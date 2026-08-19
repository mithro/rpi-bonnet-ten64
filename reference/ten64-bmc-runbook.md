# Ten64 BMC — Raspberry Pi Zero W runbook

Turn a **Raspberry Pi Zero W** into an always-on management controller (a "BMC")
for the Traverse Ten64: **serial-console crash capture**, **power / reset /
recovery** control, **JTAG** via OpenOCD, a **USB-OTG gadget** link, and an
**out-of-band WiFi AP**. Wiring: [`ten64-bmc-wiring.svg`](ten64-bmc-wiring.svg);
JTAG level-shift detail: [`ten64-bmc-jtag-levelshift.svg`](ten64-bmc-jtag-levelshift.svg).

> **Status (2026-08-17): design / build.** JTAG = **Option A** (Pi GPIO bit-bang
> + 1.8 V level shifter). The Ten64 internal USB is a **standard USB-A host port**
> → connect with a micro-USB-OTG → USB-A cable. Complements the GPS work on this page.

Ten64-side facts are from the published Rev C schematic + Traverse docs:
the power/reset/recovery lines terminate on an onboard **NXP LPC804** MCU; the
internal USB hangs off the **Microchip USB5744** hub; JTAG is **J3**, a 10-pin
1.27 mm ARM Cortex header at **1.8 V**, protocol JTAG (not SWD).

---

## 1. Architecture

```
      5 V ← internal-USB VBUS (host-powered)
                       │
   ┌───────────────────▼──────────────────────┐         ┌──────────────────┐
   │            RPi Zero W  (BMC)              │  wlan0  │  admin laptop /   │
   │                                          │◀── AP ─▶│  phone (OOB)      │
   │  ttyAMA0 ── conserver ── /var/log        │         └──────────────────┘
   │  GPIO ODrain ── power/reset/recovery     │
   │  GPIO ── level-shift 1.8V ── OpenOCD     │
   │  OTG ── g_ether+acm+ms (composite)       │
   └───┬─────┬──────────┬───────────┬─────────┘
       │     │          │           │
   console  P6 btns   J3 JTAG    Internal-USB (USB-A)
   (P6.11/13)(4/6/24) (1.8V)     (USB5744 hub)
       ▼     ▼          ▼           ▼
   ┌──────────────────────────────────────────┐
   │                 Ten64                     │
   └──────────────────────────────────────────┘
```

- **Pi powered from the internal USB port's 5 V VBUS** over the OTG cable — the
  Ten64 host powers it, **no extra part** (Zero W fits the ~500 mA port budget). The
  ATX 5VSB / 3V3_ALW standby rails are ATX-only and unused here. To keep the Pi
  independent of the Ten64's power (or to run a Zero 2 W), use a **12 V→5 V buck**
  off the barrel input (VIN) instead — see §3.
- Everything is 3.3 V CMOS **except J3 JTAG (1.8 V)** and USB (5 V) — the only
  level shifter in the whole build is on JTAG.

## 2. Bill of materials

| Item | Notes |
|------|-------|
| Raspberry Pi Zero W (or **Zero 2 W** — quad-core, more headroom; same header + OTG) | Pi OS Lite (Bookworm) |
| Level shifter: **DIGISHUO TXS0108E** 8-channel module | 5-pack; uses 1 board (5 of 8 ch). Keep JTAG clock ≤ ~1 MHz |
| Resistors | 330 Ω series on each button line; 10 k as needed |
| micro-USB-OTG → **USB-A** cable | to the internal USB-A port — powers the Pi **and** carries gadget data (§8) |
| 10-pin **1.27 mm** ARM Cortex ribbon + 1.27 mm→0.1″ breakout | to **J3** (populated) |
| Dupont jumpers to P6 (or the PCBWay breakout) | signal/control wiring |
| *(optional)* **12 V→5 V buck** + inline fuse; 12 V pigtail to ATX **P2** header | only if NOT USB-powering the Pi (Zero 2 W / independent) |

## 3. Wiring

See [`ten64-bmc-wiring.svg`](ten64-bmc-wiring.svg) for the full picture and
[`rpi-zero-w-header-bmc.svg`](rpi-zero-w-header-bmc.svg) for the **Pi 40-pin
header in physical layout** with these assignments colour-coded in place.

| Function | Ten64 | Pi (BCM / phys) | Level |
|----------|-------|-----------------|-------|
| Console out | P6.11 CONSOLE_TXD | GPIO15 RXD (pin 10) | 3.3 V |
| Console in  | P6.13 CONSOLE_RXD | GPIO14 TXD (pin 8)  | 3.3 V |
| Power btn   | P6.4  PWR_BTN_N   | GPIO17 (pin 11) open-drain | 3.3 V |
| Reset btn   | P6.6  RST_BTN_N   | GPIO27 (pin 13) open-drain | 3.3 V |
| Recovery/ADMIN | P6.24 GPIO_H   | GPIO22 (pin 15) open-drain | 3.3 V |
| JTAG TCK | J3.4 | GPIO11 (pin 23) | **1.8 V via shifter** |
| JTAG TMS | J3.2 | GPIO25 (pin 22) | via shifter |
| JTAG TDI | J3.8 | GPIO10 (pin 19) | via shifter |
| JTAG TDO | J3.6 | GPIO9  (pin 21) | via shifter |
| JTAG nRESET | J3.10 | GPIO24 (pin 18) | via shifter (open-drain) |
| JTAG VTREF/GND | J3.1 / 3 / 5 | shifter Vref_low / GND | 1.8 V ref |
| USB data/power | int-USB (USB-A) | OTG micro-USB | 5 V |
| BMC power | **internal USB port 5 V VBUS** (host-powered) | over the OTG cable | 5 V |

**Common ground everywhere.** Never drive the button lines HIGH — open-drain only (§6).

> **Powering the Pi.** Simplest, **no extra part**: power the Pi **from the internal
> USB port's 5 V VBUS** over the OTG gadget cable — the Ten64 host powers it (Zero W
> ~150 mA fits the port's ~500 mA budget). The Pi then tracks the Ten64's power: it
> survives soft-resets (the hub VBUS isn't in the SoC reset domain) and drops only on
> a full mains cycle — fine on a barrel-powered box. **Alternative** (Zero 2 W, or to
> keep the Pi independent): a **12 V→5 V buck** off VIN — the barrel `DC_IN` and the
> unused ATX **P2** header 12 V pins are the same net (P2 5/6 = 12 V, 1/2/4 = GND);
> add a small inline fuse. The ATX 5VSB / 3V3_ALW / 5V0_ALW standby rails are ATX-only
> (≤ 250 mA, shared with the MCU/RTC) — don't use them.

**Harness wire colours** (as wired — see the header diagram). *Group A → Ten64 P6
direct:* Yellow = 5 V (buck route only), Black = GND (pin 9), White = pin 8, Grey =
pin 10, Purple = pin 11, Blue = pin 13, Green = pin 15. *Group B → J3 via the
TXS0108E:* Orange = pin 16 (OE), Red = pin 17 (3V3), Brown = pin 18 (nRST), White =
pin 19 (TDI), Black = pin 20 (GND), Grey = pin 21 (TDO), Purple = pin 22 (TMS),
Blue = pin 23 (TCK). Colours recur across the two ribbons — read them by pin.

## 4. Pi OS base config

`/boot/firmware/config.txt`:
```ini
enable_uart=1
dtoverlay=disable-bt      # move the real PL011 to GPIO14/15 → /dev/ttyAMA0 (stable)
dtoverlay=dwc2            # USB-OTG gadget
```
`/boot/firmware/cmdline.txt`: **remove** any `console=serial0,115200` /
`console=ttyAMA0` token (ttyAMA0 talks to the Ten64, it is not a Pi login), and
add `modules-load=dwc2`. Then:
```bash
sudo systemctl disable --now serial-getty@ttyAMA0.service   # no Pi login on the console line
sudo systemctl disable --now hciuart.service bluetooth.service
```

## 5. Serial console capture (conserver → crash/panic logs)

The Ten64 boots with `console=ttyS0,115200`; U-Boot, kernel oops/panic and crash
dumps all appear there. Log it persistently on the Pi.

```bash
sudo apt install conserver-server
```
`/etc/conserver.cf`:
```
config * { }
default full { rw *; }
console ten64 {
    master localhost;
    type device;
    device /dev/ttyAMA0; baud 115200; parity none;
    logfile /var/log/conserver/ten64.log;
    timestamp 1m;                 # idle-mark so gaps are visible
    include full;
}
```
```bash
sudo install -d -o conservr -g conservr /var/log/conserver
sudo systemctl enable --now conserver-server
# attach over the AP:   console -M <pi-ap-ip> ten64      (^Ec.  to detach)
```
- **Persistence:** keep `ten64.log` on the SD (survives Ten64 power loss);
  `logrotate` daily + `copytruncate`. Optionally forward to the central conserver
  (the fleet already logs consoles there — this Pi can be a `master` peer).
- A panic just before power-loss is retained because conserver writes as it reads.

## 6. Power / Reset / Recovery (open-drain, active-low into the LPC804)

Drive LOW = "press", release to Hi-Z = "release". Use libgpiod v2 open-drain so
the pin is **never** driven high into the MCU's pull-up.
`/usr/local/sbin/ten64-bmc` (`uv run` or a venv with `gpiod>=2`):
```python
#!/usr/bin/env python3
"""ten64-bmc: press the Ten64 power/reset/recovery lines (open-drain, active-low)."""
import sys, time, gpiod
from gpiod.line import Direction, Value, Drive

CHIP = "/dev/gpiochip0"
LINES = {"power": 17, "reset": 27, "recovery": 22}   # BCM numbers

def press(name, seconds):
    off = LINES[name]
    with gpiod.request_lines(CHIP, consumer="ten64-bmc",
            config={off: gpiod.LineSettings(
                direction=Direction.OUTPUT, drive=Drive.OPEN_DRAIN,
                output_value=Value.INACTIVE)}) as req:     # INACTIVE = Hi-Z (released)
        req.set_value(off, Value.ACTIVE)                   # ACTIVE = 0 V (pressed)
        time.sleep(seconds)
        req.set_value(off, Value.INACTIVE)                 # release

CMDS = {                       # name: (line, hold seconds)
    "power":     ("power", 0.2),     # short tap = soft ATX toggle
    "power-off": ("power", 6.0),     # long hold = force off
    "reset":     ("reset", 6.0),     # firmware needs ~5 s
    "recovery":  ("recovery", 0.5),  # ADMIN/recovery interrupt
}
if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in CMDS:
        sys.exit(f"usage: ten64-bmc {{{'|'.join(CMDS)}}}")
    line, secs = CMDS[sys.argv[1]]
    press(line, secs)
    print(f"{sys.argv[1]}: pulsed {line} for {secs}s")
```
> Active-low mapping: the line drive is open-drain, and "pressed" = pulled to GND.
> A ~330 Ω series R (or a 2N7002/BSS138 per line) adds isolation vs the LPC804.

**Enter recovery** (real recovery boot, not just the ADMIN IRQ): the BMC has the
console, so the robust path is via U-Boot — see §10.

## 7. JTAG — Option A: Pi GPIO bit-bang + 1.8 V level shifter

### 7a. Level shifter — DIGISHUO TXS0108E 8-channel module (see `ten64-bmc-jtag-levelshift.svg`)

The **DIGISHUO TXS0108E** module (VCCA / VCCB / OE / GND + A1–A8 / B1–B8). The TXS
family is **open-drain-safe** and tolerant of the target's pull-ups (unlike the TXB
series), so it passes the open-drain nRESET fine. **TXS0108E requires VCCA ≤ VCCB**,
so the **A side is the 1.8 V (Ten64) side** and the **B side is the 3.3 V (Pi) side**:

| Module | Connect |
|--------|---------|
| **VCCA** (low) | 1.8 V ← **J3.1 VTREF** |
| **VCCB** (high) | 3.3 V ← Pi **3V3** (pin 1 / 17) |
| **OE** | tie HIGH to VCCB to enable — or to a spare Pi GPIO (e.g. **GPIO23** / pin 16) for on-demand Hi-Z |
| **GND** | common (Pi GND + J3.3/5) |
| A1 → **J3.4 TCK** | B1 → Pi **GPIO11** (pin 23) |
| A2 → **J3.2 TMS** | B2 → Pi **GPIO25** (pin 22) |
| A3 → **J3.8 TDI** | B3 → Pi **GPIO10** (pin 19) |
| A4 → **J3.6 TDO** | B4 → Pi **GPIO9** (pin 21) |
| A5 → **J3.10 nRESET** | B5 → Pi **GPIO24** (pin 18) |

- ⚠️ **VCCA = 1.8 V, VCCB = 3.3 V — do not swap.** 3.3 V on VCCA would push 3.3 V
  into the 1.8 V LS1088A JTAG pads.
- **Keep the JTAG clock low:** `adapter speed 100` … ≤ ~1 MHz. The TXS auto-direction
  one-shot + internal ~10 kΩ pull-ups are the limiter; bring-up needs no speed.
- **OE-on-GPIO trick:** wire OE to GPIO23 and assert it only around a debug session,
  so the shifter (and JTAG) sits Hi-Z / disconnected during normal boot.
- *Higher-integrity alternative (only if a line is flaky even slow):* a directional
  build — 74LVC8T245 (TCK/TMS/TDI, DIR=A→B) + 74LVC1T45 (TDO, B→A) + BSS138 (nRESET).
  The Digilent **PmodLVLSHFT** is exactly this in a JTAG-labelled board.

### 7b. OpenOCD interface + target

Needs OpenOCD ≥ 0.12 (aarch64 + ADIv6). Pi Zero W = BCM2835.
`/etc/openocd/ten64-bmc.cfg`:
```tcl
# ---- adapter: Raspberry Pi GPIO bit-bang (BCM2835) ----
adapter driver bcm2835gpio
bcm2835gpio peripheral_base 0x20000000          ;# Pi Zero / Zero W / Pi1
bcm2835gpio speed_coeffs 113714 28              ;# from raspberrypi-native.cfg (Pi1/Zero)
bcm2835gpio jtag_nums 11 25 10 9                ;# tck tms tdi tdo
bcm2835gpio srst_num 24
reset_config srst_only srst_open_drain
adapter speed 200                               ;# start slow; raise once stable
transport select jtag

# ---- target: LS1088A (quad Cortex-A53 + CoreSight DAP) ----
# NOTE: IDCODE / dbgbase / CTI base MUST be discovered on YOUR board (see 7c).
set _CHIPNAME ls1088a
jtag newtap $_CHIPNAME cpu -irlen 4 -expected-id 0x00000000   ;# <-- real IDCODE
dap create  $_CHIPNAME.dap -chain-position $_CHIPNAME.cpu
target create $_CHIPNAME.a53.0 aarch64 -dap $_CHIPNAME.dap \
    -ap-num 0 -dbgbase 0x00000000 -cti 0x00000000            ;# <-- from ROM table
```
(Older OpenOCD 0.11 uses the underscore forms: `bcm2835gpio_jtag_nums 11 25 10 9`,
`bcm2835gpio_peripheral_base`, etc. On non-BCM boards use `adapter driver linuxgpiod`.)

### 7c. Bring-up / discovery

```bash
# 1) chain + IDCODE (fill -expected-id above):
openocd -f /etc/openocd/ten64-bmc.cfg -c 'init; scan_chain; shutdown'
# 2) CoreSight ROM → dbgbase / CTI for each A53:
openocd -f /etc/openocd/ten64-bmc.cfg -c 'init; dap info 0; shutdown'
# 3) halt / inspect:
openocd -f /etc/openocd/ten64-bmc.cfg    # then: telnet localhost 4444 → halt; reg; mdw 0x...
```
Reality: there is **no ready-made Layerscape config** — this is a DIY, last-resort
bring-up/halt-and-inspect tool. Day-to-day recovery is the console (§10).
**J3 is populated** (a **1.27 mm 10-pin ARM Cortex** header) — reach it with a
1.27 mm Cortex ribbon + a 1.27 mm→0.1″ breakout to the shifter; mind pin-1 orientation.

## 8. USB-OTG composite gadget (emergency net + serial + recovery storage)

`dtoverlay=dwc2` + `modules-load=dwc2` (§4). `/usr/local/sbin/ten64-bmc-gadget.sh`:
```bash
#!/bin/bash
set -e
modprobe libcomposite
G=/sys/kernel/config/usb_gadget/ten64bmc
mkdir -p "$G"; cd "$G"
echo 0x1d6b > idVendor; echo 0x0104 > idProduct          # LinuxF / composite
mkdir -p strings/0x409; echo "ten64-bmc" > strings/0x409/product
mkdir -p functions/ecm.usb0                              # emergency network (ECM)
mkdir -p functions/acm.usb0                              # serial console gadget
mkdir -p functions/mass_storage.usb0
echo /srv/recovery.img > functions/mass_storage.usb0/lun.0/file   # serve a recovery image
mkdir -p configs/c.1/strings/0x409; echo "bmc" > configs/c.1/strings/0x409/configuration
ln -sf functions/ecm.usb0          configs/c.1/
ln -sf functions/acm.usb0          configs/c.1/
ln -sf functions/mass_storage.usb0 configs/c.1/
ls /sys/class/udc > UDC                                  # bind → enumerate
ip addr add 10.64.0.1/30 dev usb0 || true                # emergency net for the Ten64
```
- The Ten64 then sees a **USB NIC** (10.64.0.2 via a dnsmasq range on usb0), an
  **ACM serial** device, and a **mass-storage LUN** (recovery image) — all over the
  one cable, even with its normal network dead.
- **VBUS / power (simplest):** power the Pi **from** the port's VBUS — a plain
  USB-A → micro-USB cable both **powers the Pi and carries the gadget data**. No
  Schottky, no VBUS-sense, no back-power risk (the Pi has no other supply). *Only if
  you instead power the Pi from the 12 V buck:* feed the Ten64 VBUS to the Pi OTG
  VBUS through a Schottky diode (Ten64 → Pi) for presence-sense, or use a data-only
  cable and force `dr_mode=peripheral`.

## 9. Out-of-band WiFi AP (hostapd + dnsmasq)

Always-on management SSID so you can reach the BMC when all Ten64 links are down.
Run the Zero W **AP-only** (concurrent AP+STA on the BCM43438 is unreliable).
```ini
# /etc/hostapd/hostapd.conf
interface=wlan0
ssid=ten64-bmc
hw_mode=g
channel=6
wpa=2
wpa_passphrase=<set-a-strong-one>
wpa_key_mgmt=WPA-PSK
rsn_pairwise=CCMP
```
```ini
# /etc/dnsmasq.d/bmc-ap.conf
interface=wlan0
dhcp-range=10.64.9.10,10.64.9.50,255.255.255.0,24h
```
```bash
sudo nmcli con add type wifi ifname wlan0 con-name bmc-ap ssid ten64-bmc \
     802-11-wireless.mode ap ipv4.method shared ipv4.addresses 10.64.9.1/24   # or hostapd+static
sudo systemctl unmask hostapd && sudo systemctl enable --now hostapd dnsmasq
```

## 10. Recovery procedures (in order of preference)

1. **Console-driven (primary):** the BMC holds the console, so interrupt U-Boot's
   autoboot (send a key at the prompt via conserver) and `run bootcmd_recovery`,
   or pick "Built-in recovery" in the boot menu.
2. **ADMIN interrupt:** pulse `ten64-bmc recovery` (P6.24) — a software-defined IRQ
   into Linux (behaviour set by the Ten64 side).
3. **Power-sequenced:** `ten64-bmc power-off` → assert recovery → `ten64-bmc power`.
4. **Deep (MCU):** force the boot source via `RCW_SRC_SEL` with the
   `ten64-controller` utility once the box is reachable (the LPC804 owns it).
   ⚠️ `ten64-controller --fwup-*/--set-*` are dangerous — read before use.

## 11. Verify on the bench before trusting it

- **J3 cable/orientation:** J3 is populated (1.27 mm 10-pin) — confirm pin-1 and the
  Cortex→shifter mapping before powering the JTAG side.
- **Pi power:** the internal USB port supplies enough VBUS current (Zero W ~150 mA
  fits ~500 mA; a Zero 2 W may need the optional 12 V buck off the ATX **P2** header).
- **USB gadget** enumerates when the Ten64 powers up (Pi boots ~20–30 s behind a
  cold Ten64 boot — acceptable for ongoing console + panic capture).
- **OpenOCD:** IDCODE / dbgbase / CTI discovered (§7c); `halt`/`reg` works.
- **Console:** no Pi getty on ttyAMA0; conserver logs the Ten64 boot cleanly.
- **Open-drain:** confirm the button lines read Hi-Z when released (a meter on
  PWR_BTN_N should sit at the MCU pull-up voltage, not be driven by the Pi).

## Sources

- Traverse Ten64: <https://ten64doc.traverse.com.au/> (control-header, gpio, quickstart, schematics)
- OpenOCD: <https://openocd.org/doc/html/CPU-Configuration.html>, aarch64/bcm2835gpio drivers
- Raspberry Pi USB gadget (libcomposite/dwc2), hostapd/dnsmasq, libgpiod v2 (`gpiod` Python)
- NXP LS1088A reference manual (CoreSight ROM / DAP / CTI base addresses)
