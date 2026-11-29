# 1.50 dim indoor white balance

The 1.49 phone capture at 16:51:41 on 29 November used the registered 4096 × 3072 main camera at f/1.63, ISO 1250 and 36.51 ms. Auto WB was active. The DNG AsShotNeutral was [0.609375, 1, 0.326171875]. The DNG reproduced all 1,408 RAW colour sums and 352 sample counts in the sidecar. Both the saved JPEG and DNG used the vendor white. The photo used High contrast.

## Why 1.49 fell back

The matching registry entry and physical fingerprint passed. The delivered exposure was EV100 2.541. The exposure reference fit began at EV100 2.696. The profile selection returned early and reported the generic NO_USABLE_STREAM_PROFILE. Bypassing just that check in replay exposed a second problem. The first trial at profile index 32 yielded 2,704 K, below the 2,856 K calibration endpoint. The solver rejected the intermediate estimate before trying the endpoint.

## Changes

At the lowest measured Leica exposure the model estimates a brightness control of −252 and the camera recorded −377. For exposures below the fit, 1.50 can reuse the recorded dim endpoint if the extrapolated control stays inside that measured-to-fitted control interval. Every integer in the interval must produce identical class priors. Negative brightness has one effective infrared state in this selector. The current assets satisfy that test. The low-exposure extension ends at EV100 2.106 with this fit. Controls beyond the supported interval keep the existing fallback.

A provisional warm estimate can now direct the solver to the tungsten endpoint. Both starting profiles must still converge independently, the final temperature must lie inside the existing allowed interval, measured colour classes must have weight, and the gains must round-trip through the photographic renderer. The algorithm and the bounds use the supplied source profile and selector configuration. No phone-model or skin-colour rule was added. A matched stream with unusable exposure also records its exposure status in the photo decision.

## Verification

| 16:51 portrait | 1.49 on device | 1.50 replay |
|---|---|---|
| Source | Phone Auto WB | Measured RAW with matched stream profile |
| Target gains R/G/B | 717 / 256 / 729 | 524 / 256 / 630 |
| Target-space white | About 3,602 K | About 2,862 K |
| Physical-camera AsShotNeutral | 0.609375 / 1 / 0.326172 | 0.590651 / 1 / 0.305830 |

Both searches settled on profile 127 via 128. Measured classes supplied 92 of 93 weight units. The native pixel replay kept the same RAW, High contrast, tone and detail. The forehead sample median changed from sRGB (207, 173, 123) to (209, 172, 135). The shirt sample changed from (198, 182, 155) to (200, 181, 166). The two November daylight and mixed-light regressions kept their earlier gains. There is no simultaneous M10-R reference for the portrait.

The assembled 1.50 test APK has version code 29009, the same package and signing certificate as 1.49, and 31 byte-identical native libraries from CONTRAST4B. Signature and ZIP integrity checks passed. The 28 focused JVM tests in 11 classes passed, including the new recorded RAW grid through selection, production JPEG colour preparation and DNG metadata preparation. Hardware capture on 1.50 remains the next verification. APK SHA-256 is `e428029f6d04ae1a856e2a65baff75eb26abf4b7440e9b73f962e1afe0e8c9fc`.

Apply dim-wb.patch after the eight patches documented for 1.49. Use the same Gradle properties and build command documented in PHOTO_WB.md. On a fresh indoor capture, inspect m10rPhotoWhiteBalance.status and dngWhiteBalance3O.peerSourceProfileWritten.
