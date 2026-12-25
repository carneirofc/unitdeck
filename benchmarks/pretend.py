"""A synthetic systemd of any size, for the benchmarks: invented names, no host data.

``Pretend`` answers in-process (it is a ``Runner``), so the numbers show the app's own cost
and not the cost of starting processes. ``install`` writes ``systemctl`` and ``journalctl``
stand-ins for the paths that do start processes. Neither can control a real unit.
"""

from __future__ import annotations

import json
import shlex
from collections.abc import Sequence
from pathlib import Path

from servicesmanager.core.systemd import Completed


def _unit(scope: str, i: int) -> dict[str, str]:
    """The mix roughly follows a desktop: under half loaded, a few custom, few failures."""
    folder = "system" if scope == "system" else "user"
    loaded = i % 9 < 4
    running = loaded and i % 2 == 0
    path, state = f"/usr/lib/systemd/{folder}/", ("enabled" if running else "disabled")
    if i % 40 == 1:
        path = ("/etc/systemd/system/" if scope == "system"
                else "/home/someone/.config/systemd/user/")
    elif scope == "user" and i % 5 == 0:
        path, state = "/run/user/1000/systemd/transient/", "transient"
    name = rf"bench\x2d{scope}{i:05}.service"
    failed = loaded and i % 97 == 1
    active, sub = (("failed", "failed") if failed else ("active", "running") if running
                   else ("inactive", "dead"))
    return {"Id": name, "Description": f"Synthetic {scope} service number {i}",
            "LoadState": "loaded", "ActiveState": active, "SubState": sub,
            "UnitFileState": state, "UnitFilePreset": "disabled", "FragmentPath": path + name,
            "MainPID": str(1000 + i) if running else "0",
            "MemoryCurrent": str(i * 4096) if running else "[not set]",
            "CPUUsageNSec": str(i * 10**6), "ActiveEnterTimestamp": "@1791929903",
            "InactiveEnterTimestamp": "@1791929000", "CanStart": "yes", "CanStop": "yes",
            "CanReload": "no", "Result": "exit-code" if failed else "success", "NRestarts": "0",
            "_loaded": "yes" if loaded else ""}


class Pretend:
    def __init__(self, size: int) -> None:
        self.units = {
            "system": {u["Id"]: u for u in (_unit("system", i) for i in range(size * 3 // 4))},
            "user": {u["Id"]: u for u in (_unit("user", i) for i in range(size - size * 3 // 4))}}
        self.commands: list[list[str]] = []
        self._texts: dict[tuple[str, str], str] = {}

    def flip(self, scope: str) -> str:
        """Change one loaded unit's state, as if it had started or stopped; its key."""
        unit = [u for u in self.units[scope].values() if u["_loaded"]][7]
        unit["ActiveState"], unit["SubState"] = (
            ("inactive", "dead") if unit["ActiveState"] == "active" else ("active", "running"))
        self._texts.clear()
        return f"{scope}/{unit['Id']}"

    def text(self, scope: str, verb: str) -> str:
        """Built once, so that the pretence costs nothing while the app is timed."""
        if (scope, verb) not in self._texts:
            units = self.units[scope].values()
            self._texts[scope, verb] = json.dumps(
                [{"unit_file": u["Id"], "state": u["UnitFileState"], "preset": "disabled"}
                 for u in units] if verb == "list-unit-files" else
                [{"unit": u["Id"], "load": u["LoadState"], "active": u["ActiveState"],
                  "sub": u["SubState"], "description": u["Description"]}
                 for u in units if u["_loaded"]])
        return self._texts[scope, verb]

    def show(self, scope: str, names: Sequence[str]) -> str:
        units = self.units[scope]
        return "\n".join("".join(f"{k}={v}\n" for k, v in units[n].items() if k != "_loaded")
                         for n in names if n in units)

    async def __call__(self, argv: Sequence[str], timeout: float) -> Completed:
        self.commands.append(list(argv))
        scope = "user" if "--user" in argv else "system"
        args = [a for a in argv[1:] if a not in ("--user", "--no-pager")]
        match args[0]:
            case "list-unit-files" | "list-units" as verb:
                return Completed(0, self.text(scope, verb), "")
            case "show":
                return Completed(0, self.show(scope, args[args.index("--") + 1:]), "")
            case "cat":
                return Completed(0, "[Service]\nExecStart=/usr/bin/true\n" * 20, "")
        return Completed(0, "", "")  # pacman, and anything else: nothing happens


def journal(lines: int) -> str:
    return "".join(json.dumps({
        "MESSAGE": f"synthetic message {i} with a handful of words in it", "_PID": "42",
        "PRIORITY": str(3 + i % 5), "SYSLOG_IDENTIFIER": "bench",
        "__REALTIME_TIMESTAMP": str(1791929903_000000 + i * 1000)}) + "\n" for i in range(lines))


def install(folder: Path, pretend: Pretend, log_lines: int) -> Path:
    """Write the stand-in programs; the folder goes first on PATH."""
    folder.mkdir(parents=True, exist_ok=True)
    for scope in ("system", "user"):
        for verb in ("list-unit-files", "list-units"):
            (folder / f"{scope}.{verb}").write_text(pretend.text(scope, verb))
        (folder / f"{scope}.show").write_text(pretend.show(scope, list(pretend.units[scope])))
    (folder / "journal").write_text(journal(log_lines))
    here = shlex.quote(str(folder))
    scripts = {
        "systemctl": f'scope=system; [ "$1" = --user ] && {{ scope=user; shift; }}\nshift\n'
                     f'case "$1" in\n'
                     f'list-unit-files|list-units) cat {here}/$scope.$1;;\n'
                     # Only the units asked for: awk reads the names, then the blocks.
                     f'show) while [ "$1" != -- ]; do shift; done; shift\n'
                     f'  printf "Id=%s\\n" "$@" | awk \'NR == FNR {{ want[$0]; next }}\n'
                     f'    $1 in want {{ print $0 "\\n" }}\' FS="\\n" - RS= {here}/$scope.show;;\n'
                     'esac\n',
        "journalctl": f"cat {here}/journal\nexec sleep 600\n",
    }
    for name, body in scripts.items():
        (folder / name).write_text("#!/bin/sh\n" + body)
        (folder / name).chmod(0o755)
    return folder
