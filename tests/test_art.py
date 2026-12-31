"""The user's own pictures: what is refused, what is kept, and what happens when a copy goes."""

from __future__ import annotations

import os
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QSize, QUrl
from PySide6.QtGui import QColor, QImage

from unitdeck.core import decks
from unitdeck.qt import art, settings
from unitdeck.qt.art import ArtController, PictureError
from unitdeck.qt.settings import SettingsController
from unitdeck.qt.worker import Worker

DECKS = decks.find()


def picture(path: Path, width: int = 400, height: int = 300, colour: str = "#336699",
            kind: str | None = None) -> Path:
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor(colour))
    assert image.save(str(path), kind)
    return path


@pytest.fixture
def worker(qapp: Any) -> Iterator[Worker]:
    worker = Worker()
    worker.start()
    yield worker
    worker.stop()


@pytest.fixture
def gallery(worker: Worker) -> ArtController:
    return started(worker)


def started(worker: Worker) -> ArtController:
    choices = SettingsController()
    controller = ArtController(worker, choices, DECKS, choices)
    controller.choices = choices
    return controller


def choose(gallery: ArtController, qtbot: Any, slot: str, path: Path) -> None:
    gallery.choose(slot, QUrl.fromLocalFile(str(path)))
    qtbot.waitUntil(lambda: gallery.busy == "")


def shown(gallery: ArtController, slot: str) -> list[Path]:
    return [Path(url.toLocalFile()) for url in gallery.pictures[slot]]


@pytest.mark.parametrize("name", ["a.png", "a.jpg", "a.webp", "misnamed.txt"])
def test_a_picture_is_kept_as_a_copy_that_outlives_the_original(
        gallery: ArtController, qtbot: Any, tmp_path: Path, name: str) -> None:
    source = picture(tmp_path / name, 1600, 1600, kind="png" if name.endswith("txt") else None)
    choose(gallery, qtbot, "yours", source)
    source.unlink()
    [kept] = shown(gallery, "yours")
    assert gallery.problem == ""
    assert gallery.owned == ["yours"]
    assert kept.parent == art.art_dir()
    assert QImage(str(kept)).size() == QSize(750, 1050)


def test_a_small_picture_is_cut_to_shape_but_never_blown_up(tmp_path: Path) -> None:
    kept = art.keep(picture(tmp_path / "a.png", 400, 300), "cover")
    assert QImage(str(kept)).size() == QSize(400, 133)


