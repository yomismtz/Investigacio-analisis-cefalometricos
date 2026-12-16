from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from yornis_window_layout_v0170 import fit_window_geometry


class WindowLayoutTests(unittest.TestCase):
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
        self.assertEqual((width, height), (1200, 640))
        self.assertEqual((x, y), (80, 40))


if __name__ == "__main__":
    unittest.main()
