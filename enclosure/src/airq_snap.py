"""airq-snap: the fastener-free variant of `airq` (docs/superpowers/specs/2026-12-15-fastener-free-enclosure-design.md).

`airq.build(fastener_free=True)`: no screw, insert or pilot; `snapfit` adds the latches, pins,
spring fingers and detents. Exports one file pair per printed part, as `airq`'s, plus the release key.
"""
from __future__ import annotations

import airq as BASE
from sclib import Script

DESIGN = BASE.DESIGN + "-snap"
OUTPUT = "airq-snap.sc"
PRINT_PARTS = {**BASE.PRINT_PARTS, "release_key": {"turns": []}}   # the tool: bar down, prongs up
EXPORTS = [f"export/{DESIGN}-{part}.{ext}" for part in PRINT_PARTS for ext in ("3mf", "step")]


def build() -> Script:
    return BASE.build(fastener_free=True)
