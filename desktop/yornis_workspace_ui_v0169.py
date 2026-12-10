from __future__ import annotations

"""YOM DENTAL v0.16.9 individual workspace controls.

The classic image model stores landmarks in source-image pixels and maps them
through image_to_canvas/canvas_to_image. This patch preserves that model,
removes no coordinates, and adds visible zoom controls plus inline calibration
steps at the top of the anatomical-point list.
"""

import math
import sys
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk


def zoom_transform(zoom, offx, offy, anchor_x, anchor_y, factor):
    """Zoom around a canvas anchor while preserving the image point under it."""
    zoom = float(zoom)
    if not math.isfinite(zoom) or zoom <= 0:
        zoom = 1.0
    image_x = (float(anchor_x) - float(offx)) / zoom
    image_y = (float(anchor_y) - float(offy)) / zoom
    new_zoom = max(0.04, min(10.0, zoom * float(factor)))
    new_offx = float(anchor_x) - image_x * new_zoom
    new_offy = float(anchor_y) - image_y * new_zoom
    return new_zoom, new_offx, new_offy


def point_inside_image(image, point):
    """True only for finite source-image coordinates inside the radiograph."""
    if image is None:
        return False
    try:
        x, y = float(point[0]), float(point[1])
        width, height = float(image.width), float(image.height)
    except (TypeError, ValueError, IndexError, AttributeError, OverflowError):
        return False
    return (
        math.isfinite(x) and math.isfinite(y)
        and 0.0 <= x < width and 0.0 <= y < height
    )


def _valid_scale(app):
    try:
        scale = float(getattr(app, "mm_per_px", None))
        return math.isfinite(scale) and scale > 0 and bool(
            getattr(app, "_yomdental_image_calibrated_v0164", False)
        )
    except (TypeError, ValueError, OverflowError):
        return False


def _set_status(app, message):
    try:
        app.set_status(message)
    except Exception:
        try:
            app.status_var.set(message)
        except Exception:
            pass


def _window_icon_path():
    frozen_root = getattr(sys, "_MEIPASS", None)
    if frozen_root:
        candidate = Path(frozen_root) / "yom_dental.ico"
        if candidate.is_file():
            return candidate
    return Path(__file__).resolve().parent / "assets" / "yom_dental.ico"


def _apply_window_icon(app):
    icon = _window_icon_path()
    if icon.is_file():
        try:
            app.iconbitmap(default=str(icon))
        except Exception:
            pass


def apply_window_icon(app):
    """Apply the complete multi-resolution YOM DENTAL icon to a Tk root."""
    _apply_window_icon(app)


def _refresh_calibration_list(app):
    app.point_list.delete(0, "end")
    completed = _valid_scale(app)
    points = list(getattr(app, "calibration_points", []) or [])
    step = int(getattr(app, "_yom_calibration_step_v0169", 0) or 0)

    rows = (
        ("Calibración 1 · primer extremo", 0),
        ("Calibración 2 · segundo extremo", 1),
    )
    for label, index in rows:
        marked = completed or len(points) > index
        marker = "✓" if marked else "○"
        app.point_list.insert("end", f"{marker} {label}")

    for point in getattr(app, "landmarks", []):
        marker = "✓" if point in getattr(app, "points", {}) else "○"
        app.point_list.insert("end", f"{marker} {point}")

    if step in (1, 2):
        selected = step - 1
    else:
        count = len(getattr(app, "landmarks", []))
        selected = (2 + min(max(0, int(getattr(app, "current_index", 0))), count - 1)) if count else 0
    if app.point_list.size():
        selected = min(selected, app.point_list.size() - 1)
        app.point_list.selection_clear(0, "end")
        app.point_list.selection_set(selected)
        app.point_list.see(selected)

    app.update_point_guide()


def _update_point_guide(app, original):
    step = int(getattr(app, "_yom_calibration_step_v0169", 0) or 0)
    if step in (1, 2):
        if _valid_scale(app):
            message = "Esta radiografía ya está calibrada. Los dos extremos se conservaron para auditoría."
        elif not getattr(app, "calib_mode", False):
            message = (
                "Escriba la distancia real conocida en milímetros y pulse "
                "«Iniciar calibración». Después marque los dos extremos sobre la radiografía."
            )
        elif step == 1:
            message = (
                "CALIBRACIÓN 1 DE 2\nMarque el primer extremo de la referencia "
                "de longitud conocida directamente sobre la radiografía."
            )
        else:
            message = (
                "CALIBRACIÓN 2 DE 2\nMarque el segundo extremo de ESA MISMA "
                "referencia. Los dos puntos deben quedar dentro de la imagen."
            )
        try:
            app.point_guide.config(text=message)
        except Exception:
            pass
        try:
            app.progress_label.config(text=f"Calibración {step}/2 · escala en milímetros")
        except Exception:
            pass
        return
    original(app)


