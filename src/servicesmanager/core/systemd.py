"""systemd services, system and user level: query them, tell them apart, control them.

Everything goes through the systemd command-line tools, the same entry points an admin
uses, so authorization stays systemd's business: a system-level start/stop/enable asks
polkit, and the desktop's polkit agent (KDE's on Plasma) shows its password dialog.

    systemctl [--user] list-unit-files --type=service -o json   installed units
    systemctl [--user] list-units --type=service --all -o json  loaded units (cheap: polling)
    systemctl [--user] show NAME... --timestamp=unix -p ...     properties, in bulk
    systemctl [--user] start|stop|restart|... NAME              control
    journalctl [--user] -u NAME -o json -f                      the unit's log

Pure code plus one ``Runner`` (an async subprocess call), so tests swap in canned output.
No Qt import here.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
from collections.abc import Awaitable, Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum


class Scope(StrEnum):
    SYSTEM = "system"
    USER = "user"


class Origin(StrEnum):
    """Where a unit comes from: what tells "my apps" apart from the distribution's."""

    CUSTOM = "custom"  # written by the admin or the user: /etc, ~/.config, /usr/local
    VENDOR = "vendor"  # shipped by a package: /usr/lib/systemd
    GENERATED = "generated"  # made at boot by a generator (XDG autostart, fstab, ...)
    TRANSIENT = "transient"  # created at runtime (apps the desktop launched)
    MISSING = "missing"  # referenced but without a unit file


class Verb(StrEnum):
    START = "start"
    STOP = "stop"
    RESTART = "restart"
    RELOAD = "reload"
    ENABLE = "enable"
    DISABLE = "disable"
    MASK = "mask"
    UNMASK = "unmask"
    RESET_FAILED = "reset-failed"


UNIT_TYPE = "service"
# Properties for the library (all units at once): kept short, one systemctl call per scope.
BULK_PROPERTIES = (
    "Id", "Description", "LoadState", "ActiveState", "SubState", "UnitFileState",
    "UnitFilePreset", "FragmentPath", "MainPID", "MemoryCurrent", "CPUUsageNSec",
    "ActiveEnterTimestamp", "InactiveEnterTimestamp", "CanStart", "CanStop", "CanReload",
    "Result", "NRestarts",
)
# Extra properties for one unit's detail view.
DETAIL_PROPERTIES = (
    *BULK_PROPERTIES, "Names", "Type", "ExecStart", "WorkingDirectory", "User", "Group",
    "Restart", "DropInPaths", "TriggeredBy", "Documentation", "TasksCurrent", "WantedBy",
    "After", "ExecMainStatus", "StatusText",
)
QUERY_TIMEOUT = 30.0
# Long enough to type a password into the polkit dialog and for slow services to start.
ACTION_TIMEOUT = 180.0
ENABLED_STATES = frozenset({"enabled", "enabled-runtime", "linked", "linked-runtime", "alias"})


