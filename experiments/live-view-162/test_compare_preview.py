import json
import runpy
import tempfile
import unittest
from pathlib import Path
from PIL import Image

folder = Path(__file__).resolve().parent
compare = runpy.run_path(str(folder.parent / "live-view-161" / "compare_preview.py"))["compare"]


class ShutterComparison(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.jpeg = Path(temp.name) / "shot.jpg"
        self.json = Path(temp.name) / "shot.json"
        Image.new("RGB", (400, 300), (128, 128, 128)).save(self.jpeg, quality=100)
        midgrey = ((128/255 + .055)/1.055)**2.4
        self.frame = dict(status="E1H_plan_displayed", displayedPlanId=7, colourSource="test",
                          modeDrawn="exposure_simulation", settled=True, focusPeaking=False,
                          sharpWidth=400, sharpHeight=300, sampleSide=16,
                          meanLinearY=midgrey/2, anyClippedFraction=0, blackFraction=0,
                          targetShutterNs=10_000_000, targetIso=100)
        self.view = dict(status="measured", ageMs=20, frame=self.frame)

    def result(self):
        self.json.write_text(json.dumps(dict(m10rExposure1C=dict(liveView161=self.view),
                             m10rExposureDelivery1K=dict(exposureTimeNs=20_000_000, iso=100))))
        return compare(self.json, self.jpeg)

    def test_old_capture_still_compares(self):
        self.assertAlmostEqual(self.result()["jpegMinusPreviewStops"], 1)

    def test_settled_tap_reports_sensor_exposure_and_jpeg_brightness_separately(self):
        self.view.update(displayStatusAtShutter="E1H_plan_displayed", displayedPlanAtShutter=7)
        self.frame["meterTiming162"] = dict(source="guarded_RAW", readings=8)
        result = self.result()
        self.assertAlmostEqual(result["deliveredMinusPreviewTargetEv"], 1)
        self.assertAlmostEqual(result["jpegMinusPreviewStops"], 1)
        self.assertEqual(result["meterTiming162"]["readings"], 8)

    def test_preceding_settled_frame_cannot_stand_in_for_mid_pan_tap(self):
        self.view.update(displayStatusAtShutter="display_only_exposure_transition", displayedPlanAtShutter=0)
        result = self.result()
        self.assertNotIn("jpegMinusPreviewStops", result)
        self.assertIn("between the centre sample and the shutter tap", result["comparison"])


if __name__ == "__main__":
    unittest.main()
