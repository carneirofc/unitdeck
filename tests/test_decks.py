"""The decks: what ships is right, a new folder is enough, and a wrong one is left out."""

from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtGui import QImage, QImageReader

from unitdeck.core import decks, shades

CARD, COVER = (750, 1050), (2400, 800)
SHIPPED = decks.find()


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A folder with one good deck, called plain."""
    folder = tmp_path / "art" / "plain"
    shutil.copytree(decks.ROOT / next(iter(SHIPPED)), folder)
    return folder.parent


def rewrite(root: Path, **change: Any) -> None:
    file = root / "plain" / "deck.json"
    raw = json.loads(file.read_text()) | change
    file.write_text(json.dumps({key: value for key, value in raw.items() if value is not None}))


def test_every_folder_that_ships_is_a_good_deck() -> None:
    assert set(SHIPPED) == {path.name for path in decks.ROOT.iterdir()}
    assert len({deck.order for deck in SHIPPED.values()}) == len(SHIPPED)


@pytest.mark.parametrize("deck", SHIPPED.values(), ids=SHIPPED)
def test_the_pictures_keep_to_their_sizes(deck: decks.Deck) -> None:
    for slot, paths in deck.pictures.items():
        for path in paths:
            size = QImageReader(str(path)).size()
            assert (size.width(), size.height()) == (COVER if slot == "cover" else CARD), path
            assert path.stat().st_size <= (350 if slot == "cover" else 150) * 1024, path


@pytest.mark.parametrize("deck", SHIPPED.values(), ids=SHIPPED)
@pytest.mark.parametrize("tone", ["dark", "light"])
def test_everything_written_in_a_decks_colours_can_be_read(deck: decks.Deck, tone: str) -> None:
    colours = deck.colours(tone)
    ink = shades.inks(colours)
    for name in ("text", "quiet", "active", "link", "visited", "good", "bad", "warn"):
        for ground in (colours.ground, colours.surface):
            assert shades.contrast(ink[name], ground) >= 4.5, (name, ground)


@pytest.mark.parametrize("deck", SHIPPED.values(), ids=SHIPPED)
@pytest.mark.parametrize("worst", ["#ffffff", "#000000", "#808080", "#ff2010", "#20ff40"])
def test_words_on_a_cover_can_be_read_over_any_picture(deck: decks.Deck, worst: str) -> None:
    """Cover.qml lays 88 % of the ground between the picture and the words."""
    ink = shades.cover_inks(deck.colours(deck.cover))
    behind = shades.mix(worst, ink["ground"], 0.88)
    assert shades.contrast(ink["text"], behind) >= 4.5
    for state in ("good", "bad", "warn"):
        assert shades.contrast(ink[state], behind) >= 3, state


@pytest.mark.parametrize("deck", SHIPPED.values(), ids=SHIPPED)
def test_words_can_be_read_on_the_calm_half_of_a_decks_own_cover(deck: decks.Deck) -> None:
    """There Cover.qml lays only 76 % of the ground between them."""
    ink = shades.cover_inks(deck.colours(deck.cover))
    [path] = deck.pictures["cover"]
    image = QImage(str(path)).copy(0, 0, 1200, 800).scaled(120, 80)
    seen = {image.pixelColor(x, y).name() for x in range(120) for y in range(80)}
    for name, least in (("text", 4.5), ("good", 3), ("bad", 3), ("warn", 3)):
        assert min(shades.contrast(ink[name], shades.mix(pixel, ink["ground"], 0.76))
                   for pixel in seen) >= least, name


def test_a_new_folder_is_enough_and_the_lowest_order_comes_first(root: Path) -> None:
    shutil.copytree(root / "plain", root / "another")
    rewrite(root, name="Plain", names={"pt_BR": "Simples"}, order=9)
    found = decks.find(root)
    assert list(found) == ["another", "plain"]
    assert decks.pick(found, "plain").title(["pt_BR", "pt"]) == "Simples"
    assert decks.pick(found, "plain").title(["de"]) == "Plain"
    assert decks.pick(found, "gone").id == decks.pick(found, "").id == "another"


def test_a_suit_shows_all_its_pictures_in_order(root: Path) -> None:
    first = root / "plain" / "suit-package.webp"
    for number in (2, 10, 3):
        shutil.copy(first, root / "plain" / f"suit-package-{number}.webp")
    names = [path.name for path in decks.load(root / "plain").pictures["package"]]
    assert names == ["suit-package.webp", "suit-package-2.webp", "suit-package-3.webp",
                     "suit-package-10.webp"]


PALE = {"ground": "#eeeeee", "surface": "#ffffff", "accent": "#803010", "text": "#202020",
        "metal": "#806040"}


@pytest.mark.parametrize(("change", "reason"), [
    ({"name": None}, "a name must be"),
    ({"name": "x" * 41}, "a name must be"),
    ({"name": "two\nlines"}, "a name must be"),
    ({"names": {"../pt": "x"}}, "names must map"),
    ({"order": "1"}, "order must be"),
    ({"order": True}, "order must be"),
    ({"face": [0.5, 0.2, 0.9]}, "face must be"),
    ({"face": [0.9, 0.2, 0.5, 0.6]}, "face must be"),
    ({"face": [0.5, 0.2, 1.9, 0.6]}, "face must be"),
    ({"face": [0.5, 0.2, True, 0.6]}, "face must be"),
    ({"figure": [0.5, 0.2, 0.9]}, "figure must be"),
    ({"figure": [0.5, 0.2, 0.9, 0.6]}, "figure must have the face"),
    ({"face": [0.4, 0.2, 0.6, 0.6], "figure": [0.5, 0.2, 0.9, 0.6]}, "figure must have the face"),
    ({"motes": "snow"}, "motes must be"),
    ({"air": "thick"}, "air may have"),
    ({"air": {"fog": 1}}, "air may have"),
    ({"air": {"smoke": 1.1}}, "go from 0 to 1"),
    ({"air": {"shadow": True}}, "go from 0 to 1"),
    ({"air": {"cold": float("nan")}}, "go from 0 to 1"),
    ({"air": {"candles": [0.5, 0.5]}}, "candles and eyes are points"),
    ({"air": {"candles": [[0.5, 1.5]]}}, "candles and eyes are points"),
    ({"air": {"candles": [[0.5, 0.5]] * 5}}, "candles and eyes are points"),
    ({"air": {"eyes": [[0.5, 0.5]] * 3}}, "candles and eyes are points"),
    ({"air": {"eyes": [[0.1, 0.9]]}}, "the eyes must be inside"),
    ({"cover": "blue"}, "cover must be"),
    ({"light": None}, "light must have"),
    ({"light": PALE | {"glow": "#ffffff"}}, "light must have"),
    ({"light": PALE | {"text": "red"}}, "colours are written like"),
    ({"light": PALE | {"text": "#bbbbbb"}}, "the text is hard to read"),
    ({"light": PALE | {"accent": "#dddddd"}}, "the accent hardly shows"),
    ({"dark": PALE}, "dark needs a ground darker"),
    ({"command": "x"}, "unknown: command"),
])
def test_a_wrong_deck_is_left_out_and_the_log_says_why(
        root: Path, caplog: pytest.LogCaptureFixture, change: dict[str, Any], reason: str) -> None:
    shutil.copytree(root / "plain", root / "another")
    rewrite(root, **change)
    with caplog.at_level(logging.WARNING):
        assert list(decks.find(root)) == ["another"]
    assert "the deck plain is left out" in caplog.text
    assert reason in caplog.text


def test_the_air_of_a_cover_is_optional_in_every_part(root: Path) -> None:
    rewrite(root, air=None)
    assert decks.load(root / "plain").air == decks.Air()
    rewrite(root, air={"smoke": 1, "candles": [[0, 1]]})
    assert decks.load(root / "plain").air == decks.Air(smoke=1, candles=((0, 1),))


@pytest.mark.parametrize("text", ["", "[]", "{", "[" * 9000, '{"name": "' + "x" * 20000 + '"}'])
def test_a_broken_deck_json_is_refused(root: Path, text: str) -> None:
    (root / "plain" / "deck.json").write_text(text)
    with pytest.raises(decks.DeckError, match=r"deck\.json"):
        decks.load(root / "plain")


def test_a_missing_or_misnamed_picture_is_refused(root: Path) -> None:
    (root / "plain" / "suit-yours-1.webp").touch()
    with pytest.raises(decks.DeckError, match="numbered from 2"):
        decks.load(root / "plain")
    (root / "plain" / "suit-yours-1.webp").unlink()
    (root / "plain" / "card-back.webp").unlink()
    with pytest.raises(decks.DeckError, match=r"card-back\.webp is missing"):
        decks.load(root / "plain")


def test_no_deck_at_all_says_so(tmp_path: Path) -> None:
    with pytest.raises(decks.DeckError, match="no deck"):
        decks.find(tmp_path)
