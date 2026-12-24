from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

DESKTOP = Path(__file__).resolve().parents[1]
if str(DESKTOP) not in sys.path:
    sys.path.insert(0, str(DESKTOP))

import yornis_theme
from yomceph_theme import RESEARCH_STATUS, TRACING


class ColorVisionAccessibilityTests(unittest.TestCase):
    def setUp(self):
        self.settings = {"color_vision_mode": True}
        self.settings_patch = patch.object(yornis_theme, "load_settings", side_effect=lambda: dict(self.settings))
        self.settings_patch.start()
        yornis_theme.apply_theme("Agaporni", persist=False)

    def tearDown(self):
        self.settings_patch.stop()
        # Restore the default semantic state for tests sharing this process.
        with patch.object(yornis_theme, "load_settings", return_value={"color_vision_mode": False}):
            yornis_theme.apply_theme("Agaporni", persist=False)

    def test_accessible_mode_overlays_semantic_colors_only(self):
        before = {name: tuple(colors) for name, colors in yornis_theme.BIRD_COLOR_SWATCHES.items()}
        self.assertTrue(yornis_theme.color_vision_enabled())
        active = yornis_theme.active_theme_tokens()
        self.assertEqual(active["primary"], "#0072B2")
        self.assertEqual(active["secondary"], "#009E73")
        self.assertEqual(active["accent"], "#E69F00")
        self.assertEqual(before, yornis_theme.BIRD_COLOR_SWATCHES)
        self.assertNotEqual(active["primary"], yornis_theme.THEMES["Agaporni"]["primary"])

    def test_every_status_keeps_text_and_distinct_non_color_labels(self):
        expected = {"complete", "in_progress", "pending", "incomplete", "excluded"}
        self.assertEqual(set(RESEARCH_STATUS), expected)
        self.assertEqual(len({RESEARCH_STATUS[k]["dot"] for k in expected}), len(expected))
        for status in RESEARCH_STATUS.values():
            self.assertTrue(status["label_es"])
            self.assertGreaterEqual(
                yornis_theme.contrast_ratio(status["foreground"], status["background"]),
                4.5,
            )

    def test_radiograph_tracing_uses_high_visibility_colors(self):
        self.assertEqual(TRACING["landmark"], "#F0E442")
        self.assertEqual(TRACING["landmark_active"], "#56B4E9")
        self.assertEqual(TRACING["line_primary"], "#CC79A7")
        self.assertEqual(TRACING["line_secondary"], "#009E73")
        self.assertEqual(TRACING["label"], "#FFFFFF")

    def test_mode_can_be_disabled_without_changing_bird_palette(self):
        self.settings["color_vision_mode"] = False
        yornis_theme.apply_theme("Agaporni", persist=False)
        self.assertFalse(yornis_theme.color_vision_enabled())
        self.assertEqual(yornis_theme.active_theme_tokens()["primary"], yornis_theme.THEMES["Agaporni"]["primary"])
        self.assertEqual(len(yornis_theme.BIRD_COLOR_SWATCHES["Agaporni"]), 10)


if __name__ == "__main__":
    unittest.main()
