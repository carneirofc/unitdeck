"""How long the paths a user feels take, on a synthetic systemd (never the real one's units).

    scripts/dev.sh python benchmarks/run.py                     every size, a table
    scripts/dev.sh python benchmarks/run.py --sizes 500 --json out.json
    PYTHONPATH=/other/checkout/src .venv/bin/python benchmarks/run.py   another version

Each size and each startup runs in its own process, headless (offscreen platform, software
renderer). ``gui`` is CPU time on the window's thread, which is what makes it stutter; ``wall``
runs from the user's action to the first frame showing the result; ``cpu`` is the whole
process, its children included. Medians (scrolling: means). No figure includes the real
systemd's answering time, except with ``--real``: startup against this machine's systemd, with
the read-only queries the app always makes. It prints times only.
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(1, str(ROOT))
LOG_LINES = 1000
IDLE_POLLS = 20
STARTS = 5


def cpu() -> float:
    own, kids = (resource.getrusage(w) for w in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN))
    return own.ru_utime + own.ru_stime + kids.ru_utime + kids.ru_stime


class Bench:
    def __init__(self, size: int, folder: Path) -> None:
        from PySide6.QtCore import QCoreApplication, QEvent, QSize, QUrl
        from PySide6.QtQml import QQmlApplicationEngine
        from PySide6.QtQuickControls2 import QQuickStyle
        from PySide6.QtWidgets import QApplication

        from benchmarks.pretend import Pretend, install
        from servicesmanager.app import QML_MAIN
        from servicesmanager.core.systemd import Systemd
        from servicesmanager.qt import i18n
        from servicesmanager.qt.controller import AppController
        from servicesmanager.qt.worker import Worker

        self.app = QApplication([])
        self._deferred = lambda: QCoreApplication.sendPostedEvents(
            None, QEvent.Type.DeferredDelete)
        QQuickStyle.setStyle("org.kde.desktop")
        self.pretend = Pretend(size)
        os.environ["PATH"] = f"{install(folder, self.pretend, LOG_LINES)}:{os.environ['PATH']}"
        self.worker = Worker()
        self.worker.start()
        self.controller = AppController(self.worker, Systemd(self.pretend))
        self.engine = QQmlApplicationEngine()
        i18n.install(self.engine)
        self.engine.setInitialProperties({"app": self.controller})
        self.engine.load(QUrl.fromLocalFile(str(QML_MAIN)))
        self.window: Any = self.engine.rootObjects()[0]
        self.window.resize(QSize(1400, 900))
        self.frames = 0
        self.window.frameSwapped.connect(self._frame)
        self.window.show()
        self.services = self.controller.services_ctl
        self.controller.start(self.window)
        self.services._poll.stop()  # polls happen when the benchmark says so
        self.until(lambda: self.services.loaded and not self.services.loading)
        self.settle()
        self.out: dict[str, float] = {}

    def _frame(self) -> None:
        self.frames += 1

    def until(self, test: Callable[[], bool], timeout: float = 15) -> None:
        end = time.monotonic() + timeout
        while not test():
            self.app.processEvents()
            time.sleep(0.0005)  # not counted: the figures are CPU time, or whole frames
            if time.monotonic() > end:
                raise TimeoutError("the app never got there")

    def frame(self) -> None:
        """Let what is queued run and get drawn."""
        self.app.processEvents()
        self._deferred()
        before = self.frames
        self.window.update()
        self.until(lambda: self.frames > before)

    def settle(self, seconds: float = 0.5) -> None:
        """Let animations end, so that they are not charged to what comes next."""
        end = time.monotonic() + seconds
        self.until(lambda: time.monotonic() > end)

    def measure(self, name: str, act: Callable[[int], object],
                done: Callable[[], bool] = lambda: True, *, times: int = 5,
                rest: float = 0.3, commands: bool = False,
                middle: Callable[[list[float]], float] = statistics.median) -> None:
        print(name, file=sys.stderr, flush=True)  # where it stopped, if it does
        walls, guis, runs = [], [], []
        for i in range(times):
            self.settle(rest)
            ran = len(self.pretend.commands)
            wall, gui = time.perf_counter(), time.thread_time()
            act(i)
            self.until(done)
            self.frame()
            walls.append(time.perf_counter() - wall)
            guis.append(time.thread_time() - gui)
            runs.append(len(self.pretend.commands) - ran)
        self.out[f"{name} wall ms"] = middle(walls) * 1e3
        self.out[f"{name} gui ms"] = middle(guis) * 1e3
        if commands:
            self.out[f"{name} commands"] = statistics.median(runs)

    def run(self) -> dict[str, float]:
        services, window = self.services, self.window
        # The first name is from versions with one poll job for both scopes: compare with them.
        polled = lambda: not (getattr(services, "_poll_job", None)  # noqa: E731
                              or getattr(services, "_poll_jobs", None))
        refreshed = lambda: not services.loading  # noqa: E731

        self.measure("refresh (dashboard)", lambda _i: services.refresh(), refreshed,
                     commands=True)

        def idle() -> None:
            services.poll()
            self.until(polled)

        idle()
        start, gui = cpu(), time.thread_time()
        for _ in range(IDLE_POLLS):
            idle()
        self.out["idle poll cpu ms"] = (cpu() - start) / IDLE_POLLS * 1e3
        self.out["idle poll gui ms"] = (time.thread_time() - gui) / IDLE_POLLS * 1e3

        def change(_i: int) -> None:
            self.pretend.flip("system")
            services.poll()

        self.measure("poll, 1 change (dashboard)", change, polled, commands=True)
        self.measure("open library", lambda _i: window.showPage("library"), times=1)
        self.measure("poll, 1 change (library)", change, polled)
        self.measure("refresh (library)", lambda _i: services.refresh(), refreshed)

        # A query matching about a tenth of the units, then cleared again.
        words = ["number 1", "", "SYSTEM0", "", "user", ""]
        wanted = [0]

        def typed(i: int) -> None:
            wanted[0] = sum(words[i].casefold() in f"{u['Id']} {u['Description']}".casefold()
                            for units in self.pretend.units.values() for u in units.values()
                            if u["UnitFileState"] != "transient")
            services.setSearch(words[i])

        self.measure("search", typed, lambda: services.library_rows.count == wanted[0],
                     times=len(words))
        states = ["running", "all", "disabled", "all", "failed", "all"]
        self.measure("filter", lambda i: services.setStateFilter(states[i]), times=len(states))

        grid = self.find("grid")
        top = float(grid.property("contentHeight")) - float(grid.property("height"))
        steps = 60
        self.measure("scroll step", lambda i: grid.setProperty(
            "contentY", min(top, 80.0 * i)), times=steps, rest=0,
                     middle=statistics.fmean)  # only some steps bring in a new row of cards
        grid.setProperty("contentY", 0.0)

        details = self.controller.details_ctl
        last = f" {LOG_LINES - 1} "

        def logged() -> bool:
            rows = details.log_rows
            return (rows.count == self.controller.settings_ctl.journalLines
                    and last in rows.rows()[-1].text)

        keys = [f"system/{name}" for name in list(self.pretend.units["system"])[:4]]
        self.measure("open details", lambda i: window.openUnit(keys[i]),
                     lambda: bool(details.facts) and details.unitFile != "" and logged(),
                     times=len(keys))
        details._tick.stop()
        self.settle()
        self.measure("details tick", lambda _i: details._reload_quietly(),
                     lambda: details._job is None)

        for lines, times in ((300, 3), (LOG_LINES, 1)):
            self.controller.settings_ctl.setJournalLines(lines)
            self.measure(f"log (tab hidden), {LOG_LINES} lines, keeping {lines}",
                         lambda _i: details.reloadLog(), logged, times=times)
        self.controller.settings_ctl.setJournalLines(300)
        self.find("Log", "text").click()
        self.measure(f"log (tab open), {LOG_LINES} lines, keeping 300",
                     lambda _i: details.reloadLog(), logged, times=3)
        return self.out

    def find(self, name: str, by: str = "objectName") -> Any:
        pending = [self.window.contentItem()]
        while pending:
            item = pending.pop()
            if item.property(by) == name:
                return item
            pending.extend(item.childItems())
        raise LookupError(name)

    def close(self) -> None:
        self.controller.closing()
        self.window.close()
        del self.engine
        self.worker.stop()


def startup(spawned: float) -> None:
    """The real ``main()`` until the services are on screen, then quit."""
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    from servicesmanager import app
    from servicesmanager.qt.controller import AppController

    out: dict[str, float] = {}
    start = AppController.start

    def since() -> float:
        return (time.monotonic() - spawned) * 1e3

    def watched(self: AppController, window: Any) -> None:
        services = self.services_ctl

        def frame() -> None:
            out.setdefault("startup: first frame ms", since())
            if services.totalCount:
                out.setdefault("startup: services shown ms", since())
            if services.loaded and not services.loading and "cpu" not in out:
                out["startup: everything shown ms"] = since()
                out["cpu"] = cpu() * 1e3
                QTimer.singleShot(0, QApplication.quit)

        window.frameSwapped.connect(frame)
        start(self, window)

    AppController.start = watched  # type: ignore[method-assign]
    app.main([])
    out["startup: cpu ms"] = out.pop("cpu")
    print("RESULT " + json.dumps(out))


def child(args: list[str], size: int, *, real: bool = False) -> dict[str, float]:
    """Run this file again, isolated from the user's settings, session bus and systemd."""
    with tempfile.TemporaryDirectory() as folder:
        env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "QT_QUICK_BACKEND": "software",
               "LANGUAGE": "C", "DBUS_SESSION_BUS_ADDRESS": "unix:path=/nonexistent",
               "XDG_DATA_HOME": f"{folder}/data", "XDG_CONFIG_HOME": f"{folder}/config",
               "XDG_STATE_HOME": f"{folder}/state", "XDG_CACHE_HOME": f"{folder}/cache"}
        if args[0] == "--startup" and not real:
            from benchmarks.pretend import Pretend, install

            env["PATH"] = f"{install(Path(folder) / 'bin', Pretend(size), 10)}:{env['PATH']}"
        if real:  # systemctl --user needs the bus; it only gets read-only queries
            env["DBUS_SESSION_BUS_ADDRESS"] = os.environ.get("DBUS_SESSION_BUS_ADDRESS", "")
        for _ in range(2 if args[0] == "--startup" else 1):  # the first start fills Qt's caches
            run = subprocess.run(
                [sys.executable, __file__, *args, "--folder", folder,
                 "--spawned", str(time.monotonic())],
                env=env, capture_output=True, text=True, timeout=300)
    for line in run.stdout.splitlines():
        if line.startswith("RESULT "):
            return dict(json.loads(line.removeprefix("RESULT ")))
    raise RuntimeError(run.stderr[-3000:] or f"exit code {run.returncode}")


