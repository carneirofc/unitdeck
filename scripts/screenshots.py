"""Take the documentation's screenshots from invented services, never from this machine.

    scripts/dev.sh python scripts/screenshots.py
    scripts/dev.sh python scripts/screenshots.py --only grimdark
    scripts/dev.sh python scripts/screenshots.py --scheme FILE.colors --light-scheme FILE.colors

The window runs in a scrubbed environment: a temporary home, no D-Bus, and a PATH that holds
nothing but a stand-in journalctl. A picture is refused when a text on screen names this
machine's user, host or home folder.
"""

from __future__ import annotations

import argparse
import configparser
import getpass
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from tests.fakes import HOME, FakeSystemd, FakeUnit  # noqa: E402
from unitdeck.core.systemd import Completed  # noqa: E402

SCHEMES = Path("/usr/share/color-schemes")
DISPLAY_VARIABLES = ("WAYLAND_DISPLAY", "DISPLAY", "XAUTHORITY", "XDG_RUNTIME_DIR")
MORNING = int(time.time()) // 86400 * 86400 + 8 * 3600
PINNED = ("system/nginx.service", "user/notes-sync.service", "system/postgresql.service")
OPENED = "user/notes-sync.service"
MOMENT = 4.0
LOG = (
    (6, "Reading configuration"),
    (6, "Watching 3 folders for changes"),
    (6, "Connected to notes.example.org"),
    (6, "Indexed 1284 notes in 0.8 s"),
    (6, "Uploaded Recipes/Pancakes.md"),
    (4, "notes.example.org is slow to answer, trying again in 5 s"),
    (6, "Connected to notes.example.org"),
    (6, "Downloaded Travel/Packing list.md"),
    (3, "Could not read Drafts/Untitled.md: permission denied"),
    (6, "Everything is up to date"),
)


@dataclass
class DemoUnit(FakeUnit):
    pid: int = 0
    memory: int = 0
    since: int = MORNING

    def show(self) -> str:
        program = self.name.removesuffix(".service")
        properties = dict(line.split("=", 1) for line in super().show().split("\n"))
        properties |= {
            "MainPID": str(self.pid),
            "MemoryCurrent": str(self.memory) if self.memory else "[not set]",
            "CPUUsageNSec": str(self.memory * 90),
            "ActiveEnterTimestamp": f"@{self.since}",
            "InactiveEnterTimestamp": f"@{self.since}",
            "ExecStart": f"{{ path=/usr/bin/{program} ; argv[]=/usr/bin/{program} --serve ; }}",
        }
        return "\n".join(f"{name}={value}" for name, value in properties.items())


def packaged(scope: str, name: str, description: str, index: int, *, running: bool = True
             ) -> DemoUnit:
    unit = DemoUnit(f"{name}.service", description, file_state="disabled",
                    path=f"/usr/lib/systemd/{scope}/{name}.service")
    if running:
        unit.active, unit.sub, unit.file_state = "active", "running", "enabled"
        unit.pid, unit.memory = 600 + index * 37, (index % 7 + 2) * 5_400_000
    unit.since += index * 60
    return unit


def written_here(scope: str, name: str, description: str, *, sub: str) -> DemoUnit:
    folder = "/etc/systemd/system" if scope == "system" else f"{HOME}/.config/systemd/user"
    active = {"running": "active", "failed": "failed", "dead": "inactive"}[sub]
    running = sub == "running"
    return DemoUnit(f"{name}.service", description, active, sub,
                    "disabled" if sub == "dead" else "enabled", f"{folder}/{name}.service",
                    pid=2140 if running else 0, memory=48_300_000 if running else 0)


def runtime(name: str, description: str, *, transient: bool) -> DemoUnit:
    folder = "transient" if transient else "generator.late"
    return DemoUnit(f"{name}.service", description, "active", "running",
                    "transient" if transient else "generated",
                    f"/run/user/1000/systemd/{folder}/{name}.service", pid=3300, memory=21_000_000)