def _begin_calibration(app):
    if not getattr(app, "image", None):
        _set_status(app, "Primero abra una radiografía.")
        return False

    variable = getattr(app, "_yom_calibration_mm_var_v0169", None)
    try:
        raw = variable.get().strip()
        real_mm = float(raw.replace(",", "."))
    except (AttributeError, TypeError, ValueError, OverflowError):
        real_mm = 0.0

    if not math.isfinite(real_mm) or real_mm <= 0:
        _set_status(app, "Escriba una distancia real mayor que cero en milímetros.")
        try:
            app._yom_calibration_mm_entry_v0169.focus_set()
        except Exception:
            pass
        app._yom_calibration_step_v0169 = 1
        _refresh_calibration_list(app)
        return False

    if _valid_scale(app):
        try:
            if not messagebox.askyesno(
                "YOM DENTAL · Recalibrar",
                "Esta radiografía ya tiene una calibración válida. ¿Desea reemplazarla?",
                parent=app,
            ):
                app._yom_calibration_step_v0169 = 0
                _refresh_calibration_list(app)
                return False
        except Exception:
            pass

    app.calibration_real_mm = real_mm
    app.calibration_points = []
    app.mm_per_px = None
    app._yomdental_image_calibrated_v0164 = False
    app.calib_mode = True
    app.calibration_mode = True
    app._yom_calibration_step_v0169 = 1
    try:
        app.canvas.configure(state="normal")
    except Exception:
        pass
    try:
        app.calib_var.set("Calibración en curso")
    except Exception:
        pass
    _set_status(
        app,
        f"Calibración iniciada: marque Calibración 1 y después Calibración 2 "
        f"para una distancia real de {real_mm:g} mm.",
    )
    _refresh_calibration_list(app)
    try:
        app.redraw()
    except Exception:
        pass
    return True


