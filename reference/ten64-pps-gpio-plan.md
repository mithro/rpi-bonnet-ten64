# Hardware PPS for ten64 via GPIO (u-blox 7 → P6 control header)

Plan for feeding the u-blox 7 receiver's **UART** and hardware **TIMEPULSE (1 PPS)**
into ten64 over the **P6 control header**, disciplining ntpsec to ~±1 µs (KPPS).
Complements the runbook [`gps-ntp.md`](gps-ntp.md). Wiring diagram:
`ten64-gps-wiring.svg` at <http://ten64.welland.mithis.com/~tim/gps/>.

> **Status (2026-08-17): wiring in progress.** The receiver's **USB connector
> snapped off** → it is now **UART-only**: data + 1 PPS + power all go over P6.
>
> **Harness colours:** RXD = yellow · TXD = blue · VCC = red · PPS = green · GND = black.

## Why

The u-blox 7 timepulse is spec'd at **30 ns RMS / 60 ns @99%**. With USB gone the
receiver talks **UART** (`/dev/ttyS1`, 9600 8N1, NMEA+UBX) for data and drives its
hardware **TIMEPULSE** into a GPIO for the second boundary. A pulse on a GPIO
interrupt is timestamped in the kernel ISR → genuine sub-µs, keeping ten64
stratum-1 even during an internet outage. (The former USB `pps_ldisc` on `ttyACM1`
never captured a pulse — `assert = 0.000000000#0`.)

## Wiring — UART + PPS + power over P6 (no level shifter)

All signals are **3.3 V CMOS** → no level translation. Five wires:

| # | u-blox pin | wire | → ten64 P6 header | Linux |
|---|-----------|------|-------------------|-------|
| 1 | RXD | **yellow** | pin **5** · UART0_TXD | `/dev/ttyS1` |
| 2 | TXD | **blue**   | pin **7** · UART0_RXD | `/dev/ttyS1` |
| 3 | VCC | **red**    | pin **15** · +3.3 V   | — |
| 4 | TIMEPULSE (PPS) | **green** | pin **17** · GPIO_A | `gpiochip576` line 27 |
| 5 | GND | **black**  | pin **25** · GND (or 1/2/26) | — |

- **Cross the data pair:** GPS TX (blue) → ten64 **RX** (pin 7); GPS RX (yellow) →
  ten64 **TX** (pin 5).
- **UART naming (important):** the free port is **`/dev/ttyS1`** = ten64-doc
  **"UART2"** = PCBWay breakout **"UART0"** — the **4-wire group with CTS/RTS**
  (breakout row "THIS SIDE TOWARDS ETHERNET", pins 3/5/7/9). The breakout's
  **"UART1" / CONSOLE** (pins 11/13) is **`/dev/ttyS0`, the live serial console —
  do NOT use it** (`console=ttyS0` in `/proc/cmdline`). Verify after wiring:
  `stty -F /dev/ttyS1 raw 9600; cat /dev/ttyS1` → `$GP…` NMEA.
- **Series R on PPS is OPTIONAL** (~100–330 Ω): protection / edge-damping for a
  bare SoC GPIO (Traverse warns they may lack full ESD protection and are <20 mA
  drive). A short jumper works without it; RC is sub-ns vs a 1 Hz pulse → no
  timing hit.
- **CTS/RTS can't be the PPS.** RTS is an **output**. CTS is an input, but Linux
  serial-line PPS (`pps_ldisc`) timestamps **DCD**, not CTS — and this UART is a
  **`fsl,ns16550a`** QorIQ DUART with no DCD pin / no usable modem-status IRQ. Use
  the dedicated GPIO (`pps-gpio` on GPIO_A) — a true ISR-timestamped edge.

## The PPS pin: GPIO_A (pin 17) → Linux mapping (verified against the live DT)

| Header | Traverse doc | LS1088A | DTS phandle | Linux | Free? |
|--------|--------------|---------|-------------|-------|-------|
| **pin 17 GPIO_A** | GPIO3 line 27 | bank3 · 27 | `<&gpio2 27>` | `gpiochip576` line 27 | **yes** |
| pin 19/21/23 GPIO_C/E/G | GPIO3/4 | bank3/4 | `&gpio2` / `&gpio3` | 576 / 608 | yes |
| pin 24 GPIO_H | GPIO4 line 8 | bank4 · 8 | `<&gpio3 8>` | gpiochip608 | no (ADMIN btn) |

