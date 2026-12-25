"""Run by test_signals.py on a private bus: a manager that accepts subscribers and, for each
line on stdin, says that the unit with that object path (:interface) changed."""

import os
import sys

from PySide6.QtCore import ClassInfo, QCoreApplication, QObject, QSocketNotifier, Slot
from PySide6.QtDBus import QDBusConnection, QDBusMessage

NAME = "org.freedesktop.systemd1"


@ClassInfo({"D-Bus Interface": f"{NAME}.Manager"})
class Manager(QObject):
    @Slot()
    def Subscribe(self) -> None:  # noqa: N802 - systemd's name
        print("subscribed", flush=True)


app = QCoreApplication([])
bus = QDBusConnection.connectToBus(sys.argv[1], "pretend")
manager = Manager()
bus.registerObject("/org/freedesktop/systemd1", manager,
                   QDBusConnection.RegisterOption.ExportAllSlots)
assert bus.registerService(NAME)


def tell() -> None:
    lines = os.read(0, 65536).decode().split()
    if not lines:
        app.quit()
    for line in lines:
        path, _, interface = line.partition(":")
        message = QDBusMessage.createSignal(path, "org.freedesktop.DBus.Properties",
                                            "PropertiesChanged")
        message.setArguments([f"{NAME}.{interface or 'Unit'}", {"ActiveState": "active"}, []])
        bus.send(message)


stdin = QSocketNotifier(0, QSocketNotifier.Type.Read)
stdin.activated.connect(tell)
print("ready", flush=True)
app.exec()
