"""The real window, headless, against a pretend systemd: it loads without a single QML
warning, and behaves."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import (
    QCoreApplication,
    QMetaObject,
    QMimeData,
    QObject,
    QPoint,
    QPointF,
    QRectF,
    QSize,
    Qt,
    QUrl,
)
from PySide6.QtGui import (
    QDragEnterEvent,
    QDropEvent,
    QGuiApplication,
    QIcon,
    QImage,
    QWindow,
)
from PySide6.QtQml import (
    QQmlApplicationEngine,
    QQmlComponent,
    QQmlEngine,
    QQmlExpression,
)
from PySide6.QtQuick import QQuickItem
from PySide6.QtTest import QTest

from tests.fakes import FakeSystemd, FakeUnit
from unitdeck.app import QML_MAIN
from unitdeck.core import decks, paths
from unitdeck.core.systemd import Completed, Scope, Systemd, Unit
from unitdeck.qt import effects, i18n, style
from unitdeck.qt.controller import AppController
from unitdeck.qt.services import row_of
from unitdeck.qt.teardown import finish_creating
from unitdeck.qt.worker import Worker


@pytest.fixture(scope="session")
def kirigami(qapp: Any) -> None:
    """Skip, rather than fail, where Kirigami or kirigami-addons are not installed.

    Without an icon theme and a desktop, as in a build chroot, KIconThemes picks
    "breeze-internal" and warns that it is not found: hence the theme."""
    style.choose()
    QIcon.setThemeName("breeze")
    engine = QQmlEngine()
    style.dress(engine)
    component = QQmlComponent(engine)
    component.setData(b"import org.kde.kirigami\nimport org.kde.kirigamiaddons.formcard\n"
                      b"import QtQuick\nItem {}", QUrl())
    if component.isError():
        pytest.skip("Kirigami not available: " + component.errorString())


@pytest.fixture
def worker() -> Iterator[Worker]:
    worker = Worker()
    worker.start()
    yield worker
    worker.stop()


@pytest.fixture
def fake() -> FakeSystemd:
    return FakeSystemd()


@pytest.fixture
def window(kirigami: None, qtbot: Any, worker: Worker, fake: FakeSystemd,
           qt_warnings: list[str]) -> Iterator[Any]:
    controller = AppController(worker, Systemd(fake))
    engine = QQmlApplicationEngine()
    style.dress(engine)
    i18n.install(engine)
    engine.setInitialProperties({"app": controller})
    engine.load(QUrl.fromLocalFile(str(QML_MAIN)))
    assert engine.rootObjects(), qt_warnings
    root = engine.rootObjects()[0]
    controller.start(root)
    root.show()
    qtbot.waitExposed(root)
    qtbot.waitUntil(lambda: controller.services_ctl.loaded)
    root.controller = controller
    yield root
    root.close()
    finish_creating(root)
    controller.closing()
    del engine
    assert qt_warnings == []


def items(root: QObject) -> list[QQuickItem]:
    found: list[QQuickItem] = []
    pending = [root.contentItem() if hasattr(root, "contentItem") else root]
    while pending:
        item = pending.pop()
        found.append(item)
        pending.extend(item.childItems())
    return found


def by_name(root: QObject, name: str) -> QQuickItem:
    return next(i for i in items(root) if i.objectName() == name)


def many(count: int) -> list[FakeUnit]:
    return [FakeUnit(f"unit{i:03}.service", f"Unit {i}", "active" if i % 2 else "inactive",
                     "running" if i % 2 else "dead", "disabled",
                     f"/usr/lib/systemd/system/unit{i:03}.service") for i in range(count)]


def shown(view: QQuickItem) -> list[str]:
    """The keys of the cards or rows on screen, in reading order. The view is asked for them:
    its children also include the ones it put away to use again."""
    return json.loads(evaluate(view, """JSON.stringify(
        Array.from({ length: count }, (_, i) => itemAtIndex(i))
            .filter(item => item && item.y + item.height > contentY && item.y < contentY + height)
            .sort((a, b) => a.y - b.y || a.x - b.x).map(item => item.key))"""))


def evaluate(root: QObject, script: str) -> Any:
    """Read QML-only types (OverlayDrawer, PromptDialog, ...) through JS: PySide6 has no
    converter for them, and wrapping them in Python can even abort the process."""
    value, undefined = QQmlExpression(QQmlEngine.contextForObject(root), root, script).evaluate()
    assert not undefined, script
    return value


def test_a_window_closed_during_a_page_change_leaves_nothing_half_made(window: Any) -> None:
    """Destroying the engine with items half made crashed Qt: see finish_creating."""
    window.showPage("library")
    window.close()
    assert window.incubationController().incubatingObjectCount() > 0
    assert finish_creating(window) == 0


def test_the_dashboard_counts_and_lists_the_users_own_services(window: Any) -> None:
    services = window.controller.services_ctl
    assert window.property("currentPage") == "dashboard"
    # Transient units (apps the desktop launched) stay out unless asked for.
    assert services.totalCount == 5
    assert (services.runningCount, services.failedCount, services.customCount) == (2, 1, 3)
    assert [r.name for r in services.attention_rows.rows()] == ["backup.service"]
    assert [r.name for r in services.custom_rows.rows()] == [
        "backup.service", "syncthing.service", "webapp.service"]


@pytest.fixture
def a_silent_systemd(monkeypatch: pytest.MonkeyPatch) -> None:
    async def refuse(self: FakeSystemd, argv: Sequence[str], timeout: float) -> Completed:
        return Completed(1, "", "Failed to connect to bus")
    monkeypatch.setattr(FakeSystemd, "__call__", refuse)


def test_a_systemd_that_does_not_answer_is_no_good_news(a_silent_systemd: None,
                                                        window: Any, qtbot: Any) -> None:
    page = "pageStack.currentItem."
    qtbot.waitUntil(lambda: window.controller.services_ctl.errorText != "")
    assert evaluate(window, page + "news") == "systemd does not answer"
    assert by_name(window, "cover").property("tone") == "warn"


def test_the_library_filters_by_level_state_origin_and_search(window: Any, qtbot: Any) -> None:
    services = window.controller.services_ctl
    window.showPage("library")
    qtbot.waitUntil(lambda: window.property("currentPage") == "library")
    assert by_name(window, "grid").property("count") == 5
    services.setScopeFilter("user")
    assert {r.name for r in services.library_rows.rows()} == {"syncthing.service", "webapp.service"}
    services.setStateFilter("running")
    assert [r.name for r in services.library_rows.rows()] == ["syncthing.service"]
    services.clearFilters()
    services.setOriginFilter("vendor")
    assert {r.name for r in services.library_rows.rows()} == {"sshd.service", "cups.service"}
    services.clearFilters()
    services.setSearch("BACKUP")
    qtbot.waitUntil(lambda: services.library_rows.count == 1)


@pytest.mark.parametrize("compact", [False, True])
def test_the_library_shows_the_right_services_through_every_change(
        window: Any, qtbot: Any, fake: FakeSystemd, compact: bool) -> None:
    services = window.controller.services_ctl
    window.resize(QSize(1400, 900))
    fake.units["system"] = many(200)
    services.refresh()
    window.showPage("library")
    window.setProperty("compact", compact)
    view = by_name(window, "grid")
    qtbot.waitUntil(lambda: services.library_rows.count == 202)

    def right() -> bool:
        keys = [r.key for r in services.library_rows.rows()]
        on_screen = shown(view)
        return len(on_screen) > 5 and on_screen == keys[:len(on_screen)]

    qtbot.waitUntil(right)
    for change in (lambda: services.setStateFilter("inactive"),
                   lambda: services.setStateFilter("all"),
                   lambda: services.setSearch("unit 1"),
                   lambda: services.setSearch(""),
                   lambda: services.setScopeFilter("system")):
        change()
        qtbot.wait(20)
        qtbot.waitUntil(right)


def test_a_change_of_state_does_not_move_the_page_the_user_is_reading(
        window: Any, qtbot: Any, fake: FakeSystemd) -> None:
    services = window.controller.services_ctl
    window.resize(QSize(1400, 900))
    fake.units["system"] = many(200)
    services.refresh()
    window.showPage("library")
    grid = by_name(window, "grid")
    qtbot.waitUntil(lambda: services.library_rows.count == 202)
    qtbot.wait(20)
    grid.setProperty("contentY", 1200.0)
    qtbot.waitUntil(lambda: len(shown(grid)) > 5)
    fake.find("system", "unit150.service").active = "active"
    services.poll()
    qtbot.waitUntil(lambda: services.get("system/unit150.service").is_active)
    qtbot.wait(20)
    assert grid.property("contentY") == 1200.0


def test_a_press_never_acts_on_a_service_that_took_the_pressed_ones_place(
        window: Any, qtbot: Any, fake: FakeSystemd) -> None:
    services = window.controller.services_ctl
    window.resize(QSize(1400, 900))
    window.showPage("library")
    services.setScopeFilter("user")
    grid = by_name(window, "grid")
    qtbot.waitUntil(lambda: len(shown(grid)) == 2)
    qtbot.wait(500)  # the page's entrance
    card = next(i for i in items(grid) if i.property("key") == "user/webapp.service")
    assert not [i for i in items(card) if i.property("text") == "Start"]
    QTest.mouseMove(window, card.mapToScene(card.boundingRect().center()).toPoint())
    qtbot.waitUntil(lambda: any(i.property("text") == "Start" for i in items(card)))
    qtbot.wait(400)
    button = next(i for i in items(card) if i.property("text") == "Start")
    place = button.mapToScene(button.boundingRect().center()).toPoint()
    QTest.mousePress(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, place)
    assert button.property("pressed") is True
    services.setScopeFilter("system")
    qtbot.waitUntil(lambda: len(shown(grid)) == 3)
    assert not any(i.property("pressed") for i in items(grid))
    QTest.mouseRelease(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, place)
    qtbot.wait(50)
    assert not any(verb in argv for argv in fake.ran for verb in ("start", "stop", "restart"))


def test_starting_a_service_updates_it_and_says_so(window: Any, qtbot: Any,
                                                   fake: FakeSystemd) -> None:
    services = window.controller.services_ctl
    messages: list[str] = []
    window.controller.message.connect(messages.append)
    window.request("user/webapp.service", "start")  # user level: no confirmation
    qtbot.waitUntil(lambda: bool(messages))
    assert messages == ["Started webapp.service"]
    assert services.get("user/webapp.service").status == "running"
    assert ["systemctl", "--user", "--no-pager", "start", "--", "webapp.service"] in fake.ran


def test_stopping_a_system_service_asks_first(window: Any, qtbot: Any, fake: FakeSystemd) -> None:
    window.request("system/sshd.service", "stop")
    qtbot.waitUntil(lambda: evaluate(window, "confirm.opened") is True)
    assert not any("stop" in argv for argv in fake.ran)
    evaluate(window, "confirm.customFooterActions[0].trigger(), true")
    qtbot.waitUntil(lambda: window.controller.services_ctl.get("system/sshd.service").status
                    == "inactive")


def test_a_refused_action_is_reported_with_systemds_reason(window: Any, qtbot: Any,
                                                           fake: FakeSystemd) -> None:
    fake.fail["enable"] = "Access denied"
    problems: list[str] = []
    window.controller.problem.connect(problems.append)
    window.controller.services_ctl.act("system/cups.service", "enable")
    qtbot.waitUntil(lambda: bool(problems))
    assert problems == ["Could not enable cups.service: Access denied"]


def test_pins_show_on_the_dashboard_and_survive_a_restart(window: Any, qtbot: Any,
                                                          worker: Worker) -> None:
    services = window.controller.services_ctl
    services.togglePin("system/sshd.service")
    assert [r.name for r in services.pinned_rows.rows()] == ["sshd.service"]
    qtbot.waitUntil(lambda: by_name(window, "pinnedCards").property("visible") is True)
    store = window.controller.store.result(2)
    qtbot.waitUntil(lambda: worker.serial(store.pinned).result(2) == ["system/sshd.service"])


def test_a_service_that_fails_while_watched_is_reported(window: Any, qtbot: Any,
                                                        fake: FakeSystemd) -> None:
    problems: list[str] = []
    window.controller.problem.connect(problems.append)
    unit = fake.find("user", "syncthing.service")
    unit.active, unit.sub = "failed", "failed"
    window.controller.services_ctl.poll()
    qtbot.waitUntil(lambda: bool(problems))
    assert problems == ["syncthing.service failed (exit-code)"]


def test_the_unit_page_shows_facts_the_unit_file_and_opens_beside_the_list(
        window: Any, qtbot: Any) -> None:
    window.resize(QSize(1600, 900))
    window.showPage("library")
    window.openUnit("system/sshd.service")
    details = window.controller.details_ctl
    qtbot.waitUntil(lambda: bool(details.facts) and details.unitFile != "")
    def comes_from() -> str:
        return next(f["value"] for f in details.facts if f["label"] == "Comes from")

    qtbot.waitUntil(lambda: comes_from() == "Package (package openssh)")
    facts = {f["label"]: f["value"] for f in details.facts}
    assert facts["Command"] == "/usr/bin/sshd.service --serve"
    assert facts["Memory"] != ""
    assert evaluate(window, "pageStack.depth") == 2
    assert evaluate(window, "pageStack.currentItem.title") == "sshd.service"


def test_an_open_unit_page_only_touches_the_facts_that_changed(
        window: Any, qtbot: Any, fake: FakeSystemd) -> None:
    window.openUnit("system/sshd.service")
    details = window.controller.details_ctl
    qtbot.waitUntil(lambda: any("openssh" in f["value"] for f in details.facts))
    details._tick.stop()
    window.controller.services_ctl._poll.stop()
    qtbot.waitUntil(lambda: details._job is None and not window.controller.services_ctl._poll_jobs)
    seen: list[str] = []
    details.changed.connect(lambda: seen.append("page"))
    details.fact_rows.dataChanged.connect(lambda *_: seen.append("fact"))
    for signal in (details.fact_rows.rowsInserted, details.fact_rows.rowsRemoved,
                   details.fact_rows.modelReset):
        signal.connect(lambda *_: seen.append("rebuilt"))
    fake.ran.clear()
    details._reload_quietly()
    qtbot.waitUntil(lambda: details._job is None)
    assert seen == []
    assert [argv[2] for argv in fake.ran] == ["show"]  # and pacman is not asked again

    fake.find("system", "sshd.service").description = "Another name"
    details._reload_quietly()
    qtbot.waitUntil(lambda: details._job is None)
    assert seen.count("fact") == 1 and "rebuilt" not in seen


def journalctl(folder: Path, lines: int) -> None:
    """A stand-in that prints ``lines`` invented lines, then one more when told to."""
    text = "".join(f'{{"MESSAGE":"message {i}","PRIORITY":"6","__REALTIME_TIMESTAMP":"{i}"}}\n'
                   for i in range(lines + 1)).splitlines(keepends=True)
    (folder / "first").write_text("".join(text[:-1]))
    (folder / "next").write_text(text[-1])
    program = folder / "journalctl"
    program.write_text(f"#!/bin/sh\ncd '{folder}'\ncat first\n"
                       "while [ ! -e more ]; do sleep 0.01; done\ncat next\nexec sleep 60\n")
    program.chmod(0o755)


def test_a_long_log_only_creates_the_lines_on_screen_and_follows_its_end(
        window: Any, qtbot: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = tmp_path / "bin"
    folder.mkdir()
    journalctl(folder, 300)
    monkeypatch.setenv("PATH", str(folder), prepend=":")
    window.resize(QSize(1400, 900))
    window.openUnit("system/sshd.service")
    rows = window.controller.details_ctl.log_rows
    qtbot.waitUntil(lambda: rows.count == 300)
    log = by_name(window, "log")

    def lines() -> list[QQuickItem]:
        return [i for i in log.property("contentItem").childItems()
                if i.property("source") is not None and i.isVisible()]

    qtbot.wait(50)
    assert len(lines()) < 100  # the log's tab is not even open
    next(i for i in items(window) if i.property("text") == "Log").click()
    qtbot.waitUntil(lambda: log.property("atYEnd") and len(lines()) > 5)
    assert len(lines()) < 100
    assert max(int(i.property("text").split()[1]) for i in lines()) == 299
    (folder / "more").touch()
    qtbot.waitUntil(lambda: rows.rows()[-1].text == "message 300")
    assert rows.count == 300
    qtbot.waitUntil(lambda: log.property("atYEnd") and max(
        int(i.property("text").split()[1]) for i in lines()) == 300)


def test_right_clicking_a_text_copies_it(window: Any, qtbot: Any) -> None:
    window.openUnit("system/sshd.service")
    qtbot.waitUntil(lambda: bool(window.controller.details_ctl.facts))
    text = next(i for i in items(by_name(window, "overview"))
                if i.property("text") == "OpenSSH Daemon")
    evaluate(text, "menu.popupFor(this), true")
    qtbot.waitUntil(lambda: evaluate(text, "menu.opened") is True)
    assert evaluate(text, "menu.itemAt(0).enabled") is False  # nothing is selected yet
    evaluate(text, "menu.itemAt(1).triggered(), true")
    assert text.property("selectedText") == "OpenSSH Daemon"
    evaluate(text, "menu.itemAt(0).triggered(), true")
    assert QGuiApplication.clipboard().text() == "OpenSSH Daemon"


def test_the_drawer_collapses_when_the_window_narrows(window: Any, qtbot: Any) -> None:
    window.resize(QSize(1400, 800))
    qtbot.waitUntil(lambda: evaluate(window, "globalDrawer.collapsed") is False)
    window.resize(QSize(600, 800))
    qtbot.waitUntil(lambda: evaluate(window, "globalDrawer.collapsed") is True)


def test_the_sidebar_comes_back_after_the_window_was_narrow(window: Any, qtbot: Any) -> None:
    def sidebar(state: str) -> Any:
        return evaluate(window, f"globalDrawer.{state}")

    window.resize(QSize(1280, 800))
    qtbot.waitUntil(lambda: sidebar("visible") and not sidebar("collapsed"))
    window.resize(QSize(420, 800))
    qtbot.waitUntil(lambda: sidebar("modal") and not sidebar("visible"))
    window.resize(QSize(1280, 800))
    qtbot.waitUntil(lambda: sidebar("visible") and not sidebar("modal")
                    and not sidebar("collapsed"))
    window.resize(QSize(700, 800))
    qtbot.waitUntil(lambda: sidebar("visible") and sidebar("collapsed"))


def cards(root: QObject) -> list[QQuickItem]:
    return [i for i in items(root) if i.metaObject().className().startswith("ServiceCard_")
            and i.isVisible()]


def test_a_search_leaves_no_card_of_another_service_on_screen(
        window: Any, qtbot: Any, fake: FakeSystemd) -> None:
    services = window.controller.services_ctl
    window.resize(QSize(1400, 900))
    fake.units["system"] = many(60)
    services.refresh()
    window.showPage("library")
    grid = by_name(window, "grid")
    qtbot.waitUntil(lambda: services.library_rows.count == 62 and len(cards(grid)) > 8)
    services.setSearch("unit007")
    qtbot.waitUntil(lambda: services.library_rows.count == 1)
    qtbot.wait(100)
    assert [card.property("key") for card in cards(grid)] == ["system/unit007.service"]


def test_the_keyboard_reaches_dashboard_cards_and_escape_closes_a_service(
        window: Any, qtbot: Any) -> None:
    window.resize(QSize(1400, 900))
    qtbot.waitUntil(lambda: len(cards(window)) >= 3)
    card = next(c for c in cards(window) if c.property("key") == "user/webapp.service")
    assert card.property("activeFocusOnTab")
    card.forceActiveFocus(Qt.FocusReason.TabFocusReason)
    qtbot.keyClick(window, Qt.Key.Key_Return)
    qtbot.waitUntil(lambda: evaluate(window, "pageStack.depth") == 2)
    qtbot.waitUntil(lambda: window.activeFocusItem() is not None
                    and window.activeFocusItem().property("text") == "Overview")
    qtbot.keyClick(window, Qt.Key.Key_Escape)
    qtbot.waitUntil(lambda: evaluate(window, "pageStack.depth") == 1)


def test_an_open_service_gets_a_comfortable_width(window: Any, qtbot: Any) -> None:
    window.resize(QSize(1700, 900))
    window.showPage("library")
    evaluate(window, 'openUnit("user/syncthing.service"), true')
    qtbot.waitUntil(lambda: evaluate(
        window, "pageStack.get(1).width >= Kirigami.Units.gridUnit * 26"))
    for width in (1500, 1280, 1000, 800, 1000, 1700):
        window.resize(QSize(width, 900))
        qtbot.wait(400)
        qtbot.waitUntil(lambda: evaluate(
            window, "pageStack.columnView.contentX === 0"
                    " && pageStack.columnView.contentWidth === pageStack.columnView.width"))


def test_every_page_loads(window: Any, qtbot: Any) -> None:
    for name in ("library", "settings", "dashboard"):
        window.showPage(name)
        qtbot.waitUntil(lambda n=name: window.property("currentPage") == n)


def tiles(window: Any) -> list[QQuickItem]:
    return [i for i in items(window) if i.metaObject().className().startswith("ServiceTile")
            and i.isVisible() and i.width() > 0]


def test_one_switch_makes_both_pages_compact_and_is_remembered(window: Any, qtbot: Any) -> None:
    controller = window.controller
    assert window.property("compact") is False
    assert cards(window) and not tiles(window)
    evaluate(window, "pageStack.currentItem.actions[0].trigger(), true")
    qtbot.waitUntil(lambda: len(tiles(window)) == 4 and not cards(window))
    assert controller.loadState("libraryView", "grid") == "list"
    window.showPage("library")
    qtbot.waitUntil(lambda: len(tiles(window)) == 5)
    evaluate(window, "pageStack.currentItem.actions[1].trigger(), true")
    qtbot.waitUntil(lambda: len(cards(window)) == 5 and not tiles(window))
    assert controller.loadState("libraryView", "grid") == "grid"


@pytest.fixture
def compact_before(xdg: Path) -> None:
    """The library was left as a list, by this version or one before it."""
    from unitdeck.qt import settings
    settings.state_store().setValue("ui/libraryView", "list")


def test_the_compact_form_is_there_from_the_start(
        compact_before: None, window: Any, qtbot: Any) -> None:
    assert window.property("compact") is True
    qtbot.waitUntil(lambda: len(tiles(window)) == 4)


def test_a_compact_card_tells_the_state_in_words_and_with_a_sign(
        window: Any, qtbot: Any) -> None:
    window.setProperty("compact", True)
    window.controller.services_ctl.togglePin("system/sshd.service")
    qtbot.waitUntil(lambda: len(tiles(window)) == 5)
    seen = {}
    for tile in tiles(window):
        parts = [i for i in items(tile) if i.isVisible()]
        band = next(i for i in parts if i.metaObject().className().startswith("StateBand"))
        sign = next(i for i in parts if i.metaObject().className().startswith("StateSign"))
        assert band.property("text") == tile.property("statusText") != ""
        assert sign.property("tone") == tile.property("tone")
        seen[tile.property("key")] = [i.property("text") for i in parts]
    assert "sshd" in seen["system/sshd.service"]


def test_a_compact_card_shows_its_buttons_to_the_keyboard_too(window: Any, qtbot: Any) -> None:
    window.setProperty("compact", True)
    qtbot.wait(300)
    texts: list[str] = []
    for _ in range(30):
        QTest.keyClick(window, Qt.Key.Key_Tab)
        qtbot.wait(5)
        focused = window.activeFocusItem()
        texts.append(focused.property("title") or focused.property("text") or "")
    tile = texts.index("backup.service")
    assert "Start" in texts[tile + 1:tile + 4]
    assert "webapp.service" in texts


@pytest.mark.parametrize(("units", "gain"), [(72, 2.5), (42, 2.5), (22, 1.8)])
def test_compact_fits_many_more_services_and_keeps_inside_the_page(
        window: Any, qtbot: Any, fake: FakeSystemd, units: int, gain: float) -> None:
    """The window is so many grid units wide, and what fits is counted per height of the list:
    fonts change the size of a unit, and how much height the filters above leave."""
    fake.units["system"] = many(200)
    window.controller.services_ctl.refresh()
    window.resize(QSize(units * evaluate(window, "Kirigami.Units.gridUnit"), 860))
    window.showPage("library")
    grid = by_name(window, "grid")
    qtbot.waitUntil(lambda: grid.property("count") == 202)

    def per_height() -> float:
        return grid.property("columns") / grid.property("cellHeight")

    qtbot.waitUntil(lambda: len(shown(grid)) > 1)
    qtbot.wait(300)
    large, large_shown = per_height(), len(shown(grid))
    window.setProperty("compact", True)
    qtbot.waitUntil(lambda: len(shown(grid)) > large_shown)
    qtbot.wait(100)
    assert per_height() >= large * gain
    for tile in tiles(window):
        assert tile.x() + tile.width() <= grid.width()
        for part in items(tile):
            if part.isVisible() and part.property("text"):
                end = part.mapToItem(tile, part.width(), 0).x()
                assert end <= tile.width() + 1


def test_the_about_page_shows_the_logo_without_an_installation(window: Any) -> None:
    logo = window.controller.aboutData["programLogo"]
    assert logo == window.controller.iconSource
    assert QIcon.hasThemeIcon(logo) or Path(QUrl(logo).toLocalFile()).is_file()


def test_the_about_page_opens(window: Any, qtbot: Any, qt_warnings: list[str]) -> None:
    """ki18n 6.33 warns once per process, when kirigami-addons' AboutPage makes the first
    KI18nContext. Only this test forgives it: elsewhere the message would be about our code."""
    window.showAbout()
    qtbot.wait(50)
    from_ki18n = ("QObject::installEventFilter(): "
                  "Cannot filter events for objects in a different thread.")
    if from_ki18n in qt_warnings:
        qt_warnings.remove(from_ki18n)


@pytest.fixture
def pt_br(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Portuguese for one test: tr() keeps the last window's catalogs, so later tests need them
    replaced. The context itself stays, as Qt objects still refer to it."""
    import subprocess

    out = tmp_path / "locale" / "pt_BR" / "LC_MESSAGES" / "unitdeck.mo"
    out.parent.mkdir(parents=True)
    po = Path(__file__).resolve().parents[1] / "po" / "pt_BR.po"
    subprocess.run(["msgfmt", "-o", str(out), str(po)], check=True)
    monkeypatch.setattr(i18n, "DEV_LOCALEDIR", tmp_path / "locale")
    monkeypatch.setenv("LANGUAGE", "pt_BR")
    yield
    if i18n._context:
        i18n._context._c = i18n.Catalogs([], None)


