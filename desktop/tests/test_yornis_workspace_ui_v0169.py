from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import yornis_workspace_ui_v0169 as ui


class FakeListbox:
    def __init__(self):
        self.items = []
        self.selected = []
        self.seen = None

    def delete(self, start, end):
        self.items.clear()

    def insert(self, index, value):
        self.items.append(value)

    def size(self):
        return len(self.items)

    def selection_clear(self, start, end):
        self.selected.clear()

    def selection_set(self, index):
        self.selected = [index]

    def see(self, index):
        self.seen = index


class WorkspaceUiTests(unittest.TestCase):
    def test_zoom_keeps_the_image_coordinate_under_anchor(self):
        zoom, offx, offy = 0.65, 72.0, 31.0
        anchor_x, anchor_y = 230.0, 180.0
        source_x = (anchor_x - offx) / zoom
        source_y = (anchor_y - offy) / zoom
        next_zoom, next_x, next_y = ui.zoom_transform(
            zoom, offx, offy, anchor_x, anchor_y, 1.2
        )
        self.assertAlmostEqual((anchor_x - next_x) / next_zoom, source_x)
        self.assertAlmostEqual((anchor_y - next_y) / next_zoom, source_y)

    def test_zoom_is_bounded(self):
        self.assertEqual(ui.zoom_transform(1.0, 0, 0, 50, 50, 100)[0], 10.0)
        self.assertEqual(ui.zoom_transform(1.0, 0, 0, 50, 50, 0.001)[0], 0.04)

    def test_points_must_be_inside_image(self):
        image = SimpleNamespace(width=1000, height=800)
        self.assertTrue(ui.point_inside_image(image, (0, 0)))
        self.assertTrue(ui.point_inside_image(image, (999.9, 799.9)))
        self.assertFalse(ui.point_inside_image(image, (-1, 50)))
        self.assertFalse(ui.point_inside_image(image, (1000, 50)))
        self.assertFalse(ui.point_inside_image(image, (float("nan"), 50)))

    def test_calibration_rows_precede_anatomical_landmarks(self):
        point_list = FakeListbox()
        app = SimpleNamespace(
            point_list=point_list,
            calibration_points=[(10.0, 20.0)],
            mm_per_px=None,
            _yomdental_image_calibrated_v0164=False,
            _yom_calibration_step_v0169=2,
            landmarks=["S", "N", "A"],
            points={"S": (100, 100)},
            current_index=0,
            update_point_guide=lambda: None,
        )
        ui._refresh_calibration_list(app)
        self.assertIn("Calibración 1", point_list.items[0])
        self.assertIn("Calibración 2", point_list.items[1])
        self.assertTrue(point_list.items[0].startswith("✓"))
        self.assertTrue(point_list.items[1].startswith("○"))
        self.assertTrue(point_list.items[2].startswith("✓"))
        self.assertEqual(point_list.selected, [1])

    def test_calibration_requires_positive_real_millimetres(self):
        point_list = FakeListbox()
        statuses = []
        class Canvas:
            def configure(self, **kwargs):
                self.state = kwargs.get("state")
        class Var:
            def get(self):
                return "25,0"
        class Value:
            def set(self, value):
                self.value = value
        class Entry:
            def focus_set(self):
                pass
        app = SimpleNamespace(
            image=SimpleNamespace(width=1000, height=800),
            _yom_calibration_mm_var_v0169=Var(),
            _yom_calibration_mm_entry_v0169=Entry(),
            _yom_calibration_step_v0169=0,
            calibration_points=[],
            calibration_real_mm=None,
            mm_per_px=None,
            _yomdental_image_calibrated_v0164=False,
            calib_mode=False,
            calibration_mode=False,
            canvas=Canvas(),
            calib_var=Value(),
            point_list=point_list,
            landmarks=["S", "N"],
            points={},
            current_index=0,
            set_status=statuses.append,
            update_point_guide=lambda: None,
            redraw=lambda: None,
        )
        self.assertTrue(ui._begin_calibration(app))
        self.assertEqual(app.calibration_real_mm, 25.0)
        self.assertTrue(app.calib_mode)
        self.assertEqual(app._yom_calibration_step_v0169, 1)
        self.assertEqual(app.canvas.state, "normal")
        self.assertIn("Calibración 1", point_list.items[0])
        self.assertTrue(any("25 mm" in message for message in statuses))

    def test_window_icon_helper_is_public_for_launcher_and_classic_window(self):
        self.assertTrue(callable(ui.apply_window_icon))
        self.assertTrue(callable(ui.install_individual))


if __name__ == "__main__":
    unittest.main()
