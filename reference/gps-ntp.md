# GPS-disciplined NTP on ten64

A **u-blox 7 USB GPS/GNSS receiver** (USB ID `1546:01a7`) is attached to ten64
and feeds the local **ntpsec** time server as a reference clock, alongside the
internet NTP pools. Set up 2026-06-23.

## Summary

| Layer | What | Where |
|-------|------|-------|
| Receiver | u-blox 7, CDC-ACM serial, NMEA + UBX | `/dev/serial/by-id/usb-u-blox_AG_-_www.u-blox.com_u-blox_7_-_GPS_GNSS_Receiver-if00` |
| Daemon | `gpsd` 3.27.5, continuous (`-n`), publishes time to SysV SHM | `/etc/default/gpsd` |
| Time | `ntpsec` 1.2.4, SHM refclock (driver 28) unit 0 = `GPS` | `/etc/ntpsec/ntp.conf` |
| Position | ~`-XX.XXXX, XXX.XXXX` (Adelaide); receiver in stationary mode | (on the receiver) |

Approx. fixed position from the fix: **lat −XX.XXXX, lon XXX.XXXX**
(altitude over USB NMEA is noisy, roughly 0–18 m HAE).

## Why a by-id device path (not /dev/ttyACM*)

The u-blox enumerates as a CDC-ACM tty. So does the **SONOFF Zigbee coordinator**
(`1a86:55d4`). The raw `/dev/ttyACM0` / `/dev/ttyACM1` numbers are assigned in
**USB enumeration order**, so the GPS and the Zigbee radio can swap names across
reboots. gpsd was originally pointed at `DEVICES="/dev/ttyACM0"` — which is where
the Zigbee dongle often lands — risking gpsd probing (writing bytes to) the
Zigbee radio, and breaking on reorder.

Fix: pin gpsd to the **identity-stable** `by-id` path (bound to the USB device
descriptor, not enumeration order) and disable `USBAUTO` (its udev/gpsdctl hook
re-adds the *raw* `/dev/ttyACM1`). gpsd now references only the by-id path and
can never touch the Zigbee tty. (`/dev/gps1` is also unstable — its `gps%n`
suffix is just the ACM minor number.)

## Why gpsd runs with `-n`

ntpd reads gpsd's time **one-way** from a SysV shared-memory segment (`NTP0`);
it is *not* a gpsd socket client. Socket-activated (demand-driven) gpsd stops
polling the receiver when no socket client is connected, so the SHM segment
would go stale and the refclock would die. `-n` (`nowait`) makes gpsd poll the
receiver every second regardless of clients, keeping `NTP0` fresh.

## ntpsec refclock + the time1 calibration

```
refclock shm unit 0 refid GPS time1 0.067
```

- **unit 0** = gpsd's in-band/NMEA time. There is **no usable PPS** over USB
  (USB polling jitter makes a true pulse-per-second impractical), so SHM unit 1
  (PPS) is unused and accuracy is NMEA-grade (a few ms, not sub-µs).
- **time1 0.067** cancels the fixed NMEA/USB latency. Measured by adding the
  refclock with `time1 0` and reading the offset ntpd reported against the
  (excellent) internet-disciplined clock: **−66.85 ms** (corroborated ~62 ms via
  `ntpshmmon`). `time1` is *added to the reported offset*, so +0.067 s brings it
  to ≈0. After calibration the residual offset is sub-millisecond.
- **No `prefer`, no `noselect`** — the GPS is a normal candidate combined with
  the pools. ten64 advertises **stratum 1** when the GPS is the system peer,
  **stratum 2** otherwise. In practice the upstream stratum-1 `.PPS.` internet
  source is usually tighter, so the GPS shows tally `#` (healthy survivor held in
  reserve) and gets promoted if the internet sources degrade/vanish.

> **GPS-only holdover (enabled 2026-06-23):** `tos minsane` was lowered `3 -> 1`
> (`tos minclock 4 minsane 1`), so if a full internet outage leaves only the GPS
> surviving, ntpd still disciplines the clock from it and ten64 keeps serving the
> LAN as stratum 1. This does not affect normal multi-source operation — `minsane`
> only gates the minimum survivor count (normally 10+). `minclock 4` is kept; it
> only trims the survivor set when more than four sources exist and never blocks
> single-source sync.

## Receiver: stationary mode

The receiver's dynamic platform model was set to **stationary** (`dynModel 2`,
UBX-CFG-NAV5) and saved to non-volatile config (UBX-CFG-CFG). This tells the
fixed-mount receiver the antenna isn't moving, improving position/time stability.

```bash
ubxtool -P 14.00 -p MODEL,2     # set stationary (needs python3-gps installed)
ubxtool -P 14.00 -p SAVE        # persist (CFG-CFG)
ubxtool -P 14.00 -p CFG-NAV5    # verify: dynModel 2
```

