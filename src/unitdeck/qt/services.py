"""The services of both scopes, as the dashboard and the library show them.

A full snapshot (every installed and loaded unit with its properties) is taken at start (the
loaded units first, as systemd answers for those at once),
on Refresh and after daemon-reload; in between, a cheap poll of the loaded units' states
finds what changed and re-reads only those units. It runs when systemd signals a change (see
signals.py), or every few seconds where it does not. Actions run on the worker; system-level
ones make systemd ask polkit, so the desktop's authentication dialog appears by itself.
"""

from __future__ import annotations

import asyncio
import logging
import time
import zlib
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from typing import Any, Protocol

from PySide6.QtCore import QDate, QDateTime, QLocale, QObject, QTimer, Signal, Slot

from unitdeck.core.store import Store
from unitdeck.core.systemd import (
    Origin,
    Scope,
    Snapshot,
    Systemd,
    Unit,
    Verb,
    changed_names,
    display_name,
    merge,
    split_key,
    unit_key,
)
from unitdeck.qt.i18n import tr
from unitdeck.qt.models import RecordsModel, ServiceRow
from unitdeck.qt.props import qt_property
from unitdeck.qt.settings import SettingsController
from unitdeck.qt.worker import CANCELLED, Pending, Worker

log = logging.getLogger(__name__)

SETTLE_MS = 100  # after a signal: the others of the same change follow at once
LOOK_GAP_MS = 1000  # between two looks that signals ask for
SAFETY_MS = 60_000
STATE_FILTERS = ("all", "running", "failed", "inactive", "enabled", "disabled")
SCOPE_FILTERS = ("all", "system", "user")
ORIGIN_FILTERS = ("all", "custom", "vendor", "generated", "transient")
HIDDEN_ORIGINS = frozenset({Origin.TRANSIENT, Origin.MISSING})
TONES = {"running": "good", "exited": "accent", "failed": "bad", "starting": "warn",
         "stopping": "warn", "reloading": "warn", "restarting": "warn", "inactive": "neutral"}


class Host(Protocol):
    def notify(self, text: str) -> None: ...
    def notify_error(self, text: str) -> None: ...
    def notify_desktop(self, event: str, title: str, text: str, *,
                       failed: bool = False) -> None: ...


# Only the text asked for is translated: every row has several of these.
STATUS_TEXTS = {
    "running": lambda: tr("Running"), "exited": lambda: tr("Done"),
    "failed": lambda: tr("Failed"), "starting": lambda: tr("Starting"),
    "stopping": lambda: tr("Stopping"), "reloading": lambda: tr("Reloading"),
    "restarting": lambda: tr("Restarting"), "inactive": lambda: tr("Inactive"),
}
FILE_STATE_TEXTS = {
    "enabled": lambda: tr("Enabled"), "enabled-runtime": lambda: tr("Enabled (runtime)"),
    "disabled": lambda: tr("Disabled"), "static": lambda: tr("Static"),
    "masked": lambda: tr("Masked"), "masked-runtime": lambda: tr("Masked (runtime)"),
    "generated": lambda: tr("Generated"), "transient": lambda: tr("Transient"),
    "indirect": lambda: tr("Indirect"), "alias": lambda: tr("Alias"),
    "linked": lambda: tr("Linked"), "linked-runtime": lambda: tr("Linked (runtime)"),
    "bad": lambda: tr("Invalid"), "": lambda: tr("No unit file"),
}
ORIGIN_TEXTS = {
    Origin.CUSTOM: lambda: tr("Yours"), Origin.VENDOR: lambda: tr("Package"),
    Origin.GENERATED: lambda: tr("Generated"), Origin.TRANSIENT: lambda: tr("Transient"),
    Origin.MISSING: lambda: tr("Missing"),
}


SUITS = {Origin.CUSTOM: "yours", Origin.VENDOR: "package", Origin.GENERATED: "generated",
         Origin.TRANSIENT: "transient", Origin.MISSING: "missing"}


def status_text(status: str) -> str:
    return STATUS_TEXTS.get(status, lambda: status)()


