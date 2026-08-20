"""Silkscreen annotations for the board (hand-probing friendly).

Format: (text, x, y, rot, size, layer). Coordinates in board space.
Positions chosen against PLACE in gen_pcb.py; keep clear of pads.
"""

SILK_TEXTS = [
    # board id, bottom-left
    ("TEN64 BMC R0", 100.95, 97.0, 90, 1.0, "F.SilkS"),
    # J1 pin 1
    ("1", 106.6, 74.77, 0, 0.9, "F.SilkS"),
    # J2 (Ten64 P6 ribbon)
    ("TEN64 P6", 129.6, 104.4, 0, 0.9, "F.SilkS"),
    ("1", 118.6, 101.6, 0, 0.9, "F.SilkS"),
    # J3 (JTAG, south of U1)
    ("JTAG 1V8", 146.0, 98.8, 0, 0.8, "F.SilkS"),
    ("1", 141.6, 102.3, 0, 0.8, "F.SilkS"),
    # J4 (GPS) per-pin labels, right-justified against the pads
    ("PPS", 159.5, 81.2, 0, 0.8, "F.SilkS"),
    ("TX", 159.7, 83.74, 0, 0.8, "F.SilkS"),
    ("RX", 159.7, 86.28, 0, 0.8, "F.SilkS"),
    ("G", 159.9, 88.82, 0, 0.8, "F.SilkS"),
    ("V", 159.9, 91.36, 0, 0.8, "F.SilkS"),
    ("GPS", 162.3, 93.6, 0, 0.8, "F.SilkS"),
    # J5 (UART swap): pin pairs 1-2/3-4 = NORM, 5-6/7-8 = SWAP
    ("1", 150.9, 87.2, 0, 0.8, "F.SilkS"),
    ("NORM", 150.7, 89.77, 90, 0.8, "F.SilkS"),
    ("SWAP", 150.7, 94.85, 90, 0.8, "F.SilkS"),
    # J6 (12V input)
    ("12V", 112.7, 104.7, 0, 0.9, "F.SilkS"),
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
    ("CC1101", 154.9, 81.6, 0, 0.8, "F.SilkS"),
    ("1", 148.9, 76.8, 0, 0.8, "F.SilkS"),
    # jumpers
    ("WP", 145.5, 91.8, 90, 0.8, "F.SilkS"),
    ("BUCK5V", 117.4, 79.9, 90, 0.8, "F.SilkS"),
    ("PPS>PI", 155.2, 102.3, 90, 0.8, "F.SilkS"),
    # test points / LEDs
    ("5V", 122.3, 85.2, 0, 0.8, "F.SilkS"),
    ("T64", 157.6, 89.6, 0, 0.8, "F.SilkS"),
]
