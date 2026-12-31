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
COVERS = ("default", "own", "none")
DECK = re.compile(r"[a-z0-9-]{0,64}", re.ASCII)


@dataclass(frozen=True)
class Settings:
    refresh_seconds: int = 3  # how often unit states are polled
    journal_lines: int = 300  # log lines loaded when a unit is opened (and kept while following)
    show_transient: bool = False  # units the desktop creates at runtime, and missing ones
    colours: str = "unitdeck"
    cover: str = "default"
    deck: str = ""

    def validated(self) -> Settings:
        if not 1 <= self.refresh_seconds <= 300:
            raise ValueError(tr("The refresh interval must be within 1–300 seconds."))
        if not 50 <= self.journal_lines <= 5000:
            raise ValueError(tr("The log length must be within 50–5000 lines."))
        if self.colours not in COLOURS or self.cover not in COVERS \
                or not DECK.fullmatch(self.deck):
            raise ValueError(tr("That is not one of the choices."))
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

    refreshSeconds = qt_property(lambda self: self.current.refresh_seconds, int, notify=changed)
    journalLines = qt_property(lambda self: self.current.journal_lines, int, notify=changed)
    showTransient = qt_property(lambda self: self.current.show_transient, bool, notify=changed)
    colours = qt_property(lambda self: self.current.colours, str, notify=changed)
    problem = qt_property(lambda self: self._problem, str, notify=problemChanged)
