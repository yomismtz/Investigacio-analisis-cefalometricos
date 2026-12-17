from __future__ import annotations

"""Compatibility installer: the research workspace owns one encrypted backup action."""

_INSTALLED = False


def install(workspace_class):
    global _INSTALLED
    if _INSTALLED:
        return
    # The research export tab already contains one backup action. Do not append
    # a second button or create a competing backup workflow.
    _INSTALLED = True
