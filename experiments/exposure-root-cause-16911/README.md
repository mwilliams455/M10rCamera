# Root cause: why 1.69.11 exposure varies on a steady scene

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

## What would fix it

1. **Short term.** Do not let the shutter latch a level calibrated only by an unsettled probe. Expose whether the level has a settled alignment and require it in `steadyShutterProduct`. Accept the first probe only when the phone was settled around it. Until then, use the fresh RAW check. The first photo after launch becomes slower but consistent.
2. **Structural.** Measure BV from the RAW itself, scene-referred: mean metered signal ÷ (exposure time × ISO) with a per-stream constant from that camera's RAW metadata and project captures. Probes then agree regardless of the phone's AE state. The live level's offset becomes a near-constant for that stream, as `BvCMOS` is for the M10-R. Keep the constant scoped to the exact physical stream it was measured on.

## Running the reproduction

Copy `M10RRootCause16911Test.java` into `app/src/test/java/com/particlesdevs/photoncamera/m10r/` of a 1.69.11 project built with `experiments/shutter-16911/prepare.py`. Then run `:app:testDebugUnitTest --tests 'com.particlesdevs.photoncamera.m10r.M10RRootCause16911Test'` with the Gradle options from [1.62](../live-view-162/README.md). It passed on the 1.69.11 source on 2 December 2026 and prints `diff 1.193`.

## Testing status

This is a code and record analysis. No new handset capture was taken for it. The Xiaomi 15 Ultra 1× records above are the only device evidence.
