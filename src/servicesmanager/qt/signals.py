"""systemd's own word that a service changed, over D-Bus, instead of asking every few seconds.

Listening only: this subscribes to the manager's signals and calls nothing else. What changed
is still read with ``systemctl``, see services.py. Without a bus, or when systemd refuses, the
scope is never ``live`` and polling goes on as before.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping

from PySide6.QtCore import SLOT, QObject, Signal, Slot
from PySide6.QtDBus import (
    QDBusConnection,
    QDBusMessage,
    QDBusPendingCallWatcher,
    QDBusServiceWatcher,
)

from servicesmanager.core.systemd import UNIT_TYPE, Scope

log = logging.getLogger(__name__)

SYSTEMD = "org.freedesktop.systemd1"
SERVICE_PATH = f"_2e{UNIT_TYPE}"  # how the object path of "x.service" ends


class ManagerSignals(QObject):
    """The signals of one scope's manager."""

    changed = Signal()  # some service changed
    liveChanged = Signal(bool)  # whether systemd is telling us

    def __init__(self, bus: QDBusConnection, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._bus = bus
        self._call: QDBusPendingCallWatcher | None = None
        self._owner = QDBusServiceWatcher(
            SYSTEMD, bus, QDBusServiceWatcher.WatchModeFlag.WatchForOwnerChange, self)
        self._owner.serviceOwnerChanged.connect(self._owner_changed)

    def watch(self) -> None:
        if self._bus.isConnected() and self._bus.connect(
                SYSTEMD, "", "org.freedesktop.DBus.Properties", "PropertiesChanged",
                self, SLOT("_properties(QDBusMessage)")):
            self._subscribe()

    def _subscribe(self) -> None:
        """systemd only sends signals while somebody has asked for them."""
        self._call = QDBusPendingCallWatcher(self._bus.asyncCall(QDBusMessage.createMethodCall(
            SYSTEMD, "/org/freedesktop/systemd1", f"{SYSTEMD}.Manager", "Subscribe")), self)
        self._call.finished.connect(self._subscribed)

    @Slot(QDBusPendingCallWatcher)
    def _subscribed(self, call: QDBusPendingCallWatcher) -> None:
        if call.isError():
            log.info("no signals from systemd, polling instead: %s", call.error().message())
        self.liveChanged.emit(not call.isError())
        call.deleteLater()

    @Slot(str, str, str)
    def _owner_changed(self, _name: str, _old: str, new: str) -> None:
        self.liveChanged.emit(False)
        if new:  # another manager, which does not know us
            self._subscribe()

    @Slot(QDBusMessage)
    def _properties(self, message: QDBusMessage) -> None:
        # Filtered here: connect()'s argument match never matches from PySide6 (6.12). The other
        # interface that changes, .Service, is about details the lists do not show.
        if message.path().endswith(SERVICE_PATH) and message.arguments()[:1] == [f"{SYSTEMD}.Unit"]:
            self.changed.emit()


def real_buses() -> Mapping[Scope, QDBusConnection]:
    return {Scope.SYSTEM: QDBusConnection.systemBus(), Scope.USER: QDBusConnection.sessionBus()}
