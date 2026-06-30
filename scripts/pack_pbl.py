#!/usr/bin/env python3
"""Pack ordered slot files (000, 001, ...) into a Pebble language pack (.pbl).

Uses PebbleOS's own ResourcePack (Apache-2.0), so the project needs no GPL pbpack
tool and no donor .pbl: the pack is assembled from scratch. Identical slot
contents are de-duplicated automatically (matching the stock pack layout).

Usage:
    python scripts/pack_pbl.py OUT.pbl SLOTDIR
SLOTDIR must contain files named 000, 001, ... in order (000 = .mo, 001+ = fonts;
empty files are allowed for unused slots).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "vendor", "PebbleOS", "tools"))
from pbpack import ResourcePack  # noqa: E402  (language packs are non-system packs)


def main():
    out, slotdir = sys.argv[1], sys.argv[2]
    pack = ResourcePack(is_system=False)
    for name in sorted(os.listdir(slotdir)):
        path = os.path.join(slotdir, name)
        if os.path.isfile(path):
            pack.add_resource(open(path, "rb").read())
    with open(out, "wb") as f:
        pack.serialize(f)
    print(f"packed {out} ({len(pack.table_entries)} slots)")


if __name__ == "__main__":
    main()
