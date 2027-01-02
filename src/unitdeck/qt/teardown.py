"""Before the QML engine goes."""

from __future__ import annotations

import time

from PySide6.QtQuick import QQuickWindow

SLICE_MS = 20


def finish_creating(window: QQuickWindow, limit: float = 1.0) -> int:
    """Let Qt finish the items it still creates in the background, and say how many are left.

    Kirigami makes a page's toolbar that way. Destroying the engine in the middle of it damages
    the heap (Qt 6.12, Kirigami 6.33): a window closed right after a page change, on a busy
    computer, ended in a crash."""
    creating = window.incubationController()
    until = time.monotonic() + limit
    while creating.incubatingObjectCount() and time.monotonic() < until:
        creating.incubateFor(SLICE_MS)
    return creating.incubatingObjectCount()