def test_the_window_speaks_the_users_language(pt_br: None, window: Any) -> None:
    assert window.property("title") == "UnitDeck"
    assert evaluate(window, "globalDrawer.footerActions[1].text") == "Sobre o UnitDeck"
    assert evaluate(window, "pageStack.currentItem.title") == "Painel"
    assert evaluate(window, "globalDrawer.actions[1].text") == "Biblioteca"


def find(root: QObject, name: str) -> QQuickItem | None:
    return next((i for i in items(root) if i.objectName() == name), None)


def drawn(item: QQuickItem) -> list[str]:
    """The files of the art pictures an item shows, once they are loaded."""
    return [evaluate(i, "choices[0].toString()").rsplit("/", 1)[-1] for i in items(item)
            if i.metaObject().className().startswith("ArtPicture") and i.property("ready")]


def test_a_deck_is_chosen_in_the_settings_and_dresses_the_whole_window(
        window: Any, qtbot: Any) -> None:
    app = window.controller
    window.showPage("settings")
    ids = [deck["id"] for deck in app.art_ctl.decks]
    qtbot.waitUntil(lambda: find(window, f"deck-{ids[1]}") is not None)
    assert [find(window, f"deck-{each}").property("chosen") for each in ids[:2]] == [True, False]
    QMetaObject.invokeMethod(find(window, f"deck-{ids[1]}"), "click")
    assert app.settings_ctl.current.deck == ids[1]
    assert find(window, f"deck-{ids[1]}").property("chosen")
    tone = "dark" if QGuiApplication.palette().window().color().lightnessF() < 0.5 else "light"
    accent = decks.find()[ids[1]].colours(tone).accent
    chosen = find(window, f"deck-{ids[1]}")
    assert evaluate(chosen, "background.border.color.toString()") == accent
    window.showPage("dashboard")
    cover = by_name(window, "cover")
    qtbot.waitUntil(lambda: drawn(cover) == ["cover.webp"])
    assert cover.property("color").name() == app.art_ctl.hero["inks"]["ground"]


