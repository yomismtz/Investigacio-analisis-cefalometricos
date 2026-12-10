from __future__ import annotations

"""Magnifier sizing only.

The classic radiograph canvas has a source-image-aware zoom/pan model.
Tk canvas scrollbars changed the viewport origin without updating that model,
which could offset landmark clicks from the radiograph. v0.16.9 removes that
global scrollbar monkeypatch; visible zoom controls are part of the workspace.
"""

import tkinter as tk

_INSTALLED = False
_ORIGINAL_TOPLEVEL_TITLE = tk.Toplevel.title


def _toplevel_title(self, *args):
    result = _ORIGINAL_TOPLEVEL_TITLE(self, *args)
    if args:
        title = str(args[0]).casefold()
        if any(word in title for word in ("lupa", "magnifier", "zoom", "ampliación", "ampliacion")):
            try:
                self.minsize(520, 440)
                self.geometry("640x520")
            except tk.TclError:
                pass
    return result


def install():
    global _INSTALLED
    if _INSTALLED:
        return
    tk.Toplevel.title = _toplevel_title
    _INSTALLED = True
