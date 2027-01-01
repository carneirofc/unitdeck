#!/bin/sh
# Compile every shader of the window, after changing one: qsb comes with qt6-shadertools.
cd "$(dirname "$0")/../src/unitdeck/qml" || exit 1
find . -name '*.frag' | while read -r shader; do
    /usr/lib/qt6/bin/qsb --qt6 -o "$shader.qsb" "$shader" || exit 1
done