def file_state_text(state: str) -> str:
    return FILE_STATE_TEXTS.get(state, lambda: state)()


def origin_text(origin: Origin) -> str:
    return ORIGIN_TEXTS[origin]()


def scope_text(scope: Scope) -> str:
    return tr("User") if scope is Scope.USER else tr("System")


def since_text(seconds: int) -> str:
    if seconds <= 0:
        return ""
    moment = QDateTime.fromSecsSinceEpoch(seconds)
    if moment.date() == QDateTime.currentDateTime().date():
        when = QLocale().toString(moment.time(), QLocale.FormatType.ShortFormat)
    else:
        when = QLocale().toString(moment, QLocale.FormatType.ShortFormat)
    return tr("since %1", when)


def row_of(unit: Unit, *, pinned: bool, busy: bool) -> ServiceRow:
    status = unit.status
    return ServiceRow(
        key=unit.key, name=unit.name, title=display_name(unit.name),
        description=unit.description or display_name(unit.name),
        scope=unit.scope.value, scopeText=scope_text(unit.scope),
        status=status, statusText=status_text(status), tone=TONES.get(status, "neutral"),
        fileState=unit.file_state, fileStateText=file_state_text(unit.file_state),
        origin=unit.origin.value, originText=origin_text(unit.origin),
        suit=SUITS[unit.origin], face=zlib.crc32(unit.name.encode()) >> 1,
        since=since_text(unit.since) if unit.status != "inactive" else "",
        pinned=pinned, busy=busy,
        canStart=unit.can(Verb.START), canStop=unit.can(Verb.STOP),
        canRestart=unit.can(Verb.RESTART), canReload=unit.can(Verb.RELOAD),
        canEnable=unit.can(Verb.ENABLE), canDisable=unit.can(Verb.DISABLE),
        canMask=unit.can(Verb.MASK) and not unit.is_masked, canUnmask=unit.can(Verb.UNMASK),
        canResetFailed=unit.can(Verb.RESET_FAILED),
    )


def matches(unit: Unit, *, scope: str, state: str, origin: str) -> bool:
    if scope != "all" and unit.scope.value != scope:
        return False
    if origin != "all" and unit.origin.value != origin:
        return False
    if state == "running" and not unit.is_active:
        return False
    if state == "failed" and not unit.is_failed:
        return False
    if state == "inactive" and (unit.is_active or unit.is_failed):
        return False
    if state == "enabled" and not unit.is_enabled:
        return False
    if state == "disabled" and unit.file_state != "disabled":
        return False
    return True


@dataclass(slots=True)
class Entry:
    """A unit with everything derived from it, worked out once per change of the unit and not
    on every rebuild of the lists."""

    unit: Unit
    order: tuple[bool, bool, str, str]
    text: str  # what the search looks in
    row: ServiceRow
    day: int  # the row says "since 21:03" or "since <date>" as seen on this day


def entry_of(unit: Unit, *, pinned: bool, busy: bool, day: int) -> Entry:
    row = row_of(unit, pinned=pinned, busy=busy)
    return Entry(
        unit=unit, row=row, day=day,
        # Failed first (they need attention), then running, then by name.
        order=(not unit.is_failed, not unit.is_active, unit.name.casefold(), unit.scope.value),
        text="\n".join((unit.name, row.title, unit.description)).casefold())


def done_text(verb: Verb, name: str) -> str:
    return {
        Verb.START: tr("Started %1", name), Verb.STOP: tr("Stopped %1", name),
        Verb.RESTART: tr("Restarted %1", name), Verb.RELOAD: tr("Reloaded %1", name),
        Verb.ENABLE: tr("Enabled %1: it starts on its own from now on", name),
        Verb.DISABLE: tr("Disabled %1: it no longer starts on its own", name),
        Verb.MASK: tr("Masked %1: it cannot be started until unmasked", name),
        Verb.UNMASK: tr("Unmasked %1", name),
        Verb.RESET_FAILED: tr("Cleared the failure of %1", name),
    }[verb]


