#!/usr/bin/env bash
# Make the app icon's PNGs from the painted masters in art/icon: the deck from 32 pixels up,
# the single card below, where the deck blurs. For developers: the PNGs are committed, so the
# package build and scripts/install.sh only copy them. Needs ImageMagick with WebP.
#
#   scripts/icon.sh          write src/unitdeck/data/icons/hicolor/<size>/apps/*.png
#   scripts/icon.sh DIR      write the same tree under DIR instead
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"
help_option "$@"
require_command magick imagemagick

target=${1:-$ROOT/src/$NAME/data/icons}/hicolor
for size in 16 22 24 32 48 64 128 256 512; do
  master=deck sharpen=(-unsharp 0x0.6+0.5+0)
  ((size < 32)) && master=card sharpen=(-unsharp 0x0.5+0.8+0)
  ((size > 64)) && sharpen=()
  inner=$((size - 2 * ((size + 24) / 48)))
  source=$ROOT/art/icon/$master.webp
  # The box of what is really visible: -trim alone would stop at the faintest stray pixel.
  box=$(magick "$source" -alpha extract -threshold 10% -format '%@' info:)
  folder=$target/${size}x$size/apps
  mkdir -p "$folder"
  magick "$source" -crop "$box" +repage -filter Lanczos -resize "${inner}x$inner" "${sharpen[@]}" \
    -background none -gravity center -extent "${size}x$size" -strip -depth 8 \
    -define png:compression-level=9 -define png:exclude-chunks=date,time \
    "PNG32:$folder/$APP_ID.png"
done
log "icons in $target"
