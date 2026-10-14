"""A pretend systemd: canned systemctl/journalctl output, and a record of what was run."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass, field

from servicesmanager.core.systemd import Completed

HOME = "/home/someone"


@dataclass
class FakeUnit:
    name: str
    description: str
    active: str = "inactive"
    sub: str = "dead"
    file_state: str = "disabled"
    path: str = ""
    load: str = "loaded"
    loaded: bool = True  # in list-units (else only in list-unit-files)

    def show(self) -> str:
        return "\n".join([
            f"Id={self.name}", f"Description={self.description}", f"LoadState={self.load}",
            f"ActiveState={self.active}", f"SubState={self.sub}",
            f"UnitFileState={self.file_state}", "UnitFilePreset=disabled",
            f"FragmentPath={self.path}",
            f"MainPID={1234 if self.sub == 'running' else 0}",
            "MemoryCurrent=" + ("2097152" if self.sub == "running" else "[not set]"),
            "CPUUsageNSec=1500000000", "ActiveEnterTimestamp=@1791929903",
            "InactiveEnterTimestamp=@1791929000", "CanStart=yes", "CanStop=yes",
            "CanReload=no", "Result=" + ("exit-code" if self.active == "failed" else "success"),
            "NRestarts=0", "Type=simple",
            f"ExecStart={{ path=/usr/bin/{self.name} ; argv[]=/usr/bin/{self.name} --serve ; }}",
        ])


def default_units() -> dict[str, list[FakeUnit]]:
    return {
        "system": [
            FakeUnit("sshd.service", "OpenSSH Daemon", "active", "running", "enabled",
                     "/usr/lib/systemd/system/sshd.service"),
            FakeUnit("cups.service", "CUPS Scheduler", file_state="disabled",
                     path="/usr/lib/systemd/system/cups.service", loaded=False),
            FakeUnit("backup.service", "Nightly backup", "failed", "failed", "enabled",
                     "/etc/systemd/system/backup.service"),
        ],
        "user": [
            FakeUnit("syncthing.service", "Syncthing", "active", "running", "enabled",
                     f"{HOME}/.config/systemd/user/syncthing.service"),
            FakeUnit("webapp.service", "My web app", file_state="disabled",
                     path=f"{HOME}/.config/systemd/user/webapp.service"),
            FakeUnit("app-firefox@1.service", "Firefox", "active", "running", "transient",
                     "/run/user/1000/systemd/transient/app-firefox@1.service"),
        ],
    }


@dataclass
class FakeSystemd:
    units: dict[str, list[FakeUnit]] = field(default_factory=default_units)
    ran: list[list[str]] = field(default_factory=list)
    fail: dict[str, str] = field(default_factory=dict)  # verb -> error text

    def find(self, scope: str, name: str) -> FakeUnit | None:
        return next((u for u in self.units[scope] if u.name == name), None)

    async def __call__(self, argv: Sequence[str], timeout: float) -> Completed:
        argv = list(argv)
        self.ran.append(argv)
        if argv[0] == "pacman":
            return Completed(0, "openssh\n", "")
        scope = "user" if "--user" in argv else "system"
        args = [a for a in argv[1:] if a not in ("--user", "--no-pager", "--")]
        verb = args[0]
        units = self.units[scope]
        if verb == "list-unit-files":
            payload = [{"unit_file": u.name, "state": u.file_state, "preset": None} for u in units]
            payload.append({"unit_file": "getty@.service", "state": "enabled", "preset": None})
            return Completed(0, json.dumps(payload), "")
        if verb == "list-units":
            payload = [{"unit": u.name, "load": u.load, "active": u.active, "sub": u.sub,
                        "description": u.description} for u in units if u.loaded]
            return Completed(0, json.dumps(payload), "")
        if verb == "show":
            names = args[args.index("-p") + 2:]
            blocks = [u.show() for n in names if (u := self.find(scope, n))]
            return Completed(0, "\n\n".join(blocks) + "\n", "")
        if verb == "cat":
            return Completed(0, f"# {args[1]}\n[Service]\nExecStart=/usr/bin/true\n", "")
        if verb == "daemon-reload":
            return Completed(0, "", "")
        if verb in self.fail:
            return Completed(1, "", self.fail[verb])
        unit = self.find(scope, args[-1])
        if unit is None:
            return Completed(5, "", f"Unit {args[-1]} not found.")
        match verb:
            case "start" | "restart":
                unit.active, unit.sub, unit.loaded = "active", "running", True
            case "stop":
                unit.active, unit.sub = "inactive", "dead"
            case "enable":
                unit.file_state = "enabled"
            case "disable":
                unit.file_state = "disabled"
            case "reset-failed":
                unit.active, unit.sub = "inactive", "dead"
        return Completed(0, "", "")
