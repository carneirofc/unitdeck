# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.1] - 2027-01-02

### Removed
- The Grimdark deck is gone for now; whoever used it, or only its cover, gets the default instead.

## [0.1.0] - 2027-01-02

The first release: see, identify and control systemd services, system and user level, in an app
made for KDE Plasma.

### Added
- **Dashboard**: a cover picture with the counts on it, the services that need attention, those
  you pinned, and your own.
- **Library**: every service, with search and filters by level, state and origin.
- **Origins**: services written on this machine are told apart from packaged, generated and
  transient ones, each with its own picture, sign and frame. A service's page names the pacman
  package that owns it.
- **Control**: start, stop, restart, reload, enable or disable autostart, mask or unmask, clear a
  failure, and daemon-reload. polkit authorizes system services, and stopping, restarting or
  masking one asks first.
- **A service's page**: what it is, its journal followed live, and its unit file with drop-ins.
- **Live changes**: systemd's own D-Bus signals update the window, with a regular check where they
  cannot be had. A notification tells when a pinned service or one of yours fails.
- **Large or compact cards** on both pages, with one button; compact ones fit about three times as
  many services.
- **Four painted decks**, Sourcebook, Watercolour, Baroque and Grimdark, each with its colours for a
  light and a dark desktop. Plasma's own colours work with every deck.
- **Your own pictures** for the cover and each origin, as PNG, JPEG or WebP. They stay when the deck
  changes.
- **The cover is yours to change**, from a button on it: any deck's cover, a picture of your own, or
  none. You frame the part of your picture that must stay visible; the title and the counts keep off
  it.
- **Picture effects**, in full, subtle or off: drifting light and motes on the cover, cards that tilt
  with a sheen, are dealt when the dashboard opens, and turn over when a service fails or recovers.
  On Grimdark's cover smoke and ash pass, and the firelight flickers. All of it rests when the
  window is not in use, and is off without animations in Plasma or without a graphics card.
- A folder adds a deck, without code; `scripts/decks.sh` checks and copies finished pictures.
- The keyboard reaches everything, state is always a sign and a word besides a colour, and fonts,
  icons and animation speed are Plasma's.
- Brazilian Portuguese translation.
- An Arch Linux package recipe, with a guide to publishing it on the AUR in `docs/aur.md`, and
  `scripts/install.sh` for a per-user install.

The app icon and the decks' pictures are AI-generated; the README says with what, and what its licence asks.
