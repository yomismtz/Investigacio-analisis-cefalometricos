from __future__ import annotations

"""Consistent, screen-aware placement for YOM DENTAL windows and dialogs."""

import re
import tkinter as tk

_GEOMETRY_RE = re.compile(r"^(\d+)x(\d+)(?:([+-]\d+)([+-]\d+))?$")
_INSTALLED = False


def fit_window_geometry(width: int, height: int, screen_width: int, screen_height: int,
                        parent_bounds: tuple[int, int, int, int] | None = None,
                        margin: int = 40) -> tuple[int, int, int, int]:
    """Fit a requested window to the screen and center it on its owner or screen."""
    sw = max(1, int(screen_width))
    sh = max(1, int(screen_height))
    available_w = max(1, sw - 2 * margin)
    available_h = max(1, sh - 2 * margin)
    w = min(max(1, int(width)), available_w)
    h = min(max(1, int(height)), available_h)
    if parent_bounds:
        px, py, pw, ph = (int(v) for v in parent_bounds)
        x = px + (pw - w) // 2
        y = py + (ph - h) // 2
    else:
        x = (sw - w) // 2
        y = (sh - h) // 2
    x = min(max(0, x), max(0, sw - w))
    y = min(max(0, y), max(0, sh - h))
    return w, h, x, y


def _owner_bounds(window):
    try:
        owner_name = window.transient()
        owner = window.nametowidget(owner_name) if owner_name else window.master
        if owner is None or owner is window:
            return None
        owner.update_idletasks()
        width, height = owner.winfo_width(), owner.winfo_height()
        if width <= 1 or height <= 1:
            return None
        return owner.winfo_rootx(), owner.winfo_rooty(), width, height
    except (tk.TclError, AttributeError, KeyError):
        return None


def _place_window(window, width: int, height: int, original_geometry) -> None:
    try:
        window.update_idletasks()
        screen_w = window.winfo_screenwidth()
        screen_h = window.winfo_screenheight()
        fitted = fit_window_geometry(width, height, screen_w, screen_h, _owner_bounds(window))
        w, h, x, y = fitted
        original_geometry(window, f"{w}x{h}+{x}+{y}")
    except (tk.TclError, AttributeError, TypeError, ValueError):
        pass


def focus_existing_window(owner, attribute: str):
    """Raise an existing singleton child window, or return None."""
    window = getattr(owner, attribute, None)
    if window is None:
        return None
    try:
        if not window.winfo_exists():
            setattr(owner, attribute, None)
            return None
        try:
            window.deiconify()
        except tk.TclError:
            pass
        window.lift()
        window.focus_force()
        return window
    except (tk.TclError, AttributeError):
        try:
            setattr(owner, attribute, None)
        except Exception:
            pass
        return None


def register_singleton_window(owner, attribute: str, window) -> None:
    """Register a child window and clear its owner reference when it closes."""
    setattr(owner, attribute, window)

    def clear_reference(event):
        if event.widget is window and getattr(owner, attribute, None) is window:
            try:
                setattr(owner, attribute, None)
            except Exception:
                pass

    window.bind("<Destroy>", clear_reference, add="+")


def install() -> None:
    """Center and fit explicitly sized Tk windows without changing their contents."""
    global _INSTALLED
    if _INSTALLED:
        return
    original_geometry = tk.Wm.geometry
    original_minsize = tk.Wm.minsize

    def minsize(self, width=None, height=None):
        if width is None and height is None:
            return original_minsize(self)
        try:
            screen_w, screen_h = self.winfo_screenwidth(), self.winfo_screenheight()
            safe_w, safe_h = max(1, screen_w - 80), max(1, screen_h - 80)
            current_w, current_h = original_minsize(self)
            width = min(int(width if width is not None else current_w), safe_w)
            height = min(int(height if height is not None else current_h), safe_h)
        except (tk.TclError, AttributeError, TypeError, ValueError):
            pass
        return original_minsize(self, width, height)

    def geometry(self, new_geometry=None):
        if new_geometry is None:
            return original_geometry(self)
        match = _GEOMETRY_RE.match(str(new_geometry))
        result = original_geometry(self, new_geometry)
        if match:
            width, height = int(match.group(1)), int(match.group(2))
            try:
                self.after_idle(lambda w=self, x=width, y=height:
                                _place_window(w, x, y, original_geometry))
            except (tk.TclError, AttributeError):
                pass
        return result

    tk.Wm.geometry = geometry
    tk.Wm.minsize = minsize
    _INSTALLED = True
