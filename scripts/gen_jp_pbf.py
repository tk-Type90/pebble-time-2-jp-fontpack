#!/usr/bin/env python3
"""Generate a CJK extension .pbf for a Pebble language pack slot.

Drives the (CLI-less) `Font` class from PebbleOS tools/font/fontgen.py. The
glyphs are anchored at baseline = max_height (the fontgen default: offset_top =
max_height - bitmap_top). This is the whole point of the fix: PebbleOS pairs the
base Raster Gothic with this extension and shifts the extension glyph DOWN by
(font_info.max_height - extension.max_height) to align baselines. The stock Kuro
pack baked an extra vertical offset into the glyphs, which fights that firmware
correction and produces the jagged ("がたがた") mixed lines. Emitting standard
baseline=max_height glyphs lets the firmware align them cleanly.

Latin is intentionally NOT included: the base Gothic already supplies it, so the
user's preferred condensed Latin is preserved automatically.
"""
import argparse
import os
import sys

# Import the Font class from the PebbleOS submodule.
_FONTGEN_DIR = os.path.join(
    os.path.dirname(__file__), "..", "vendor", "PebbleOS", "tools", "font"
)
sys.path.insert(0, os.path.abspath(_FONTGEN_DIR))
from fontgen import Font, MAX_GLYPHS_EXTENDED  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ttf", required=True, help="source TTF (e.g. BIZ UDPGothic)")
    ap.add_argument("--height", type=int, required=True, help="max_height in px")
    ap.add_argument("--codepoints", required=True, help="codepoints json")
    ap.add_argument("--out", required=True, help="output .pbf path")
    ap.add_argument("--max-glyph-size", type=int, default=256)
    ap.add_argument(
        "--legacy",
        action="store_true",
        help="use the antialiased-then-thresholded raster path (matches GOTHIC's "
        "compatibility:2.7). Default is hinted 1-bit mono, usually crisper for CJK.",
    )
    args = ap.parse_args()

    font = Font(
        args.ttf, args.height, MAX_GLYPHS_EXTENDED, args.max_glyph_size, args.legacy
    )
    font.set_codepoint_list(args.codepoints)
    # set_codepoint_list stores a list; membership is tested per glyph during the
    # full charmap walk, so use a set to keep build_tables fast.
    font.codepoints = set(font.codepoints)
    font.build_tables()

    data = font.bitstring()
    with open(args.out, "wb") as f:
        f.write(data)
    print(
        f"wrote {args.out}: height={args.height} glyphs={font.number_of_glyphs} "
        f"bytes={len(data)}"
    )


if __name__ == "__main__":
    main()
