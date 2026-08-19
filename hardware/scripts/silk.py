"""Silkscreen annotations for the board (hand-probing friendly).

Format: (text, x, y, rot, size, layer). Coordinates in board space.
Positions chosen against PLACE in gen_pcb.py; keep clear of pads.
"""

SILK_TEXTS = [
    # board id, bottom edge strip right of J2's shroud
    ("TEN64 BMC BONNET R0", 150.5, 104.4, 0, 1.0, "F.SilkS"),
    # J1 pin 1
    ("1", 106.6, 74.77, 0, 0.9, "F.SilkS"),
    # J2 (Ten64 P6 ribbon)
    ("TEN64 P6", 129.6, 104.4, 0, 0.9, "F.SilkS"),
    ("1", 118.6, 101.6, 0, 0.9, "F.SilkS"),
    # J3 (JTAG)
    ("JTAG 1V8", 154.3, 82.5, 90, 0.8, "F.SilkS"),
    ("1", 154.9, 78.9, 0, 0.8, "F.SilkS"),
    # J4 (GPS) per-pin labels, right-justified against the pads
    ("PPS", 159.9, 81.2, 0, 0.7, "F.SilkS"),
    ("TX", 160.1, 83.74, 0, 0.7, "F.SilkS"),
    ("RX", 160.1, 86.28, 0, 0.7, "F.SilkS"),
    ("G", 160.3, 88.82, 0, 0.7, "F.SilkS"),
    ("V", 160.3, 91.36, 0, 0.7, "F.SilkS"),
    ("GPS", 162.3, 93.6, 0, 0.8, "F.SilkS"),
    # J5 (UART swap): pair rows 1-2/3-4 = NORM, 5-6/7-8 = SWAP
    ("1", 147.5, 79.0, 0, 0.8, "F.SilkS"),
    ("NORM", 145.9, 81.57, 0, 0.8, "F.SilkS"),
    ("SWAP", 145.9, 86.65, 0, 0.8, "F.SilkS"),
    # J6 (12V input)
    ("12V", 106.45, 94.4, 0, 0.9, "F.SilkS"),
    # J7 (spare Ten64 GPIO) per-pin labels below the pins
    ("B", 120.0, 96.1, 0, 0.7, "F.SilkS"),
    ("C", 122.54, 96.1, 0, 0.7, "F.SilkS"),
    ("D", 125.08, 96.1, 0, 0.7, "F.SilkS"),
    ("E", 127.62, 96.1, 0, 0.7, "F.SilkS"),
    ("F", 130.16, 96.1, 0, 0.7, "F.SilkS"),
    ("G", 132.7, 96.1, 0, 0.7, "F.SilkS"),
    ("CT", 135.24, 96.1, 0, 0.7, "F.SilkS"),
    ("RT", 137.78, 96.1, 0, 0.7, "F.SilkS"),
    ("1", 118.7, 93.3, 0, 0.8, "F.SilkS"),
    # J8 (CC1101 socket)
    ("CC1101", 121.4, 80.7, 0, 0.8, "F.SilkS"),
    ("1", 116.4, 76.85, 0, 0.8, "F.SilkS"),
    # jumpers
    ("WP", 103.2, 81.97, 90, 0.8, "F.SilkS"),
    ("BUCK5V", 110.6, 82.0, 90, 0.8, "F.SilkS"),
    ("PPS>PI", 155.3, 95.5, 0, 0.8, "F.SilkS"),
    # test points / LEDs
    ("GND", 128.5, 88.3, 0, 0.8, "F.SilkS"),
    ("3V3T64", 159.2, 76.3, 0, 0.8, "F.SilkS"),
    ("5V", 101.9, 86.5, 0, 0.8, "F.SilkS"),
    ("T64", 153.6, 97.1, 0, 0.8, "F.SilkS"),
]
