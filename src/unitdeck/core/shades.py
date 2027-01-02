"""From the five colours a deck names to every colour the window needs. No Qt here.

The states keep their green, red and orange in every deck; only their lightness gives way until
they read on the deck's ground. The result is an ordinary KDE colour scheme as text, and the
colours of the cover, whose picture is pale or dark whatever the desktop is.
"""

from __future__ import annotations

import colorsys
import re
from dataclasses import dataclass

HEX = re.compile(r"#[0-9a-f]{6}", re.ASCII)
READABLE = 4.5
STATES = {
    True: {"good": "#72cc90", "bad": "#f4796e", "warn": "#f39149"},
    False: {"good": "#14683a", "bad": "#a8261e", "warn": "#994507"},
}
PALE_LINK, DEEP_LINK = "#8fb4e8", "#2a55a0"
VISITED = {True: "#b9a3dc", False: "#6a4596"}
OFF = {"ColorAmount": "0", "ColorEffect": "0", "ContrastAmount": "0.6", "ContrastEffect": "1",
       "IntensityAmount": "0", "IntensityEffect": "0"}
IDLE = {"ChangeSelectionColor": "false", "ColorAmount": "0", "ColorEffect": "0",
        "ContrastAmount": "0", "ContrastEffect": "0", "Enable": "false",
        "IntensityAmount": "0", "IntensityEffect": "0"}


@dataclass(frozen=True, slots=True)
class Colours:
    ground: str
    surface: str
    accent: str
    text: str
    metal: str


def channels(colour: str) -> tuple[int, int, int]:
    return int(colour[1:3], 16), int(colour[3:5], 16), int(colour[5:7], 16)


def mix(base: str, tint: str, amount: float) -> str:
    pairs = zip(channels(base), channels(tint), strict=True)
    return "#" + "".join(f"{round(b + (t - b) * amount):02x}" for b, t in pairs)


def luminance(colour: str) -> float:
    def linear(channel: int) -> float:
        share = channel / 255
        return share / 12.92 if share <= 0.04045 else ((share + 0.055) / 1.055) ** 2.4

    red, green, blue = map(linear, channels(colour))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(one: str, other: str) -> float:
    low, high = sorted((luminance(one), luminance(other)))
    return (high + 0.05) / (low + 0.05)


def legible(colour: str, grounds: tuple[str, ...], anchor: str) -> str:
    """``colour``, moved towards ``anchor`` only as far as it takes to read on every ground."""
    for step in range(11):
        shade = mix(colour, anchor, step / 10)
        if all(contrast(shade, ground) >= READABLE for ground in grounds):
            return shade
    return anchor


def is_dark(colours: Colours) -> bool:
    return luminance(colours.ground) < luminance(colours.text)


def link_of(colours: Colours) -> str:
    """On a dark ground the surface's own hue, so faint fills made from it never look muddy."""
    if not is_dark(colours):
        return DEEP_LINK
    red, green, blue = (channel / 255 for channel in channels(colours.surface))
    hue, _, saturation = colorsys.rgb_to_hls(red, green, blue)
    if saturation < 0.08:
        return PALE_LINK
    shade = colorsys.hls_to_rgb(hue, 0.74, max(0.4, min(0.7, saturation * 1.8)))
    return "#" + "".join(f"{round(channel * 255):02x}" for channel in shade)


def inks(colours: Colours, *grounds: str) -> dict[str, str]:
    """What is written on ``grounds``: text, accents, links and the states."""
    dark, text = is_dark(colours), colours.text
    on = grounds or (colours.ground, colours.surface)

    def read(colour: str) -> str:
        return legible(colour, on, text)

    return {"text": text, "quiet": read(mix(text, colours.surface, 0.3)),
            "accent": colours.accent, "active": read(mix(colours.accent, text, 0.2)),
            "link": read(link_of(colours)), "visited": read(VISITED[dark]),
            **{state: read(shade) for state, shade in STATES[dark].items()}}


def cover_inks(colours: Colours) -> dict[str, str]:
    """For the text on a cover: it stands on ``ground``, thinned a little by the picture."""
    return {"ground": colours.ground, **inks(colours, colours.ground)}


def metal(shade: str) -> tuple[str, str, str]:
    """A frame's light, deep and middle tones."""
    return mix(shade, "#ffffff", 0.3), mix(shade, "#000000", 0.28), mix(shade, "#ffffff", 0.08)


def _rgb(colour: str) -> str:
    return ",".join(map(str, channels(colour)))


def _group(name: str, ground: str, other: str, ink: dict[str, str]) -> list[str]:
    values = {
        "BackgroundAlternate": other, "BackgroundNormal": ground,
        "DecorationFocus": ink["accent"], "DecorationHover": ink["accent"],
        "ForegroundActive": ink["active"], "ForegroundInactive": ink["quiet"],
        "ForegroundLink": ink["link"], "ForegroundNegative": ink["bad"],
        "ForegroundNeutral": ink["warn"], "ForegroundNormal": ink["text"],
        "ForegroundPositive": ink["good"], "ForegroundVisited": ink["visited"]}
    return [name, *(f"{key}={_rgb(value)}" for key, value in values.items()), ""]


def scheme(name: str, colours: Colours, opposite: Colours) -> str:
    """A KDE colour scheme file. ``opposite`` is the same deck's other variant: what KDE calls
    complementary."""
    dark = is_dark(colours)
    ground, surface, text = colours.ground, colours.surface, colours.text
    raised, pressed = mix(surface, text, 0.07), mix(surface, text, 0.13)
    band = mix(ground, "#000000", 0.25) if dark else opposite.ground
    far = colours if dark else opposite
    chosen = max((ground, text, "#ffffff"), key=lambda ink: contrast(ink, colours.accent))
    on_chosen = {key: legible(value, (colours.accent,), chosen)
                 for key, value in inks(colours).items()}
    on_chosen |= {"text": chosen, "quiet": chosen, "active": chosen, "accent": colours.accent}
    lines: list[str] = []
    for effect, values in (("Disabled", OFF), ("Inactive", IDLE)):
        lines += [f"[ColorEffects:{effect}]", f"Color={_rgb(ground)}",
                  *(f"{key}={value}" for key, value in values.items()), ""]
    lines += _group("[Colors:Button]", raised, pressed, inks(colours, raised, pressed))
    lines += _group("[Colors:Complementary]", band, far.surface, inks(far, band, far.surface))
    for title in ("[Colors:Header]", "[Colors:Header][Inactive]", "[Colors:Window]"):
        lines += _group(title, ground, mix(ground, surface, 0.6), inks(colours))
    lines += _group("[Colors:Selection]", colours.accent, mix(colours.accent, text, 0.2), on_chosen)
    lines += _group("[Colors:Tooltip]", raised, pressed, inks(colours, raised, pressed))
    lines += _group("[Colors:View]", surface, mix(surface, text, 0.035), inks(colours))
    quiet = inks(colours)["quiet"]
    lines += ["[General]", f"ColorScheme={name}", f"Name={name}", "shadeSortColumn=true", "",
              "[KDE]", "contrast=4", "", "[WM]",
              f"activeBackground={_rgb(ground)}", f"activeBlend={_rgb(ground)}",
              f"activeForeground={_rgb(text)}", f"inactiveBackground={_rgb(ground)}",
              f"inactiveBlend={_rgb(ground)}", f"inactiveForeground={_rgb(quiet)}", ""]
    return "\n".join(lines)
