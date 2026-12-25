#!/bin/bash
# setup.sh : one-off tool install, shared by every object (python env, compiled mask/scan/raster tools, web packing tools). Safe to rerun.
set -e
S="$(cd "$(dirname "$0")" && pwd)"; T="${PHOTO3D_HOME:-$HOME/.cache/photos-to-3d}"; mkdir -p "$T/bin" "$T/web"
[ -x "$T/venv/bin/python" ] || python3 -m venv "$T/venv"
"$T/venv/bin/python" -c 'import cv2,scipy,PIL,trimesh,shapely,mapbox_earcut' 2>/dev/null || "$T/venv/bin/pip" install -q --only-binary :all: numpy opencv-python-headless scipy pillow trimesh shapely mapbox_earcut meshpy
[ "$T/bin/rast.so" -nt "$S/rast.cpp" ] || c++ -O3 -std=c++17 -shared -fPIC "$S/rast.cpp" -o "$T/bin/rast.so"
if [ "$(uname)" = Darwin ]; then for n in mask scan; do [ "$T/bin/$n" -nt "$S/$n.swift" ] || swiftc -O "$S/$n.swift" -o "$T/bin/$n"; done; else echo 'Not a Mac: mask and scan need Apple frameworks, use other tools for those two (see references/cameras.md)'; fi
cp "$S"/web/*.mjs "$T/web/"; cd "$T/web"; [ -f package.json ] || echo '{"private":true,"type":"module"}' > package.json
[ -d node_modules/three ] || npm install --silent three@0.188 esbuild@0.28 puppeteer-core@26 sharp meshoptimizer @gltf-transform/core@4 @gltf-transform/extensions@4 @gltf-transform/functions@4
B="$(command -v blender || ls /Applications/Blender.app/Contents/MacOS/Blender 2>/dev/null || true)"; echo "tools: $T"; echo "python: $T/venv/bin/python"; echo "blender: ${B:-NOT FOUND, install Blender}"; [ -n "$B" ] && "$B" --version | head -1