@dataclass(frozen=True, slots=True)
class Unit:
    scope: Scope
    name: str
    description: str = ""
    load: str = "loaded"  # loaded | not-found | masked | bad-setting | error
    active: str = "inactive"  # active | inactive | failed | activating | deactivating | reloading
    sub: str = "dead"  # running | exited | dead | failed | auto-restart | ...
    file_state: str = ""  # enabled | disabled | static | masked | generated | transient | ...
    preset: str = ""
    path: str = ""  # the unit file (FragmentPath)
    origin: Origin = Origin.VENDOR
    main_pid: int = 0
    memory: int | None = None  # bytes
    cpu_ns: int | None = None
    since: int = 0  # unix seconds: entered the current active (or inactive) state
    can_start: bool = True
    can_stop: bool = True
    can_reload: bool = False
    result: str = "success"
    restarts: int = 0

    @property
    def key(self) -> str:
        return unit_key(self.scope, self.name)

    @property
    def is_running(self) -> bool:
        return self.active in ("active", "reloading", "activating") and self.sub != "exited"

    @property
    def is_active(self) -> bool:
        return self.active in ("active", "reloading", "activating")

    @property
    def is_failed(self) -> bool:
        return self.active == "failed"

    @property
    def is_enabled(self) -> bool:
        return self.file_state in ENABLED_STATES

    @property
    def is_masked(self) -> bool:
        return self.file_state.startswith("masked") or self.load == "masked"

    @property
    def status(self) -> str:
        """One word for the state shown on cards: running, exited, failed, starting, stopping,
        reloading, restarting or inactive."""
        if self.active == "failed":
            return "failed"
        if self.active == "activating":
            return "restarting" if self.sub == "auto-restart" else "starting"
        if self.active == "deactivating":
            return "stopping"
        if self.active == "reloading":
            return "reloading"
        if self.active == "active":
            return "exited" if self.sub == "exited" else "running"
        return "inactive"

    def can(self, verb: Verb) -> bool:
        """Whether offering ``verb`` makes sense right now (systemd has the final word)."""
        if self.is_masked:
            return verb is Verb.UNMASK
        match verb:
            case Verb.START:
                return self.can_start and not self.is_active
            case Verb.STOP:
                return self.can_stop and self.is_active
            case Verb.RESTART:
                return self.can_start and self.can_stop
            case Verb.RELOAD:
                return self.can_reload and self.is_active
            case Verb.ENABLE:
                return not self.is_enabled and self.file_state in ("disabled", "indirect")
            case Verb.DISABLE:
                return self.is_enabled
            case Verb.MASK:
                return self.origin not in (Origin.TRANSIENT, Origin.GENERATED, Origin.MISSING)
            case Verb.UNMASK:
                return False
            case Verb.RESET_FAILED:
                return self.is_failed


def display_name(name: str) -> str:
    """systemd escapes unit names: ``app-arch\\x2dupdate@autostart.service`` reads
    ``app-arch-update@autostart.service``."""
    return re.sub(r"\\x([0-9a-fA-F]{2})", lambda m: chr(int(m[1], 16)), name)


def unit_key(scope: Scope | str, name: str) -> str:
    return f"{scope}/{name}"


def split_key(key: str) -> tuple[Scope, str]:
    scope, _, name = key.partition("/")
    return Scope(scope), name


@dataclass(frozen=True, slots=True)
class Snapshot:
    """Every service of one scope, or why there are none."""

    scope: Scope
    units: tuple[Unit, ...] = ()
    error: str = ""


@dataclass(frozen=True, slots=True)
class Details:
    unit: Unit
    properties: Mapping[str, str] = field(default_factory=dict)
    package: str = ""  # the package owning the unit file, when the package manager knows

    @property
    def exec_start(self) -> str:
        return exec_command(self.properties.get("ExecStart", ""))


@dataclass(frozen=True, slots=True)
class LogEntry:
    time_us: int
    priority: int  # syslog: 0 emergency … 3 error, 4 warning, … 7 debug
    message: str
    identifier: str = ""
    pid: str = ""

    @property
    def tone(self) -> str:
        return "bad" if self.priority <= 3 else "warn" if self.priority == 4 else "neutral"


# --- parsing --------------------------------------------------------------------------------


def parse_show(text: str) -> list[dict[str, str]]:
    """``systemctl show`` output: one block of KEY=VALUE lines per unit, blank-line separated."""
    blocks: list[dict[str, str]] = []
    current: dict[str, str] = {}
    for line in text.splitlines():
        if not line.strip():
            if current:
                blocks.append(current)
                current = {}
            continue
        key, sep, value = line.partition("=")
        if sep:
            current[key] = value
    if current:
        blocks.append(current)
    return blocks


def parse_states(payload: str) -> dict[str, tuple[str, str, str]]:
    """``list-units -o json``: name -> (load, active, sub)."""
    return {item["unit"]: (item.get("load", ""), item.get("active", ""), item.get("sub", ""))
            for item in _json_list(payload) if "unit" in item}


def parse_unit_files(payload: str) -> dict[str, str]:
    """``list-unit-files -o json``: unit file name -> state."""
    return {item["unit_file"]: item.get("state") or ""
            for item in _json_list(payload) if "unit_file" in item}