def medians(runs: list[dict[str, float]]) -> dict[str, float]:
    return {key: statistics.median(r[key] for r in runs) for key in runs[0]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sizes", default="100,500,2000")
    parser.add_argument("--json", type=Path)
    parser.add_argument("--real", action="store_true", help="only startup, on the real systemd")
    parser.add_argument("--startup", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--one", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--folder", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--spawned", type=float, default=0, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.startup:
        startup(args.spawned)
        return
    if args.one:
        bench = Bench(args.one, args.folder / "bin")
        print("RESULT " + json.dumps(bench.run()), flush=True)
        bench.close()
        return
    if args.real:
        for key, value in medians([child(["--startup"], 0, real=True)
                                   for _ in range(STARTS)]).items():
            print(f"{key:<44}{value:>10.2f}")
        return
    results: dict[int, dict[str, float]] = {}
    for size in (int(s) for s in args.sizes.split(",")):
        results[size] = {**medians([child(["--startup"], size) for _ in range(STARTS)]),
                         **child(["--one", str(size)], size)}
    print(f"{'units':<44}" + "".join(f"{size:>10}" for size in results))
    for key in next(iter(results.values())):
        print(f"{key:<44}" + "".join(f"{values[key]:>10.2f}" for values in results.values()))
    if args.json:
        args.json.write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
