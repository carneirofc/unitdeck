"""One generic list model: rows are frozen records, roles are the record's fields.

Role names are the QML ``required property`` names of the delegates, so adding a field to
a record is the whole change. Rows are matched by ``key``: a refresh that keeps the same
keys in the same order only repaints the rows that changed (delegates stay alive, their
animations keep running); anything else resets the model.
"""

from __future__ import annotations

from collections.abc import Sequence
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

from servicesmanager.qt.props import qt_property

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
    iconName: str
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


class RecordsModel(QAbstractListModel):
    countChanged = Signal()

    def __init__(self, record: type, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._names = [f.name for f in fields(record)]
        self._roles = {name: FIRST_ROLE + i for i, name in enumerate(self._names)}
        self._rows: list[Any] = []
        for signal in (self.modelReset, self.rowsInserted, self.rowsRemoved):
            signal.connect(self.countChanged)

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
        if [r.key for r in rows] != [r.key for r in self._rows]:
            self.beginResetModel()
            self._rows = rows
            self.endResetModel()
            return
        for position, (old, new) in enumerate(zip(self._rows, rows, strict=True)):
            if old != new:
                self._rows[position] = new
                index = self.index(position)
                changed = [self._roles[n] for n in self._names
                           if getattr(old, n) != getattr(new, n)]
                self.dataChanged.emit(index, index, changed)

    def append(self, rows: Sequence[Any], limit: int) -> None:
        """Add at the end, dropping the oldest rows beyond ``limit`` (logs)."""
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

    def clear(self) -> None:
        self.set_rows([])

    @Slot(int, result=str)
    def keyAt(self, position: int) -> str:
        return self._rows[position].key if 0 <= position < len(self._rows) else ""

    def _count(self) -> int:
        return len(self._rows)

    count = qt_property(_count, int, notify=countChanged)
