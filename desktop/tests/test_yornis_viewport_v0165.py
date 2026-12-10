from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import yornis_viewport_v0165 as viewport


class RadiographViewportTests(unittest.TestCase):
    def test_install_is_idempotent(self):
        viewport.install()
        viewport.install()
        self.assertTrue(viewport._INSTALLED)

    def test_global_scrollbars_are_not_attached_to_radiograph_canvas(self):
        source = Path(viewport.__file__).read_text(encoding="utf-8")
        self.assertNotIn("Canvas.create_image =", source)
        self.assertNotIn("xview_scroll", source)
        self.assertNotIn("yview_scroll", source)

    def test_magnifier_has_larger_minimum_and_geometry(self):
        source = Path(viewport.__file__).read_text(encoding="utf-8")
        self.assertIn("self.minsize(520, 440)", source)
        self.assertIn('self.geometry("640x520")', source)


if __name__ == "__main__":
    unittest.main()