def test_a_service_keeps_its_picture_and_one_origin_shows_several(window: Any) -> None:
    services = window.controller.services_ctl
    faces = {row.name: row.face for row in services.library_rows.rows()}
    services.refresh()
    assert {row.name: row.face for row in services.library_rows.rows()} == faces
    suits = window.controller.art_ctl.pictures
    assert len(suits["yours"]) > 1
    assert len({row_face(f"x{i}.service") % len(suits["yours"]) for i in range(30)}) > 1


def row_face(name: str) -> int:
    return row_of(Unit(name=name, scope=Scope.USER), pinned=False, busy=False).face


def test_the_pictures_and_colours_are_reached_by_keyboard(window: Any, qtbot: Any) -> None:
    window.showPage("settings")
    qtbot.waitUntil(lambda: find(window, "resetAll") is not None)
    qtbot.wait(300)
    seen: set[str] = set()
    for _ in range(40):
        QTest.keyClick(window, Qt.Key.Key_Tab)
        item = window.activeFocusItem()
        while item is not None:
            seen.add(item.objectName())
            item = item.parentItem()
    assert {"deck-sourcebook", "deck-baroque", "colours", "showCover", "choose-cover",
            "choose-yours", "choose-package", "choose-generated", "choose-transient"} <= seen


def test_a_card_shows_its_buttons_to_the_keyboard_too(window: Any, qtbot: Any) -> None:
    qtbot.wait(300)
    texts: list[str] = []
    for _ in range(30):
        QTest.keyClick(window, Qt.Key.Key_Tab)
        qtbot.wait(5)
        focused = window.activeFocusItem()
        texts.append(focused.property("title") or focused.property("text") or "")
    card = texts.index("backup.service")
    assert "Start" in texts[card + 1:card + 4]


