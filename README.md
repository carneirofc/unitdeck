<p align="center"><img src="src/unitdeck/data/icons/hicolor/256x256/apps/io.github.carneirofc.unitdeck.png" width="128" alt="UnitDeck logo"></p>

# UnitDeck

![python: 3.12+](https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white)
![Qt 6](https://img.shields.io/badge/Qt%206-41CD52?logo=qt&logoColor=white)
![KDE Plasma](https://img.shields.io/badge/KDE%20Plasma-1D99F3?logo=kdeplasma&logoColor=white)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/carneirofc/unitdeck/blob/main/LICENSE)

A KDE-native desktop app to **see, identify and control systemd services**, both
system-level (`systemctl`) and user-level (`systemctl --user`). Your services are a deck of
cards: four suits say where a unit comes from, and the state is on every card in words.

- **Dashboard**: counts (active, failed, yours, all) on a cover picture that open the library
  filtered, services that need attention, the services you pinned, and *your* services.
- **Library**: every service of both levels; search, and filter by level (system/user), state
  (active, failed, inactive, autostart on/off) and origin.
- **Large or compact**: one button switches both pages between cards with room for their art and
  small ones, about three times as many on a screen. The choice is remembered.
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

![The dashboard: a cover with counts, a failed service, pinned services and your own as cards](docs/screenshots/dashboard.webp)

| | |
|---|---|
| ![The library as cards, with search and filters](docs/screenshots/library.webp) <br> **Library**: search and filter every service | ![The library as compact cards](docs/screenshots/compact.webp) <br> **Compact**: three times as many at a glance |
| ![A service open beside the library](docs/screenshots/service.webp) <br> **A service**: what it is and where it comes from | ![A service's journal, warnings and errors coloured](docs/screenshots/log.webp) <br> **Log**: the journal, followed live |
| ![A service's unit file](docs/screenshots/unit-file.webp) <br> **Unit file**: what systemd reads | ![Asking before a system service is stopped](docs/screenshots/confirm.webp) <br> **Asks first** before stopping a system service |
| ![The dashboard with the Watercolour deck on a light desktop](docs/screenshots/light.webp) <br> **Another deck**: Watercolour, on a light desktop | ![The compact dashboard in Breeze Light's colours](docs/screenshots/plasma.webp) <br> **Plasma's colours**: the same deck in Breeze Light |
| ![The dashboard with the Baroque deck](docs/screenshots/baroque.webp) <br> **Baroque**: oil by a single warm light | ![The dashboard with the Grimdark deck](docs/screenshots/grimdark.webp) <br> **Grimdark**: cold stone and worn steel |
| ![The settings page: deck, colours and pictures](docs/screenshots/settings.webp) <br> **Settings**: deck, colours, your own pictures | <img src="docs/screenshots/narrow.webp" width="260" alt="The dashboard in a narrow window"> <br> **Narrow windows** work too |

Every service in these pictures is invented.

It follows your Plasma icons, fonts and animation speed and your light or dark desktop, and
speaks Brazilian Portuguese (`LANGUAGE=pt_BR`).

## The look, and making it yours

*Settings → Appearance* has all of it:

- **Deck**: the pictures, and the colours that go with them on a light and on a dark desktop.
  Four painted ones come with UnitDeck: *Sourcebook*, a fantasy illustration; *Watercolour*, ink
  and loose washes on paper; *Baroque*, oil by a single warm light; and *Grimdark*, cold stone and
  worn steel.
- **Colours**: the deck's, or those of your Plasma colour scheme. Both work with every deck.
- **Cover**: the picture on the dashboard, also changed from the cover itself. Take any deck's cover
  with the cards and colours you have, a picture of your own, or none. On your own picture you
  frame the part that must stay visible, with the mouse or the arrow keys, and the title and the
  counts keep off it. Dropping a picture on the cover does the same.
- **Pictures**: one of your own for each suit. PNG, JPEG or WebP, up to 32 MB. UnitDeck keeps a
  scaled copy in `~/.local/share/unitdeck/art`, so the original can go. Your pictures stay when you
  change the deck; each can be reset, or all at once.

- **Picture effects**: *Full* lets light and a few motes drift over the cover, tilts a card under the
  pointer or the focus, deals the cards when the dashboard first opens, and turns a card over when
  its service fails or recovers. With *Subtle* nothing moves by itself, and *Off* keeps the pictures
  still. Nothing moves while the window is not in use or the cover is out of sight. Without animations
  in Plasma, or without a graphics card, the effects are off.

**Adding a deck** takes a folder in `src/unitdeck/data/art/` and no code: `cover.webp`
(2400x800; the left half calm, as the title stands there, and nothing important outside the
middle 500 pixels of height), `suit-yours.webp`, `suit-package.webp`, `suit-generated.webp`,
`suit-transient.webp` and `card-back.webp` (750x1050 each, the subject in the middle 60 %, no text
and no frame), and a `deck.json` with the name, five colours for each kind of desktop and, when the
cover shows somebody, where the `face` is (title, counts and buttons keep off it at every width) and
the `figure`, shown whole where there is room. `motes` says what drifts over it: `wisps`, `blots`,
`glow` or `ash`, and `air` can add smoke, dark edges, a cold light now and then, and candles that
flicker where the picture has them. A suit may have more pictures (`suit-yours-2.webp`, …): each
service keeps the same one. The format is described in `src/unitdeck/core/decks.py`. A deck that is
not right is left out, and the log says why. `scripts/decks.sh` checks finished pictures (names,
sizes, weight, no metadata) and copies them in.

### The pictures are AI-generated

The app icon and the pictures of all four decks were generated with an AI model, Krea 2 (a Lustify
finetune), and belong to the project's author. For your information, not as legal advice:
[Krea's licence](https://www.krea.ai/krea-2-licensing) limits free commercial use of outputs to
under 1 million US dollars of yearly revenue. This is about `art/icon/`, the icon's sizes made from
it, and the WebP files in `src/unitdeck/data/art/`; the frames, the signs and the code are not
affected.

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
    scripts/icon.sh                    # the icon's sizes from art/icon (needs ImageMagick)
    scripts/decks.sh FOLDER            # check finished deck pictures and copy them in
    scripts/shaders.sh                 # compile the window's shaders after changing one
    scripts/dev.sh python scripts/frames.py   # redraw the cards' frames as brush strokes
    scripts/i18n.sh update             # refresh po/ after changing strings
    scripts/package.sh -si             # build the pacman package from HEAD and install it
    scripts/install.sh                 # or: a per-user install without a package

## Where things are

    src/unitdeck/core/systemd.py      systemctl/journalctl: query, parse, classify, act (no Qt)
    src/unitdeck/core/decks.py        the decks: what a deck.json holds, and its checks
    src/unitdeck/core/shades.py       every colour of the window from a deck's five
    src/unitdeck/core/store.py        pinned services (sqlite, ~/.local/share/unitdeck)
    src/unitdeck/qt/services.py       snapshot + polling, dashboard/library rows, actions
    src/unitdeck/qt/signals.py        systemd's change signals over D-Bus (listening only)
    src/unitdeck/qt/details.py        one unit: facts, live journal, unit file
    src/unitdeck/qt/art.py            the deck in use and the user's own pictures
    src/unitdeck/qt/colours.py        the deck's colours or Plasma's, for the whole application
    src/unitdeck/data/art/            a folder per deck; frames/ and signs/ beside it
    art/icon/                         the app icon's masters; scripts/icon.sh makes the sizes
    src/unitdeck/qml/                 Main.qml, pages/, components/
    src/unitdeck/qml/Blob/            the look: Qt Quick Controls style, shared parts (Kit), shaders
    docs/screenshots/                 the pictures above; scripts/screenshots.py takes them
    tests/fakes.py                    the pretend systemd the tests run against
    packaging/arch/                   the package; docs/aur.md says how to publish it
    benchmarks/run.py                 how long what a user feels takes, on 100-2000 pretend units

Settings live in `~/.config/unitdeckrc`; window size, large or compact cards and library filters in
`~/.local/state/unitdeck/`.