def _json_list(payload: str) -> list[dict[str, str]]:
    data = json.loads(payload or "[]")
    return data if isinstance(data, list) else []


def is_template(name: str) -> bool:
    """``getty@.service``: a template has no state until instantiated (``getty@tty1``)."""
    return name.endswith(f"@.{UNIT_TYPE}")


def _int(value: str | None) -> int | None:
    """systemd prints unset numbers as "[not set]" or as the all-ones uint64."""
    if not value or not value.lstrip("-").isdigit():
        return None
    number = int(value)
    return None if number >= 2**64 - 1 else number


def _timestamp(value: str | None) -> int:
    """``--timestamp=unix`` prints "@1791929903"; unset is empty or "n/a"."""
    if value and value.startswith("@") and value[1:].isdigit():
        return int(value[1:])
    return 0


def _yes(value: str | None) -> bool:
    return value == "yes"


def origin_of(path: str, file_state: str) -> Origin:
    if file_state == "transient" or path.startswith("/run/systemd/transient"):
        return Origin.TRANSIENT
    if file_state == "generated" or "/generator" in path:
        return Origin.GENERATED
    if not path:
        return Origin.MISSING
    vendor = ("/usr/lib/systemd/", "/lib/systemd/", "/usr/share/systemd/")
    if path.startswith(vendor):
        return Origin.VENDOR
    # /etc/systemd, /usr/local/lib/systemd, ~/.config/systemd/user, ~/.local/share/systemd/user,
    # /run/systemd/system (admin runtime units): somebody on this machine wrote them.
    return Origin.CUSTOM


def unit_from(scope: Scope, props: Mapping[str, str]) -> Unit:
    path = props.get("FragmentPath", "")
    file_state = props.get("UnitFileState", "")
    active = props.get("ActiveState", "inactive")
    stopped = active in ("inactive", "failed")
    since_key = "InactiveEnterTimestamp" if stopped else "ActiveEnterTimestamp"
    return Unit(
        scope=scope,
        name=props.get("Id", ""),
        description=props.get("Description", ""),
        load=props.get("LoadState", "loaded"),
        active=active,
        sub=props.get("SubState", "dead"),
        file_state=file_state,
        preset=props.get("UnitFilePreset", ""),
        path=path,
        origin=origin_of(path, file_state),
        main_pid=_int(props.get("MainPID")) or 0,
        memory=_int(props.get("MemoryCurrent")),
        cpu_ns=_int(props.get("CPUUsageNSec")),
        since=_timestamp(props.get(since_key)),
        can_start=_yes(props.get("CanStart", "yes")),
        can_stop=_yes(props.get("CanStop", "yes")),
        can_reload=_yes(props.get("CanReload")),
        result=props.get("Result", "success"),
        restarts=_int(props.get("NRestarts")) or 0,
    )


def exec_command(value: str) -> str:
    """ExecStart prints as "{ path=/usr/bin/sshd ; argv[]=/usr/bin/sshd -D ; ... }": the argv."""
    for part in value.split(" ; "):
        part = part.strip("{} ")
        if part.startswith("argv[]="):
            return part.removeprefix("argv[]=")
    return value.strip("{} ")


def parse_journal_line(line: str) -> LogEntry | None:
    """One ``journalctl -o json`` line. MESSAGE is a byte array when it is not valid UTF-8."""
    try:
        record = json.loads(line)
    except ValueError:
        return None
    if not isinstance(record, dict):
        return None
    message = record.get("MESSAGE", "")
    if isinstance(message, list):
        message = bytes(b for b in message if isinstance(b, int) and 0 <= b < 256).decode(
            errors="replace")
    elif message is None:
        message = ""
    try:
        priority = int(record.get("PRIORITY", 6))
        time_us = int(record.get("__REALTIME_TIMESTAMP", 0))
    except (TypeError, ValueError):
        priority, time_us = 6, 0
    return LogEntry(time_us=time_us, priority=priority, message=str(message).rstrip("\n"),
                    identifier=str(record.get("SYSLOG_IDENTIFIER", "")),
                    pid=str(record.get("_PID", "")))


