# Root causes: 1.69.11 exposure varies, and an unsettled press waits

**Summary.** The M10-R brightness value (BV) in this port is not measured. Each RAW probe infers it from the exposure the phone's own auto-exposure chose for that preview frame. The live viewfinder reading is scene-referred, but its absolute level is copied from those probes. So whenever a new probe recalibrates the level, the viewfinder and the next photo inherit whatever the phone's AE was doing when that probe was taken. The first probe after launch is adopted whole without checking that the phone's AE had settled. The 1.69.11 shutter then treats that level as calibrated, because its check compares the level with the very probe it was copied from.

The firmware's live-view BV is its own sensor measurement (`BvCMOS`), updated only outside a ±25-count band. [BV source research](../../research/M10R_EXPOSURE_ENGINE_v0_03_BV_SOURCE_AND_A_MODE_ORACLE.md)

## How exposure is chosen in 1.69.11

1. **Each RAW plan anchors to the phone's AE.** `M10RAe1BPolicy.solve` computes `BV = Tv + Av − Sv` from the preview frame's shutter and ISO, then runs the A-mode oracle with the Leica corrections (Multi-Field, highlight limit, baseline, user EV). If the phone is still converging, hunting or applying its own content-dependent target, the plan moves with it one to one. The Multi-Field correction responds to the pattern of brightness, not to absolute level, so it does not cancel this.
2. **The live level is the live reading plus an offset learned from those plans.** The reading divides out the frame's exposure, so it follows the scene, not the phone. The offset is `plan − reading` at the probe's sensor time. It therefore equals the phone's AE error at that moment, plus the plan's corrections.
3. **The first plan is taken whole, settled or not** (`decide`, `first_RAW`). Later settled plans replace it whole (`settled_RAW_first`) or move it 50–75% of the way. Unsettled ones only bound it within 1 stop.
4. **The shutter latches the shown level.** `steadyShutterProduct` accepts a level when `|rawMinusLevelEv| ≤ 1/3`. Right after `first_RAW` that gap is 0 by construction. `hasSettledCalibration` checks that the current live readings are steady, not that the phone was steady when the probe was taken. Fallback paths (`shutter_recheck` and the in-flight RAW paths) retarget to the shown level when the frozen frame has one, and otherwise use the phone-anchored plan directly.

## Evidence

| Source | What it shows |
| --- | --- |
| [1.69.4 handset pair](../shutter-1695/README.md), two consecutive `steady_measured_live_level` presses | 36.0 ms ISO 640, then 35.0 ms ISO 1600: **1.28 EV apart**. The live reading moved 0.13 EV. The offset moved from −3.99 (`first_RAW`) to −2.72 (`settled_RAW_first`). Shot 1 was 1.07 EV below the phone's own preview, shot 2 0.12 EV above it. |
| [1.69.5 handset shot](../shutter-1696/verification.json) | The shot matched the viewfinder exactly, but was **+0.82 EV** from the fresh RAW meter. The level was still aligned to plan 1. |
| [1.69.2 handset shot](../shutter-1693/verification.json) | `in_flight_post_press_raw`, **−1.76 EV** from the fresh RAW. |
| [1.69 recording](../live-view-169/README.md), holding still | The RAW gap went 0 → +0.5 → −0.4 → 0. Each settled probe moved the viewfinder and the next shot by 0.2–0.4 stop with no scene change. |
| [1.69.10 six-shot burst](../shutter-16911/verification.json) | Four `steady_measured_live_level` and two `shutter_recheck` decisions on one scene; the delivered products spanned 0.18 EV. The level happened to be settled. |
| Reproduction on the 1.69.11 source ([test](M10RRootCause16911Test.java)) | Steady scene, phone AE climbing from ISO 700 to 1600 after launch, launch probe at ISO 700. The shutter accepts the launch level. After the first settled probe, the next accepted press is **1.19 stops brighter** with an identical live reading. |

## Ruled out

- **Sensor delivery.** Camera2 delivered the requested shutter and ISO on all six 1.69.10 shots.
- **Development.** Rendering is proportional to the RAW; no per-shot brightness gain was found. A brightness difference starts at the chosen physical exposure.
- **The two tap allocators.** `retarget` and `allocateLiveReading` can split shutter and ISO differently, but both must land within 1/24 stop of the shown product.
- **White balance resets.** In Auto WB the white balance key is constant, so it does not reset the learned level.

## Second issue: an unsettled press waits for a new RAW measurement

The user reported that when the exposure has not settled at the shutter press, the app seems to wait for it to settle and then takes the photo. A 1.69.11 capture on 2 December 2026 at 11:23:46 (1×, inside a moving vehicle, about 2 seconds after the camera opened) shows why. Numbers come from its capture JSON and the screen recording read at 10 fps. Neither is committed.

**What happened**

