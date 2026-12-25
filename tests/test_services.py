"""The services controller without a window: refreshing, polling, and what they cost."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator, Sequence
from typing import Any

import pytest

from servicesmanager.core.systemd import Completed, Systemd
from servicesmanager.qt.controller import AppController
from servicesmanager.qt.worker import Worker
from tests.fakes import FakeSystemd


class Flaky(FakeSystemd):
    """A pretend systemd whose answers can be held back or run out of time, per scope."""

    def __init__(self) -> None:
        super().__init__()
        self.stuck: set[str] = set()  # these scopes time out
        self.held: set[str] = set()  # these scopes do not answer until released

    async def __call__(self, argv: Sequence[str], timeout: float) -> Completed:
        scope = "user" if "--user" in argv else "system"
        while scope in self.held:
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
    services = controller.services_ctl
    controller.start(None)
    services._poll.stop()  # tests poll by hand
    qtbot.waitUntil(lambda: services.loaded and not services.loading)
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
