"""The decks: a folder each under data/art, with the pictures and a deck.json. No Qt here.

    {
      "name": "Watercolour",
      "names": {"pt_BR": "Aquarela"},
      "order": 2,
      "cover": "light",
      "face": [0.74, 0.11, 0.87, 0.47],
      "figure": [0.72, 0.0, 0.88, 0.84],
      "motes": "blots",
      "dark": {"ground": "#201a28", "surface": "#2b2434", "accent": "#c6a3e2",
               "text": "#f2e9da", "metal": "#b49a7a"},
      "light": {"ground": "#ecdfca", "surface": "#faf4e8", "accent": "#6a3f92",
                "text": "#2b2332", "metal": "#6b533f"}
    }

``dark`` and ``light`` are the window's colours on a dark and on a light desktop; ``metal`` is
what the cards' frames are made of. ``cover`` says which of them the cover picture goes with:
"light" for a pale one with dark text on it. ``face`` is what words and buttons must never cover
on the cover picture, as shares of its width and height: left, top, right, bottom. ``figure`` is
what the cover shows whole where there is room, the face and the cards in the hands for example.
``motes`` is what drifts over the cover: "wisps", "blots", "glow" or "ash". The lowest ``order`` is
the deck a new user gets. ``names``, ``face``, ``figure``, ``motes`` and ``air`` are optional.

``air`` makes a cover heavier, each part from 0 to 1 and 0 when left out:

      "air": {"smoke": 0.8, "shadow": 0.6, "cold": 0.5,
              "candles": [[0.64, 0.77]], "eyes": [[0.76, 0.28], [0.79, 0.26]]}

``smoke`` drifts behind and in front of the figure, ``shadow`` darkens the edges, and ``cold`` is a
breath of light from above, now and then. ``candles``, up to four points of the picture, flicker and
let embers rise; ``eyes``, up to two points inside the face, catch a glint, rarely.

The pictures are cover.webp, suit-yours.webp, suit-package.webp, suit-generated.webp,
suit-transient.webp and card-back.webp. A suit may have more: suit-yours-2.webp and so on.

Adding a deck takes a folder and nothing else. One that is not right is left out, with the reason
in the log.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any

from unitdeck.core.shades import HEX, READABLE, Colours, contrast, is_dark

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent / "data" / "art"
MAX_BYTES = 16 * 1024
MAX_NAME = 40
ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*", re.ASCII)
LANGUAGE = re.compile(r"[a-z]{2,3}(_[A-Z]{2})?", re.ASCII)
KEYS = {"name", "names", "order", "cover", "face", "figure", "motes", "air", "dark", "light"}
MOTES = ("", "wisps", "blots", "glow", "ash")
ACCENT_CONTRAST = 3.0
FILES = {
    "cover": "cover",
    "yours": "suit-yours",
    "package": "suit-package",
    "generated": "suit-generated",
    "transient": "suit-transient",
    "back": "card-back",
}
SUITS = ("yours", "package", "generated", "transient")


class DeckError(ValueError):
    """Why a folder is not a deck. For the log, so in English."""


@dataclass(frozen=True, slots=True)
class Air:
    smoke: float = 0.0
    shadow: float = 0.0
    cold: float = 0.0
    candles: tuple[tuple[float, float], ...] = ()
    eyes: tuple[tuple[float, float], ...] = ()


@dataclass(frozen=True, slots=True)
class Deck:
    id: str
    name: str
    names: Mapping[str, str]
    order: int
    cover: str
    face: tuple[float, ...]
    figure: tuple[float, ...]
    motes: str
    air: Air
    dark: Colours
    light: Colours
    pictures: Mapping[str, tuple[Path, ...]]

    def colours(self, tone: str) -> Colours:
        return self.dark if tone == "dark" else self.light

    def title(self, languages: Sequence[str]) -> str:
        for language in languages:
            for each in (language, language.partition("_")[0]):
                if each in self.names:
                    return self.names[each]
                if each == "en":
                    return self.name
        return self.name


def load(folder: Path) -> Deck:
    if not ID.fullmatch(folder.name):
        raise DeckError("the folder's name may only have a-z, 0-9 and single dashes")
    raw = _read(folder / "deck.json")
    if unknown := raw.keys() - KEYS:
        raise DeckError(f"unknown: {', '.join(sorted(unknown))}")
    order, cover, names = raw.get("order"), raw.get("cover"), raw.get("names", {})
    if type(order) is not int:
        raise DeckError("order must be a whole number")
    if cover not in ("dark", "light"):
        raise DeckError('cover must be "dark" or "light"')
    if not isinstance(names, dict) or not all(LANGUAGE.fullmatch(key) for key in names):
        raise DeckError("names must map languages, such as pt_BR, to names")
    if raw.get("motes", "") not in MOTES:
        raise DeckError(f"motes must be one of {', '.join(MOTES[1:])}")
    face = _region("face", raw.get("face", []))
    figure = _region("figure", raw.get("figure", [])) or face
    if figure != face and not (face and contains(figure, face)):
        raise DeckError("figure must have the face inside")
    dark, light = _colours(raw, "dark"), _colours(raw, "light")
    if not is_dark(dark) or is_dark(light):
        raise DeckError("dark needs a ground darker than its text, and light the reverse")
    return Deck(folder.name, _name(raw.get("name")),
                {key: _name(value) for key, value in names.items()}, order, cover,
                face, figure, raw.get("motes", ""), _air(raw.get("air", {}), face), dark, light,
                {slot: _pictures(folder, file, slot in SUITS) for slot, file in FILES.items()})


def _read(file: Path) -> dict[str, Any]:
    try:
        with file.open("rb") as handle:
            data = handle.read(MAX_BYTES + 1)
        raw = json.loads(data) if len(data) <= MAX_BYTES else None
    except (OSError, ValueError, RecursionError) as error:
        raise DeckError(f"deck.json: {error}") from error
    if not isinstance(raw, dict):
        raise DeckError("deck.json must hold one small object")
    return raw


def _name(value: object) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > MAX_NAME \
            or not value.isprintable():
        raise DeckError(f"a name must be 1 to {MAX_NAME} printable characters")
    return value.strip()


def contains(outer: Sequence[float], inner: Sequence[float]) -> bool:
    return (outer[0] <= inner[0] and outer[1] <= inner[1]
            and outer[2] >= inner[2] and outer[3] >= inner[3])


def _region(name: str, value: object) -> tuple[float, ...]:
    if value == []:
        return ()
    if (not isinstance(value, list) or len(value) != 4
            or not all(type(share) in (int, float) and 0 <= share <= 1 for share in value)
            or not (value[0] < value[2] and value[1] < value[3])):
        raise DeckError(f"{name} must be four shares from 0 to 1: left, top, right, bottom")
    return tuple(map(float, value))


def _share(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and 0 <= value <= 1


def _points(value: object, most: int) -> tuple[tuple[float, float], ...]:
    if (not isinstance(value, list) or len(value) > most
            or not all(isinstance(point, list) and len(point) == 2 and all(map(_share, point))
                       for point in value)):
        raise DeckError(f"air: candles and eyes are points, at most {most}, like [0.5, 0.3]")
    return tuple((float(x), float(y)) for x, y in value)


def _air(value: object, face: Sequence[float]) -> Air:
    if not isinstance(value, dict) or not value.keys() <= {each.name for each in fields(Air)}:
        raise DeckError("air may have smoke, shadow, cold, candles and eyes")
    amounts = {name: value.get(name, 0) for name in ("smoke", "shadow", "cold")}
    if not all(map(_share, amounts.values())):
        raise DeckError("air: smoke, shadow and cold go from 0 to 1")
    eyes = _points(value.get("eyes", []), 2)
    if eyes and not (face and all(contains(face, (*eye, *eye)) for eye in eyes)):
        raise DeckError("air: the eyes must be inside the face")
    return Air(**amounts, candles=_points(value.get("candles", []), 4), eyes=eyes)


def _colours(raw: dict[str, Any], tone: str) -> Colours:
    values = raw.get(tone)
    names = {field.name for field in fields(Colours)}
    if not isinstance(values, dict) or values.keys() != names:
        raise DeckError(f"{tone} must have {', '.join(sorted(names))}, and nothing else")
    if not all(isinstance(value, str) and HEX.fullmatch(value) for value in values.values()):
        raise DeckError(f"{tone}: colours are written like #1f1a26")
    colours = Colours(**values)
    for ground in (colours.ground, colours.surface):
        if contrast(colours.text, ground) < READABLE:
            raise DeckError(f"{tone}: the text is hard to read on {ground}")
        if contrast(colours.accent, ground) < ACCENT_CONTRAST:
            raise DeckError(f"{tone}: the accent hardly shows on {ground}")
    return colours


def _pictures(folder: Path, file: str, several: bool) -> tuple[Path, ...]:
    first = folder / f"{file}.webp"
    if not first.is_file():
        raise DeckError(f"{first.name} is missing")
    more = {}
    for path in folder.glob(f"{file}-*.webp") if several else ():
        number = path.stem.removeprefix(f"{file}-")
        if not number.isdecimal() or int(number) < 2:
            raise DeckError(f"{path.name}: more pictures of a suit are numbered from 2")
        more[int(number)] = path
    return (first, *(more[number] for number in sorted(more)))


def find(root: Path = ROOT) -> dict[str, Deck]:
    """Every good deck, the default one first."""
    found = []
    for folder in sorted(path for path in root.iterdir() if path.is_dir()):
        try:
            found.append(load(folder))
        except DeckError as error:
            log.warning("the deck %s is left out: %s", folder.name, error)
    if not found:
        raise DeckError(f"there is no deck in {root}")
    return {deck.id: deck for deck in sorted(found, key=lambda deck: (deck.order, deck.id))}


def pick(decks: Mapping[str, Deck], wanted: str) -> Deck:
    """The deck the user chose, or the default one when it is gone."""
    return decks.get(wanted) or next(iter(decks.values()))
