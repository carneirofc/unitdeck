"""The list model: whatever changes, a view is told exactly what, and never that all did."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

import pytest
from PySide6.QtTest import QAbstractItemModelTester

from servicesmanager.qt.models import MAX_RANGES, RecordsModel, in_order


@dataclass(frozen=True)
class Row:
    key: str
    text: str = ""


def rows(keys: str, text: str = "") -> list[Row]:
    return [Row(key, text) for key in keys]


@pytest.fixture
def model(qapp: Any) -> RecordsModel:
    model = RecordsModel(Row)
    model.tester = QAbstractItemModelTester(
        model, QAbstractItemModelTester.FailureReportingMode.Fatal)
    model.modelReset.connect(lambda: pytest.fail("the model was reset"))
    return model


def edits(model: RecordsModel) -> list[tuple[str, int, int]]:
    seen: list[tuple[str, int, int]] = []
    model.rowsInserted.connect(lambda _p, first, last: seen.append(("+", first, last)))
    model.rowsRemoved.connect(lambda _p, first, last: seen.append(("-", first, last)))
    model.dataChanged.connect(lambda a, b: seen.append(("=", a.row(), b.row())))
    return seen


def test_the_rows_that_stay_put_are_as_many_as_can() -> None:
    assert in_order([]) == set()
    assert in_order([1, 2, 3, 0]) == {1, 2, 3}
    assert in_order([3, 0, 1, 2]) == {0, 1, 2}


def test_only_what_changed_is_announced(model: RecordsModel) -> None:
    model.set_rows(rows("abcdef"))
    seen = edits(model)
    model.set_rows(rows("abcdef"))
    assert seen == []
    model.set_rows(rows("eabcdf"))  # one row moved up
    assert seen == [("-", 4, 4), ("+", 0, 0)]
    seen.clear()
    model.set_rows([*rows("eabc"), Row("d", "new"), Row("f")])
    assert seen == [("=", 4, 4)]


def test_any_rows_can_become_any_others(model: RecordsModel) -> None:
    pick = random.Random(7)
    everything = [str(n) for n in range(3 * MAX_RANGES)]
    for _ in range(200):
        keys = pick.sample(everything, pick.choice([0, 3, 40, len(everything)]))
        if pick.random() < 0.5:
            keys.sort()
        wanted = [Row(key, pick.choice("xy")) for key in keys]
        model.set_rows(wanted)
        assert model.rows() == wanted and model.count == len(wanted)


def test_a_log_keeps_the_newest_lines(model: RecordsModel) -> None:
    counts: list[int] = []
    model.countChanged.connect(lambda: counts.append(model.count))
    model.append(rows("abc"), 4)
    model.append(rows("def"), 4)
    assert [r.key for r in model.rows()] == list("cdef")
    model.append(rows("ghijklm"), 4)
    assert [r.key for r in model.rows()] == list("jklm")
    assert counts == [3, 4]
