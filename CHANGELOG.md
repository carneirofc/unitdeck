# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Dashboard: active, failed, yours and total counts; services needing attention; pinned
  services; your own services.
- Library of every system and user service as large or compact cards, with search and filters by
  level, state and origin.
- Origin labels telling services written on this machine apart from packaged, generated
  and transient ones; the owning pacman package on a unit's page.
- Start, stop, restart, reload, enable/disable autostart, mask/unmask, clear failure and
  daemon-reload, with polkit authorization for system services and confirmation before
  stopping, restarting or masking system services.
- Unit page with properties, a live-followed journal and the unit file with drop-ins.
- Change polling and a desktop notification when a pinned or own service fails.
- Brazilian Portuguese translation.
- The keyboard reaches everything: dashboard cards, an opened service (Escape closes it), and
  the menu of a narrow window. Enter presses buttons, not only Space.
- Decks: a folder each with pictures for the cover, the four origins and empty screens, and the
  colours that go with them, for a dark and a light desktop. They reach every control, menu, dialog
  and the title bar. Four painted ones come with it: Sourcebook, Watercolour, Baroque and Grimdark.
  Another one takes a folder and no code. A deck can say where the face on its cover is, and nothing
  is ever put on it. Pictures need `qt6-imageformats`, Qt's own reader for WebP.
- `scripts/decks.sh` checks finished deck pictures and copies them in, and `scripts/frames.py` draws
  the cards' frames as brush strokes, to suit the paintings.
- Compact cards, for the dashboard and the library alike: a small picture with the origin's sign,
  the name and the state, about three times as many services on a screen; description and buttons
  show on hover or focus. One button switches both pages, and the choice is remembered. They
  replace the library's one-column list.
- An origin can have several pictures: a service always shows the same one, chosen from its name.
- Settings, Appearance: the deck, with a preview of each; the deck's colours or Plasma's; the
  cover; and a picture for each origin, with a reset for each and for all. The user's own PNG, JPEG
  or WebP picture is checked, scaled down and copied, so the original can move, and it stays when
  the deck changes.
- Screenshots in the README, taken by `scripts/screenshots.py` from invented services in a
  scrubbed environment.
- The README starts with badges.
- `docs/aur.md`, how to publish the package on the AUR, and a 0BSD licence for the recipe.

### Changed
- The app is called UnitDeck everywhere: it was Services Manager, and its command and files were
  named `servicesmanager`. The command is now `unitdeck`, the id `io.github.carneirofc.unitdeck`
  and the package `unitdeck-git`; no release carried the old name. The first start moves the old
  settings, window state and pins over, once, and never replaces a file UnitDeck already has.
  A per-user install under the old name is not updated: remove it first, with
  `scripts/install.sh --uninstall` from the old checkout.
- The services are cards of one deck. Where a service comes from is its suit, with its own
  picture, sign and frame; its state is a band with a sign, a word and a colour, and a failed
  service's card lies upside down. The description and the buttons of a card show when the pointer
  or the keyboard is on it. The dashboard opens with the cover, its title and counts on it.
- A new icon: a small painted deck, and one card of it at the smallest sizes, as PNGs from 16 to
  512 pixels. `scripts/icon.sh` makes them from the masters in `art/icon`. `scripts/install.sh`
  removes the drawn SVG of an earlier install, which would win over them.
- New look, called Blob: a liquid backdrop in the colour scheme's accent that follows the
  pointer, rounded cards that light up under it, softly rounded controls, a sidebar whose
  highlight stretches between entries, and organic icon shapes. Fonts, scale and animation speed
  come from the Plasma settings, the colours too when chosen; `QT_QUICK_CONTROLS_STYLE` still wins.
- Much lighter on the window: the lists only touch the services that changed (and keep their
  scroll position when one does), searching follows each key, opening a service no longer
  freezes the window while its log loads, and its page shows before the owning package is
  known.
- Starting is faster: systemd is asked while the window loads, and the services it has loaded
  show first, before the unit files of all others are read.
- Changes show at once and an idle window starts no programs: systemd signals them over D-Bus.
  The refresh interval now applies to an open service's page, and to the lists only where
  systemd cannot be listened to; a check every minute covers lost signals.
- Development: the test suite fails when a Python file gains a code comment.
- Development: `scripts/dev.sh pytest` runs each window test in a process of its own.

### Fixed
- The About page shows the logo when the app runs from source too.
- Searching in card view no longer leaves cards of other services on screen.
- An open service gets the width it asks for, so its log and paths wrap far less.
- A log line with markup in it is shown as it is, not as rich text.
- A `systemctl` call that never answered stopped the polling until a manual refresh worked.
  It is now reported for its level (system or user), and the other level keeps updating.