def test_no_animation_has_a_length_of_its_own() -> None:
    """Kirigami's durations are 1 when the user turns animations off; a number would stay."""
    for path in QML_MAIN.parent.rglob("*.qml"):
        assert not re.search(r"duration:\s*[1-9]", path.read_text()), path
        assert not re.search(r"Duration\s*(>|===?)\s*0", path.read_text()), f"{path}: it is 1"


@pytest.mark.parametrize("width", [1300, 760, 420])
def test_the_cards_of_the_dashboard_fill_its_width(window: Any, qtbot: Any, width: int) -> None:
    services = window.controller.services_ctl
    services.togglePin("system/sshd.service")
    window.resize(QSize(width, 800))
    qtbot.wait(400)
    cover = by_name(window, "cover")
    cards = [i for i in items(window) if i.metaObject().className().startswith("ServiceCard")
             and i.isVisible()]
    assert len(cards) >= 5
    hands: dict[str, list[tuple[int, float]]] = {}
    for card in cards:
        place = card.mapToItem(cover, 0, 0)
        title = card.parentItem().parentItem().property("title")
        hands.setdefault(title, []).append((round(place.y()), place.x() + card.width()))
    first_rows: dict[int, float] = {}
    for places in hands.values():
        top = min(y for y, _ in places)
        end = max(x for y, x in places if y == top)
        first_rows[top] = max(end, first_rows.get(top, 0))
    assert all(cover.width() - 16 <= end <= cover.width() + 1 for end in first_rows.values())


