#!/bin/sh
cd "$(dirname "$0")" || exit 1
for shader in *.frag; do
    /usr/lib/qt6/bin/qsb --qt6 -o "$shader.qsb" "$shader" || exit 1
done
