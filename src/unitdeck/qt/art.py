"""The pictures: the cover, the suits and the card's back. The chosen deck's, or the user's own.

A file the user picks is untrusted. Its first bytes must name a known format, its size and
pixels are limited before anything decodes it, and it has to decode. What is kept is a scaled
copy in the data folder, without the original's metadata, so the original can move or go. A copy
that is missing or broken gives way to the deck's picture. The copies lie on top of whichever deck
is chosen. Nothing here uses the network.
"""

from __future__ import annotations

import hashlib
import logging
import os
import stat
from collections.abc import Mapping
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QObject, QSize, Qt, QUrl, Signal, Slot
from PySide6.QtGui import QColorSpace, QImage, QImageReader

from unitdeck.core import decks, paths, shades
from unitdeck.qt.i18n import languages, tr
from unitdeck.qt.props import qt_property
from unitdeck.qt.settings import SettingsController
from unitdeck.qt.worker import CANCELLED, Worker

log = logging.getLogger(__name__)

MAX_BYTES = 32 * 1024 * 1024
MAX_PIXELS = 50_000_000
MIN_SIDE = 64
QUALITY = 90


@dataclass(frozen=True, slots=True)
class Place:
    file: str
    width: int
    height: int


CARD = (750, 1050)
SLOTS = {
    "cover": Place(decks.FILES["cover"], 2400, 800),
    **{suit: Place(decks.FILES[suit], *CARD) for suit in decks.SUITS},
}


class PictureError(Exception):
    """Why a file cannot be used, in the user's language."""


def art_dir() -> Path:
    return paths.data_dir() / "art"


def own_picture(slot: str) -> Path | None:
    kept = sorted(art_dir().glob(f"{SLOTS[slot].file}-*.webp"))
    return kept[-1] if kept else None


