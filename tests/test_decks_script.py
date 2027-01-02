"""scripts/decks.sh: finished pictures are checked, and copied only when every one is good."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
from PySide6.QtGui import QImage

from unitdeck.core import decks

ROOT = Path(__file__).resolve().parent.parent
ART = ROOT / "src/unitdeck/data/art"
SHIPPED = ("sourcebook", "watercolour", "baroque", "grimdark")


@pytest.fixture
def finished(tmp_path: Path) -> Path:
    """Two decks as an artist hands them over: the pictures alone."""
    folder = tmp_path / "finished"
    for deck in SHIPPED[:2]:
        (folder / deck).mkdir(parents=True)
        for picture in (ART / deck).glob("*.webp"):
            shutil.copy(picture, folder / deck)
    return folder


@pytest.fixture
def art(tmp_path: Path) -> Path:
    """Where they go: decks with their deck.json and an old picture."""
    folder = tmp_path / "art"
    for deck in SHIPPED[:2]:
        (folder / deck).mkdir(parents=True)
        shutil.copy(ART / deck / "deck.json", folder / deck)
        (folder / deck / "suit-yours-3.webp").write_bytes(b"old")
    return folder


def run(*arguments: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([ROOT / "scripts/decks.sh", *arguments], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, check=False)


def names(folder: Path) -> set[str]:
    return {path.name for path in folder.iterdir()}


def test_the_decks_that_ship_are_the_four_painted_ones() -> None:
    assert tuple(decks.find()) == SHIPPED
    assert decks.pick(decks.find(), "ink").id == "sourcebook"


def test_good_pictures_replace_the_old_ones(finished: Path, art: Path) -> None:
    done = run("--into", art, finished)
    assert done.returncode == 0, done.stderr
    for deck in SHIPPED[:2]:
        assert names(art / deck) == names(finished / deck) | {"deck.json"}
        assert (art / deck / "cover.webp").read_bytes() == (ART / deck / "cover.webp").read_bytes()


def test_checking_copies_nothing(finished: Path, art: Path) -> None:
    assert run("--into", art, "--check", finished).returncode == 0
    assert names(art / "sourcebook") == {"deck.json", "suit-yours-3.webp"}


def spoil(picture: Path, how: str) -> None:
    data = picture.read_bytes()
    if how == "missing":
        picture.unlink()
    elif how == "name":
        (picture.parent / "suit-yours-4.webp").write_bytes(data)
    elif how == "size":
        QImage(700, 1050, QImage.Format.Format_RGB32).save(str(picture), "webp")
    elif how == "weight":
        picture.write_bytes(data + bytes(200 * 1024))
    elif how == "metadata":
        prompt = b"XMP " + (8).to_bytes(4, "little") + b"a prompt"
        picture.write_bytes(b"RIFF" + (len(data) - 8 + len(prompt)).to_bytes(4, "little")
                            + data[8:] + prompt)
    elif how == "cut":
        picture.write_bytes(data[:-100])
    elif how == "png":
        QImage(750, 1050, QImage.Format.Format_RGB32).save(str(picture), "png")
    elif how == "link":
        picture.rename(picture.parent.parent / "elsewhere.webp")
        picture.symlink_to(picture.parent.parent / "elsewhere.webp")


@pytest.mark.parametrize(("how", "says"), [
    ("missing", "suit-package.webp: missing"), ("name", "suit-yours-4.webp': not a picture"),
    ("size", "700x1050 instead of 750x1050"), ("weight", "over the 150 KB"),
    ("metadata", "holds metadata (XMP)"), ("cut", "cut short"), ("png", "not a WebP"),
    ("link", "not a plain file"),
])
def test_one_bad_picture_stops_them_all(finished: Path, art: Path, how: str, says: str) -> None:
    spoil(finished / "watercolour" / "suit-package.webp", how)
    done = run("--into", art, finished)
    assert done.returncode == 1
    assert says in done.stderr
    assert "watercolour/" in done.stderr
    assert names(art / "sourcebook") == {"deck.json", "suit-yours-3.webp"}


def test_a_deck_without_its_description_is_refused(finished: Path, art: Path) -> None:
    (finished / "watercolour").rename(finished / "collage")
    done = run("--into", art, finished)
    assert done.returncode == 1
    assert "collage/deck.json is missing" in done.stderr
