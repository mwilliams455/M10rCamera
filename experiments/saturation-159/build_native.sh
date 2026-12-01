#!/usr/bin/env bash
set -euo pipefail
app=$(cd "${1:?application source tree required}" && pwd)
ndk=$(cd "${2:?Android NDK r27c directory required}" && pwd)
toolchain="$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
source_dir="$app/app/src/main/cpp"
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
for abi in arm64-v8a armeabi-v7a; do
    case "$abi" in
        arm64-v8a) target=aarch64-linux-android24 ;;
        armeabi-v7a) target=armv7a-linux-androideabi24 ;;
    esac
    "$toolchain/$target-clang++" -std=c++17 -O3 -ffp-contract=off -fno-fast-math \
        -shared -fPIC -fvisibility=hidden -static-libstdc++ -DM10R_SATURATION_TILES_ONLY \
        -Wl,--exclude-libs,ALL -Wl,-z,max-page-size=16384 -Wl,-z,common-page-size=16384 \
        -Wl,--no-undefined -Wl,-soname,libm10rsaturation159.so \
        "$source_dir/m10rRender.cpp" "$source_dir/m10rColour3H.cpp" "$source_dir/m10rColour3I.cpp" \
        -o "$scratch/$abi.so"
    "$toolchain/llvm-strip" --strip-unneeded "$scratch/$abi.so"
done
for abi in arm64-v8a armeabi-v7a; do
    install -Dm644 "$scratch/$abi.so" "$app/app/src/main/jniLibs/$abi/libm10rsaturation159.so"
done