@pytest.mark.parametrize("deck", ["sourcebook", "watercolour", "baroque"])
def test_nothing_on_the_cover_ever_covers_the_face(window: Any, qtbot: Any, deck: str) -> None:
    """Either the whole face is in the picture, clear of the words and the buttons, or none of
    it is. At every width, with large and with compact cards."""
    window.controller.settings_ctl.setDeck(deck)
    poses = set()
    for form in ("grid", "list"):
        window.setProperty("compact", form == "list")
        for width in range(360, 1700, 67):
            window.resize(QSize(width, 800))
            qtbot.wait(20)
            cover = by_name(window, "cover")
            face = cover.property("portrait")
            pose = cover.property("pose")
            poses.add(pose)
            assert face.width() > 0
            picture = QRectF(0, 0, cover.width(), cover.height())
            for name in ("coverWords", "coverTools"):
                item = by_name(window, name)
                place = QRectF(item.x(), item.y(), item.width(), item.height())
                assert picture.adjusted(-1, -1, 1, 1).contains(place), (name, form, width)
                assert pose == "hidden" or not place.intersects(face), (name, form, width, pose)
            if pose == "hidden":
                assert face.left() >= cover.width() - cover.property("edge") - 1, (form, width)
            else:
                assert picture.adjusted(-1, -1, 1, 1).contains(face), (form, width, pose, face)
            counts = by_name(window, "coverCounts")
            end = counts.mapToItem(cover, 0, 0).x() + counts.implicitWidth()
            assert end <= cover.width() - cover.property("edge"), (form, width)
            heading, tools = by_name(window, "coverHeading"), by_name(window, "coverTools")
            title = heading.mapRectToItem(cover, QRectF(0, 0, heading.width(), heading.height()))
            buttons = QRectF(tools.x(), tools.y(), tools.width(), tools.height())
            assert not title.intersects(buttons), (form, width)
            if pose == "above":
                assert face.bottom() <= cover.property("chin") + 1, (form, width, face)
    assert {"beside", "above", "hidden"} <= poses


