"""The app's database: SQLite in the data dir. Pinned units are the user's own list.

One connection, owned by the worker's serial lane (sqlite3 objects must stay on the thread
that created them). WAL lets readers in other processes (a CLI, a backup) work during
writes. Schema changes are numbered migrations tracked with PRAGMA user_version.
"""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path

MIGRATIONS = (
    """
    CREATE TABLE pinned_unit (
        key TEXT PRIMARY KEY,           -- "<scope>/<name>", e.g. "user/syncthing.service"
        pinned_at REAL NOT NULL
    )
    """,
    # Append new migrations; never edit a released one.
)


class Store:
    def __init__(self, path: Path) -> None:
        self._db = sqlite3.connect(path)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA foreign_keys=ON")
        self._migrate()

    def _migrate(self) -> None:
        (current,) = self._db.execute("PRAGMA user_version").fetchone()
        for number, script in enumerate(MIGRATIONS[current:], start=current + 1):
            with self._db:
                self._db.executescript(script)
                self._db.execute(f"PRAGMA user_version = {number}")

    def pin(self, key: str) -> None:
        with self._db:
            self._db.execute("INSERT OR IGNORE INTO pinned_unit(key, pinned_at) VALUES (?, ?)",
                             (key, time.time()))

    def unpin(self, key: str) -> None:
        with self._db:
            self._db.execute("DELETE FROM pinned_unit WHERE key = ?", (key,))

    def pinned(self) -> list[str]:
        rows = self._db.execute("SELECT key FROM pinned_unit ORDER BY pinned_at")
        return [key for (key,) in rows]

    def close(self) -> None:
        self._db.close()