# --- commands -------------------------------------------------------------------------------


def systemctl(scope: Scope, *args: str) -> list[str]:
    base = ["systemctl", "--user"] if scope is Scope.USER else ["systemctl"]
    return [*base, "--no-pager", *args]


def action_command(scope: Scope, verb: Verb, name: str) -> list[str]:
    return systemctl(scope, verb.value, "--", name)


def journal_command(scope: Scope, name: str, lines: int, *, follow: bool = True) -> list[str]:
    command = ["journalctl", "--user"] if scope is Scope.USER else ["journalctl"]
    command += ["-u", name, "-n", str(lines), "-o", "json", "--no-pager",
                "--output-fields=MESSAGE,PRIORITY,SYSLOG_IDENTIFIER,_PID"]
    return [*command, "-f"] if follow else command


@dataclass(frozen=True, slots=True)
class Completed:
    code: int
    out: str
    err: str


Runner = Callable[[Sequence[str], float], Awaitable[Completed]]

# Stable output for parsing: no colours, no pager, untranslated messages are fine here
# (errors are shown verbatim, and systemd's own messages are not translated anyway).
_ENV = {"SYSTEMD_COLORS": "0", "SYSTEMD_PAGER": "", "SYSTEMD_URLIFY": "0"}


class CommandError(RuntimeError):
    pass


def _late(argv: Sequence[str], timeout: float) -> CommandError:
    return CommandError(f"{argv[0]} did not answer within {timeout:g} s")


async def run_command(argv: Sequence[str], timeout: float) -> Completed:
    """Run a program without a shell; kill it when the timeout passes or the job is cancelled."""
    if shutil.which(argv[0]) is None:
        raise FileNotFoundError(f"{argv[0]} is not installed")
    process = await asyncio.create_subprocess_exec(
        *argv, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE, env={**os.environ, **_ENV})
    try:
        out, err = await asyncio.wait_for(process.communicate(), timeout)
    except (asyncio.CancelledError, TimeoutError) as error:
        if process.returncode is None:
            process.kill()
        await process.wait()
        if isinstance(error, TimeoutError):
            raise _late(argv, timeout) from None
        raise
    return Completed(process.returncode or 0, out.decode(errors="replace"),
                     err.decode(errors="replace"))


def _failure(result: Completed, argv: Sequence[str]) -> CommandError:
    text = result.err.strip() or result.out.strip() or f"{argv[0]} exited with {result.code}"
    return CommandError(text)


