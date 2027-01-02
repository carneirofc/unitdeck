"""The one object QML receives (``required property QtObject app`` in Main.qml).

It owns the page controllers and routes their feedback: page controllers call
``host.notify()``; QML shows a toast. Controllers never reach into QML.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import partial
from typing import Any

from PySide6.QtCore import QObject, Signal, Slot
from PySide6.QtDBus import QDBusConnection
from PySide6.QtGui import QWindow
from PySide6.QtQuick import QQuickWindow

from unitdeck import APP_ID, APP_NAME, DISPLAY_NAME, __version__
from unitdeck.core import decks, paths
from unitdeck.core.store import Store
from unitdeck.core.systemd import Scope, Systemd
from unitdeck.qt import desktop, signals, style
from unitdeck.qt.art import ArtController
from unitdeck.qt.colours import Colours
from unitdeck.qt.details import DetailsController
from unitdeck.qt.effects import Effects
from unitdeck.qt.i18n import tr
from unitdeck.qt.props import qt_property
from unitdeck.qt.services import ServicesController
from unitdeck.qt.settings import SettingsController, state_store
from unitdeck.qt.worker import Worker


class AppController(QObject):
    message = Signal(str)  # a passing confirmation: a short toast
    problem = Signal(str)  # an error: a long toast

    def __init__(self, worker: Worker, systemd: Systemd | None = None,
                 buses: Mapping[Scope, QDBusConnection] | None = None,
                 parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._worker = worker
        self._state = state_store()
        self._notifier: desktop.Notifier | None = None
        real = buses is None and systemd is None
        if buses is None:  # a pretend systemd never listens to the real one
            buses = signals.real_buses() if real else {}
        systemd = systemd or Systemd()
        self.settings_ctl = SettingsController(self)
        found = decks.find()
        self.colours = Colours(self.settings_ctl, found, self)
        self.effects_ctl = Effects(self.settings_ctl, self)
        self.art_ctl = ArtController(worker, self.settings_ctl, found, self)
        # sqlite objects belong to the thread that made them: the store lives on the serial lane.
        self.store = worker.serial(lambda: Store(paths.data_dir() / f"{APP_NAME}.sqlite"))
        self.services_ctl = ServicesController(worker, systemd, self.store, self.settings_ctl,
                                               self, self)
        if real:
            self.colours.listen(QDBusConnection.sessionBus())
        self._signals = {scope: signals.ManagerSignals(bus, self) for scope, bus in buses.items()}
        for scope, manager in self._signals.items():
            manager.changed.connect(partial(self.services_ctl.signalled, scope))
            manager.liveChanged.connect(partial(self.services_ctl.set_live, scope))
        self.details_ctl = DetailsController(worker, systemd, self.services_ctl,
                                             self.settings_ctl, self, self)
        self.services_ctl.restore_filters({
            name: str(self._state.value(f"library/{name}", "all", type=str))
            for name in ("scope", "state", "origin")})

    def prefetch(self) -> None:
        """Before the window loads: systemd can answer in the meantime."""
        self.services_ctl.prefetch()

    def start(self, window: QWindow | None) -> None:
        if window is not None:
            self._notifier = desktop.Notifier(window)
        if isinstance(window, QQuickWindow):
            self.effects_ctl.watch(window)
        self.services_ctl.start()
        for manager in self._signals.values():
            manager.watch()

    def closing(self) -> None:
        """Before the engine goes: stop what would call back into a dying UI."""
        self.effects_ctl.closing()
        self.details_ctl.closing()
        self.services_ctl.closing()
        for name, value in self.services_ctl.filters().items():
            self._state.setValue(f"library/{name}", value)
        self._state.sync()
        try:  # shutdown is the one place a short blocking wait on the GUI thread is fine
            self._worker.serial(self.store.result(1).close).result(2)
        except Exception:  # noqa: BLE001 - never block quitting on the database
            pass

    # --- Host ---------------------------------------------------------------------------

    def notify(self, text: str) -> None:
        self.message.emit(text)

    def notify_error(self, text: str) -> None:
        self.problem.emit(text)

    def notify_desktop(self, event: str, title: str, text: str, *, failed: bool = False) -> None:
        if self._notifier is not None:
            self._notifier.notify(event, title, text, failed=failed)

    # --- for QML ------------------------------------------------------------------------

    @Slot(int, int)
    def saveWindow(self, width: int, height: int) -> None:
        # Size only: on Wayland the compositor owns placement, and should everywhere.
        self._state.setValue("window/width", width)
        self._state.setValue("window/height", height)

    @Slot(str, str)
    def saveState(self, name: str, value: str) -> None:
        """UI state that is not a preference: the last page, grid or list."""
        self._state.setValue(f"ui/{name}", value)

    @Slot(str, str, result=str)
    def loadState(self, name: str, fallback: str) -> str:
        return str(self._state.value(f"ui/{name}", fallback, type=str))

    def _about(self) -> dict[str, Any]:
        """KAboutData's shape, for kirigami-addons' FormCard.AboutPage."""
        return {
            "displayName": DISPLAY_NAME,
            "componentName": APP_NAME,
            "productName": APP_NAME,
            "programLogo": desktop.app_icon_source(),
            "shortDescription": tr("See, identify and control your systemd services"),
            "homepage": "https://github.com/carneirofc/unitdeck",
            "bugAddress": "https://github.com/carneirofc/unitdeck/issues",
            "version": __version__,
            "otherText": "",
            "authors": [{"name": "carneirofc", "task": tr("Author"), "emailAddress": "",
                         "webAddress": "https://github.com/carneirofc", "ocsUsername": ""}],
            "credits": [],
            "releases": [],
            "translators": [],
            "licenses": [{"name": "MIT", "text": "", "spdx": "MIT"}],
            "copyrightStatement": "© 2026 carneirofc",
            "desktopFileName": APP_ID,
        }

    def _width(self) -> int:
        return int(self._state.value("window/width", 0, type=int))

    def _height(self) -> int:
        return int(self._state.value("window/height", 0, type=int))

    services = qt_property(lambda self: self.services_ctl, QObject)
    details = qt_property(lambda self: self.details_ctl, QObject)
    settings = qt_property(lambda self: self.settings_ctl, QObject)
    art = qt_property(lambda self: self.art_ctl, QObject)
    look = qt_property(lambda self: self.colours, QObject)
    effects = qt_property(lambda self: self.effects_ctl, QObject)
    aboutData = qt_property(_about, dict)
    displayFont = qt_property(lambda self: style.display_font(), str)
    iconSource = qt_property(lambda self: desktop.app_icon_source(), str)
    windowWidth = qt_property(_width, int)
    windowHeight = qt_property(_height, int)
