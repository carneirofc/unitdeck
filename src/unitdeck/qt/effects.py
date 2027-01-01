"""Whether pictures may move: the user's choice, and a graphics card to draw it on."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from PySide6.QtCore import QObject, Signal, Slot
from PySide6.QtGui import QGuiApplication, QRhiDriverInfo
from PySide6.QtQuick import QQuickWindow

from unitdeck.qt.props import qt_property
from unitdeck.qt.settings import EFFECTS, SettingsController

SOFTWARE = ("llvmpipe", "softpipe", "swrast", "swiftshader", "lavapipe")
NODES = ("dri/renderD*", "nvidia[0-9]*")

log = logging.getLogger(__name__)


def likely(devices: Path = Path("/dev")) -> bool:
    """A guess before anything is drawn, so that the first frame is already right."""
    return (QGuiApplication.platformName() not in ("offscreen", "minimal")
            and os.environ.get("QT_QUICK_BACKEND") != "software"
            and os.environ.get("LIBGL_ALWAYS_SOFTWARE", "0") in ("", "0", "false")
            and any(next(devices.glob(node), None) for node in NODES))


def drawn_by_the_processor(name: str, kind: QRhiDriverInfo.DeviceType) -> bool:
    return (kind == QRhiDriverInfo.DeviceType.CpuDevice
            or any(each in name.lower() for each in SOFTWARE))


class Effects(QObject):
    """``level`` is an index into off, subtle, full. Without a graphics card it is always off."""

    levelChanged = Signal()

    def __init__(self, settings: SettingsController, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._window: QQuickWindow | None = None
        self._graphics = likely()
        settings.changed.connect(self.levelChanged)

    def watch(self, window: QQuickWindow) -> None:
        self._window = window
        window.sceneGraphInitialized.connect(self._look)
        if window.isSceneGraphInitialized():
            self._look()

    def closing(self) -> None:
        self._window = None

    @Slot()
    def _look(self) -> None:
        """What really draws the window, which Qt knows once it has started to."""
        if self._window is None:
            return
        rhi = self._window.rhi()
        if rhi is None:
            self.set_graphics(False)
            return
        driver = rhi.driverInfo()
        name = bytes(driver.deviceName.data()).decode(errors="replace")
        self.set_graphics(not drawn_by_the_processor(name, driver.deviceType))
        log.info("drawn by %s; picture effects: %s", name or "an unnamed device",
                 tuple(reversed(EFFECTS))[self.level])

    def set_graphics(self, there: bool) -> None:
        if there != self._graphics:
            self._graphics = there
            self.levelChanged.emit()

    def _level(self) -> int:
        levels = tuple(reversed(EFFECTS))
        return levels.index(self._settings.current.effects) if self._graphics else 0

    graphics = qt_property(lambda self: self._graphics, bool, notify=levelChanged)
    level = qt_property(_level, int, notify=levelChanged)
