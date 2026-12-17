from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from yornis_window_layout_v0170 import fit_window_geometry


class WindowLayoutTests(unittest.TestCase):
    def test_tiny_screen_never_places_window_outside_display(self):
        width, height, x, y = fit_window_geometry(800, 600, 320, 200, margin=12)
        self.assertLessEqual(width, 320)
        self.assertLessEqual(height, 200)
        self.assertGreaterEqual(x, 0)
        self.assertGreaterEqual(y, 0)
        self.assertLessEqual(x + width, 320)
        self.assertLessEqual(y + height, 200)

    def test_centers_window_on_screen(self):
        self.assertEqual(
            fit_window_geometry(800, 600, 1600, 1000),
            (800, 600, 400, 200),
        )

    def test_centers_dialog_on_parent(self):
        self.assertEqual(
            fit_window_geometry(600, 400, 1600, 1000, (200, 100, 1000, 800)),
            (600, 400, 400, 300),
        )

    def test_clamps_oversized_window_to_screen(self):
        width, height, x, y = fit_window_geometry(1400, 1000, 1280, 720)
        self.assertEqual((width, height), (1200, 640))
        self.assertGreaterEqual(x, 0)
        self.assertGreaterEqual(y, 0)
        self.assertLessEqual(x + width, 1280)
        self.assertLessEqual(y + height, 720)

    def test_clamps_parent_centering_to_visible_screen(self):
        width, height, x, y = fit_window_geometry(
            900, 700, 1280, 720, (1100, 650, 500, 400)
        )
        self.assertEqual((width, height), (900, 640))
        self.assertEqual((x, y), (380, 80))

    def test_large_window_fits_small_laptop_display(self):
        self.assertEqual(
            fit_window_geometry(1380, 900, 800, 600),
            (720, 520, 40, 40),
        )

    def test_dialog_is_centered_relative_to_parent_bounds(self):
        self.assertEqual(
            fit_window_geometry(
                700, 500, 1920, 1080, parent_bounds=(100, 80, 900, 700)
            ),
            (700, 500, 200, 180),
        )

    def test_negative_parent_origin_never_places_window_offscreen(self):
        width, height, x, y = fit_window_geometry(
            600, 400, 1920, 1080, parent_bounds=(-1600, 100, 800, 600)
        )
        self.assertEqual((width, height), (600, 400))
        self.assertGreaterEqual(x, 0)
        self.assertGreaterEqual(y, 0)
        self.assertLessEqual(x + width, 1920)
        self.assertLessEqual(y + height, 1080)


if __name__ == "__main__":
    unittest.main()
