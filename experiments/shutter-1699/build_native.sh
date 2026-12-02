#!/usr/bin/env bash
set -euo pipefail
app=$(cd "$1" && pwd)
ndk=$(cd "$2" && pwd)
src="$app/app/src/main/cpp/amaze1a"
tools="$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
for abi in arm64-v8a armeabi-v7a; do
    case "$abi" in
        arm64-v8a) target=aarch64-linux-android24 ;;
        armeabi-v7a) target=armv7a-linux-androideabi24 ;;
    esac
    mkdir -p "$out/$abi"
    "$tools/$target-clang++" -std=c++17 -O2 -ffp-contract=off -fno-fast-math \
        -shared -fPIC -fvisibility=hidden -static-libstdc++ -Wl,--exclude-libs,ALL \
        -Wl,-soname,libm10ramaze.so -Wl,-z,max-page-size=16384 -Wl,-z,common-page-size=16384 \
        -Wl,--no-undefined -I"$src/upstream/include" "$src/jni.cpp" \
        "$src/upstream/amaze_m10r_fix1.cc" "$src/upstream/border.cc" -lm -o "$out/$abi/libm10ramaze.so"
    "$tools/llvm-strip" --strip-unneeded "$out/$abi/libm10ramaze.so"
done
for abi in arm64-v8a armeabi-v7a; do
    install -m 644 "$out/$abi/libm10ramaze.so" "$app/app/src/main/jniLibs/$abi/"
done