def invented_units() -> dict[str, list[FakeUnit]]:
    system = [
        ("avahi-daemon", "Avahi mDNS/DNS-SD Stack", True),
        ("bluetooth", "Bluetooth service", True),
        ("cups", "CUPS Scheduler", True),
        ("docker", "Docker Application Container Engine", False),
        ("NetworkManager", "Network Manager", True),
        ("nginx", "A high performance web server and a reverse proxy server", True),
        ("polkit", "Authorization Manager", True),
        ("postgresql", "PostgreSQL database server", True),
        ("redis", "Advanced key-value store", False),
        ("sshd", "OpenSSH Daemon", False),
        ("systemd-journald", "Journal Service", True),
        ("systemd-timesyncd", "Network Time Synchronization", True),
        ("udisks2", "Disk Manager", True),
        ("upower", "Daemon for power management", True),
    ]
    user = [
        ("pipewire", "PipeWire Multimedia Service", True),
        ("wireplumber", "Multimedia Service Session Manager", True),
        ("syncthing", "Syncthing - Open Source Continuous File Synchronization", True),
        ("mpd", "Music Player Daemon", False),
    ]
    return {
        "system": [
            written_here("system", "photo-backup", "Copy the photo album to the NAS",
                         sub="failed"),
            written_here("system", "garden-sensors", "Collect readings from the garden sensors",
                         sub="running"),
            *(packaged("system", name, text, i, running=on)
              for i, (name, text, on) in enumerate(system)),
        ],
        "user": [
            written_here("user", "notes-sync", "Keep notes in step across computers",
                         sub="running"),
            written_here("user", "recipes-web", "Recipe collection web app", sub="dead"),
            *(packaged("user", name, text, i, running=on)
              for i, (name, text, on) in enumerate(user, start=20)),
            runtime("app-calendar-reminders@autostart", "Calendar reminders", transient=False),
            runtime("app-weather-tray@autostart", "Weather in the tray", transient=False),
            runtime("app-sketchbook@7f31", "Sketchbook", transient=True),
        ],
    }


class DemoSystemd(FakeSystemd):
    async def __call__(self, argv: Sequence[str], timeout: float) -> Completed:
        if "cat" not in argv:
            return await super().__call__(argv, timeout)
        scope, name = "user" if "--user" in argv else "system", argv[-1]
        unit = self.find(scope, name)
        if unit is None:
            return await super().__call__(argv, timeout)
        program = name.removesuffix(".service")
        return Completed(0, "\n".join((
            f"# {unit.path}", "[Unit]", f"Description={unit.description}",
            "After=network-online.target", "Wants=network-online.target", "", "[Service]",
            "Type=simple", f"ExecStart=/usr/bin/{program} --serve", "Restart=on-failure",
            "RestartSec=5", "PrivateTmp=yes", "NoNewPrivileges=yes", "", "[Install]",
            "WantedBy=default.target", "")), "")


def write_journal_stand_in(folder: Path) -> None:
    folder.mkdir()
    records = [json.dumps({"MESSAGE": message, "PRIORITY": str(priority), "_PID": "2140",
                           "SYSLOG_IDENTIFIER": "notes-sync",
                           "__REALTIME_TIMESTAMP": str((MORNING + i * 47) * 1_000_000)})
               for i, (priority, message) in enumerate(LOG)]
    program = folder / "journalctl"
    program.write_text("\n".join((f"#!{sys.executable} -I", "import time",
                                  f"print({chr(10).join(records)!r}, flush=True)",
                                  "time.sleep(600)", "")))
    program.chmod(0o755)


def write_colours(scheme: Path, target: Path, icons: str) -> None:
    source = configparser.RawConfigParser(strict=False)
    source.optionxform = str  # type: ignore[assignment,method-assign]  # keys are case-sensitive
    source.read(scheme)
    for section in source.sections():
        if not section.startswith(("Colors:", "ColorEffects:", "WM")):
            source.remove_section(section)
    source["Icons"] = {"Theme": icons}
    target.parent.mkdir(parents=True)
    with target.open("w") as handle:
        source.write(handle, space_around_delimiters=False)


