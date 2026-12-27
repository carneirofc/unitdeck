<p align="center"><img src="src/servicesmanager/data/icons/io.github.carneirofc.servicesmanager.svg" width="128" alt="UnitDeck logo"></p>

# Services Manager

![python: 3.12+](https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white)
![Qt 6](https://img.shields.io/badge/Qt%206-41CD52?logo=qt&logoColor=white)
![KDE Plasma](https://img.shields.io/badge/KDE%20Plasma-1D99F3?logo=kdeplasma&logoColor=white)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/carneirofc/unitdeck/blob/main/LICENSE)

A KDE-native desktop app to **see, identify and control systemd services**, both
system-level (`systemctl`) and user-level (`systemctl --user`).

- **Dashboard**: counts (active, failed, yours, all) that open the library filtered,
  services that need attention, the services you pinned, and *your* services.
- **Library**: every service of both levels as cards or a list; search, and filter by
  level (system/user), state (active, failed, inactive, autostart on/off) and origin.
- **Identify**: each unit is labelled by where its unit file lives. **Yours** means it was
  written on this machine (`/etc/systemd`, `~/.config/systemd/user`, `/usr/local`, …).
  **Package** means a package shipped it (the owning pacman package is named on the unit's
  page). **Generated** means a generator made it at boot (e.g. XDG autostart entries).
  **Transient** means it was created at runtime (apps the desktop launched; hidden by
  default).
- **Control**: start, stop, restart, reload, enable/disable autostart, mask/unmask, clear
  a failure, `daemon-reload`. Stopping or restarting a system service and masking ask
  first.
- **Unit page**: status, command line, PID, memory, CPU time, restart policy, drop-ins…;
  the journal, followed live; the unit file with its drop-ins (`systemctl cat`); open the
  unit file in your editor or file manager.
- Watches for changes: systemd says over D-Bus when a service changed, and the app then reads
  what did. Where that is not possible it checks every few seconds (3 by default). It notifies
  you when a pinned service, or one of yours, fails.

![The dashboard: counts, a failed service, pinned services and your own](docs/screenshots/dashboard.webp)

| | |
|---|---|
| ![The library as cards, with search and filters](docs/screenshots/library.webp) <br> **Library**: search and filter every service | ![The library as a list with one service open beside it](docs/screenshots/service.webp) <br> **A service**: what it is and where it comes from |
| ![A service's journal, warnings and errors coloured](docs/screenshots/log.webp) <br> **Log**: the journal, followed live | ![A service's unit file](docs/screenshots/unit-file.webp) <br> **Unit file**: what systemd reads |
| ![Asking before a system service is stopped](docs/screenshots/confirm.webp) <br> **Asks first** before stopping a system service | ![The settings page](docs/screenshots/settings.webp) <br> **Settings** |
| ![The dashboard in a light colour scheme](docs/screenshots/light.webp) <br> **Your colours**: the same dashboard in Breeze Light | <img src="docs/screenshots/narrow.webp" width="260" alt="The dashboard in a narrow window"> <br> **Narrow windows** work too |

Every service in these pictures is invented.

It follows your Plasma theme, colours, icons, fonts and animation speed, and speaks
Brazilian Portuguese (`LANGUAGE=pt_BR`).

## How permissions work

The app runs as you and calls `systemctl`/`journalctl`, like you would in a terminal. User
services need nothing extra. For system services, systemd asks **polkit**, and your
desktop's authentication agent (`polkit-kde-agent` on Plasma) shows its password dialog.
The app never runs anything as root itself. Reading the system journal needs membership in
`wheel`, `adm` or `systemd-journal`. Otherwise the Log tab says so.

## Run, test, package

Built from the [claude-instructions](https://github.com/carneirofc/claude-instructions)
`qt-kde-desktop` Python template: PySide6, Kirigami and KF6 come from pacman, never PyPI.

    sudo pacman -S --needed $(scripts/setup.sh --deps)
    scripts/setup.sh                   # .venv on the system Python + system PySide6
    scripts/dev.sh                     # run from source
    scripts/dev.sh pytest -q           # headless tests against a pretend systemd
    scripts/dev.sh python scripts/check_comments.py   # no new code comments (pytest runs it too)
    scripts/dev.sh python benchmarks/run.py   # timings; --real: startup on this machine
    scripts/dev.sh python scripts/screenshots.py   # retake docs/screenshots from invented services
    scripts/i18n.sh update             # refresh po/ after changing strings
    scripts/package.sh -si             # build the pacman package from HEAD and install it
    scripts/install.sh                 # or: a per-user install without a package

## Where things are

    src/servicesmanager/core/systemd.py   systemctl/journalctl: query, parse, classify, act (no Qt)
    src/servicesmanager/core/store.py     pinned services (sqlite, ~/.local/share/servicesmanager)
    src/servicesmanager/qt/services.py    snapshot + polling, dashboard/library rows, actions
    src/servicesmanager/qt/signals.py     systemd's change signals over D-Bus (listening only)
    src/servicesmanager/qt/details.py     one unit: facts, live journal, unit file
    src/servicesmanager/qml/              Main.qml, pages/, components/
    src/servicesmanager/qml/Blob/         the look: Qt Quick Controls style, shared parts (Kit), shaders
    docs/screenshots/                     the pictures above; scripts/screenshots.py takes them
    tests/fakes.py                        the pretend systemd the tests run against
    benchmarks/run.py                     how long what a user feels takes, on 100-2000 pretend units

Settings live in `~/.config/servicesmanagerrc`; window size and library filters in
`~/.local/state/servicesmanager/`.