@pytest.fixture
def a_deck_of_old(xdg: Path) -> None:
    """The settings name a deck that is no longer there."""
    from unitdeck.qt import settings
    store = settings.SettingsController()
    store.setDeck("ink")


def test_a_deck_that_is_gone_gives_way_to_the_first_one(
        a_deck_of_old: None, window: Any, qtbot: Any) -> None:
    app = window.controller
    assert app.settings_ctl.current.deck == "ink"
    assert app.art_ctl.deck == "sourcebook"
    window.showPage("settings")
    qtbot.waitUntil(lambda: find(window, "deck-sourcebook") is not None)
    assert find(window, "deck-sourcebook").property("chosen")


SAVED_BY_0_1_0 = """[%General]
colours=unitdeck
cover={cover}
cover_focus=
deck={deck}
effects=full
journal_lines=300
refresh_seconds=3
show_transient=false
"""


@pytest.fixture
def saved(request: pytest.FixtureRequest, xdg: Path) -> None:
    deck, cover = request.param
    file = paths.config_file()
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(SAVED_BY_0_1_0.format(deck=deck, cover=cover))


@pytest.mark.parametrize(("saved", "deck"), [
    (("grimdark", "default"), "sourcebook"),
    (("baroque", "deck:grimdark"), "baroque"),
    (("grimdark", "deck:grimdark"), "sourcebook"),
], indirect=["saved"], ids=["deck", "cover", "both"])
def test_who_chose_grimdark_in_0_1_0_gets_the_default_without_a_word(
        caplog: pytest.LogCaptureFixture, saved: None, window: Any, qtbot: Any,
        deck: str) -> None:
    """Grimdark left after 0.1.0. That a QML warning fails too is the window fixture's doing."""
    app, shipped = window.controller, decks.find()[deck]
    assert app.settings_ctl.current.effects == "full"
    assert app.art_ctl.deck == deck
    assert app.art_ctl.cover == "default"
    assert app.art_ctl.hero["source"] == QUrl.fromLocalFile(str(shipped.pictures["cover"][0]))
    cover = by_name(window, "cover")
    assert cover.property("pose") != "plain"
    assert cover.property("color").name() == shipped.colours(shipped.cover).ground
    window.showPage("settings")
    qtbot.waitUntil(lambda: find(window, f"deck-{deck}") is not None)
    offered = {i.objectName(): i.property("chosen") for i in items(window)
               if i.objectName().startswith("deck-")}
    assert offered == {f"deck-{each}": each == deck for each in decks.find()}
    assert "deck-grimdark" not in offered
    assert "From the deck" in {i.property("text") for i in items(window)}
    evaluate(window, "changeCover('') ?? 0")
    qtbot.waitUntil(lambda: find(window, f"cover-{deck}") is not None)
    covers = {i.objectName() for i in items(window)
              if i.objectName().startswith("cover-") and i.property("chosen")}
    assert covers == {f"cover-{deck}"}
    assert app.art_ctl.problem == app.settings_ctl.problem == ""
    said = [*caplog.get_records("setup"), *caplog.get_records("call")]
    assert [record.getMessage() for record in said if record.levelname != "DEBUG"] == []


@pytest.mark.parametrize("deck", ["sourcebook", "watercolour", "baroque"])
@pytest.mark.parametrize("size", [(1100, 760), (1280, 860), (1600, 900), (1920, 1080)])
def test_the_whole_figure_shows_at_common_sizes(window: Any, qtbot: Any, deck: str,
                                                size: tuple[int, int]) -> None:
    """Horns, face and the cards she deals, with nothing of the page on top."""
    window.controller.settings_ctl.setDeck(deck)
    window.resize(QSize(*size))
    qtbot.wait(300)
    cover = by_name(window, "cover")
    face, figure = (window.controller.art_ctl.hero[key] for key in ("face", "figure"))
    shown = cover.property("portrait")
    scale = (shown.width() / (face[2] - face[0]), shown.height() / (face[3] - face[1]))
    whole = QRectF(shown.x() + (figure[0] - face[0]) * scale[0],
                   shown.y() + (figure[1] - face[1]) * scale[1],
                   (figure[2] - figure[0]) * scale[0], (figure[3] - figure[1]) * scale[1])
    assert cover.property("pose") == "beside"
    assert QRectF(-1, -1, cover.width() + 2, cover.height() + 2).contains(whole), whole
    for name in ("coverWords", "coverTools"):
        item = by_name(window, name)
        assert not QRectF(item.x(), item.y(), item.width(), item.height()).intersects(whole), name


