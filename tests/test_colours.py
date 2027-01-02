"""The window's colours: the deck's for a dark and a light desktop, or Plasma's, untouched."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtGui import QColor, QPalette

from unitdeck.core import decks, paths
from unitdeck.qt.colours import PROPERTY, Colours, read_scheme
from unitdeck.qt.settings import SettingsController

DECKS = decks.find()
GROUNDS = {"dark": "35,38,41", "light": "239,240,241"}


def plasma(tone: str) -> None:
    file = paths.config_file().with_name("kdeglobals")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(f"[Colors:Window]\nBackgroundNormal={GROUNDS[tone]}\n")


@pytest.fixture
def choices(qapp: Any, monkeypatch: pytest.MonkeyPatch) -> Iterator[SettingsController]:
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "KDE")
    monkeypatch.setenv("XDG_CONFIG_DIRS", "/nonexistent")
    qapp.setProperty(PROPERTY, "")
    qapp.setPalette(QPalette())
    yield SettingsController()
    qapp.setProperty(PROPERTY, "")
    qapp.setPalette(QPalette())


def ground(qapp: Any) -> str:
    return qapp.palette().color(QPalette.ColorRole.Window).name()


@pytest.mark.parametrize("deck", DECKS.values(), ids=DECKS)
@pytest.mark.parametrize("tone", ["dark", "light"])
def test_the_decks_colours_follow_the_desktop(
        qapp: Any, choices: SettingsController, deck: decks.Deck, tone: str) -> None:
    choices.setDeck(deck.id)
    plasma(tone)
    colours = Colours(choices, DECKS)
    assert ground(qapp) == deck.colours(tone).ground
    scheme = read_scheme(Path(qapp.property(PROPERTY)))
    assert scheme["View", "BackgroundNormal"] == QColor(deck.colours(tone).surface)
    assert scheme["Selection", "BackgroundNormal"] == QColor(deck.colours(tone).accent)
    other = "light" if tone == "dark" else "dark"
    plasma(other)
    colours.desktopChanged(0, 0)
    assert ground(qapp) == deck.colours(other).ground


def test_plasmas_colours_leave_the_application_alone(
        qapp: Any, choices: SettingsController) -> None:
    before = qapp.palette()
    choices.setColours("plasma")
    plasma("dark")
    colours = Colours(choices, DECKS)
    assert not qapp.property(PROPERTY)
    assert qapp.palette() == before
    assert colours.weave.isEmpty()
    assert (Path(colours.frames.toLocalFile()) / "yours.svg").is_file()
    for deck in DECKS:
        choices.setDeck(deck)
        assert not qapp.property(PROPERTY)
        assert qapp.palette() == before


def test_the_choice_applies_at_once_both_ways(qapp: Any, choices: SettingsController) -> None:
    before = qapp.palette()
    plasma("dark")
    colours = Colours(choices, DECKS)
    first, second = list(DECKS.values())[:2]
    assert ground(qapp) == first.dark.ground
    frames = colours.frames
    choices.setDeck(second.id)
    assert ground(qapp) == second.dark.ground
    assert colours.frames != frames
    choices.setColours("plasma")
    assert not qapp.property(PROPERTY)
    assert qapp.palette() == before
    choices.setColours("unitdeck")
    assert ground(qapp) == second.dark.ground


def test_a_cache_that_cannot_be_written_shows_plasmas_colours(
        qapp: Any, choices: SettingsController, tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "file").touch()
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "file"))
    colours = Colours(choices, DECKS)
    assert not qapp.property(PROPERTY)
    assert (Path(colours.frames.toLocalFile()) / "yours.svg").is_file()
