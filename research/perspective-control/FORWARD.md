# How the M10-R chooses the Perspective Control crop

The M10-R crop can be reproduced from pitch, roll, focal length, orientation and the aspect ratio of the working frame. Across four landscape photographs, the Java calculation and both firmware releases each reproduced the eight saved corner coordinates and the height scale to all ten decimal places. The measurements cover one original 50 mm DNG and three 21 mm Lightroom exports. [Forward results](forward-evidence.json) · [Photographs and provenance](README.md#checks-against-photographs)

## Lens and angle limits

| Leica 35 mm focal setting | Maximum pitch used for correction |
| --- | ---: |
| 16, 18 mm | 24° |
| 21 mm | 27° |
| 24 mm | 29° |
| 28 mm | 32° |
| 35 mm | 36° |
| 50 mm | 42° |
| 75, 90, 135 mm | 45° |

The cap applies to tilt in either direction. A camera pitched up 35° at 24 mm gets the same guide as a camera pitched up 29°. At 35 mm the same 35° tilt receives the full correction. For these ten focal lengths, tilting more than 45° up or down, or rolling more than 15° to either side, returns invalid corners and a full frame. Both endpoints are accepted. If both limits are exceeded, the reported status is the roll limit.

An integer focal length below 16 mm returns invalid corners. At other unlisted focal lengths, including 23 and 26 mm, the routine returns **valid** corners spanning the entire frame and a scale of 1. The replay checked every integer from 0 to 150 mm at a tilted pose. A near-level pose with both angles below 0.001° in magnitude also returns the full frame.

The routine checks the unrotated working aspect before taking portrait orientation into account. It accepts a ratio within 0.002 of 1.5 and rejects 4:3 and 2:3 inputs. A portrait photo uses the same landscape working frame with a separate quarter-turn. The original DNG's stored raster measures 7872 × 5208 and its Perspective Control metadata records a 3:2 target. The four photo replays use that nominal 3:2 geometry. [Recorded inputs](evidence.json)

## Crop construction

The solver levels four pinhole rays through the full-frame corners using the accepted pitch and roll. On that level plane it compares two rectangles with the working aspect ratio. One is centered on the projected optical axis. For upward tilt, the other rectangle places its top edge at the lower of the two projected top corners. For downward tilt it places its bottom edge at the higher of the two bottom corners. Leica sizes the shifted candidate from its opposite two corners and chooses the taller candidate, with a height scale capped at 1. Pure roll uses the centered rectangle. The solver projects the chosen corners back onto the sensor, orders them for the recorded orientation, and clips each coordinate to the interval from 0 to 1. [Java implementation](M10RPerspectiveGeometry.java)

The reference firmware calls the geometry routine at IMG-System section offset `0x1568f0` from the capture path at `0x16b442`. The angle and focal limits are at `0x113974`, the two framing calculations at `0x112988` and `0x112d3c`, and the orientation mapping at `0x156d9c`. In release 20.20.47.37 the corresponding geometry entry and limiter are at `0x1539e8` and `0x110f64`. The verifier runs both releases' geometry and matrix arithmetic with distinct call orders. [Verifier](verify_forward.py)

## Verification

Both camera releases returned identical status, validity, scale and corners for all 1,988 synthetic inputs and the four photographs. The synthetic set covers four orientations, positive and negative tilt, the limit on either side of each supported lens's cap, small angles, off-table focal lengths and aspect ratios near the rejection threshold. In those cases the Java height scale matched exactly and the largest absolute difference in any normalized corner coordinate was below 1 × 10⁻¹⁵. The steep and portrait cases are firmware comparisons. All four real photographs were taken upright in landscape.

The image check mapped the Java-predicted corners to the output frame and compared the resulting positions with independently matched features in the published before/after pairs. It used only the pose and lens to predict the crop within the nominal 3:2 landscape frame. [Pixel measurements](forward-evidence.json)

| 2,000-pixel-wide export | Matched features | Median position error | 90th percentile |
| --- | ---: | ---: | ---: |
| R1007840 | 299 | 0.118 px | 0.221 px |
| R1007888 | 1,795 | 0.195 px | 0.386 px |
| R1007901 | 1,728 | 0.187 px | 0.444 px |

## First handset test

On the Xiaomi 15 Ultra at 1×, record the active physical camera, source crop, effective field of view, sensor orientation, and timestamped attitude at preview and exposure. Express the same centered 3:2 working frame in preview and sensor coordinates. Check a vertical doorway level and tilted in landscape and both portrait orientations. Display the predicted guide over the existing viewfinder and compare its four points with the guide frozen at shutter time. In Continuous High, match each guide to its own exposure timestamp. Keeping the guide in the display layer lets the host tracker and metering continue to use the full source frame.

An off-table phone focal length needs an explicit choice of working field of view or a separately validated extension of the optical model. Rounding it to a nearby Leica lens changes the ray geometry. The [1.74 handset build](../../experiments/perspective-guide-174/README.md) implements a continuous extension using each physical lens’s calibrated field of view. Version 1.73 is the handset-accepted baseline.

## Reproduce

Use Python 3.11 or later, JDK 17 or later, and the two IMG-System sections extracted as described in the [original replay instructions](README.md#reproduce-the-measurements). The firmware images are local inputs. To repeat the pixel check, place the same six published JPEGs in `inputs` and install the image dependencies listed there. Omit `--images` to run the geometry and recorded-photo checks on their own.

```sh
python3 -m pip install unicorn==2.1.4
python3 research/perspective-control/verify_forward.py \
  --introduction work/20.20.47.37/091_IMG-System.bin \
  --reference work/30.22.23.34/092_IMG-System.bin \
  --images inputs --output work/forward-evidence.json
```
