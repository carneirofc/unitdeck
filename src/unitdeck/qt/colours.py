"""UnitDeck's own colours, or Plasma's: the user's choice, applied to the whole application.

The own colours are two ordinary KDE colour schemes, data/colours/UnitDeckInk.colors for a dark
desktop and UnitDeckPaper.colors for a light one. KColorScheme reads the file that an application
property names, which is how KColorSchemeManager works (it has no Python binding). Kirigami,
FormCard, menus, dialogs, the widget style and the window's title bar all follow from there.

With Plasma's colours nothing is set at all. With the own ones Plasma's platform theme no longer
says when the desktop turns dark or light, so its colours are read, and its signal heard, here.
"""

from __future__ import annotations

import os
from collections.abc import Iterator, Mapping
from pathlib import Path

from PySide6.QtCore import SLOT, QObject, Qt, Slot
from PySide6.QtDBus import QDBusConnection
from PySide6.QtGui import QColor, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication

from unitdeck.qt.settings import SettingsController

SCHEMES = Path(__file__).resolve().parent.parent / "data" / "colours"
INK, PAPER = SCHEMES / "UnitDeckInk.colors", SCHEMES / "UnitDeckPaper.colors"
PROPERTY = "KDE_COLOR_SCHEME_PATH"
ROLES = {
    QPalette.ColorRole.Window: ("Window", "BackgroundNormal"),
    QPalette.ColorRole.WindowText: ("Window", "ForegroundNormal"),
    QPalette.ColorRole.Base: ("View", "BackgroundNormal"),
    QPalette.ColorRole.AlternateBase: ("View", "BackgroundAlternate"),
    QPalette.ColorRole.Text: ("View", "ForegroundNormal"),
    QPalette.ColorRole.PlaceholderText: ("View", "ForegroundInactive"),
    QPalette.ColorRole.Button: ("Button", "BackgroundNormal"),
    QPalette.ColorRole.ButtonText: ("Button", "ForegroundNormal"),
    QPalette.ColorRole.Highlight: ("Selection", "BackgroundNormal"),
    QPalette.ColorRole.HighlightedText: ("Selection", "ForegroundNormal"),
    QPalette.ColorRole.Accent: ("Selection", "BackgroundNormal"),
    QPalette.ColorRole.ToolTipBase: ("Tooltip", "BackgroundNormal"),
    QPalette.ColorRole.ToolTipText: ("Tooltip", "ForegroundNormal"),
    QPalette.ColorRole.Link: ("View", "ForegroundLink"),
    QPalette.ColorRole.LinkVisited: ("View", "ForegroundVisited"),
}
INKS = (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText)


def read_scheme(path: Path) -> dict[tuple[str, str], QColor]:
    """The colours of a KDE scheme or of kdeglobals, by set ("Window") and name."""
    return dict(_colours(path.read_text(encoding="utf-8", errors="replace")))


def _colours(text: str) -> Iterator[tuple[tuple[str, str], QColor]]:
    group = ""
    for line in text.splitlines():
        if line.startswith("["):
            group = line.removeprefix("[Colors:").removesuffix("]") if "[Colors:" in line else ""
            continue
        name, _, value = line.partition("=")
        parts = value.split(",")
        if group and len(parts) >= 3 and all(part.strip().isdecimal() for part in parts[:3]):
            red, green, blue = (min(255, int(part)) for part in parts[:3])
            yield (group, name.strip()), QColor(red, green, blue)


def palette_of(colours: Mapping[tuple[str, str], QColor]) -> QPalette:
    palette = QPalette(colours["Button", "BackgroundNormal"],
                       colours["Window", "BackgroundNormal"])
    for role, source in ROLES.items():
        palette.setColor(role, colours[source])
    quiet = colours["Window", "ForegroundInactive"]
    for role in INKS:
        faded = QColor(quiet)
        faded.setAlphaF(0.6)
        palette.setColor(QPalette.ColorGroup.Disabled, role, faded)
    return palette


def config_folders() -> list[Path]:
    home = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    shared = (os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg").split(":")
    return [Path(folder) for folder in (home, *shared) if folder]


def plasma_ground() -> QColor | None:
    """The window colour kdeglobals names, or None: then Plasma shows its light default."""
    for folder in config_folders():
        try:
            colours = read_scheme(folder / "kdeglobals")
        except OSError:
            continue
        if ground := colours.get(("Window", "BackgroundNormal")):
            return ground
    return None


def desktop_is_dark() -> bool:
    if "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":") and (
            ground := plasma_ground()):
        return ground.lightnessF() < 0.5
    return QGuiApplication.styleHints().colorScheme() is Qt.ColorScheme.Dark


class Colours(QObject):
    def __init__(self, settings: SettingsController, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        settings.changed.connect(self.apply)
        QGuiApplication.styleHints().colorSchemeChanged.connect(self.apply)
        self.apply()

    def listen(self, bus: QDBusConnection) -> None:
        """KDE's own signal: sent when the user picks another colour scheme."""
        bus.connect("", "/KGlobalSettings", "org.kde.KGlobalSettings", "notifyChange",
                    self, SLOT("desktopChanged(int,int)"))

    @Slot(int, int)
    def desktopChanged(self, _kind: int, _detail: int) -> None:
        self.apply()

    @Slot()
    def apply(self) -> None:
        app = QGuiApplication.instance()
        if app is None:
            return
        wanted = ""
        if self._settings.current.colours == "unitdeck":
            wanted = str(INK if desktop_is_dark() else PAPER)
        if wanted == (app.property(PROPERTY) or ""):
            return
        app.setProperty(PROPERTY, wanted)
        palette = palette_of(read_scheme(Path(wanted))) if wanted else QPalette()
        QApplication.setPalette(palette)
