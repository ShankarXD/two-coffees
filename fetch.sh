#!/bin/bash
# voices and character models are downloaded once and cached, never stored in this repo; each file is checked
set -e; mkdir -p vrm out stories
get(){ [ -f "$2" ] && echo "$3  $2" | sha256sum -c --quiet 2>/dev/null && return; curl -fsSL --retry 5 --retry-delay 5 -o "$2" "$1"; echo "$3  $2" | sha256sum -c --quiet; }
V=https://raw.githubusercontent.com/madjin/vrm-samples/e16eb187100149a315ad92c3c9968f1d5baa6c7d/vroid; K=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
get $V/stable/AvatarSample_C.vrm vrm/AvatarSample_C.vrm 395d5b04696e888f07bc856ae01bf72a974b7e773132c7443dc59d1688045b8a
get $V/beta/HairSample_Female.vrm vrm/HairSample_Female.vrm adfd242317aaabc773f31f7fff7b013979fbb5baa47e97427a78913d9cb4e979
get $V/beta/Darkness_Shibu.vrm vrm/Darkness_Shibu.vrm 0b50573d2d054d98c0a6fc5a5ce872e1b2c8bff8718476ff72a9a68c48674fd8
get $V/beta/Sakurada_Fumiriya.vrm vrm/Sakurada_Fumiriya.vrm d8fb05f33e377df028cb6b9d58c441ce68326c41fa23f6c735d40c65ae3dc710
get $V/beta/Sendagaya_Shino.vrm vrm/Sendagaya_Shino.vrm 1e177c1a7b14f783a9c48395831db8616260d3bddd4154cb2784b779adca49b5
get $V/beta/Sendagaya_Shibu.vrm vrm/Sendagaya_Shibu.vrm b7bcad5e5890abc4d7c65f9afc31da2445db03197d44f1ec10447f9db5abeaff
get $V/beta/Vivi.vrm vrm/Vivi.vrm eaf902e041a7a810f1423599ae75682f61184ab6ef0206da9a8ed9caa8ec3a9d
get $V/beta/Victoria_Rubin.vrm vrm/Victoria_Rubin.vrm b1372131bdbf233f46320146d565f342a7e4f6f4b8f2aefb301f1a283ec07e1e
get $V/stable/AvatarSample_A.vrm vrm/AvatarSample_A.vrm b86b0b8a66d48911431d6f920a5211a974226f83aa672eca3f3dfade58ac346e
get $V/beta/HairSample_Male.vrm vrm/HairSample_Male.vrm 7aeca142dabbc26ba0f5b9c998c8f3cb6df341287d67788427ac837223785a3f
get $K/kokoro-v1.0.int8.onnx kokoro-v1.0.int8.onnx 6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb
get $K/voices-v1.0.bin voices-v1.0.bin bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d
