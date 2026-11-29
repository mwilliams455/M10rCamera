# M10-R Auto WB on supported mobile cameras

Version 1.51 (29010) runs the recovered Leica white-balance selector using the physical camera's reported Camera2 colour and calibration matrices. Any supported RAW stream with a bound capture, usable calibration and compatible Bayer geometry can take this path. It works without a registered camera model, lens fingerprint or delivered-stream hash. The Xiaomi 15 Ultra is the tuning handset.

The selector measures one photographic RAW exposure. On success the JPEG and the matching DNG share the selected physical-camera neutral. On a generic camera path the source calibration scale is unity. The app records the source as PHYSICAL_CAMERA2 in the diagnostic trial and in the applied photo decision. A validated candidate must still converge with measured scene colours and reproduce its gains in photographic rendering. Unsupported metadata, unresolved white or failed verification leave the capture using its existing white-balance behaviour. Manual and preset white balance keep their existing selection.

When the native matrices yield no candidate, a first-party calibration measured on the exact same stream can supply a second attempt. The original 15 Ultra main-camera correction came from three first-party lens-switch capture sequences. Its stream key, physical fingerprint and full uncropped dimensions must all match. Other cameras use their own physical calibration. A missing registry cannot withhold a successful Camera2 candidate.

## Verification

Twenty-nine Android JVM tests passed. The new regression uses the RAW grid and native matrices from an unregistered 11.5 mm telephoto on the tuning handset. With the frame metadata bound and no registry identity, the selector returned 851/256/392. Its decision reached the JPEG colour preparation and matching DNG metadata. The DNG used that camera's calibration. The test also exercises crop parity, bounds and padded geometry. Other tests cover four standard Bayer arrangements, several RAW bit depths, single and dual illuminants, manual settings, fallback and the existing tuned-stream path.

A host replay evaluated 39 archived handset captures using their recorded source matrices, RAW grids and exposure metadata with a controlled, bound-frame input and without a registry entry. Ten produced a candidate, including seven of nine 11.5 mm telephoto frames and three main-camera frames. The remaining inputs produced a fallback status. Repeated frames revisit the same scenes. The replay demonstrates software behaviour on the tuning handset's sensors. Physical validation on another handset and validation of the indoor portrait colour against Leica reference data remain open.

The signed APK has the same application ID and signing certificate as 1.50. All 280 packaged asset files and 31 native libraries match 1.50. Both APKs passed archive and package-signature verification. The APKs contain no Cobalt profile, DCP or XMP asset. The project's Cobalt exclusion also covers offline research, comparisons and release decisions.

## Build

Apply portable-wb.patch immediately after dim-wb.patch on the assembled CONTRAST4B source using the build instructions in the parent README. The patch was applied to clean copies of its 1.50 input files and the result compared with the compiled source.

APK SHA-256 is e5b71e68216651d393f030c3e1491d6a6711d7e12180c4b14586466d9e7dd990.
