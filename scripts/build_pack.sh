#!/usr/bin/env bash
# Build baseline-fixed Japanese language packs (.pbl) for Pebble Time 2 (obelix).
#
# One .pbl per font (build/japanese-<slug>.pbl), assembled from scratch (19 slots):
#   000      = our .mo (English UI; header "Name:" = font name, shown on the watch)
#   001..008 = CJK extensions. Bold slots (002/004/006/008) use the font's Bold
#              weight; regular slots use Medium/Regular. Rendered slightly larger
#              than the Latin so Japanese reads a touch bigger than English, with
#              baselines baked to the paired base Raster Gothic's max_height
#              (PebbleOS v4.19.1+ applies no baseline correction of its own).
#   009..018 = empty
# Any codepoint the primary font lacks is filled from BIZ UDPGothic (full JIS).
# Latin is never included (it comes from the watch's base Gothic).
#
# Usage: build_pack.sh            # build all fonts
#        build_pack.sh <slug>     # build one (bizudpgothic|mplus|zenmarugothic|hachimarupop)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
VENV="$ROOT/.venv/bin/python"
CODEPOINTS="$ROOT/codepoints/jp_codepoints.json"
PO="$ROOT/lang/ja_JP/tintin.po"
# stamp built files with the source commit (git describe), so a .pbl/zip is traceable
VERSION="$(git -C "$ROOT" describe --tags --always --dirty 2>/dev/null || echo dev)"

BIZ_DIR="$ROOT/fonts/morisawa-biz-ud-gothic/fonts/ttf"
FALLBACK_REG="$BIZ_DIR/BIZUDPGothic-Regular.ttf"
FALLBACK_BOLD="$BIZ_DIR/BIZUDPGothic-Bold.ttf"

# slot -> weight / CJK render height (tunable: 日本語を英語よりすこし大きく)
declare -A SLOT_W=( [001]=reg [002]=bold [003]=reg [004]=bold [005]=reg [006]=bold [007]=reg [008]=bold )
declare -A SLOT_H=( [001]=13  [002]=13   [003]=16  [004]=16   [005]=19  [006]=19   [007]=22  [008]=22 )
# slot -> max_height of the paired base Raster Gothic (resources/*/base/pbf/GOTHIC_*.pbf,
# see render_preview.py SLOTS); the baseline anchor baked into each extension
declare -A SLOT_B=( [001]=14  [002]=14   [003]=18  [004]=18   [005]=24  [006]=24   [007]=28  [008]=28 )

# font registry: slug | regular TTF | bold TTF | display name
MPLUS="$ROOT/fonts/MPLUS_FONTS/fonts/MPLUS1/ttf"
ZEN="$ROOT/fonts/zen-marugothic/fonts/ttf"
HACHI="$ROOT/fonts/HachiMaruPop/fonts/ttf"
FONTS=(
  "bizudpgothic|$BIZ_DIR/BIZUDPGothic-Regular.ttf|$BIZ_DIR/BIZUDPGothic-Bold.ttf|BIZ UDPGothic JP"
  "mplus|$MPLUS/MPLUS1-Medium.ttf|$MPLUS/MPLUS1-Bold.ttf|M PLUS"
  "zenmarugothic|$ZEN/ZenMaruGothic-Medium.ttf|$ZEN/ZenMaruGothic-Bold.ttf|Zen Maru Gothic"
  "hachimarupop|$HACHI/HachiMaruPop-Regular.ttf|$HACHI/HachiMaruPop-Regular.ttf|Hachi Maru Pop"
)

[ -f "$CODEPOINTS" ] || "$VENV" scripts/gen_codepoints.py -o "$CODEPOINTS"
[ -f "$PO" ] || "$VENV" scripts/gen_po.py

build_one() {
  local slug="$1" reg="$2" bold="$3" name="$4"
  local work="$ROOT/build/work/$slug"
  echo "==> [$slug] \"$name\""
  rm -rf "$work"; mkdir -p "$work/pack"

  # 000: .mo with header Name = font display name
  "$VENV" scripts/po_set_name.py "$name" "$PO" "$work/name.po"
  msgfmt "$work/name.po" -o "$work/pack/000"

  # 001-008: CJK extensions (reg/bold × render height) with BIZ UDP fallback
  for slot in $(printf '%s\n' "${!SLOT_W[@]}" | sort); do
    local w="${SLOT_W[$slot]}" h="${SLOT_H[$slot]}" b="${SLOT_B[$slot]}"
    local primary fb
    if [ "$w" = bold ]; then primary="$bold"; fb="$FALLBACK_BOLD"; else primary="$reg"; fb="$FALLBACK_REG"; fi
    "$VENV" scripts/gen_jp_pbf.py --ttf "$primary" --height "$h" --base-height "$b" \
      --codepoints "$CODEPOINTS" --fallback-ttf "$fb" --out "$work/pack/$slot" >/dev/null
  done

  # 009-018 empty
  for i in $(seq 9 18); do : > "$work/pack/$(printf '%03d' "$i")"; done

  local out="$ROOT/build/japanese-$slug-$VERSION.pbl"
  "$VENV" scripts/pack_pbl.py "$out" "$work/pack" >/dev/null
  echo "    -> $out ($(du -h "$out" | cut -f1))"
}

mkdir -p "$ROOT/build"
want="${1:-}"
for entry in "${FONTS[@]}"; do
  IFS='|' read -r slug reg bold name <<<"$entry"
  if [ -z "$want" ] || [ "$want" = "$slug" ]; then
    build_one "$slug" "$reg" "$bold" "$name"
  fi
done
