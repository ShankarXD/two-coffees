#!/bin/bash
# voices and character models are downloaded once and cached, never stored in this repo; each file is checked
set -e; mkdir -p vrm out stories
get(){ [ -f "$2" ] && echo "$3  $2" | sha256sum -c --quiet 2>/dev/null && return; curl -fsSL --retry 5 --retry-delay 5 -o "$2" "$1"; echo "$3  $2" | sha256sum -c --quiet; }
V=https://raw.githubusercontent.com/madjin/vrm-samples/e16eb187100149a315ad92c3c9968f1d5baa6c7d/vroid; K=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
get $V/stable/AvatarSample_A.vrm vrm/AvatarSample_A.vrm b86b0b8a66d48911431d6f920a5211a974226f83aa672eca3f3dfade58ac346e
get $V/beta/HairSample_Male.vrm vrm/HairSample_Male.vrm 7aeca142dabbc26ba0f5b9c998c8f3cb6df341287d67788427ac837223785a3f
get $K/kokoro-v1.0.int8.onnx kokoro-v1.0.int8.onnx 6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb
get $K/voices-v1.0.bin voices-v1.0.bin bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d
