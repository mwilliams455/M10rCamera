#!/usr/bin/env bash
set -euo pipefail
app=$(cd "${1:?Android source tree required}" && pwd)
ndk=$(cd "${2:?Android NDK r27c directory required}" && pwd)
bin="$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
cat > "$scratch/exports" <<'MAP'
{ global: Java_com_particlesdevs_photoncamera_m10r_M10RJpegNative_*; local: *; };
MAP
for abi in arm64-v8a armeabi-v7a; do
    case "$abi" in
        arm64-v8a) target=aarch64-linux-android24 ;;
        armeabi-v7a) target=armv7a-linux-androideabi24 ;;
    esac
    "$bin/$target-clang++" -std=c++17 -O3 -ffp-contract=off -fno-fast-math -shared -fPIC \
        -ffunction-sections -fdata-sections -fvisibility=hidden -static-libstdc++ \
        -Wl,--gc-sections,--exclude-libs,ALL,--no-undefined,--version-script="$scratch/exports" \
        -Wl,-z,max-page-size=16384,-z,common-page-size=16384,-soname,libm10rjpeg170.so \
        "$app/app/src/main/cpp/m10rRender.cpp" -ljnigraphics -o "$scratch/$abi.so"
    "$bin/llvm-strip" --strip-unneeded "$scratch/$abi.so"
done
for abi in arm64-v8a armeabi-v7a; do
    install -Dm644 "$scratch/$abi.so" "$app/app/src/main/jniLibs/$abi/libm10rjpeg170.so"
done
