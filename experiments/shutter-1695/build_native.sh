#!/usr/bin/env bash
set -euo pipefail
app=$(cd "$1" && pwd)
ndk=$(cd "$2" && pwd)
output=$(mktemp -d)
trap 'rm -rf "$output"' EXIT
tools="$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
sources="$app/app/src/main/cpp"
flags=(-std=c++17 -O3 -ffp-contract=off -fno-fast-math -shared -fPIC -fvisibility=hidden -static-libstdc++ -Wl,--exclude-libs,ALL -Wl,-z,max-page-size=16384 -Wl,-z,common-page-size=16384 -Wl,--no-undefined)
for abi in arm64-v8a armeabi-v7a; do
    case "$abi" in
        arm64-v8a) target=aarch64-linux-android24 ;;
        armeabi-v7a) target=armv7a-linux-androideabi24 ;;
    esac
    cd "$sources"
    mkdir -p "$output/$abi"
    "$tools/$target-clang++" "${flags[@]}" m10rColour3I.cpp -o "$output/$abi/libm10rcolour3i.so"
    "$tools/$target-clang++" "${flags[@]}" -DM10R_SATURATION_TILES_ONLY -Wl,-soname,libm10rsaturation159.so m10rRender.cpp m10rColour3H.cpp m10rColour3I.cpp -o "$output/$abi/libm10rsaturation159.so"
    "$tools/llvm-strip" --strip-unneeded "$output/$abi/libm10rcolour3i.so" "$output/$abi/libm10rsaturation159.so"
done
for abi in arm64-v8a armeabi-v7a; do
    install -m 644 "$output/$abi/"*.so "$app/app/src/main/jniLibs/$abi/"
done