@pytest.mark.parametrize(("make", "reason"), [
    (lambda p: p.write_text("<svg xmlns='http://www.w3.org/2000/svg'/>"), "not a PNG"),
    (lambda p: picture(p, kind="bmp"), "not a PNG"),
    (lambda p: p.write_bytes(b""), "not a PNG"),
    (lambda p: p.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\0" * 500), "broken"),
    (lambda p: p.write_bytes(picture(p, kind="png").read_bytes()[:200]), "broken"),
    (lambda p: picture(p, 63, 500, kind="png"), "smaller than"),
    (lambda p: p.mkdir(), "not a file"),
    (lambda p: os.mkfifo(p), "not a file"),
    (lambda _p: None, "cannot be read"),
], ids=["svg", "bmp", "empty", "junk", "cut", "tiny", "folder", "pipe", "gone"])
def test_what_is_not_a_good_picture_is_refused(tmp_path: Path, qapp: Any, make: Any,
                                               reason: str) -> None:
    path = tmp_path / "picture"
    make(path)
    with pytest.raises(PictureError, match=reason):
        art.keep(path, "yours")
    assert list(art.art_dir().glob("*")) == []


def test_size_limits_hold_before_anything_is_decoded(
        tmp_path: Path, qapp: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    path = picture(tmp_path / "a.png", 400, 300)
    monkeypatch.setattr(art, "MAX_PIXELS", 400 * 300 - 1)
    monkeypatch.setattr(art.QImageReader, "read", lambda _self: pytest.fail("decoded"))
    with pytest.raises(PictureError, match="megapixels"):
        art.keep(path, "yours")
    monkeypatch.setattr(art, "MAX_BYTES", path.stat().st_size - 1)
    with pytest.raises(PictureError, match="larger than"):
        art.keep(path, "yours")


def test_a_refused_picture_changes_nothing_and_says_why(
        gallery: ArtController, qtbot: Any, tmp_path: Path) -> None:
    choose(gallery, qtbot, "yours", picture(tmp_path / "good.png"))
    before = shown(gallery, "yours")
    (tmp_path / "bad.png").write_text("no")
    choose(gallery, qtbot, "yours", tmp_path / "bad.png")
    assert "not a PNG" in gallery.problem
    assert shown(gallery, "yours") == before
    gallery.choose("yours", QUrl("https://example.org/a.png"))
    assert "on this computer" in gallery.problem
    gallery.choose("back", QUrl.fromLocalFile(str(tmp_path / "good.png")))
    assert gallery.owned == ["yours"]


@pytest.mark.parametrize("spoil", [Path.unlink, lambda path: path.write_bytes(b"broken")])
def test_a_copy_that_goes_or_breaks_gives_way_to_the_decks_picture(
        gallery: ArtController, qtbot: Any, tmp_path: Path, spoil: Any) -> None:
    choose(gallery, qtbot, "cover", picture(tmp_path / "a.png"))
    [kept] = gallery.pictures["cover"]
    spoil(Path(kept.toLocalFile()))
    gallery.failed("cover", QUrl("file:///another.webp"))
    assert gallery.pictures["cover"] == [kept]
    gallery.failed("cover", kept)
    assert shown(gallery, "cover") == list(DECKS[gallery.deck].pictures["cover"])
    assert gallery.owned == []


def test_a_copy_deleted_while_the_app_was_closed_is_no_trouble(
        worker: Worker, qtbot: Any, tmp_path: Path) -> None:
    choose(started(worker), qtbot, "cover", picture(tmp_path / "a.png"))
    shutil.rmtree(art.art_dir())
    again = started(worker)
    assert again.cover == "default"
    assert shown(again, "cover") == list(DECKS[again.deck].pictures["cover"])


def test_own_pictures_lie_on_any_deck_and_survive_a_change_and_a_restart(
        gallery: ArtController, worker: Worker, qtbot: Any, tmp_path: Path) -> None:
    choose(gallery, qtbot, "package", picture(tmp_path / "a.png"))
    choose(gallery, qtbot, "cover", picture(tmp_path / "a.png"))
    mine = shown(gallery, "package"), shown(gallery, "cover")
    for deck in DECKS.values():
        gallery.choices.setDeck(deck.id)
        assert gallery.deck == deck.id
        assert (shown(gallery, "package"), shown(gallery, "cover")) == mine
        assert shown(gallery, "yours") == list(deck.pictures["yours"])
    again = started(worker)
    assert again.deck == gallery.deck
    assert (shown(again, "package"), shown(again, "cover")) == mine


def test_resetting_one_picture_and_then_all(
        gallery: ArtController, qtbot: Any, tmp_path: Path) -> None:
    for slot in ("cover", "yours", "generated"):
        choose(gallery, qtbot, slot, picture(tmp_path / "a.png"))
    gallery.reset("yours")
    assert gallery.owned == ["cover", "generated"]
    assert gallery.cover == "own"
    gallery.resetAll()
    assert gallery.owned == []
    assert gallery.cover == "default"
    assert list(art.art_dir().glob("*")) == []


def test_the_cover_can_be_the_decks_the_users_or_none(
        gallery: ArtController, qtbot: Any, tmp_path: Path) -> None:
    deck = DECKS[gallery.deck]
    assert gallery.coverInks["ground"] == deck.colours(deck.cover).ground
    gallery.choices.setCover("none")
    assert (gallery.cover, gallery.pictures["cover"], gallery.coverInks) == ("none", [], {})
    for colour, tone in (("#ffffff", "light"), ("#101010", "dark")):
        choose(gallery, qtbot, "cover", picture(tmp_path / "a.png", colour=colour))
        assert gallery.cover == "own"
        assert gallery.coverInks["ground"] == deck.colours(tone).ground


@pytest.mark.parametrize("deck", ["../../etc", "Ink", "a" * 65])
def test_a_strange_deck_in_the_settings_is_not_followed(deck: str) -> None:
    with pytest.raises(ValueError, match="choices"):
        settings.Settings(deck=deck).validated()