| Time from press | Event |
| ---: | --- |
| before | The camera opened and the phone's AE swung from ISO 246 to 63 in a second. The first RAW landed mid-swing and was adopted whole (`first_RAW`, alignments 1). The viewfinder was drawn 1.06 stops above the phone's preview. |
| 0 | Press. Over the last 0.75 s the phone's exposure had moved 0.34 stop and the live reading 0.11 stop. Only the phone was moving, but that crossed the 1/3-stop `adjusting` threshold, so the tap did not latch (`latched: false`, `display_evidence_ineligible_at_press`). |
| 0.50 s | With no latch, the shutter fell back to a foreground RAW meter frame (`m10rStartProbe1A(false)`) at the phone's then-current exposure, 10 ms ISO 66. |
| 1.34 s | After that frame was reconstructed and metered, the photo was requested (`shutter_recheck`). |
| 1.48 s | Sensor exposure. 1.69's transition rule put the shot 1/3 stop above the fresh measurement: 7.28 ms ISO 100. That is 1.28 stops darker than the viewfinder at the press. |
| about 3.9 s | The first settled RAW arrived and the viewfinder dropped to the phone's level, close to where the photo had been exposed. |

**Why.** An ordinary press in 1.69.11 shoots at once only when the view passes the steady test. Otherwise it returns to the guarded path: a separate RAW meter capture, its reconstruction and metering, and only then the photo request. That path is slow by construction, about 1.3–1.5 s here. Its exposure also comes from a frame taken after the press. Because the phone's AE keeps converging during the wait, the photo is both late and exposed for the settled state. This makes it look like the camera waited for the exposure to settle.

Two details make this path more common than it needs to be:

- **The steady test counts the phone's own AE movement.** The live reading already divides out the phone's exposure, so phone movement alone does not make the scene reading unreliable. Here the scene reading moved only 0.11 stop.
- **The 1.69 rule asks for a fresh measurement during transitions.** That assumes one is being taken. It is the rule that pulled this photo to the post-press measurement.

**The exposure was available at the press.** The phone's preview at the press (10 ms ISO 85) with the plan's Leica correction (−0.19 stop) gives 0.744 × 10⁹ ns·ISO. That is within 0.03 stop of the photo that was actually taken 1.48 s later.

## The two fixes

1. **Trust the live level only after a settled calibration.** This fixes the exposure that varies on a steady scene.
   - Keep a probe taken while the phone's AE was moving as provisional. That includes the first one after launch.
   - Expose whether the level has a settled alignment, and require it in `steadyShutterProduct` and `allocateAtTap`.
   - Until a settled probe arrives, the viewfinder and the shutter both use the phone-anchored estimate: the current preview exposure through the A-mode oracle with the latest plan's corrections. They stay equal to each other, and nothing waits.
   - Longer term, measure BV from the RAW itself, scene-referred: mean metered signal ÷ (exposure time × ISO), with a constant per physical stream from that camera's RAW metadata and project captures. Probes then agree regardless of the phone's AE state. The level's offset becomes nearly constant for the stream, as `BvCMOS` is for the M10-R. Keep each constant scoped to the exact stream it was measured on.
2. **Never make an ordinary press wait for a new measurement.** This fixes the delayed shot.
   - Decide the exposure on the shutter action thread from what is known at the press, and submit the photo straight away.
   - Steady view with a settled calibration: the shown level, as now.
   - Adjusting view with a settled calibration: the newest live reading plus the offset, without the 4:2:1:1 smoothing or the display glide. This is where the viewfinder is heading, like the M10-R using its current BV at release.
   - No settled calibration yet: the phone-anchored estimate from fix 1.
   - Phone AE movement alone no longer counts as adjusting, and 1.69's fresh-measurement band is removed. A background RAW that is already complete still recalibrates the level afterwards, but the press never waits for one.
   - A foreground RAW meter frame is kept only for when no usable preview metadata exists, such as the first frames after opening the camera or switching lens.

With both fixes, the 11:23:46 press would have been submitted at once at about 0.74 × 10⁹ ns·ISO, the same exposure the delayed photo got. A steady scene would no longer jump by a stop between consecutive presses.

## Running the reproduction

Copy `M10RRootCause16911Test.java` into `app/src/test/java/com/particlesdevs/photoncamera/m10r/` of a 1.69.11 project built with `experiments/shutter-16911/prepare.py`. Then run `:app:testDebugUnitTest --tests 'com.particlesdevs.photoncamera.m10r.M10RRootCause16911Test'` with the Gradle options from [1.62](../live-view-162/README.md). It passed on the 1.69.11 source on 2 December 2026 and prints `diff 1.193`.

## Testing status

The first issue is a code and record analysis with a host reproduction. The second uses one 1.69.11 capture and recording from the user's Xiaomi 15 Ultra 1× camera on 2 December 2026. Neither fix has been built or tested on a device yet.