def a_picture(folder: Path) -> QUrl:
    image = QImage(1500, 750, QImage.Format.Format_RGB32)
    image.fill(0x335577)
    path = folder / "mine.png"
    assert image.save(str(path))
    return QUrl.fromLocalFile(str(path))


def press(window: Any, name: str) -> None:
    QMetaObject.invokeMethod(by_name(window, name), "click")


def middle(item: QQuickItem) -> QPoint:
    return item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint()


def test_the_cover_offers_its_own_change_by_keyboard(window: Any, qtbot: Any) -> None:
    art, settings = window.controller.art_ctl, window.controller.settings_ctl
    qtbot.wait(300)
    for _ in range(20):
        QTest.keyClick(window, Qt.Key.Key_Tab)
        if window.activeFocusItem().objectName() == "changePicture":
            break
    QTest.keyClick(window, Qt.Key.Key_Space)
    qtbot.waitUntil(lambda: find(window, "cover-sourcebook") is not None)
    qtbot.waitUntil(lambda: window.activeFocusItem().objectName() == "cover-sourcebook")
    seen = set()
    for _ in range(12):
        QTest.keyClick(window, Qt.Key.Key_Tab)
        seen.add(window.activeFocusItem().objectName())
    assert {f"cover-{deck}" for deck in decks.find()} | {"cover-own", "cover-none"} <= seen
    press(window, "cover-baroque")
    assert settings.current.cover == "deck:baroque"
    assert "/baroque/" in art.hero["source"].toString()
    assert art.deck == "sourcebook"
    press(window, "cover-none")
    assert art.hero == {}
    assert by_name(window, "cover").property("pose") == "plain"
    press(window, "cover-sourcebook")
    assert settings.current.cover == "default"
    QTest.keyClick(window, Qt.Key.Key_Escape)
    qtbot.waitUntil(lambda: find(window, "cover-sourcebook") is None
                    or not by_name(window, "cover-sourcebook").isVisible())


