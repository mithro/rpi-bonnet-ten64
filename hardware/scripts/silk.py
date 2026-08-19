"""Silkscreen annotations for the board (hand-probing friendly).

Format: (text, x, y, rot, size, layer). Coordinates in board space.
Positions chosen against PLACE in gen_pcb.py; keep clear of pads.
"""

SILK_TEXTS = [
    # board id, bottom-left
    ("TEN64 BMC R0", 108.5, 104.5, 0, 1.0, "F.SilkS"),
    # J1 pin 1
    ("1", 106.6, 74.77, 0, 0.9, "F.SilkS"),
    # J2 (Ten64 P6 ribbon)
    ("TEN64 P6", 129.6, 104.4, 0, 0.9, "F.SilkS"),
    ("1", 118.6, 101.6, 0, 0.9, "F.SilkS"),
    # J3 (JTAG, south of U1)
    ("JTAG 1V8", 135.0, 92.4, 0, 0.8, "F.SilkS"),
    ("1", 131.0, 90.9, 0, 0.8, "F.SilkS"),
    # J4 (GPS) per-pin labels, right-justified against the pads
    ("PPS", 159.9, 81.2, 0, 0.8, "F.SilkS"),
    ("TX", 160.1, 83.74, 0, 0.8, "F.SilkS"),
    ("RX", 160.1, 86.28, 0, 0.8, "F.SilkS"),
    ("G", 160.3, 88.82, 0, 0.8, "F.SilkS"),
    ("V", 160.3, 91.36, 0, 0.8, "F.SilkS"),
    ("GPS", 162.3, 93.6, 0, 0.8, "F.SilkS"),
    # J5 (UART swap): pin pairs 1-2/3-4 = NORM, 5-6/7-8 = SWAP
    ("1", 150.9, 87.2, 0, 0.8, "F.SilkS"),
    ("NORM", 150.7, 89.77, 90, 0.8, "F.SilkS"),
    ("SWAP", 150.7, 94.85, 90, 0.8, "F.SilkS"),
    # J6 (12V input)
    ("12V", 106.45, 94.4, 0, 0.9, "F.SilkS"),
    # J7 (spare Ten64 GPIO) per-pin labels above the pins
    ("B", 124.0, 94.4, 0, 0.8, "F.SilkS"),
    ("C", 126.54, 94.4, 0, 0.8, "F.SilkS"),
    ("D", 129.08, 94.4, 0, 0.8, "F.SilkS"),
    ("E", 131.62, 94.4, 0, 0.8, "F.SilkS"),
    ("F", 134.16, 94.4, 0, 0.8, "F.SilkS"),
    ("G", 136.7, 94.4, 0, 0.8, "F.SilkS"),
    ("CT", 139.24, 94.4, 0, 0.8, "F.SilkS"),
    ("RT", 141.78, 94.4, 0, 0.8, "F.SilkS"),
    ("1", 121.7, 96.3, 0, 0.8, "F.SilkS"),
    # J8 (CC1101 socket)
    ("CC1101", 153.6, 81.6, 0, 0.8, "F.SilkS"),
    ("1", 148.9, 76.8, 0, 0.8, "F.SilkS"),
    # jumpers
    ("WP", 145.5, 91.8, 90, 0.8, "F.SilkS"),
    ("BUCK5V", 125.95, 79.9, 90, 0.8, "F.SilkS"),
    ("PPS>PI", 155.2, 102.3, 90, 0.8, "F.SilkS"),
    # test points / LEDs
    ("GND", 128.9, 93.75, 0, 0.8, "F.SilkS"),
    ("3V3T64", 144.3, 101.1, 0, 0.8, "F.SilkS"),
    ("5V", 114.5, 97.8, 0, 0.8, "F.SilkS"),
    ("T64", 157.6, 89.6, 0, 0.8, "F.SilkS"),
]
