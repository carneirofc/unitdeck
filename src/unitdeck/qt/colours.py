"""The deck's colours, or Plasma's: the user's choice, applied to the whole application.

A deck names four colours for a dark desktop and four for a light one. They become an ordinary
KDE colour scheme in the cache folder, and KColorScheme reads the file that an application
property names, which is how KColorSchemeManager works (it has no Python binding). Kirigami,
FormCard, menus, dialogs, the widget style and the window's title bar all follow from there. The
cards' frames and the backdrop's weave are drawn in the deck's accent the same way.

With Plasma's colours nothing is set at all, and the frames are grey. With the deck's Plasma's
platform theme no longer says when the desktop turns dark or light, so its colours are read, and
its signal heard, here.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Iterator, Mapping
from pathlib import Path

from PySide6.QtCore import SLOT, QObject, Qt, QUrl, Signal, Slot
from PySide6.QtDBus import QDBusConnection
from PySide6.QtGui import QColor, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication

from unitdeck.core import decks, paths, shades
from unitdeck.qt.props import qt_property
from unitdeck.qt.settings import SettingsController

log = logging.getLogger(__name__)

DATA = Path(__file__).resolve().parent.parent / "data"
DRAWN = shades.metal("#d6a84b")
GREY = ("#a0a4aa", "#84888e", "#a0a4aa")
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


def put(path: Path, text: str) -> Path:
    """Write a file of the cache, unless it already says this."""
    try:
        if path.read_text(encoding="utf-8") == text:
            return path
    except (OSError, ValueError):
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    part.write_text(text, encoding="utf-8")
    return part.replace(path)


def tinted(name: str, tones: tuple[str, str, str]) -> Path:
    """The folder with the frames and the weave in these tones instead of the drawn ones."""
    folder = paths.cache_dir() / "look" / name
    for source in (*(DATA / "frames").glob("*.svg"), DATA / "weave.svg"):
        text = source.read_text(encoding="utf-8")
        for drawn, tone in zip(DRAWN, tones, strict=True):
            text = text.replace(drawn, tone)
        put(folder / source.name, text)
    return folder


class Colours(QObject):
    changed = Signal()

    def __init__(self, settings: SettingsController, found: Mapping[str, decks.Deck],
                 parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._decks = found
        self._frames = DATA / "frames"
        self._weave = QUrl()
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
        own = self._settings.current.colours == "unitdeck"
        deck = decks.pick(self._decks, self._settings.current.deck)
        tone = "dark" if desktop_is_dark() else "light"
        try:
            scheme = self._scheme(deck, tone) if own else None
            self._draw(tinted(f"{deck.id}-{tone}", shades.metal(deck.colours(tone).accent))
                       if own else tinted("plasma", GREY), own)
        except OSError as error:
            log.warning("the deck's colours cannot be kept, so Plasma's are shown: %s", error)
            scheme = None
        wanted = str(scheme or "")
        if wanted == (app.property(PROPERTY) or ""):
            return
        app.setProperty(PROPERTY, wanted)
        QApplication.setPalette(palette_of(read_scheme(scheme)) if scheme else QPalette())

    def _scheme(self, deck: decks.Deck, tone: str) -> Path:
        other = "light" if tone == "dark" else "dark"
        text = shades.scheme(f"UnitDeck {deck.id} {tone}", deck.colours(tone), deck.colours(other))
        return put(paths.cache_dir() / "look" / f"{deck.id}-{tone}.colors", text)

    def _draw(self, folder: Path, woven: bool) -> None:
        weave = QUrl.fromLocalFile(str(folder / "weave.svg")) if woven else QUrl()
        if (folder, weave) != (self._frames, self._weave):
            self._frames, self._weave = folder, weave
            self.changed.emit()

    frames = qt_property(lambda self: QUrl.fromLocalFile(f"{self._frames}/"), QUrl, notify=changed)
    weave = qt_property(lambda self: self._weave, QUrl, notify=changed)
