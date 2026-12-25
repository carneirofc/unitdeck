"""One unit, up close: what it is, where it comes from, its log (followed live), its file.

The journal streams through ``journalctl -f -o json`` in a QProcess (already asynchronous on
the GUI thread); lines arrive in bursts, so they are parsed and appended in batches.
Properties are re-read on the services poll interval while the page is open; the page is only
told when something in them changed.
"""

from __future__ import annotations

from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

from PySide6.QtCore import QDateTime, QLocale, QObject, QTimer, Signal, Slot

from servicesmanager.core.systemd import (
    Details,
    Origin,
    Systemd,
    journal_command,
    parse_journal_line,
    split_key,
)
from servicesmanager.qt import desktop
from servicesmanager.qt.commands import CommandRunner
from servicesmanager.qt.i18n import tr
from servicesmanager.qt.models import FactRow, LineRow, RecordsModel
from servicesmanager.qt.props import qt_property
from servicesmanager.qt.services import (
    Host,
    ServicesController,
    file_state_text,
    origin_text,
    row_of,
    scope_text,
    since_text,
    status_text,
)
from servicesmanager.qt.settings import SettingsController
from servicesmanager.qt.worker import CANCELLED, Pending, Worker

FLUSH_MS = 60  # journal lines arrive in bursts: append them in batches


def duration_text(nanoseconds: int) -> str:
    seconds = nanoseconds / 1e9
    if seconds < 1:
        return tr("%1 ms", round(nanoseconds / 1e6))
    if seconds < 60:
        return tr("%1 s", QLocale().toString(seconds, "f", 1))
    minutes, seconds = divmod(int(seconds), 60)
    if minutes < 60:
        return tr("%1 min %2 s", minutes, seconds)
    hours, minutes = divmod(minutes, 60)
    return tr("%1 h %2 min", hours, minutes)