def failed_text(verb: Verb, name: str, reason: str) -> str:
    action = {
        Verb.START: tr("Could not start %1", name),
        Verb.STOP: tr("Could not stop %1", name),
        Verb.RESTART: tr("Could not restart %1", name),
        Verb.RELOAD: tr("Could not reload %1", name),
        Verb.ENABLE: tr("Could not enable %1", name),
        Verb.DISABLE: tr("Could not disable %1", name),
        Verb.MASK: tr("Could not mask %1", name),
        Verb.UNMASK: tr("Could not unmask %1", name),
        Verb.RESET_FAILED: tr("Could not clear the failure of %1", name),
    }[verb]
    return tr("%1: %2", action, reason)


class ServicesController(QObject):
    changed = Signal()  # counts, loading state, errors
    filtersChanged = Signal()
    unitChanged = Signal(str)  # a unit's key: its state was re-read

    def __init__(self, worker: Worker, systemd: Systemd, store: Pending[Store],
                 settings: SettingsController, host: Host, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._worker = worker
        self._systemd = systemd
        self._store = store
        self._settings = settings
        self._host = host
        self._units: dict[Scope, dict[str, Unit]] = {scope: {} for scope in Scope}
        self._errors: dict[Scope, str] = {scope: "" for scope in Scope}
        self._entries: dict[str, Entry] = {}
        self._pinned: frozenset[str] = frozenset()  # as of the last rebuild, like the day
        self._day = 0
        self._visible: list[Entry] = []  # in display order, before the library's filters
        self._counts = dict.fromkeys(
            ("total", "running", "failed", "enabled", "custom", "user", "system"), 0)
        self._pins: list[str] = []
        self._busy: set[str] = set()
        self._loading = 0
        self._loaded = False
        self._prefetched = False
        self._refresh_job: Pending[Any] | None = None
        self._poll_jobs: dict[Scope, Pending[Any]] = {}
        self._search = ""
        self._scope = "all"
        self._state = "all"
        self._origin = "all"
        self.library_rows = RecordsModel(ServiceRow, self)
        self.pinned_rows = RecordsModel(ServiceRow, self)
        self.attention_rows = RecordsModel(ServiceRow, self)
        self.custom_rows = RecordsModel(ServiceRow, self)
        self._poll = QTimer(self, interval=settings.current.refresh_seconds * 1000)
        self._poll.timeout.connect(self._poll_silent)
        # A scope whose systemd tells about changes is only looked at when it does, and once in
        # a while in case a signal was lost.
        self._live: set[Scope] = set()
        self._signalled: set[Scope] = set()
        self._looked = 0.0
        self._look = QTimer(self, singleShot=True)
        self._look.timeout.connect(self._look_signalled)
        self._safety = QTimer(self, interval=SAFETY_MS)
        self._safety.timeout.connect(self.poll)
        self._typing = QTimer(self, singleShot=True, interval=0)  # keys typed in one go: once
        self._typing.timeout.connect(self._filter)
        settings.changed.connect(self._settings_changed)

    # --- lifecycle ------------------------------------------------------------------------

    def prefetch(self) -> None:
        """Ask for the pins and the units: before the window loads, so that they are there when
        it is. Results wait for the event loop."""
        if self._prefetched:
            return
        self._prefetched = True
        self._store.then(lambda store: self._worker.serial(store.pinned).then(self._set_pins),
                         error=lambda text: log.error("database: %s", text))
        self.refresh()

    def start(self) -> None:
        self.prefetch()
        self._poll.start()
        self._safety.start()

    def closing(self) -> None:
        for timer in (self._poll, self._safety, self._look):
            timer.stop()
        if self._refresh_job is not None:
            self._refresh_job.cancel()
        self._cancel_polls()

    def _settings_changed(self) -> None:
        self._poll.setInterval(self._settings.current.refresh_seconds * 1000)
        self._rebuild()

    def _set_pins(self, pins: list[str]) -> None:
        self._pins = pins
        self._rebuild()

    # --- reading units --------------------------------------------------------------------

    @Slot()
    def refresh(self) -> None:
        """Re-read every unit of both scopes. A newer refresh replaces a running one."""
        if self._refresh_job is not None:
            self._refresh_job.cancel()
        self._cancel_polls()
        systemd = self._systemd

        def arrived(snapshot: Snapshot) -> None:
            if self._refresh_job is job:  # else a newer refresh is on its way
                self._take(snapshot)

        def tell(snapshot: Snapshot) -> None:
            self._worker.post(lambda: arrived(snapshot))

        # Later on, showing the loaded units alone would drop the others for a moment.
        early = None if self._loaded else tell

        async def read(scope: Scope) -> None:
            tell(await systemd.snapshot(scope, early))

        async def both() -> None:
            systemd.forget_packages()
            await asyncio.gather(*(read(scope) for scope in Scope))

        self._busy_more()
        job = self._worker.run(both)
        self._refresh_job = job
        job.then(lambda _none: self._refreshed(job), error=self._quiet_error,
                 finally_=lambda: self._refresh_ended(job))

    def _refreshed(self, job: Pending[Any]) -> None:
        if self._refresh_job is job:
            self._loaded = True

    def _refresh_ended(self, job: Pending[Any]) -> None:
        if self._refresh_job is job:  # it failed: polling goes on with what is known
            self._refresh_job = None
        self._busy_less()

    def _take(self, snapshot: Snapshot) -> None:
        """Every unit of one scope, or at first the loaded ones."""
        scope, old = snapshot.scope, self._units[snapshot.scope]
        if snapshot.error:
            log.warning("%s units: %s", scope, snapshot.error)
        fresh = {unit.name: unit for unit in snapshot.units}
        changed = [unit.key for name, unit in fresh.items() if old.get(name) != unit]
        self._watch_failures(old, fresh.values())
        self._units[scope] = fresh
        self._errors[scope] = snapshot.error
        self._rebuild()
        for key in changed:
            self.unitChanged.emit(key)

    @Slot()
    def poll(self) -> None:
        """Find the units whose state changed since the last look and re-read only them. Each
        scope on its own: one that does not answer never holds back the other."""
        if self._refresh_job is not None or not self._loaded:
            return
        for scope in Scope:
            # Without units, this scope failed to load: the next refresh retries it.
            if scope not in self._poll_jobs and self._units[scope]:
                self._poll_scope(scope)

    def _poll_silent(self) -> None:
        """The regular poll: only the scopes whose systemd does not tell."""
        if self._refresh_job is None and self._loaded:
            for scope in Scope:
                if (scope not in self._live and scope not in self._poll_jobs
                        and self._units[scope]):
                    self._poll_scope(scope)

    def set_live(self, scope: Scope, live: bool) -> None:
        """Whether this scope's systemd tells about changes from now on."""
        (self._live.add if live else self._live.discard)(scope)
        if len(self._live) == len(Scope):
            self._poll.stop()  # nothing left for it to do: no wake-ups
        elif not self._poll.isActive():
            self._poll.start()
        self.signalled(scope)  # what happened before

    def signalled(self, scope: Scope) -> None:
        """systemd says that a service of this scope changed. Signals come in bursts, and a
        service that keeps restarting never stops sending them: one look serves many."""
        self._signalled.add(scope)
        if not self._look.isActive():
            since = (time.monotonic() - self._looked) * 1000
            self._look.start(max(SETTLE_MS, round(LOOK_GAP_MS - since)))

    def _look_signalled(self) -> None:
        self._looked = time.monotonic()
        waiting, self._signalled = self._signalled, set()
        for scope in waiting:
            if self._refresh_job is not None or not self._loaded or scope in self._poll_jobs:
                self.signalled(scope)  # that look may have come too early to see it
            elif self._units[scope]:
                self._poll_scope(scope)

    def _poll_scope(self, scope: Scope) -> None:
        systemd = self._systemd
        known = self._units[scope]  # replaced, never changed in place: safe on the worker

        async def changes() -> list[Unit]:
            names = changed_names(known, await systemd.states(scope))
            return await systemd.show(scope, sorted(names)) if names else []

        job = self._worker.run(changes)
        self._poll_jobs[scope] = job
        job.then(lambda units: self._polled(job, scope, units), error=self._quiet_error,
                 finally_=lambda: self._poll_ended(job, scope))

    def _cancel_polls(self) -> None:
        for job in self._poll_jobs.values():
            job.cancel()
        self._poll_jobs.clear()

    def _poll_ended(self, job: Pending[Any], scope: Scope) -> None:
        if self._poll_jobs.get(scope) is job:
            del self._poll_jobs[scope]

    def _polled(self, job: Pending[Any], scope: Scope, units: list[Unit]) -> None:
        if self._poll_jobs.get(scope) is job and self._refresh_job is None:
            self._apply({scope: units})

    def _apply(self, found: dict[Scope, list[Unit]]) -> None:
        news = {scope: fresh for scope, units in found.items()
                if (fresh := [u for u in units if self._units[scope].get(u.name) != u])}
        shown = False
        for scope, units in news.items():
            self._watch_failures(self._units[scope], units)
            self._units[scope] = merge(self._units[scope], units)
            for unit in units:
                before = self._entries.get(unit.key)
                shown |= before is None or self._entry(unit).row is not before.row
        if shown:  # else only what the lists do not tell: memory, CPU time
            self._rebuild()
        for units in news.values():
            for unit in units:
                self.unitChanged.emit(unit.key)

    def _watch_failures(self, old: dict[str, Unit], fresh: Iterable[Unit]) -> None:
        """A pinned unit, or one of the user's own, that just failed: tell the user, also
        when the window is in the background."""
        if not self._loaded:
            return
        for unit in fresh:
            before = old.get(unit.name)
            if before is None or before.is_failed or not unit.is_failed:
                continue
            if unit.key in self._pins or unit.origin is Origin.CUSTOM:
                text = tr("%1 failed (%2)", unit.name, unit.result)
                self._host.notify_error(text)
                self._host.notify_desktop("unitFailed", tr("Service failed"), text)

    def _quiet_error(self, text: str) -> None:
        if text != CANCELLED:
            self._host.notify_error(text)

    def _busy_more(self) -> None:
        self._loading += 1
        self.changed.emit()

    def _busy_less(self) -> None:
        self._loading -= 1
        self.changed.emit()

    def get(self, key: str) -> Unit | None:
        try:
            scope, name = split_key(key)
        except ValueError:
            return None
        return self._units[scope].get(name)

    def put(self, unit: Unit) -> None:
        """A unit re-read elsewhere (the detail page): keep one truth."""
        self._apply({unit.scope: [unit]})

    @Slot(str, result="QVariantMap")
    def rowFor(self, key: str) -> dict[str, Any]:
        """One unit's row as a JS object: a snapshot for a context menu or a dialog."""
        unit = self.get(key)
        if unit is None:
            return {}
        return asdict(row_of(unit, pinned=self.is_pinned(key), busy=self.is_busy(key)))

    def is_pinned(self, key: str) -> bool:
        return key in self._pins

    def is_busy(self, key: str) -> bool:
        return key in self._busy

    # --- rows -----------------------------------------------------------------------------

    def _entry(self, unit: Unit) -> Entry:
        """The unit's entry, made again only when the unit, its pin, its action or the day
        changed. A row that reads the same stays the same object."""
        key, day = unit_key(unit.scope, unit.name), self._day
        pinned, busy = key in self._pinned, key in self._busy
        entry = self._entries.get(key)
        if entry is not None:
            row = entry.row
            if row.pinned is pinned and row.busy is busy and entry.day == day and (
                    entry.unit is unit or entry.unit == unit):
                return entry
        fresh = entry_of(unit, pinned=pinned, busy=busy, day=day)
        if entry is not None and entry.row == fresh.row:
            fresh.row = entry.row
        self._entries[key] = fresh
        return fresh

    def _rebuild(self) -> None:
        """Every list and count, after units, pins, actions or settings changed."""
        self._day = QDate.currentDate().toJulianDay()
        self._pinned = frozenset(self._pins)
        hidden = frozenset() if self._settings.current.show_transient else HIDDEN_ORIGINS
        entries = [self._entry(u) for units in self._units.values() for u in units.values()]
        self._entries = {e.row.key: e for e in entries}  # forgets units that are gone
        self._visible = visible = sorted((e for e in entries if e.unit.origin not in hidden),
                                         key=lambda e: e.order)
        failed = [e.row for e in visible if e.unit.is_failed]
        custom = [e.row for e in visible if e.unit.origin is Origin.CUSTOM]
        user = sum(e.unit.scope is Scope.USER for e in visible)
        self._counts = {
            "total": len(visible), "failed": len(failed), "custom": len(custom),
            "running": sum(e.unit.is_active for e in visible),
            "enabled": sum(e.unit.is_enabled for e in visible),
            "user": user, "system": len(visible) - user}
        self._filter()
        self.pinned_rows.set_rows([self._entries[k].row for k in self._pins if k in self._entries])
        self.attention_rows.set_rows(failed)
        self.custom_rows.set_rows(custom)
        self.changed.emit()

    def _filter(self) -> None:
        """The library: what the search and the filters leave of the visible units."""
        needle = self._search.casefold()
        scope, state, origin = self._scope, self._state, self._origin
        found = [e for e in self._visible if needle in e.text] if needle else self._visible
        if (scope, state, origin) != ("all",) * 3:
            found = [e for e in found
                     if matches(e.unit, scope=scope, state=state, origin=origin)]
        self.library_rows.set_rows([e.row for e in found])

    # --- actions --------------------------------------------------------------------------

    @Slot(str, str)
    def act(self, key: str, verb_name: str) -> None:
        """Start, stop, restart, reload, enable, disable, mask, unmask or reset-failed."""
        unit = self.get(key)
        try:
            verb = Verb(verb_name)
        except ValueError:
            log.error("unknown action %r", verb_name)
            return
        if unit is None or key in self._busy:
            return
        scope, name, systemd = unit.scope, unit.name, self._systemd
        self._busy.add(key)
        self._rebuild()
        self._worker.run(lambda: systemd.act(scope, verb, name)).then(
            lambda fresh: self._acted(verb, name, fresh),
            error=lambda text: self._act_failed(scope, verb, name, text),
            finally_=lambda: self._act_ended(key))

    def _acted(self, verb: Verb, name: str, fresh: Unit | None) -> None:
        if fresh is not None:
            self._apply({fresh.scope: [fresh]})
        self._host.notify(done_text(verb, name))

    def _act_failed(self, scope: Scope, verb: Verb, name: str, text: str) -> None:
        if text == CANCELLED:
            return
        self._host.notify_error(failed_text(verb, name, text))
        # The attempt may still have changed something (a unit that failed to start).
        systemd = self._systemd
        self._worker.run(lambda: systemd.show(scope, [name])).then(
            lambda units: self._apply({scope: units}), error=lambda _text: None)

    def _act_ended(self, key: str) -> None:
        self._busy.discard(key)
        self._rebuild()
        self.unitChanged.emit(key)

    @Slot(str)
    def daemonReload(self, scope_name: str) -> None:
        """Re-read unit files (after editing one), then everything."""
        scopes = list(Scope) if scope_name == "all" else [Scope(scope_name)]
        systemd = self._systemd

        async def reload() -> None:
            for scope in scopes:
                await systemd.daemon_reload(scope)

        self._busy_more()
        self._worker.run(reload).then(
            lambda _none: (self._host.notify(tr("Reloaded the unit files")), self.refresh()),
            error=self._quiet_error, finally_=self._busy_less)

    @Slot(str)
    def togglePin(self, key: str) -> None:
        pinned = key not in self._pins
        if pinned:
            self._pins.append(key)
        else:
            self._pins.remove(key)
        self._rebuild()
        self.unitChanged.emit(key)

        def save(store: Store) -> None:
            (store.pin if pinned else store.unpin)(key)

        self._store.then(lambda store: self._worker.serial(lambda: save(store)).then(
            error=self._host.notify_error))

    # --- filters --------------------------------------------------------------------------

    def _set_filter(self, attribute: str, value: str, allowed: tuple[str, ...]) -> None:
        if value not in allowed or getattr(self, attribute) == value:
            return
        setattr(self, attribute, value)
        self.filtersChanged.emit()
        self._filter()

    @Slot(str)
    def setSearch(self, text: str) -> None:
        if text != self._search:
            self._search = text
            self.filtersChanged.emit()
            self._typing.start()

    @Slot(str)
    def setScopeFilter(self, value: str) -> None:
        self._set_filter("_scope", value, SCOPE_FILTERS)

    @Slot(str)
    def setStateFilter(self, value: str) -> None:
        self._set_filter("_state", value, STATE_FILTERS)

    @Slot(str)
    def setOriginFilter(self, value: str) -> None:
        self._set_filter("_origin", value, ORIGIN_FILTERS)

    @Slot(str, str)
    def showOnly(self, state: str, origin: str) -> None:
        """From a dashboard tile: these units, nothing else filtered."""
        self._search, self._scope = "", "all"
        self._state = state if state in STATE_FILTERS else "all"
        self._origin = origin if origin in ORIGIN_FILTERS else "all"
        self.filtersChanged.emit()
        self._filter()

    @Slot()
    def clearFilters(self) -> None:
        self.showOnly("all", "all")

    def restore_filters(self, values: dict[str, str]) -> None:
        self._scope = values.get("scope", "all") if values.get("scope") in SCOPE_FILTERS else "all"
        self._state = values.get("state", "all") if values.get("state") in STATE_FILTERS else "all"
        origin = values.get("origin", "all")
        self._origin = origin if origin in ORIGIN_FILTERS else "all"
        self.filtersChanged.emit()

    def filters(self) -> dict[str, str]:
        return {"scope": self._scope, "state": self._state, "origin": self._origin}

    # --- properties -----------------------------------------------------------------------

    def _error_text(self) -> str:
        problems = [tr("System services: %1", e) if s is Scope.SYSTEM
                    else tr("User services: %1", e) for s, e in self._errors.items() if e]
        return "\n".join(problems)

    def _filtered(self) -> bool:
        return bool(self._search) or (self._scope, self._state, self._origin) != ("all",) * 3

    library = qt_property(lambda self: self.library_rows, QObject)
    pinned = qt_property(lambda self: self.pinned_rows, QObject)
    attention = qt_property(lambda self: self.attention_rows, QObject)
    custom = qt_property(lambda self: self.custom_rows, QObject)
    loading = qt_property(lambda self: self._loading > 0, bool, notify=changed)
    # ready: there is something to show; loaded: every unit has been read.
    ready = qt_property(lambda self: self._loaded or any(self._units.values()), bool,
                        notify=changed)
    loaded = qt_property(lambda self: self._loaded, bool, notify=changed)
    errorText = qt_property(_error_text, str, notify=changed)
    totalCount = qt_property(lambda self: self._counts["total"], int, notify=changed)
    runningCount = qt_property(lambda self: self._counts["running"], int, notify=changed)
    failedCount = qt_property(lambda self: self._counts["failed"], int, notify=changed)
    enabledCount = qt_property(lambda self: self._counts["enabled"], int, notify=changed)
    customCount = qt_property(lambda self: self._counts["custom"], int, notify=changed)
    userCount = qt_property(lambda self: self._counts["user"], int, notify=changed)
    systemCount = qt_property(lambda self: self._counts["system"], int, notify=changed)
    search = qt_property(lambda self: self._search, str, notify=filtersChanged)
    scopeFilter = qt_property(lambda self: self._scope, str, notify=filtersChanged)
    stateFilter = qt_property(lambda self: self._state, str, notify=filtersChanged)
    originFilter = qt_property(lambda self: self._origin, str, notify=filtersChanged)
    filtered = qt_property(_filtered, bool, notify=filtersChanged)

