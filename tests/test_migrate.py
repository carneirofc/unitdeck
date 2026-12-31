"""Settings and pins of the version called Services Manager move to UnitDeck, once."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import QSettings

from unitdeck.core import migrate, paths
from unitdeck.core.store import Store
from unitdeck.qt import settings


def new_database() -> Path:
    return paths.data_dir() / "unitdeck.sqlite"


def pins(path: Path) -> list[str]:
    store = Store(path)
    try:
        return store.pinned()
    finally:
        store.close()


def pin(path: Path, *keys: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    store = Store(path)
    for key in keys:
        store.pin(key)
    store.close()


def refresh_every(seconds: int, file: Path) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    store = QSettings(str(file), QSettings.Format.IniFormat)
    settings.save(store, settings.Settings(refresh_seconds=seconds))


@pytest.fixture
def old(xdg: Path) -> Path:
    refresh_every(42, xdg / "config/servicesmanagerrc")
    (xdg / "config/servicesmanager.notifyrc").write_text("[Event/unitFailed]\nAction=Sound\n")
    (xdg / "state/servicesmanager").mkdir(parents=True)
    (xdg / "state/servicesmanager/state.ini").write_text("[ui]\npage=library\n")
    pin(xdg / "data/servicesmanager/servicesmanager.sqlite", "system/sshd.service",
        "user/webapp.service")
    return xdg


def test_settings_state_and_pins_follow_the_new_name(old: Path) -> None:
    migrate.bring_old_data()
    assert settings.load(settings.config_store()).refresh_seconds == 42
    assert settings.state_store().value("ui/page") == "library"
    assert pins(new_database()) == ["system/sshd.service", "user/webapp.service"]
    assert "Action=Sound" in (old / "config/unitdeck.notifyrc").read_text()
    assert not (old / "config/servicesmanagerrc").exists()
    assert not list((old / "data/servicesmanager").glob("*.sqlite*"))


def test_pins_still_in_the_write_ahead_log_come_along(old: Path) -> None:
    running = Store(old / "data/servicesmanager/servicesmanager.sqlite")
    running.pin("user/syncthing.service")
    migrate.bring_old_data()
    running.close()
    assert "user/syncthing.service" in pins(new_database())


def test_what_unitdeck_already_has_is_never_overwritten(old: Path) -> None:
    refresh_every(7, paths.config_file())
    pin(new_database(), "system/cups.service")
    migrate.bring_old_data()
    assert settings.load(settings.config_store()).refresh_seconds == 7
    assert pins(new_database()) == ["system/cups.service"]
    assert (old / "config/servicesmanagerrc").exists()
    assert (old / "data/servicesmanager/servicesmanager.sqlite").exists()
    assert settings.state_store().value("ui/page") == "library"


def test_old_data_comes_once_not_again_after_a_reset(old: Path) -> None:
    refresh_every(7, paths.config_file())
    migrate.bring_old_data()
    paths.config_file().unlink()
    migrate.bring_old_data()
    assert not paths.config_file().exists()


def test_a_broken_old_database_does_not_stop_the_start(old: Path) -> None:
    broken = old / "data/servicesmanager/servicesmanager.sqlite"
    broken.write_bytes(b"not a database" * 100)
    migrate.bring_old_data()
    assert settings.load(settings.config_store()).refresh_seconds == 42
    assert broken.exists()
    assert pins(new_database()) == []


def test_a_first_start_without_old_data_leaves_nothing_behind(xdg: Path) -> None:
    migrate.bring_old_data()
    assert not any(xdg.iterdir())
