#!/bin/sh
# Compile every shader of the window, after changing one: qsb comes with qt6-shadertools.
# For OpenGL, OpenGL ES and Vulkan.
cd "$(dirname "$0")/../src/unitdeck/qml" || exit 1
find . -name '*.frag' | while read -r shader; do
    /usr/lib/qt6/bin/qsb --glsl "100 es,300 es,120,150" -o "$shader.qsb" "$shader" || exit 1
done
