"""The app icon: every size is there, and scripts/install.sh installs and removes them all."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QUrl
from PySide6.QtGui import QIcon, QImage

from unitdeck import APP_ID
from unitdeck.qt import desktop

ROOT = Path(__file__).resolve().parent.parent
SIZES = (16, 22, 24, 32, 48, 64, 128, 256, 512)
OLD = Path("icons/hicolor/scalable/apps") / f"{APP_ID}.svg"


def places(folder: Path) -> set[Path]:
    return {folder / f"{size}x{size}" / "apps" / f"{APP_ID}.png" for size in SIZES}


def test_every_size_exists_and_fills_its_square() -> None:
    assert set(desktop.BUNDLED_ICONS.rglob("*.*")) == places(desktop.BUNDLED_ICONS)
    for size in SIZES:
        image = QImage(str(desktop.BUNDLED_ICONS / f"{size}x{size}" / "apps" / f"{APP_ID}.png"))
        assert (image.width(), image.height()) == (size, size)
        assert image.hasAlphaChannel()
        rows = [y for y in range(size)
                if any(image.pixelColor(x, y).alpha() > 128 for x in range(0, size, 2))]
        assert rows[-1] - rows[0] + 1 >= size * 0.9
        assert not image.textKeys()


def test_the_bundled_icon_stands_in_when_none_is_installed(
        qapp: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(QIcon, "hasThemeIcon", lambda _name: False)
    monkeypatch.setattr(QIcon, "fromTheme", lambda _name, fallback: fallback)
    assert {size.width() for size in desktop.app_icon().availableSizes()} == set(SIZES)
    assert QImage(QUrl(desktop.app_icon_source()).toLocalFile()).width() == 256


@pytest.fixture
def user(tmp_path: Path) -> dict[str, str]:
    """A temporary home, with uv and pacman replaced: nothing is downloaded or asked."""
    tools = tmp_path / "tools"
    tools.mkdir()
    (tools / "pacman").write_text("#!/bin/sh\n")
    (tools / "uv").write_text("""#!/bin/sh
[ "$1" = venv ] || exit 0
for last; do :; done
mkdir -p "$last/bin"
ln -sf /usr/bin/python "$last/bin/python"
""")
    for tool in tools.iterdir():
        tool.chmod(0o755)
    return {"PATH": f"{tools}:/usr/bin", "HOME": str(tmp_path), "LANG": "C.UTF-8",
            "TMPDIR": str(tmp_path), "XDG_DATA_HOME": str(tmp_path / "share"),
            "XDG_CACHE_HOME": str(tmp_path / "cache"), "XDG_BIN_HOME": str(tmp_path / "bin")}


def install(user: dict[str, str], *options: str) -> None:
    done = subprocess.run([ROOT / "scripts/install.sh", *options], env=user, text=True,
                          capture_output=True, timeout=60)
    assert done.returncode == 0, done.stderr


@pytest.mark.skipif(not shutil.which("msgfmt") or not os.path.exists("/usr/bin/python"),
                    reason="needs gettext and the system Python")
def test_the_installer_puts_every_size_in_place_and_takes_them_away(user: dict[str, str]) -> None:
    share = Path(user["XDG_DATA_HOME"])
    other = share / "icons/hicolor/48x48/apps/other.png"
    other.parent.mkdir(parents=True)
    other.touch()
    (share / OLD).parent.mkdir(parents=True)
    (share / OLD).touch()
    install(user)
    assert set(share.rglob(f"{APP_ID}.png")) == places(share / "icons/hicolor")
    assert not (share / OLD).exists()
    (share / OLD).touch()
    install(user, "--uninstall")
    assert not [*share.rglob(f"{APP_ID}.*")]
    assert other.exists()
