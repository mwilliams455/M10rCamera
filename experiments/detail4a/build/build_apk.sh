#!/usr/bin/env bash
# Build the 1.52 DETAIL4A test APK from source.
#
#   ANDROID_HOME=/path/to/sdk experiments/detail4a/build/build_apk.sh /path/to/photoncamera-checkout /path/to/workdir
#
# The checkout must be eszdman/PhotonCamera at the CONTRAST4B baseCommit
# (4ee108e169496f429c0afa0cc33e57bb6b2ec724). The SDK needs platforms;android-36,
# build-tools;35.0.0, cmake;3.22.1, ndk;27.0.12077973 and ndk;27.2.12479018.
#
# Native strategy for this build: CONTRAST4B ships 31 native libraries copied
# from a delivered APK. This script instead compiles them from the pinned
# sources: the upstream CMake build (AGP default NDK 27.0.12077973) for the
# CMake targets, and the recorded build_native.py recipe (NDK r27c) for the four
# out-of-band libraries. See NATIVE_LIBRARIES.md for which outputs are proven
# byte-identical to the delivered binaries.
set -euo pipefail
REPO=$(cd "$(dirname "$0")/../../.." && pwd)
CHECKOUT=$1
WORK=$2
: "${ANDROID_HOME:?set ANDROID_HOME}"
APP="$WORK/PhotonCamera"

python3 "$REPO/experiments/detail4a/build/assemble_from_git.py" "$CHECKOUT" "$APP"
cd "$APP"
for p in exposure-trial reference-calibration daylight-comparison source-profiles daylight-endpoint \
         ir-range peer-stream photo-wb dim-wb portable-wb; do
  git apply "$REPO/experiments/wb-scene-inputs/$p.patch"
done
git apply "$REPO/experiments/detail4a/detail4a.patch"
echo "sdk.dir=$ANDROID_HOME" > local.properties

# Re-enable upstream's CMake build in this build tree (CONTRAST4B removed it).
python3 - <<'PY'
p = 'app/build.gradle'; s = open(p).read()
anchor = '\n    buildTypes {\n'
assert s.count(anchor) == 1
s = s.replace(anchor, '''
    // Build-tree only: compile native code from the pinned sources (upstream layout).
    ndkVersion "27.0.12077973"
    externalNativeBuild {
        cmake {
            version "3.22.1"
            path "src/main/cpp/CMakeLists.txt"
        }
    }
''' + anchor, 1)
open(p, 'w').write(s)
PY

# Out-of-band libraries: checkpoints/colourcache3h/verification/build_native.py recipe.
TC="$ANDROID_HOME/ndk/27.2.12479018/toolchains/llvm/prebuilt/linux-x86_64/bin"
F=(-std=c++17 -O3 -ffp-contract=off -fno-fast-math -shared -fPIC -fvisibility=hidden -static-libstdc++
   -Wl,--exclude-libs,ALL -Wl,-z,max-page-size=16384 -Wl,-z,common-page-size=16384 -Wl,--no-undefined)
cd app/src/main/cpp
for pair in arm64-v8a:aarch64-linux-android24 armeabi-v7a:armv7a-linux-androideabi24; do
  abi=${pair%%:*}; target=${pair##*:}; out=../jniLibs/$abi; mkdir -p "$out"
  "$TC/$target-clang++" "${F[@]}" m10rColour3H.cpp -o "$out/libm10rcolour3h.so"
  "$TC/$target-clang++" "${F[@]}" m10rColour3I.cpp -o "$out/libm10rcolour3i.so"
  "$TC/$target-clang++" "${F[@]}" m10rTungsten3J.cpp -ljnigraphics -o "$out/libm10rtungsten3j.so"
  "$TC/$target-clang++" "${F[@]}" mfmshadow2r/jni.cpp mfmshadow2r/firmware_metering.cpp \
      mfmshadow2r/m10r_metering.cpp mfmshadow2r/m10r_statistics.cpp -llog -o "$out/libm10rfirmwareshadow.so"
  for f in "$out"/*.so; do "$TC/llvm-strip" --strip-unneeded "$f"; done
done
cd "$APP"
chmod +x gradlew
./gradlew --no-daemon -I "$REPO/experiments/detail4a/build/maven-central-mirror.gradle" \
    -Pm10rDetail3D=true -Pm10rPeerPhotoWb=true :app:assembleDebug
ls -l app/build/outputs/apk/debug/