def log_time(time_us: int) -> str:
    moment = QDateTime.fromMSecsSinceEpoch(time_us // 1000)
    return QLocale().toString(moment, "MMM d HH:mm:ss")


def facts(details: Details) -> list[FactRow]:
    """Labels and values for the overview, the empty ones left out."""
    unit, props = details.unit, details.properties
    origin = origin_text(unit.origin)
    if details.package:
        origin = tr("%1 (package %2)", origin, details.package)
    state = file_state_text(unit.file_state)
    if unit.preset:
        state = tr("%1 (preset: %2)", state, unit.preset)
    pairs = [
        (tr("Status"), " ".join(filter(None, (status_text(unit.status), since_text(unit.since))))),
        (tr("Description"), unit.description),
        (tr("Level"), scope_text(unit.scope)),
        (tr("Starts on its own"), state),
        (tr("Comes from"), origin),
        (tr("Unit file"), unit.path),
        (tr("Drop-ins"), props.get("DropInPaths", "").replace(" ", "\n")),
        (tr("Command"), details.exec_start),
        (tr("Type"), props.get("Type", "")),
        (tr("Restart policy"), props.get("Restart", "")),
        (tr("Runs as"), props.get("User", "")),
        (tr("Working folder"), props.get("WorkingDirectory", "")),
        (tr("Main process"), str(unit.main_pid) if unit.main_pid else ""),
        (tr("Tasks"), _number(props.get("TasksCurrent"))),
        (tr("Memory"), QLocale().formattedDataSize(unit.memory) if unit.memory else ""),
        (tr("CPU time"), duration_text(unit.cpu_ns) if unit.cpu_ns else ""),
        (tr("Restarts"), str(unit.restarts) if unit.restarts else ""),
        (tr("Last result"), "" if unit.result == "success" else unit.result),
        (tr("Says"), props.get("StatusText", "")),
        (tr("Started by"), props.get("TriggeredBy", "")),
        (tr("Wanted by"), props.get("WantedBy", "")),
        (tr("Documentation"), props.get("Documentation", "").replace('"', "").replace(" ", "\n")),
    ]
    return [FactRow(str(i), label, value) for i, (label, value) in enumerate(pairs) if value]


def _number(value: str | None) -> str:
    if not value or not value.isdigit() or int(value) >= 2**64 - 1:
        return ""
    return value


class DetailsController(QObject):
    changed = Signal()
    logChanged = Signal()

    def __init__(self, worker: Worker, systemd: Systemd, services: ServicesController,
                 settings: SettingsController, host: Host, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._worker = worker
        self._systemd = systemd
        self._services = services
        self._settings = settings
        self._host = host
        self._key = ""
        self._details: Details | None = None
        self._job: Pending[Details] | None = None
        self._unit_file = ""
        self._loading = False
        self.log_rows = RecordsModel(LineRow, self)
        self.fact_rows = RecordsModel(FactRow, self)
        self.changed.connect(self._update_facts)
        self._journal = CommandRunner(self)
        self._journal.line.connect(self._line)
        self._journal.finished.connect(self._journal_finished)
        self._journal.runningChanged.connect(self.logChanged)
        self._journal_key = ""  # whose log the running journalctl prints
        self._want_journal = False
        self._incoming: list[LineRow] = []
        self._log_note = ""
        self._serial = 0
        self._flush = QTimer(self, singleShot=True)
        self._flush.timeout.connect(self._flush_lines)
        self._tick = QTimer(self, interval=settings.current.refresh_seconds * 1000)
        self._tick.timeout.connect(self._reload_quietly)
        settings.changed.connect(
            lambda: self._tick.setInterval(settings.current.refresh_seconds * 1000))
        services.unitChanged.connect(self._unit_changed)

    # --- opening and closing --------------------------------------------------------------

    @Slot(str)
    def open(self, key: str) -> None:
        if key == self._key:
            return
        self._key = key
        self._details = None
        self._unit_file = ""
        self._load(quiet=False)
        self._load_unit_file()
        self.reloadLog()
        self._tick.start()

    @Slot()
    def close(self) -> None:
        self._key = ""
        self._tick.stop()
        if self._job is not None:
            self._job.cancel()
        self._want_journal = False
        self._journal.stop()
        self.changed.emit()

    def closing(self) -> None:
        self.close()

    # --- properties and unit file ---------------------------------------------------------

    def _load(self, *, quiet: bool) -> None:
        if not self._key:
            return
        scope, name = split_key(self._key)
        key, systemd = self._key, self._systemd
        if self._job is not None:
            self._job.cancel()
        if not quiet:
            self._loading = True
            self.changed.emit()
        job = self._worker.run(lambda: systemd.details(scope, name))
        self._job = job
        job.then(lambda details: self._loaded(key, details),
                 error=lambda text: self._failed(key, text, quiet),
                 finally_=lambda: self._ended(job))

    def _reload_quietly(self) -> None:
        if self._job is None:
            self._load(quiet=True)

    def _loaded(self, key: str, details: Details) -> None:
        if key != self._key:
            return  # the user moved on
        first = self._details is None
        if self._details is not None and not details.package:  # forgotten by a refresh
            details = replace(details, package=self._details.package)
        if details == self._details:
            return
        self._details = details
        self._services.put(details.unit)
        self.changed.emit()
        if first:  # what systemd says is on screen; the package manager takes its time
            systemd = self._systemd
            self._worker.run(lambda: systemd.package_of(details.unit)).then(
                lambda package: self._set_package(key, package), error=lambda _text: None)

    def _set_package(self, key: str, package: str) -> None:
        if key == self._key and self._details is not None and package != self._details.package:
            self._details = replace(self._details, package=package)
            self.changed.emit()

    def _failed(self, key: str, text: str, quiet: bool) -> None:
        if key == self._key and text != CANCELLED and not quiet:
            self._host.notify_error(text)

    def _ended(self, job: Pending[Details]) -> None:
        if job is self._job:
            self._job = None
            if self._loading:
                self._loading = False
                self.changed.emit()

    def _unit_changed(self, key: str) -> None:
        if key == self._key:
            self.changed.emit()  # row (state, busy, pinned) from the services list

    def _load_unit_file(self) -> None:
        scope, name = split_key(self._key)
        key, systemd = self._key, self._systemd
        self._worker.run(lambda: systemd.unit_file(scope, name)).then(
            lambda text: self._set_unit_file(key, text),
            error=lambda text: self._set_unit_file(key, tr("Cannot show the unit file: %1", text)
                                                   if text != CANCELLED else ""))

    def _set_unit_file(self, key: str, text: str) -> None:
        if key == self._key:
            self._unit_file = text
            self.changed.emit()

    # --- the journal ----------------------------------------------------------------------

    @Slot()
    def reloadLog(self) -> None:
        """(Re)start following the unit's log: the last lines, then new ones as they come."""
        self.log_rows.clear()
        self._incoming.clear()
        self._log_note = ""
        self.logChanged.emit()
        if not self._key:
            return
        self._want_journal = True
        if self._journal.running:
            self._journal.stop()  # _journal_finished starts the new one
        else:
            self._start_journal()

    @Slot()
    def stopLog(self) -> None:
        self._want_journal = False
        self._journal.stop()

    def _start_journal(self) -> None:
        self._want_journal = False
        scope, name = split_key(self._key)
        self._journal_key = self._key
        self._journal.start(journal_command(scope, name, self._settings.current.journal_lines))

    def _line(self, text: str, is_error: bool) -> None:
        if self._journal_key != self._key or not text.strip():
            return
        if is_error:
            # "No journal files were opened due to insufficient permissions." and the like.
            self._log_note = "\n".join(filter(None, (self._log_note, text.strip())))
            self.logChanged.emit()
            return
        entry = parse_journal_line(text)
        if entry is None:
            return
        self._serial += 1
        source = f"{entry.identifier}[{entry.pid}]" if entry.pid else entry.identifier
        self._incoming.append(LineRow(key=str(self._serial), text=entry.message,
                                      time=log_time(entry.time_us), source=source,
                                      tone=entry.tone))
        if not self._flush.isActive():
            self._flush.start(FLUSH_MS if self.log_rows.count else 0)  # the first ones at once

    def _flush_lines(self) -> None:
        rows, self._incoming = self._incoming, []
        self.log_rows.append(rows, self._settings.current.journal_lines)

    def _journal_finished(self, code: int, summary: str) -> None:
        self._flush_lines()
        if self._want_journal and self._key:
            self._start_journal()
        elif code not in (0, 15, -1) and self._journal_key == self._key and self._key:
            self._log_note = summary
        self.logChanged.emit()

    # --- desktop hand-offs ----------------------------------------------------------------

    def _path(self) -> Path | None:
        unit = self._unit()
        return Path(unit.path) if unit is not None and unit.path else None

    @Slot()
    def openUnitFile(self) -> None:
        """In the user's default text editor (Kate asks for authorization to save /etc files)."""
        if (path := self._path()) is not None and not desktop.open_with_default_app(path):
            self._host.notify_error(tr("No application opens %1", str(path)))

    @Slot()
    def revealUnitFile(self) -> None:
        if (path := self._path()) is not None:
            desktop.reveal_in_file_manager(path)

    @Slot()
    def copyName(self) -> None:
        if (unit := self._unit()) is not None:
            desktop.copy_to_clipboard(unit.name)
            self._host.notify(tr("Copied %1", unit.name))

    @Slot()
    def copyLog(self) -> None:
        text = "\n".join(f"{r.time} {r.source}: {r.text}" for r in self.log_rows.rows())
        desktop.copy_to_clipboard(text)
        self._host.notify(tr("Copied the log"))

    # --- for QML --------------------------------------------------------------------------

    def _unit(self) -> Any:
        return self._services.get(self._key) if self._key else None

    def _row(self) -> dict[str, Any]:
        unit = self._unit()
        if unit is None and self._details is not None:
            unit = self._details.unit
        if unit is None:
            return {}
        return asdict(row_of(unit, pinned=self._services.is_pinned(unit.key),
                             busy=self._services.is_busy(unit.key)))

    def _facts(self) -> list[dict[str, str]]:
        return [{"label": f.label, "value": f.value} for f in self.fact_rows.rows()]

    def _update_facts(self) -> None:
        details = self._details
        self.fact_rows.set_rows([] if details is None else facts(
            replace(details, unit=self._unit() or details.unit)))

    def _editable(self) -> bool:
        unit = self._unit()
        return unit is not None and unit.origin is Origin.CUSTOM and bool(unit.path)

    key = qt_property(lambda self: self._key, str, notify=changed)
    row = qt_property(_row, "QVariantMap", notify=changed)
    facts = qt_property(_facts, "QVariantList", notify=changed)
    factRows = qt_property(lambda self: self.fact_rows, QObject)
    unitFile = qt_property(lambda self: self._unit_file, str, notify=changed)
    loading = qt_property(lambda self: self._loading, bool, notify=changed)
    hasFile = qt_property(lambda self: self._path() is not None, bool, notify=changed)
    editable = qt_property(_editable, bool, notify=changed)
    log = qt_property(lambda self: self.log_rows, QObject)
    following = qt_property(lambda self: self._journal.running, bool, notify=logChanged)
    logNote = qt_property(lambda self: self._log_note, str, notify=logChanged)
