#!/usr/bin/env bash
# Converts App Store screenshots into the site's WebP sizes.
#
#   scripts/screens.sh <folder of screenshots> [locale]
#
# The folder holds the 6.9-inch iPhone screenshots (1320 x 2868) named like fastlane's output,
# for example "iPhone69-01-today.png" or "01-today.jpg". Each one becomes
# static/img/screens/<locale>/<scene>-600.webp and -1000.webp, where <scene> is the part from the
# two-digit number on ("01-today"). The locale defaults to en; a locale without its own folder
# uses the English set. Needs cwebp (brew install webp).
set -euo pipefail
src="${1:?usage: scripts/screens.sh <folder> [locale]}"
locale="${2:-en}"
out="$(cd "$(dirname "$0")/.." && pwd)/static/img/screens/$locale"
mkdir -p "$out"
shopt -s nullglob
count=0
for file in "$src"/*.png "$src"/*.jpg "$src"/*.jpeg; do
  name="$(basename "${file%.*}")"
  scene="$(echo "$name" | grep -oE '[0-9]{2}-[a-z][a-z0-9-]*$' || true)"
  [ -n "$scene" ] || { echo "skipping $file: no NN-scene in its name" >&2; continue; }
  cwebp -quiet -q 78 -resize 600 0 "$file" -o "$out/$scene-600.webp"
  cwebp -quiet -q 72 -resize 1000 0 "$file" -o "$out/$scene-1000.webp"
  count=$((count + 1))
done
echo "Converted $count screenshots into static/img/screens/$locale/"
