#!/usr/bin/env python3
"""Generate the Japanese codepoint set for the language-pack extension fonts.

Covers the full JIS X 0208 repertoire (kana, symbols, JIS level 1 + level 2
kanji) by decoding every valid JIS X 0208 row/cell via the EUC-JP codec, plus
half-width katakana. ASCII / Latin is intentionally excluded: in PebbleOS the
extension font only supplies glyphs missing from the base Raster Gothic, so
Latin always comes from Gothic and must not be duplicated here.

Output: {"codepoints": [<sorted unique ints>]} consumed by fontgen.Font.
"""
import argparse
import json


def jis_x0208_codepoints():
    cps = set()
    # JIS X 0208 is a 94x94 grid (ku/ten). In EUC-JP each is encoded as
    # (0xA0+ku, 0xA0+ten). Decode every cell; keep the ones that map to a char.
    for ku in range(1, 95):
        for ten in range(1, 95):
            b = bytes((0xA0 + ku, 0xA0 + ten))
            try:
                ch = b.decode("euc_jp")
            except UnicodeDecodeError:
                continue
            cp = ord(ch)
            if cp < 0x80:  # paranoia: never include ASCII
                continue
            cps.add(cp)
    return cps


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-o", "--output", required=True, help="output json path")
    args = ap.parse_args()

    cps = jis_x0208_codepoints()

    # Half-width katakana (U+FF61..U+FF9F) -- common in notifications.
    cps.update(range(0xFF61, 0xFFA0))

    # Make sure the full hiragana/katakana blocks are present (JIS covers the
    # standard ones; add the blocks wholesale to catch small/extended kana).
    cps.update(range(0x3041, 0x3097))  # hiragana
    cps.update(range(0x309B, 0x30A0))  # kana marks / prolonged sound prep
    cps.update(range(0x30A1, 0x30FB))  # katakana
    cps.add(0x30FC)  # ー prolonged sound mark
    cps.add(0x3000)  # ideographic space
    cps.add(0x3001)  # 、
    cps.add(0x3002)  # 。

    # Common symbols used in modern Japanese text but absent from JIS X 0208
    # (all present in BIZ UDPGothic; glyphs the font lacks are skipped at build).
    cps.update(range(0x2460, 0x2474))  # ① - ⑳
    cps.add(0x24EA)                    # ⓪
    cps.update(range(0x3251, 0x3260))  # ㉑ - ㉟
    cps.update(range(0x32B1, 0x32C0))  # ㊱ - ㊿
    cps.update(range(0x2160, 0x216A))  # Ⅰ - Ⅹ (Roman numerals, upper)
    cps.update(range(0x2170, 0x217A))  # ⅰ - ⅹ (Roman numerals, lower)
    cps.update([0x2116, 0x2121, 0x3231, 0x3232, 0x3239])  # № ℡ ㈱ ㈲ ㈹
    cps.update([0x338F, 0x339C, 0x339D, 0x339E, 0x33A1, 0x33A5, 0x3349, 0x3351])  # ㎏㎜㎝㎞㎡㎥㍉㍑
    cps.update([0x2014, 0xFF5E, 0x2194, 0x2713, 0x2661])  # — ～ ↔ ✓ ♡

    out = {"codepoints": sorted(cps)}
    with open(args.output, "w") as f:
        json.dump(out, f)
    print(f"wrote {len(out['codepoints'])} codepoints to {args.output}")


if __name__ == "__main__":
    main()