> **BBR caveat + boot hook:** the u-blox 7 keeps saved config in
> battery/capacitor-backed RAM; a long full power-off can lose it. To guard
> against that, **`ten64-gps-stationary.service`** (oneshot, ordered
> `After=gpsd.service`) re-applies `MODEL,2` on every boot via
> `/usr/local/sbin/ten64-gps-stationary` (repo: `~/local/ten64-gps-stationary`).
> It is idempotent (no-op if already stationary) and `ConditionPathExists` skips
> it when the GPS is absent.
>
> It deliberately goes through **gpsd/ubxtool**, not gpsd's native
> `/etc/gpsd/device-hook`: gpsd runs that hook with a *blocking* `system()` from
> inside its single-threaded event loop, so a hook that calls back into gpsd
> (as ubxtool does) would deadlock until ubxtool times out. A separate oneshot
> runs outside gpsd's loop and works cleanly.

```bash
# Manually re-apply / check the boot hook
sudo systemctl start ten64-gps-stationary.service
journalctl -u ten64-gps-stationary.service
```

## Verification / debugging

```bash
# Position + fix (curses live view)
cgps                                   # or: gpsmon

# gpsd is writing the NTP SHM segment (run as root; NTP0 is mode 0600)
sudo ntpshmmon

# ntpsec peers — GPS shows as SHM(0)/.GPS.; tally '#'/'+'/'*' = healthy
ntpq -p

# Receiver config / firmware
ubxtool -P 14.00 -p CFG-NAV5           # dynamic model
ubxtool -P 14.00 -p MON-VER            # hw/sw/protocol version (hwVer 00070000 = u-blox 7)

# Confirm gpsd is pinned to the by-id path and running -n
pgrep -a gpsd
```

## Home Assistant (MQTT)

GPS satellite/fix/position data is published to Home Assistant via MQTT
auto-discovery by **`gps_mqtt.py`** (`~/local/zigbee/gps_mqtt.py`), run on ten64
by **`gps-mqtt.service`** (`uv run --with 'paho-mqtt>=2'`, user `tim`, ordered
`After=gpsd.service`). It reads gpsd's JSON socket on `127.0.0.1:2947` (stdlib,
no `python3-gps` dependency) and publishes every 30 s under one HA device
**"ten64 GPS (u-blox 7)"** (16 entities):

- **Sensors:** Satellites Used / Visible, Fix Mode, HDOP/PDOP/VDOP/GDOP, Average
  SNR (used), Latitude, Longitude, Altitude, Geoid Separation, Horizontal /
  Vertical Accuracy, GPS Time (timestamp).
- **Attributes** (on Satellites Used): full per-satellite breakdown — PRN,
  gnssid, elevation, azimuth, SNR, used, qual, health.
- **device_tracker:** "Location", fed lat/lon/gps_accuracy → shows on the HA map
  (resolves to the `home` zone).

Velocity/heading and ECEF fields are intentionally omitted (always ~0 for a
fixed-mount station). Broker `ha.welland.mithis.com:1883` (`MQTT_CREDENTIAL`), set via
`Environment=` in the unit. MQTT topics: discovery
`homeassistant/{sensor,device_tracker}/ten64_gps/*/config`, state
`gps/ten64/state`, tracker `gps/ten64/tracker`, availability/LWT
`gps/ten64/status`.

```bash
systemctl status gps-mqtt.service
journalctl -u gps-mqtt.service -f
# inspect published values:
mosquitto_sub -h ha.welland.mithis.com -u MQTT_CREDENTIAL -P MQTT_CREDENTIAL -v -t 'gps/ten64/#'
```

## Packages

- `gpsd`, `gpsd-tools` (provides `cgps`, `gpsmon`, `ubxtool`, `ntpshmmon`)
- `python3-gps` — required by `ubxtool` (installed 2026-06-23)
- `ntpsec` — the NTP daemon (`ntp`/`ntpd` are transitional aliases)
- `paho-mqtt` (>=2) — used by `gps_mqtt.py`, pulled at runtime by `uv run --with`
  (not apt-installed); `mosquitto-clients` for `mosquitto_sub` debugging

## Notes

- ten64 is a **shared** host (other admins active). Coordinate before disruptive
  changes to gpsd/ntpsec.
- All `/etc` changes are committed via etckeeper (gpsd device pin, gpsd `-n`,
  ntpsec refclock, ntpsec `minsane 1`, `ten64-gps-stationary.service`,
  `gps-mqtt.service`). Two scripts live in the `~/local` repo, not etckeeper:
  `ten64-gps-stationary` (deploy to `/usr/local/sbin/`) and
  `zigbee/gps_mqtt.py` (run in place by `gps-mqtt.service`).
- **Receiver is u-blox 7 (gen-7): GPS+GLONASS cannot run concurrently** (silicon
  limit — a valid `CFG-GNSS` adding GLONASS NAKs), and the ROM firmware is not
  upgradeable. Constellations: GPS+SBAS+QZSS (GLONASS would be GLONASS-only).
  Concurrent multi-GNSS + true PPS would need a u-blox M8T-class receiver.