def scrubbed_environment(home: Path, scheme: Path, icons: str) -> dict[str, str]:
    write_colours(scheme, home / "config/kdeglobals", icons)
    write_journal_stand_in(home / "bin")
    nowhere = f"unix:path={home}/no-bus"
    return {
        **{name: os.environ[name] for name in DISPLAY_VARIABLES if name in os.environ},
        "HOME": str(home), "PATH": str(home / "bin"), "TZ": "UTC",
        "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "LANGUAGE": "en",
        "XDG_CURRENT_DESKTOP": "KDE", "QT_QPA_PLATFORMTHEME": "kde",
        "DBUS_SESSION_BUS_ADDRESS": nowhere, "DBUS_SYSTEM_BUS_ADDRESS": nowhere,
        **{f"XDG_{kind}_HOME": str(home / kind.lower())
           for kind in ("CONFIG", "STATE", "CACHE", "DATA")},
    }


def private_words() -> list[str]:
    host = socket.gethostname()
    return sorted({word.lower() for word in (getpass.getuser(), host, host.split(".")[0],
                                             Path.home().name) if len(word) > 2})


class Camera:
    def __init__(self, window: Any, folder: Path, words: Sequence[str]) -> None:
        self._window, self._folder, self._words = window, folder, words

    def wait(self, milliseconds: int) -> None:
        from PySide6.QtCore import QEventLoop, QTimer
        loop = QEventLoop()
        QTimer.singleShot(milliseconds, loop.quit)
        loop.exec()

    def run(self, script: str) -> None:
        from PySide6.QtQml import QQmlEngine, QQmlExpression
        context = QQmlEngine.contextForObject(self._window)
        expression = QQmlExpression(context, self._window, script)
        expression.evaluate()
        if expression.hasError():
            raise RuntimeError(expression.error().toString())
        self.wait(900)

    def point(self, x: float, y: float) -> None:
        from PySide6.QtCore import QEvent, QPointF, Qt
        from PySide6.QtGui import QGuiApplication, QMouseEvent
        for step in range(1, 13):
            at = QPointF(x * step / 12, y * step / 12)
            QGuiApplication.sendEvent(self._window, QMouseEvent(
                QEvent.Type.MouseMove, at, at, Qt.MouseButton.NoButton, Qt.MouseButton.NoButton,
                Qt.KeyboardModifier.NoModifier))
            self.wait(16)
        self.wait(900)

    def resize(self, width: int, height: int) -> None:
        self._window.resize(width, height)
        self.wait(700)

    def press(self, text: str) -> None:
        next(item for item in self._items() if item.property("text") == text
             and hasattr(item, "click")).click()
        self.wait(900)

    def shoot(self, name: str) -> None:
        self.refuse_private_words()
        self.hold()
        target = self._folder / f"{name}.webp"
        if not self.settled_picture().save(str(target), "webp", 92):
            raise RuntimeError(f"cannot write {target}")
        print(target)

    def settled_picture(self) -> Any:
        picture = self._window.grabWindow()
        for _ in range(40):
            self.wait(250)
            before, picture = picture, self._window.grabWindow()
            if picture == before and self._window.isActive():
                return picture
        raise RuntimeError("the window kept changing or never had the focus")

    def hold(self) -> None:
        """Stop the cover's clock at one moment, so that two pictures can be the same."""
        for item in self._items():
            if item.metaObject().className().startswith("CoverLight"):
                item.setProperty("running", False)
                item.setProperty("time", MOMENT)

    def refuse_private_words(self) -> None:
        for item in self._items():
            shown = str(item.property("text") or "").lower()
            if found := [word for word in self._words if word in shown]:
                raise RuntimeError(f"a text on screen names this machine ({len(found)} matches)")

    def _items(self) -> list[Any]:
        waiting, found = [self._window.contentItem()], []
        while waiting:
            item = waiting.pop()
            found.append(item)
            waiting.extend(item.childItems())
        return found