def test_a_picture_dropped_on_the_cover_is_placed_by_keys_and_by_dragging(
        window: Any, qtbot: Any, tmp_path: Path) -> None:
    app = window.controller
    window.resize(QSize(1280, 860))
    qtbot.wait(300)
    data = QMimeData()
    data.setUrls([a_picture(tmp_path)])
    at = middle(by_name(window, "cover"))
    how = (Qt.DropAction.CopyAction, data, Qt.MouseButton.LeftButton,
           Qt.KeyboardModifier.NoModifier)
    QCoreApplication.sendEvent(window, QDragEnterEvent(at, *how))
    QCoreApplication.sendEvent(window, QDropEvent(QPointF(at), *how))
    qtbot.waitUntil(lambda: bool(app.art_ctl.draft))
    assert app.settings_ctl.current.cover == "default"
    editor = by_name(window, "focusEditor")
    qtbot.waitUntil(editor.hasActiveFocus)
    qtbot.wait(400)

    def place() -> tuple[float, float, float]:
        return tuple(editor.property(each) for each in ("fromLeft", "fromTop", "tall"))

    before = place()
    QTest.keyClick(window, Qt.Key.Key_Right)
    QTest.keyClick(window, Qt.Key.Key_Up)
    QTest.keyClick(window, Qt.Key.Key_Minus)
    after = place()
    assert after[0] > before[0]
    assert after[2] < before[2]
    frame = by_name(window, "focusFrame")
    held = middle(frame)
    QTest.mousePress(window, Qt.MouseButton.LeftButton, pos=held)
    QTest.mouseMove(window, held - QPoint(60, 0))
    QTest.mouseRelease(window, Qt.MouseButton.LeftButton, pos=held - QPoint(60, 0))
    assert place()[0] < after[0]
    for _ in range(60):
        QTest.keyClick(window, Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
    assert editor.property("fromLeft") + editor.property("wide") == pytest.approx(1)
    for _ in range(4):
        QTest.keyClick(window, Qt.Key.Key_Left, Qt.KeyboardModifier.ShiftModifier)
    chosen = place()
    evaluate(window, "coverChooser.item.customFooterActions"
                     ".find(each => each.objectName === 'useDraft').trigger() ?? 0")
    assert app.settings_ctl.current.cover == "own"
    assert app.art_ctl.hero["face"][:2] == pytest.approx(chosen[:2], abs=0.001)
    for width in (1000, 1280, 1600):
        window.resize(QSize(width, 860))
        qtbot.wait(100)
        cover, words = by_name(window, "cover"), by_name(window, "coverWords")
        face = cover.property("portrait")
        assert QRectF(-1, -1, cover.width() + 2, cover.height() + 2).contains(face)
        assert words.x() + words.width() <= face.left()
    window.showPage("settings")
    qtbot.waitUntil(lambda: find(window, "choose-cover") is not None)
    press(window, "choose-cover")
    qtbot.waitUntil(lambda: by_name(window, "cover-own").property("chosen"))


def test_the_covers_menu_and_chooser_are_built_when_they_are_opened(
        window: Any, qtbot: Any) -> None:
    assert not evaluate(window, "!!coverChooser.item")
    more = next(i for i in items(by_name(window, "coverTools"))
                if i.property("text") == "More Actions")
    assert not more.property("down")
    for _ in range(2):
        more.click()
        qtbot.waitUntil(lambda: more.property("down"))
        labels = {i.property("text") for i in items(window)}
        assert "Reload Unit Files" in labels
        QTest.keyClick(window, Qt.Key.Key_Escape)
        qtbot.waitUntil(lambda: not more.property("down"))
    evaluate(window, "changeCover('') ?? 0")
    assert evaluate(window, "coverChooser.item.visible")


def test_closing_the_chooser_forgets_a_picture_that_was_not_used(
        window: Any, qtbot: Any, tmp_path: Path) -> None:
    app = window.controller
    evaluate(window, f"changeCover('{a_picture(tmp_path).toString()}') ?? 0")
    qtbot.waitUntil(lambda: bool(app.art_ctl.draft))
    qtbot.wait(400)
    QTest.keyClick(window, Qt.Key.Key_Escape)
    qtbot.waitUntil(lambda: app.art_ctl.draft == {})
    assert app.settings_ctl.current.cover == "default"
    assert "/sourcebook/" in app.art_ctl.hero["source"].toString()


def test_a_dropped_file_that_is_no_picture_says_why(window: Any, qtbot: Any,
                                                    tmp_path: Path) -> None:
    notes = tmp_path / "notes.png"
    notes.write_text("not a picture")
    evaluate(window, f"changeCover('{QUrl.fromLocalFile(str(notes)).toString()}') ?? 0")
    qtbot.waitUntil(lambda: window.controller.art_ctl.problem != "")
    assert window.controller.art_ctl.draft == {}
    assert window.controller.settings_ctl.current.cover == "default"


@pytest.fixture
def a_graphics_card(monkeypatch: pytest.MonkeyPatch) -> None:
    """The tests draw without one; this lets the effects run all the same, without shaders."""
    monkeypatch.setattr(effects, "likely", lambda: True)
    monkeypatch.setattr(effects.Effects, "watch", lambda self, window: None)


def motion(window: Any) -> int:
    return evaluate(window, "Kit.Look.motion")


def light(window: Any) -> QQuickItem:
    return next(i for i in items(by_name(window, "cover"))
                if i.metaObject().className().startswith("CoverLight"))


def drifts(window: Any, qtbot: Any) -> bool:
    before = light(window).property("time")
    qtbot.wait(300)
    return light(window).property("time") > before


def test_without_a_graphics_card_nothing_moves(window: Any) -> None:
    assert window.controller.settings_ctl.current.effects == "full"
    assert motion(window) == 0
    assert evaluate(window, "pageStack.currentItem.dealt")
    assert not [i for i in items(window) if i.metaObject().className().startswith("CoverLight")]


def test_the_cover_drifts_only_with_full_effects(a_graphics_card: None, window: Any,
                                                 qtbot: Any) -> None:
    window.requestActivate()
    qtbot.waitUntil(window.isActive)
    settings = window.controller.settings_ctl
    qtbot.waitUntil(lambda: drifts(window, qtbot))
    settings.setEffects("subtle")
    assert motion(window) == 1
    assert not drifts(window, qtbot)
    settings.setEffects("off")
    assert motion(window) == 0


@pytest.fixture
def animations_off_in_plasma(xdg: Path) -> None:
    config = Path(os.environ["XDG_CONFIG_HOME"])
    config.mkdir(parents=True, exist_ok=True)
    (config / "kdeglobals").write_text("[KDE]\nAnimationDurationFactor=0\n")


def test_plasmas_animation_speed_at_zero_means_off(
        animations_off_in_plasma: None, a_graphics_card: None, window: Any) -> None:
    assert evaluate(window, "Kirigami.Units.longDuration") <= 1
    assert window.controller.effects_ctl.level == 2
    assert motion(window) == 0


@pytest.mark.parametrize("case", ["scrolled away", "another page", "not in use", "hidden"])
def test_the_cover_rests_when_nobody_sees_it(a_graphics_card: None, window: Any, qtbot: Any,
                                             case: str) -> None:
    window.requestActivate()
    window.resize(QSize(1000, 500))
    qtbot.waitUntil(window.isActive)
    qtbot.waitUntil(lambda: drifts(window, qtbot))
    other = QWindow()
    still = light(window)
    if case == "scrolled away":
        evaluate(window, "pageStack.currentItem.flickable.contentY = 420")
    elif case == "another page":
        window.showPage("library")
    elif case == "not in use":
        other.show()
        other.requestActivate()
        qtbot.waitUntil(lambda: not window.isActive())
    else:
        window.hide()
    qtbot.wait(50)
    before = still.property("time")
    qtbot.wait(300)
    assert still.property("time") == before
    if case == "scrolled away":
        evaluate(window, "pageStack.currentItem.flickable.contentY = 0")
        assert drifts(window, qtbot)


def moving(window: Any) -> set[str]:
    return {i.property("key") for i in items(window)
            if i.metaObject().className().startswith("ServiceCard") and i.property("moving")}


def test_the_cards_are_dealt_once_and_turn_over_when_a_service_fails(
        a_graphics_card: None, window: Any, qtbot: Any, fake: FakeSystemd) -> None:
    window.requestActivate()
    qtbot.waitUntil(window.isActive)
    page = "pageStack.currentItem."
    assert not evaluate(window, page + "dealt")
    qtbot.waitUntil(lambda: evaluate(window, page + "dealt"))
    services = window.controller.services_ctl
    services.refresh()
    qtbot.wait(100)
    assert evaluate(window, page + "table") >= 3
    assert not moving(window)
    window.controller.settings_ctl.setEffects("off")
    window.controller.settings_ctl.setEffects("full")
    assert evaluate(window, page + "dealt")

    def painting() -> float:
        card = next(i for i in items(by_name(window, "yourCards"))
                    if i.property("key") == "user/syncthing.service")
        return next(i for i in items(card)
                    if i.metaObject().className().startswith("ArtPicture")).rotation()

    assert painting() == 0
    unit = next(u for u in fake.units["user"] if u.name == "syncthing.service")
    unit.active, unit.sub = "failed", "failed"
    services.refresh()
    qtbot.waitUntil(lambda: "user/syncthing.service" in moving(window))
    assert painting() == 0
    qtbot.waitUntil(lambda: painting() == 180)
    qtbot.waitUntil(lambda: not moving(window))


def test_a_change_of_deck_fades_and_leaves_nothing_behind(
        a_graphics_card: None, window: Any, qtbot: Any) -> None:
    window.requestActivate()
    qtbot.waitUntil(window.isActive)
    cover = by_name(window, "cover")

    def stages() -> int:
        return sum(i.metaObject().className().startswith(("CoverStage", "Stage"))
                   for i in items(cover))

    qtbot.waitUntil(lambda: drawn(cover) == ["cover.webp"])
    assert stages() == 1
    window.controller.settings_ctl.setDeck("watercolour")
    assert stages() == 2
    qtbot.waitUntil(lambda: stages() == 1)
    assert by_name(window, "coverWords").opacity() == 1


def test_the_effects_are_chosen_in_the_settings(a_graphics_card: None, window: Any,
                                                qtbot: Any) -> None:
    window.showPage("settings")
    qtbot.waitUntil(lambda: find(window, "effects") is not None)
    box = by_name(window, "effects")
    assert box.property("currentIndex") == 0
    window.controller.settings_ctl.setEffects("subtle")
    assert box.property("currentIndex") == 1
    window.controller.effects_ctl.set_graphics(False)
    assert "graphics card" in box.property("description")
