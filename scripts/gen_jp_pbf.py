#!/usr/bin/env python3
"""Generate a CJK extension .pbf for a Pebble language pack slot.

Drives the (CLI-less) `Font` class from PebbleOS tools/font/fontgen.py.

PebbleOS v4.19.1 reverted the firmware-side baseline alignment that existed only
in v4.18.0/v4.19.0: glyphs now render at their stored offset_top with no
correction, so the pack itself must anchor its baselines where the paired base
(Latin Raster Gothic) font's baseline sits. `--base-height` names that anchor
(the base font's max_height); on top of it, glyphs are raised by the mode of
the hiragana ink-bottom overhang so typical kana sit ON the Latin baseline.

With `--fallback-ttf`, any target codepoint the primary font lacks is rendered
from the fallback font (BIZ UDPGothic, full JIS coverage) at the SAME max_height,
then merged into one .pbf (primary wins). This gives every pack full coverage even
when the primary (e.g. M PLUS 1) is missing rarer kanji.

Latin is never included: the base Gothic supplies it, so the preferred condensed
Latin is preserved.
"""
import argparse
import json
import os
import shutil
import sys
import tempfile

_FONTGEN_DIR = os.path.join(
    os.path.dirname(__file__), "..", "vendor", "PebbleOS", "tools", "font"
)
sys.path.insert(0, os.path.abspath(_FONTGEN_DIR))
import freetype  # noqa: E402
from fontgen import Font, MAX_GLYPHS_EXTENDED  # noqa: E402
from pbf_extract import extract_pbf  # noqa: E402
from pbf_repack import build_pbf  # noqa: E402


# Basic hiragana (no small forms): the vertical reference for the whole pack.
REF_HIRAGANA = "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん"

# Rendering flags must match fontgen's glyph_bits() so the measured overhang is
# exactly what ends up in the pack.
_LOAD_FLAGS = (freetype.FT_LOAD_RENDER | freetype.FT_LOAD_MONOCHROME
               | freetype.FT_LOAD_TARGET_MONO)


def _descent(ttf, height):
    """Typical pixels hiragana ink drops below the baseline at this size: the
    mode across the basic hiragana (ties -> smaller, so no tied glyph floats).
    Japanese text is kana-dominant, so raising glyphs by this puts the most
    common kana ink bottom ON the Latin baseline and mixed lines read flush;
    kanji land flush or dip 1px below it (the natural CJK position). A single
    deep reference glyph (e.g. 国) instead would float most kana by 1px at
    sizes where their descent quantizes shallower."""
    f = freetype.Face(ttf)
    f.set_pixel_sizes(0, height)
    hist = {}
    for ch in REF_HIRAGANA:
        idx = f.get_char_index(ord(ch))
        if not idx:
            continue
        f.load_glyph(idx, _LOAD_FLAGS)
        d = f.glyph.bitmap.rows - f.glyph.bitmap_top
        hist[d] = hist.get(d, 0) + 1
    mode = max(hist.items(), key=lambda kv: (kv[1], -kv[0]))[0]
    return max(0, mode)


def _gen(ttf, height, codepoints, out, max_glyph_size, legacy, voffset):
    """Generate a .pbf from one font, shifting all glyphs up by `voffset` px."""
    font = Font(ttf, height, MAX_GLYPHS_EXTENDED, max_glyph_size, legacy)
    font.codepoints = set(int(c) for c in codepoints)
    font.max_height = height - voffset  # reduces each glyph's offset_top by voffset
    font.build_tables()
    font.max_height = height  # header keeps the true height (firmware baseline shift unchanged)
    with open(out, "wb") as f:
        f.write(font.bitstring())
    return font.number_of_glyphs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ttf", required=True, help="primary TTF")
    ap.add_argument("--height", type=int, required=True, help="max_height in px")
    ap.add_argument("--codepoints", required=True, help="codepoints json")
    ap.add_argument("--out", required=True, help="output .pbf path")
    ap.add_argument("--fallback-ttf", help="fill codepoints the primary lacks")
    ap.add_argument("--max-glyph-size", type=int, default=256)
    ap.add_argument("--legacy", action="store_true")
    ap.add_argument("--voffset", type=int, default=None,
                    help="shift glyphs up N px so kana sit on the Latin baseline "
                         "(default: auto = mode of the hiragana ink-bottom overhang)")
    ap.add_argument("--base-height", type=int, default=None,
                    help="max_height of the paired base (Latin) font. Firmware "
                         "v4.19.1+ applies no baseline correction, so the anchor "
                         "is baked into offset_top at build time "
                         "(default: same as --height)")
    args = ap.parse_args()

    target = [int(c) for c in json.load(open(args.codepoints))["codepoints"]]
    voff = args.voffset if args.voffset is not None else _descent(args.ttf, args.height)
    base_h = args.base_height if args.base_height is not None else args.height
    # Total baked shift: anchor the baseline at the base font's max_height
    # (height - base_h moves it there), then raise by the CJK descent.
    shift = voff + (args.height - base_h)

    if not args.fallback_ttf:
        n = _gen(args.ttf, args.height, target, args.out, args.max_glyph_size, args.legacy, shift)
        print(f"wrote {args.out}: height={args.height} base={base_h} voffset={voff} glyphs={n}")
        return

    # primary lacks which target codepoints?
    pf = freetype.Face(args.ttf)
    missing = [c for c in target if pf.get_char_index(c) == 0]

    if not missing:
        n = _gen(args.ttf, args.height, target, args.out, args.max_glyph_size, args.legacy, shift)
        print(f"wrote {args.out}: height={args.height} base={base_h} voffset={voff} glyphs={n} (fallback unused)")
        return

    tmp = tempfile.mkdtemp(prefix="jpfb_")
    try:
        pri = os.path.join(tmp, "primary.pbf")
        fb = os.path.join(tmp, "fallback.pbf")
        _gen(args.ttf, args.height, target, pri, args.max_glyph_size, args.legacy, shift)
        _gen(args.fallback_ttf, args.height, missing, fb, args.max_glyph_size, args.legacy, shift)

        pm = extract_pbf(pri, os.path.join(tmp, "p"))
        fm = extract_pbf(fb, os.path.join(tmp, "f"))

        merged_dir = os.path.join(tmp, "m")
        os.makedirs(os.path.join(merged_dir, "glyphs"), exist_ok=True)
        for d in ("p", "f"):
            gdir = os.path.join(tmp, d, "glyphs")
            if os.path.isdir(gdir):
                for png in os.listdir(gdir):
                    shutil.copy(os.path.join(gdir, png), os.path.join(merged_dir, "glyphs", png))

        # primary wins on any overlap (e.g. the wildcard glyph both add)
        have = {g["codepoint"] for g in pm["glyphs"]}
        glyphs = pm["glyphs"] + [g for g in fm["glyphs"] if g["codepoint"] not in have]
        glyphs.sort(key=lambda g: g["codepoint"])

        merged = dict(pm)
        merged["glyphs"] = glyphs
        merged["_manifest_path"] = os.path.join(merged_dir, "font.json")
        build_pbf(merged, args.out)
        print(
            f"wrote {args.out}: height={args.height} glyphs={len(glyphs)} "
            f"(primary {len(pm['glyphs'])} + fallback {len(glyphs) - len(pm['glyphs'])})"
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
