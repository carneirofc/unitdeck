"""The services controller without a window: refreshing, polling, and what they cost."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator, Sequence
from typing import Any

import pytest

from tests.fakes import FakeSystemd
from unitdeck.core.systemd import Completed, Systemd
from unitdeck.qt.controller import AppController
from unitdeck.qt.worker import Worker


class Flaky(FakeSystemd):
    """A pretend systemd whose answers can be held back or run out of time, per scope."""

    def __init__(self) -> None:
        super().__init__()
        self.stuck: set[str] = set()  # these scopes time out
        self.held: set[str] = set()  # these scopes, or commands, do not answer until released

    async def __call__(self, argv: Sequence[str], timeout: float) -> Completed:
        scope = "user" if "--user" in argv else "system"
        while self.held & {scope, *argv}:
            await asyncio.sleep(0.001)
        if scope in self.stuck:
            raise TimeoutError
        return await super().__call__(argv, timeout)


@pytest.fixture
def fake() -> Flaky:
    return Flaky()


@pytest.fixture
def controller(qapp: Any, fake: Flaky) -> Iterator[AppController]:
    worker = Worker()
    worker.start()
    controller = AppController(worker, Systemd(fake))
    yield controller
    controller.closing()
    worker.stop()


def start(controller: AppController, qtbot: Any) -> Any:
    """Started and quiet: the pins come from the database after the units, or before."""
    services = controller.services_ctl
    controller.start(None)
    services._poll.stop()  # tests poll by hand
    qtbot.waitUntil(lambda: services.loaded and not services.loading)
    pins_read: list[None] = []
    controller.store.then(
        lambda _store: controller._worker.serial(lambda: None).then(pins_read.append))
    qtbot.waitUntil(lambda: bool(pins_read))
    return services


def test_a_scope_that_times_out_leaves_the_other_one_working(
        controller: AppController, fake: Flaky, qtbot: Any) -> None:
    fake.stuck = {"system"}
    services = start(controller, qtbot)
    assert services.get("user/webapp.service") is not None
    assert services.errorText.startswith("System services: ")
    fake.find("user", "webapp.service").active = "active"
    services.poll()
    qtbot.waitUntil(lambda: services.get("user/webapp.service").is_active)


def test_polling_goes_on_after_a_refresh_that_broke(
        controller: AppController, fake: Flaky, qtbot: Any,
        monkeypatch: pytest.MonkeyPatch) -> None:
    services = start(controller, qtbot)

    async def broken(*_args: Any, **_more: Any) -> None:
        raise RuntimeError("unforeseen")

    with monkeypatch.context() as patch:
        patch.setattr(services._systemd, "snapshot", broken)
        services.refresh()
        qtbot.waitUntil(lambda: not services.loading)
    fake.find("user", "webapp.service").active = "active"
    services.poll()
    qtbot.waitUntil(lambda: services.get("user/webapp.service").is_active)


def test_one_scope_stuck_in_a_poll_does_not_hold_back_the_other(
        controller: AppController, fake: Flaky, qtbot: Any) -> None:
    services = start(controller, qtbot)
    fake.held = {"system"}
    try:
        for state in ("active", "inactive"):  # also the next poll, with the first still stuck
            fake.find("user", "webapp.service").active = state
            services.poll()
            qtbot.waitUntil(lambda s=state: services.get("user/webapp.service").active == s)
    finally:
        fake.held = set()


def test_the_first_units_show_before_everything_is_known(
        controller: AppController, fake: Flaky, qtbot: Any) -> None:
    services = controller.services_ctl
    problems: list[str] = []
    controller.problem.connect(problems.append)
    fake.held = {"list-unit-files"}
    controller.prefetch()  # before there is a window
    controller.start(None)
    qtbot.waitUntil(lambda: services.runningCount == 2)
    assert services.ready and services.loading and not services.loaded
    assert services.get("system/cups.service") is None  # not loaded by systemd: comes later
    fake.held = set()
    qtbot.waitUntil(lambda: services.loaded and not services.loading)
    assert services.get("system/cups.service") is not None and services.totalCount == 5
    assert problems == []  # a unit that had failed all along is no news
    assert sum("list-units" in argv for argv in fake.ran) == 2  # starting did not ask again


def test_a_later_refresh_never_shows_fewer_units_meanwhile(
        controller: AppController, fake: Flaky, qtbot: Any) -> None:
    services = start(controller, qtbot)
    totals: set[int] = set()
    services.changed.connect(lambda: totals.add(services.totalCount))
    services.refresh()
    qtbot.waitUntil(lambda: not services.loading)
    assert totals == {5}


def test_a_scope_that_answers_shows_without_waiting_for_the_other(
        controller: AppController, fake: Flaky, qtbot: Any) -> None:
    fake.held = {"system"}
    controller.start(None)
    services = controller.services_ctl
    qtbot.waitUntil(lambda: services.get("user/webapp.service") is not None)
    fake.held = set()
    qtbot.waitUntil(lambda: services.loaded)


def test_what_looking_after_the_services_costs(
        controller: AppController, fake: Flaky, qtbot: Any) -> None:
    """Budgets: programs started, and rebuilt lists, never time."""
    services = start(controller, qtbot)
    rebuilt: list[None] = []
    services.changed.connect(lambda: rebuilt.append(None))

    def cost(act: Any) -> tuple[int, int]:
        fake.ran.clear()
        rebuilt.clear()
        act()
        qtbot.waitUntil(lambda: not services._poll_jobs and not services.loading)
        return len(fake.ran), len(rebuilt)

    assert cost(services.poll) == (2, 0)  # nothing changed: one look per scope
    fake.find("user", "webapp.service").active = "active"
    assert cost(services.poll) == (3, 1)  # and one to read all that changed
    assert cost(services.refresh)[0] == 6
    services.put(services.get("user/webapp.service"))
    assert cost(lambda: None) == (0, 0)