def install_individual(classic_class):
    """Patch the classic workspace without replacing its measurement engine."""
    if getattr(classic_class, "_yomdental_workspace_ui_v0169", False):
        return

    original_init = getattr(classic_class, "__init__", None)
    original_left = getattr(classic_class, "build_left_panel", None)
    original_canvas = getattr(classic_class, "build_canvas", None)
    original_start = getattr(classic_class, "start_calibration", None)
    original_load = getattr(classic_class, "load_image_file", None)
    original_refresh = getattr(classic_class, "refresh_point_list", None)
    original_guide = getattr(classic_class, "update_point_guide", None)
    original_select = getattr(classic_class, "on_list_select", None)
    original_click = getattr(classic_class, "canvas_left_down", None)
    original_drag = getattr(classic_class, "canvas_left_drag", None)
    original_wheel = getattr(classic_class, "mouse_wheel", None)
    original_fit = getattr(classic_class, "fit_image", None)
    original_redraw = getattr(classic_class, "redraw", None)
    original_previous = getattr(classic_class, "previous_point", None)
    original_next = getattr(classic_class, "next_point", None)

    if callable(original_init):
        def init_with_icon(self, *args, **kwargs):
            original_init(self, *args, **kwargs)
            _apply_window_icon(self)
        classic_class.__init__ = init_with_icon

    if callable(original_load):
        def load_image_file(self, *args, **kwargs):
            # A new radiograph always starts with an empty distance field and
            # its own calibration workflow; never reuse a prior image's scale.
            variable = getattr(self, "_yom_calibration_mm_var_v0169", None)
            try:
                variable.set("")
            except Exception:
                pass
            self._yom_calibration_step_v0169 = 0
            return original_load(self, *args, **kwargs)
        classic_class.load_image_file = load_image_file

    if callable(original_start):
        def start_calibration(self, *args, **kwargs):
            if not getattr(self, "image", None):
                try:
                    messagebox.showinfo("YOM DENTAL", "Primero abra una radiografía.", parent=self)
                except Exception:
                    _set_status(self, "Primero abra una radiografía.")
                return None
            # The distance field and two visible rows replace the old modal prompt.
            return _begin_calibration(self)
        classic_class.start_calibration = start_calibration

    if callable(original_left):
        def build_left_panel(self, *args, **kwargs):
            result = original_left(self, *args, **kwargs)
            if getattr(self, "_yom_calibration_controls_built_v0169", False):
                return result
            self._yom_calibration_mm_var_v0169 = tk.StringVar(master=self, value="")
            panel = ttk.Frame(self.left, padding=(0, 3, 0, 5))
            panel.pack(fill="x", before=self.point_list.master)
            ttk.Label(panel, text="Distancia conocida (mm):").pack(side="left")
            entry = ttk.Entry(
                panel,
                textvariable=self._yom_calibration_mm_var_v0169,
                width=8,
            )
            entry.pack(side="left", padx=(5, 6))
            self._yom_calibration_mm_entry_v0169 = entry
            ttk.Button(
                panel,
                text="Iniciar calibración",
                command=self.start_calibration,
            ).pack(side="left", fill="x", expand=True)
            self._yom_calibration_step_v0169 = 0
            self._yom_calibration_controls_built_v0169 = True
            return result
        classic_class.build_left_panel = build_left_panel

    if callable(original_canvas):
        def build_canvas(self, *args, **kwargs):
            result = original_canvas(self, *args, **kwargs)
            if getattr(self, "_yom_zoom_controls_built_v0169", False):
                return result
            bar = ttk.Frame(self.center, padding=(5, 2))
            bar.pack(side="top", fill="x", before=self.canvas)
            ttk.Label(bar, text="Zoom:").pack(side="left", padx=(0, 5))
            self._yom_zoom_var_v0169 = tk.StringVar(master=self, value="Ajustar")
            ttk.Button(
                bar, text="−", width=3,
                command=lambda: self._yom_zoom_by_v0169(1 / 1.2),
            ).pack(side="left", padx=2)
            ttk.Button(
                bar, text="+", width=3,
                command=lambda: self._yom_zoom_by_v0169(1.2),
            ).pack(side="left", padx=2)
            ttk.Button(
                bar, text="100%", width=6,
                command=lambda: self._yom_zoom_to_v0169(1.0),
            ).pack(side="left", padx=2)
            ttk.Button(
                bar, text="Ajustar", width=8,
                command=self.fit_image,
            ).pack(side="left", padx=2)
            ttk.Label(bar, textvariable=self._yom_zoom_var_v0169).pack(side="left", padx=8)
            self._yom_zoom_controls_built_v0169 = True
            return result
        classic_class.build_canvas = build_canvas

    def zoom_by(self, factor):
        if not getattr(self, "image", None) or not hasattr(self, "canvas"):
            return
        try:
            self.update_idletasks()
            x = max(1, self.canvas.winfo_width()) / 2
            y = max(1, self.canvas.winfo_height()) / 2
            self.zoom, self.offx, self.offy = zoom_transform(
                self.zoom, self.offx, self.offy, x, y, factor
            )
            self.redraw()
            self._update_zoom_label_v0169()
        except Exception:
            pass

    def zoom_to(self, value):
        current = float(getattr(self, "zoom", 1.0) or 1.0)
        if current > 0:
            zoom_by(self, float(value) / current)

    def update_zoom_label(self):
        try:
            self._yom_zoom_var_v0169.set(f"{self.zoom * 100:.0f}%")
        except Exception:
            pass

    classic_class._yom_zoom_by_v0169 = zoom_by
    classic_class._yom_zoom_to_v0169 = zoom_to
    classic_class._update_zoom_label_v0169 = update_zoom_label

    if callable(original_fit):
        def fit_image(self, *args, **kwargs):
            result = original_fit(self, *args, **kwargs)
            update_zoom_label(self)
            return result
        classic_class.fit_image = fit_image

    if callable(original_wheel):
        def mouse_wheel(self, event, *args, **kwargs):
            result = original_wheel(self, event, *args, **kwargs)
            update_zoom_label(self)
            return result
        classic_class.mouse_wheel = mouse_wheel

    if callable(original_refresh):
        def refresh_point_list(self, *args, **kwargs):
            return _refresh_calibration_list(self)
        classic_class.refresh_point_list = refresh_point_list

    if callable(original_guide):
        def update_point_guide(self, *args, **kwargs):
            return _update_point_guide(self, original_guide)
        classic_class.update_point_guide = update_point_guide

    if callable(original_select):
        def on_list_select(self, event=None, *args, **kwargs):
            selected = self.point_list.curselection()
            if not selected:
                return None
            index = int(selected[0])
            if index == 0:
                self._yom_calibration_step_v0169 = 1
                if not getattr(self, "calib_mode", False):
                    self.start_calibration()
                else:
                    _set_status(self, "Marque el primer extremo de la referencia.")
                self.update_point_guide()
                return None
            if index == 1:
                if getattr(self, "calib_mode", False) and len(getattr(self, "calibration_points", [])) >= 1:
                    self._yom_calibration_step_v0169 = 2
                    _set_status(self, "Ahora marque el segundo extremo de la misma referencia.")
                elif not _valid_scale(self):
                    self._yom_calibration_step_v0169 = 1
                    _set_status(self, "Primero marque Calibración 1.")
                    self.point_list.selection_clear(0, "end")
                    self.point_list.selection_set(0)
                else:
                    self._yom_calibration_step_v0169 = 2
                self.update_point_guide()
                return None
            self._yom_calibration_step_v0169 = 0
            self.current_index = max(0, min(len(self.landmarks) - 1, index - 2))
            self.update_point_guide()
            try:
                self.update_magnifier(self.points.get(self.landmarks[self.current_index]))
            except Exception:
                pass
            return None
        classic_class.on_list_select = on_list_select

    if callable(original_click):
        def canvas_left_down(self, event, *args, **kwargs):
            if not getattr(self, "image", None):
                return None
            point = self.canvas_to_image(event.x, event.y)
            if getattr(self, "calib_mode", False):
                if not point_inside_image(self.image, point):
                    _set_status(self, "Los dos extremos de calibración deben marcarse dentro de la radiografía.")
                    return None
                result = original_click(self, event, *args, **kwargs)
                count = len(getattr(self, "calibration_points", []) or [])
                if count == 1 and getattr(self, "calib_mode", False):
                    self._yom_calibration_step_v0169 = 2
                    _set_status(self, "Calibración 1 registrada. Marque ahora Calibración 2.")
                    self.refresh_point_list()
                    self.redraw()
                elif _valid_scale(self):
                    self._yom_calibration_step_v0169 = 0
                    try:
                        self.calib_var.set(f"Calibrado: {self.mm_per_px:.5f} mm/píxel")
                    except Exception:
                        pass
                    _set_status(self, f"Calibración válida: {self.mm_per_px:.5f} mm/píxel. Ya puede colocar landmarks y calcular medidas lineales.")
                    self.refresh_point_list()
                    self.redraw()
                    try:
                        self.calculate()
                    except Exception:
                        pass
                else:
                    self._yom_calibration_step_v0169 = 1
                    _set_status(self, "La calibración no fue válida. Revise la distancia y vuelva a marcar ambos extremos.")
                    self.refresh_point_list()
                return result

            if not point_inside_image(self.image, point):
                try:
                    existing = self.nearest_point(event.x, event.y)
                except Exception:
                    existing = None
                if not existing:
                    _set_status(self, "Coloque los puntos anatómicos dentro del área de la radiografía.")
                    return None
            return original_click(self, event, *args, **kwargs)
        classic_class.canvas_left_down = canvas_left_down

    if callable(original_drag):
        def canvas_left_drag(self, event, *args, **kwargs):
            if getattr(self, "drag_point", None) and getattr(self, "image", None):
                x, y = self.canvas_to_image(event.x, event.y)
                x = min(max(0.0, float(x)), max(0.0, self.image.width - 1e-6))
                y = min(max(0.0, float(y)), max(0.0, self.image.height - 1e-6))
                self.points[self.drag_point] = (x, y)
                self.redraw()
                try:
                    self.update_magnifier((x, y))
                except Exception:
                    pass
                return None
            return original_drag(self, event, *args, **kwargs)
        classic_class.canvas_left_drag = canvas_left_drag

    if callable(original_redraw):
        def redraw(self, *args, **kwargs):
            result = original_redraw(self, *args, **kwargs)
            if getattr(self, "image", None) and hasattr(self, "canvas"):
                for index, point in enumerate(getattr(self, "calibration_points", []) or []):
                    if index >= 2 or not point_inside_image(self.image, point):
                        continue
                    x, y = self.image_to_canvas(point)
                    color = self.palette.get("gold", "#d6ad55")
                    radius = 7
                    self.canvas.create_oval(
                        x - radius, y - radius, x + radius, y + radius,
                        fill=color, outline="white", width=2,
                    )
                    self.canvas.create_text(
                        x + 10, y - 9, text=f"Cal. {index + 1}",
                        anchor="sw", fill="white",
                        font=("Segoe UI", 9, "bold"),
                    )
                if len(getattr(self, "calibration_points", []) or []) == 2:
                    first = self.image_to_canvas(self.calibration_points[0])
                    second = self.image_to_canvas(self.calibration_points[1])
                    self.canvas.create_line(
                        first[0], first[1], second[0], second[1],
                        fill=self.palette.get("gold", "#d6ad55"),
                        width=2, dash=(5, 3),
                    )
            return result
        classic_class.redraw = redraw

    if callable(original_previous):
        def previous_point(self, *args, **kwargs):
            self._yom_calibration_step_v0169 = 0
            return original_previous(self, *args, **kwargs)
        classic_class.previous_point = previous_point

    if callable(original_next):
        def next_point(self, *args, **kwargs):
            self._yom_calibration_step_v0169 = 0
            return original_next(self, *args, **kwargs)
        classic_class.next_point = next_point

    if callable(original_guide):
        # Keep the original point-guide method available for normal landmarks.
        classic_class._yom_original_update_point_guide_v0169 = original_guide

    classic_class._yomdental_workspace_ui_v0169 = True
