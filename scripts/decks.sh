#!/usr/bin/env bash
# Bring finished deck pictures into src/unitdeck/data/art. For developers. Everything is
# checked first, and nothing is copied unless all of it is good. For each deck:
#
#   names      cover, card-back, and two of each suit-yours, suit-package, suit-generated and
#              suit-transient (the second ends in -2), all .webp, and nothing else
#   sizes      cover 2400x800 and up to 350 KB, the others 750x1050 and up to 150 KB
#   metadata   none: no Exif, XMP or other chunk that could hold a prompt or a path
#
#   scripts/decks.sh FOLDER                 every deck in FOLDER, as FOLDER/<deck>/<picture>.webp
#   scripts/decks.sh FOLDER DECK...         only these decks
#   scripts/decks.sh --check FOLDER [...]   check only
#   scripts/decks.sh --into DIR FOLDER ...  copy into DIR instead
#
# A deck's deck.json stays as it is. When its cover changed, look whether "face", "figure" and the
# points in "air" still fit.
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"
help_option "$@"
require_command python3 python

art=$ROOT/src/$NAME/data/art copy=1
while [[ ${1:-} == --* ]]; do
  case $1 in
    --check) copy=; shift ;;
    --into) [[ -n ${2:-} ]] || die "--into needs a folder" 2; art=$2; shift 2 ;;
    *) die "unknown option: $1 (see --help)" 2 ;;
  esac
done
[[ $# -gt 0 ]] || die "which folder? (see --help)" 2
from=$1
shift
[[ -d $from ]] || die "not a folder: $from" 2
decks=("$@")
if [[ $# -eq 0 ]]; then
  for folder in "$from"/*/; do [[ -d $folder ]] && decks+=("$(basename -- "$folder")"); done
fi
[[ ${#decks[@]} -gt 0 ]] || die "no decks in $from"

for deck in "${decks[@]}"; do
  [[ $deck =~ ^[a-z0-9][a-z0-9-]*$ ]] || die "not a deck's name: $deck" 2
  [[ -f $art/$deck/deck.json ]] || die "$art/$deck/deck.json is missing: write it first (see README.md)"
done

python3 -I - "$from" "${decks[@]}" <<'PY' || die "nothing was copied"
import struct
import sys
from pathlib import Path

SUITS = ("yours", "package", "generated", "transient")
NAMES = {"cover.webp", "card-back.webp", *(f"suit-{s}{n}.webp" for s in SUITS for n in ("", "-2"))}
PICTURE = {b"VP8 ", b"VP8L", b"VP8X", b"ALPH"}


def chunks(data):
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise ValueError("not a WebP picture")
    if struct.unpack("<I", data[4:8])[0] + 8 != len(data):
        raise ValueError("cut short, or something follows the picture")
    found, at = {}, 12
    while at < len(data):
        if at + 8 > len(data):
            raise ValueError("a broken WebP picture")
        name, length = data[at:at + 4], struct.unpack("<I", data[at + 4:at + 8])[0]
        if at + 8 + length > len(data):
            raise ValueError("a broken WebP picture")
        found[name] = data[at + 8:at + 8 + length]
        at += 8 + length + length % 2
    return found


def size(found):
    if len(found.get(b"VP8 ", b"")) >= 10:
        wide, high = struct.unpack("<HH", found[b"VP8 "][6:10])
        return wide & 0x3FFF, high & 0x3FFF
    if len(found.get(b"VP8L", b"")) >= 5:
        bits = struct.unpack("<I", found[b"VP8L"][1:5])[0]
        return (bits & 0x3FFF) + 1, (bits >> 14 & 0x3FFF) + 1
    raise ValueError("no still picture inside")


def faults(path):
    cover = path.name == "cover.webp"
    wanted, limit = ((2400, 800), 350) if cover else ((750, 1050), 150)
    if path.is_symlink() or not path.is_file():
        yield "not a plain file"
        return
    weight = path.stat().st_size
    if weight > limit * 1024:
        yield f"{weight / 1024:.0f} KB, over the {limit} KB it may have"
    if weight > 20 * 1024 * 1024:
        return
    try:
        found = chunks(path.read_bytes())
        is_ = size(found)
    except ValueError as error:
        yield str(error)
        return
    if is_ != wanted:
        yield f"{is_[0]}x{is_[1]} instead of {wanted[0]}x{wanted[1]}"
    extra = sorted(name.decode("latin-1").strip() for name in found.keys() - PICTURE)
    if extra:
        yield f"holds metadata ({', '.join(extra)}): strip it"


bad = 0
for deck in sys.argv[2:]:
    folder = Path(sys.argv[1]) / deck
    there = {path.name for path in folder.iterdir()} if folder.is_dir() else set()
    lines = [f"{name}: missing" for name in sorted(NAMES - there)]
    lines += [f"{name!r}: not a picture of a deck" for name in sorted(there - NAMES)]
    lines += [f"{name}: {fault}" for name in sorted(NAMES & there) for fault in faults(folder / name)]
    for line in lines:
        print(f"{deck}/{line}", file=sys.stderr)
    bad += len(lines)
sys.exit(1 if bad else 0)
PY

[[ $copy ]] || { log "good: ${decks[*]}"; exit 0; }
for deck in "${decks[@]}"; do
  rm -f -- "$art/$deck"/*.webp
  install -m 644 -- "$from/$deck"/*.webp "$art/$deck/"
done
log "copied into $art: ${decks[*]}"
warn 'look at each new cover: "face", "figure" and "air" in its deck.json say where things are'