- **GPIO_A is the cleanest choice:** bank3 (`gpio@2320000`) has no other DT
  consumers and is default-input → no pinmux change (QorIQ mux fixed by boot RCW).
- Doc numbering is 1-indexed (GPIO1–4); DTS labels 0-indexed (`&gpio0–3`). Anchor:
  ADMIN btn = `<&gpio3 8>` = doc "GPIO4 line 8" → doc GPIO3 = `&gpio2` =
  `gpio@2320000` = `gpiochip576`.
- ⚠️ `gpiochip576` **base is dynamic**; treat `gpio@2320000` / `&gpio2` / "bank3
  line 27" as authoritative, re-check with `gpioinfo`.

## Full P6 pinout (reference)

Connector **CNC Tech 3221-26-0100-00** (ribbon mate 3230-26-0103-00). Odd row
(1–25) is the **"THIS SIDE TOWARDS ETHERNET"** side. All I/O 3.3 V CMOS.

| Pin | Signal (breakout / doc) | Pin | Signal |
|----:|--------|----:|--------|
| 1 | GND | 2 | GND |
| 3 | UART0_CTS / UART2_CTS | 4 | PWR_BTN_N |
| 5 | **UART0_TXD** / UART2_TXD | 6 | RST_BTN_N |
| 7 | **UART0_RXD** / UART2_RXD | 8 | I2C1_SDA |
| 9 | UART0_RTS / UART2_RTS | 10 | I2C1_SCL |
| 11 | UART1_TXD / CONSOLE_TXD (ttyS0) | 12 | I2C4_SCL |
| 13 | UART1_RXD / CONSOLE_RXD (ttyS0) | 14 | I2C4_SDA |
| 15 | **+3.3V** | 16 | +3.3V |
| **17** | **GPIO_A / IRQ_03** | 18 | GPIO_B / IRQ_04 |
| 19 | GPIO_C / IRQ_05 | 20 | GPIO_D / IRQ_06 |
| 21 | GPIO_E / IRQ_07 | 22 | GPIO_F / IRQ_08 |
| 23 | GPIO_G / IRQ_09 | 24 | GPIO_H / IRQ_10 / Recovery btn |
| 25 | **GND** | 26 | GND |

## ⚠️ Gotcha 1 — QorIQ has no rising-edge-only IRQ

The mainline `gpio-mpc8xxx` driver (binds `fsl,ls1088a-gpio`/`fsl,qoriq-gpio`)
`irq_set_type()` supports only **EDGE_FALLING, LEVEL_LOW, EDGE_BOTH** — rising
-only returns **-EINVAL**. But `pps-gpio` defaults to `IRQF_TRIGGER_RISING`, so a
naïve node **fails to probe**.

Fix: set **`capture-clear`** → `pps-gpio` requests **both edges** (QorIQ-legal)
while still timestamping the **rising (on-time)** edge as the assert. The u-blox
default polarity is already rising (`CFG-TP5` flags `0xf7`, polarity=1), so the
receiver needs **no reconfiguration**.
(Alternative: `CFG-TP5` polarity=0 + `assert-falling-edge` — unnecessary here.)

## ⚠️ Gotcha 2 — running DTB has no overlay symbols

`/proc/device-tree/__symbols__` does **not** exist and `gpio@2320000` has **no
phandle** → the Debian DTB was not built with `dtc -@`. A label-based dtbocfg
overlay (`gpios = <&gpio2 27>`) has nothing to fix up against. Options:

- **(A, recommended) Bake into the DTB**: add the `pps` node to
  `fsl-ls1088a-ten64.dts`, rebuild, install to `/boot/dtb/`. Deterministic across
  reboots.
- **(B) dtbocfg overlay**: first install a **symbols-enabled** base DTB
  (`dtc -@`) so `__symbols__` exists, then load the overlay at runtime.

