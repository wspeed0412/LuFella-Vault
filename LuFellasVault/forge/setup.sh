#!/bin/sh
# once per session. bpy needs Python 3.13 (its BVH does the baked shadows and the floating-part check); three.js draws the review renders
pip install numpy scipy pillow xatlas bpy && cd "$(dirname "$0")" && npm install --no-save three@0.160.0
