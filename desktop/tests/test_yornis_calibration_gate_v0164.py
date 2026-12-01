from __future__ import annotations

import sys
import unittest
from pathlib import Path

DESKTOP = Path(__file__).resolve().parents[1]
if str(DESKTOP) not in sys.path:
    sys.path.insert(0, str(DESKTOP))

import yornis_calibration_gate_v0164 as gate
import research_workflow as workflow
from yornis_calibration import calculate_mm_per_px


class FakeClassic:
    individual_measurements = {"Steiner": ["SNA"]}  # Angular-only selection.
    calibration_mode = False
    calib_mode = False

    def __init__(self):
        self.calibration_points = []
        self.calibration_real_mm = None
        self.mm_per_px = None
        self.points = {"old": (10.0, 20.0)}
        self.calculated = False
        self.start_calls = 0
        self.loaded = []

    def winfo_children(self):
        return []

    def after_idle(self, callback):
        callback()

    def load_image_file(self, image_path):
        self.loaded.append(image_path)
        # Legacy versions may invoke the calibration prompt during image load.
        self.start_calibration()
        return image_path

    def start_calibration(self):
        self.start_calls += 1
        self.calibration_real_mm = 25.0
        return 25.0

    def finish_calibration(self):
        self.mm_per_px = calculate_mm_per_px(
            self.calibration_points[0],
            self.calibration_points[1],
            self.calibration_real_mm,
        )
        self.calibration_mode = True  # Simulate an older version leaving this flag on.
        return self.mm_per_px

    def calculate(self):
        self.calculated = True
        return "calculated"


class CalibrationGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        gate.install_individual(FakeClassic)

    def setUp(self):
        self.app = FakeClassic()

    def test_every_analysis_requires_calibration_including_angular_only(self):
        self.assertTrue(gate._requires_calibration(self.app))
        self.app.individual_measurements = {"Ricketts": ["SNA"]}
        self.assertTrue(gate._requires_calibration(self.app))
        self.app.individual_measurements = {}
        self.assertTrue(gate._requires_calibration(self.app))

    def test_load_blocks_landmarks_and_starts_a_fresh_image_calibration(self):
        self.app.load_image_file("radiograph-1.png")
        self.assertEqual(self.app.loaded, ["radiograph-1.png"])
        self.assertEqual(self.app.points, {})
        self.assertEqual(self.app.calibration_points, [])
        self.assertIsNone(self.app.mm_per_px)
        self.assertFalse(self.app._yomdental_image_calibrated_v0164)
        self.assertTrue(self.app.calibration_mode)
        self.assertEqual(self.app.start_calls, 1)

    def test_analysis_is_blocked_until_two_distinct_reference_points_are_accepted(self):
        self.app.load_image_file("radiograph-1.png")
        self.assertIsNone(self.app.calculate())
        self.assertFalse(self.app.calculated)

        self.app.calibration_points = [(10.0, 20.0), (110.0, 20.0)]
        self.app.finish_calibration()
        self.assertAlmostEqual(self.app.mm_per_px, 0.25)
        self.assertTrue(self.app._yomdental_image_calibrated_v0164)
        self.assertFalse(self.app.calibration_mode)
        self.assertFalse(self.app.calib_mode)
        self.assertEqual(self.app.calculate(), "calculated")
        self.assertTrue(self.app.calculated)

    def test_invalid_or_coincident_reference_points_do_not_unlock_analysis(self):
        self.app.load_image_file("radiograph-1.png")
        self.app.calibration_points = [(10.0, 20.0), (10.0, 20.0)]
        self.assertIsNone(self.app.finish_calibration())
        self.assertFalse(self.app._yomdental_image_calibrated_v0164)
        self.assertIsNone(self.app.mm_per_px)
        self.assertIsNone(self.app.calculate())
        self.assertFalse(self.app.calculated)


    def test_research_case_is_incomplete_until_its_radiograph_is_calibrated(self):
        previous_host = workflow.HOST
        workflow.HOST = {"ANALYSES": [], "MEASUREMENTS": []}
        try:
            case = type("ResearchCase", (), {})()
            case.mode = "research"
            case.study_protocol = {"include_male": True, "include_female": True, "measurements": {}}
            case.metadata = {"age": "30", "sex": "female"}
            case.selected_analyses = set()
            case.landmarks = []
            case.points = {}
            case.results = []
            case.mm_per_px = 0.25
            case._yomdental_image_calibrated_v0164 = False

            status, reasons = workflow.evaluate_research_eligibility(case)
            self.assertEqual(status, "incomplete")
            self.assertTrue(any("calibración individual" in reason.lower() for reason in reasons))

            case._yomdental_image_calibrated_v0164 = True
            status, reasons = workflow.evaluate_research_eligibility(case)
            self.assertEqual(status, "included")
            self.assertEqual(reasons, [])
        finally:
            workflow.HOST = previous_host

    def test_loading_another_radiograph_invalidates_previous_scale_and_points(self):
        self.app.load_image_file("radiograph-1.png")
        self.app.calibration_points = [(10.0, 20.0), (110.0, 20.0)]
        self.app.finish_calibration()
        self.assertTrue(self.app._yomdental_image_calibrated_v0164)

        self.app.points = {"S": (15.0, 30.0), "N": (55.0, 35.0)}
        self.app.load_image_file("radiograph-2.png")

        self.assertEqual(self.app.loaded, ["radiograph-1.png", "radiograph-2.png"])
        self.assertEqual(self.app.points, {})
        self.assertEqual(self.app.calibration_points, [])
        self.assertIsNone(self.app.mm_per_px)
        self.assertFalse(self.app._yomdental_image_calibrated_v0164)
        self.assertTrue(self.app.calibration_mode)
        self.assertEqual(self.app.start_calls, 2)
        self.assertIsNone(self.app.calculate())


if __name__ == "__main__":
    unittest.main()