The node is the same either way:

```dts
/ {
    pps {
        compatible = "pps-gpio";
        gpios = <&gpio2 27 GPIO_ACTIVE_HIGH>;   /* GPIO_A = bank3 line 27 = pin 17 */
        capture-clear;                          /* both-edge IRQ (QorIQ-legal); assert = rising on-time edge */
    };
};
```

## Receiver (u-blox 7)

`CFG-TP5` (confirmed earlier): `tpIdx 0`, `freqPeriod/Lock 1000000` µs (1 Hz),
`pulseLenRatioLock 100000` (100 ms), `flags 0xf7` → active, lock-to-GNSS, isLength,
alignToTOW, **polarity=rising**, UTC. Output 0 V→~3.3 V, 30 ns RMS. TIMEPULSE =
NEO-7 pin 3. **With USB gone, all receiver config (CFG-TP5, dynModel, baud) is now
done over the UART** (`ubxtool` against gpsd / `/dev/ttyS1`).

## Software (gpsd on ttyS1 + PPS → ntpsec)

```bash
sudo apt install pps-tools
cat /sys/class/pps/pps*/name          # identify the new hw PPS (/dev/ppsN)
sudo ppstest /dev/ppsN                # expect ~1 Hz assert events
# gpsd binds the data tty + the PPS device:
gpsd -n /dev/ttyS1 /dev/ppsN
```

ntpsec reads gpsd's two SHM segments (coarse NMEA time + KPPS edge):

```ini
# /etc/ntpsec/ntp.conf
refclock shm unit 0 refid GPS time1 <cal>   # coarse NMEA time-of-second (recal for UART)
refclock shm unit 1 refid PPS prefer        # gpsd KPPS, sub-µs edge
```

Bind `/dev/ppsN` by name (udev rule) not index. KPPS → ~±1 µs. Note the `time1`
NMEA-latency calibration must be **re-measured for UART** (the old 0.067 s was for
USB; UART has different, lower and steadier latency).

## Readiness on the box (re-checked 2026-08-17, kernel 7.1.4)

- `pps-gpio.ko` present (`/lib/modules/7.1.4+deb14-arm64/.../pps/clients/`);
  `CONFIG_PPS=y`, `CONFIG_PPS_CLIENT_GPIO=m`.
- `dtc` present; `dtbocfg` loaded; ConfigFS overlays available.
- `/dev/ttyS1` free (no getty, nothing holds it); `console=ttyS0`.
- Free IRQ-capable bank: `gpio@2320000` (gpiochip576).
- Still to install: `pps-tools`; a PPS-baked or symbols-enabled DTB.

## Open items

1. Wire per the table above; confirm `/dev/ttyS1` streams NMEA (`stty … 9600; cat`).
2. Choose DTB integration (A bake-in vs B symbols+overlay); add the `pps-gpio` node.
3. `ppstest` the new `/dev/ppsN`; point gpsd at `/dev/ttyS1 /dev/ppsN`.
4. Re-measure the `time1` NMEA offset for UART; add `refclock shm unit 1 prefer`.
5. Update `gps-ntp.md` (currently describes the retired USB path).

## Sources (primary, 3-vote adversarially verified)

- Traverse Ten64: <https://ten64doc.traverse.com.au/hardware/control-header/>, <https://ten64doc.traverse.com.au/hardware/gpio/>
- PCBWay Ten64 GPIO breakout (UART0/UART1 silkscreen): <https://www.pcbway.com/project/shareproject/GPIO_Breakout_board_for_Traverse_Technologies_Ten64_appliance_fabbfc0b.html>
- Linux: `drivers/gpio/gpio-mpc8xxx.c`, `arch/arm64/boot/dts/freescale/fsl-ls1088a.dtsi`, `Documentation/devicetree/bindings/pps/pps-gpio.txt`
- u-blox: NEO-7 datasheet (UBX-13003830), u-blox 7 protocol spec (GPS.G7-SW-12001)
- gpsd: <https://gpsd.io/ubxtool-examples.html>, <https://gpsd.gitlab.io/gpsd/gpsd-time-service-howto.html>
