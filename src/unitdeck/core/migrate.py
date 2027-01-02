"""UnitDeck was called Services Manager: bring that version's settings, window state and pins
along, once. A file UnitDeck already has always wins, and a failure never stops the start.

Logs stay where they are, and so does the environment ``scripts/install.sh`` made.
"""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

from platformdirs import user_config_path, user_data_path, user_state_path

from unitdeck import APP_NAME
from unitdeck.core import paths

OLD_NAME = "servicesmanager"
DONE = f"moved-from-{OLD_NAME}"

log = logging.getLogger(__name__)


def bring_old_data() -> None:
    config, state, data = user_config_path(), user_state_path(), user_data_path()
    moves: tuple[tuple[Path, Path, Callable[[Path, Path], None]], ...] = (
        (config / f"{OLD_NAME}rc", paths.config_file(), _move),
        (config / f"{OLD_NAME}.notifyrc", config / f"{APP_NAME}.notifyrc", _move),
        (state / OLD_NAME / "state.ini", state / APP_NAME / "state.ini", _move),
        (data / OLD_NAME / f"{OLD_NAME}.sqlite", data / APP_NAME / f"{APP_NAME}.sqlite",
         _move_database),
    )
    waiting = [move for move in moves if move[0].is_file()]
    if not waiting or (data / APP_NAME / DONE).exists():
        return
    failed = False
    for old, new, move in waiting:
        if new.exists():
            log.info("%s exists already: %s stays as it is", new, old)
            continue
        try:
            new.parent.mkdir(parents=True, exist_ok=True)
            move(old, new)
            log.info("moved %s to %s", old, new)
        except (OSError, sqlite3.Error) as error:
            failed = True
            log.warning("could not move %s to %s: %s", old, new, error)
    if not failed:
        (paths.data_dir() / DONE).touch()


def _move(old: Path, new: Path) -> None:
    old.rename(new)


def _move_database(old: Path, new: Path) -> None:
    """Through SQLite, as recent pins may still be in the write-ahead log next to the file."""
    part = new.with_name(f"{new.name}.part")
    part.unlink(missing_ok=True)
    try:
        with closing(sqlite3.connect(old)) as source, closing(sqlite3.connect(part)) as target:
            source.backup(target)
        part.rename(new)
    finally:
        part.unlink(missing_ok=True)
    for suffix in ("", "-wal", "-shm"):
        old.with_name(old.name + suffix).unlink(missing_ok=True)
