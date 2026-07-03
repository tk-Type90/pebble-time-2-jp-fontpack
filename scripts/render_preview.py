#!/usr/bin/env python3
"""Preview a built language pack on the PC by simulating PebbleOS text rendering.

For each filled slot it pairs the base Raster Gothic (Latin) with our CJK
extension and renders every glyph at its stored top_offset with NO baseline
correction, matching firmware v4.19.1+ (which reverted the automatic alignment
of v4.18.0/v4.19.0). The PNG shows how mixed EN/JP lines will look on the
watch: baseline alignment (baked into the pack), bold, font style, and that
Japanese reads a touch bigger than English.

Usage: render_preview.py <slug> [--text ...] [--scale N] [-o out.png]
  (run build_pack.sh <slug> first so build/work/<slug>/pack/ exists)
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PEBBLEOS = os.path.join(ROOT, "vendor", "PebbleOS")
sys.path.insert(0, os.path.join(PEBBLEOS, "tools", "font"))
from pbf_extract import extract_pbf  # noqa: E402

# filled slot -> (base Gothic font name, label)
SLOTS = [
    ("001", "GOTHIC_14", "14 R"), ("002", "GOTHIC_14_BOLD", "14 Bold"),
    ("003", "GOTHIC_18", "18 R"), ("004", "GOTHIC_18_BOLD", "18 Bold"),
    ("005", "GOTHIC_24", "24 R"), ("006", "GOTHIC_24_BOLD", "24 Bold"),
    ("007", "GOTHIC_28", "28 R"), ("008", "GOTHIC_28_BOLD", "28 Bold"),
]


def find_gothic(name):
    for d in ("normal/base/pbf", "common/base/pbf"):
        p = os.path.join(PEBBLEOS, "resources", d, name + ".pbf")
        if os.path.exists(p):
            return p
    raise FileNotFoundError(name)


def load(pbf, workdir):
    m = extract_pbf(pbf, workdir)
    return m["max_height"], {g["codepoint"]: g for g in m["glyphs"]}, workdir


def draw_line(base, ext, text):
    base_mh, base_g, base_dir = base
    ext_mh, ext_g, ext_dir = ext
    line_mh = max(base_mh, ext_mh)
    pad = 4
    pen = pad
    cells = []
    for ch in text:
        cp = ord(ch)
        if cp in base_g:
            g, gdir = base_g[cp], base_dir
        elif cp in ext_g:
            g, gdir = ext_g[cp], ext_dir
        else:
            pen += base_g.get(ord(" "), {"advance": 4})["advance"]
            continue
        if g["width"] and g["height"]:
            cells.append((Image.open(os.path.join(gdir, g["file"])),
                          pen + g["left_offset"], pad + g["top_offset"]))
        pen += g["advance"]
    W, H = pen + pad, line_mh + 2 * pad
    img = Image.new("L", (W, H), 255)
    for gimg, x, y in cells:
        mask = gimg.point(lambda v: 255 if v == 0 else 0).convert("L")
        img.paste(0, (x, y), mask)
    px = img.load()
    for x in range(W):  # Latin baseline marker
        px[x, pad + base_mh] = 190
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--text", default="Hi 日本語 12:34 残り80% ①㈱")
    ap.add_argument("--scale", type=int, default=5)
    ap.add_argument("-o", "--out")
    args = ap.parse_args()

    packdir = os.path.join(ROOT, "build", "work", args.slug, "pack")
    wk = os.path.join(ROOT, "build", "work", args.slug, "_prev")
    rows = []
    for slot, gothic, label in SLOTS:
        base = load(find_gothic(gothic), os.path.join(wk, "b" + slot))
        ext = load(os.path.join(packdir, slot), os.path.join(wk, "e" + slot))
        rows.append((label, draw_line(base, ext, args.text)))

    s, gap = args.scale, 14
    W = max(im.width for _, im in rows) * s + 64
    H = sum(im.height for _, im in rows) * s + gap * len(rows) + 12
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    dr = ImageDraw.Draw(canvas)
    dr.text((4, 0), args.slug, fill=(150, 0, 0))
    y = 12
    for label, im in rows:
        big = im.resize((im.width * s, im.height * s), Image.NEAREST).convert("RGB")
        canvas.paste(big, (60, y))
        dr.text((4, y + 4), label, fill=(0, 0, 150))
        y += big.height + gap
    out = args.out or os.path.join(ROOT, "build", f"preview-{args.slug}.png")
    canvas.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