def format_of(data: bytes) -> bytes | None:
    """By content, never by name: only these decoders ever see the file."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return b"png"
    if data.startswith(b"\xff\xd8\xff"):
        return b"jpeg"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return b"webp"
    return None


def read_file(path: Path) -> bytes:
    """A regular file's content, never more than the limit: not a device, not a pipe."""
    try:
        handle = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError as error:
        raise PictureError(tr("The file cannot be read: %1", error.strerror)) from error
    if not stat.S_ISREG(os.fstat(handle).st_mode):
        os.close(handle)
        raise PictureError(tr("That is not a file."))
    with os.fdopen(handle, "rb") as file:
        data = file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise PictureError(tr("The file is larger than %1 MB.", MAX_BYTES // 1024 // 1024))
    return data


def decode(data: bytes, wanted: QSize) -> QImage:
    """The picture, scaled down to cover ``wanted`` and cut to its shape around the middle."""
    kind = format_of(data)
    if kind is None:
        raise PictureError(tr("That is not a PNG, JPEG or WebP picture."))
    content = QByteArray(data)
    buffer = QBuffer(content)
    buffer.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(buffer, QByteArray(kind))
    reader.setAutoTransform(True)
    size = reader.size()
    if not size.isValid():
        raise PictureError(tr("The picture is broken."))
    if size.width() * size.height() > MAX_PIXELS:
        raise PictureError(
            tr("The picture has more than %1 megapixels.", MAX_PIXELS // 1_000_000))
    if min(size.width(), size.height()) < MIN_SIDE:
        raise PictureError(tr("The picture is smaller than %1 pixels.", MIN_SIDE))
    image = reader.read()
    if image.isNull():
        raise PictureError(tr("The picture is broken."))
    if image.colorSpace().isValid():
        image.convertToColorSpace(QColorSpace(QColorSpace.NamedColorSpace.SRgb))
    return fitted(image, wanted)


def fitted(image: QImage, wanted: QSize) -> QImage:
    shape = wanted.scaled(image.size(), Qt.AspectRatioMode.KeepAspectRatio)
    shape = shape.expandedTo(QSize(1, 1))
    middle = image.copy((image.width() - shape.width()) // 2,
                        (image.height() - shape.height()) // 2, shape.width(), shape.height())
    if middle.width() <= wanted.width():
        return middle
    return middle.scaled(wanted, Qt.AspectRatioMode.IgnoreAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)


def tone_of(image: QImage) -> str:
    """Whether dark or light words go with a cover: how bright it is where they stand."""
    side = image.copy(0, 0, max(1, image.width() // 2), image.height())
    small = side.scaled(16, 16, Qt.AspectRatioMode.IgnoreAspectRatio,
                        Qt.TransformationMode.SmoothTransformation)
    lightness = sum(small.pixelColor(x, y).lightnessF() for x in range(16) for y in range(16))
    return "light" if lightness / 256 > 0.55 else "dark"


def keep(source: Path, slot: str) -> Path:
    """Check a file the user picked and keep a copy for ``slot``. Blocking: runs on the worker."""
    place = SLOTS[slot]
    image = decode(read_file(source), QSize(place.width, place.height))
    content = QByteArray()
    buffer = QBuffer(content)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not image.save(buffer, "webp", QUALITY):
        raise PictureError(tr("The copy cannot be written."))
    data = bytes(content.data())
    folder = art_dir()
    mark = hashlib.sha256(data).hexdigest()[:12]
    if slot == "cover":
        mark += f"-{tone_of(image)}"
    target = folder / f"{place.file}-{mark}.webp"
    part = target.with_suffix(".part")
    try:
        folder.mkdir(parents=True, exist_ok=True)
        part.write_bytes(data)
        part.replace(target)
    except OSError as error:
        raise PictureError(tr("The copy cannot be written: %1", error.strerror)) from error
    forget(slot, but=target)
    return target


def forget(slot: str, but: Path | None = None) -> None:
    for old in art_dir().glob(f"{SLOTS[slot].file}-*"):
        if old != but:
            old.unlink(missing_ok=True)


def urls_of(deck: decks.Deck) -> dict[str, list[QUrl]]:
    found = {slot: [QUrl.fromLocalFile(str(path)) for path in paths_]
             for slot, paths_ in deck.pictures.items()}
    found["missing"] = found["back"]
    return found


class ArtController(QObject):
    """What QML shows and Settings changes. ``pictures`` maps each slot to the file URLs it can
    show; the cover's list is empty when the user wants none."""

    changed = Signal()

    def __init__(self, worker: Worker, settings: SettingsController,
                 found: Mapping[str, decks.Deck], parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._worker = worker
        self._settings = settings
        self._decks = found
        self._own: dict[str, Path] = {}
        self._problem = ""
        self._busy = ""
        for slot in SLOTS:
            if (path := own_picture(slot)) is not None:
                self._own[slot] = path
        settings.changed.connect(self.changed)

    def _deck(self) -> decks.Deck:
        return decks.pick(self._decks, self._settings.current.deck)

    @Slot(str, QUrl)
    def choose(self, slot: str, url: QUrl) -> None:
        if slot not in SLOTS or self._busy:
            return
        if not url.isLocalFile():
            self._tell(tr("Only a file on this computer can be used."))
            return
        self._busy, self._problem = slot, ""
        self.changed.emit()
        job = self._worker.call(partial(keep, Path(url.toLocalFile()), slot))
        job.then(partial(self._kept, slot), error=self._refused, finally_=self._ready)

    def _kept(self, slot: str, path: Path) -> None:
        self._own[slot] = path
        if slot == "cover":
            self._settings.setCover("own")

    def _refused(self, why: str) -> None:
        self._problem = "" if why == CANCELLED else why

    def _ready(self) -> None:
        self._busy = ""
        self.changed.emit()

    def _tell(self, problem: str) -> None:
        self._problem = problem
        self.changed.emit()

    @Slot(str)
    def reset(self, slot: str) -> None:
        if slot not in SLOTS or self._busy:
            return
        self._own.pop(slot, None)
        try:
            forget(slot)
        except OSError as error:
            log.warning("%s: %s", slot, error)
        if slot == "cover":
            self._settings.setCover("default")
        self._tell("")

    @Slot()
    def resetAll(self) -> None:
        for slot in SLOTS:
            self.reset(slot)

    @Slot(str, QUrl)
    def failed(self, slot: str, url: QUrl) -> None:
        """QML could not load a picture: its copy went missing or broke, so stop using it."""
        own = self._own.get(slot)
        if own is None or url != QUrl.fromLocalFile(str(own)):
            return
        log.warning("the picture %s cannot be shown: using the deck's", own)
        del self._own[slot]
        self.changed.emit()

    def _pictures(self) -> dict[str, list[QUrl]]:
        found = urls_of(self._deck())
        found |= {slot: [QUrl.fromLocalFile(str(path))] for slot, path in self._own.items()
                  if slot != "cover"}
        choice = self.cover_choice()
        if choice == "own":
            found["cover"] = [QUrl.fromLocalFile(str(self._own["cover"]))]
        elif choice == "none":
            found["cover"] = []
        return found

    def _cover_inks(self) -> dict[str, str]:
        """The colours of the words on the cover, or nothing without a cover."""
        choice, deck = self.cover_choice(), self._deck()
        if choice == "none":
            return {}
        tone = deck.cover
        if choice == "own":
            tone = "light" if self._own["cover"].stem.endswith("-light") else "dark"
        return shades.cover_inks(deck.colours(tone))

    def _cover_face(self) -> list[float]:
        """Where the face is on the deck's own cover; nothing is known of the user's picture."""
        return list(self._deck().face) if self.cover_choice() == "default" else []

    def _all_decks(self) -> list[dict[str, object]]:
        speaks = languages()
        return [{"id": deck.id, "name": deck.title(speaks), "pictures": urls_of(deck),
                 "metal": deck.colours(deck.cover).metal} for deck in self._decks.values()]

    def cover_choice(self) -> str:
        choice = self._settings.current.cover
        return "default" if choice == "own" and "cover" not in self._own else choice

    def _owned(self) -> list[str]:
        return [slot for slot in SLOTS if slot in self._own]

    pictures = qt_property(_pictures, dict, notify=changed)
    coverInks = qt_property(_cover_inks, dict, notify=changed)
    coverFace = qt_property(_cover_face, list, notify=changed)
    decks = qt_property(_all_decks, list)
    deck = qt_property(lambda self: self._deck().id, str, notify=changed)
    owned = qt_property(_owned, list, notify=changed)
    cover = qt_property(cover_choice, str, notify=changed)
    problem = qt_property(lambda self: self._problem, str, notify=changed)
    busy = qt_property(lambda self: self._busy, str, notify=changed)
