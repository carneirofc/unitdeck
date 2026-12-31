"""One generic list model: rows are frozen records, roles are the record's fields.

Role names are the QML ``required property`` names of the delegates, so adding a field to
a record is the whole change. Rows are matched by ``key``: only rows that came, went or moved
get a new delegate, and only rows that changed are repainted. The other delegates stay alive,
with their animations, and the view stays where it was scrolled. Creating a delegate costs
more than everything else here put together, so the model never resets.
"""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, fields
from typing import Any

from PySide6.QtCore import (
    QAbstractListModel,
    QByteArray,
    QModelIndex,
    QObject,
    QPersistentModelIndex,
    Qt,
    Signal,
    Slot,
)

from unitdeck.qt.props import qt_property

ROOT = QModelIndex()
FIRST_ROLE = Qt.ItemDataRole.UserRole + 1


@dataclass(frozen=True, slots=True)
class ServiceRow:
    key: str  # "<scope>/<name>"
    name: str  # the unit name systemd knows
    title: str  # the name as people read it (unescaped)
    description: str
    scope: str  # system | user
    scopeText: str
    status: str  # running | exited | failed | starting | stopping | ... | inactive
    statusText: str
    tone: str  # neutral | accent | good | warn | bad, see ToneBadge.qml
    fileState: str  # enabled | disabled | static | masked | ...
    fileStateText: str
    origin: str  # custom | vendor | generated | transient | missing
    originText: str
    suit: str
    face: int
    since: str  # "since 21:03", or ""
    pinned: bool = False
    busy: bool = False  # an action on it is running
    canStart: bool = False
    canStop: bool = False
    canRestart: bool = False
    canReload: bool = False
    canEnable: bool = False
    canDisable: bool = False
    canMask: bool = False
    canUnmask: bool = False
    canResetFailed: bool = False


@dataclass(frozen=True, slots=True)
class LineRow:
    key: str
    text: str
    time: str = ""
    source: str = ""
    tone: str = "neutral"


@dataclass(frozen=True, slots=True)
class FactRow:
    key: str
    label: str
    value: str


def in_order(positions: Sequence[int]) -> set[int]:
    """The members of the longest increasing subsequence: the rows that can stay put while the
    others move around them."""
    tails: list[int] = []  # the smallest end of an increasing run of each length
    before: dict[int, int] = {}
    for position in positions:
        length = bisect_left(tails, position)
        before[position] = tails[length - 1] if length else -1
        tails[length:length + 1] = [position]
    kept: set[int] = set()
    last = tails[-1] if tails else -1
    while last >= 0:
        kept.add(last)
        last = before[last]
    return kept


def runs(positions: Iterable[int]) -> Iterator[tuple[int, int]]:
    """Ascending positions as (first, last) ranges of neighbours."""
    first = last = -1
    for position in positions:
        if position != last + 1 or first < 0:
            if first >= 0:
                yield first, last
            first = position
        last = position
    if first >= 0:
        yield first, last


# Beyond this many separate ranges, a view takes longer to follow the edits than to be told
# that every row went and others came (its delegates are reused either way).
MAX_RANGES = 100


class RecordsModel(QAbstractListModel):
    countChanged = Signal()

    def __init__(self, record: type, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._names = [f.name for f in fields(record)]
        self._roles = {name: FIRST_ROLE + i for i, name in enumerate(self._names)}
        self._rows: list[Any] = []

    def rowCount(self, parent: QModelIndex | QPersistentModelIndex = ROOT) -> int:
        return 0 if parent.isValid() else len(self._rows)

    def roleNames(self) -> dict[int, QByteArray]:
        return {role: QByteArray(name.encode()) for name, role in self._roles.items()}

    def data(self, index: QModelIndex | QPersistentModelIndex,
             role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or not 0 <= index.row() < len(self._rows):
            return None
        if role == Qt.ItemDataRole.DisplayRole:
            role = FIRST_ROLE + 1
        position = role - FIRST_ROLE
        if not 0 <= position < len(self._names):
            return None
        return getattr(self._rows[index.row()], self._names[position])

    def rows(self) -> list[Any]:
        return list(self._rows)

    def set_rows(self, rows: Sequence[Any]) -> None:
        rows = list(rows)
        keys = [r.key for r in rows]
        old_keys = [r.key for r in self._rows]
        if keys != old_keys:
            self._rearrange(old_keys, keys, rows)
        for position, (old, new) in enumerate(zip(self._rows, rows, strict=True)):
            if old is not new and old != new:
                self._rows[position] = new
                index = self.index(position)
                changed = [self._roles[n] for n in self._names
                           if getattr(old, n) != getattr(new, n)]
                self.dataChanged.emit(index, index, changed)

    def _rearrange(self, old_keys: list[str], keys: list[str], rows: list[Any]) -> None:
        """Remove and insert rows until the keys are ``keys``. A row that moved is removed and
        inserted again."""
        where = {key: position for position, key in enumerate(old_keys)}
        stay = in_order([where[key] for key in keys if key in where])
        gone = list(runs(p for p in range(len(old_keys)) if p not in stay))
        come = list(runs(p for p, key in enumerate(keys) if where.get(key, -1) not in stay))
        if len(gone) + len(come) > MAX_RANGES:
            gone = [(0, len(old_keys) - 1)] if old_keys else []
            come = [(0, len(keys) - 1)] if keys else []
        count = len(old_keys)
        for first, last in reversed(gone):
            self.beginRemoveRows(ROOT, first, last)
            del self._rows[first:last + 1]
            self.endRemoveRows()
        for first, last in come:
            self.beginInsertRows(ROOT, first, last)
            self._rows[first:first] = rows[first:last + 1]
            self.endInsertRows()
        if len(self._rows) != count:
            self.countChanged.emit()

    def append(self, rows: Sequence[Any], limit: int) -> None:
        """Add at the end, dropping the oldest rows beyond ``limit`` (logs)."""
        count = len(self._rows)
        if len(rows) >= limit:  # they replace everything: a view need not see the rest
            rows = rows[-limit:]
            if self._rows:
                self.beginRemoveRows(ROOT, 0, count - 1)
                self._rows.clear()
                self.endRemoveRows()
        if rows:
            start = len(self._rows)
            self.beginInsertRows(ROOT, start, start + len(rows) - 1)
            self._rows.extend(rows)
            self.endInsertRows()
        extra = len(self._rows) - limit
        if extra > 0:
            self.beginRemoveRows(ROOT, 0, extra - 1)
            del self._rows[:extra]
            self.endRemoveRows()
        if len(self._rows) != count:
            self.countChanged.emit()

    def clear(self) -> None:
        self.set_rows([])

    @Slot(int, result=str)
    def keyAt(self, position: int) -> str:
        return self._rows[position].key if 0 <= position < len(self._rows) else ""

    def _count(self) -> int:
        return len(self._rows)

    count = qt_property(_count, int, notify=countChanged)
