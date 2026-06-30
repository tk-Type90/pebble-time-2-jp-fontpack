#!/usr/bin/env bash
# Build a baseline-fixed Japanese language pack (.pbl) for Pebble Time 2 (obelix).
#
# The pack is assembled from scratch (19 slots, like the stock layout):
#   000        = our own .mo (built from lang/ja_JP/tintin.po; English by default)
#   001..008   = BIZ UDPGothic CJK extensions, generated at baseline=max_height so
#                they sit on the firmware's baseline (no baked offset = no jagged
#                "がたがた" mixed lines). Pairs share a font, like the stock pack.
#   009..018   = empty (unused slots)
# Latin is never included: it always comes from the watch's base Raster Gothic, so
# the preferred condensed look is kept. Packing uses PebbleOS's own pbpack tool.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

VENV="$ROOT/.venv/bin/python"
TTF="$ROOT/vendor/morisawa-biz-ud-gothic/fonts/ttf/BIZUDPGothic-Regular.ttf"
CODEPOINTS="$ROOT/codepoints/jp_codepoints.json"
PO="$ROOT/lang/ja_JP/tintin.po"

WORK="$ROOT/build/work"
OUT="$ROOT/build/japanese-custom.pbl"

# slot -> max_height. Pairs share a font, exactly like the stock pack.
declare -A SLOT_HEIGHT=(
  [001]=12 [002]=12   # GOTHIC_14 / _BOLD class
  [003]=14 [004]=14   # GOTHIC_18 class
  [005]=17 [006]=17   # GOTHIC_24 / _BOLD class
  [007]=20 [008]=20   # GOTHIC_28 / _BOLD class
)
NUM_SLOTS=18          # 000..018 (19 files total)

echo "==> prepare"
rm -rf "$WORK"; mkdir -p "$WORK/pack"
[ -f "$CODEPOINTS" ] || "$VENV" scripts/gen_codepoints.py -o "$CODEPOINTS"
[ -f "$PO" ] || "$VENV" scripts/gen_po.py

echo "==> slot 000 (.mo) from lang/ja_JP/tintin.po"
msgfmt "$PO" -o "$WORK/pack/000"

echo "==> slots 001-008: CJK extensions (baseline=max_height)"
declare -A GEN  # height -> generated pbf path (generate each height once)
for slot in $(printf '%s\n' "${!SLOT_HEIGHT[@]}" | sort); do
  h="${SLOT_HEIGHT[$slot]}"
  if [ -z "${GEN[$h]:-}" ]; then
    pbf="$WORK/jp_${h}.pbf"
    "$VENV" scripts/gen_jp_pbf.py --ttf "$TTF" --height "$h" \
      --codepoints "$CODEPOINTS" --out "$pbf"
    GEN[$h]="$pbf"
  fi
  cp "${GEN[$h]}" "$WORK/pack/$slot"
done

echo "==> empty slots 009-$(printf '%03d' "$NUM_SLOTS")"
for i in $(seq 9 "$NUM_SLOTS"); do
  : > "$WORK/pack/$(printf '%03d' "$i")"
done

echo "==> pack -> $OUT"
mkdir -p "$(dirname "$OUT")"
"$VENV" scripts/pack_pbl.py "$OUT" "$WORK/pack"

echo "==> done: $OUT"
ls -l "$OUT"