class Systemd:
    """Queries and controls units of both scopes through ``runner``."""

    def __init__(self, runner: Runner = run_command) -> None:
        self._run = runner
        self._packages: dict[str, str] = {}  # unit file -> its package, see package_of

    async def _ok(self, argv: Sequence[str], timeout: float = QUERY_TIMEOUT) -> str:
        try:
            result = await self._run(argv, timeout)
        except TimeoutError:
            raise _late(argv, timeout) from None
        if result.code != 0:
            raise _failure(result, argv)
        return result.out

    async def snapshot(self, scope: Scope,
                       early: Callable[[Snapshot], None] | None = None) -> Snapshot:
        """Every service of ``scope``: installed unit files and loaded units, with properties.
        Templates (``name@.service``) are left out: their instances show up instead.

        systemd answers at once for the units it has loaded and reads the files of all others
        for this. With ``early``, the loaded ones are read first and handed to it."""
        units: dict[str, Unit] = {}
        try:
            if early is not None:
                loaded = {n for n in await self.states(scope) if not is_template(n)}
                units = {u.name: u for u in await self.show(scope, sorted(loaded))}
                early(Snapshot(scope, tuple(units.values())))
            files = parse_unit_files(await self._ok(
                systemctl(scope, "list-unit-files", f"--type={UNIT_TYPE}", "-o", "json")))
            if early is None:
                loaded = {n for n in await self.states(scope) if not is_template(n)}
            names = sorted({n for n in files if not is_template(n)} | loaded)
            for unit in await self.show(scope, [n for n in names if n not in units]):
                units.setdefault(unit.name, unit)  # an alias shows as the unit it stands for
            return Snapshot(scope, tuple(units.values()))
        except (CommandError, OSError, ValueError) as error:
            return Snapshot(scope, tuple(units.values()), str(error))

    async def states(self, scope: Scope) -> dict[str, tuple[str, str, str]]:
        """Load/active/sub state of the loaded units only: cheap enough to poll."""
        return parse_states(await self._ok(
            systemctl(scope, "list-units", f"--type={UNIT_TYPE}", "--all", "-o", "json")))

    async def show(self, scope: Scope, names: Iterable[str],
                   properties: Sequence[str] = BULK_PROPERTIES) -> list[Unit]:
        return [unit for _props, unit in await self._show(scope, names, properties)]

    async def _show(self, scope: Scope, names: Iterable[str],
                    properties: Sequence[str]) -> list[tuple[dict[str, str], Unit]]:
        names = list(names)
        if not names:
            return []
        out = await self._ok(systemctl(scope, "show", "--timestamp=unix",
                                       "-p", ",".join(properties), "--", *names))
        found: dict[str, tuple[dict[str, str], Unit]] = {}
        for props in parse_show(out):
            unit = unit_from(scope, props)
            # Aliases (dbus-org.bluez.service) show as their real unit: keep one of each.
            if unit.name and unit.name not in found:
                found[unit.name] = (props, unit)
        return list(found.values())

    async def details(self, scope: Scope, name: str) -> Details:
        shown = await self._show(scope, [name], DETAIL_PROPERTIES)
        if not shown:
            raise CommandError(f"{name} not found")
        props, unit = shown[0]
        return Details(unit, props, self._packages.get(unit.path, ""))

    async def package_of(self, unit: Unit) -> str:
        """The pacman package owning a packaged unit's file, or "" (the user's own units, other
        distributions, unowned files). pacman reads its whole database for each question, which
        takes longer than all of systemd's answers together: it is asked once per file, until
        ``forget_packages``."""
        path = unit.path
        if unit.origin is not Origin.VENDOR or not path or shutil.which("pacman") is None:
            return ""
        if path not in self._packages:
            try:
                result = await self._run(["pacman", "-Qqo", path], QUERY_TIMEOUT)
            except (CommandError, OSError):
                return ""
            owners = result.out.split() if result.code == 0 else []
            self._packages[path] = owners[0] if owners else ""
        return self._packages[path]

    def forget_packages(self) -> None:
        self._packages = {}

    async def unit_file(self, scope: Scope, name: str) -> str:
        """The unit file with its drop-ins, as ``systemctl cat`` prints them."""
        return await self._ok(systemctl(scope, "cat", "--", name))

    async def act(self, scope: Scope, verb: Verb, name: str) -> Unit | None:
        """Run ``verb`` on a unit and return its new state. System units ask polkit."""
        await self._ok(action_command(scope, verb, name), ACTION_TIMEOUT)
        units = await self.show(scope, [name])
        return units[0] if units else None

    async def daemon_reload(self, scope: Scope) -> None:
        """Re-read unit files after editing them."""
        await self._ok(systemctl(scope, "daemon-reload"), ACTION_TIMEOUT)


def changed_names(units: Mapping[str, Unit],
                  states: Mapping[str, tuple[str, str, str]]) -> set[str]:
    """Units whose state differs from the last snapshot, plus newly loaded ones. A unit that
    left the loaded set (garbage-collected after stopping) changed too."""
    changed = {name for name, (load, active, sub) in states.items()
               if (unit := units.get(name)) is None
               or (unit.load, unit.active, unit.sub) != (load, active, sub)}
    for name, unit in units.items():
        if name not in states and unit.active != "inactive" and unit.origin is not Origin.MISSING:
            changed.add(name)
    return changed


def merge(units: Mapping[str, Unit], fresh: Iterable[Unit]) -> dict[str, Unit]:
    merged = dict(units)
    for unit in fresh:
        merged[unit.name] = unit
    return merged

