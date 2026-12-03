#!/usr/bin/env bash
set -euo pipefail
app=$(cd "${1:?Android source tree required}" && pwd)
ndk=$(cd "${2:?Android NDK r27c required}" && pwd)
bin="$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
for abi in arm64-v8a armeabi-v7a; do
    case "$abi" in
        arm64-v8a) compiler=aarch64-linux-android26-clang++ ;;
        armeabi-v7a) compiler=armv7a-linux-androideabi26-clang++ ;;
    esac
    "$bin/$compiler" -std=c++17 -O3 -ffp-contract=off -fvisibility=hidden -fPIC -shared \
        -fno-exceptions -fno-rtti -nostdlib++ -Wl,--no-undefined,-z,max-page-size=16384 \
        -Wl,-soname,libm10rperspective175.so "$app/app/src/main/cpp/m10rPerspectiveJpeg.cpp" \
        -ljnigraphics -o "$temp/$abi.so"
    "$bin/llvm-strip" --strip-unneeded "$temp/$abi.so"
    install -Dm644 "$temp/$abi.so" "$app/app/src/main/jniLibs/$abi/libm10rperspective175.so"
done
