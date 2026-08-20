"""Track data for gen_pcb.py.

Rev 0 is routed interactively in pcbnew (see BUILD.md): this module
intentionally provides no generated tracks or vias.  GND is carried by
the zone pours that gen_pcb.py emits on both copper layers.

After routing in pcbnew, do NOT re-run gen_pcb.py (it would discard
the interactive routing); use sync_placement.py to pull any component
moves back into the PLACE table for the record.
"""

TRACKS = []
VIAS = []