def take_dark(camera: Camera) -> None:
    camera.resize(1280, 860)
    camera.point(420, 530)
    camera.shoot("dashboard")
    camera.run('showPage("library")')
    camera.shoot("library")
    camera.run("compact = true")
    camera.point(420, 480)
    camera.shoot("compact")
    camera.point(760, 800)
    camera.resize(1500, 860)
    camera.run(f'openUnit("{OPENED}")')
    camera.shoot("service")
    camera.press("Log")
    camera.shoot("log")
    camera.press("Unit File")
    camera.shoot("unit-file")
    camera.run('request("system/nginx.service", "stop")')
    camera.shoot("confirm")
    camera.run("confirm.close()")
    camera.resize(1280, 860)
    camera.run('showPage("settings")')
    camera.shoot("settings")
    camera.run("compact = false")
    camera.resize(440, 860)
    camera.run('showPage("dashboard")')
    camera.shoot("narrow")


def take_light(camera: Camera) -> None:
    camera.resize(1280, 860)
    camera.run('app.settings.setDeck("watercolour")')
    camera.point(420, 530)
    camera.shoot("light")
    camera.run('app.settings.setColours("plasma")')
    camera.run("compact = true")
    camera.shoot("plasma")


def take_deck(camera: Camera, deck: str) -> None:
    camera.resize(1280, 860)
    camera.run(f'app.settings.setDeck("{deck}")')
    camera.point(420, 530)
    camera.shoot(deck)


LOOKS: dict[str, Callable[[Camera], None]] = {
    "dark": take_dark,
    "light": take_light,
    "baroque": lambda camera: take_deck(camera, "baroque"),
    "grimdark": lambda camera: take_deck(camera, "grimdark"),
}


def shoot(folder: Path, look: str, words: Sequence[str]) -> None:
    from PySide6.QtCore import QUrl
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtWidgets import QApplication

    from unitdeck.app import QML_MAIN
    from unitdeck.core.systemd import Systemd
    from unitdeck.qt import i18n, style
    from unitdeck.qt.controller import AppController
    from unitdeck.qt.worker import Worker

    QApplication(["unitdeck"])
    style.choose()
    worker = Worker()
    worker.start()
    controller = AppController(worker, Systemd(DemoSystemd(units=invented_units())))
    engine = QQmlApplicationEngine()
    style.dress(engine)
    i18n.install(engine)
    engine.setInitialProperties({"app": controller})
    engine.load(QUrl.fromLocalFile(str(QML_MAIN)))
    window = engine.rootObjects()[0]
    controller.start(window)
    camera = Camera(window, folder, words)
    camera.wait(1500)
    for key in PINNED:
        controller.services_ctl.togglePin(key)
    camera.wait(500)
    LOOKS[look](camera)
    controller.closing()
    sys.stdout.flush()
    os._exit(0)


def take(output: Path, look: str, scheme: Path, icons: str) -> None:
    with tempfile.TemporaryDirectory() as home:
        subprocess.run(
            [sys.executable, __file__, "--inside", look, "--output", str(output)],
            env=scrubbed_environment(Path(home), scheme, icons), check=True, text=True,
            input=json.dumps(private_words()), timeout=90)


def main() -> int:
    parser = argparse.ArgumentParser(description="Take the documentation's screenshots.")
    parser.add_argument("--scheme", type=Path, default=SCHEMES / "BreezeDark.colors")
    parser.add_argument("--light-scheme", type=Path, default=SCHEMES / "BreezeLight.colors")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/screenshots")
    parser.add_argument("--only", choices=LOOKS, help="take the pictures of one look")
    parser.add_argument("--inside", choices=LOOKS, help=argparse.SUPPRESS)
    options = parser.parse_args()
    if options.inside:
        shoot(options.output, options.inside, json.loads(sys.stdin.read()))
    options.output.mkdir(parents=True, exist_ok=True)
    for look in [options.only] if options.only else LOOKS:
        desktop = ((options.light_scheme, "breeze") if look == "light"
                   else (options.scheme, "breeze-dark"))
        take(options.output.resolve(), look, *desktop)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
