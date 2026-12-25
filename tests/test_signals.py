"""Changes told by systemd over D-Bus, on a private bus with a pretend manager."""

from __future__ import annotations

import shutil
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtDBus import QDBusConnection

from servicesmanager.core.systemd import Scope, Systemd
from servicesmanager.qt.controller import AppController
from servicesmanager.qt.worker import Worker
from tests.fakes import FakeSystemd

UNITS = "/org/freedesktop/systemd1/unit/"


class Manager:
    def __init__(self, address: str) -> None:
        self.process = subprocess.Popen(
            [sys.executable, str(Path(__file__).with_name("pretend_manager.py")), address],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        assert self.process.stdout.readline() == "ready\n"

    def tell(self, unit: str) -> None:
        self.process.stdin.write(UNITS + unit + "\n")
        self.process.stdin.flush()

    def stop(self) -> None:
        self.process.kill()
        self.process.wait()


@pytest.fixture
def address() -> Iterator[str]:
    if shutil.which("dbus-daemon") is None:
        pytest.skip("dbus-daemon is not installed")
    daemon = subprocess.Popen(["dbus-daemon", "--session", "--nofork", "--print-address"],
                              stdout=subprocess.PIPE, text=True)
    yield daemon.stdout.readline().strip()
    daemon.kill()
    daemon.wait()


@pytest.fixture
def manager(address: str) -> Iterator[Manager]:
    manager = Manager(address)
    yield manager
    manager.stop()


@pytest.fixture
def fake() -> FakeSystemd:
    return FakeSystemd()


@pytest.fixture
def controller(qapp: Any, address: str, fake: FakeSystemd) -> Iterator[AppController]:
    bus = QDBusConnection.connectToBus(address, "test")
    worker = Worker()
    worker.start()
    controller = AppController(worker, Systemd(fake), dict.fromkeys(Scope, bus))
    yield controller
    controller.closing()
    worker.stop()
    controller.deleteLater()
    QDBusConnection.disconnectFromBus("test")


def settled(controller: AppController, fake: FakeSystemd, qtbot: Any) -> Any:
    """Started, subscribed, and past the look that follows it."""
    services = controller.services_ctl
    controller.start(None)
    qtbot.waitUntil(lambda: services.loaded and len(services._live) == 2)
    qtbot.waitUntil(lambda: not services._look.isActive() and not services._poll_jobs)
    fake.ran.clear()
    return services


def test_a_signal_updates_a_service_and_silence_costs_nothing(
        controller: AppController, manager: Manager, fake: FakeSystemd, qtbot: Any) -> None:
    services = settled(controller, fake, qtbot)
    assert not services._poll.isActive()
    fake.find("user", "webapp.service").active = "active"
    manager.tell("backup_2etimer")  # not a service
    manager.tell("webapp_2eservice:Service")  # nothing the lists show
    qtbot.wait(300)
    assert fake.ran == []
    for _ in range(50):
        manager.tell("webapp_2eservice")
    qtbot.waitUntil(lambda: services.get("user/webapp.service").is_active)
    qtbot.wait(200)
    # Both scopes share this bus: a look at each and one read, or that twice, never 50 times.
    assert len(fake.ran) <= 5


def test_a_signal_during_a_look_leads_to_another_look(
        controller: AppController, manager: Manager, fake: FakeSystemd, qtbot: Any) -> None:
    services = settled(controller, fake, qtbot)
    services._poll_jobs[Scope.USER] = object()  # a look under way
    fake.find("user", "webapp.service").active = "active"
    manager.tell("webapp_2eservice")
    qtbot.waitUntil(lambda: any("list-units" in argv for argv in fake.ran))  # the other scope
    assert not services.get("user/webapp.service").is_active
    del services._poll_jobs[Scope.USER]
    qtbot.waitUntil(lambda: services.get("user/webapp.service").is_active)


def test_polling_takes_over_when_systemd_goes_and_stops_when_it_is_back(
        controller: AppController, manager: Manager, address: str, fake: FakeSystemd,
        qtbot: Any) -> None:
    services = settled(controller, fake, qtbot)
    manager.stop()
    qtbot.waitUntil(lambda: services._poll.isActive() and not services._live)
    again = Manager(address)
    try:
        qtbot.waitUntil(lambda: len(services._live) == 2 and not services._poll.isActive())
    finally:
        again.stop()


def test_without_a_manager_to_listen_to_polling_goes_on(
        controller: AppController, fake: FakeSystemd, qtbot: Any) -> None:
    controller.start(None)
    services = controller.services_ctl
    qtbot.waitUntil(lambda: services.loaded)
    qtbot.wait(100)
    assert services._poll.isActive() and not services._live
    fake.find("user", "webapp.service").active = "active"
    services._poll.setInterval(20)
    qtbot.waitUntil(lambda: services.get("user/webapp.service").is_active)
