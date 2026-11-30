# Native libraries in the 1.52 test APK

CONTRAST4B through 1.51 copied 31 native libraries from a delivered APK. That APK was not available when 1.52 was built, and DETAIL4A changes `libdngCreator`, so all 31 were compiled from the hash-pinned sources by [build_apk.sh](build_apk.sh). Each output was compared with the delivered binary's SHA-256 in `checkpoints/contrast4b/manifest.json` ([full table](APK_PROVENANCE_1.52.json)).

| Result | Libraries (both ABIs unless noted) |
|---|---|
| **Byte-identical** to 1.48–1.51 (12) | `libm10rcolour3h`, `libm10rcolour3i`, `libm10rtungsten3j` (NDK r27c recipe); `libopencv_java4`, `libarchive-jni`, `libc++_shared` (AAR or NDK runtime) |
| **Same size**, different hash (11) | `liballocator`, `libcamera2native`, `libm10ramaze`, `libm10rexposureprep`, `libmcraw`; `libncnnMl` (arm64) |
| **Different size**, expected | `libdngCreator`: contains DETAIL4A |
| **Different size**, minor | `libflacRecorder` (−16 bytes), `libhalidealign` (arm64, −32 bytes), `libncnnMl` (armeabi-v7a, −128 bytes) |
| **Different size**, recipe unknown | `libm10rfirmwareshadow`: about 145 KB (arm64) and 120 KB (armeabi-v7a) smaller than delivered |

## Reproducibility check

`build_apk.sh` was run a second time in a different directory (`/home/user/build152-script` instead of `/home/user/build152`). The two APKs had identical Java code, resources and assets. Only CMake-built native libraries and the signature files differed:

- **Exactly 20 bytes (the SHA-1 build ID).** `liballocator`, `libcamera2native`, `libm10ramaze`, `libm10rexposureprep` and `libmcraw`, in both ABIs. These also match the delivered sizes exactly. That is strong evidence that they contain the same code as 1.48–1.51.
- **Embedded build path.** `libflacRecorder`, `libhalidealign`, `libncnnMl` and `libdngCreator` contain the build directory path. Source-file names compiled into asserts change length or layout with the directory. Their small size differences from the delivered binaries are consistent with a different build path.

No build recipe for the delivered `libm10rfirmwareshadow` was recorded in any branch. Its Java wrapper states that none of its results reach an exposure request or the preview plan. It verifies itself on load against a fixture: `nativeSelfTest` compares the metering arithmetic with stored output. The same sources pass that self-test byte-exactly on a host build at −O3 and −O0. The rebuilt library also passed on the phone: the 1.52 capture at 19:20 reported `nativeSelfTestPassed: true`.

To restore exact natives, extract the delivered APK's `lib/` into `app/src/main/jniLibs` (as `checkpoints/contrast4b/prepare_project.py --apk` does), keep only the rebuilt `libdngCreator.so`, and remove the `externalNativeBuild` block that `build_apk.sh` adds.

## Network notes for this environment

`dl.google.com` serves the Android SDK and NDK. Maven Central at `repo.maven.apache.org` and `repo1.maven.org` returned 404 with a long `retry-after` to this environment's proxy. [maven-central-mirror.gradle](maven-central-mirror.gradle) resolves those artifacts through Google's public mirror. The pinned PhotonCamera base came from a git fetch because `codeload.github.com` was refused. [assemble_from_git.py](assemble_from_git.py) runs the same per-file hash checks as `prepare_project.py` on that checkout.
