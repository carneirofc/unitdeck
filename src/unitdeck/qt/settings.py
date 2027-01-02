"""User settings: validated in Python, stored with QSettings, edited by FormCard pages.

The file is ~/.config/unitdeckrc: the name and format a C++/KConfig build would use.
Window size, the last page and the library's filters are *state*, kept apart in
~/.local/state/unitdeck/state.ini: wiping state never loses a choice the user made.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, fields, replace
from typing import Any

from PySide6.QtCore import QObject, QSettings, Signal, Slot

from unitdeck.core import paths
from unitdeck.qt.i18n import tr
from unitdeck.qt.props import qt_property

COLOURS = ("unitdeck", "plasma")
COVER = re.compile(r"default|own|none|deck:[a-z0-9-]{1,64}", re.ASCII)
DECK = re.compile(r"[a-z0-9-]{0,64}", re.ASCII)
EFFECTS = ("full", "subtle", "off")
SHARE = r"(?:0(?:\.\d{1,4})?|1(?:\.0{1,4})?)"
FOCUS = re.compile(rf"(?:{SHARE}(?:,{SHARE}){{3}})?", re.ASCII)


def region_of(text: str) -> list[float]:
    """Left, top, right and bottom as shares of a picture, or nothing."""
    return [float(share) for share in text.split(",")] if text else []


@dataclass(frozen=True)
class Settings:
    """The cover is the deck's ("default"), "own", "none", or another deck's ("deck:baroque");
    cover_focus is what must stay visible of the user's own one, as region_of reads it."""
    refresh_seconds: int = 3  # how often unit states are polled
    journal_lines: int = 300  # log lines loaded when a unit is opened (and kept while following)
    show_transient: bool = False  # units the desktop creates at runtime, and missing ones
    colours: str = "unitdeck"
    cover: str = "default"
    cover_focus: str = ""
    deck: str = ""
    effects: str = "full"

    def validated(self) -> Settings:
        if not 1 <= self.refresh_seconds <= 300:
            raise ValueError(tr("The refresh interval must be within 1–300 seconds."))
        if not 50 <= self.journal_lines <= 5000:
            raise ValueError(tr("The log length must be within 50–5000 lines."))
        if self.colours not in COLOURS or not COVER.fullmatch(self.cover) \
                or not DECK.fullmatch(self.deck) or self.effects not in EFFECTS:
            raise ValueError(tr("That is not one of the choices."))
        focus = region_of(self.cover_focus) if FOCUS.fullmatch(self.cover_focus) else [1, 1, 0, 0]
        if focus and not (focus[0] < focus[2] and focus[1] < focus[3]):
            raise ValueError(tr("That is not a part of the picture."))
        return self


def config_store() -> QSettings:
    return QSettings(str(paths.config_file()), QSettings.Format.IniFormat)


def state_store() -> QSettings:
    return QSettings(str(paths.state_dir() / "state.ini"), QSettings.Format.IniFormat)


def load(store: QSettings) -> Settings:
    defaults = Settings()
    values: dict[str, Any] = {}
    for field in fields(Settings):
        default = getattr(defaults, field.name)
        values[field.name] = store.value(f"General/{field.name}", default, type=type(default))
    try:
        return Settings(**values).validated()
    except ValueError:  # a hand-edited file: fall back rather than refuse to start
        return defaults


def save(store: QSettings, settings: Settings) -> None:
    for field in fields(Settings):
        store.setValue(f"General/{field.name}", getattr(settings, field.name))
    store.sync()


class SettingsController(QObject):
    changed = Signal()
    problemChanged = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._store = config_store()
        self.current = load(self._store)
        self._problem = ""

    def _apply(self, **change: Any) -> None:
        try:
            settings = replace(self.current, **change).validated()
        except ValueError as error:
            self._problem = str(error)
            self.problemChanged.emit()
            return
        self._problem = ""
        self.problemChanged.emit()
        if settings != self.current:
            self.current = settings
            save(self._store, settings)
            self.changed.emit()

    # FormCard delegates edit in place: each setter validates and saves immediately (KDE
    # apps apply settings live; no OK/Apply buttons for simple preferences).
    @Slot(int)
    def setRefreshSeconds(self, value: int) -> None:
        self._apply(refresh_seconds=value)

    @Slot(int)
    def setJournalLines(self, value: int) -> None:
        self._apply(journal_lines=value)

    @Slot(bool)
    def setShowTransient(self, value: bool) -> None:
        self._apply(show_transient=value)

    @Slot(str)
    def setColours(self, value: str) -> None:
        self._apply(colours=value)

    @Slot(str)
    def setDeck(self, value: str) -> None:
        self._apply(deck=value)

    @Slot(str)
    def setCover(self, value: str) -> None:
        self._apply(cover=value)

    def set_own_cover(self, focus: str) -> None:
        self._apply(cover="own", cover_focus=focus)

    @Slot(str)
    def setEffects(self, value: str) -> None:
        self._apply(effects=value)

    refreshSeconds = qt_property(lambda self: self.current.refresh_seconds, int, notify=changed)
    journalLines = qt_property(lambda self: self.current.journal_lines, int, notify=changed)
    showTransient = qt_property(lambda self: self.current.show_transient, bool, notify=changed)
    colours = qt_property(lambda self: self.current.colours, str, notify=changed)
    effects = qt_property(lambda self: self.current.effects, str, notify=changed)
    problem = qt_property(lambda self: self._problem, str, notify=problemChanged)
