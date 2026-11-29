# Independent source-profile check and indoor JPEG replay

The 1.50 indoor JPEG reproduces the physical white selected from the RAW. On the 17:05:42 portrait, switching from the phone's physical white to the selected white raises the cheek's median blue value by 17 codes. Changing only the rendering profile changes the displayed colour-temperature estimate by more than 800 K while preserving the three measured region medians. A comparison of Kelvin across two profiles therefore overstated how much the physical white had moved.

## What the independent profile tests

An existing Cobalt Modular DCP identifies the Xiaomi 15 Ultra Rear Wide Camera and supplies separate tungsten and daylight colour matrices. This is an independent profile prediction. Its chart measurements, phone serial number and stream mode are unavailable. The external DCP carries the profile signature com.adobe. The four input DNGs have an empty camera calibration signature and unit default analogue balance. The external computation uses identity camera calibration for the signature mismatch. The baseline variants use the actual Camera2 matrices from the capture sidecar, with and without the 1.50 stream adjustment. The external profile and its look tables are absent from the app and this repository. Only the linear colour matrices enter the offline selector comparison.

For each standard white the table gives the larger of the unsigned R/G and B/G differences relative to the external profile, in stops. XYZ uses Y = 1 for both illuminants. The adjustment was originally fitted using white estimates from other phone lenses.

| Neutral standard | Camera2 alone | Shipped stream adjustment |
| --- | ---: | ---: |
| Daylight D65 | 0.539 | 0.025 |
| Tungsten A | 0.485 | 0.108 |

The fitted model's blue-to-green response is 1.7% below the independent model in daylight and 7.2% below it in tungsten. These are differences between models. A direct validation against physical Leica and phone patch responses under a common light remains outstanding.

## Recovered selector on four phone captures

The scene RAW, recorded brightness and target Leica calibration are held fixed within each row. A second run replaces only the source camera profile used to convert RAW colours. Temperatures below describe the white in the Leica target model. Each DNG reproduced its archived grid counts and black-subtracted sums.

| 15 Ultra main camera | Build 1.50 | Independent source profile |
| --- | ---: | ---: |
| Outdoor tree and sky | 6,050 K | 6,141 K |
| Indoor toy car | 3,511 K | 3,192 K |
| First indoor portrait, 16:51:41 | 2,862 K | No candidate within the supported profile interval |
| Later indoor portrait, 17:05:42 | 2,966 K | 3,027 K |

In the later portrait, classes 8 and 10 supplied 78 of 81 final weight units with the shipped profile and 100 of 104 with the external one. The resulting gains were 541/256/585 and 555/256/595. Both classifications genuinely use measured scene colours. Applying the complete DNG shading map to the selector input moved these estimates to 2,947 K and 2,984 K respectively. That input convention also made the current indoor toy-car replay cycle. These results give no basis to switch on shading compensation globally.

The external trial supplies a physical-camera neutral of 0.58094/1/0.35291 on the later portrait. The shipped neutral is 0.57064/1/0.33788. The full file has the neutral, gains, status, search trajectory and weight for all 48 combinations of four captures, three profiles and four shading conventions.

## Reconstructing the saved portrait

The Android-native host replay uses the same portrait RAW, lens shading, AMaZE conditioning, High contrast curve, colour processing, detail setting and output orientation for every render. Each variant's selected neutral controls both AMaZE and the physical colour transform. The physical-neutral variants run through both the original and the fitted rendering matrices. For the independent check only the chosen physical white is brought into the existing 1.50 renderer. The independent profile's creative rendering and tables are unused.

| Colour matrices for rendering | Physical neutral source | Renderer estimate | Cheek median R/G/B | Shirt median R/G/B |
| --- | --- | ---: | --- | --- |
| Camera2 | Phone Auto WB | 3,886 K | 196/166/147 | 200/186/171 |
| 1.50 | Phone Auto WB | 3,020 K | 196/166/147 | 200/186/171 |
| Camera2 | Build 1.50 selector | 3,785 K | 196/165/164 | 199/185/185 |
| 1.50 | Build 1.50 selector | 2,965 K | 196/165/164 | 199/185/185 |
| 1.50 | Independent-profile selector | 2,940 K | 194/166/158 | 197/186/180 |

The 3,027 K entry in the first table is what the selector proposes using the external source model. The 2,940 K entry is the 1.50 renderer's interpretation of that physical neutral. Comparing the actual source neutral or the rendered patch values avoids conflating those two quantities.

The original phone JPEG gave the same cheek and shirt medians as the shipped replay. Mean absolute R/G/B differences across the interior after 8× box downsampling were 0.327/0.213/0.444 on an 8-bit scale. Five synthetic gray inputs constructed with each variant's own selected sensor neutral rendered as equal R, G and B at each of the five levels. The saved DNG AsShotNeutral also matches the physical neutral recorded for JPEG preparation. This isolates the cast to the choice of physical white on this capture. It gives no ground truth for the actual room illumination or for what a physical M10-R would have chosen.

## Replay

Compile ProfileCrosscheck.java and Target.java against the 1.50 host classes, including Android-compatible org.json. Pass that classpath with the compiled host runner, the original profile registry, selector configuration, classification table, external DCP and capture DNGs to source_test.py. The matching JSON must sit beside each DNG. The grid helper supports this capture's 12 MP RGGB layout and validates the DNG gain maps and grid sums. The optical shading checks operate on their original grid samples. The profile file and DNG hashes are recorded in profile-results.json.

For the JPEG comparison, render_test.py accepts the later portrait DNG, profile-results.json, an output directory and the existing native host replay directory via --native-replay. Both numerical result files are included. The Android build remains at 1.50.

[Cobalt base profile documentation](https://www.cobalt-image.com/product/adobe-base-pack/) · [DNG SDK camera calibration signature handling](https://android.googlesource.com/platform/external/dng_sdk/+/refs/heads/android14-prebuilt-test/source/dng_color_spec.cpp)
